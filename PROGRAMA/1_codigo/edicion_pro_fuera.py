# CineCaptions · By Cinema Productions
# 1_codigo/edicion_pro_fuera.py — v6.14: la Edición PRO FUERA de DaVinci Resolve: los mismos clips y sonidos que van a su timeline, en Premiere Pro y en el MP4 de «Video sin editores».
"""
Hasta la 6.13 GO planificaba la PRO con Premiere y con «Video sin editores» y luego la tiraba sin decirlo. edicion_pro.aplicar(info={'via': 'fuera'})
hace todo menos hablar con Resolve (elige, viste, coloca sin tapar caras y renderiza con Remotion) y deja en plan['_datos'] lo que iba a colocar.

    preparar(plan, video, ancho, alto, fps, dur, efectos, decir) -> Pro | None        (en el hilo de GO; None = no hay nada que poner)
    Pro.clips      [{'ruta', 't0', 't1', 'desde', 'encima'}] en orden de dibujo; «encima» = por encima de los captions (emojis, luz del gancho…). 'dx', 'dy' = corrido
                   por el repaso de «Todo por ti» (repaso.py), en fracciones del cuadro
    Pro.motions    el video de «Motions completo» entero (su propia pista en Premiere; su propio MP4 en «Video sin editores») o None
    Pro.sonidos    [(t, archivo, dur)] · Pro.sonidos_motions   los de «Motions completo»
    Pro.mover      [(t0, t1, subir, a un lado)] captions que se apartan (px); Pro.quitar [(t0, t1)] captions que ya dice un motion
    Pro.faltan     lo que se pidió y no va fuera de Resolve (para el Registro: nada se pierde callado)
    a_premiere(pro, piezas, video)  mete los clips en las piezas de premiere_textos (mismo pedido, mismo panel)
    Capas(pro, …)            los fotogramas de los clips para render_sin_resolve.renderizar
    grabar_motions(pro, video, dur, principal)  «<video> (CineCaptions motions).mp4» con la voz y sus sonidos
"""
import contextlib
import copy
import json
import os
import shutil
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np

ORDEN = {'placa': 0, 'fondo': 1, 'velo': 2, 'detras': 3, 'delante': 4, 'subs': 5, 'subs2': 6, 'iconos': 7}     # (las pistas PRO de Resolve, de abajo arriba;
PERSONA, LUZ, MOTIONS = 8, 9, 10                                                                            # con las que van sobre los captions)
NOMBRES = {'detras': 'Captions detrás de ti', 'v1': 'el movimiento de cámara de Efectos (zoom y temblor)', 'video': 'los zooms y los tramos en blanco y negro sobre tu video', 'grafico': 'gráficos editables', 'motor': 'las animaciones (el motor Remotion no contestó)',
           'kit': 'los motions del Estilo 1 (solo existen en vertical)'}


class Pro:
    def __init__(self):
        self.clips, self.motions, self.sonidos, self.sonidos_motions = [], None, [], []
        self.mover, self.quitar, self.faltan, self.zoom = [], [], [], None
        self.unisono = []                                       # [(t0, t1)] donde el caption y su motion son una pieza (edicion_pro_unisono): ahí no va nada más
        self.gris, self.entradas = [], []                       # [(t0, t1)] en blanco y negro · [(t0, dur, desenfoque)] entradas con zoom (tocan el video)

    def __bool__(self):
        return bool(self.clips or self.motions or self.sonidos or self.zoom or self.gris or self.entradas)


def _es_hdr(video):
    """¿HLG (iPhone) o PQ? En Premiere no se le ponen encima copias de su propia imagen: saldrían de otro color. (En el MP4 da igual: va todo en color normal.)"""
    try:
        import av
        with av.open(str(video)) as c:
            return int(c.streams.video[0].codec_context.color_trc or 2) in (16, 18)
    except Exception:                                                         # (un audio suelto, la secuencia abierta)
        return False


def _info(video, ancho, alto, fps, dur):
    import edicion_pro as EP
    w, h, _d, f = EP.medir(str(video))
    clip = {'ini': 0, 'fin': max(1, int(round(dur * fps))), 'izq': 0, 'ruta': str(video) if w else '', 'fps': float(f or fps), 'res': f'{w or ancho}x{h or alto}',
            'fx': False, 'zx': 1.0, 'zy': 1.0, 'pan': 0.0, 'tilt': 0.0}
    return {'via': 'fuera', 'producto': '', 'fps': float(fps), 'ancho': int(ancho), 'alto': int(alto), 'inicio': 0, 'v1': [clip], 'sfx': [], 'ocupado': []}


