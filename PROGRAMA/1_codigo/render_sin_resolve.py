# CineCaptions · By Cinema Productions
# 1_codigo/render_sin_resolve.py — GO SIN DaVinci Resolve (v5.4.47): el video con los subtítulos de Tema 4 grabados, sus sonidos y emojis, en un MP4.
"""
render_sin_resolve.py
---------------------
Pedido (2026-10-11): «¿puedes hacer que funcione sin DaVinci Resolve?» → si Resolve no está instalado, GO entrega el video con los
subtítulos ya puestos. Los estilos de Resolve son macros de Fusion (Luxe) que solo existen dentro de Resolve; aquí se DIBUJAN con
Pillow a partir del mismo plan (`tema4_planificador.cues_de` → el .guion.json), así que el texto, el tamaño y la posición de cada
palabra son los de Tema 4 en Resolve; la animación es una aproximación medida sobre `TEMA 4.mp4`: cada palabra entra con un fundido
de ~3 fotogramas en su sitio final, halo blanco suave, letras apretadas.

    renderizar(video, cues, salida=None, progreso=None, cancelado=None, emoji_arriba=True) -> {'ok', 'ruta', 'segundos', 'codec', ...}

- Imagen: PyAV decodifica cada fotograma (con la rotación del celular aplicada), se compone el texto solo en el rectángulo de cada
  palabra (numpy) y se codifica en H.264 (libx264; si no, el H.264 del sistema; si no, MPEG-4) con los mismos tiempos del original.
- Sonido: el audio original + los sonidos de cada palabra (`sfx_eventos[].sfx_archivo`, ya con su volumen) mezclados a 48 kHz → AAC.
- Emojis: el PNG de `emojis.ruta_png` encima (o debajo) de la caja del bloque, desde `emoji_ini` hasta que se va el bloque.
- El MP4 se escribe con un nombre temporal y se renombra al final: si se cancela o falla no queda un archivo a medias.
- Vertical: el diseño ocupa el ancho del video (1080×1920 = el de Resolve). Horizontal: el mismo bloque, más grande, en el tercio inferior.
"""
import contextlib
import os
import queue
import sys
import tempfile
import threading
import time
import zlib
from collections import deque
from concurrent.futures.thread import ThreadPoolExecutor      # (Python 3.15: NO desde concurrent.futures, que la da «lazy»: ver CLAUDE.md)
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import guion_captions as GC
import tema4_planificador as T
from archivos_seguros import MARGEN_TEMPORAL, TOPE_RUTA_WIN, carpeta_de_respaldo, nombre_que_cabe, poner_aunque_este_abierto, rutas_largas_permitidas   # v5.88: rutas de más de 260 en Windows

ENTRADA_S = 0.09            # fundido de cada palabra (≈3 fotogramas a 30 fps), medido en TEMA 4.mp4
SALIDA_S = 0.05             # el bloque se va casi de golpe (la frase siguiente lo reemplaza)
HALO = (0.14, 0.7)          # radio del halo blanco (× la letra) e intensidad (comparado con TEMA 4.mp4)
EMOJI_LADO = 150.0          # px del diseño (1080×1920)
HILOS_COMPONER = 0          # v5.84: hilos que componen fotogramas a la vez en `renderizar` (0 = la mitad de los del equipo, de 1 a 6)
EN_ESPERA = 700e6              # v6.14: memoria (bytes) de los fotogramas a medio componer en `renderizar`
EMOJI_HUECO = 24.0
EMOJI_ENTRADA_S = 0.14
SR = 48000                  # audio de salida
HORIZONTAL_ESCALA = 2.4     # en horizontal el bloque se agranda (el diseño es para 9:16): ~31 % del ancho, como un subtítulo
HORIZONTAL_Y = 0.78         # y de la primera línea de base en horizontal (fracción del alto): tercio inferior
# v6.10 (banco de los 9 estilos en MP4): en horizontal, los estilos que su diseño pone bajo (7 al 75 %, 8 al 70 %) caían fuera del cuadro y
# _encajar los metía con solo un 3 % de margen: el texto acababa a ~15 px del borde, bajo la barra y los controles del reproductor. En
# horizontal el margen de arriba y abajo es el de títulos de video (7 %).
HORIZONTAL_MARGEN_Y = 0.07


class Cancelado(Exception):
    pass


# ------------------------------------------------------------------------------------------------------------------ geometría
def encaje(ancho, alto):
    """(escala, dx, dy): de las coordenadas del diseño (1080×1920, las de Resolve) a píxeles de ESTE video."""
    if alto >= ancho * 0.95:
        s = ancho / 1080.0
        return s, 0.0, (alto - 1920.0 * s) / 2.0
    s = alto / 1920.0 * HORIZONTAL_ESCALA
    centro_y = 0.576 * 1920.0                    # la primera línea de base de Tema 4 (57,6 % del alto)
    return s, (ancho - 1080.0 * s) / 2.0, HORIZONTAL_Y * alto - centro_y * s


def _sprite_texto(texto, em, color=None, degradado=None, fuente=None):
    """(rgb float32 HxWx3, alfa float32 HxWx1, x_inicio, linea_de_base, ancho_tinta) de una palabra con su halo (blanca si no se dice otra cosa).
    v5.54 «B · Premium»: color / degradado = los del pack «Tema4» (_roles_tema4: la clave en lima con su degradado, lo demás al 90 %); el halo, de su color.
    v5.55: fuente = (familia, estilo) elegida en «Crea tu estilo» (None = la del Tema 4)."""
    import render_temas as RT
    f = GC._fuente(tuple(fuente) if fuente else T.FUENTE, em)
    if f is None:
        return None
    anchos = [f.getlength(ch) * T.ESPACIADO for ch in texto]
    total = sum(anchos)
    asc, desc = f.getmetrics()
    pad = int(em * 0.5) + 4
    w, h = int(total + 2 * pad + em * 0.25) + 1, int(asc + desc + 2 * pad) + 1
    masc = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(masc)
    x, base = float(pad), float(pad + asc)
    for ch, a in zip(texto, anchos):
        d.text((x, base), ch, font=f, fill=255, anchor='ls')
        x += a
    color = color or (1.0, 1.0, 1.0)
    color_halo = min(degradado, key=lambda pc: abs(float(pc[0]) - 0.5))[1] if degradado else color
    halo = masc.filter(ImageFilter.GaussianBlur(max(1.5, em * HALO[0]))).point(lambda v: int(v * HALO[1]))
    capa = RT._relleno(halo, base, em * 0.72, color=color_halo)
    capa.alpha_composite(RT._relleno(masc, base, em * 0.72, color=color, degradado=degradado))
    arr = np.asarray(capa, dtype=np.float32)
    return arr[..., :3].copy(), arr[..., 3:4] / 255.0, float(pad), base, total


_ROLES_T4 = {}


def _roles_tema4():
    """{rol: {'color', 'degradado'?}} de la variante del pack «Tema4» (su .variantes.json); {} si no se puede leer (todo blanco, como antes)."""
    if 'r' not in _ROLES_T4:
        try:
            import render_temas as RT
            _ROLES_T4['r'] = RT._variantes('Tema4').get(1) or {}
        except Exception:
            _ROLES_T4['r'] = {}
    return _ROLES_T4['r']


def _sprite_emoji(ruta, lado):
    try:
        with Image.open(ruta) as im:
            im = im.convert('RGBA')
            k = float(lado) / max(im.size)                  # v5.82: también AGRANDA (thumbnail solo achicaba: en 4K el emoji salía un 15-37 % más pequeño)
            if abs(k - 1.0) > 0.01:
                im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
            arr = np.asarray(im, dtype=np.float32)
        return arr[..., :3].copy(), arr[..., 3:4] / 255.0
    except Exception:
        return None


def _tinta(capas):
    """(x0, y0, x1, y1) de lo que se VE de unas capas (sin el margen transparente de cada sprite), o None."""
    cajas = []
    for c in capas:
        filas = np.where(c['a'][..., 0].max(axis=1) > 0.03)[0]
        cols = np.where(c['a'][..., 0].max(axis=0) > 0.03)[0]
        if len(filas) and len(cols):
            cajas.append((c['x'] + cols[0], c['y'] + filas[0], c['x'] + cols[-1] + 1, c['y'] + filas[-1] + 1))
    if not cajas:
        return None
    return min(b[0] for b in cajas), min(b[1] for b in cajas), max(b[2] for b in cajas), max(b[3] for b in cajas)


