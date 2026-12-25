# CineCaptions · By Cinema Productions
# 1_codigo/letra_al_video.py — v6.14: el mismo estilo, a la altura, con la sombra y con el color que ESTE video deja leer. En Resolve, en Premiere y en el MP4.
"""
Los nueve estilos sobre el mismo video real (2026-12-25): varios no se leían. La letra iba siempre a la misma altura (encima de las manos), con la misma sombra (sobre
un vestido blanco o sobre una pared oscura) y con el mismo color (el azul del Estilo 2 sobre una pared azul, el rojo del 7 sobre una camisa roja). Aquí se mira el
video UNA vez y los cues que ya hizo el planificador del estilo se terminan para él:

  1. ALTURA: una sola para todo el video, la que menos tapa la cara y las manos (y, a igualdad, la más cercana a la de siempre). Como el Estilo 1 (kit_neon.base_de).
     No se toca si el usuario eligió otra altura en Ajustes, ni en horizontal.
  2. SOMBRA: dos capas difusas con la forma de la letra (una pegada, otra ancha: nunca una caja), con la fuerza que hace falta en ese bloque para llegar a
     4,5:1 en lo pequeño y 3:1 en lo grande (las cuentas son las de lectura.py), pareja en todo el video.
  3. COLOR: si el del estilo se confunde con lo que tiene detrás, otro de SU paleta (cada estilo dice cuál, en `_COLOR`).

    adaptar(cues, pack, video, ...)  -> informe. Escribe en cada run r['y'] (y la 'caja' del cue), r['letra'] = {'sombra', 'color', 'peso', 'grosor'} y r['fusion']
    sombras(n)                       -> ((opacidad, bajada, difuminado, engorda) × em de la pegada, de la ancha) para la fuerza n (0–1)
    fusion(pack, r, ancho)           -> los campos del Text+ que hacen lo mismo en Resolve (los escribe el colocador: CineCaptions.py / .lua, «poner_letra»)

El MISMO dato manda en los tres destinos: render_temas dibuja r['letra'] (vista previa, MP4 y Premiere) y el colocador escribe r['fusion'] en el clip del pack, que no
cambia. Lo que aun así no llegue (un corte a otro plano) lo sigue midiendo lectura.py bloque a bloque al grabar.
"""
import threading

import numpy as np

import zona_segura as ZS

N_MUESTRAS = 6                           # instantes del video en los que se buscan la cara y las manos (si «Todo por ti» no los midió ya)
N_FONDO = (7, 24)                        # y en los que se mira el fondo: los fotogramas clave del video (se leen solos), entre estos dos números
LADO = 960                               # el lado mayor con el que se mira
BASE = 0.30                              # la fuerza de la sombra que lleva siempre un estilo pensado aquí (con video o sin él)
TOPE = 1.0
CON_SOMBRA = {'Tema8', 'Tema9', 'Tema4', 'Tema5', 'Tema6', 'Referencia'}       # (el 3 lleva su caja y el 7 su contorno)
PESOS = {'Tema8': (('Montserrat', 'SemiBold'),), 'Tema9': (('Inter 18pt', 'Medium'),), 'Referencia': (('Poppins', 'Regular'),)}     # las letras que se ponen al
                                         # colocar y no vienen en el .drb del pack: hay que instalarlas como las suyas (plantillas.fuentes)
_VISTO, _CERROJO = {}, threading.Lock()


# ------------------------------------------------------------------------------------------------------------------------------ la sombra
def sombras(n, em=0.0):
    """Las dos capas de la sombra a fuerza `n` (0–1), en × em: ((opacidad, bajada, difuminado, engorda) de la pegada, la misma de la ancha). `em` (px a 1080): las
    letras muy grandes la llevan más recogida (a 250 px, un difuminado de un cuarto de letra era una nube que apagaba las líneas pequeñas de al lado)."""
    n, k = max(0.0, min(1.0, float(n))), _recoge(em)
    return ((0.46 + 0.46 * n, 0.02 * k, 0.055 * k, (0.030 + 0.030 * n) * k),
            (0.26 + 0.58 * n, 0.02 * k, 0.26 * k, (0.05 + 0.13 * n) * k))


def _recoge(em):
    return 1.0 if em <= 100.0 else (100.0 / em) ** 0.8


def brillo_lima(n):
    """Lo que brilla la lima del Estilo 4 (0,44 en la referencia): sobre un fondo claro, menos, que ese brillo aclara justo lo que la sombra oscurece."""
    return round(0.44 - 0.36 * max(0.0, min(1.0, (n - BASE) / 0.3)), 3)


def sombra_tipo(texto, n):
    """La del Estilo 5 para los textos de Premiere (llevan una): (opacidad, bajada × alto, difuminado × ancho), como tipo_vista.SOMBRA."""
    em = _em_tipo(texto)
    pegada, _ancha = sombras(n, em)
    return pegada[0], pegada[1] * em / 1920.0, 1.6 * pegada[2] * em / 1080.0


