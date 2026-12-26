# CineCaptions · By Cinema Productions
# 1_codigo/propuestas_obra.py — v6.14: el taller de las propuestas de «Todo por ti»: graba UNA (su muestra corta o el video entero) sin DaVinci ni Premiere.
"""
Corre en un proceso aparte (propuestas.py lo lanza con `--propuesta <buzón>`): lo que «Todo por ti» pone por encima de las preferencias es de todo el
proceso, y así una grabación en segundo plano no toca el programa abierto, se puede cortar de golpe y va con la prioridad que toque.

    recortar(video, t0, t1, salida)     los segundos de la muestra, en pequeño (el lado corto a 360) y con su sonido. Una sola vez para las tres
    montar(video, palabras, …, d)       captions + Edición PRO + sonido con la decisión `d`, a un MP4 (los mismos motores que GO sin editores)
    capas(video, obra, …)               cada texto, cada motion y cada sonido, sueltos: con ellos ordenar_entrega.entregar arma la carpeta y el proyecto para retocar
    de_go(archivo, mp4, …)              la elegida, si GO ya la grabó en un MP4: con la edición que dejó guardada (propuestas.guardar_obra) solo faltan sus capas

Se entienden por archivos en el buzón (en el .exe sin consola Python no tiene ni entrada ni salida): `orden.json` es el trabajo, {'modo': 'muestra' | 'entera' | 'adios',
'n', 'tanda': tanda.json, 'letra', 'salida', …}, y aquí se va añadiendo a `avisos.jsonl` una línea por novedad: {'n', 'p': 0–1, 't': texto} al avanzar, {'n', 'ruta'} en
cuanto el video existe y {'n', 'fin': {...}} al acabar. Un mismo taller sirve para varias muestras: lo cargado y las caras ya buscadas valen para la siguiente.
La pausa es un archivo (`pausa`) al lado de la tanda: se mira entre fotogramas y entre pasos (una tanda de animaciones ya empezada termina antes).
"""
import json
import os
import shutil
import sys
import threading
import time
import types
from fractions import Fraction
from pathlib import Path

CORTO = 360                              # el lado corto de la muestra
FPS_MUESTRA = 30.0
NOTA_MUSICA = 'La música (pista A4) está hecha para este video, con código: no usa grabaciones de nadie y no hay que citarla. Para quitarla, apaga ese clip.'


class Cortado(Exception):
    pass


def limpio(nombre, largo=60):
    """Un nombre de archivo sin acentos ni signos raros."""
    import ordenar_entrega
    return ordenar_entrega.nombre_limpio(str(nombre or ''), largo)


# ------------------------------------------------------------------------------------------------------------------------------ la muestra
def recortar(video, t0, t1, salida, corto=CORTO):
    """MP4 pequeño de esos segundos. Con el audio del timeline abierto de Resolve, la imagen sale de los clips de V1 (mirada._fuentes). -> (ancho, alto, fps)"""
    import av
    import numpy as np
    import lectura
    import mirada
    import render_sin_resolve as RSR
    fuentes = mirada._fuentes(video)
    if not fuentes:
        raise RuntimeError('ese archivo no tiene imagen')
    med = RSR.medir_video(fuentes[0][2])
    k = min(1.0, corto / float(min(med['ancho'], med['alto'])))
    w, h = int(round(med['ancho'] * k / 2)) * 2, int(round(med['alto'] * k / 2)) * 2
    fps = Fraction(min(FPS_MUESTRA, float(med['fps'] or 30.0))).limit_denominator(1001)
    n = max(1, int(round((t1 - t0) * float(fps))))
    temporal = Path(salida).with_suffix('.tmp.mp4')
    sonido = RSR._leer_audio(str(video))
    with av.open(str(temporal), 'w', format='mp4') as out:
        v = out.add_stream('libx264', rate=fps, options={'crf': '15', 'preset': 'ultrafast'})
        vc = v.codec_context
        vc.width, vc.height, vc.pix_fmt = w, h, 'yuv420p'
        a = out.add_stream('aac', rate=RSR.SR, layout='stereo') if sonido is not None else None
        ts, negro, i = [t0 + (j + 0.5) / float(fps) for j in range(n)], np.zeros((h, w, 3), np.uint8), 0

        def poner(rgb):
            fr = av.VideoFrame.from_ndarray(np.ascontiguousarray(rgb), format='rgb24')
            for p in v.encode(fr):
                out.mux(p)
        for desde, hasta, archivo, seg in fuentes:
            suyos = [t for t in ts[i:] if desde <= t < hasta]
            while i < n and suyos and ts[i] < suyos[0]:
                poner(negro)
                i += 1
            ultimo, hechos = negro, 0
            for _t, rgb in lectura.fotogramas(archivo, [seg + t - desde for t in suyos], w, h) if suyos else ():
                ultimo, hechos = rgb, hechos + 1
                poner(rgb)
            for _ in range(len(suyos) - hechos):
                poner(ultimo)
            i += len(suyos)
        for _ in range(n - i):
            poner(negro)
        for p in v.encode():
            out.mux(p)
        if a is not None:
            trozo = sonido[:, int(t0 * RSR.SR):int(t0 * RSR.SR) + int(n / float(fps) * RSR.SR)]
            borde = min(trozo.shape[1] // 2, int(0.03 * RSR.SR))                  # (sin chasquido al cortar a mitad de una palabra)
            if borde:
                trozo = trozo.copy()
                trozo[:, :borde] *= np.linspace(0, 1, borde, dtype=np.float32)
                trozo[:, -borde:] *= np.linspace(1, 0, borde, dtype=np.float32)
            for j in range(0, trozo.shape[1], 1024):
                fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(trozo[:, j:j + 1024]), format='fltp', layout='stereo')
                fr.sample_rate, fr.pts = RSR.SR, j
                for p in a.encode(fr):
                    out.mux(p)
            for p in a.encode():
                out.mux(p)
    temporal.replace(salida)
    return w, h, float(fps)


