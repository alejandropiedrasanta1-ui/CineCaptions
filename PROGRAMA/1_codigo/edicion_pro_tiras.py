# CineCaptions · By Cinema Productions
# 1_codigo/edicion_pro_tiras.py — v6.13: los clips de Remotion de una tanda, en una sola «tira» pintada en pocos trozos y cortada después (el Estilo 1, −38 %).
"""
    renderizar(pendientes, RM, al_estado) -> {salida: True}      los que salieron; los que falten los hace edicion_pro_remotion clip a clip, como siempre

Preparar cada clip (abrir páginas, cargar las animaciones, arrancar el codificador) costaba 2,5-3 s: más que pintar los cortos. Aquí se juntan los del
mismo tamaño y ritmo, uno detrás de otro (Tira.tsx), y render.mjs pinta la tira en tantos trozos como clips hacía a la vez. En ProRes cada fotograma es
independiente: `_cortar` reparte los paquetes, SIN volver a comprimir, en los mismos .mov de antes (mismo códec, alfa, medidas y duración).
"""
import json
import math
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import procesos_hijos

MIN_FRAMES = 60                       # menos que esto se pinta igual de rápido suelto
FRAMES_POR_TROZO = 40                 # un trozo más chico no compensa su arranque


def _frames(props):
    """Los de `medida` en Root.tsx (Math.round de JavaScript: el medio hacia arriba)."""
    return max(2, math.floor((float(props.get('_dur') or 0) or 3.5) * (float(props.get('_fps') or 0) or 30.0) + 0.5))