@contextlib.contextmanager
def _captions_en_el_cuadro(ancho, alto):
    """La PRO sabe dónde están los captions por el manifiesto. En Resolve ya van encajados en el timeline (formato_cuadro); en el MP4 y en Premiere van en
    el diseño vertical y es render_sin_resolve quien los encaja: en un video horizontal, cuadrado o 4:5 la PRO creía que estaban en otro sitio (la barra
    de una cifra, encima del texto; un calendario, bajo una palabra). Mientras decide, lee una copia ya encajada (cada bloque lleva dentro el suyo)."""
    import edicion_pro as EP
    import edicion_pro_tema5 as T5
    import formato_cuadro as FC
    if FC.es_el_diseno(ancho, alto):
        yield
        return
    antes = EP.MANIFIESTO, T5.MANIFIESTO
    with tempfile.TemporaryDirectory(prefix='cinecaptions_pro_', ignore_cleanup_errors=True) as carpeta:
        try:
            m = json.loads(Path(EP.MANIFIESTO).read_text(encoding='utf-8'))
            for n, t in enumerate(m.get('tracks') or []):
                if t.get('style') not in ('guion', 'kinetic') or not t.get('data_path'):
                    continue
                datos = json.loads(Path(t['data_path']).read_text(encoding='utf-8'))
                nuevos = copy.deepcopy(datos.get('cues') or [])
                pack = str(((t.get('plantilla') or {}) if isinstance(t.get('plantilla'), dict) else {}).get('pack') or 'Referencia').split(' · ')[0]
                for c in nuevos:                                              # (los Estilos 3 y 7 dan su caja con las x: [x0, y0, x1, y1])
                    if isinstance(c.get('caja'), (list, tuple)) and len(c['caja']) == 4:
                        c['caja'] = [c['caja'][1], c['caja'][3]]
                FC.adaptar(nuevos, ancho, alto, pack)
                for c, original in zip(nuevos, datos.get('cues') or []):
                    c['_diseno'] = original                                   # (quien los DIBUJE para medirlos —render_sin_resolve.preparar— usa este)
                t['data_path'] = str(Path(carpeta) / f'captions_{n}.json')
                Path(t['data_path']).write_text(json.dumps(dict(datos, cues=nuevos), ensure_ascii=False), encoding='utf-8')
            copia = Path(carpeta) / 'manifiesto.json'
            copia.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8')
            EP.MANIFIESTO = T5.MANIFIESTO = copia
        except Exception:
            _registrar('los captions en este formato')
        try:
            yield
        finally:
            EP.MANIFIESTO, T5.MANIFIESTO = antes


def preparar(plan, video, ancho, alto, fps, dur, efectos=None, decir=None, neon_mp4=False, con_sonido=True, mp4=False):
    """`neon_mp4`: el Estilo 1 en el MP4: sus captions, su cámara, su kit y su píldora los dibuja kit_neon_mp4; de aquí, los emojis, la luz y Motions completo.
    `mp4`: para render_sin_resolve, que lee la persona y la luz de sus clips de origen (sin volver a grabarlos con alfa)."""
    import edicion_pro as EP
    pro = Pro()
    fps = float(fps)
    if plan and (not plan.get('ligero') or (plan.get('opciones') or {}).get('pro_motions_completo')):     # («Motions completo» va también sin la PRO)
        with _captions_en_el_cuadro(ancho, alto):
            ok, _m = EP.aplicar(plan, al_estado=decir, info=_info(video, ancho, alto, fps, dur))
        d = plan.pop('_datos', None) if ok else None
        pro.unisono = [(p['ini'], p['fin']) for p in plan.get('piezas') or [] if isinstance(p, dict) and (p.get('pieza') == 'unisono' or EP.de_tema(p))]
        for g in (d or {}).get('graficos') or []:
            ruta, t0, capa = str(g['archivo']), int(g['ini']) / fps, g.get('capa')
            if neon_mp4 and capa not in ('iconos', 'motions'):
                continue
            if ruta.lower().endswith('.ograf'):
                pro.faltan.append(NOMBRES['grafico'])
                continue
            if capa == 'motions' and not g.get('frames'):
                pro.motions = {'ruta': ruta, 'dur': float(g.get('dur') or dur)}
                continue
            largo = float(g['frames']) / fps if g.get('frames') else float(g.get('dur') or 0) or 3.0
            z = MOTIONS if capa == 'motions' else ORDEN.get(capa, 4)
            pro.clips.append({'ruta': ruta, 't0': t0, 't1': min(float(dur), t0 + largo), 'desde': int(g.get('desde') or 0) / fps, 'encima': z >= 7, 'z': z,
                              'nombre': str(g.get('nombre') or '').replace('PRO · ', ''), 'texto': _lo_que_dice(plan, capa, t0, fps)})
        if d:
            for s in d.get('sonidos') or []:
                (pro.sonidos_motions if s.get('de_motions') and pro.motions else pro.sonidos).append((int(s['ini']) / fps, s['archivo'], s.get('dur')))
            cues = list(d.get('mover') or [])
            hdr = not mp4 and bool(d.get('encima')) and _es_hdr(video)
            for e in d.get('encima') or []:                                   # «detrás de ti»: la persona, encima de esos captions, que suben sobre su cabeza
                ruta = None if neon_mp4 or hdr or e.get('modo') != 'clip' else e['archivo'] if mp4 else _persona(e, ancho, alto)
                if ruta is None:
                    pro.faltan.append(NOMBRES['detras'] + (' (tu video es HDR)' if hdr else ''))
                    continue
                pro.clips.append({'ruta': str(ruta), 't0': int(e['ini']) / fps, 't1': int(e['fin']) / fps, 'desde': 0.0, 'encima': True, 'z': PERSONA,
                                  'persona': mp4, 'recorte': int(e.get('recorte_px') or 0)})
                cues += e.get('cues') or []
            if not neon_mp4:
                pro.mover = [(int(m['ini']) / fps, int(m['fin']) / fps, float(m.get('subir') or 0), float(m.get('mover') or 0)) for m in cues]
                pro.quitar = [(int(a) / fps, int(b) / fps) for a, b in d.get('sin_captions') or []]
                pro.gris = [(int(a) / fps, int(b) / fps) for a, b in list(d.get('gris') or []) + list(d.get('gris_foco') or [])]
                pro.entradas = [(int(z[0]) / fps, int(z[2]) / fps, float(z[3]) if len(z) > 3 else 0.0) for z in d.get('zoom') or []]
            if plan.get('_sin_animar'):
                cuales = plan.get('_sin_animar_cuales') or ''
                pro.faltan.append(f"{plan['_sin_animar']} animación(es) que Remotion no sacó: {cuales}" if cuales else NOMBRES['motor'])
    for e in (efectos or {}).get('eventos') or []:
        try:
            _efecto(pro, e, ancho, alto, fps, con_sonido, mp4 and not neon_mp4)
        except Exception:
            _registrar(f"efecto «{e.get('asset') or e.get('tipo')}»")
    for c in pro.clips:                                                       # (en Premiere, un clip más largo que el video alargaba la secuencia sobre negro)
        c['t1'] = min(float(dur), c['t1'])
    pro.clips = [c for c in pro.clips if c['t1'] - c['t0'] >= 1.0 / fps]
    pro.clips.sort(key=lambda c: (c['z'], c['t0']))
    return pro if pro or pro.faltan else None