def palabras_en(palabras, t0, t1):
    """Las palabras que caben enteras en ese tramo, con el tiempo desde su principio."""
    return [dict(p, start=round(float(p['start']) - t0, 3), end=round(float(p['end']) - t0, 3)) for p in palabras or []
            if float(p['start']) >= t0 - 0.02 and float(p['end']) <= t1 + 0.05]


def mirada_en(m, t0, t1):
    """La mirada de ese tramo (sus momentos y silencios, corridos)."""
    def tramo(a, b):
        return (round(max(0.0, a - t0), 3), round(min(t1, b) - t0, 3)) if b > t0 and a < t1 else None
    momentos = []
    for x in (m or {}).get('momentos') or []:
        ab = tramo(float(x['ini']), float(x['fin']))
        if ab:
            momentos.append(dict(x, ini=ab[0], fin=ab[1]))
    silencios = [list(ab) + list(s[2:]) for s in (m or {}).get('silencios') or [] for ab in [tramo(float(s[0]), float(s[1]))] if ab]
    return dict(m or {}, momentos=momentos, silencios=silencios, destacar=[round(t - t0, 3) for t in (m or {}).get('destacar') or [] if t0 <= t < t1])


def piezas_en(piezas, t0, t1):
    """Los motions del tema del plan ENTERO que se ven en ese tramo, corridos: la muestra enseña los que llevará el video, no otros."""
    out = []
    for p in piezas or []:
        if p.get('pieza') == 'tema' and float(p['ini']) >= t0 - 0.05 and float(p.get('golpe') or p['ini']) <= t1 - 1.0:
            out.append(dict(p, ini=round(p['ini'] - t0, 3), fin=round(min(p['fin'], t1) - t0, 3), golpe=round(float(p.get('golpe') or p['ini']) - t0, 3),
                            golpes=[round(g - t0, 3) for g in p.get('golpes') or []]))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ montar
def _plan(video, palabras, dur, idioma, d, neon):
    """El plan de la PRO de ese video con la decisión puesta: lo mismo que hace GO (_planificar_pro)."""
    import edicion_pro as EP
    import todo_por_ti as TT
    tema5, op = d['estilo'] in ('Tema5', 'Tema6'), None
    if not EP.activa_en_go():                                               # (sin nada encendido: solo captions, con el pase ligero de siempre)
        op = EP.opciones_guardadas()
        op = TT.del_pase_ligero(EP.opciones_neon(op) if neon else dict(op, pro_motions_modo='auto', pro_motions=[]))
        plan = {'ligero': True, 'video': str(video), 'piezas': [], 'idioma': idioma, 'opciones': op, 'tema': 'neon' if neon else None, 'emojis': False, 'sin_color_claves': False}
        if tema5 or neon:
            plan['solo_captions'] = True
        return plan
    try:
        import cortes_cache
        cortes = cortes_cache.cortes(str(video)) or []
    except Exception:
        cortes = []
    try:
        import posiciones_pro
        marcas = posiciones_pro.para_plan(str(video), None)
    except Exception:
        marcas = {}
    plan = EP.planificar(str(video), palabras, dur, cortes=cortes, idioma=idioma, tema='neon' if neon else None, marcas=marcas, opciones=dict(TT.opciones(), pro_ia_local=False))
    TT.ajustar_plan(plan)
    plan['tema5'], plan['sin_color_claves'], plan['emojis'] = tema5, False, EP.emojis_permitidos(d['estilo'], plan.get('opciones'))
    if d['estilo'] == 'Tema6':
        plan['estilo_t5'] = 'editorial'
    return plan


def _sonidos(video, palabras, d, cues, plan, idioma, vertical):
    """El sonido de la biblioteca para esos captions y motions, como en GO: los cues con sus eventos. Sin él, los cues tal cual."""
    if d['sonido'] == 'nada' or not cues:
        return cues
    try:
        import director_sonido
        import render_sin_resolve as RSR
        import sonido_skill
        if not sonido_skill.activo() or not sonido_skill.disponible():
            return cues
        ctx = director_sonido.contexto(str(video), palabras, d['estilo'], formato='v' if vertical else 'h', bloques=cues, plan_pro=plan, idioma=idioma)
        ctx['cortes'], res = [], {}
        sonido_skill.preparar(ctx, res=res)
        cues = RSR.con_sonido(cues, res)
    except Exception:
        _registrar('el sonido')
    return cues


