# CineCaptions · By Cinema Productions
"""montaje_medios.py — lo que un montaje (montaje_pro) necesita del vídeo: sus cuadros, la máscara de la persona y dónde está su cabeza (v6.14).

`preparar(video, tramos, …)` deja en una carpeta, solo para los segundos que se usan:
    cuadros/NNNN.jpg   el cuadro, derecho y a 1080 de ancho como mucho
    alfa/NNNN.png      su máscara en gris (la guardada de edicion_pro_persona: MODNet, o SAM si el usuario eligió el recorte fino)
y devuelve `medios`, lo que lee remotion/src/montaje/Montaje.tsx: carpetas, tiempos de cada cuadro y la coronilla por cuadro. El borde fino y el fondo sin
ella los hace la tarjeta (recorte_gpu.ts): aquí no se toca un píxel de más. Si no sale nadie, `medios['persona_vista']` es False y el plan no usa planos con recorte."""
import json
import math
import queue
import threading
from concurrent.futures.thread import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ANCHO = 1080
CALIDAD_JPG = 92
MARGEN_S = 0.12                                # s de más a cada lado de un tramo


def segundos_usados(tramos):
    """[(a, b)] del vídeo que se llegan a ver, unidos."""
    s = []
    for x in tramos:
        a, b = x['src'], x['src'] + (x['t1'] - x['t0']) * x.get('vel', 1)
        s.append((max(0.0, min(a, b) - MARGEN_S), max(a, b) + MARGEN_S))
    s.sort()
    out = []
    for a, b in s:
        if out and a <= out[-1][1] + 0.3:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [tuple(x) for x in out]


def _tiempos(video):
    """Los segundos de todos los cuadros (de los paquetes: no decodifica)."""
    import av
    with av.open(str(video)) as c:
        s = c.streams.video[0]
        return sorted(float(p.pts * s.time_base) for p in c.demux(s) if p.pts is not None)


def segundo_de(tramos, t):
    x = next((q for q in tramos if t < q['t1']), tramos[-1])
    return x['src'] + (t - x['t0']) * x.get('vel', 1)