def _lo_que_dice(plan, capa, t0, fps):
    """El texto que enseña el gráfico de esa capa que empieza en `t0` (para el repaso: ¿tiene que ver con lo que se dice?)."""
    try:
        import vigilante_pro
        return ' '.join(x for p in plan.get('piezas') or [] if p.get('capa') == capa and abs(float(p['ini']) - t0) <= 1.0 / fps for x in vigilante_pro._texto_visible(p.get('valores')))
    except Exception:
        return ''


def correr(a, dx, dy):
    """El fotograma `a` (alto, ancho, canales) corrido dx, dy (fracciones del cuadro); lo que entra por el otro lado, transparente."""
    alto, ancho = a.shape[:2]
    x, y = int(round(dx * ancho)), int(round(dy * alto))
    b = np.zeros_like(a)
    b[max(0, y):alto + min(0, y), max(0, x):ancho + min(0, x)] = a[max(0, -y):alto - max(0, y), max(0, -x):ancho - max(0, x)]
    return b


def _efecto(pro, e, ancho, alto, fps, con_sonido=True, mp4=False):
    """Lo de la página Efectos: la intro del «Gancho del inicio» (la luz, su golpe y su zoom), las transiciones de luz, los efectos puestos a mano en una
    palabra y el audio extra (`con_sonido`: no, si el Sonido de GO ya manda). En Resolve la luz va en modo Pantalla: en el MP4, igual; en Premiere, como
    clip con alfa, que vale en cualquier pista."""
    tipo, t0 = e.get('tipo'), float(e.get('ini') or 0.0)
    if tipo == 'v1':
        pro.zoom = e.get('intro_gancho')
        if any(e.get(k) for k in ('zoom', 'temblor', 'transicion', 'fondo', 'zoom_saltos')):
            pro.faltan.append(NOMBRES['v1'])
        return
    if tipo in ('sonido', 'musica'):
        if Path(str(e.get('archivo') or '')).is_file() and (con_sonido or str(e.get('asset') or '').startswith('Intro ')):
            pro.sonidos.append((t0, e['archivo'], e.get('dur')))
        return
    if tipo == 'voz_ai':
        return
    ruta = seq = None
    if e.get('gancho'):
        import estilos_pro
        import intros_gancho as IG
        ruta = IG.preparar_clip(estilos_pro.variante('gancho', e['gancho'].get('id')) or IG.automatica(), e['gancho'].get('colores') or {}, ancho, alto, fps)
    elif tipo == 'corte':
        import efectos_visuales as EV
        ruta = EV._clip('corte', e['asset'], 'h' if ancho > alto * 1.2 else 'v')
    else:
        import efectos_extra as EX
        listo = EX.preparar(e, ancho, alto, []) or {}
        ruta, seq = listo.get('archivo') if (listo.get('modo') or 'screen') == 'screen' else None, listo.get('secuencia')
    if not ruta and not seq:
        pro.faltan.append(f"el efecto «{e.get('asset') or tipo}»")
        return
    if mp4 and ruta:
        import av
        with av.open(str(ruta)) as c:
            clip, largo = ruta, float(c.duration or 1e6) / 1e6
    else:
        clip, largo = _con_alfa(ruta, seq, ancho, alto)
    pro.clips.append({'ruta': str(clip), 't0': t0, 't1': t0 + largo, 'desde': 0.0, 'encima': True, 'z': LUZ, 'luz': str(ruta) if ruta else None})