def _manifiesto(trabajo, cues, tipo, idioma, pack):
    """Los captions donde la PRO los busca: en la carpeta de este montaje, nunca en el manifiesto del GO del usuario."""
    import archivos_seguros
    import edicion_pro as EP
    import edicion_pro_tema5 as T5
    trabajo.mkdir(parents=True, exist_ok=True)
    EP.MANIFIESTO = T5.MANIFIESTO = trabajo / 'manifiesto.json'
    archivos_seguros.escribir_json(trabajo / 'cues.json', {'cues': cues})
    archivos_seguros.escribir_json(EP.MANIFIESTO, {'tracks': [{'style': 'guion' if tipo == 'guion' else 'kinetic', 'language': idioma, 'data_path': str(trabajo / 'cues.json'), 'plantilla': {'pack': pack}}]})


def de_go(archivo, mp4, d, idioma, trabajo):
    """Lo que devuelve montar(), con el MP4 que ya grabó GO y su edición tal como quedó: las capas salen de ese video y no de otro parecido. None = no vale (se graba entero)."""
    import pickle
    try:
        if not (Path(archivo).is_file() and Path(mp4).is_file()):
            return None
        with open(archivo, 'rb') as f:                                        # (lo escribió este mismo programa hace un momento, en su carpeta)
            g = pickle.load(f)
        app = types.SimpleNamespace(plantilla_sel=d['estilo'], _go_pack_forzado=None, _kitneon=g['kitneon'], _pro_plan=g['plan'], _efectos_plan=g['efectos'], _director_res=None, _go_sin_resolve=True,
                                    _go_cues_render=g['cues'], _go_render_estilo=g['estilo'], _words_corregidas=g['palabras'])
        _manifiesto(Path(trabajo), g['cues'], (g['estilo'] or {}).get('tipo'), idioma, d['estilo'])
        return {'ok': True, 'ruta': str(mp4), 'obra': {'cues': g['cues'], 'estilo': g['estilo'], 'plan': g['plan'] or {}, 'pro': g['pro'], 'escena': (g['kitneon'] or {}).get('escena'), 'medidas': g['medidas'],
                                                       'neon': g['neon'], 'app': app, 'd': d, 'emoji_arriba': g['emoji_arriba'], 'de_go': True}}
    except Exception:
        _registrar('leer la edición que dejó GO')
        return None


def montar(video, palabras, dur, d, mirada, idioma, salida, trabajo, progreso=None, cancelado=None, fijas=None):
    """Graba el video con la decisión `d`. `trabajo`: carpeta para lo de este montaje. `fijas`: motions ya elegidos (piezas_en). -> {'ok', 'ruta', 'obra', …}; `obra` es
    lo que necesita capas()."""
    import edicion_pro as EP
    import edicion_pro_fuera as FUERA
    import edicion_pro_tema5 as T5
    import efectos_visuales as EV
    import lectura
    import render_sin_resolve as RSR
    import todo_por_ti as TT
    import vista_tema
    montaje_obra = None
    try:                                                                      # v6.14: el video editado por planos (montaje_pro). APAGADO de fábrica: sin él, o si le falta algo, lo de siempre
        import montaje_pro
        if montaje_pro.encendido():
            import montaje_obra
    except Exception:
        _registrar('el montaje por planos')
        montaje_obra = None
    if montaje_obra:
        try:
            return montaje_obra.montar_propuesta(video, palabras, dur, d, mirada, idioma, salida, trabajo, progreso, cancelado)
        except montaje_obra.NoVale as e:
            montaje_obra.contar(f'Sin montaje por planos: {e}.')
        except montaje_obra.Cortado:
            raise Cortado() from None
        except Exception:
            _registrar('el montaje por planos')
    avisar = progreso or (lambda f, t='': None)
    parar = cancelado or (lambda: False)
    trabajo = Path(trabajo)
    trabajo.mkdir(parents=True, exist_ok=True)
    EP.MANIFIESTO = T5.MANIFIESTO = trabajo / 'manifiesto.json'               # (nunca el del GO del usuario)
    med = RSR.medir_video(str(video))
    vertical = med['alto'] >= med['ancho']
    pack, est = d['estilo'], lectura._tipo_de(d['estilo'])
    neon = pack == 'Kinetic' and vertical
    app = types.SimpleNamespace(plantilla_sel=pack, _go_pack_forzado=None, _kitneon=None, _pro_plan=None, _efectos_plan=None, _director_res=None, _go_sin_resolve=True)
    d = dict(d, mirada=mirada or {})
    with TT.aplicada(d, app):
        avisar(0.02, 'Colocando las palabras…')
        cues = vista_tema.planificar(palabras, {}, pack, est, idioma, fin_video=dur, video=str(video))
        _manifiesto(trabajo, cues, est['tipo'], idioma, pack)
        escena = None
        if neon:
            import kit_neon
            escena = kit_neon.escena_captions(palabras, idioma, fin_video=dur, video=str(video))
            app._kitneon = {'escena': escena}
        if parar():
            raise Cortado()
        avisar(0.05, 'Eligiendo los motions…')
        plan = _plan(video, palabras, dur, idioma, d, neon)
        if fijas is not None and not plan.get('ligero'):
            plan['piezas'] = sorted([p for p in plan['piezas'] if p.get('pieza') != 'tema' and not any(p['ini'] < q['fin'] and q['ini'] < p['fin'] for q in fijas)] + fijas, key=lambda p: p['ini'])
        app._go_cues_render, app._go_render_estilo, app._words_corregidas, app._pro_plan = cues, est, palabras, plan
        app._efectos_plan = {'eventos': [], 'duracion': None, 'solo_audio': True}
        EV.con_intro_gancho(app._efectos_plan, str(video))
        caja = {}
        hilo = threading.Thread(target=lambda: caja.update(cues=_sonidos(video, palabras, d, cues, dict(plan), idioma, vertical)), daemon=True, name='sonido-propuesta')
        hilo.start()
        avisar(0.08, 'Animando los motions…')
        pro = FUERA.de_go(app, str(video), med, 'el MP4', lambda t: avisar(0.1, str(t)))
        if parar():
            raise Cortado()
        hilo.join(180)
        con_sonido = caja.get('cues') or cues
        avisar(0.4, 'Grabando…')

        def grabando(f, t=''):
            avisar(0.4 + 0.58 * f, 'Grabando…')
        r = None
        if neon:
            import kit_neon_mp4
            try:
                r = kit_neon_mp4.renderizar(str(video), escena, plan=plan, cues=con_sonido, salida=salida, progreso=grabando, cancelado=parar, pro=pro)
            except kit_neon_mp4.NoVertical:
                r = None
        if r is None:
            r = RSR.renderizar(str(video), con_sonido, salida=salida, estilo=est, pro=pro, progreso=grabando, cancelado=parar)
        if r.get('cancelado'):
            raise Cortado()
    r['obra'] = {'cues': con_sonido, 'estilo': est, 'plan': plan, 'pro': pro, 'escena': escena, 'medidas': med, 'neon': neon, 'app': app, 'd': d}
    return r