def _em_tipo(texto):
    """La letra (px a 1080) con la que se mide la sombra de un bloque del Estilo 5: la de su serif, o media de la grande si va sola."""
    import tipo_planificador as TP
    lineas = [l for l in TP.decodificar(texto) if l]
    serif = [l['size'] * TP.K_PX[l['par']] for l in lineas if l['par'] == TP.SERIF]
    return max(serif) if serif else 0.45 * max([l['size'] * TP.K_PX[l['par']] for l in lineas] or [160.0])


def fuerza_de(r):
    v = (r.get('letra') or {}).get('sombra') if isinstance(r, dict) else None
    return float(v) if isinstance(v, (int, float)) else BASE


_ALFA = {}


def _oscuridad(par, n, em=0.0):
    """Cuánto oscurece (0–1) la sombra de fuerza n lo que queda junto a una letra de esa fuente (medido con la propia letra dibujada)."""
    em = 0.0 if em <= 100.0 else round(em / 40.0) * 40.0
    clave = (tuple(par), round(n, 2), em)
    if clave not in _ALFA:
        import lectura as LE
        import render_temas as RT
        pegada, ancha = sombras(n, em)
        sp = RT.texto('sonar', par, 100.0, color=(1, 1, 1), sombra=pegada, sombra2=ancha)
        solo = RT.texto('sonar', par, 100.0, color=(1, 1, 1))
        a = np.asarray(sp.img.getchannel('A'), np.float32) / 255.0
        m = np.asarray(solo.img.getchannel('A')) > 150
        anillo = LE._dilatar(m, 11) & ~LE._dilatar(m, 1)         # (el mismo anillo con el que mide lectura.py)
        # (la que deja en un fondo blanco la luz MEDIA del anillo: la media del alfa contaba de más, que lo menos tapado es lo que más luce)
        _ALFA[clave] = 1.0 - LE._a_gris(float(LE.luz(np.repeat(((1.0 - a[anillo]) * 255).astype(np.uint8)[:, None], 3, axis=1)).mean())) if anillo.any() else 0.5
    return _ALFA[clave]


def _falta(medida, em_rel, mas=1.0):
    """Cuánto hay que oscurecer (0–1) lo de detrás para que esa letra clara llegue a su contraste (0 = ya llega). Se pide algo más que en lectura.py: 4,5:1 en lo
    pequeño, 4,2:1 en las letras de 66 a 110 px a 1080 y 3,4:1 de ahí para arriba."""
    import lectura as LE
    pide = mas * (4.6 if em_rel < 0.0615 else 4.2 if em_rel < 0.102 else 3.4)
    if LE.razon(medida['letra'], medida['fondo']) >= pide and medida['letra'] > medida['fondo']:
        return 0.0
    meta = (medida['letra'] + 0.05) / (1.08 * pide) - 0.05          # (con margen: entre un fotograma mirado y el siguiente la persona se mueve)
    return 1.0 if meta <= 0 else max(0.0, 1.0 - LE._a_gris(meta) / max(1e-3, LE._a_gris(medida['fondo'])))


def fuerza_para(par, falta, em=0.0):
    """La fuerza de sombra (0–1) con la que esa letra (de `em` px a 1080) oscurece `falta` (0–1) lo que tiene alrededor."""
    ns = (0.0, 0.25, 0.5, 0.75, 1.0)
    return float(np.interp(falta, [_oscuridad(par, n, em) for n in ns], ns))


# ------------------------------------------------------------------------------------------------------------------------------ mirar el video
def _muestra(video):
    """Lo que se ve en el video, mirado una vez: {'fondo': [(t, RGB)], 'estorbos': [(t, caras, manos)]} o None si no tiene imagen."""
    import mirada as MI
    clave = MI._firma(video)
    if clave is None:
        return None
    with _CERROJO:
        if clave not in _VISTO:
            while len(_VISTO) > 2:
                _VISTO.pop(next(iter(_VISTO)))
            _VISTO[clave] = _mirar(video)
        return _VISTO[clave]


def _mirar(video):
    import lectura as LE
    import mirada as MI
    import render_sin_resolve as RSR
    if not MI._con_imagen(video):
        return _mirar_timeline(video)
    med = RSR.medir_video(video)
    dur, W, H = float(med['duracion']), int(med['ancho']), int(med['alto'])
    k = min(1.0, LADO / float(max(W, H)))
    w, h = int(W * k) // 2 * 2, int(H * k) // 2 * 2
    # (el motor de caras tarda en despertar: que lo haga mientras se lee el video)
    motor = threading.Thread(target=_despertar, daemon=True, name='letra_al_video')
    motor.start()
    fondo = _fotogramas_clave(video, w, h, dur)
    motor.join(30.0)
    if not fondo:
        return None
    return {'fondo': fondo, 'estorbos': _estorbos(video, fondo), 'escrito': _escrito(video, fondo), 'w': w, 'h': h, 'lado': (W, H)}