def _con_alfa(mp4, seq, ancho, alto):
    """Un clip de luz sobre negro (alfa = lo más claro de cada píxel y el color sin él: compuesto queda casi igual que en Pantalla) o una secuencia de PNG
    → ProRes 4444 con alfa del tamaño del video. En caché al lado del original."""
    import av
    base = Path(mp4) if mp4 else Path(seq['patron']).parent
    sal = base.with_name(f'{base.stem}_{ancho}x{alto}.alfa.mov')
    if sal.is_file() and sal.stat().st_size > 2000:
        with av.open(str(sal)) as c:
            return sal, float(c.duration or 1e6) / 1e6

    def cuadros():
        if not mp4:
            from PIL import Image
            for k in range(1, int(seq['n']) + 1):
                yield np.asarray(Image.open(seq['patron'] % k).convert('RGBA').resize((ancho, alto)))
            return
        for fr in c.decode(c.streams.video[0]):
            rgb = fr.reformat(width=ancho, height=alto, format='rgb24').to_ndarray()
            a = np.clip((rgb.max(axis=2).astype(np.float32) - 4.0) * (255.0 / 251.0), 0, 255)      # (4: el ruido del negro del H.264)
            yield np.dstack([np.clip(rgb * (255.0 / np.maximum(a, 1.0))[..., None], 0, 255), a]).astype(np.uint8)
    c = av.open(str(mp4)) if mp4 else None
    try:
        fps = Fraction(c.streams.video[0].average_rate or 30) if c else Fraction(30)
        return sal, _grabar_alfa(sal, cuadros(), ancho, alto, fps)
    finally:
        if c is not None:
            c.close()


def _persona(e, ancho, alto):
    """La persona recortada de un tramo «detrás de ti», al tamaño del video y sin lo de abajo del corte (en Resolve es el Recorte del clip)."""
    import av
    origen, corte = Path(e['archivo']), int(e.get('recorte_px') or 0)
    sal = origen.with_name(f'{origen.stem}_{ancho}x{alto}_{corte}.alfa.mov')
    if sal.is_file() and sal.stat().st_size > 2000:
        return sal
    with av.open(str(origen)) as c:
        v = c.streams.video[0]

        def cuadros():
            for fr in c.decode(v):
                a = fr.to_ndarray(format='rgba')
                if corte:
                    a = a.copy()
                    a[max(0, a.shape[0] - corte):, :, 3] = 0
                if a.shape[:2] != (alto, ancho):
                    from PIL import Image
                    a = np.asarray(Image.fromarray(a).resize((ancho, alto), Image.LANCZOS))
                yield a
        _grabar_alfa(sal, cuadros(), ancho, alto, Fraction(v.average_rate or 30))
    return sal


def _grabar_alfa(sal, cuadros, ancho, alto, fps):
    """RGBA → ProRes 4444 con alfa, BT.709 (el de la capa de captions de Premiere). Devuelve los segundos."""
    import av
    import render_sin_resolve as RSR
    tmp, n = sal.with_suffix('.tmp.mov'), 0
    with av.open(str(tmp), 'w') as o:
        vs, _n, formato = RSR._abrir_codificador_alfa(o, fps, ancho, alto)
        for rgba in cuadros:
            nf = RSR._cuadro_yuva10(RSR.planos_yuva10(rgba), ancho, alto) if formato else av.VideoFrame.from_ndarray(np.ascontiguousarray(rgba), format='rgba')
            nf.pts, nf.time_base, n = n, 1 / fps, n + 1
            for p in vs.encode(nf):
                o.mux(p)
        for p in vs.encode(None):
            o.mux(p)
    tmp.replace(sal)
    return float(n / fps)


def ajustar(items, pro):
    """Los captions ya dibujados (capas de render_sin_resolve o piezas de Premiere) con lo que manda la PRO: los que ya dice un motion, fuera; los que
    taparían una cara o van detrás de la persona, a su sitio."""
    salen = []
    for c in items:
        t = float(c['t0']) + 0.02
        if any(a <= t < b for a, b in pro.quitar):
            continue
        sube, lado = next(((px, mx) for a, b, px, mx in pro.mover if a - 0.05 <= t < b), (0.0, 0.0))
        if abs(sube) >= 0.5 or abs(lado) >= 0.5:
            c = dict(c)
            for k, d in (('x', lado), ('y', -sube)):
                c[k] = int(round(c[k] + d)) if isinstance(c[k], (int, np.integer)) else round(float(c[k]) + d, 2)
            if (c.get('anim') or {}).get('po'):
                c['anim'] = dict(c['anim'], po=[[k[0], round(k[1] + lado, 2), round(k[2] - sube, 2)] for k in c['anim']['po']])
        salen.append(c)
    return salen


# ------------------------------------------------------------------------------------------------------------------------ Premiere Pro
def _copia(ruta, carpeta):
    """El clip junto a las demás piezas del proyecto: la caché de la PRO se limpia sola y Premiere se quedaría sin él."""
    carpeta.mkdir(parents=True, exist_ok=True)
    d = carpeta / Path(ruta).name
    if not d.exists() or d.stat().st_size != Path(ruta).stat().st_size:
        shutil.copyfile(ruta, d)
    return str(d)


