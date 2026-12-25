# CineCaptions · By Cinema Productions
# 1_codigo/lectura.py — v6.14: que los captions se LEAN: mide el contraste de cada palabra contra lo que tiene detrás y, si no llega, le pone la sombra justa.
"""
Una letra blanca y fina sobre un vestido blanco no se lee, por bonito que sea el estilo. Aquí se mide de verdad: con el fotograma del video, los captions dibujados
(render_sin_resolve) y lo que la PRO pone debajo, cuánta luz tiene la letra y cuánta lo que la rodea (razón de contraste WCAG), en tres instantes de cada bloque.
Lo pequeño pide 4,5:1 y lo grande 3:1. A lo que no llega se le pone una SOMBRA que sigue la forma de cada palabra (entra y sale con ella) con la fuerza justa: ni un
óvalo detrás del texto (al usuario no le gustó, v5.4.52) ni un color nuevo. Un bloque que ya se lee no se toca.

    medir(foto, capas, t) -> [{'razon', 'pide', 'caja', 'falta'}]       cada palabra ya entrada de esas capas en el fotograma FINAL `foto`
    medir_clip(foto, rgba) -> igual, para un clip que trae sus letras dentro (edicion_pro_unisono)
    arreglar(pro, video, medidas, cues, estilo, …) -> {'bloques', 'mal', 'arreglados', 'antes', 'despues', …}   añade a pro.clips las sombras (capa «velo»)
    nota(video, palabras, pack, …) -> 0–1        qué parte de ese estilo costaría leer en ese video (todo_por_ti la resta al puntuar)

Sirve para el MP4, Premiere y Resolve: la sombra es un clip con alfa más, debajo de los captions.

QUIÉN LA LLAMA: MP4 y Premiere, `en_go` (al final de edicion_pro_fuera.de_go, con la PRO o sin ella, con «Todo por ti» o sin él); el Estilo 1 en el MP4, `sombras_neon`
(kit_neon_mp4); Resolve, `para_resolve` (solo con «Todo por ti»: todo_por_ti.repasar_resolve → plan['_clips'] → edicion_pro.aplicar). Se apaga con «temas_mejoras».

PARA QUIEN TOQUE UN ESTILO (planificadores, render_temas): no hace falta otra medida ni otra sombra. Mejora la letra del estilo —tamaño, peso, su propia sombra— y esto
pone menos o nada solo. Para comprobarlo sin grabar un video:
    import lectura; print(lectura.nota(video, palabras, 'Tema6', duracion, ancho=1080, alto=1920))      -> (coste 0–1, contraste mínimo) sin la sombra
Lo que se mide: la LETRA son los píxeles opacos y claros de cada capa (`tinta`; lleva 'em' o 'espec'['em'], de donde sale si es grande); el FONDO, un anillo de 0,11 em
alrededor. Un contorno o una caja propios cuentan como fondo. Un estilo de letra OSCURA sobre claro habría que añadirlo aquí: hoy la sombra solo sabe oscurecer.
"""
import hashlib
import json
import os
import threading
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

PEQUENO, GRANDE = 4.5, 3.0               # la razón de contraste que se pide a cada tamaño
EM_GRANDE = 0.061                        # letra «grande»: su em pasa de esto del lado corto (24 px en un móvil de 390 puntos)
MARGEN = 1.25                            # se busca algo más de lo que se pide: medido en el MP4 ya grabado, la letra fina pierde hasta un 25 % (compresión y reescalado)
INSTANTES = (0.35, 0.65, 0.92)
INSTANTES_CLIP = (0.5, 0.7, 0.88)        # (un clip animado entra más despacio: a un tercio aún se está descubriendo)
FUERZA_MAX = 0.88                        # más negra que esto, la sombra ya es una mancha: antes se corre el bloque
FUERZA_SUAVE = 0.62
TINTE = (9, 11, 15)
LADO = 1056
MAX_BLOQUES = 160
_LUT = np.where(np.arange(256) <= 10.3, np.arange(256) / 255.0 / 12.92, ((np.arange(256) / 255.0 + 0.055) / 1.055) ** 2.4).astype(np.float32)


def luz(rgb):
    """La luminancia relativa (0–1, WCAG) de unos píxeles RGB de 8 bits."""
    c = _LUT[rgb]
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def razon(a, b):
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def _a_gris(y):
    """Luminancia → valor sRGB 0–1 (para saber cuánto hay que oscurecer: la sombra se mezcla en sRGB)."""
    y = max(0.0, float(y))
    return 12.92 * y if y <= 0.0031308 else 1.055 * y ** (1 / 2.4) - 0.055


def _dilatar(m, r):
    """`m` (sí/no) ensanchada r píxeles por cada lado. Con sumas acumuladas: tarda lo mismo con 3 que con 30 (el filtro de máximo de Pillow, 20 ms por palabra)."""
    r = max(1, int(round(r)))
    for eje in (0, 1):
        n = m.shape[eje]
        s = np.concatenate([np.zeros_like(m.take([0], axis=eje), np.int32), np.cumsum(m, axis=eje, dtype=np.int32)], axis=eje)
        m = s.take(np.minimum(np.arange(n) + r + 1, n), axis=eje) > s.take(np.maximum(np.arange(n) - r, 0), axis=eje)
    return m


def _difuminar(a, r):
    from PIL import Image, ImageFilter
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(0.5, float(r)))), np.float32) / 255.0