def _encajar(hacer, s, dx, dy, ancho, alto, margen=0.03):
    """v5.5.8 (otros temas): las capas de un bloque, reducidas alrededor de su centro si no caben en el cuadro y metidas dentro (en un video
    horizontal una pila alta de Kinetic o VIRAL se salía por abajo). hacer(s, dx, dy) -> capas."""
    capas = hacer(s, dx, dy)
    caja = _tinta(capas)
    if caja is None:
        return capas
    x0, y0, x1, y1 = caja
    mx, my = margen * ancho, (max(margen, HORIZONTAL_MARGEN_Y) if ancho > alto else margen) * alto
    f = min(1.0, (ancho - 2 * mx) / max(1.0, x1 - x0), (alto - 2 * my) / max(1.0, y1 - y0))
    if f < 0.995:
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        capas = hacer(s * f, cx - (cx - dx) * f, cy - (cy - dy) * f)
        caja = _tinta(capas) or caja
        x0, y0, x1, y1 = caja
    mover_x = (mx - x0) if x0 < mx else ((ancho - mx) - x1 if x1 > ancho - mx else 0.0)
    mover_y = (my - y0) if y0 < my else ((alto - my) - y1 if y1 > alto - my else 0.0)
    if mover_x or mover_y:
        for c in capas:
            c['x'] += int(round(mover_x))
            c['y'] += int(round(mover_y))
    return capas


# v6.14: cada palabra dibujada son 16 bytes por píxel (color y alfa en coma flotante): en 4K, ~2 GB por minuto de voz esperando su turno. Al grabar se
# guardan comprimidas (salen de imágenes de 8 bits: no se pierde nada) y solo las que se ven en cada momento están abiertas. (También premiere_textos.)
def _guardar(c):
    a8, rgb8 = np.rint(c['a'][..., 0] * 255.0).astype(np.uint8), np.rint(c['rgb']).astype(np.uint8)
    if not (np.array_equal(a8.astype(np.float32) / 255.0, c['a'][..., 0]) and np.array_equal(rgb8, c['rgb'])):
        return c
    rgb8[a8 == 0] = 0                                          # (donde no pinta nada, el color da igual)
    c = {k: v for k, v in c.items() if k not in ('a', 'rgb', '_px')}
    c['guardada'] = (a8.shape, zlib.compress(a8.tobytes(), 1), zlib.compress(rgb8.tobytes(), 1))
    return c


def _abrir(c):
    if 'guardada' not in c:
        return c
    forma, a, rgb = c['guardada']
    return dict(c, a=np.frombuffer(zlib.decompress(a), np.uint8).reshape(forma + (1,)).astype(np.float32) / 255.0,
                rgb=np.frombuffer(zlib.decompress(rgb), np.uint8).reshape(forma + (3,)).astype(np.float32))


class _Abiertas:
    """Las capas de `preparar(…, guardadas=True)` mientras se graba: `en(t)` = las que se ven en t, en su orden y ya abiertas (un solo hilo; al irse su
    momento se sueltan, y los fotogramas que aún se componen conservan las suyas)."""

    def __init__(self, capas):
        self.capas, self.abiertas = capas, {}

    def en(self, t):
        ven = [n for n, c in enumerate(self.capas) if c['t0'] <= t < c['t1']]
        self.abiertas = {n: self.abiertas.get(n) or _abrir(self.capas[n]) for n in ven}
        return [self.abiertas[n] for n in ven]