def _con_imagen(video):
    try:
        import av
        with av.open(str(video)) as c:
            return bool(c.streams.video)
    except Exception:
        return False


def _tramos_del_video(pro, video, ancho, alto, carpeta):
    """El panel no toca el clip del usuario: los tramos con zoom o en blanco y negro van como una copia de esos segundos, ya hecha, justo encima de V1.
    [(archivo, t0, t1)]. Con un video HDR no (la copia saldría de otro color) ni con la secuencia abierta (no se sabe qué hay en V1)."""
    tramos = [(a, b) for a, b in pro.gris] + [(t, t + d) for t, d, _b in pro.entradas]
    if pro.zoom:
        import intros_gancho as IG
        tramos.append((0.0, float(IG.ZOOMS[pro.zoom]['d'])))
    placas = [(c['t0'], c['t1']) for c in pro.clips if c['z'] == ORDEN['placa']]
    tramos = [(a, b) for a, b in tramos if not any(x <= a + 0.05 and b - 0.05 <= y for x, y in placas)]       # (la placa del Estilo 1 los taparía, y ya trae el zoom)
    if not tramos:
        return []
    import av
    import render_sin_resolve as RSR
    salen = []
    try:
        if _es_hdr(video):
            raise ValueError('HDR')
        with av.open(str(video)) as c:
            v = c.streams.video[0]
            derecho = RSR.LectorRGB(v)
            fps, inicio = Fraction(v.average_rate or 30), float((v.start_time or 0) * v.time_base)
            carpeta.mkdir(parents=True, exist_ok=True)
            for a, b in sorted(tramos):
                sal = carpeta / f'video_{int(a * 1000)}_{int(b * 1000)}.mov'
                c.seek(int(max(0.0, a + inicio) / v.time_base), stream=v)

                def cuadros():
                    for fr in c.decode(v):
                        t = float(fr.time) - inicio
                        if t >= b - 1e-3:
                            return
                        if t < a - 0.5 / float(fps):
                            continue
                        arr = base(pro, derecho(fr), t)
                        yield np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)])
                largo = _grabar_alfa(sal, cuadros(), ancho, alto, fps)
                if largo > 0:
                    salen.append((str(sal), a, a + largo))
    except Exception as e:
        pro.faltan.append(NOMBRES['video'] + (' (es HDR)' if str(e) == 'HDR' else ' (en tu secuencia abierta no se toca lo que ya tienes)' if not _con_imagen(video) else ''))
        return []
    return salen


def a_premiere(pro, piezas, video):
    """Los clips, como imágenes del pedido (colocar.jsx importa un .mov igual que un PNG): los de debajo de los captions en los carriles más bajos, los
    de encima en los más altos y «Motions completo» el último, solo en su pista (como PRO-MOTIONS en Resolve)."""
    import premiere_textos as PT
    W, H, carpeta = piezas['ancho'], piezas['alto'], Path(piezas['carpeta']) / 'edicion_pro'

    def pieza(ruta, t0, t1, dx=0.0, dy=0.0):
        return {'ruta': _copia(ruta, carpeta) if Path(ruta).parent != carpeta else str(ruta), 'x': W * (0.5 + dx), 'y': H * (0.5 + dy), 'ancho': W, 'alto': H, 't0': t0, 't1': t1,
                'entrada': 0.0, 'k': 'pro'}
    debajo = [pieza(ruta, a, b) for ruta, a, b in _tramos_del_video(pro, video, W, H, carpeta)]
    debajo += [pieza(c['ruta'], c['t0'], c['t1'], c.get('dx', 0.0), c.get('dy', 0.0)) for c in pro.clips if not c['encima']]
    encima = [pieza(c['ruta'], c['t0'], c['t1'], c.get('dx', 0.0), c.get('dy', 0.0)) for c in pro.clips if c['encima'] and not c['desde']]
    if len(encima) < sum(1 for c in pro.clips if c['encima']):
        pro.faltan.append('los tramos marcados de Motions completo')
    piezas['textos'], piezas['imagenes'] = ajustar(piezas['textos'], pro) or piezas['textos'], ajustar(piezas['imagenes'], pro)     # (sin ningún texto el panel no coloca)
    PT._a_fotogramas(debajo + encima, piezas['fps'])
    abajo, arriba = PT._carriles(debajo), PT._carriles(encima)
    if pro.motions:
        m = pieza(pro.motions['ruta'], 0.0, min(pro.motions['dur'], piezas['duracion'] or pro.motions['dur']))
        PT._a_fotogramas([m], piezas['fps'])
        m['pista'] = arriba
        encima.append(m)
        arriba += 1
    for im in piezas['imagenes']:
        im['pista'] += abajo
    imagenes = abajo + piezas['carriles_imagen']
    for im in encima:
        im['pista'] += imagenes + piezas['carriles_texto']
    piezas['imagenes'] = debajo + piezas['imagenes'] + encima
    piezas['carriles_imagen'], piezas['carriles_texto'] = imagenes, piezas['carriles_texto'] + arriba
    avisar_de_lo_que_falta(pro, 'Premiere Pro')
    if any(c['z'] == ORDEN['delante'] for c in pro.clips) and not _con_imagen(video):      # (la secuencia abierta: GO solo tiene su audio)
        try:
            import registro
            registro.aviso('Edición PRO en tu secuencia de Premiere Pro: aquí CineCaptions solo oye tu video, no lo ve. Mira que ningún gráfico tape una cara; '
                           'si alguno la tapa, muévelo: cada uno es un clip suelto en su pista.', 'edición pro')
        except Exception:
            pass
    return piezas


