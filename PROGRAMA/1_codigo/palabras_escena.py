# CineCaptions · By Cinema Productions
# 1_codigo/palabras_escena.py — v6.14: el párrafo del Corrector con una apariencia: una sola hoja, palabras grandes y las principales en su tecla.
"""
palabras_escena.py  (v6.14)
---------------------------
El usuario eligió la composición «Escenario» (2026-12-24). El párrafo (LienzoPalabras, en el script principal) sigue siendo el mismo —sus cajas, clics, arrastres y emojis—;
aquí solo se decide dónde cae cada palabra y cómo se pinta cuando hay piel:
    · la principal va en una tecla (la pieza `boton` de la piel) con la letra gigante; las demás, en una ficha (`chip`), bien legibles
    · «Arriba» y «Abajo» llevan una raya encima o debajo del texto; sin marca, nada
    · sin horas ni recuadros por frase: entre frases, más aire
Al marcar o desmarcar una principal cambia el ancho: se recoloca al soltar el ratón (pintando de corrido nada se mueve debajo del cursor) y la tecla nueva brota.
"""
import math
import time

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QFont, QFontMetricsF, QPen
from PySide6.QtWidgets import QApplication

import movimiento as mov
import piel_ui
import qt_kit as ui
import vestido
from qt_kit import QColorReal

MARGEN, HUECO, ENTRE_FILAS, ENTRE_FRASES = 26, 10, 12, 16
BROTA = 0.38


def _inter(px):
    f = ui.fuente(px)
    f.setWeight(QFont.Weight.Bold)
    return f


def letras(l):
    """(la de las fichas, la de las teclas), según el tamaño que eligió el usuario."""
    px = max(14, int(round(QFontMetricsF(l._fuentes['base']).ascent() * getattr(l, '_escala_escena', 1.42))))
    if getattr(l, '_letras_escena', (0,))[0] != px:
        l._letras_escena = px, _inter(px), ui.fuente(px * 1.5, peso='extra')
    return l._letras_escena[1:]


def _escala(l, palabras):
    """Cuánto crecen las letras: con un texto corto, hasta llenar la hoja; con uno largo, el tamaño de siempre y se desplaza. No mira las marcas (marcar una palabra
    no puede cambiar el tamaño de todas)."""
    base, v = QFontMetricsF(l._fuentes['base']), l.area.viewport()
    ancho, alto = max(120, v.width()) - 2 * MARGEN, v.height() - 2 * MARGEN
    letras_, frases = sum(len(str(w.get('word', ''))) for w in palabras), 1 + sum(1 for w in palabras[:-1] if w.get('fin_frase'))
    if letras_ > 1500 or alto < 80:
        return 1.42
    k0 = base.averageCharWidth()
    for k in (3.2, 2.8, 2.5, 2.3, 2.1, 1.9, 1.75, 1.6):
        px = base.ascent() * k
        largo = letras_ * k0 * k * 1.13 + len(palabras) * (px * 1.45 + HUECO)          # (letras, y el relleno de cada ficha)
        filas = largo / (ancho * 0.86) + 0.6 * frases + 0.4
        if filas * (px * 1.10 + 38 + ENTRE_FILAS) + (frases - 1) * ENTRE_FRASES <= alto:
            return k
    return 1.42


def dibujar(l, palabras, roles, dudosas, cortes_auto, modo, imagen_de, pausa):
    """El reparto en filas. Rellena lo mismo que LienzoPalabras.dibujar: _cajas, _items, _emojis, _quitar y _extras."""
    l._escala_escena = _escala(l, palabras)
    normal, grande = letras(l)
    fn, fg = QFontMetricsF(normal), QFontMetricsF(grande)
    ancho = l.area.viewport().width()
    ancho = 760 if ancho < 120 else ancho
    l._ancho_dibujado = ancho
    alto_f, alto_t = math.ceil(fn.height() + 16), math.ceil(fg.capHeight() + 38)
    pad_f, pad_t = round(fn.height() * 0.55), round(fg.height() * 0.6)
    limite, marca_c = ancho - MARGEN, vestido.ya(vestido.PIEL.texto2)
    lado = round(fn.height() * 0.95)
    x, y, n = MARGEN, MARGEN, len(palabras)
    for i, w in enumerate(palabras):
        texto = l._textos[i]
        rol = roles[i] if modo == 'marcas' and i < len(roles) else None
        es = rol == 'main'
        img = imagen_de(w['emoji']) if w.get('emoji') else None
        extra = lado + 8 if img is not None else 0
        an = (fg if es else fn).horizontalAdvance(texto) if texto else 4.0
        pad, alto = (pad_t, alto_t) if es else (pad_f, alto_f)
        total = an + 2 * pad + extra
        marca = ('⏎', 'main') if w.get('corte') and i + 1 < n else ('·', 'tiempo') if i in cortes_auto else None
        an_marca = l._fm(marca[1]).horizontalAdvance(marca[0]) + 6 if marca else 0
        if x > MARGEN and x + total + an_marca > limite:
            x, y = MARGEN, y + alto_t + ENTRE_FILAS
        y0 = y + (alto_t - alto) / 2.0
        it = {'tx': x + pad + extra, 'ancho_texto': an, 'img': img, 'img_rect': None, 'rol': rol, 'dudosa': i in dudosas, 'modo': modo, 'pad_x': pad, 'grande': es,
              'glifo': l._glifo_de_emoji(w['emoji']) if img is not None else ''}
        if img is not None:
            ex, ey = x + pad - 3, y + (alto_t - lado) / 2.0
            it['img_rect'] = QRectF(ex, ey, lado, lado)
            l._emojis[i] = (ex, ey, ex + lado, ey + lado)
            l._quitar[i] = (x + total - 15, y0 - 5, x + total + 3, y0 + 13)
        l._cajas[i], l._items[i] = (x, y0, x + total, y0 + alto), it
        x += total
        if marca:
            l._extras.append((QRectF(x + 3, y, an_marca + 2, alto_t), marca[0], marca_c, marca[1]))
            x += an_marca
        x += HUECO
        if w.get('fin_frase') and i + 1 < n:
            x, y = MARGEN, y + alto_t + ENTRE_FILAS + ENTRE_FRASES
    l._alto_total = y + alto_t + MARGEN
    l.setMinimumHeight(int(math.ceil(l._alto_total)))
    l.update()