def preparar(cues, ancho, alto, emoji_arriba=True, estilo=None, guardadas=False, en_el_cuadro=False):
    """Todo lo que se dibuja, ya rasterizado: [{'rgb','a','x','y','t0','t1','entrada'}] (x, y = esquina superior izquierda).
    estilo (v5.5.8): {'tipo': 'guion'|'kinetic'|'viral', 'pack'}: cualquier tema (render_temas.py); sin él (o con el pack «Tema4»), el Tema 4 de siempre.
    guardadas (v6.14): comprimidas, para grabar un video entero sin llenar la memoria (se usan con _Abiertas).
    en_el_cuadro (v6.14): los cues ya están en fracciones de ESTE cuadro (los de un timeline de Resolve): no se encajan otra vez."""
    s, dx, dy = encaje(ancho, alto)
    if en_el_cuadro:
        s, dx, dy = ancho / 1080.0, 0.0, 0.0
        cues = [dict(c, runs=[dict(r, y=r['y'] * alto / (1920.0 * s)) if isinstance(r.get('y'), (int, float)) else r for r in c.get('runs') or []]) for c in cues or []]
    import fuentes_sistema
    fuentes_sistema.fijar_alfabeto(' '.join(str(r.get('texto') or '') for c in cues or [] for r in c.get('runs') or []))       # v6.13
    otro_tema = bool(estilo) and not (estilo.get('tipo', 'guion') == 'guion' and estilo.get('pack', 'Tema4') == 'Tema4')
    por_rol = {}
    if not otro_tema and estilo and estilo.get('ajustes'):         # v5.55: la letra y los colores de «Crea tu estilo» en el Tema 4 (render_temas los lee él solo)
        import render_temas as RT
        por_rol = RT.ajustes_por_rol(estilo)
    con_letra = any((v or {}).get('fuente') for v in por_rol.values())
    lista = [c.get('_diseno') or c for c in cues or []]        # (el de edicion_pro_fuera, que ya está encajado en el cuadro, lleva el del diseño)
    perdidas = {}                                              # v6.14: {bloque: [(palabra, error)]} lo que no se pudo dibujar

    def de_un_cue(n):
        mias = []
        capas_ = _capas_de_cue(lista[n], s, dx, dy, ancho, alto, emoji_arriba, estilo, otro_tema, por_rol, con_letra, mias)
        perdidas.pop(n, None)
        if mias:
            perdidas[n] = list(dict.fromkeys(mias))            # (_encajar puede dibujar el bloque dos veces)
        return [_guardar(c) for c in capas_] if guardadas else capas_
    # v5.84 (el usuario: «usa el máximo en paralelo»): cada bloque se dibuja en un hilo del grupo (Estilo 5: 19,6 s en un hilo, casi todo numpy y
    # filtros de Pillow, que sueltan el GIL; Estilo 7: 9,6 s en el filtro de máximo del contorno). Cada bloque solo lee lo común y devuelve SUS
    # capas; se juntan en el orden de los bloques y se ordenan igual que antes: las mismas capas en el mismo orden.
    hilos = HILOS_COMPONER or max(1, min(6, (os.cpu_count() or 2) // 2))
    if hilos > 1 and len(lista) > 1:
        with ThreadPoolExecutor(max_workers=min(hilos, len(lista)), thread_name_prefix='capas-mp4') as grupo:
            por_cue = list(grupo.map(de_un_cue, range(len(lista))))
    else:
        por_cue = [de_un_cue(n) for n in range(len(lista))]
    for n in sorted(perdidas):                                 # otra vez, de uno en uno: una punta de memoria o una letra ocupada se pasan
        por_cue[n] = de_un_cue(n)
    if perdidas:
        _avisar_perdidas(perdidas)
    capas = [c for de_cue in por_cue for c in de_cue]
    capas.sort(key=lambda c: c['t0'])
    return capas


_PERDIDAS_DICHAS = set()                 # (la vista de Creativo dibuja sin parar: cada error, una vez por sesión)


def _avisar_perdidas(perdidas):
    palabras = [p for n in sorted(perdidas) for p, _e in perdidas[n] if p.strip()]
    error = next(iter(perdidas.values()))[0][1]
    if error in _PERDIDAS_DICHAS:
        return
    _PERDIDAS_DICHAS.add(error)
    try:
        import registro
        registro.aviso(f"Subtítulos: {len(palabras)} palabra(s) no se pudieron dibujar («{'», «'.join(palabras[:4])}»{'…' if len(palabras) > 4 else ''}).",
                       'subtítulos', detalle=error)
    except Exception:
        pass


def exigir_letras(capas, cues):
    """v6.14: con palabras que dibujar y ninguna dibujada, GO se detiene y lo dice (antes: «Listo» con el video sin subtítulos)."""
    if not capas and any(str(r.get('texto') or '').strip() for c in cues or [] for r in c.get('runs') or []):
        raise RuntimeError('no pude dibujar los subtítulos (¿falta memoria?): cierra otros programas y pulsa GO otra vez')


def _capas_de_cue(cue, s, dx, dy, ancho, alto, emoji_arriba, estilo, otro_tema, por_rol, con_letra, perdidas=None):
    """Las capas de UN bloque (lo que hacía el cuerpo del bucle de `preparar`; v5.84: aparte para dibujar los bloques en paralelo)."""
    capas = []
    if por_rol:
        import render_temas as RT
    ini, fin = float(cue.get('start') or 0.0), float(cue.get('end') or 0.0)
    if fin <= ini:
        return capas
    lineas = []
    if otro_tema:
        import render_temas
        capas += _encajar(lambda s_, dx_, dy_, c=cue: render_temas.capas_de_cue(estilo, c, s_, dx_, dy_, perdidas), s, dx, dy, ancho, alto)
    for r in ([] if otro_tema else cue.get('runs') or []):
        texto = str(r.get('texto') or '').strip()
        if not texto:
            continue
        em = T.EM_BASE * float(r.get('zoom', 1.0)) * s
        d_rol = _roles_tema4().get(r.get('rol')) or _roles_tema4().get('complement') or {}
        degradado = [(float(p), c) for p, c in d_rol['degradado']] if (r.get('rol') == 'main' and d_rol.get('degradado')) else None
        color, fuente, em_tema = d_rol.get('color'), None, em
        aj = por_rol.get('main' if r.get('rol') == 'main' else 'extra') if por_rol else None
        if aj:
            fuente = RT.par_usuario(T.FUENTE, aj) if aj.get('fuente') else None
            if fuente:                                         # la letra elegida no ocupa más que la del tema (no pisa a sus vecinas)
                em *= RT.factor_encaje(T.FUENTE, em, fuente, em, texto)
            if aj.get('color'):
                color, degradado = RT.color_usuario(color or (0.9, 0.9, 0.9), degradado, aj['color'], premium=(r.get('rol') == 'main'))
        sp = _sprite_texto(texto, em, color=color, degradado=degradado, fuente=fuente)
        if sp is None:
            continue
        rgb, a, x_ini, base, total = sp
        cx = dx + float(r['x']) * 1080.0 * s
        cy = dy + float(r['y']) * 1920.0 * s
        izq = cx - total / 2.0 - x_ini
        arriba = cy + T.CENTRO_CAP * em - base
        capas.append({'rgb': rgb, 'a': a, 'x': int(round(izq)), 'y': int(round(arriba)),
                      't0': max(ini, float(r.get('t', ini))), 't1': fin, 'entrada': ENTRADA_S,
                      'tipo': 'tema4', 'rol': r.get('rol'), 'em': em, 'cue_t0': ini,           # (v5.5.10: para animarla en Creativo)
                      # v5.85 (Premiere con textos): la ficha de la palabra; ancla = centro del avance y línea de base, desde la esquina de la capa
                      'espec': dict(txt=texto, par=tuple(fuente or T.FUENTE), em=em, color=color or (1.0, 1.0, 1.0), degradado=degradado,
                                    esp=T.ESPACIADO, halo=HALO, ancla=(x_ini + total / 2.0, base))})
        if con_letra:                                          # v5.55: la línea se recoloca con los huecos del planificador (render_temas.reespaciar)
            an = RT.anchos(T.FUENTE, em_tema, fuente or T.FUENTE, em, texto)
            if an:
                lineas.append((cx, cy, max(1.0, em), an[0], an[1], [capas[-1]]))
    if lineas:
        RT.reespaciar(lineas)
    if cue.get('emoji'):
        try:
            import emojis
            ruta = emojis.ruta_png(cue['emoji'])
        except Exception:
            ruta = None
        lado = EMOJI_LADO * s
        sp = _sprite_emoji(ruta, lado) if ruta else None
        caja = cue.get('caja')
        if sp is not None and isinstance(caja, (list, tuple)) and len(caja) == 2:
            rgb, a = sp
            hh, ww = a.shape[:2]
            if emoji_arriba:
                cy = dy + float(caja[0]) * 1920.0 * s - EMOJI_HUECO * s - hh / 2.0
            else:
                cy = dy + float(caja[1]) * 1920.0 * s + EMOJI_HUECO * s + hh / 2.0
            cx = dx + 540.0 * s
            capas.append({'rgb': rgb, 'a': a, 'x': int(round(cx - ww / 2.0)), 'y': int(round(cy - hh / 2.0)),
                          't0': max(ini, float(cue.get('emoji_ini') or ini)), 't1': fin, 'entrada': EMOJI_ENTRADA_S,
                          'tipo': 'emoji', 'em': lado, 'cue_t0': ini})
    return capas


def _fuerza(c, t):
    """0..1: cuánto se ve la capa en el instante t (fundido de entrada suave y salida corta)."""
    if t < c['t0'] or t >= c['t1']:
        return 0.0
    k = min(1.0, (t - c['t0']) / c['entrada']) if c['entrada'] > 0 else 1.0
    k = k * k * (3.0 - 2.0 * k)
    if SALIDA_S > 0 and not c.get('seco'):                      # (v5.76: un estado del Tema 5 que reemplaza el siguiente se va de golpe)
        k *= min(1.0, (c['t1'] - t) / SALIDA_S)
    return k


def _pixeles(c):
    """v6.12: (filas, columnas, alfa, color) SOLO de los píxeles de la capa que pintan algo (en un texto con su halo, ~12 %); None si son casi todos.
    Se calcula una vez por capa. Donde el alfa es 0, componer dejaba el píxel como estaba: saltárselo da el mismo resultado, exacto."""
    px = c.get('_px')
    if px is None:
        ys, xs = np.nonzero(c['a'][..., 0] > 0)
        px = c['_px'] = (ys, xs, c['a'][ys, xs], c['rgb'][ys, xs]) if ys.size < 0.5 * c['a'][..., 0].size else ()
    return px or None


def componer(arr, capas, t):
    """Dibuja sobre `arr` (HxWx3 uint8, se modifica) las capas visibles en t. Devuelve cuántas se dibujaron."""
    alto, ancho = arr.shape[:2]
    n = 0
    for c in capas:
        if c['t0'] > t:
            break
        k = _fuerza(c, t)
        if k <= 0.0:
            continue
        h, w = c['a'].shape[:2]
        cy = c['y']
        if c.get('sube') and c['entrada'] > 0 and t - c['t0'] < c['entrada']:     # (otros temas) entra subiendo un poco
            q = max(0.0, min(1.0, (t - c['t0']) / c['entrada']))
            cy += int(round(c['sube'] * (1.0 - q) ** 2))
        x0, y0 = max(0, c['x']), max(0, cy)
        x1, y1 = min(ancho, c['x'] + w), min(alto, cy + h)
        if x1 <= x0 or y1 <= y0:
            continue
        n += 1
        px = _pixeles(c) if arr.flags.c_contiguous else None
        if px is not None:
            ys, xs, a, rgb = px
            if x1 - x0 < w or y1 - y0 < h:                # (se sale del cuadro: solo lo que cae dentro)
                dentro = (ys >= y0 - cy) & (ys < y1 - cy) & (xs >= x0 - c['x']) & (xs < x1 - c['x'])
                ys, xs, a, rgb = ys[dentro], xs[dentro], a[dentro], rgb[dentro]
            donde = (ys + cy) * ancho + (xs + c['x'])
            plano = arr.reshape(-1, 3)
            reg = plano.take(donde, axis=0).astype(np.float32)
            reg += (rgb - reg) * (a * k)
            plano[donde] = np.clip(reg + 0.5, 0, 255).astype(np.uint8)
            continue
        sx, sy = x0 - c['x'], y0 - cy
        a = c['a'][sy:sy + (y1 - y0), sx:sx + (x1 - x0)] * k
        reg = arr[y0:y1, x0:x1].astype(np.float32)
        reg += (c['rgb'][sy:sy + (y1 - y0), sx:sx + (x1 - x0)] - reg) * a
        arr[y0:y1, x0:x1] = np.clip(reg + 0.5, 0, 255).astype(np.uint8)
    return n


# ------------------------------------------------------------------------------------------------------------------ sonido
def eventos_sfx(cues):
    """[(t, ruta)] de los sonidos de cada palabra (`sfx_eventos[].sfx_archivo`): los que se mezclan en el MP4 y los que GO pone en Premiere."""
    return [(float(ev.get('t') or 0.0), ev.get('sfx_archivo') or ev.get('sfx_original'))
            for cue in cues or [] for ev in (cue.get('sfx_eventos') or []) if ev.get('sfx_archivo') or ev.get('sfx_original')]


def con_sonido(cues, res):
    """v6.15: los cues con los sonidos que diseñó la biblioteca en lugar de los suyos y con la música del video, marcada ('musica'). `res`: lo que devuelve
    sonido_skill.preparar. Sin diseño, los cues tal cual."""
    def vale(e):
        return e.get('archivo') and e.get('ini') is not None and Path(e['archivo']).is_file()
    res = res or {}
    eventos = [{'t': float(e['ini']), 'sfx_archivo': e['archivo']} for e in (res.get('sfx') or {}).get('eventos') or [] if vale(e)]
    musica = [{'t': float(e['ini']), 'sfx_archivo': e['archivo'], 'musica': True} for e in ((res.get('capas') or {}).get('musica') or {}).get('plan') or [] if vale(e)]
    if not cues or not (eventos or musica):
        return cues
    nuevos = [dict(c, sfx_eventos=[] if eventos else list(c.get('sfx_eventos') or [])) for c in cues]
    nuevos[0]['sfx_eventos'] += eventos + musica               # (eventos_sfx los junta todos: el bloque no importa)
    return nuevos


def musica_de(cues):
    """[(t, ruta)] de la música que viaja en los cues (la de «Todo por ti»): en el proyecto editable va sola en su pista."""
    return [(float(ev.get('t') or 0.0), ev['sfx_archivo']) for cue in cues or [] for ev in (cue.get('sfx_eventos') or []) if ev.get('musica') and ev.get('sfx_archivo')]


def _leer_audio(ruta):
    """Audio de un archivo como float32 (2, N) a 48 kHz; None si no tiene."""
    import av
    try:
        cont = av.open(str(ruta))
    except Exception:
        return None
    try:
        if not cont.streams.audio:
            return None
        rs = av.AudioResampler(format='fltp', layout='stereo', rate=SR)
        trozos = []
        for fr in cont.decode(cont.streams.audio[0]):
            for o in rs.resample(fr):
                trozos.append(o.to_ndarray())
        for o in rs.resample(None):
            trozos.append(o.to_ndarray())
        if not trozos:
            return None
        # (v6.14: a propósito NO se suma el «empieza en» que declara el archivo: en un WebM real decía 0,157 s y era mentira; comprobado con los
        #  labios en tres «p» —cerrados justo en el silencio de la primera muestra en adelante—. La muestra 0 va con el cuadro 0.)
        return np.concatenate(trozos, axis=1).astype(np.float32)
    except Exception:
        return None
    finally:
        cont.close()


def mezclar_audio(video, cues, duracion, extra=()):
    """El audio original + los sonidos de cada palabra, (2, N) float32 a 48 kHz, o None si no hay nada que sonar.
    extra (v6.14): [(t, archivo, dur | None)] los de la Edición PRO (edicion_pro_fuera)."""
    import voz_limpia
    base = voz_limpia.para_mp4(video, _leer_audio(video))                      # (v6.14: sin el ruido de fondo, si está encendido y lo hay)
    largo = int(max(duracion, (base.shape[1] / SR) if base is not None else 0.0) * SR) + 1
    eventos = [(t, r, None) for t, r in eventos_sfx(cues)] + list(extra or [])
    if base is None and not eventos:
        return None
    mezcla = np.zeros((2, largo), dtype=np.float32)
    if base is not None:
        mezcla[:, :min(largo, base.shape[1])] += base[:, :largo]
    cache = {}
    for t, ruta, dura in eventos:
        if not ruta or not Path(ruta).is_file():
            continue
        if ruta not in cache:
            cache[ruta] = _leer_audio(ruta)
        s = cache[ruta]
        i = int(round(t * SR))
        if s is None or i >= largo:
            continue
        n = min(s.shape[1], largo - i, int(float(dura) * SR) if dura else largo)
        mezcla[:, i:i + n] += s[:, :n]
    if eventos:                                  # (sin nada añadido, el audio del video sale como era)
        return limitar_pico(mezcla)
    pico = float(np.max(np.abs(mezcla))) if mezcla.size else 0.0
    return mezcla / pico if pico > 1.0 else mezcla


def limitar_pico(mezcla, tope_db=-1.0):
    """v6.14: la mezcla con su pico verdadero ≤ `tope_db` (dBTP) bajando SOLO los instantes que se pasan (5 ms a cada lado). Antes se bajaba el video entero: un
    golpe del gancho a tope dejaba la voz más floja todo el rato."""
    if mezcla is None or not mezcla.size:
        return mezcla
    n, tope = 48, 10.0 ** (tope_db / 20.0) * 0.985             # (bloques de 1 ms; un pelín menos: la estimación entre muestras no es exacta)
    x = np.abs(mezcla).max(axis=0)
    if float(x.max()) <= tope * 0.8:
        return mezcla
    k = np.arange(-8, 8)
    for fase in (0.25, 0.5, 0.75):                              # el pico entre dos muestras (4× con un sinc enventanado)
        d = k + 1 - fase
        h = np.sinc(d) * np.cos(np.pi * d / 18.0) ** 2
        for canal in mezcla:
            np.maximum(x, np.abs(np.convolve(canal, h / h.sum(), 'same')), out=x)
    m = -(-len(x) // n)
    bloques = np.pad(x, (0, m * n - len(x))).reshape(m, n).max(axis=1)
    g = np.minimum(1.0, tope / np.maximum(bloques, 1e-9))
    if float(g.min()) >= 1.0:
        return mezcla
    r = 5
    ancho = np.pad(g, r, mode='edge')
    minimo = np.min(np.stack([ancho[i:i + m] for i in range(2 * r + 1)]), axis=0)
    suave = np.convolve(np.pad(minimo, r, mode='edge'), np.ones(2 * r + 1) / (2 * r + 1), 'valid')      # (nunca por encima de lo que pide cada bloque)
    curva = np.interp(np.arange(len(x)), (np.arange(m) + 0.5) * n, suave)
    return (mezcla * curva).astype(np.float32)


# ------------------------------------------------------------------------------------------------------------------ video
LADO_LUT = 65


def _tabla_hdr(trc):
    """El .cube (tabla de color 3D) que pasa HLG (trc 18) o PQ (16) en BT.2020 a la imagen normal BT.709: el blanco de referencia (203 nits, BT.2408) y lo
    que hay por debajo se quedan como están; lo que brilla más (hasta 1000 nits) se recoge sin quemarse ni cambiar de tono."""
    ruta = Path(tempfile.gettempdir()) / f'cinecaptions_hdr_{trc}_1.cube'
    if ruta.is_file() and ruta.stat().st_size > 1_000_000:
        return ruta
    v = np.linspace(0.0, 1.0, LADO_LUT)
    if trc == 18:
        e = np.where(v <= 0.5, v * v / 3.0, (np.exp((v - 0.55991073) / 0.17883277) + 0.28466892) / 12.0)
        luz = np.stack(np.meshgrid(e, e, e, indexing='ij'), -1)
        luz = luz * (1000.0 / 203.0) * np.maximum(luz @ np.array([0.2627, 0.6780, 0.0593]), 1e-9)[..., None] ** 0.2
    else:
        p = v ** (32.0 / 2523.0)
        e = (np.maximum(p - 3424 / 4096, 0.0) / (2413 / 128 - 2392 / 128 * p)) ** (16384 / 2610) * (10000.0 / 203.0)
        luz = np.stack(np.meshgrid(e, e, e, indexing='ij'), -1)
    luz = np.maximum(luz @ np.array([[1.660491, -0.587641, -0.072850], [-0.124550, 1.132900, -0.008349], [-0.018151, -0.100579, 1.118730]]).T, 0.0)
    tope, codo = 1000.0 / 203.0, 0.6
    mayor = luz.max(-1, keepdims=True)
    d, ancho_d, resto = np.maximum(np.minimum(mayor, tope) - codo, 0.0), tope - codo, 1.0 - codo
    c = resto * ancho_d / (ancho_d - resto)
    luz = luz * (np.minimum(mayor, codo) + resto * d * (ancho_d + c) / (ancho_d * (d + c))) / np.maximum(mayor, 1e-9)
    cubo = np.clip(luz, 0.0, 1.0) ** (1.0 / 2.4)
    fd, tmp = tempfile.mkstemp(prefix='cinecaptions_hdr_', suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='ascii') as f:
        f.write(f'LUT_3D_SIZE {LADO_LUT}\n')
        np.savetxt(f, cubo.transpose(2, 1, 0, 3).reshape(-1, 3), fmt='%.5f')       # (en un .cube el rojo es el que cambia más rápido)
    try:
        os.replace(tmp, ruta)
    except OSError:                                            # (otro CineCaptions la está leyendo)
        return tmp
    return ruta


def _redondeo():
    import av
    INT = av.video.reformatter.Interpolation
    return INT.BILINEAR | INT.ACCURATE_RND | INT.FULL_CHR_H_INT


class LectorRGB:
    """v6.14: un fotograma de PyAV → RGB de 8 bits DERECHO (con el giro del celular aplicado). Un video HDR (HLG de iPhone, PQ) se pasa a color normal
    antes de quedarse en 8 bits: sin eso el MP4 salía apagado y verdoso. Un solo hilo."""

    def __init__(self, vin):
        self.trc = int(vin.codec_context.color_trc or 2)
        self.hdr, self.grafo, self.medida = self.trc in (16, 18), None, None

    def _a_sdr(self, fr):
        import av
        if self.medida != (fr.width, fr.height):
            g = av.filter.Graph()
            ent = g.add_buffer(width=fr.width, height=fr.height, format=av.VideoFormat('gbrp10le'), time_base=fr.time_base or Fraction(1, 1000))
            lut, sal = g.add('lut3d', file=str(_tabla_hdr(self.trc)), interp='tetrahedral'), g.add('buffersink')
            ent.link_to(lut)
            lut.link_to(sal)
            g.configure()
            self.grafo, self.medida = g, (fr.width, fr.height)
        self.grafo.push(fr.reformat(format='gbrp10le'))
        return self.grafo.pull()

    def __call__(self, fr):
        rot, img = int(getattr(fr, 'rotation', 0) or 0), fr
        if self.hdr:
            try:
                img = self._a_sdr(fr)
            except Exception:                                  # (sin el filtro: como antes, y se sabe por qué)
                self.hdr = False
                try:
                    import registro
                    registro.excepcion(origen='video sin editores · color HDR')
                except Exception:
                    pass
        import rotacion_video as RV
        de = RV.sin_matriz(fr) if img is fr else {}                                     # (un video HD sin etiqueta de color es BT.709)
        arr = img.reformat(format='rgb24', interpolation=_redondeo(), **de).to_ndarray()     # (sin redondear bien, cada GO oscurecía la imagen 1 nivel)
        if rot % 360:
            arr = np.ascontiguousarray(np.rot90(arr, k=int(round(rot / 90.0)) % 4))
        return arr


class _Video709:
    """El flujo de video del MP4, con sus fotogramas RGB pasados a yuv420p con la matriz BT.709 y el archivo etiquetado así. Antes se pasaban con la de
    BT.601 y sin etiqueta: el reproductor los lee como BT.709 y los colores se corrían (un rojo #FF0000 se veía #FF1700; la piel, más rojiza)."""

    def __init__(self, vs):
        self.vs, self.codec_context = vs, vs.codec_context
        for clave in ('color_primaries', 'color_trc', 'colorspace', 'color_range'):
            try:
                setattr(self.codec_context, clave, 1)          # BT.709, rango limitado
            except Exception:
                pass

    @staticmethod
    def convertir(nf):
        import av
        if nf is None or not nf.format.name.startswith('rgb'):
            return nf
        CR = av.video.reformatter.ColorRange
        return nf.reformat(format='yuv420p', dst_colorspace=av.video.reformatter.Colorspace.ITU709, src_color_range=CR.JPEG, dst_color_range=CR.MPEG)

    def encode(self, nf=None):
        return self.vs.encode(self.convertir(nf))


def _abrir_codificador(out, fps, ancho, alto):
    """El primer H.264 que funcione en este equipo (libx264 viene con PyAV), o MPEG-4. Se le dan fotogramas RGB (_Video709)."""
    import av
    for nombre, opciones in (('libx264', {'crf': '18', 'preset': 'veryfast'}),
                             ('h264_videotoolbox', {}), ('h264_mf', {}), ('mpeg4', {})):
        try:
            av.codec.Codec(nombre, 'w')
        except Exception:
            continue
        try:
            vs = out.add_stream(nombre, rate=fps)
            vs.codec_context.width, vs.codec_context.height = ancho, alto
            vs.codec_context.pix_fmt = 'yuv420p'
            if opciones:
                vs.codec_context.options = opciones
            else:                                               # v5.82: 14 Mbps a 1080×1920, crece con los píxeles (4K: 56 Mbps; antes 14 fijo)
                vs.codec_context.bit_rate = int(14_000_000 * max(1.0, (ancho * alto) / float(1080 * 1920)))
            return _Video709(vs), nombre
        except Exception:
            continue
    raise RuntimeError('no hay ningún codificador de video H.264 ni MPEG-4 en este equipo')


FONDO_SOLO_AUDIO = ((14, 22, 40), (4, 7, 14))     # v5.70: arriba / abajo del degradado (el azul noche de la interfaz hacia negro)


def fondo_solo_audio(ancho=1080, alto=1920):
    """El fotograma de un audio suelto (rgb, alto×ancho): un degradado vertical oscuro con un brillo suave al centro, para que los captions
    (blancos) se lean como en un video."""
    y = np.linspace(0.0, 1.0, alto, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, ancho, dtype=np.float32)[None, :]
    a, b = (np.array(c, dtype=np.float32) for c in FONDO_SOLO_AUDIO)
    base = a[None, None, :] * (1.0 - y[..., None]) + b[None, None, :] * y[..., None]
    brillo = np.exp(-((x ** 2) / 0.5 + ((y - 0.45) ** 2) / 0.08))[..., None] * np.array((10.0, 18.0, 30.0), dtype=np.float32)
    return np.ascontiguousarray(np.clip(base + brillo, 0, 255).astype(np.uint8))


def ruta_de_salida(video):
    """«<video> (CineCaptions).mp4» junto al original (si ya existe: «… 2», «… 3»…)."""
    video = Path(video)
    for n in range(1, 200):
        sufijo = ' (CineCaptions)' if n == 1 else f' (CineCaptions {n})'
        cand = video.with_name(nombre_que_cabe(video.parent, video.stem, sufijo + '.mp4') + sufijo + '.mp4')
        if not cand.exists():
            return cand
    return video.with_name(nombre_que_cabe(video.parent, video.stem, ' (CineCaptions 1234567890).mp4') + f' (CineCaptions {int(time.time())}).mp4')


def _carpeta_escribible(destino):
    if not rutas_largas_permitidas() and len(str(destino)) + MARGEN_TEMPORAL > TOPE_RUTA_WIN:
        return False                                  # (carpeta tan profunda que ni recortando el nombre cabe: a Videos/Movies)
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        prueba = destino.parent / f'.cinecaptions_prueba_{os.getpid()}'
        prueba.write_bytes(b'')
        prueba.unlink()
        return True
    except OSError:
        return False


def _decir_hdr(trc):
    try:
        import registro
        registro.info(f"Video sin editores: tu video es HDR ({'HLG' if trc == 18 else 'PQ'}); el MP4 sale en color normal, que se ve bien en cualquier pantalla.", 'GO · sin Resolve')
    except Exception:
        pass


def renderizar(video, cues, salida=None, progreso=None, cancelado=None, emoji_arriba=True, estilo=None, pro=None):
    """El MP4 con los subtítulos grabados. `progreso(fraccion, texto)` y `cancelado()` se llaman desde ESTE hilo (correr fuera de la interfaz).
    estilo: el tema (ver preparar); sin él, Tema 4. pro (v6.14): la Edición PRO (edicion_pro_fuera.Pro): sus clips, su zoom y sus sonidos."""
    import av
    t_inicio = time.time()
    video = Path(video)
    capas_pro = None
    destino = Path(salida) if salida else ruta_de_salida(video)
    if not _carpeta_escribible(destino):              # carpeta de solo lectura (un USB protegido, una carpeta del sistema): a Videos/Movies
        destino = ruta_de_salida(carpeta_de_respaldo() / video.name)   # (v6.04: Videos › CineCaptions o, si Windows la protege, Descargas)
    temporal = destino.with_name(f'.~{destino.stem}.{os.getpid()}.mp4')

    def avisar(f, texto=''):
        if progreso:
            try:
                progreso(max(0.0, min(1.0, f)), texto)
            except Exception:
                pass

    def mirar_cancelar():
        if cancelado and cancelado():
            raise Cancelado()

    entrada = av.open(str(video))
    out = None
    try:
        # v5.70 (un cliente: «RuntimeError: el archivo no tiene imagen (¿es solo audio?)»): con un AUDIO suelto (.wav, .mp3…) el MP4 sale en
        # vertical (1080×1920) con un fondo oscuro y los captions del tema encima, como un video de solo voz; antes GO se detenía
        solo_audio = not entrada.streams.video
        vin = None
        if solo_audio:
            fps = Fraction(30, 1)
            tb = Fraction(1, 30)
            inicio_pts = 0
            dur = float(entrada.duration) / 1e6 if entrada.duration else 0.0
            if not dur and entrada.streams.audio:
                a = entrada.streams.audio[0]
                dur = float(a.duration * a.time_base) if a.duration else 0.0
            if dur <= 0.0:
                raise RuntimeError('el archivo no tiene imagen ni una duración que se pueda leer')
            total_cuadros = max(1, int(round(dur * float(fps))))
        else:
            vin = entrada.streams.video[0]
            vin.codec_context.thread_type = 'AUTO'
            tb = vin.time_base
            inicio_pts = vin.start_time or 0
            fps = vin.average_rate or vin.guessed_rate or Fraction(30, 1)
            dur = float(vin.duration * tb) if vin.duration else (float(entrada.duration) / 1e6 if entrada.duration else 0.0)
            total_cuadros = int(vin.frames or 0) or max(1, int(dur * float(fps)))
            derecho = LectorRGB(vin)
            if derecho.hdr:
                _decir_hdr(derecho.trc)

        avisar(0.0, 'Preparando el sonido…')
        mezcla = mezclar_audio(video, cues, dur, extra=pro.sonidos if pro else ())
        mirar_cancelar()

        out = av.open(str(temporal), 'w', format='mp4', options={'movflags': '+faststart'})
        vs = None
        nombre_codec = ''
        capas = None
        aus = None
        if mezcla is not None:
            try:
                aus = out.add_stream('aac', rate=SR, layout='stereo')
            except TypeError:
                aus = out.add_stream('aac', rate=SR)
            aus.codec_context.bit_rate = 192_000
        pos_audio = 0
        bloque_audio = 1024

        def audio_hasta(seg=None):
            """Codifica el audio hasta `seg` segundos (None = todo lo que queda, con el último trozo rellenado de silencio)."""
            nonlocal pos_audio
            if aus is None:
                return
            fin = mezcla.shape[1] if seg is None else min(mezcla.shape[1], int(seg * SR))
            while pos_audio + bloque_audio <= fin or (seg is None and pos_audio < fin):
                trozo = mezcla[:, pos_audio:pos_audio + bloque_audio]
                if trozo.shape[1] < bloque_audio:
                    trozo = np.pad(trozo, ((0, 0), (0, bloque_audio - trozo.shape[1])))
                af = av.AudioFrame.from_ndarray(np.ascontiguousarray(trozo), format='fltp', layout='stereo')
                af.sample_rate = SR
                af.pts = pos_audio
                af.time_base = Fraction(1, SR)
                for p in aus.encode(af):
                    out.mux(p)
                pos_audio += bloque_audio

        avisar(0.02, 'Grabando los subtítulos en el video…')
        n = 0
        ultimo_aviso = 0.0

        def cuadros():
            """(fotograma rgb, pts relativo) del video; con un audio suelto, el fondo de `fondo_solo_audio` una vez por fotograma."""
            if solo_audio:
                fondo = fondo_solo_audio()
                for i in range(total_cuadros):
                    yield fondo.copy(), i
                return
            for fr in entrada.decode(vin):
                yield derecho(fr), ((fr.pts - inicio_pts) if fr.pts is not None else None)

        def adelantados(maximo):
            """v6.12: los mismos fotogramas en el mismo orden, pero leídos por OTRO hilo que va por delante (hasta `maximo` en espera): decodificar
            (~4 s por cada 30 s de 1080p) ya no le quita tiempo al hilo que codifica. El MP4 sale idéntico byte a byte."""
            cola, parar = queue.Queue(maxsize=max(2, maximo)), threading.Event()

            def poner(x):
                while not parar.is_set():
                    try:
                        cola.put(x, timeout=0.2)
                        return True
                    except queue.Full:
                        pass
                return False

            def leer():
                try:
                    for c in cuadros():
                        if not poner((c, None)):
                            return
                    poner((None, None))
                except BaseException as e:                 # (se lanza en el hilo de GO, como cuando se leía allí)
                    poner((None, e))
            hilo = threading.Thread(target=leer, daemon=True, name='leer-mp4')
            hilo.start()
            try:
                while True:
                    c, error = cola.get()
                    if error is not None:
                        raise error
                    if c is None:
                        return
                    yield c
            finally:                                       # (cancelado o con un fallo: el hilo suelta el video antes de que se cierre)
                parar.set()
                hilo.join(timeout=30)

        def hacer_cuadro(arr, pts, i, capas, de_pro=None):
            """Compone los captions sobre un fotograma y lo pasa a VideoFrame (en un hilo del grupo: solo toca SU fotograma; `capas` se lee)."""
            t = float(pts * tb) if pts is not None else i / float(fps)
            if de_pro is not None:                         # v6.14: las pistas de la PRO, como en Resolve: unas bajo los captions y otras encima
                arr = capas_pro.base(arr, t)
                limpio = arr.copy() if any(a.ndim == 2 for a in de_pro[1]) else None       # (la persona «delante» de los captions: ella misma, sin ellos)
                for a in de_pro[0]:
                    capas_pro.poner(arr, a)
            componer(arr, capas, t)
            for a in (de_pro[1] if de_pro is not None else ()):
                capas_pro.poner(arr, a, limpio)
            nf = av.VideoFrame.from_ndarray(arr, format='rgb24')
            if vs.codec_context.pix_fmt == 'yuv420p':
                nf = vs.convertir(nf)                      # v6.12: aquí, en paralelo (encode() lo hacía él, en el hilo que codifica; mismo resultado)
            if pts is not None:
                nf.pts = pts
                nf.time_base = tb
            return nf, t

        def codificar(nf, t):
            nonlocal n, ultimo_aviso
            for p in vs.encode(nf):
                out.mux(p)
            audio_hasta(t + 0.5)
            n += 1
            ahora = time.time()
            if ahora - ultimo_aviso > 0.25:
                ultimo_aviso = ahora
                avisar(0.02 + 0.96 * n / total_cuadros, f'Grabando los subtítulos en el video… {min(99, int(100 * n / total_cuadros))} %')

        # v5.84 (el usuario: «usa el máximo en paralelo para que lo haga más rápido»): decodificar, componer y codificar ya no van uno tras otro
        # en un hilo (medido con el Estilo 2, 24 s: 20 s = 7 codificando + 8,5 componiendo + 2 convirtiendo). Este hilo decodifica y codifica EN
        # ORDEN (el audio, intercalado igual) y un grupo de hilos compone y convierte varios fotogramas a la vez (numpy y FFmpeg sueltan el GIL).
        # Mismo códec, mismos ajustes, mismos fotogramas en el mismo orden: el MP4 sale idéntico (comparado cuadro a cuadro).
        hilos = HILOS_COMPONER or max(1, min(6, (os.cpu_count() or 2) // 2))
        pendientes = deque()
        i_cuadro = 0
        with (ThreadPoolExecutor(max_workers=hilos, thread_name_prefix='componer-mp4') as grupo,
              contextlib.closing(adelantados(hilos)) as fotogramas):
            for arr, pts in fotogramas:
                mirar_cancelar()
                if arr.shape[0] % 2 or arr.shape[1] % 2:          # yuv420p pide lados pares
                    arr = np.ascontiguousarray(arr[:arr.shape[0] // 2 * 2, :arr.shape[1] // 2 * 2])
                if vs is None:
                    alto, ancho = arr.shape[:2]
                    vs, nombre_codec = _abrir_codificador(out, fps, ancho, alto)
                    try:
                        vs.codec_context.time_base = tb
                    except Exception:
                        pass
                    capas = preparar(cues, ancho, alto, emoji_arriba=emoji_arriba, estilo=estilo, guardadas=True)
                    exigir_letras(capas, cues)
                    if pro:
                        import edicion_pro_fuera as FUERA
                        capas, capas_pro = FUERA.ajustar(capas, pro), FUERA.Capas(pro, ancho, alto)
                    capas = _Abiertas(capas)
                    # v6.14: cuántos fotogramas a la vez: a 1080 los de siempre; en 4K (y con clips de la PRO encima) los que caben en EN_ESPERA
                    a_la_vez = max(2, min(2 * hilos, int(EN_ESPERA / (ancho * alto * (4.5 + 4.0 * (capas_pro.a_la_vez if capas_pro else 0))))))
                t = float(pts * tb) if pts is not None else i_cuadro / float(fps)
                pendientes.append(grupo.submit(hacer_cuadro, arr, pts, i_cuadro, capas.en(t), capas_pro.en(t) if capas_pro is not None else None))
                del arr
                i_cuadro += 1
                while pendientes and (len(pendientes) >= a_la_vez or pendientes[0].done()):
                    codificar(*pendientes.popleft().result())
            while pendientes:
                mirar_cancelar()
                codificar(*pendientes.popleft().result())
        if vs is None:
            raise RuntimeError('no pude leer ningún fotograma del video')
        for p in vs.encode(None):
            out.mux(p)
        audio_hasta(None)
        if aus is not None:
            for p in aus.encode(None):
                out.mux(p)
        out.close()
        out = None
        entrada.close()
        destino = poner_aunque_este_abierto(temporal, destino)     # v6.08: con el anterior abierto en Premiere/Resolve, al lado
        avisar(1.0, 'Listo')
        return {'ok': True, 'ruta': str(destino), 'segundos': round(time.time() - t_inicio, 1), 'codec': nombre_codec,
                'cuadros': n, 'con_audio': mezcla is not None, 'solo_audio': solo_audio}
    except Cancelado:
        return {'ok': False, 'cancelado': True, 'ruta': None}
    finally:
        if capas_pro is not None:
            capas_pro.cerrar()
        for c in (out, entrada):
            try:
                if c is not None:
                    c.close()
            except Exception:
                pass
        try:
            if temporal.exists():
                temporal.unlink()
        except OSError:
            pass


# ------------------------------------------------------------------------------------------------------------------ capa para Premiere
def _visibles(capas, t):
    """[(capa, fuerza, y)] de lo que se ve en t (la misma cuenta que componer)."""
    vis = []
    for c in capas:
        if c['t0'] > t:
            break
        k = _fuerza(c, t)
        if k <= 0.0:
            continue
        cy = c['y']
        if c.get('sube') and c['entrada'] > 0 and t - c['t0'] < c['entrada']:
            q = max(0.0, min(1.0, (t - c['t0']) / c['entrada']))
            cy += int(round(c['sube'] * (1.0 - q) ** 2))
        vis.append((c, k, cy))
    return vis


def componer_rgba(arr, visibles):
    """Como componer, sobre un lienzo TRANSPARENTE (HxWx4 uint8: color sin premultiplicar + alfa; se modifica): «encima» de verdad, para
    que lo que se solapa (halo sobre halo, emoji sobre texto) se vea igual que sobre el video."""
    alto, ancho = arr.shape[:2]
    for c, k, cy in visibles:
        h, w = c['a'].shape[:2]
        x0, y0 = max(0, c['x']), max(0, cy)
        x1, y1 = min(ancho, c['x'] + w), min(alto, cy + h)
        if x1 <= x0 or y1 <= y0:
            continue
        sx, sy = x0 - c['x'], y0 - cy
        a = c['a'][sy:sy + (y1 - y0), sx:sx + (x1 - x0)] * k
        reg = arr[y0:y1, x0:x1].astype(np.float32)
        da = reg[..., 3:4] / 255.0
        oa = a + da * (1.0 - a)
        reg[..., :3] = (c['rgb'][sy:sy + (y1 - y0), sx:sx + (x1 - x0)] * a + reg[..., :3] * da * (1.0 - a)) / np.maximum(oa, 1e-6)
        reg[..., 3:4] = oa * 255.0
        arr[y0:y1, x0:x1] = np.clip(reg + 0.5, 0, 255).astype(np.uint8)


def ruta_de_capa(video):
    """«<video> (CineCaptions capa).mov» junto al original (si ya existe: «… capa 2», «… capa 3»…)."""
    video = Path(video)
    for n in range(1, 200):
        resto = (' (CineCaptions capa)' if n == 1 else f' (CineCaptions capa {n})') + '.mov'
        cand = video.with_name(nombre_que_cabe(video.parent, video.stem, resto) + resto)
        if not cand.exists():
            return cand
    return video.with_name(nombre_que_cabe(video.parent, video.stem, ' (CineCaptions capa 1234567890).mov') +
                           f' (CineCaptions capa {int(time.time())}).mov')


def medir_video(ruta):
    """{'ancho', 'alto', 'fps' (Fraction), 'cuadros', 'duracion', 'solo_audio'} del video tal como se VE (con la rotación del celular).
    Lee solo el primer fotograma."""
    import av
    entrada = av.open(str(ruta))
    try:
        if not entrada.streams.video:
            dur = float(entrada.duration) / 1e6 if entrada.duration else 0.0
            if not dur and entrada.streams.audio:
                a = entrada.streams.audio[0]
                dur = float(a.duration * a.time_base) if a.duration else 0.0
            if dur <= 0.0:
                raise RuntimeError('el archivo no tiene imagen ni una duración que se pueda leer')
            return {'ancho': 1080, 'alto': 1920, 'fps': Fraction(30, 1), 'cuadros': max(1, int(round(dur * 30))), 'duracion': dur,
                    'solo_audio': True}
        vin = entrada.streams.video[0]
        tb = vin.time_base
        fps = vin.average_rate or vin.guessed_rate or Fraction(30, 1)
        dur = float(vin.duration * tb) if vin.duration else (float(entrada.duration) / 1e6 if entrada.duration else 0.0)
        ancho, alto = vin.codec_context.width, vin.codec_context.height
        for fr in entrada.decode(vin):
            ancho, alto = fr.width, fr.height
            if int(round(int(getattr(fr, 'rotation', 0) or 0) / 90.0)) % 2:
                ancho, alto = alto, ancho
            break
        cuadros = int(vin.frames or 0) or max(1, int(round(dur * float(fps))))
        return {'ancho': int(ancho), 'alto': int(alto), 'fps': Fraction(fps), 'cuadros': cuadros, 'duracion': dur or cuadros / float(fps),
                'solo_audio': False}
    finally:
        entrada.close()


def medidas_de(video, medidas=None):
    """v5.94: lo mismo que medir_video, pero con `medidas` ({'ancho', 'alto', 'fps', 'duracion'}: las de la secuencia abierta de Premiere,
    cuando `video` es solo el WAV de su audio) no se mira el archivo: los subtítulos van al tamaño y la cadencia de la secuencia."""
    if not medidas:
        return medir_video(video)
    fps = Fraction(float(medidas.get('fps') or 30.0)).limit_denominator(1001)
    dur = float(medidas.get('duracion') or 0.0)
    if dur <= 0.0 or fps <= 0:
        raise RuntimeError('la secuencia no tiene una duración que se pueda leer')
    return {'ancho': int(medidas.get('ancho') or 1080), 'alto': int(medidas.get('alto') or 1920), 'fps': fps,
            'cuadros': max(1, int(round(dur * float(fps)))), 'duracion': dur, 'solo_audio': False}


def planos_yuva10(arr):
    """RGBA uint8 (sin premultiplicar) → los 4 planos de yuva444p10le (uint16) en BT.709 de rango limitado, con numpy. NO con swscale
    (frame.reformat): su conversión por franjas pone alfa 512/1023 en los 8 primeros píxeles de la primera fila de cada franja (medido con
    PyAV 19: 96 píxeles por cuadro a 1080×1920, manchas semitransparentes en el borde izquierdo)."""
    rgb = arr[..., :3].astype(np.float32) * (1.0 / 255.0)
    kr, kb = 0.2126, 0.0722
    y = kr * rgb[..., 0] + (1.0 - kr - kb) * rgb[..., 1] + kb * rgb[..., 2]
    cb = (rgb[..., 2] - y) / (2.0 * (1.0 - kb))
    cr = (rgb[..., 0] - y) / (2.0 * (1.0 - kr))
    return [np.round(64.0 + 876.0 * y).astype(np.uint16), np.round(512.0 + 896.0 * cb).astype(np.uint16),
            np.round(512.0 + 896.0 * cr).astype(np.uint16), np.round(arr[..., 3].astype(np.float32) * (1023.0 / 255.0)).astype(np.uint16)]


def _cuadro_yuva10(planos, ancho, alto):
    import av
    nf = av.VideoFrame(ancho, alto, 'yuva444p10le')
    nf.colorspace, nf.color_range = 1, 1                  # v6.14: ProRes guarda la matriz de CADA cuadro: sin decir BT.709, al leer el clip para el MP4 se tomaba por BT.601 (hasta 23 niveles de error)
    for plano, datos in zip(nf.planes, planos):
        paso = plano.line_size // 2
        if paso == ancho:
            plano.update(datos.tobytes())
        else:
            lleno = np.zeros((alto, paso), dtype=np.uint16)
            lleno[:, :ancho] = datos
            plano.update(lleno.tobytes())
    return nf


def _abrir_codificador_alfa(out, fps, ancho, alto):
    """ProRes 4444 con alfa (Premiere lo lee de serie en Windows y Mac), etiquetado Rec.709; si faltara, QuickTime Animation."""
    import av
    try:
        av.codec.Codec('prores_ks', 'w')
        vs = out.add_stream('prores_ks', rate=fps)
        vs.codec_context.width, vs.codec_context.height = ancho, alto
        vs.codec_context.pix_fmt = 'yuva444p10le'
        vs.codec_context.options = {'profile': '4444', 'vendor': 'apl0'}
        cc = vs.codec_context
        # medido: 48 → 24 ms por fotograma 1080×1920. v6.14: en 4K cada hilo guarda un fotograma de 66 MB (28 hilos: 5 GB): 6 como mucho
        cc.thread_count = 0 if ancho * alto < 4e6 else min(6, os.cpu_count() or 2)
        cc.thread_type = 'AUTO'
        for clave in ('color_primaries', 'color_trc', 'colorspace', 'color_range'):
            try:
                setattr(cc, clave, 1)                    # BT.709, rango limitado: lo que Premiere da por hecho en un ProRes
            except Exception:
                pass
        return vs, 'prores_ks', 'yuva444p10le'
    except Exception:
        vs = out.add_stream('qtrle', rate=fps)
        vs.codec_context.width, vs.codec_context.height = ancho, alto
        vs.codec_context.pix_fmt = 'argb'
        return vs, 'qtrle', None


def renderizar_capa(video, cues, salida=None, progreso=None, cancelado=None, emoji_arriba=True, estilo=None, medidas=None):
    """v5.78 (GO en Adobe Premiere Pro): SOLO los subtítulos del estilo (con sus emojis) sobre TRANSPARENTE, del tamaño, la cadencia y la
    duración del video, en un .mov ProRes 4444 con alfa, para ponerlo en V2 encima del video. Mismo dibujo que renderizar (preparar /
    render_temas). Con un audio suelto: 1080×1920 a 30 fps con el fondo de fondo_solo_audio (opaco), que en Premiere hace de imagen.
    → {'ok', 'ruta', 'ancho', 'alto', 'fps', 'cuadros', 'duracion', 'solo_audio', 'segundos', 'codec'} · {'ok': False, 'cancelado': True}"""
    import av
    t_inicio = time.time()
    video = Path(video)
    destino = Path(salida) if salida else ruta_de_capa(video)
    if not _carpeta_escribible(destino):
        destino = ruta_de_capa(carpeta_de_respaldo() / video.name)     # (v6.04: Videos › CineCaptions o, si Windows la protege, Descargas)
    temporal = destino.with_name(f'.~{destino.stem}.{os.getpid()}.mov')

    def avisar(f, texto=''):
        if progreso:
            try:
                progreso(max(0.0, min(1.0, f)), texto)
            except Exception:
                pass

    m = medidas_de(video, medidas)
    ancho, alto, fps, total = m['ancho'], m['alto'], m['fps'], m['cuadros']
    tb = Fraction(fps.denominator, fps.numerator)
    out = None
    try:
        avisar(0.0, 'Dibujando los subtítulos…')
        capas = preparar(cues, ancho, alto, emoji_arriba=emoji_arriba, estilo=estilo, guardadas=True)
        exigir_letras(capas, cues)
        capas = _Abiertas(capas)
        out = av.open(str(temporal), 'w', format='mov')
        vs, codec, formato = _abrir_codificador_alfa(out, fps, ancho, alto)
        fondo = fondo_solo_audio(ancho, alto) if m['solo_audio'] else None
        vacio = np.zeros((alto, ancho, 4), dtype=np.uint8)
        firma_previa, arr, planos = None, vacio, None
        ultimo_aviso = 0.0
        for i in range(total):
            if cancelado and cancelado():
                raise Cancelado()
            t = i * float(tb)
            vis = _visibles(capas.en(t), t)
            firma = tuple((id(c), round(k, 3), cy) for c, k, cy in vis)
            if firma != firma_previa:                   # entre una entrada y la siguiente el fotograma no cambia: no se recompone
                firma_previa = firma
                if not vis and fondo is None:
                    arr = vacio
                else:
                    arr = np.zeros((alto, ancho, 4), dtype=np.uint8)
                    if fondo is not None:
                        arr[..., :3] = fondo
                        arr[..., 3] = 255
                    componer_rgba(arr, vis)
                planos = planos_yuva10(arr) if formato else None
            if formato:
                nf = _cuadro_yuva10(planos, ancho, alto)
            else:
                nf = av.VideoFrame.from_ndarray(arr, format='rgba')
            nf.pts = i
            nf.time_base = tb
            for p in vs.encode(nf):
                out.mux(p)
            ahora = time.time()
            if ahora - ultimo_aviso > 0.25:
                ultimo_aviso = ahora
                avisar(0.02 + 0.96 * (i + 1) / total, f'Dibujando los subtítulos… {min(99, int(100 * (i + 1) / total))} %')
        for p in vs.encode(None):
            out.mux(p)
        out.close()
        out = None
        destino = poner_aunque_este_abierto(temporal, destino)     # v6.08: con el anterior abierto en Premiere/Resolve, al lado
        avisar(1.0, 'Listo')
        return {'ok': True, 'ruta': str(destino), 'ancho': ancho, 'alto': alto, 'fps': float(fps), 'cuadros': total,
                'duracion': round(total * float(tb), 3), 'solo_audio': m['solo_audio'], 'segundos': round(time.time() - t_inicio, 1),
                'codec': codec}
    except Cancelado:
        return {'ok': False, 'cancelado': True, 'ruta': None}
    finally:
        try:
            if out is not None:
                out.close()
        except Exception:
            pass
        try:
            if temporal.exists():
                temporal.unlink()
        except OSError:
            pass


def mostrar_en_carpeta(ruta):
    """Abre la carpeta con el MP4 seleccionado (Explorador / Finder). Llamar desde un hilo (lanza un proceso)."""
    import subprocess
    import sys
    try:
        if sys.platform.startswith('win'):
            subprocess.Popen(['explorer', '/select,', str(ruta)], creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        elif sys.platform == 'darwin':
            subprocess.Popen(['open', '-R', str(ruta)])
        else:
            subprocess.Popen(['xdg-open', str(Path(ruta).parent)])
    except Exception:
        pass