# ------------------------------------------------------------------------------------------------------------------------ MP4
class _Clip:
    def __init__(self, c, ancho, alto):
        self.c, self.ancho, self.alto, self.cont, self.it, self.sig, self.cuadro = c, ancho, alto, None, None, None, None

    def en(self, t):
        """Su fotograma en el segundo `t` del video (se leen en orden): RGBA; una luz sobre negro, RGB (va en modo Pantalla); la persona, solo su recorte."""
        import av
        if self.cont is None:
            self.cont = av.open(str(self.c.get('luz') or self.c['ruta']))
            v = self.cont.streams.video[0]
            # (por fotogramas, FFmpeg guarda uno por hilo: un ProRes 4K con alfa en un equipo de 28 hilos eran 1,5 GB por clip abierto)
            v.codec_context.thread_type, v.codec_context.thread_count = 'SLICE' if v.codec_context.name.startswith('prores') else 'AUTO', min(6, os.cpu_count() or 2)
            if self.c['desde'] > 0.5:
                self.cont.seek(int(self.c['desde'] / v.time_base), stream=v)
            self.it = self.cont.decode(v)
            self.sig = next(self.it, None)
        local, fr = t - self.c['t0'] + self.c['desde'] + 1e-4, None
        while self.sig is not None and (self.cuadro is None and fr is None or float(self.sig.time or 0.0) <= local):
            fr, self.sig = self.sig, next(self.it, None)
        if fr is not None:
            corte = self.c.get('recorte', 0) / float(fr.height)
            if (fr.width, fr.height) != (self.ancho, self.alto):
                fr = fr.reformat(width=self.ancho, height=self.alto)
            self.cuadro = fr.to_ndarray(format='rgb24' if self.c.get('luz') else 'rgba')
            if self.c.get('dx') or self.c.get('dy'):                          # (lo corrió el repaso de «Todo por ti»)
                self.cuadro = correr(self.cuadro, self.c.get('dx', 0.0), self.c.get('dy', 0.0))
            if self.c.get('persona'):
                self.cuadro = self.cuadro[..., 3].copy()
                if corte:
                    self.cuadro[int(round(self.alto * (1.0 - corte))):] = 0
        return self.cuadro

    def cerrar(self):
        if self.cont is not None:
            self.cont.close()
        self.cont = self.it = self.sig = None