def _mirar_timeline(audio):
    """GO sobre el timeline abierto de Resolve: lo que llega es su AUDIO; la imagen sale de los clips que dejó Detectar Video (mirada._fuentes). None si no hay."""
    import edicion_pro_persona as PE
    import mirada as MI
    from PIL import Image
    fuentes, dur, fondo = MI._fuentes(audio), MI._duracion(audio), []
    for i in range(N_FONDO[0] if fuentes and dur > 0.5 else 0):
        t = (i + 0.5) * dur / N_FONDO[0]
        f = next((f for f in fuentes if f[0] <= t < f[1]), None)
        im = PE.fotograma(f[2], f[3] + t - f[0]) if f else None
        if im is not None:
            alto, ancho = im.shape[:2]
            k = min(1.0, LADO / float(max(alto, ancho)))
            fondo.append((round(t, 2), np.array(Image.fromarray(im).resize((int(ancho * k) // 2 * 2, int(alto * k) // 2 * 2)))))
    fondo = [x for x in fondo if x[1].shape == fondo[0][1].shape] if fondo else []
    if not fondo:
        return None
    h, w = fondo[0][1].shape[:2]
    return {'fondo': fondo, 'estorbos': _estorbos(audio, fondo), 'escrito': _escrito(audio, fondo), 'w': w, 'h': h, 'lado': (w, h)}


def _despertar():
    try:
        import edicion_pro_persona as PE
        PE.caras(np.zeros((64, 64, 3), np.uint8))
    except Exception:
        pass


def _fotogramas_clave(video, w, h, dur):
    """[(t, RGB w × h)] del video: sus fotogramas clave (cada uno se lee solo: un video de un minuto, menos de un segundo) y, donde queden huecos largos, alguno más."""
    import av
    import lectura as LE
    import render_sin_resolve as RSR
    from PIL import Image
    pocos, muchos = N_FONDO
    salen, ultimo = [], -1e9
    try:
        with av.open(str(video)) as c:
            v = c.streams.video[0]
            derecho, inicio = RSR.LectorRGB(v), float((v.start_time or 0) * v.time_base)
            for p in c.demux(v):
                if not p.is_keyframe or p.pts is None:
                    continue
                t = float(p.pts * v.time_base) - inicio
                if t - ultimo < 0.8 * dur / muchos:
                    continue
                for fr in p.decode():
                    recta = not derecho.hdr and not int(getattr(fr, 'rotation', 0) or 0) % 360
                    im = LE._chico(fr, w, h, 'rgb24') if recta else np.asarray(Image.fromarray(derecho(fr)).resize((w, h), Image.BILINEAR))
                    salen.append((round(float(fr.time) - inicio if fr.time is not None else t, 2), np.array(im)))
                    ultimo = t
    except Exception:
        pass
    if len(salen) < pocos:                                          # (un video con un fotograma clave cada 8 s: se rellenan los huecos más largos)
        ts, nuevos = sorted({0.0, max(0.0, dur - 0.1)} | {t for t, _i in salen}), []
        while len(salen) + len(nuevos) < pocos and len(ts) > 1:
            a, b = max(zip(ts, ts[1:]), key=lambda x: x[1] - x[0])
            if b - a < 0.4:
                break
            nuevos.append(round((a + b) / 2.0, 2))
            ts = sorted(ts + nuevos[-1:])
        salen += [(t, np.array(im)) for t, im in LE.fotogramas(video, nuevos, w, h)] if nuevos else []
    return sorted(salen, key=lambda x: x[0])[:2 * muchos]


def _estorbos(video, fondo):
    """[(t, cabezas, manos)] de unos cuantos fotogramas: lo que ya midió la mirada de «Todo por ti» si la hay; si no, se busca aquí (y queda guardado)."""
    import edicion_pro_persona as PE
    import mirada as MI
    firma = MI._firma(video)
    caja = MI._ADELANTO.get(firma)
    if caja is not None:
        if caja.get('hilo') is not None:
            caja['hilo'].join(60.0)
        if caja.get('medidas') and caja.get('trozos'):
            return [(x[2], MI.cabezas(m.get('caras'), [m['persona']] if m.get('persona') else [])[:3], [q['caja'] for q in m.get('manos') or []])
                    for x, m in zip(caja['trozos'], caja['medidas']) if m]
    archivo = MI._archivo('estorbos', firma, N_MUESTRAS, len(fondo))
    guardado = MI._leer(archivo)
    if isinstance(guardado, list) and guardado:
        return [tuple(x) for x in guardado]
    salen = []
    for k in sorted({int((i + 0.5) * len(fondo) / N_MUESTRAS) for i in range(N_MUESTRAS)}):
        t, im = fondo[k][0], np.ascontiguousarray(fondo[k][1])
        caras, cuerpos = PE.caras(im) or [], PE.cuerpos(im) or []
        salen.append((t, [[round(float(v), 4) for v in c] for c in MI.cabezas(caras, cuerpos)[:3]], [[round(float(v), 4) for v in m['caja']] for m in MI._manos(im, PE, caras, cuerpos)]))
    MI._escribir(archivo, salen)
    return salen


def _escrito(video, fondo):
    """Lo que el video ya trae escrito (textos_imagen.del_video): sus subtítulos, un rótulo, un logo. {} si no trae nada o no se puede saber."""
    import textos_imagen as TI
    return TI.del_video(video, fondo) if TI.ESQUIVAR else {}


# ------------------------------------------------------------------------------------------------------------------------------ la altura
def _arriba_abajo(caja):
    """(arriba, abajo) de la caja de un bloque: unos estilos dan [arriba, abajo] y otros [x0, y0, x1, y1]."""
    return (caja[1], caja[3]) if len(caja) == 4 else (caja[0], caja[1])


SUBE = {'Tema9': 0.08, 'Tema8': 0.12, 'Tema7': 0.12}       # lo más que sube un estilo que va ABAJO (el usuario: «el estilo 9 debe estar centrado y abajo»)


def _altura(cues, visto, tope_sube=1.0, quieto=False):
    """Cuánto bajan (+) o suben (−) TODOS los bloques, en fracción del alto. Si el video trae sus subtítulos, la altura que menos los pisa MIENTRAS se ve cada caption
    (y para eso el que va abajo puede subir lo que haga falta); si moverse no mejora el solape, la que tendría sin ellos.
    quieto: el estilo que no se mueve por la cara ni las manos (el 3): solo por esos subtítulos."""
    d0 = 0.0 if quieto else _altura_para(cues, visto, tope_sube)
    vistos = (visto.get('escrito') or {}).get('vistos') or []
    if not any(c for _t, c in vistos):
        return d0
    import textos_imagen as TI
    cajas = [(*_arriba_abajo(c['caja']), float(c['start']), float(c['end'])) for c in cues if c.get('caja')]
    antes = TI.solape(cajas, vistos, d0) if cajas else 0.0
    if antes < TI.ROZA:
        return d0
    d1 = _altura_para(cues, visto, 1.0, vistos)
    return d1 if TI.solape(cajas, vistos, d1) < antes - 0.02 else d0


def _altura_para(cues, visto, tope_sube=1.0, vistos=()):
    cajas = [(*_arriba_abajo(c['caja']), float(c['start']), float(c['end'])) for c in cues if c.get('caja')]
    if not cajas or not visto['estorbos'] or not visto['fondo']:
        return 0.0
    arriba, abajo = min(c[0] for c in cajas), max(c[1] for c in cajas)
    sube, baja = max(-tope_sube, min(0.0, ZS.ARRIBA - arriba)), max(0.0, ZS.ABAJO - abajo)
    import lectura as LE
    import mirada as MI
    luces = {t: LE.luz(im[::4, ::4]) for t, im in visto['fondo']}
    medio = float(np.median([c[1] - c[0] for c in cajas]))
    pares = []
    for t, caras, manos in visto['estorbos']:
        # (el detector da la cara de las cejas a la barbilla: con su frente y su pelo)
        caras = [[c[0], c[1] - 0.22 * (c[3] - c[1]), c[2], c[3] + 0.05 * (c[3] - c[1])] for c in caras]
        c = min(cajas, key=lambda q: 0.0 if q[2] <= t < q[3] else min(abs(q[2] - t), abs(q[3] - t)))
        # (un bloque de una línea se mira como uno mediano: la altura es la misma para todos)
        pares.append((min(c[0], c[1] - medio), c[1], caras, manos, luces[min(luces, key=lambda x: abs(x - t))]))   # la mirada mide en otros instantes: la luz del fotograma más cercano

    import textos_imagen as TI
    escrito = visto.get('escrito') or {}
    zona = escrito.get('captions')
    fijos = [c for c in escrito.get('fijos') or [] if (c[2] - c[0]) * (c[3] - c[1]) <= TI.PEQUENO]      # (un rótulo o un logo; un cartel grande del fondo, no)

    def coste(d):
        total = 0.0
        for y0, y1, caras, manos, y in pares:
            caja = [ZS.IZQ, y0 + d, ZS.DER, y1 + d]
            total += 5.0 * max((MI._cubre(caja, c) for c in caras), default=0.0) + 1.0 * sum(MI._cubre(caja, c) for c in manos)
            # (y mejor no pegado a la barbilla: el cuello y el micrófono de solapa)
            total += 0.7 * max((MI._cubre(caja, [c[0], c[3], c[2], c[3] + 0.6 * (c[3] - c[1])]) for c in caras), default=0.0)
            z = y[int(max(0.0, caja[1]) * y.shape[0]):int(caja[3] * y.shape[0]) + 1, int(ZS.IZQ * y.shape[1]):int(ZS.DER * y.shape[1])]
            if z.size:                                              # (sobre un fondo claro o revuelto cuesta más leer: a igualdad, el tranquilo)
                total += 0.14 * float(np.clip(z / 0.6, 0.0, 1.0).mean()) + 0.14 * min(1.0, float(z.std()) / 0.25)
        if vistos:                                                  # (dos textos en el mismo sitio no se leen: pesa casi como la cara)
            total += len(pares) * (4.0 * TI.solape(cajas, vistos, d) + 0.6 * TI.solape(cajas, [[0.0, zona]], d))
        if fijos:
            total += len(pares) * 2.0 * max(TI.solape(cajas, [[0.0, c]], d) for c in fijos)
        # (subir cuesta más que bajar: arriba están la cara y las manos cuando gesticulan)
        return total / len(pares) + (0.55 if d > 0 else 0.95) * abs(d)
    pasos = [round(-0.02 * k, 3) for k in range(1, 40) if -0.02 * k >= sube] + [round(0.02 * k, 3) for k in range(1, 40) if 0.02 * k <= baja]
    if baja > 0.005:
        pasos.append(round(baja - 0.004, 4))
    de_siempre = coste(0.0)
    mejor = min(pasos, key=coste, default=0.0)
    return mejor if mejor and de_siempre - coste(mejor) > 0.04 else 0.0


def mover(cues, d):
    """Todos los elementos de los cues `d` (fracción del alto, + = abajo): la 'y' de cada uno, la caja del bloque y, en el Estilo 5, su texto codificado."""
    for c in cues:
        if c.get('caja'):
            c['caja'] = [round(v + (d if len(c['caja']) == 2 or i % 2 else 0.0), 4) for i, v in enumerate(c['caja'])]
        for r in c.get('runs') or []:
            if isinstance(r.get('y'), (int, float)):
                r['y'] = round(r['y'] + d, 5)
            if r.get('k') == 'v tipo' and r.get('codigo'):
                import tipo_planificador as TP
                r['codigo'] = TP.bajar(r['codigo'], d)


# ------------------------------------------------------------------------------------------------------------------------------ medir y decidir
def _de_cada_palabra(cues, estilo, visto, ancho, alto, con_todo=False):
    """[(cue, run, par, pequeña o grande, medida sin sombra, color medio de lo de detrás)] de cada palabra, contra los dos fotogramas más cercanos a su bloque.
    `con_todo`: con la sombra y el contorno que ya lleva puestos (para comprobar)."""
    import lectura as LE
    import render_sin_resolve as RSR
    w, h = visto['w'], visto['h']
    capas = RSR.preparar(cues, w, h, estilo=estilo, en_el_cuadro=ancho >= alto)
    corto, salen, luces = min(w, h), [], {}
    for cue in cues:
        medio = (float(cue['start']) + float(cue['end'])) / 2.0
        cerca = sorted(visto['fondo'], key=lambda f: abs(f[0] - medio))[:3]
        for capa in LE._suyas(capas, cue):
            if capa.get('tipo') == 'emoji' or capa.get('run') is None:
                continue
            m = LE.tinta(capa)
            ys, xs = np.nonzero(m)
            if not len(ys):
                continue
            m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            y0, x0 = int(capa['y'] + ys.min()), int(capa['x'] + xs.min())
            rgb = np.clip(capa['rgb'][ys, xs], 0, 255).astype(np.uint8)
            letra = float(np.percentile(LE.luz(rgb), 70))
            for t, foto in cerca:
                if y0 < 0 or x0 < 0 or y0 + m.shape[0] > h or x0 + m.shape[1] > w:
                    continue
                if t not in luces:
                    luces[t] = LE.luz(foto)
                a, b = max(0, y0 - 60), min(h, y0 + m.shape[0] + 60)
                y = luces[t][a:b].copy()
                y[y0 - a:y0 - a + m.shape[0], x0:x0 + m.shape[1]][m] = letra
                r = LE._de_letras(y, m, LE._em(capa), corto, y0 - a, x0, a, h)
                if r:
                    zona = foto[y0:y0 + m.shape[0], x0:x0 + m.shape[1]].reshape(-1, 3).astype(np.float32)
                    lima = capa['run'].get('k') in ('v pila', 'v pila lima')     # (su propio brillo aclara lo de alrededor: pide algo más de sombra)
                    em = _em_tipo(capa['run']['codigo']) if capa['run'].get('codigo') else LE._em(capa) / corto * 1080.0
                    salen.append({'cue': cue, 'run': capa['run'], 'par': (capa.get('espec') or {}).get('par'), 'medida': r, 'detras': zona, 'color': rgb.mean(axis=0),
                                  'em': em, 'falta': _falta(r, em / 1080.0, 1.25 if lima else 1.0)})
    return salen


def _parecido(color, zona):
    """Qué parte de lo de detrás es del mismo color que la letra (0–1): mismo tono y luz cercana. Ahí el contraste de luz no basta (rojo sobre rojo)."""
    c = np.asarray(color, np.float32)
    lejos = np.sqrt(((zona - c) ** 2 * np.array([0.9, 1.4, 0.7], np.float32)).sum(axis=1))
    return float((lejos < 120.0).mean())


def _rojo_sobre_rojo(filas, cues, visto):
    """Estilo 7: la palabra que suena, roja con contorno negro, se funde con una ropa o una pared roja: en ese video, en LIMA (la del ejemplo de su tarjeta), con el
    mismo contorno. El pack solo trae «v rojo» y «v rojo activa»: el color se cambia en el clip. Sin rojo detrás, su rojo de siempre."""
    activas = [f for f in filas if str(f['run'].get('k')) == 'v rojo activa']
    if not activas:
        return None
    choca = sum(_parecido(f['color'], f['detras']) > 0.22 for f in activas) / float(len(activas))
    if choca < 0.2:
        return None
    for c in cues:
        for r in c.get('runs') or []:
            if str(r.get('k')) == 'v rojo activa':
                r['letra'] = {'color': list(LIMA)}
    return 'la palabra que suena, en lima (aquí el rojo se confunde con lo de detrás)'


LIMA = (0.878, 0.984, 0.345)
AZULES, ROSAS = {5: 2, 12: 10, 16: 14, 1: None, 9: None, 13: None}, {2: 5, 10: 12, 14: 16}      # Estilo 2: la misma letra en el otro color (None: solo existe en azul)
CLARITO = {'azul': [0.68, 0.84, 1.0], 'rosa': [1.0, 0.73, 0.86]}                                   # y cada uno en su tono más claro (la parada de arriba de su degradado)


def _azul_y_rosa(filas, cues, visto):
    """Estilo 2: la palabra grande azul se pierde sobre una pared azul (y la rosa sobre una blusa rosa): en ese video va en el otro color de su paleta (la misma
    letra: la serif cambia de clip). Y si lo que falla es la luz —su azul hondo sobre un fondo a media luz—, en su tono más claro. Nunca deja de ser azul o rosa."""
    import lectura as LE
    choca, oscura, todas = {}, {}, {}
    for f in filas:
        n = f['run'].get('estilo') or f['cue'].get('estilo')
        if f['run'].get('rol') != 'main' or n not in AZULES and n not in ROSAS:
            continue
        familia, m = 'azul' if n in AZULES else 'rosa', f['medida']
        todas[familia] = todas.get(familia, 0) + 1
        choca[familia] = choca.get(familia, 0) + (_parecido(f['color'], f['detras']) > 0.20)
        oscura[familia] = oscura.get(familia, 0) + (f['falta'] > 0.60 if m['letra'] > m['fondo'] else LE.razon(m['letra'], m['fondo']) < 3.0)
    def de_mas(que):
        return {k for k, v in todas.items() if que.get(k, 0) / float(v) >= 0.25}
    choca, oscura = de_mas(choca), de_mas(oscura)
    if len(choca) == 2:                                            # (los dos chocan: cada uno se queda, en claro)
        choca, oscura = set(), {'azul', 'rosa'}
    if not choca and not oscura:
        return None
    for c in cues:
        for r in c.get('runs') or []:
            n = r.get('estilo') or c.get('estilo')
            if r.get('rol') != 'main' or n not in AZULES and n not in ROSAS:
                continue
            familia = 'azul' if n in AZULES else 'rosa'
            if familia in choca:
                otro = (AZULES if n in AZULES else ROSAS).get(n)
                familia = 'rosa' if familia == 'azul' else 'azul'
                if otro:
                    r['estilo'] = otro
                if not otro or oscura:
                    r.setdefault('letra', {})['color'] = list(CLARITO[familia])
            elif familia in oscura:
                r.setdefault('letra', {})['color'] = list(CLARITO[familia])
    return ' y '.join([f'el {k} cambia de color (se confundía con lo de detrás)' for k in sorted(choca)] + [f'el {k}, en su tono claro' for k in sorted(oscura - choca)])


_COLOR = {'Tema7': _rojo_sobre_rojo, 'Referencia': _azul_y_rosa}


def _de_partida(base, cues):
    """Lo que cada estilo lleva siempre, con video o sin él (los demás lo traen de su planificador). Estilo 2: la fina, un grosor más, y lo pequeño en blanco."""
    if base != 'Referencia':
        return
    for c in cues:
        for r in c.get('runs') or []:
            if r.get('rol') != 'main':
                r['letra'] = dict(r.get('letra') or {}, color=[1.0, 1.0, 1.0], **({} if r.get('rol') == 'complement' else {'peso': 'Regular'}))


def _ancla_del_usuario(estilo):
    """¿Eligió el usuario otra altura para los captions? Entonces manda la suya."""
    try:
        import ajustes_ui
        prefs = ajustes_ui.leer_prefs()
        return str(prefs.get('guion_ancla', 'medio')) != 'medio' if (estilo or {}).get('tipo') == 'guion' else str(prefs.get('viral_ancla', 'bajo')) != 'bajo'
    except Exception:
        return False


def adaptar(cues, pack, video, estilo=None, ancho=1080, alto=1920, colores=True, segmentos=None):
    """Termina los cues de un estilo para ESTE video (los cambia en el sitio). `colores` False: el estilo lleva los colores del usuario («Crea tu estilo»).
    Nunca lanza; sin video, o si no se puede mirar, deja la altura y la sombra de siempre."""
    informe = {'baja': 0.0, 'color': None, 'sombra': None, 'subtitulos': False}
    try:
        import plantillas
        import vista_tema
        base = plantillas.tema_base(pack)
        estilo = estilo or vista_tema.estilo_de_pack(base)
        if not cues or base == 'Kinetic' or estilo is None:
            return informe
        _de_partida(base, cues)
        visto = _muestra(video) if video else None
        filas = []
        if visto is not None:
            if alto > ancho and visto['lado'][1] > visto['lado'][0] and not _ancla_del_usuario(estilo):
                informe['baja'] = _altura(cues, visto, SUBE.get(base, 1.0), quieto=base == 'VIRAL')
                informe['subtitulos'] = any(c for _t, c in (visto.get('escrito') or {}).get('vistos') or [])
                if informe['baja']:
                    mover(cues, informe['baja'])
            cuadra = alto > ancho or visto['lado'][0] >= visto['lado'][1]         # (un video vertical en un timeline horizontal: lo de detrás no es eso)
            filas = _de_cada_palabra(cues, estilo, visto, ancho, alto) if cuadra and (base in CON_SOMBRA or base in _COLOR) else []
            if colores and base in _COLOR:
                informe['color'] = _COLOR[base](filas, cues, visto)
                if informe['color'] and base in CON_SOMBRA:
                    filas = _de_cada_palabra(cues, estilo, visto, ancho, alto)
        if base in CON_SOMBRA:
            informe['sombra'] = _poner_sombras(cues, filas)
        if colores:
            import quien_habla
            quien_habla.en_go(cues, base, video, segmentos)                       # (v6.14: dos personas, dos colores; apagado de fábrica)
        for c in cues:
            for r in c.get('runs') or []:
                if not colores and r.get('letra'):
                    r['letra'].pop('color', None)                  # (mandan los del usuario)
                f = fusion(base, r, ancho, c.get('estilo'))
                r.pop('fusion', None)
                if f:
                    r['fusion'] = f
    except Exception:
        try:
            import registro
            registro.excepcion(origen='los captions a la medida del video')
        except Exception:
            pass
    return informe


def sin_colores(cues):
    """Una mezcla de «Crea tu estilo» con colores elegidos por el usuario: los del planificador fuera (en Resolve se escribirían encima de los suyos)."""
    for c in cues or []:
        for r in c.get('runs') or []:
            (r.get('letra') or {}).pop('color', None)
            for campo in ('Red1', 'Green1', 'Blue1', 'Type1'):
                (r.get('fusion') or {}).pop(campo, None)


def _poner_sombras(cues, filas):
    """La fuerza de cada bloque: la que pide su palabra más difícil, sin bajar de la que pide la mayoría del video (que no cambie de un bloque a otro). La palabra
    grande y las pequeñas, cada una la suya."""
    pide = {True: {}, False: {}}
    for f in filas:
        n = fuerza_para(f['par'] or ('Inter 24pt', 'Bold'), f['falta'], f['em']) if f['falta'] else 0.0
        if n and str(f['run'].get('k')) in ('v pila', 'v pila lima'):
            n = max(n + 0.12, BASE + 0.18)                         # (la lima: que además se apague su brillo)
        suyo = pide[_es_grande(f['run'])]
        suyo[id(f['cue'])] = max(suyo.get(id(f['cue']), 0.0), n)
    comun = {g: max(BASE, float(np.percentile(list(p.values()), 70))) if p else BASE for g, p in pide.items()}
    for c in cues:
        for r in c.get('runs') or []:
            g = _es_grande(r)
            r['letra'] = dict(r.get('letra') or {}, sombra=round(min(TOPE, max(comun[g], pide[g].get(id(c), comun[g]))), 2))
    return round(max(comun.values()), 2)


def _es_grande(r):
    return bool(r.get('principal')) or r.get('rol') == 'main'


# ------------------------------------------------------------------------------------------------------------------------------ lo mismo en Resolve
GROSOR = 1.486                           # em de contorno por unidad de «Thickness» del Text+ (medido: 0,035 → 0,052 em)
SUAVE = 2.1                              # px de difuminado (a 1080 de ancho) por unidad de «Softness», con SoftnessBlend 1 (con 0 no difumina)


def _elemento(num, capa, em, ancho):
    """Los campos del elemento `num` de un Text+ que hace de sombra: el contorno de la letra, engordado y difuminado."""
    op, baja, difu, engorda = capa
    suave = round(difu * em * 1080.0 / ancho / SUAVE, 3)
    return {f'Enabled{num}': 1, f'ElementShape{num}': 1, f'Thickness{num}': round(engorda / GROSOR, 4), f'Red{num}': 0.0, f'Green{num}': 0.0, f'Blue{num}': 0.0,
            f'Opacity{num}': round(op, 3), f'Offset{num}': [0.0, round(-baja * em / ancho, 5)], f'SoftnessX{num}': suave, f'SoftnessY{num}': suave,
            f'SoftnessBlend{num}': 1}


def _del_clip(pack, r, ancho, estilo):
    """(em de la letra en px DENTRO del clip, los dos elementos de su Text+ que hacen de sombra) o None si ese clip no se toca."""
    k = str(r.get('k') or '')
    if pack == 'Tema8':
        import ambar_planificador as AP
        return float(r.get('size') or 0.06) * AP.K_PX * ancho / 1080.0, (2, 3)
    if pack == 'Tema9':
        import editorial_planificador as EDP
        return float(r.get('size') or 0.06) * EDP.K_PX[EDP.SERIF if k == EDP.CLIP_SERIF else EDP.SANS] * ancho / 1080.0, (2, 3)
    if pack == 'Tema4':                                            # (la lima lleva su brillo en el 2 y la sombra en el 3)
        import pila_planificador as PP
        return float(r.get('size') or 0.06) * PP.K_PX * ancho / 1080.0, (2, 3) if k == PP.CLIP_P else (3, 4)
    if pack in ('Tema6', 'Referencia'):                            # (los macros Luxe llevan su sombra en los elementos 4 y 5, con forma de letra)
        import guion_captions as GC
        import render_temas as RT
        rol = r.get('rol') if r.get('rol') in ('main', 'context', 'complement') else 'context'
        n = int(r.get('estilo') or estilo or 1)
        if rol == 'main' and (GC.datos_variantes(pack).get(n) or {}).get('amro'):
            return None
        d = (RT.variantes(pack).get(n) or {}).get(rol) or {}
        z = float(r.get('zoom') or 1.0)
        # (la grande con zoom se dibuja ya grande dentro del clip, agrandar_sin_zoom; las demás se dibujan a zoom 1 y el clip las amplía)
        return float(d.get('tam') or 0.1) * GC.K_PX * (z if rol == 'main' and z > 1.005 else 1.0) * ancho / 1080.0, (4, 5)
    return None


def fusion(pack, r, ancho=1080, estilo=None):
    """{campo del Text+: valor} para que el clip del pack salga en Resolve como lo dibuja render_temas. {} = tal como viene en el pack. `estilo`: el del bloque."""
    letra, sale = r.get('letra') or {}, {}
    clip = _del_clip(pack, r, ancho, estilo)
    if clip is not None:
        em, (uno, otro) = clip
        pegada, ancha = sombras(fuerza_de(r), em * 1080.0 / ancho)
        sale.update(_elemento(uno, pegada, em, ancho))
        sale.update(_elemento(otro, ancha, em, ancho))
        if pack == 'Tema4' and uno == 3:
            sale['Opacity2'] = brillo_lima(fuerza_de(r))
        if letra.get('grosor'):                                    # el elemento 2, justo detrás del relleno: el trazo de su mismo color
            import render_temas as RT
            d = (RT.variantes(pack).get(int(r.get('estilo') or estilo or 1)) or {}).get(r.get('rol')) or {}
            color = RT._rgb01(d.get('color') or '#FFFFFF')
            sale.update({'Enabled2': 1, 'ElementShape2': 1, 'Thickness2': round(float(letra['grosor']) / GROSOR, 4), 'Opacity2': 1.0, 'SoftnessX2': 0.0, 'SoftnessY2': 0.0,
                         **{c: round(float(v), 4) for c, v in zip(('Red2', 'Green2', 'Blue2'), color)}})
    if pack == 'Tema5' and r.get('codigo'):                        # (su sombra son nodos aparte del clip, no elementos del Text+: «Nodo.Campo»)
        op, _baja, difu = sombra_tipo(r['codigo'], fuerza_de(r))
        sale.update({'SmOp.Blend': round(min(1.0, 1.06 * op), 3), 'SmDifumina.XBlurSize': round(1.6 * difu * 1080.0, 2)})
    if letra.get('peso'):
        sale['Style'] = str(letra['peso'])
    if letra.get('color'):
        sale.update({c: round(float(v), 4) for c, v in zip(('Red1', 'Green1', 'Blue1'), letra['color'])})
        if pack == 'Referencia' and r.get('rol') == 'main':
            sale['Type1'] = 0                                      # (color liso: su degradado azul o rosa mandaba sobre el color)
    return sale