def mejor_segundo(obra, dur):
    """El segundo que mejor enseña ese montaje: un motion ya posado con su palabra grande en pantalla."""
    if obra.get('montaje'):
        import montaje_pro
        return montaje_pro.mejor_segundo(obra['plan'])
    pro, cues = obra['pro'], obra['cues'] or []
    clips = [c for c in (pro.clips if pro else []) if not c.get('sombra') and not c.get('persona') and not c.get('luz') and c['t1'] - c['t0'] > 1.0 and c.get('nombre')]
    grandes = [(max([float(r.get('t', c['start'])) for r in c.get('runs') or []] or [c['start']]) + 0.35, c['end']) for c in cues]
    mejor, nota = dur * 0.5, -1.0
    for t in [round(0.1 * i, 2) for i in range(4, int(dur * 10) - 3)]:
        n = sum(1.0 for a, b in grandes if a <= t < b - 0.1) + sum(1.2 for c in clips if c['t0'] + 0.9 <= t < c['t1'] - 0.4)
        if n > nota:
            mejor, nota = t, n
    return mejor


def imagen(video, t, salida, w=None, h=None):
    """Un fotograma del MP4 ya grabado, en JPG."""
    from PIL import Image
    import lectura
    import render_sin_resolve as RSR
    med = RSR.medir_video(str(video))
    for _t, rgb in lectura.fotogramas(str(video), [min(t, max(0.0, med['duracion'] - 0.1))], w or med['ancho'], h or med['alto']):
        tmp = Path(salida).with_suffix('.tmp.jpg')
        Image.fromarray(rgb).save(tmp, quality=93)
        tmp.replace(salida)
        return str(salida)
    return ''


# ------------------------------------------------------------------------------------------------------------------------------ la entrega
def para_movil(mp4, salida, tope_mb=35.0):
    """El mismo video, ligero: a 720 de ancho y con la tasa justa para no pasar de 35 MB."""
    import av
    import render_sin_resolve as RSR
    med = RSR.medir_video(str(mp4))
    k = min(1.0, 720.0 / min(med['ancho'], med['alto']))
    w, h = int(round(med['ancho'] * k / 2)) * 2, int(round(med['alto'] * k / 2)) * 2
    tasa = int(min(4.5e6, max(0.6e6, tope_mb * 8e6 * 0.92 / max(1.0, med['duracion']) - 160e3)))
    temporal = Path(salida).with_suffix('.tmp.mp4')
    with av.open(str(mp4)) as c, av.open(str(temporal), 'w', format='mp4', options={'movflags': '+faststart'}) as out:
        vi, ai = c.streams.video[0], c.streams.audio[0] if c.streams.audio else None
        v = out.add_stream('libx264', rate=vi.average_rate, options={'preset': 'veryfast', 'maxrate': str(int(tasa * 1.3)), 'bufsize': str(tasa * 2)})
        vc = v.codec_context
        vc.width, vc.height, vc.pix_fmt, vc.bit_rate = w, h, 'yuv420p', tasa
        a = out.add_stream('aac', rate=48000, layout='stereo') if ai is not None else None
        if a is not None:
            a.codec_context.bit_rate = 160000
        for p in c.demux(*[s for s in (vi, ai) if s is not None]):
            for fr in p.decode():
                if p.stream is vi:
                    fr = fr.reformat(width=w, height=h, format='yuv420p')
                    fr.pict_type = 0
                for q in (v if p.stream is vi else a).encode(fr):
                    out.mux(q)
        for s in (v, a):
            for q in s.encode() if s is not None else ():
                out.mux(q)
    temporal.replace(salida)
    return str(salida)


