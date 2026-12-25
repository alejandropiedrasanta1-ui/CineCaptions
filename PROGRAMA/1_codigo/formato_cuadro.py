# CineCaptions · By Cinema Productions
# 1_codigo/formato_cuadro.py — los estilos que solo tienen pack vertical (1, 2, 5 y 6) en un timeline de Resolve cuadrado, 4:5 u horizontal.
"""
formato_cuadro.py  (v6.14)
--------------------------
Los Estilos 1, 2, 5 y 6 se maquetan para 1080×1920. En el MP4, `render_sin_resolve.encaje` pone ese diseño en cualquier video; en Resolve, en cambio,
un timeline cuadrado u horizontal caía al «diseño de siempre» y uno 4:5 colocaba las líneas montadas (las alturas son fracciones del alto y la letra,
del ancho). `adaptar` pasa los bloques YA planificados al cuadro del timeline con el MISMO encaje que el MP4; el colocador (CineCaptions.py y su gemelo
.lua) no cambia: ya usa el pack vertical cuando no hay otro.

  · El «Size» y el zoom son relativos al ANCHO del timeline (viral.md, medido en Resolve): lo que mide `px` en el diseño pide × s × 1080 / ancho.
  · Dos piezas de los packs llevan su alto escrito para 9:16 (fracción del ALTO del cuadro): la caja de las pegatinas del Estilo 1 (`comp_cinta`) y los
    remates de Amro del 2. Fuera de ese formato saldrían chafadas: van como texto grande de su color y como uno de los principales de siempre.
    `adaptar` devuelve cuántas cambió para que quede en el Registro.
"""
DISENO = (1080.0, 1920.0)
CERCA = 0.04                 # hasta aquí el cuadro es el 9:16 del diseño (1080×1920, 720×1280, 4K vertical)
PIEZA_9_16 = 0.20            # y hasta aquí las cajas de los packs se ven bien


def relacion(ancho, alto):
    """alto/ancho del cuadro respecto al del diseño: 1 en 9:16, 0,70 en 4:5, 0,56 en un cuadrado, 0,32 en 16:9."""
    return (float(alto) / float(ancho)) * (DISENO[0] / DISENO[1])


def es_el_diseno(ancho, alto):
    """¿El timeline es (casi) 9:16, o aún no se sabe? Entonces los bloques van tal cual."""
    try:
        return not (float(ancho) > 0 and float(alto) > 0) or abs(relacion(ancho, alto) - 1.0) <= CERCA
    except (TypeError, ValueError):
        return True


def _del_bloque(cue, ancho, alto):
    """(s, dx, dy) del encaje del MP4 para ESTE bloque: metido en el cuadro con su margen y achicado si no cabe (render_sin_resolve._encajar)."""
    import render_sin_resolve as RSR
    s, dx, dy = RSR.encaje(ancho, alto)
    caja = cue.get('caja')
    if not (isinstance(caja, (list, tuple)) and len(caja) == 2):
        return s, dx, dy
    aro = 0.02 if any(str(r.get('k') or '').startswith(('k ring', 'k line')) for r in cue.get('runs') or []) else 0.0
    y0, y1 = dy + (float(caja[0]) - aro) * DISENO[1] * s, dy + (float(caja[1]) + aro) * DISENO[1] * s
    margen = (RSR.HORIZONTAL_MARGEN_Y if ancho > alto else 0.03) * alto
    f = min(1.0, (alto - 2 * margen) / max(1.0, y1 - y0))
    if f < 0.995:
        cx, cy = ancho / 2.0, (y0 + y1) / 2.0
        s, dx, dy = s * f, cx - (cx - dx) * f, cy - (cy - dy) * f
        y0, y1 = cy - (cy - y0) * f, cy + (y1 - cy) * f
    return s, dx, dy + (margen - y0 if y0 < margen else min(0.0, alto - margen - y1))


# ------------------------------------------------------------------------------------------------------------------ piezas que solo valen en 9:16
def _sin_pegatinas(cue):
    """Estilo 1: cada pegatina (texto sobre su caja) pasa a texto grande de su color, separado de la línea vecina (la caja se montaba en ella)."""
    import kinetic_captions as KC
    import kinetic_paleta as PAL
    textos = [r for r in cue.get('runs') or [] if KC._espec(str(r.get('k') or '')).get('tipo') in ('texto', 'cinta')]
    cambiadas = [r for r in textos if str(r['k']).startswith('k tape')]
    if not cambiadas:
        return 0

    def medio(r):
        return KC.cap_de_size(r['k'], float(r['size']), DISENO[0]) / DISENO[1] / 2.0
    for r in cambiadas:
        color = str(r['k']).split(' ')[-1]
        r['k'] = 'k serif blanco' if r['k'].startswith('k tapes') else f"k hero {color if color in PAL.GRADIENTES and color != 'serif' else 'blanco'}"
        r.pop('rot', None)
    eje = max((r for r in textos if r not in cambiadas), key=medio, default=cambiadas[0])          # la grande no se mueve
    for lado in (1, -1):                                        # de la grande hacia abajo y hacia arriba
        previo = eje
        for r in sorted((r for r in textos if r is not eje and (r['y'] - eje['y']) * lado > 0.006), key=lambda r: (r['y'] - eje['y']) * lado):
            if r in cambiadas or previo in cambiadas:
                libre = previo['y'] + lado * (medio(previo) + medio(r) + 0.60 * min(medio(previo), medio(r)))
                if (libre - r['y']) * lado > 0:
                    r['y'] = round(libre, 4)
            previo = r
    alto = [(r['y'] - medio(r), r['y'] + medio(r)) for r in textos]
    cue['caja'] = [round(min(a for a, _b in alto), 4), round(max(b for _a, b in alto), 4)]
    return len(cambiadas)