def _zoom_gancho(arr, tipo, t):
    """El zoom de la intro sobre un fotograma RGB de 8 bits: la misma cuenta que intros_gancho.zoom_np, que en coma flotante y con el cuadro duplicado por
    los cuatro lados pedía 1,7 GB por fotograma en 4K (y se componen seis a la vez). Aquí el espejo de los bordes solo mide lo que el giro o la sacudida asoman."""
    import math

    import intros_gancho as IG
    from PIL import Image
    s, ang, dx, dy, zb, db, sep = IG._curva(tipo, t)
    if s <= 1.0001 and abs(ang) < 1e-3 and abs(dx) < 1e-5 and abs(dy) < 1e-5 and zb < 1e-4 and db < 1e-4 and sep < 1e-5:
        return arr
    h, w = arr.shape[:2]
    a = math.radians(-ang)
    pasos = [(s * (1.0 + zb * k / 5.0), 0.0) for k in range(6)] if zb > 1e-3 else [(s, db * (k / 5.0 - 0.5)) for k in range(6)] if db > 1e-3 else [(s, 0.0)]
    vistas = []                                                               # (de cada píxel de salida al de entrada, sin contar el borde)
    for escala, ddy in pasos:
        ca, sa = math.cos(a) / escala, math.sin(a) / escala
        cx, cy = w / 2.0 - dx * w, h / 2.0 - (dy + ddy) * h
        vistas.append((ca, sa, cx - ca * w / 2.0 - sa * h / 2.0, -sa, ca, cy + sa * w / 2.0 - ca * h / 2.0))
    sale = max(max(-x, x - w, -y, y - h) for v in vistas for i in (0, w) for j in (0, h)
               for x, y in ((v[0] * i + v[1] * j + v[2], v[3] * i + v[4] * j + v[5]),))
    borde = 0 if sale <= 0.01 else min(min(w, h) - 1, int(sale) + 3)
    im = Image.fromarray(np.pad(arr, ((borde, borde), (borde, borde), (0, 0)), mode='reflect') if borde else arr)
    suma = None
    for v in vistas:
        una = im.transform((w, h), Image.AFFINE, (v[0], v[1], v[2] + borde, v[3], v[4], v[5] + borde), resample=Image.BILINEAR)
        if len(vistas) == 1:
            suma = np.array(una)
            break
        suma = np.asarray(una).astype(np.uint16) if suma is None else np.add(suma, np.asarray(una), out=suma)
    if len(vistas) > 1:
        suma = ((suma + len(vistas) // 2) // len(vistas)).astype(np.uint8)
    k = int(round(sep * w)) if sep > 1e-4 else 0
    if k:                                                                     # (el rojo a un lado y el azul al otro)
        suma[..., 0], suma[..., 2] = np.roll(suma[..., 0], -k, axis=1), np.roll(suma[..., 2], k, axis=1)
    return suma


def base(pro, arr, t):
    """El fotograma del video con lo que la PRO le hace a él: el zoom del gancho, las entradas con zoom y desenfoque y los tramos en blanco y negro."""
    if pro.zoom:
        import intros_gancho as IG
        if t < float(IG.ZOOMS[pro.zoom]['d']):
            arr = np.ascontiguousarray(_zoom_gancho(arr, pro.zoom, t))
    for t0, dur, borroso in pro.entradas:
        if t0 - 1e-4 <= t < t0 + dur:                                         # (la misma curva que la comp de Fusion: colocar_pro._comp_zoom)
            from PIL import Image, ImageFilter
            alto, ancho = arr.shape[:2]
            k = 1.0 + 0.12 * (1.0 - min(1.0, (t - t0) / (0.8 * dur))) ** 3
            w, h = ancho / k, alto / k
            im = Image.fromarray(arr).resize((ancho, alto), Image.BICUBIC, box=((ancho - w) / 2, (alto - h) / 2, (ancho + w) / 2, (alto + h) / 2))
            arr = np.array(im.filter(ImageFilter.GaussianBlur(0.5 * borroso * (1.0 - (t - t0) / dur) ** 3)))
    if any(a - 1e-4 <= t < b for a, b in pro.gris):
        gris = arr[..., 0] * np.float32(0.2126)
        gris += arr[..., 1] * np.float32(0.7152)
        gris += arr[..., 2] * np.float32(0.0722)
        arr = np.ascontiguousarray(np.repeat((gris + 0.5).astype(np.uint8)[..., None], 3, axis=2))
    return arr


class Capas:
    """Los clips de la PRO mientras se graba el MP4: `en(t)` (en orden, un solo hilo) → (los de debajo de los captions, los de encima)."""

    def __init__(self, pro, ancho, alto):
        self.pro, self.clips = pro, [_Clip(c, ancho, alto) for c in pro.clips]
        self.a_la_vez = max((sum(1 for o in pro.clips if o['t0'] <= c['t0'] < o['t1']) for c in pro.clips), default=0)      # (para saber cuánta memoria pide)

    def en(self, t):
        debajo, encima = [], []
        for k in self.clips:
            if k.c['t0'] - 1e-4 <= t < k.c['t1'] - 1e-4:
                try:
                    a = k.en(t)
                except Exception:                                             # un clip que no se lee no arrastra al video
                    _registrar(Path(k.c['ruta']).name)
                    k.c = dict(k.c, t1=-1.0)
                    a = None
                if a is not None:
                    (encima if k.c['encima'] else debajo).append(a)
            elif t >= k.c['t1'] and k.cont is not None:
                k.cerrar()
        return debajo, encima

    def base(self, arr, t):
        return base(self.pro, arr, t)

    @staticmethod
    def poner(arr, a, limpio=None):
        """`a` encima de `arr` (RGB, se modifica): con su alfa; una luz, en modo Pantalla como en Resolve; la persona de «detrás de ti» (solo su recorte),
        con los píxeles de `limpio`, el mismo fotograma sin captions: la imagen no se comprime otra vez ni cambia de color (un video HDR, un zoom)."""
        if a.ndim == 2:
            from kit_neon_mp4 import _mezclar
            _mezclar(arr, np.dstack([limpio, a]))
        elif a.shape[2] == 4:
            from kit_neon_mp4 import _mezclar
            _mezclar(arr, a)
        else:
            arr[:] = 255 - ((255 - arr.astype(np.uint16)) * (255 - a.astype(np.uint16)) + 127) // 255

    def cerrar(self):
        for k in self.clips:
            k.cerrar()


def grabar_motions(pro, video, dur, principal):
    """«Motions completo» va encima de todo y tapa el video: en Resolve y Premiere se recorta en su pista; aquí es un segundo MP4 (sin volver a comprimir
    la imagen) con la voz y sus sonidos, para usarlo entero o a trozos. `principal` = el MP4 de los captions (se nombra como él). Devuelve su ruta."""
    import av
    import render_sin_resolve as RSR
    video = Path(video)
    destino = Path(principal)
    destino = destino.with_name(destino.name.replace('(CineCaptions', '(CineCaptions motions', 1))
    mezcla = RSR.mezclar_audio(video, [], dur, extra=pro.sonidos_motions)
    tmp = destino.with_name(f'.~{destino.stem}.mp4')
    try:
        with av.open(pro.motions['ruta']) as e, av.open(str(tmp), 'w', format='mp4', options={'movflags': '+faststart'}) as o:
            v = e.streams.video[0]
            vs = o.add_stream_from_template(v)
            aus = o.add_stream('aac', rate=RSR.SR, layout='stereo') if mezcla is not None else None
            pos, paso = 0, 1024

            def audio(hasta):
                nonlocal pos
                while aus is not None and pos + paso <= min(mezcla.shape[1], int(hasta * RSR.SR)):
                    af = av.AudioFrame.from_ndarray(np.ascontiguousarray(mezcla[:, pos:pos + paso]), format='fltp', layout='stereo')
                    af.sample_rate, af.pts, af.time_base = RSR.SR, pos, Fraction(1, RSR.SR)
                    for p in aus.encode(af):
                        o.mux(p)
                    pos += paso
            for p in e.demux(v):
                if p.dts is None:
                    continue
                t = float(p.dts * p.time_base)
                p.stream = vs
                o.mux(p)
                audio(t + 0.5)
            audio(dur)
            for p in (aus.encode(None) if aus is not None else ()):
                o.mux(p)
        return str(RSR.poner_aunque_este_abierto(tmp, destino))
    finally:
        tmp.unlink(missing_ok=True)


def avisar_de_lo_que_falta(pro, destino):
    if pro is None or not pro.faltan:
        return
    try:
        import registro
        registro.aviso(f"Edición PRO en {destino}: esta vez va sin esto: {'; '.join(dict.fromkeys(pro.faltan))}.", 'edición pro')
    except Exception:
        pass


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Edición PRO fuera de Resolve · {que}')
    except Exception:
        pass


# ------------------------------------------------------------------------------------------------------------------------ GO
def de_go(app, video, medidas, destino, decir=None):
    """La PRO del GO en marcha (los planes que dejó `app`, la ventana) para Premiere Pro o el MP4. `medidas` = {'ancho','alto','fps','duracion'}.
    None = nada que poner. Nunca rompe GO: ante un fallo, el video sale con sus captions y el Registro lo dice."""
    try:
        plan, efectos = getattr(app, '_pro_plan', None), getattr(app, '_efectos_plan', None)
        if plan and plan.get('video') and Path(plan['video']).resolve() != Path(video).resolve():
            plan = None                                                       # (el plan de otro video, de un GO anterior)
        if not medidas.get('duracion') or medidas.get('solo_audio'):
            return None
        en_mp4, neon_mp4 = destino != 'Premiere Pro', False
        neon = getattr(app, '_kitneon', None) or {}
        sin_kit = False
        if medidas['ancho'] > medidas['alto']:                                # (los clips del kit neón son verticales: en horizontal, los captions de siempre y
            neon = {}                                                         # «Motions completo» con las tarjetas de los demás estilos: el neón salía casi vacío,
            if plan and plan.get('tema') == 'neon':                           # con los textos fuera del cuadro; sin `_palabras`, edicion_pro no usa el neón)
                sin_kit, plan = bool(plan.get('kitneon_motions')), dict(plan, kitneon_motions=None, _palabras=None)
        if plan and plan.get('tema') == 'neon' and neon.get('escena'):
            neon_mp4 = en_mp4
            kit = plan.get('kitneon_motions') or []
            plan = dict(plan, kitneon=neon['escena'], kitneon_texto=not en_mp4, **({'kitneon_motions': None, '_kit_motions': kit} if en_mp4 else {}))
        if hasattr(app, '_con_efectos_a_mano'):
            efectos = app._con_efectos_a_mano(efectos, str(video))
        pro = preparar(plan, video, medidas['ancho'], medidas['alto'], medidas['fps'], medidas['duracion'], efectos, decir, neon_mp4,
                       con_sonido=not getattr(app, '_director_res', None), mp4=en_mp4)
        if sin_kit:
            pro = pro or Pro()
            pro.faltan.append(NOMBRES['kit'])
        if pro is not None and neon_mp4:                                      # (los emojis, nunca encima de un motion del kit)
            if kit and not plan.get('ligero'):                                # (la placa del Estilo 1 ya trae el zoom del gancho: kit_neon_placa.para_pro; aquí iba dos veces)
                pro.zoom = None
            pro.clips = [c for c in pro.clips if c['z'] != ORDEN['iconos'] or c.get('nombre') == 'MotionTema' or not any(c['t0'] < m['fin'] and m['ini'] < c['t1'] for m in kit)]
        if pro is not None and plan:
            import todo_por_ti                                                # v6.14: «Todo por ti» repasa lo que va a entregar (solo con él puesto)
            todo_por_ti.repasar(app, plan, pro, video, medidas, decir, con_captions=not neon_mp4)
        if not neon_mp4:                                                      # v6.14: con la PRO o sin ella: los captions que este video no deja leer, con su sombra
            import lectura                                                    # (los del Estilo 1 en el MP4, en kit_neon_mp4)
            pro = lectura.en_go(app, pro, video, medidas, en_mp4, decir)
        if en_mp4:
            avisar_de_lo_que_falta(pro, destino)                              # (en Premiere, al armar las piezas: a_premiere)
        return pro
    except Exception:
        _registrar(destino)
        return None