def _texto(c):
    return ' '.join(str(l.get('text') or '') for l in c.get('lines') or []) or ' '.join(str(r.get('texto') or '') for r in c.get('runs') or [])


def _wav(datos, salida, sr=48000):
    """WAV de 24 bits (lo que piden los editores) de un (2, N) float."""
    import wave
    import numpy as np
    x = (np.clip(datos.T, -1.0, 1.0) * 8388607.0).astype('<i4')
    salida.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(salida), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(sr)
        w.writeframes(x.reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes())
    return salida


def _cortar_capa(mov, tramos, fps):
    """Reparte un ProRes con alfa en trozos SIN recomprimir (cada fotograma es independiente). tramos = [(ruta, t0, t1)]"""
    import av
    hechos = []
    with av.open(str(mov)) as c:
        v = c.streams.video[0]
        paquetes = [bytes(p) for p in c.demux(v) if p.dts is not None]
        for ruta, t0, t1 in tramos:
            a, b = int(round(t0 * fps)), min(len(paquetes), int(round(t1 * fps)))
            if b - a < 2:
                continue
            ruta.parent.mkdir(parents=True, exist_ok=True)
            with av.open(str(ruta), 'w', format='mov') as out:
                s = out.add_stream_from_template(v)
                s.time_base = v.time_base
                paso = int(round(1 / (v.average_rate * v.time_base)))
                for j, datos in enumerate(paquetes[a:b]):
                    p = av.Packet(datos)
                    p.stream, p.time_base, p.pts, p.dts, p.duration, p.is_keyframe = s, v.time_base, j * paso, j * paso, paso, True
                    out.mux(p)
            hechos.append((ruta, a / fps, b / fps))
    return hechos


def _sitio_del_caption(pro, t):
    """Lo que la PRO hizo en el video con el caption que empieza en `t` (edicion_pro_fuera.ajustar): (¿se queda?, ¿pasa por detrás de la persona?, dx, dy en píxeles)."""
    if pro is None:
        return True, False, 0.0, 0.0
    import edicion_pro_fuera as FUERA
    t += 0.02
    if any(a <= t < b for a, b in pro.quitar):                                # (ya lo dice un motion, o lo dibuja la propia PRO)
        return False, False, 0.0, 0.0
    sube, lado = next(((s, l) for a, b, s, l in pro.mover if a - 0.05 <= t < b), (0.0, 0.0))
    return True, any(c['z'] == FUERA.PERSONA and c['t0'] - 0.05 <= t < c['t1'] for c in pro.clips), lado, -sube


def _corrido(x, y):
    return [{'t': 0, 'escala': 100, 'x': round(x, 1), 'y': round(y, 1)}] if abs(x) >= 0.5 or abs(y) >= 0.5 else None


def _como_en_go(clips, pro, O):
    """Los motions con alfa, dejando solo los que GO dejó tras su repaso (que puede haberlo hecho la IA que ve) y en el sitio al que los corrió."""
    salen = []
    for c in clips:
        if c['z'] in (O['detras'], O['delante'], O['iconos']) and not c.get('sombra'):
            suyo = next((x for x in pro.clips if x['z'] == c['z'] and abs(x['t0'] - c['t0']) < 0.05 and x.get('nombre') == c.get('nombre')), None)
            if suyo is None:
                continue
            c = dict(c, dx=suyo.get('dx', 0.0), dy=suyo.get('dy', 0.0))
        salen.append(c)
    return salen


def _pista(c, O):
    import edicion_pro_fuera as FUERA
    z = c['z']
    return 'V4' if z == FUERA.PERSONA else 'V7' if z == FUERA.LUZ else 'V2' if z in (O['fondo'], O['velo']) or c.get('sombra') else 'V3' if z == O['detras'] else 'V6' if z in (O['subs'], O['subs2']) else 'V5'