def coronilla(alfa):
    """[x, y] de lo más alto de la persona, en px de la máscara; None si no hay nadie."""
    f = np.where((alfa > 150).sum(1) > max(4, alfa.shape[1] * 0.011))[0]
    if not len(f):
        return None
    y = int(f[0])
    b = alfa[y:y + max(8, alfa.shape[0] // 13)].astype(np.float32)
    return [float((b.sum(0) * np.arange(b.shape[1])).sum() / max(1.0, b.sum())), float(y)]


def _alisa(v, tiempos, s=0.10):
    """La coronilla sin saltos sueltos (mediana de tres y media corta)."""
    v = np.asarray(v, np.float64)
    if len(v) < 5:
        return v.tolist()
    m = np.median(np.stack([v[:-2], v[1:-1], v[2:]]), axis=0)
    return np.concatenate([v[:1], m, v[-1:]]).round(1).tolist()


def amplio(tramos, dur_video, cola=0.85):
    """Los mismos tramos, con lo que cualquier propuesta pueda pedir de más (el hueco sin voz del puente sigue un poco tras la última palabra). Con esto los cuadros,
    la máscara y el fondo limpio se sacan UNA vez para las tres propuestas."""
    s = sorted((max(0.0, x['src']), min(dur_video, x['src'] + (x['t1'] - x['t0']) + cola)) for x in tramos if x.get('vel', 1) == 1)
    out = []
    for a, b in s:
        if out and a <= out[-1][1] + 0.05:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    t, r = 0.0, []
    for a, b in out:
        r.append({'t0': round(t, 4), 't1': round(t + b - a, 4), 'src': round(a, 4)})
        t += b - a
    return r


def caben(medios, tramos, hueco=0.05):
    """¿Están en `medios` todos los cuadros que piden esos tramos?"""
    ts = np.asarray(medios.get('tiempos') or [])
    if len(ts) < 2:
        return False
    pide = np.concatenate([np.linspace(x['src'], x['src'] + (x['t1'] - x['t0']) * x.get('vel', 1), max(2, int((x['t1'] - x['t0']) * 15))) for x in tramos])
    k = np.clip(np.searchsorted(ts, pide), 1, len(ts) - 1)
    return bool(np.minimum(np.abs(ts[k] - pide), np.abs(ts[k - 1] - pide)).max() <= hueco)


def _mascaras(video, tramos, ts, fps, varios, dice, recorte):
    """Encarga el recorte de cada tramo (dos a la vez: la IA solo ocupaba la mitad del tiempo) → [(a, b, su máscara en camino)…]. Uno largo va en dos mitades,
    cortado justo en un cuadro; cada mitad arranca unos cuadros antes (PRERROLLO), así que en el corte no se nota."""
    import edicion_pro_persona as EP
    pasos = []
    for a, b in segundos_usados(tramos):
        a, b = round(a, 3), round(min(b, float(ts[-1]) + 1.0 / fps), 3)
        q = int(np.searchsorted(ts, (a + b) / 2))
        m = math.floor(float(ts[q]) * 1000) / 1000 if 0 < q < len(ts) else a
        pasos += [(a, m), (m, b)] if b - a >= 3.0 and a < m < b else [(a, b)]
    todo, va = sum(b - a for a, b in pasos) or 1.0, {}

    def uno(n, a, b):
        def avanza(x):
            va[n] = x * (b - a) / todo
            dice(sum(va.values()))
        return EP.mascara_guardada(video, a, b, al_progreso=avanza, **recorte)
    return [(a, b, varios.submit(uno, n, a, b)) for n, (a, b) in enumerate(pasos)]


def preparar(video, tramos, dur, fps=30, carpeta=None, avance=None, cancelado=None, con_persona=True, **recorte):
    """→ medios (dict). `tramos` y `dur`: los del plan. `recorte`: opciones de edicion_pro_persona.mascara_guardada."""
    import av
    from PIL import Image

    import archivos_seguros
    import render_sin_resolve as RSR
    dir_ = Path(carpeta)
    ts = np.asarray(_tiempos(video))
    pide = np.asarray([segundo_de(tramos, i / fps) for i in range(int(math.ceil(dur * fps)))])
    k = np.clip(np.searchsorted(ts, pide), 1, max(1, len(ts) - 1))
    cerca = np.where(pide - ts[k - 1] < ts[k] - pide, k - 1, k) if len(ts) > 1 else np.zeros(len(pide), int)
    usa = np.unique(cerca)                                                    # índices de cuadro del vídeo que hacen falta
    lugar = {int(j): i for i, j in enumerate(usa)}
    huella = {'video': str(video), 'n': len(usa), 'primero': float(ts[usa[0]]), 'ultimo': float(ts[usa[-1]]), 'suma': float(ts[usa].sum()), 'persona': bool(con_persona), 'recorte': {a: str(b) for a, b in recorte.items()}}
    hecho = dir_ / 'medios.json'
    try:
        d = json.loads(hecho.read_text(encoding='utf-8'))
        if d.get('huella') == huella:
            return d['medios']
    except (OSError, ValueError):
        pass
    for x in ('cuadros', 'alfa'):
        (dir_ / x).mkdir(parents=True, exist_ok=True)
    para, va = cancelado or (lambda: False), [0.0, 0.0]

    def sube(i, x):
        va[i] = x
        if avance:
            avance(0.2 * va[0] + 0.75 * va[1] if con_persona else 0.95 * va[0])
    cola, fallo = queue.Queue(maxsize=16), []

    def escribe():
        while True:
            x = cola.get()
            if x is None:
                return
            try:
                im, ruta, op = x
                im.save(ruta, **op)
            except Exception as e:                                            # noqa: BLE001 (se cuenta al final)
                fallo.append(e)
    hilos = [threading.Thread(target=escribe, daemon=True, name=f'montaje-cuadros-{i}') for i in range(4)]
    [h.start() for h in hilos]
    varios = ThreadPoolExecutor(2, 'montaje-recorte')
    try:
        medida, mascaras = None, _mascaras(video, tramos, ts, fps, varios, lambda x: sube(1, x), recorte) if con_persona else []
        with av.open(str(video)) as c:
            s = c.streams.video[0]
            derecho = RSR.LectorRGB(s)                                        # (derecho y, si es HDR de iPhone, en color normal)
            s.codec_context.thread_type = 'AUTO'
            quedan, ultimo = set(lugar), int(usa[-1])
            for a, b in segundos_usados(tramos):
                if not quedan:
                    break
                c.seek(max(0, int((a - 0.05) / float(s.time_base))), stream=s, backward=True, any_frame=False)
                for f in c.decode(s):
                    if f.pts is None:
                        continue
                    t = float(f.pts * s.time_base)
                    j = int(np.argmin(np.abs(ts - t))) if len(ts) else 0
                    if j in quedan:
                        rgb = derecho(f)
                        im = Image.fromarray(rgb)
                        if medida is None:
                            e = min(1.0, ANCHO / min(im.size))
                            medida = (int(im.width * e) // 2 * 2, int(im.height * e) // 2 * 2)
                        cola.put((im if im.size == medida else im.resize(medida, Image.LANCZOS), dir_ / 'cuadros' / f'{lugar[j]:04d}.jpg', {'quality': CALIDAD_JPG}))
                        quedan.discard(j)
                        sube(0, 1 - len(quedan) / len(lugar))
                    if t > b or j >= ultimo or para():
                        break
                if para():
                    return None
        cab, vistos = [None] * len(usa), 0
        if con_persona:
            ritmo = float(np.median(np.diff(ts))) if len(ts) > 2 else 1 / fps
            for a, b, camino in mascaras:
                mov = camino.result()
                if mov is None or para():
                    break
                van = [j for j in range(len(ts)) if ts[j] >= a - 0.5 * ritmo and ts[j] < b]
                with av.open(str(mov)) as c:
                    s = c.streams.video[0]
                    s.codec_context.thread_type = 'AUTO'
                    for j, f in zip(van, c.decode(s)):
                        if j not in lugar:
                            continue
                        alfa = f.to_ndarray(format='rgba')[..., 3]
                        im = Image.fromarray(alfa)
                        im = im if im.size == medida else im.resize(medida, Image.BILINEAR)
                        i = lugar[j]
                        cab[i] = coronilla(np.asarray(im))
                        vistos += cab[i] is not None
                        cola.put((im, dir_ / 'alfa' / f'{i:04d}.png', {'compress_level': 1}))
    finally:
        varios.shutdown(cancel_futures=True)
        [cola.put(None) for _ in hilos]
        [h.join() for h in hilos]
    if fallo:
        raise fallo[0]
    W, H = medida or (ANCHO, 1920)
    ve = con_persona and vistos > 0.5 * len(usa)
    sigue = [W / 2.0, H * 0.27]
    for i, x in enumerate(cab):                                               # (un cuadro sin nadie: donde estaba)
        sigue = x or sigue
        cab[i] = sigue
    medios = {'persona': 'alfa', 'fondo': 'cuadros', 'crudo': True, 'fps': fps, 'total': len(usa), 'tiempos': [round(float(ts[j]), 4) for j in usa], 'tramos': tramos,
              'cabeza': _alisa(cab, None), 'ancho': W, 'alto': H, 'persona_vista': bool(ve)}
    archivos_seguros.escribir_json(hecho, {'huella': huella, 'medios': medios})
    if avance:
        avance(1.0)
    return medios