def _paralelo():
    fijo = os.environ.get('CC_REMOTION_PARALELO', '')
    return int(fijo) if fijo.isdigit() and int(fijo) else max(1, min(4, (os.cpu_count() or 4) // 6))        # (los mismos que render.mjs clip a clip)


def armar(pendientes, carpeta, paralelo=None):
    """Las tiras: un grupo por tamaño y ritmo. -> [{'ancho', 'alto', 'fps', 'frames', 'props', 'trozos', 'clips': [(salida, desde, frames)]}]"""
    paralelo = paralelo or _paralelo()
    grupos = {}
    for t in pendientes:
        if t.get('opaco'):
            continue
        p = t['props']
        grupos.setdefault((int(p.get('_ancho') or 1080), int(p.get('_alto') or 1920), float(p.get('_fps') or 30)), []).append(t)
    tiras = []
    for g, ((ancho, alto, fps), lista) in enumerate(grupos.items()):
        n, clips, cortes = 0, [], []
        for t in lista:
            f = _frames(t['props'])
            clips.append({'id': t['id'], 'props': t['props'], 'desde': n, 'frames': f})
            cortes.append((str(t['salida']), n, f))
            n += f
        if n < MIN_FRAMES:
            continue
        k = max(1, min(paralelo, n // FRAMES_POR_TROZO))
        bordes = [round(j * n / k) for j in range(k + 1)]
        tiras.append({'ancho': ancho, 'alto': alto, 'fps': fps if fps % 1 else int(fps), 'frames': n, 'props': {'clips': clips}, 'clips': cortes,
                      'trozos': [{'salida': str(Path(carpeta) / f'tira{g}_{j}.mov'), 'desde': a, 'hasta': b - 1} for j, (a, b) in enumerate(zip(bordes, bordes[1:]))]})
    return tiras


def _cortar(tira, listos):
    """Reparte los fotogramas de los trozos terminados en los clips. Un clip al que le falte alguno no se escribe. -> [salida]"""
    import av
    paquetes, entradas, hechos = {}, [], []
    try:
        for z in tira['trozos']:
            if z['salida'] not in listos:
                continue
            c = av.open(z['salida'])
            entradas.append(c)
            suyos = [bytes(p) for p in c.demux(c.streams.video[0]) if p.dts is not None]
            if len(suyos) == z['hasta'] - z['desde'] + 1:                    # (uno a medias no vale: no se sabría qué fotograma falta)
                paquetes.update(zip(range(z['desde'], z['hasta'] + 1), suyos))
        if not paquetes:
            return hechos
        modelo = entradas[0].streams.video[0]
        paso = round(1 / (modelo.average_rate * modelo.time_base))
        for salida, desde, n in tira['clips']:
            if any(k not in paquetes for k in range(desde, desde + n)):
                continue
            parcial = Path(salida).with_name(Path(salida).stem + '.parcial.mov')
            with av.open(str(parcial), 'w') as o:
                s = o.add_stream_from_template(modelo)
                s.codec_context.codec_tag = modelo.codec_context.codec_tag        # «ap4h»: sin él el .mov decía ser 4:2:2 y perdía el alfa
                for j in range(n):
                    p = av.Packet(paquetes[desde + j])
                    p.stream, p.time_base, p.pts, p.dts, p.duration, p.is_keyframe = s, modelo.time_base, j * paso, j * paso, paso, True
                    o.mux(p)
            os.replace(parcial, salida)
            hechos.append(salida)
    finally:
        for c in entradas:
            c.close()
    return hechos


SILENCIO_ARRANQUE_S = 90.0     # …y lo que se espera a la PRIMERA señal (con la tarjeta gráfica ocupada, Chrome se abre y no contesta nunca)
SILENCIO_S = 150.0      # v6.14: segundos sin una sola señal (Node avisa del avance cada ~2,5 %) para darlo por colgado


def vigia(p, tope):
    """Corta `p` si pasa de `tope` segundos o si se queda MUDO: con el equipo muy cargado Chrome a veces se abre y no contesta, y el GO esperaba los
    15 minutos enteros. Devuelve {'t', 'motivo'}: quien lee sus líneas pone v['t'] = time.monotonic() en cada una."""
    import edicion_pro_remotion as RM
    v = {'t': time.monotonic(), 'motivo': '', 'mudo': False}
    nacio = v['t']
    fin = v['t'] + float(tope)

    def mirar():
        while p.poll() is None:
            ahora = time.monotonic()
            tope_mudo = SILENCIO_ARRANQUE_S if v['t'] == nacio and not RM.SIN_GPU['si'] else SILENCIO_S
            if ahora > fin or ahora - v['t'] > min(tope_mudo, SILENCIO_S):
                v['mudo'] = ahora <= fin
                v['motivo'] = f'llevaba {min(tope_mudo, SILENCIO_S):.0f} s sin dar señales' if v['mudo'] else 'tardaba demasiado'
                procesos_hijos.matar(p)
                return
            time.sleep(0.5)
    threading.Thread(target=mirar, daemon=True, name='vigia-remotion').start()
    return v


def renderizar(pendientes, RM, al_estado=None, timeout=900):
    if os.environ.get('CC_REMOTION_TIRAS') == 'no' or not pendientes:
        return {}
    carpeta = Path(tempfile.mkdtemp(prefix='tiras_', dir=Path(pendientes[0]['salida']).parent))        # (el mismo disco que los clips)
    try:
        tiras = armar(pendientes, carpeta)
        if not tiras:
            return {}
        total = sum(len(t['clips']) for t in tiras)
        orden = carpeta / 'tiras.json'
        orden.write_text(json.dumps({'bundle': str(RM.bundle()), 'navegador': RM._chrome(), 'tiras': [{k: v for k, v in t.items() if k != 'clips'} for t in tiras]},
                                    ensure_ascii=False), encoding='utf-8')
        mjs = RM._render_mjs()
        p = subprocess.Popen([RM._node(), str(mjs), str(orden)], cwd=str(mjs.parent), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                             encoding='utf-8', errors='replace', env=RM.entorno(), **RM.opciones_proceso())
        procesos_hijos.atar(p)
        v = vigia(p, max(float(timeout), 45.0 * total))
        listos, t_aviso = set(), 0.0
        try:
            for linea in p.stdout:
                v['t'] = time.monotonic()
                try:
                    r = json.loads(linea)
                except ValueError:
                    continue
                if r.get('trozo'):
                    listos.add(r['trozo'])
                elif r.get('error'):
                    _avisar(f"Remotion: un trozo de la tira falló ({r['error'][:160]}); esos clips se hacen de uno en uno.")
                elif r.get('progreso') is not None and al_estado and time.time() - t_aviso > 1.5:
                    al_estado(f"Edición PRO: animando con Remotion ({min(total, int(float(r['progreso']) * total))} de {total})…")
                    t_aviso = time.time()
            p.wait(timeout=30)
        finally:
            if p.poll() is None:
                procesos_hijos.matar(p)
        if v['mudo']:
            RM.SIN_GPU['si'] = True                    # (lo que falte, sin la tarjeta gráfica: con ella Chrome no contestaba)
        if v['motivo']:
            _avisar(f"Remotion: la tira {v['motivo']} y se cortó; los clips que faltan se hacen de uno en uno.")
        return {s: True for t in tiras for s in _cortar(t, listos)}
    except Exception as e:                                            # (nunca rompe GO: se hacen clip a clip)
        _avisar(f'Remotion: la tira no salió ({type(e).__name__}: {e}); los clips se hacen de uno en uno.')
        return {}
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)


def _avisar(texto):
    try:
        import registro
        registro.aviso(texto, 'PRO')
    except Exception:
        pass