def capas(video, obra, dur, trabajo, avisar=None, cancelado=None):
    """La ficha de la propuesta (capas.json) con cada capa suelta: los textos y los motions con transparencia, y cada sonido en su segundo. Los archivos, en `trabajo` o en la
    caché. Lo que falle se queda fuera y se dice: el video ya está grabado. -> (ficha, [lo que faltó])"""
    import edicion_pro_fuera as FUERA
    import render_sin_resolve as RSR
    avisar, parar, faltan = avisar or (lambda f, t='': None), cancelado or (lambda: False), []
    trabajo, med, d = Path(trabajo), obra['medidas'], obra['d']
    W, H, fps = med['ancho'], med['alto'], float(med['fps'])
    imagenes, audio = [], []

    def anotar(pista, ruta, nombre, ini, fin, alfa=True, entrada=0.0, mov=None):
        if pista != 'V1' and trabajo not in Path(ruta).parents:               # (al entregar se MUEVE: lo de la caché, que usan las otras propuestas y GO, va con un enlace)
            suyo = trabajo / 'enlaces' / f'{len(imagenes):03d}{Path(ruta).suffix}'
            suyo.parent.mkdir(parents=True, exist_ok=True)
            suyo.unlink(missing_ok=True)
            try:
                os.link(ruta, suyo)
            except OSError:
                shutil.copyfile(ruta, suyo)
            ruta = suyo
        imagenes.append({'pista': pista, 'archivo': str(ruta), 'nombre': limpio(nombre, 40), 'ini': round(ini, 3), 'fin': round(min(dur, fin), 3), 'entrada': round(entrada, 3), 'alfa': alfa, **({'mov': mov} if mov else {})})

    def paso(f, texto, hacer):
        if parar():
            raise Cortado()
        avisar(f, texto)
        try:
            hacer()
        except Cortado:
            raise
        except Exception:
            _registrar(texto)
            faltan.append(texto)
    anotar('V1', video, 'Video original', 0.0, dur, alfa=False)

    def textos():
        if obra['neon']:                                                      # (el Estilo 1 ya es un clip por caption, y los de su kit)
            import edicion_pro as EP
            import edicion_pro_remotion as RM
            import kit_neon as KN
            import kit_neon_motions as KM
            mot = list(obra['plan'].get('kitneon_motions') or []) if not obra['plan'].get('ligero') else []
            base = EP.OG.ruta_larga(EP.CARPETA / EP.clave_de_video(Path(video), W, H, fps))
            for p in KM.piezas(mot) + KN.piezas(KM.ajustar_captions(list(obra['escena']), mot) if mot else list(obra['escena'])):
                clip = RM.salida_para(p['remotion'], dict(p['valores'], _ancho=W, _alto=H, _fps=fps, _dur=round(max(0.6, p['fin'] - p['ini']), 3)), base)
                if Path(clip).is_file():
                    anotar('V6' if p['pieza'] == 'neon' else 'V5', clip, str(p.get('motivo') or 'texto').split('«')[-1], p['ini'], p['fin'])
            return
        sitios = [_sitio_del_caption(obra['pro'], float(c['start'])) for c in obra['cues'] or []]
        if not any(s[0] for s in sitios):                                     # (los Estilos 5 y 6 dibujan sus captions con la PRO: van en motions())
            return
        with _con_decision(d, obra['app']):
            r = RSR.renderizar_capa(str(video), obra['cues'], salida=trabajo / 'textos.mov', estilo=obra['estilo'], emoji_arriba=obra.get('emoji_arriba', True), cancelado=parar, progreso=lambda f, t='': avisar(0.1 + 0.35 * f, 'Los textos, sueltos'))
        if r.get('cancelado'):
            raise Cortado()
        tramos, nombres = [], {}
        for k, c in enumerate(obra['cues'] or []):
            if not sitios[k][0]:
                continue
            ruta = trabajo / 'textos' / f'{k:03d}.mov'
            nombres[ruta] = (_texto(c) or 'texto', *sitios[k][1:])
            sig = obra['cues'][k + 1]['start'] if k + 1 < len(obra['cues']) else dur
            tramos.append((ruta, max(0.0, c['start'] - 0.1), min(dur, max(c['end'] + 0.35, c['start'] + 0.4), max(sig - 0.1, c['end']))))
        for ruta, a, b in _cortar_capa(r['ruta'], tramos, float(r['fps'])):
            nombre, detras, x, y = nombres[ruta]
            anotar('V3' if detras else 'V6', ruta, nombre, a, b, mov=_corrido(x, y))      # (la letra que pasa por detrás de la persona, debajo de su recorte: V4)
        Path(r['ruta']).unlink(missing_ok=True)
    paso(0.08, 'Los textos, sueltos', textos)

    def motions():
        with _con_decision(d, obra['app']):                                   # (con alfa de verdad: el camino de Premiere; lo animado ya está en la caché)
            pro = FUERA.de_go(obra['app'], str(video), med, 'Premiere Pro', None)
        dichos = [(float(p['ini']), str(p.get('motivo') or '').split(':')[0]) for p in obra['plan'].get('piezas') or [] if p.get('pieza') == 'tema']
        clips = pro.clips if pro else []
        if obra.get('de_go') and obra['pro'] is not None and not obra['neon']:
            clips = _como_en_go(clips, obra['pro'], FUERA.ORDEN)
        for c in clips:
            pista = _pista(c, FUERA.ORDEN)
            if c.get('nombre') == 'MotionTema':                               # («libro», no «MotionTema»: es lo que se busca en la línea de tiempo)
                c = dict(c, texto=next((q for t, q in dichos if abs(t - c['t0']) < 0.12 and q), '') or c.get('texto'))
            elif c.get('luz') or c['z'] == FUERA.LUZ:
                c = dict(c, texto='Luz del inicio')
            if (pista != 'V6' or not obra['neon']) and Path(str(c['ruta'])).is_file():       # (los captions del Estilo 1 ya están, uno a uno)
                anotar(pista, c['ruta'], c.get('texto') or c.get('nombre') or 'motion', c['t0'], c['t1'], entrada=float(c.get('desde') or 0.0), mov=_corrido(float(c.get('dx') or 0.0) * W, float(c.get('dy') or 0.0) * H))
    paso(0.5, 'Los motions, sueltos', motions)

    def sonido():
        voz = RSR._leer_audio(str(video))
        if voz is not None:
            voz = voz[:, :int(dur * RSR.SR)]                                  # (el audio suele acabar unas centésimas antes que la imagen: se pide lo que hay)
            audio.append({'pista': 'A1', 'archivo': str(_wav(voz, trabajo / 'Voz.wav')), 'nombre': 'Voz', 'ini': 0.0, 'fin': round(voz.shape[1] / RSR.SR, 3), 'db': 0})
        musica = RSR.musica_de(obra['cues'])
        for t, ruta in musica[:1]:                                            # v6.15: la música, entera y sola en A4: se apaga con un clic
            x = RSR._leer_audio(ruta) if Path(ruta).is_file() else None
            if x is not None:
                x = x[:, :max(1, int((dur - t) * RSR.SR))]
                audio.append({'pista': 'A4', 'archivo': str(_wav(x, trabajo / 'Musica.wav')), 'nombre': 'Musica', 'ini': round(t, 3), 'fin': round(t + x.shape[1] / RSR.SR, 3), 'db': 0})
        sueltos = [(t, r, None) for t, r in RSR.eventos_sfx(obra['cues']) if (t, r) not in musica] + list(obra['pro'].sonidos if obra['pro'] else [])
        for k, (t, ruta, dura) in enumerate(sorted((x for x in sueltos if x[1] and Path(x[1]).is_file()), key=lambda x: x[0])):
            x = RSR._leer_audio(ruta)
            if x is not None:
                x = x[:, :int(float(dura) * RSR.SR)] if dura else x
                audio.append({'pista': 'A2', 'archivo': str(_wav(x, trabajo / 'efectos' / f'{k:03d}.wav')), 'nombre': limpio(Path(ruta).stem, 40), 'ini': round(t, 3),
                              'fin': round(min(dur, t + x.shape[1] / RSR.SR), 3), 'db': 0})
    paso(0.9, 'La voz y los efectos, sueltos', sonido)
    return {'fps': round(fps, 3), 'ancho': W, 'alto': H, 'dur': round(dur, 3), 'video': sorted(imagenes, key=lambda x: (x['pista'], x['ini'])), 'audio': audio,
            'marcas': [{'t': round(float(p.get('golpe') or p['ini']), 3), 'nombre': str(p.get('motivo') or '')[:60]} for p in obra['plan'].get('piezas') or [] if p.get('pieza') == 'tema'],
            'textos': [{'ini': round(c['start'], 3), 'fin': round(min(dur, c['end']), 3), 'texto': _texto(c)} for c in obra['cues'] or [] if _texto(c)],
            'notas': [NOTA_MUSICA] if any(a['pista'] == 'A4' for a in audio) else []}, faltan