def cambio(l, idx):
    """La palabra `idx` acaba de cambiar de marca: si entra o sale de principal, el párrafo se recoloca en cuanto se suelte el ratón."""
    it = l._items[idx]
    if it is None or it.get('grande', False) == (it['rol'] == 'main'):
        return
    l.__dict__.setdefault('_por_brotar', set()).add(idx)

    def luego():
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
            l._relayout_id = ui.despues(90, luego, l)
            return
        nuevas = l.__dict__.pop('_por_brotar', set())
        l._relayout()
        if not mov.quieto():
            l._brotando = {k: time.perf_counter() for k in nuevas if k < len(l._items) and l._items[k]}
            _brotar(l)
    ui.cancelar(l._relayout_id)
    l._relayout_id = ui.despues(60, luego, l)


def _brotar(l):
    viejas, ahora = getattr(l, '_brotando', {}), time.perf_counter()
    for k in list(viejas):
        l._repintar(k)
        if ahora - viejas[k] > BROTA:
            viejas.pop(k)
    if viejas and l.isVisible():
        ui.despues(16, lambda: _brotar(l), l)


def pintar(l, p, i, caja, it):
    """La ficha o la tecla de una palabra, con su texto. (El subrayado de «dudosa» y el emoji los pone el lienzo.)"""
    normal, grande = letras(l)
    x0, y0, x1, y1 = caja
    r = QRectF(x0, y0, x1 - x0, y1 - y0)
    es, encima = it['rol'] == 'main' and it['modo'] == 'marcas', 1.0 if i == l._hover else 0.0
    t0 = getattr(l, '_brotando', {}).get(i)
    p.save()
    if t0 is not None:
        k = 0.78 + 0.22 * mov.bota(min(1.0, (time.perf_counter() - t0) / BROTA))
        c = r.center()
        p.translate(c)
        p.scale(k, k)
        p.translate(-c)
    if es:
        t = piel_ui.dibujar_boton(p, r, 'primario', encima, s=i, n=2)
        f = grande
        if not it.get('grande'):                               # (recién marcada, aún en su sitio de antes: la letra se encoge para caber)
            f = ui.fuente(normal.pixelSize(), peso='extra')
            sobra = QFontMetricsF(f).horizontalAdvance(l._textos[i]) / max(1.0, it['ancho_texto'] + it['pad_x'])
            if sobra > 1.0:
                f = ui.fuente(max(9.0, normal.pixelSize() / sobra), peso='extra')
    else:
        t = piel_ui.superficie(p, r, None, encima=encima, s=i, pieza='chip', tipo='palabra')
        f = normal
    p.setFont(f)
    p.setPen(QColorReal(t.color))
    dentro = piel_ui.hueco(r, 'boton' if es else 'chip')
    p.drawText(QRectF(it['tx'] - 6 + t.dx, dentro.y() + t.dy, it['ancho_texto'] + 12, dentro.height()), int(Qt.AlignmentFlag.AlignCenter), l._textos[i])
    if it['rol'] in ('context', 'complement') and not es:
        q = QColorReal(vestido.AP.acento if vestido.ap.contraste(vestido.AP.acento, str(vestido.PIEL.panel2)) >= 2.2 else t.color)
        g = max(2.5, normal.pixelSize() * 0.13)
        y = dentro.y() + g * 2.1 if it['rol'] == 'context' else dentro.bottom() - g * 2.1
        p.setPen(QPen(q, g, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        c = it['tx'] + it['ancho_texto'] / 2.0
        a = min(it['ancho_texto'] / 2.0 - g / 2.0, normal.pixelSize() * 0.75)
        p.drawLine(QRectF(c - a, y, 2 * a, 0).topLeft(), QRectF(c - a, y, 2 * a, 0).topRight())
    p.restore()