def _sin_amro(cue, pack):
    """Estilo 2: el remate de Amro (pastilla, tachado, subrayado, fuego) pasa a uno de los principales de siempre, del mismo ancho y sin ocupar más alto."""
    import guion_captions as GC
    datos, n = GC.datos_variantes(pack), 0
    for r in cue.get('runs') or []:
        viejo = r.get('estilo') or cue.get('estilo')
        if r.get('rol') != 'main' or not (datos.get(int(viejo or 0)) or {}).get('amro'):
            continue
        nuevo, texto = (1 if 1 in datos else next(k for k, d in datos.items() if not d['amro'])), str(r.get('texto') or '')
        w = (GC.ancho_aprox(texto, viejo, pack) or 0.0) * float(r.get('zoom') or 1.0) / DISENO[0]
        natural = GC.ancho_main(texto, nuevo, pack)
        if not w or not natural:
            continue
        antes, luego = GC.extension_tinta(texto, viejo, w, pack), GC.extension_tinta(texto, nuevo, w, pack)
        f = min(1.0, sum(antes) / max(1e-6, sum(luego))) if antes and luego else 1.0
        if antes and luego:                                     # (centrada en el hueco que tenía)
            r['y'] = round(r['y'] + (antes[1] - antes[0]) / 2.0 - (luego[1] - luego[0]) * f / 2.0, 4)
        r.update(estilo=nuevo, texto=texto.upper() if datos[nuevo].get('mayus') else texto, zoom=round(w * DISENO[0] * f / natural, 3),
                 ancho_rel=round(natural / DISENO[0], 3))
        r.pop('salto', None)
        n += 1
    return n


# ------------------------------------------------------------------------------------------------------------------ el encaje
def _codigo(codigo, k, en_x, en_y):
    """El texto codificado del Estilo 5 (tipo_planificador.codificar) con el tamaño y el centro de sus tres líneas en el cuadro nuevo."""
    campos = str(codigo or '').split('|')
    for i in (3, 4, 5) if len(campos) == 9 else ():
        if campos[i].count(';') == 2:
            size, cx, cy = (float(v) for v in campos[i].split(';'))
            campos[i] = f'{size * k:.5f};{en_x(cx):.5f};{1.0 - en_y(1.0 - cy):.5f}'       # (cy va desde ABAJO, como en Fusion)
    return '|'.join(campos)


def adaptar(cues, ancho, alto, pack='Referencia'):
    """Pasa los bloques (planificados a 1080×1920) al timeline de ancho×alto, en su sitio. → {'pegatinas': n, 'remates': n} de las piezas cambiadas,
    o None si el cuadro ya es el del diseño y no se tocó nada."""
    if es_el_diseno(ancho, alto):
        return None
    ancho, alto = float(ancho), float(alto)
    rel, cambios = relacion(ancho, alto), {'pegatinas': 0, 'remates': 0}
    for cue in cues or []:
        runs = [r for r in cue.get('runs') or [] if isinstance(r, dict)]
        if abs(rel - 1.0) > PIEZA_9_16:
            if any(str(r.get('k') or '').startswith('k ') for r in runs):
                cambios['pegatinas'] += _sin_pegatinas(cue)
            elif any(r.get('rol') for r in runs):
                cambios['remates'] += _sin_amro(cue, pack)
        s, dx, dy = _del_bloque(cue, ancho, alto)
        k = s * DISENO[0] / ancho

        def en_x(x):
            return (dx + float(x) * DISENO[0] * s) / ancho

        def en_y(y):
            return (dy + float(y) * DISENO[1] * s) / alto
        for r in runs:
            if r.get('codigo'):                                 # Estilo 5: un clip a cuadro completo con sus tres líneas dentro
                r['codigo'] = _codigo(r['codigo'], k, en_x, en_y)
            else:
                if isinstance(r.get('x'), (int, float)):
                    r['x'] = round(en_x(r['x']), 5)
                if isinstance(r.get('y'), (int, float)):
                    r['y'] = round(en_y(r['y']), 5)
            if r.get('rol'):                                    # («guion»: su tamaño es el zoom del clip)
                r['zoom'] = round(float(r.get('zoom') or 1.0) * k, 3)
            for c in ('size', 'zx', 'zy'):
                if isinstance(r.get(c), (int, float)):
                    r[c] = round(r[c] * k, 4)
        if isinstance(cue.get('caja'), (list, tuple)) and len(cue['caja']) == 2:
            cue['caja'] = [round(en_y(v), 4) for v in cue['caja']]
        if isinstance(cue.get('linea_abajo'), (int, float)):
            cue['linea_abajo'] = round(cue['linea_abajo'] * DISENO[1] * s / alto, 4)
    return cambios


def para_el_registro(estilo, ancho, alto, cambios):
    """Lo que se anota en el Registro: nada cambia en silencio."""
    partes = [f'{estilo} en un timeline de {int(ancho)}×{int(alto)}: su diseño vertical, encajado como en el video sin editores.']
    if (cambios or {}).get('pegatinas'):
        partes.append(f'{cambios["pegatinas"]} pegatinas van como texto de color (su caja solo existe para vertical).')
    if (cambios or {}).get('remates'):
        partes.append(f'{cambios["remates"]} remates con pastilla, raya o fuego van con el principal de siempre (solo existen para vertical).')
    return ' '.join(partes)