def _con_decision(d, app):
    import todo_por_ti as TT
    return TT.aplicada(d, app)


def no_cumple(obra):
    """Las claves de los motivos que ese video acabó sin llevar (el motor no encontró sitio): no se le prometen al usuario."""
    if obra.get('montaje'):
        return []
    clips, d = [c for c in (obra['pro'].clips if obra['pro'] else []) if not c.get('sombra')], obra['d']
    sin = []
    if d.get('detras') and not any(c.get('persona') for c in clips):
        sin.append('detras')
    if d.get('kit') and not obra['neon'] and not any(c.get('nombre') and not c.get('persona') for c in clips):
        sin.append('kit')
    return sin


# ------------------------------------------------------------------------------------------------------------------------------ el proceso
def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Propuestas · {que}')
    except Exception:
        pass


_BUZON = {'ruta': None, 'n': 0}


def _decir(**k):
    if _BUZON['ruta'] is not None:
        with open(_BUZON['ruta'] / 'avisos.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(dict(k, n=_BUZON['n']), ensure_ascii=False) + '\n')


def _preparar_taller():
    """Lo que tarda en cargarse, mientras la IA aún elige; y nada de lo de aquí toca las preferencias del usuario ni carga un modelo de texto."""
    import ajustes_ui
    import ia_texto
    ajustes_ui.guardar_prefs = lambda cambios: None
    ia_texto.disponible = ia_texto.cabe_ahora = lambda *a, **k: False         # (lo que había que pensar ya está pensado: ni un modelo más en la tarjeta)
    for m in ('edicion_pro', 'edicion_pro_fuera', 'edicion_pro_remotion', 'edicion_pro_temas', 'edicion_pro_unisono', 'kit_neon_mp4', 'lectura', 'motions_tema', 'render_sin_resolve', 'sonido_skill', 'director_sonido',
              'todo_por_ti', 'vista_tema'):
        try:
            __import__(m)
        except Exception:
            _registrar(f'cargar {m}')


def main(argv=None):
    """`--propuesta <buzón>`. Atiende órdenes hasta «adios» (o hasta que el programa se cierre: va atado a él, y si no, a los 20 minutos sin nada). No vuelve."""
    argv = argv if argv is not None else sys.argv
    _BUZON['ruta'] = buzon = Path(argv[argv.index('--propuesta') + 1])
    sys.stdout = sys.stderr = open(os.devnull, 'w', encoding='utf-8')
    orden, desde = buzon / 'orden.json', time.time()
    _preparar_taller()
    while time.time() - desde < 1200:
        try:
            suya = buzon / 'en_marcha.json'
            os.replace(orden, suya)
            t = json.loads(suya.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            time.sleep(0.05)
            continue
        if t.get('modo') == 'adios':
            break
        _BUZON['n'] = t['n']
        try:
            _decir(fin=dict(_hacer(t), ok=True))
        except Cortado:
            _decir(fin={'ok': False, 'cancelado': True})
        except BaseException as e:
            _registrar('grabar')
            _decir(fin={'ok': False, 'error': f'{type(e).__name__}: {e}'[:300]})
        desde = time.time()
    os._exit(0)


def _hacer(t):
    import archivos_seguros
    import edicion_pro as EP
    t0, casa = time.time(), Path(t['tanda']).parent
    tanda = archivos_seguros.leer_json(Path(t['tanda']), {})
    d = next(x for x in tanda['propuestas'] if x['letra'] == t['letra'])
    pausa, ultimo = casa / 'pausa', {'p': -1.0, 't': ''}

    def cortado():
        while pausa.exists():
            time.sleep(0.3)
        return False

    def avisar(f, texto=''):
        cortado()
        f = round(min(1.0, max(0.0, f)) * t.get('parte', 1.0), 3)
        if f - ultimo['p'] >= 0.01 or (texto and texto != ultimo['t']):
            ultimo.update(p=f, t=texto or ultimo['t'])
            _decir(p=f, t=ultimo['t'])
    trabajo = casa / f"trabajo_{t['letra']}_{t['modo']}"
    if t['modo'] == 'muestra':
        a, b = t['tramo']
        EP.CARPETA = casa / 'trabajo'                                         # (los clips pequeños se borran con la tanda)
        ps = palabras_en(tanda['palabras'], a, b)
        fijas = None
        if d['motions_tema']:
            import todo_por_ti as TT
            dd = dict(d, mirada=tanda['mirada'])
            with TT.aplicada(dd, types.SimpleNamespace(plantilla_sel='', _go_pack_forzado=None)):
                fijas = piezas_en(_plan(tanda['video'], tanda['palabras'], tanda['duracion'], tanda['idioma'], dd, False)['piezas'], a, b)
        r = montar(t['proxy'], ps, b - a, d, mirada_en(tanda['mirada'], a, b), tanda['idioma'], t['salida'], trabajo, avisar, cortado, fijas)
        portada = imagen(r['ruta'], mejor_segundo(r['obra'], b - a), t['portada'])
        return {'clip': str(r['ruta']), 'portada': portada, 'segundos': round(time.time() - t0, 1)}
    import ordenar_entrega
    video, dur, faltan = tanda['video'], tanda['duracion'], []
    r = de_go(t['obra'], t['mp4'], dict(d, mirada=tanda['mirada'] or {}), tanda['idioma'], trabajo) if t.get('obra') and t.get('mp4') else None
    suya = r is not None                                                      # (el MP4 es el del usuario, al lado de su video: se enlaza, nunca se mueve)

    def van(f):
        return (f - 0.76) / 0.24 if suya else f                               # (sin nada que grabar, la barra es la de las capas)

    def entregar(mover=True, **k):
        return ordenar_entrega.entregar(tanda['nombre'], letra=t['letra'], corto=d['nombre'], base=t.get('base'), mover=mover,                                         credito=str(t.get('credito') or archivos_seguros.leer_json(Path(t['tanda']), {}).get('credito') or ''), **k)      # (leído ahora: puede haberlo escrito mientras se grababa)
    if r is None:
        t['parte'] = 0.75
        r = montar(video, tanda['palabras'], dur, d, tanda['mirada'], tanda['idioma'], trabajo / 'final.mp4', trabajo, avisar, cortado)
    segundo = mejor_segundo(r['obra'], dur)
    dado = entregar(mover=not suya, video=r['ruta'], miniatura=imagen(r['ruta'], segundo, trabajo / 'miniatura.jpg'))
    _decir(ruta=str(dado['video']))                                           # (el video ya está en su carpeta: lo que sigue es para llevarlo en el móvil y retocarlo)
    t['parte'], ultimo['p'] = 1.0, -1.0
    movil = None
    try:
        avisar(van(0.77), 'La copia para el móvil')
        movil = para_movil(dado['video'], trabajo / 'movil.mp4')
    except Exception:
        _registrar('la copia para el móvil')
        faltan.append('La copia para el móvil')
    ficha = None
    if t.get('capas', True):
        if r['obra'].get('montaje'):
            import montaje_obra
            try:
                ficha = montaje_obra.capas(video, r['obra']['plan'], r['obra'], trabajo, lambda f, x='': avisar(van(0.8 + 0.14 * f), x), cortado)
            except Exception:
                _registrar('las capas del montaje')
                faltan.append('Las capas para retocar')
        else:
            ficha, mas = capas(video, r['obra'], dur, trabajo, lambda f, x='': avisar(van(0.8 + 0.14 * f), x), cortado)
            faltan += mas
    dado = entregar(video=dado['video'], movil=movil, ficha=ficha, avisar=lambda f, x='': avisar(van(0.94 + 0.06 * f), x))
    faltan += [str(x) for x in dado['avisos']]
    shutil.rmtree(trabajo, ignore_errors=True)
    return {'ruta': str(dado['video']), 'carpeta': str(dado['carpeta']), 'faltan': faltan, 'sin': no_cumple(r['obra']), 'segundos': round(time.time() - t0, 1)}


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