def tinta(capa):
    """Dónde está la LETRA de una capa (sin su sombra ni su contorno): lo opaco y, si lleva contorno o caja, lo claro."""
    m = capa.get('_tinta')
    if m is None:
        a = capa['a'][..., 0]
        m = a > 0.6 * max(0.01, float(a.max()))
        if m.any():
            y = luz(np.clip(capa['rgb'], 0, 255).astype(np.uint8))
            claro = float(np.percentile(y[m], 92))
            if claro > 0.08:
                m &= y >= 0.45 * claro
        capa['_tinta'] = m
    return m


def _em(capa):
    e = capa.get('em') or (capa.get('espec') or {}).get('em')
    if e:
        return float(e)
    filas = np.flatnonzero(tinta(capa).any(axis=1))
    return 1.35 * (filas[-1] - filas[0] + 1) if len(filas) else 12.0


def _de_letras(foto_y, letra, em, lado_corto, y0, x0, franja=0, alto_cuadro=None):
    """La razón de contraste de una mancha de letra (`letra`, sí/no) dentro de la luminancia `foto_y` del cuadro (o de una franja suya que empieza en `franja`), por
    trozos de su largo: manda el peor."""
    alto, ancho = foto_y.shape
    total = alto_cuadro or alto
    r = max(2, int(round(0.11 * em)))
    h, w = letra.shape
    lleno = np.zeros((h + 2 * r, w + 2 * r), bool)
    lleno[r:r + h, r:r + w] = letra
    junto = _dilatar(lleno, max(2, r // 2)) & ~_dilatar(lleno, 1)              # (un contorno propio —Estilo 7— cuenta como fondo: es lo que la recorta)
    borde = _dilatar(lleno, r) & ~_dilatar(lleno, 1)
    a, b = max(0, y0 - r), max(0, x0 - r)
    c, d = min(alto, y0 - r + lleno.shape[0]), min(ancho, x0 - r + lleno.shape[1])
    if c <= a or d <= b:
        return None
    lleno, borde, junto = (m[a - y0 + r:c - y0 + r, b - x0 + r:d - x0 + r] for m in (lleno, borde, junto))
    y = foto_y[a:c, b:d]
    columnas = np.flatnonzero(lleno.any(axis=0))
    if not len(columnas):
        return None
    x_ini, x_fin = columnas[0], columnas[-1] + 1
    trozos = max(1, int(round((x_fin - x_ini) / max(8.0, 0.9 * em))))
    pide = GRANDE if em >= EM_GRANDE * lado_corto else PEQUENO
    peor = None
    for k in range(trozos):
        p, q = x_ini + (x_fin - x_ini) * k // trozos, x_ini + (x_fin - x_ini) * (k + 1) // trozos
        le, bo = lleno[:, p:q], borde[:, p:q]
        if le.sum() < 6 or bo.sum() < 6:
            continue
        lu, fo, ce = float(np.percentile(y[:, p:q][le], 70)), float(y[:, p:q][bo].mean()), float(y[:, p:q][junto[:, p:q]].mean())
        z = max(razon(lu, fo), 0.85 * razon(lu, ce))
        if peor is None or z < peor['razon']:
            # cuánto hay que oscurecer lo de detrás (0–1) para llegar, si la letra es la clara
            meta = (lu + 0.05) / (pide * 1.06) - 0.05
            falta = 0.0 if z >= pide else 1.0 if meta <= 0 or lu < fo else max(0.0, 1.0 - _a_gris(meta) / max(1e-3, _a_gris(fo)))
            peor = {'razon': round(z, 2), 'pide': pide, 'falta': round(falta, 3), 'letra': round(lu, 3), 'fondo': round(fo, 3)}
    if peor:
        filas = np.flatnonzero(lleno.any(axis=1))
        peor['caja'] = [round((b + x_ini) / ancho, 3), round((franja + a + filas[0]) / total, 3), round((b + x_fin) / ancho, 3), round((franja + a + filas[-1] + 1) / total, 3)]
    return peor


def medir(foto, capas, t, tapado=None):
    """[{'razon', 'pide', 'falta', 'caja'}] de cada palabra ya entrada. `foto` = el fotograma final (RGB); `tapado` = lo que cubre la persona u otro gráfico encima."""
    import render_sin_resolve as RSR
    y, y0, corto, out = None, 0, min(foto.shape[:2]), []
    for c in capas:
        if c['t0'] > t:
            break
        if c.get('tipo') == 'emoji' or RSR._fuerza(c, t) < 0.93 or (c.get('anim') and t - c['t0'] < 0.3):
            continue
        m = tinta(c)
        if tapado is not None:
            sub = tapado[max(0, c['y']):c['y'] + m.shape[0], max(0, c['x']):c['x'] + m.shape[1]]
            if sub.size and sub.mean() > 0.35:
                continue
        if y is None:                                       # (solo la franja de los captions: la luminancia del cuadro entero costaba 20 ms)
            y0 = max(0, min(int(x['y']) for x in capas) - 40)
            y = luz(foto[y0:max(int(x['y']) + x['a'].shape[0] for x in capas) + 40])
        r = _de_letras(y, m, _em(c), corto, int(c['y']) - y0, int(c['x']), y0, foto.shape[0])
        if r:
            out.append(r)
    return out


def _letras_del_clip(rgba, opaco=225):
    """Las letras de un clip que las trae dentro: lo opaco que no es negro (un panel oscuro no es letra; el magenta que acaba en violeta del Estilo 1, entero sí)."""
    m = rgba[..., 3] > opaco
    ys = np.flatnonzero(m.any(axis=1))
    if len(ys):
        m[ys[0]:ys[-1] + 1] &= luz(rgba[ys[0]:ys[-1] + 1, :, :3]) > 0.055
    return m


def medir_clip(foto, rgba):
    m = _letras_del_clip(rgba)
    ys, xs = np.nonzero(m)
    if len(ys) < 30:
        return []
    corto, out = min(foto.shape[:2]), []
    y0 = max(0, int(ys.min()) - 40)
    y = luz(foto[y0:int(ys.max()) + 40])
    for a, b in _lineas(m):
        if b - a < max(5, 0.016 * corto) or m[a:b].sum() < 24:                 # (una línea a medio salir o entrar, cortada en una tira: no hay nada que leer)
            continue
        llenas = m[a:b].any(axis=0)
        cols = np.flatnonzero(llenas)
        if np.count_nonzero(np.diff(llenas.astype(np.int8)) == 1) < 3 and cols[-1] - cols[0] > 6 * (b - a):
            continue                                                           # (un subrayado, no letras: de una pieza y muy largo)
        r = _de_letras(y, m[a:b, cols[0]:cols[-1] + 1], 1.35 * (b - a), corto, int(a) - y0, int(cols[0]), y0, foto.shape[0])
        if r:
            out.append(r)
    return out


# ------------------------------------------------------------------------------------------------------------------------------ la sombra
def _huella_de_letra(m, em):
    """La sombra de una letra (0–1), en tres capas que se funden sin borde: una densa pegada a su forma (hace de contorno), otra que la rodea y un velo muy suave que
    une las líneas del bloque. Devuelve (sombra, margen que añade por cada lado). Se calcula en pequeño: es todo difuminado."""
    from PIL import Image
    p = int(np.ceil(1.9 * em)) + 2
    alto, ancho = m.shape[0] + 2 * p, m.shape[1] + 2 * p
    q = min(1.0, 11.0 / max(1.0, em))                                          # (a 11 px de em el contorno aún se dibuja bien)
    h, w = max(4, int(round(alto * q))), max(4, int(round(ancho * q)))
    a = np.zeros((alto, ancho), np.uint8)
    a[p:p + m.shape[0], p:p + m.shape[1]] = m * np.uint8(255)
    chica = np.asarray(Image.fromarray(a).resize((w, h), Image.BOX)) > 70 if q < 1.0 else a > 0
    e = em * q
    m1 = chica.astype(np.float32)                                              # (difuminar y realzar engorda la letra en redondo; dilatarla dejaba esquinas de caja)
    cerca, lejos, velo = (np.minimum(1.0, k * _difuminar(m1, r * e)) for k, r in ((3.4, 0.09), (1.7, 0.24), (1.3, 0.60)))
    s = np.clip(np.maximum(cerca, 0.72 * lejos) + 0.22 * lejos + 0.20 * velo, 0.0, 1.0).astype(np.float32)
    return (np.asarray(Image.fromarray(s).resize((ancho, alto), Image.BILINEAR), np.float32) if q < 1.0 else s), p


def _sumar(lienzo, s, x, y):
    alto, ancho = lienzo.shape
    a, b, c, d = max(0, y), max(0, x), min(alto, y + s.shape[0]), min(ancho, x + s.shape[1])
    if c > a and d > b:
        z = lienzo[a:c, b:d]
        np.maximum(z, s[a - y:c - y, b - x:d - x], out=z)


def sombra(capas, t, w, h, fuerza, e=1.0):
    """El alfa (0–1) de la sombra de esas capas en t. `fuerza(capa)` = cuánto oscurece la suya (0 = nada). `e`: dibujada a esa escala (w, h ya lo están)."""
    import render_sin_resolve as RSR
    from PIL import Image
    out = np.zeros((h, w), np.float32)
    for c in capas:
        k = fuerza(c) * RSR._fuerza(c, t) if c['t0'] <= t < c['t1'] and c.get('tipo') != 'emoji' else 0.0
        if k <= 0.0:
            continue
        if '_sombra' not in c:
            c['_sombra'] = _huella_de_letra(tinta(c), _em(c))
        s, p = c['_sombra']
        x, y = int(c['x']) - p, int(c['y']) - p
        if e != 1.0:
            if '_chica' not in c:
                x0, y0 = int(np.floor(x * e)), int(np.floor(y * e))
                tam = max(1, int(np.ceil(s.shape[1] * e)) + 1), max(1, int(np.ceil(s.shape[0] * e)) + 1)
                caja = ((x0 / e - x), (y0 / e - y), (x0 + tam[0]) / e - x, (y0 + tam[1]) / e - y)
                ancha = np.pad(s, 4)                              # (para que la escala caiga en su sitio aunque el borde no sea entero)
                c['_chica'] = np.asarray(Image.fromarray(ancha).transform(tam, Image.EXTENT, tuple(v + 4 for v in caja), Image.BILINEAR), np.float32), x0, y0
            s, x, y = c['_chica']
        q = max(0.0, min(1.0, (t - c['t0']) / c['entrada'])) if c.get('sube') and c.get('entrada') else 1.0
        _sumar(out, s * k, x, y + int(round((c.get('sube') or 0) * e * (1.0 - q) ** 2)))
    return out


def _oscurecer(foto, s):
    out, ys = foto.copy(), np.flatnonzero(s.max(axis=1) > 0.004)
    if len(ys):
        a, b = ys[0], ys[-1] + 1
        f = s[a:b, :, None]
        out[a:b] = np.clip(foto[a:b] * (1.0 - f) + np.array(TINTE, np.float32) * f + 0.5, 0, 255).astype(np.uint8)
    return out


def _grabar(ruta, cuadros, W, H, fps):
    """Un ProRes 4444 de un solo color (TINTE) en el que solo cambia el alfa: se convierte el color una vez y cada cuadro es su plano de alfa."""
    import av
    import render_sin_resolve as RSR
    from PIL import Image
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp, uno, n = ruta.with_name(f'{ruta.stem}_{os.getpid()}_{threading.get_ident()}.tmp.mov'), np.zeros((H, W, 4), np.uint8), 0
    uno[...] = TINTE + (255,)
    with av.open(str(tmp), 'w') as o:
        vs, _n, formato = RSR._abrir_codificador_alfa(o, fps, W, H)
        fijos = list(RSR.planos_yuva10(uno)) if formato else None
        for s in cuadros:
            a = np.clip(s * 255.0 + 0.5, 0, 255).astype(np.uint8)
            if a.shape != (H, W):
                a = np.asarray(Image.fromarray(a).resize((W, H), Image.BILINEAR))
            if formato:
                nf = RSR._cuadro_yuva10(fijos[:3] + [((a.astype(np.uint32) * 1023 + 127) // 255).astype(np.uint16)], W, H)
            else:
                uno[..., 3] = a
                nf = av.VideoFrame.from_ndarray(uno, format='rgba')
            nf.pts, nf.time_base, n = n, 1 / fps, n + 1
            for p in vs.encode(nf):
                o.mux(p)
        for p in vs.encode(None):
            o.mux(p)
    try:
        tmp.replace(ruta)
    except OSError:                                                            # (otro GO la dejó hecha y la tiene abierta: es la misma)
        tmp.unlink(missing_ok=True)


# ------------------------------------------------------------------------------------------------------------------------------ leer el video de corrido
def _chico(fr, w, h, formato):
    """Un fotograma de PyAV ya a w × h (bilineal rápido: para medir sobra, y el bicúbico de 10 bits costaba 40 ms de procesador por cuadro)."""
    from av.video.reformatter import Interpolation
    return fr.reformat(width=w, height=h, format=formato, interpolation=Interpolation.FAST_BILINEAR).to_ndarray()


def fotogramas(video, ts, w, h):
    """[(t, RGB w×h)] de esos segundos (ordenados), leyendo el video una sola vez y derecho (los del móvil giran)."""
    import av
    import render_sin_resolve as RSR
    from PIL import Image
    ts = sorted(ts)
    with av.open(str(video)) as c:
        v = c.streams.video[0]
        v.codec_context.thread_type = 'AUTO'
        derecho, inicio, k = RSR.LectorRGB(v), float((v.start_time or 0) * v.time_base), 0
        medio, ultimo, saltado = 0.5 / float(v.average_rate or 30), None, -1
        for fr in c.decode(v):
            if fr.time is None:
                continue
            t = float(fr.time) - inicio
            if k < len(ts) and ts[k] - t > 2.5 and saltado != k:                # (lejos del siguiente: saltar es más barato que leer; una vez por salto)
                c.seek(int((ts[k] - 0.3 + inicio) / v.time_base), stream=v)
                ultimo, saltado = None, k
                continue
            while k < len(ts) and t >= ts[k] - medio:
                if ultimo is None or ultimo[0] is not fr:
                    ultimo = (fr, _chico(fr, w, h, 'rgb24') if not derecho.hdr and not int(getattr(fr, 'rotation', 0) or 0) % 360 else
                              np.asarray(Image.fromarray(derecho(fr)).resize((w, h), Image.BILINEAR)))
                yield ts[k], ultimo[1]
                k += 1
            if k >= len(ts):
                return


class _Salta:
    """Un clip de la PRO (ProRes: cada fotograma se lee solo) del que se miran tres o cuatro instantes: va directo a cada uno, sin leer lo de en medio."""

    def __init__(self, c, w, h):
        self.c, self.w, self.h, self.cont = c, w, h, None

    def en(self, t):
        import av
        import edicion_pro_fuera as FUERA
        try:
            if self.cont is None:
                self.cont = av.open(str(self.c['ruta']))
            v = self.cont.streams.video[0]
            local = max(0.0, t - self.c['t0'] + self.c['desde'])
            self.cont.seek(int(local / v.time_base), stream=v)
            ultimo = None
            for fr in self.cont.decode(v):
                ultimo = fr
                if float(fr.time or 0.0) >= local - 0.5 / float(v.average_rate or 30):
                    break
            if ultimo is None:
                return None
            a = _chico(ultimo, self.w, self.h, 'rgba')
        except Exception:
            return None
        if self.c.get('dx') or self.c.get('dy'):
            a = FUERA.correr(a, self.c.get('dx', 0.0), self.c.get('dy', 0.0))
        if self.c.get('persona'):
            a = a[..., 3].copy()
            if self.c.get('recorte'):
                a[int(round(self.h * (1.0 - self.c['recorte'] / float(ultimo.height)))):] = 0
        return a

    def cerrar(self):
        if self.cont is not None:
            self.cont.close()
            self.cont = None


# ------------------------------------------------------------------------------------------------------------------------------ medir y arreglar
def _tipo_de(pack):
    return {'tipo': {'Kinetic': 'kinetic', 'Referencia': 'guion', 'Tema6': 'guion'}.get(pack, 'viral'), 'pack': pack}


def _suyas(capas, cue):
    a, b = float(cue.get('start') or 0) - 0.06, float(cue.get('end') or 0)
    return [c for c in capas if a <= c['t0'] < b and c['t1'] <= b + 0.6]


def arreglar(pro, video, medidas, cues, estilo, mover=False, emoji_arriba=True, entero=True, en_el_cuadro=False, caras_de=None, tope_s=None):
    """Mide todos los bloques y añade a `pro.clips` la sombra de los que no se leen. `mover`: además puede correr (pro.mover) el que ni con la sombra llega.
    `entero`: los clips al tamaño del video (Premiere y Resolve los colocan tal cual); en el MP4 basta con el de medir. `tope_s`: si medir pasa de ahí, lo deja."""
    import edicion_pro as EP
    import edicion_pro_fuera as FUERA
    import render_sin_resolve as RSR
    t_ini = time.time()
    W, H, fps = int(medidas['ancho']), int(medidas['alto']), float(medidas['fps'] or 30.0)
    k = min(1.0, LADO / float(max(W, H)))
    w, h = int(W * k) // 2 * 2, int(H * k) // 2 * 2
    informe = {'bloques': 0, 'mal': 0, 'arreglados': 0, 'movidos': 0, 'antes': None, 'despues': None, 'filas': [], 'segundos': 0.0}
    cues = [c for c in cues or [] if float(c.get('end') or 0) > float(c.get('start') or 0) and not any(a <= float(c['start']) + 0.02 < b for a, b in pro.quitar)][:MAX_BLOQUES]
    unis = [c for c in pro.clips if c['z'] == FUERA.ORDEN['subs'] and not c.get('persona') and not c.get('luz')]
    if not cues and not unis:
        return informe
    chico = FUERA.Pro()
    chico.mover = [(a, b, s * k, l * k) for a, b, s, l in pro.mover]
    capas = FUERA.ajustar(RSR.preparar(cues, w, h, emoji_arriba=emoji_arriba, estilo=estilo, en_el_cuadro=en_el_cuadro), chico) if cues else []
    bloques = [{'t0': float(c['start']), 't1': float(c['end']), 'capas': _suyas(capas, c), 'clip': None} for c in cues]
    bloques += [{'t0': c['t0'], 't1': c['t1'], 'capas': [], 'clip': c} for c in unis]
    bloques = [b for b in bloques if b['capas'] or b['clip']]
    pedidos = {}
    for n, b in enumerate(bloques):
        b.update(n=n, vistas=[], f=0.0)
        for q in INSTANTES_CLIP if b['clip'] else INSTANTES:
            t = round(min(b['t0'] + q * (b['t1'] - b['t0']), float(medidas['duracion']) - 0.05), 3)
            if not any(x is b for x in pedidos.setdefault(t, [])):     # (un bloque que acaba con el video: sus instantes caen en el mismo, y dos veces rompía la medida)
                pedidos[t].append(b)
    lectores = [_Salta(c, w, h) for c in pro.clips if not c.get('luz')]
    try:
        for t, foto in fotogramas(video, list(pedidos), w, h):
            if tope_s and time.time() - t_ini > tope_s:
                informe['cortado'] = True
                break
            base = np.array(FUERA.base(pro, foto, t))
            debajo, encima = [], []
            for lee in lectores:
                if lee.c['t0'] - 1e-4 <= t < lee.c['t1']:
                    a = lee.en(t)
                    if a is not None:
                        (encima if lee.c['encima'] else debajo).append((lee.c, a))
            for b in pedidos[t]:
                antes_de = [a for c, a in debajo if c is not b['clip']]
                fondo = base.copy()
                for a in antes_de:
                    FUERA.Capas.poner(fondo, a, base)
                tapado = np.zeros((h, w), bool)
                for _c, a in encima:
                    tapado |= (a if a.ndim == 2 else a[..., 3]) > 120
                suyo = next((a for c, a in debajo if c is b['clip']), None)
                b['vistas'].append({'t': t, 'fondo': fondo, 'tapado': tapado, 'rgba': suyo.copy() if suyo is not None else None})
            for b in pedidos[t]:
                v = b['vistas'][-1]
                v['antes'] = _mirar(b, v, 0.0, w, h)
                v['peor'] = max((x['falta'] for x in v['antes']), default=0.0)
                for otra in sorted(b['vistas'], key=lambda x: -x['peor'])[2:] + ([v] if not v['peor'] else []):
                    otra['fondo'] = otra['tapado'] = otra['rgba'] = None              # (se queda con los dos instantes peores: memoria)
    finally:
        for lee in lectores:
            lee.cerrar()
    for b in bloques:
        medidas_ = [x for v in b['vistas'] for x in v.get('antes') or []]
        if not medidas_:
            continue
        informe['bloques'] += 1
        b['antes'] = min(medidas_, key=lambda x: x['razon'] / x['pide'])
        b['despues'] = b['antes']
        if any(x['falta'] for x in medidas_):
            informe['mal'] += 1
            _buscar_fuerza(b, w, h)
            if mover and b['f'] >= FUERZA_MAX and b['despues']['razon'] < b['despues']['pide'] and b['capas']:
                _correr_bloque(b, pro, w, h, k, caras_de)
                informe['movidos'] += bool(b.get('subir'))
            informe['arreglados'] += b['despues']['razon'] >= b['despues']['pide'] - 0.05
    _sombras_a_clips(pro, [b for b in bloques if b['f'] > 0], video, w, h, W, H, fps, entero, EP)
    con = [b for b in bloques if b.get('antes')]
    if con:
        informe['antes'], informe['despues'] = min(b['antes']['razon'] for b in con), min(b['despues']['razon'] for b in con)
    informe['filas'] = [{'t': round(b['t0'], 2), 'antes': b['antes']['razon'], 'despues': b['despues']['razon'], 'pide': b['despues']['pide'], 'fuerza': round(b['f'], 2)} for b in con]
    informe['segundos'] = round(time.time() - t_ini, 1)
    return informe


def _mirar(b, v, f, w, h, dy=0):
    """El contraste de ese bloque en ese instante con la sombra a fuerza `f` (y el bloque corrido `dy` píxeles)."""
    import edicion_pro_fuera as FUERA
    import render_sin_resolve as RSR
    if v['fondo'] is None:
        return v['antes']
    if b['clip'] is not None:
        if v['rgba'] is None:
            return []
        foto = _oscurecer(v['fondo'], f * _sombra_de_clip(v['rgba'])) if f else v['fondo'].copy()
        FUERA.Capas.poner(foto, v['rgba'], foto)
        return medir_clip(foto, v['rgba'])
    capas = [dict(c, y=c['y'] + dy) for c in b['capas']] if dy else b['capas']
    foto = _oscurecer(v['fondo'], sombra(capas, v['t'], w, h, lambda c: f)) if f else v['fondo'].copy()
    RSR.componer(foto, capas, v['t'])
    return medir(foto, capas, v['t'], v['tapado'])


def _sombra_de_clip(rgba, opaco=225):
    out, m = np.zeros(rgba.shape[:2], np.float32), _letras_del_clip(rgba, opaco)
    for a, b in _lineas(m):                                                    # (cada línea con la sombra de su tamaño; y solo donde hay letra)
        xs = np.flatnonzero(m[a:b].any(axis=0))
        em = min(0.17, max(0.035, 1.35 * (b - a) / m.shape[1])) * m.shape[1]
        s, p = _huella_de_letra(m[a:b, xs[0]:xs[-1] + 1], em)
        _sumar(out, s, int(xs[0]) - p, int(a) - p)
    return out


def _lineas(m):
    """[(fila, fila)] de cada línea de letras de una mancha."""
    cortes = np.flatnonzero(np.diff(np.concatenate([[0], m.any(axis=1).astype(np.int8), [0]])))
    return list(zip(cortes[::2], cortes[1::2]))


def _peor(b, f, w, h, dy=0):
    todo = [x for v in b['vistas'] if v['fondo'] is not None for x in _mirar(b, v, f, w, h, dy)]
    return min(todo, key=lambda x: x['razon'] / x['pide']) if todo else None


def _buscar_fuerza(b, w, h, dy=0):
    """La sombra más suave con la que el bloque llega a lo que se le pide (o FUERZA_MAX)."""
    falta = max((x['falta'] for v in b['vistas'] if v['fondo'] is not None for x in _mirar(b, v, 0.0, w, h, dy)), default=0.5)
    f = min(FUERZA_MAX, max(0.28, 0.92 * falta))
    for _ in range(6):
        p = _peor(b, f, w, h, dy)
        if p is None or p['razon'] >= p['pide'] * MARGEN or f >= FUERZA_MAX:
            break
        f = min(FUERZA_MAX, f + max(0.07, 0.9 * p['falta'] * (1.0 - f)))
    b['f'], b['despues'] = f, p or b['antes']


def _correr_bloque(b, pro, w, h, k, caras_de):
    """Ni con la sombra más fuerte se lee: el sitio más cercano (hasta un 20 % del alto) donde sí, sin tapar una cara."""
    y0, y1 = min(c['y'] for c in b['capas']), max(c['y'] + c['a'].shape[0] for c in b['capas'])
    caras = [c for v in b['vistas'] if v['fondo'] is not None for c in (caras_de(v['fondo']) if caras_de else [])]
    antes = b['f'], b['despues']
    for paso in range(1, 8):
        for signo in (1, -1):
            dy = int(signo * paso * 0.03 * h)
            if y0 + dy < 0.1 * h or y1 + dy > 0.88 * h or any(c[1] * h < y1 + dy and c[3] * h > y0 + dy for c in caras):
                continue
            _buscar_fuerza(b, w, h, dy)
            if b['despues']['razon'] >= b['despues']['pide']:
                b['subir'] = -dy / k
                b['capas'] = [dict(c, y=c['y'] + dy) for c in b['capas']]
                pro.mover = [(b['t0'], b['t1'], b['subir'] + sum(s for a, z, s, _l in pro.mover if a - 0.05 <= b['t0'] + 0.02 < z),
                              sum(l for a, z, _s, l in pro.mover if a - 0.05 <= b['t0'] + 0.02 < z))] + list(pro.mover)
                return
    b['f'], b['despues'] = antes


def _sombras_a_clips(pro, bloques, video, w, h, W, H, fps, entero, EP):
    """Un clip con alfa por cada tanda de bloques seguidos (y uno por cada clip con sus letras dentro), en la capa «velo»: debajo de los captions."""
    import edicion_pro_fuera as FUERA
    if not bloques:
        return
    e = 1.0 if entero else 0.4                                             # (es una mancha difuminada: a 0,4 no se distingue y se graba seis veces antes)
    SW, SH = (W, H) if entero else (int(w * e) // 2 * 2, int(h * e) // 2 * 2)
    carpeta = Path(EP.CARPETA) / 'sombras'
    fps_v, fps = fps, fps / 2.0 if entero and fps >= 23.0 else fps           # (al tamaño del video, con la mitad de fotogramas: nadie ve una sombra a 15)
    fps_f = Fraction(fps).limit_denominator(1001)
    tope = max(b['t1'] for b in bloques) if fps_v else 0.0
    tandas = []
    for b in sorted((b for b in bloques if b['clip'] is None), key=lambda b: b['t0']):
        if tandas and b['t0'] - tandas[-1][-1]['t1'] < 0.4 and b['t1'] - tandas[-1][0]['t0'] < 20.0:
            tandas[-1].append(b)
        else:
            tandas.append([b])

    def una(tanda):
        ini = int(np.floor(tanda[0]['t0'] * fps + 1e-6))
        n = max(1, int(np.ceil((min(tanda[-1]['t1'], tope) - ini / fps) * fps)))
        clip = tanda[0]['clip']
        firma = json.dumps([str(video), SW, SH, round(fps, 3), ini, n, [[round(b['f'], 3), [[c['x'], c['y'], round(c['t0'], 3), round(c['t1'], 3), int(tinta(c).sum())] for c in b['capas']]] for b in tanda],
                            clip and [clip['ruta'], clip.get('dx'), clip.get('dy')], 7])
        ruta = carpeta / f"sombra_{hashlib.sha1(firma.encode('utf-8')).hexdigest()[:16]}.mov"
        if not (ruta.is_file() and ruta.stat().st_size > 2000):
            if clip is None:
                fuerza = {id(c): b['f'] for b in tanda for c in b['capas']}
                suyas = [c for b in tanda for c in b['capas']]
                cuadros = (sombra(suyas, (ini + j + 0.5) / fps, *((w, h) if entero else (SW, SH)), lambda c: fuerza[id(c)], e) for j in range(n))
            else:
                cuadros = _cuadros_de_clip(clip, ini / fps, n, fps, *((w, h) if entero else (SW, SH)), tanda[0]['f'], 225 if entero else 130)
            _grabar(ruta, cuadros, SW, SH, fps_f)
        return ({'ruta': str(ruta), 't0': ini / fps, 't1': (ini + n) / fps, 'desde': 0.0, 'encima': False, 'z': FUERA.ORDEN['velo'], 'nombre': 'Sombra de lectura', 'texto': '', 'sombra': True})

    from concurrent.futures.thread import ThreadPoolExecutor
    with ThreadPoolExecutor(3, thread_name_prefix='sombras') as grupo:         # (leer y grabar sueltan el GIL)
        pro.clips += list(grupo.map(una, tandas + [[b] for b in bloques if b['clip'] is not None]))
    pro.clips.sort(key=lambda c: (c['z'], c['t0']))


def _cuadros_de_clip(clip, t0, n, fps, w, h, f, opaco):
    """La sombra de cada fotograma del clip. Se lee uno de cada tres (10 por segundo) y entre dos lecturas va lo que tienen las dos: así llega con la letra y
    se va con ella (repitiendo la última, al salir el caption quedaba 0,1 s una mancha sola, como una caja)."""
    cada = max(1, int(round(fps / 10.0)))
    ahora = None
    for j, s in enumerate(_muestras_de_clip(clip, t0, (n + cada - 1) // cada + 1, fps, cada, w, h, f, opaco)):
        if ahora is not None:
            deja = np.minimum(ahora, s)
            for i in range((j - 1) * cada, min(n, j * cada)):
                yield ahora if i % cada == 0 else deja
        ahora = s


def _muestras_de_clip(clip, t0, cuantas, fps, cada, w, h, f, opaco):
    import av
    import edicion_pro_fuera as FUERA
    ultima = np.zeros((h, w), np.float32)
    with av.open(str(clip['ruta'])) as c:
        v = c.streams.video[0]
        suyo = float(v.average_rate or fps)
        paquetes = (p for p in c.demux(v) if p.dts is not None)
        k = -1
        for j in range(cuantas):
            quiero, p = max(0, int((t0 + (j * cada + 0.5) / fps - clip['t0'] + clip['desde']) * suyo)), None
            while k < quiero:                                                  # (los de en medio ni se decodifican)
                q = next(paquetes, None)
                if q is None:
                    break
                p, k = q, k + 1
            for fr in (p.decode() if p is not None else ()):
                a = _chico(fr, w, h, 'rgba')
                if clip.get('dx') or clip.get('dy'):
                    a = FUERA.correr(a, clip.get('dx', 0.0), clip.get('dy', 0.0))
                ultima = f * _sombra_de_clip(a, opaco)
            yield ultima


def en_go(app, pro, video, medidas, mp4, decir=None):
    """MP4 y Premiere, con «Todo por ti» o sin él: la sombra a los captions que no se leen (el estilo del usuario no cambia). Devuelve `pro` (nuevo si no había).
    Se apaga con la preferencia de siempre «temas_mejoras». Un video largo se mide hasta donde dé el tiempo. Nunca lanza."""
    try:
        import ajustes_ui
        import edicion_pro_fuera as FUERA
        import edicion_pro_persona as PE
        import mirada
        import todo_por_ti
        cues, estilo = getattr(app, '_go_cues_render', None), getattr(app, '_go_render_estilo', None)
        prefs = ajustes_ui.leer_prefs()
        if not cues or prefs.get('temas_mejoras', True) is False or not mirada._con_imagen(video):
            return pro
        todo = todo_por_ti.en_marcha()
        if decir:
            decir('Comprobando que los captions se lean…')
        con = pro or FUERA.Pro()
        r = arreglar(con, video, medidas, cues, estilo, mover=bool(todo), emoji_arriba=str(prefs.get('emoji_posicion') or '') != 'abajo', entero=not mp4,
                     caras_de=lambda foto: mirada.cabezas(PE.caras(foto), PE.cuerpos(foto)), tope_s=60.0 if todo else 25.0)
        _contar(r)
        if todo:
            todo['lectura'] = {k: v for k, v in r.items() if k != 'filas'}
        return con if con or con.faltan else pro
    except Exception:
        try:
            import registro
            registro.excepcion(origen='lectura de los captions')
        except Exception:
            pass
        return pro


def para_resolve(plan, video, medidas, pro=None):
    """Los captions que GO ya dejó en el manifiesto: [gráfico para edicion_pro.aplicar] con sus sombras (plan['_clips']). `pro`: lo que la PRO va a poner encima y
    debajo, si ya se armó fuera."""
    import edicion_pro as EP
    import edicion_pro_fuera as FUERA
    pro, fps, salen = pro or FUERA.Pro(), float(medidas['fps']), []
    for _estilo, pack, cues in EP._pistas_manifiesto():
        r = arreglar(pro, video, medidas, cues, _tipo_de(EP._tema(pack)), en_el_cuadro=not any('_diseno' in c for c in cues), tope_s=60.0)
        _contar(r)
    for c in pro.clips:
        if c.get('sombra'):
            salen.append({'capa': 'velo', 'ini': int(round(c['t0'] * fps)), 'archivo': str(EP.OG.ruta_larga(Path(c['ruta']))), 'alfa': True, 'dur': round(c['t1'] - c['t0'], 3),
                          'nombre': 'PRO · Sombra de lectura'})
    return salen


def sombras_neon(clips, base, W, H, fps, total):
    """Lo mismo para el Estilo 1 en el MP4 (kit_neon_mp4), que trae cada caption como un clip: [{'ruta', 't0', 't1'}] de sombras, para ponerlas justo debajo."""
    import edicion_pro_fuera as FUERA
    pro, O = FUERA.Pro(), FUERA.ORDEN
    pro.clips = [{'ruta': str(c.ruta), 't0': float(c.ini), 't1': float(c.fin), 'desde': 0.0, 'encima': c.z >= 6, 'z': O['subs'] if c.z in (4, 5) else O['delante'] if c.z < 4 else O['iconos']}
                 for c in clips]
    r = arreglar(pro, base, {'ancho': W, 'alto': H, 'fps': fps, 'duracion': total}, [], None, entero=False)
    _contar(r)
    return [c for c in pro.clips if c.get('sombra')]


def _contar(r):
    if r.get('mal'):
        try:
            import registro
            registro.info(f"Lectura: {r['mal']} de {r['bloques']} captions se leían mal sobre este video (contraste {r['antes']}:1 el peor); con su sombra, {r['despues']}:1 ({r['segundos']} s).",
                          'lectura')
        except Exception:
            pass


# ------------------------------------------------------------------------------------------------------------------------------ para puntuar los estilos
def nota(video, palabras, pack, duracion, idioma='es', fotos=None, n=6, ancho=None, alto=None):
    """(0–1, contraste mínimo): cuánto costaría leer ese estilo en ese video. 0 = todo se lee solo; 1 = todo pide la sombra más fuerte. `fotos` = {t: imagen} ya leídas
    (se usa la más cercana; se rellena con las que falten, para que el siguiente estilo no lea el video otra vez)."""
    import render_sin_resolve as RSR
    import vista_tema
    estilo = _tipo_de(pack)
    cues = vista_tema.planificar([dict(p) for p in palabras], {}, pack, estilo, idioma, fin_video=duracion, video=str(video), al_video=False)
    cues = [c for c in cues or [] if float(c.get('end') or 0) - float(c.get('start') or 0) > 0.3]
    if not cues:
        return 0.0, None
    elegidos = [cues[int((k + 0.5) * len(cues) / min(n, len(cues)))] for k in range(min(n, len(cues)))]
    esc = min(1.0, LADO / float(max(ancho, alto)))
    w, h = int(ancho * esc) // 2 * 2, int(alto * esc) // 2 * 2
    fotos = {} if fotos is None else fotos
    ts = {id(c): round(float(c['start']) + 0.85 * (float(c['end']) - float(c['start'])), 2) for c in elegidos}
    faltan = [t for t in ts.values() if not any(abs(t - x) < 0.5 for x in fotos)]
    for t, im in fotogramas(video, faltan, w, h):
        fotos[t] = im
    capas, coste, peor = RSR.preparar(elegidos, w, h, estilo=estilo), [], None
    for c in elegidos:
        if not fotos:
            break
        t = ts[id(c)]
        foto = np.array(fotos[min(fotos, key=lambda x: abs(x - t))])
        mias = _suyas(capas, c)
        RSR.componer(foto, mias, t)
        for x in medir(foto, mias, t):
            coste.append(min(1.0, x['falta'] / FUERZA_MAX))
            peor = x['razon'] if peor is None else min(peor, x['razon'])
    return (round(float(np.mean(coste)), 3) if coste else 0.0), peor
