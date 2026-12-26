# CineCaptions · By Cinema Productions
"""montaje_obra.py — graba un plan de montaje_pro (v6.14): los cuadros, los objetos dibujados, la voz cortada con sus sonidos y el MP4.

    montar(video, plan, salida, trabajo, …) → {'ok', 'ruta', 'motor', 'segundos', …}
    muestras(plan, medios, segundos, …)     → cuadros sueltos (para la vista previa y las pruebas)
Con tarjeta gráfica (cualquiera que abra Chrome: Windows D3D11, Mac Metal) va a unos 0,4 s por cuadro; sin ella, el mismo montaje en versión ligera:
menos tomas por cuadro y a 720 de ancho (`calidad`). No necesita ningún editor de vídeo. Nada aquí toca preferencias."""
import json
import math
import subprocess
import sys
import threading
import time
from concurrent.futures.thread import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import archivos_seguros
import montaje_medios as MM

SR = 48000
# tomas = pasadas por cuadro (desenfoque de movimiento, lente y sombras); escala = 1 → 1080 de ancho. Medido con crf 15: «faster»
# codifica 69 cuadros/s y «medium» 36, con 1 dB menos (y el que esperaba era el códec). Con crf 14 el vídeo de prueba pesó 98 MB
# contra 85 de antes; su velocidad y su calidad con 14 no se han medido sueltas
CALIDADES = {'alta': {'tomas': 40, 'escala': 1.0, 'crf': 14, 'preset': 'faster'}, 'media': {'tomas': 26, 'escala': 1.0, 'crf': 17, 'preset': 'fast'}, 'ligera': {'tomas': 12, 'escala': 2 / 3, 'crf': 18, 'preset': 'veryfast'},
             'vista': {'tomas': 12, 'escala': 0.5, 'crf': 20, 'preset': 'veryfast'}}
LUFS_FINAL, TOPE_DB = -14.2, -1.0


class Cortado(Exception):
    """El usuario lo canceló."""


class NoVale(Exception):
    """Este vídeo no se puede montar por planos (no se ve a nadie…): que siga la Edición PRO de siempre."""


def _registrar(que):
    try:
        import registro
        registro.excepcion(que, 'montaje')
    except Exception:
        pass


def contar(texto):
    try:
        import registro
        registro.info(texto, 'montaje') if hasattr(registro, 'info') else registro.aviso(texto, 'montaje')
    except Exception:
        pass


def _mjs():
    import edicion_pro_remotion as RM
    for p in (RM._recursos() / 'runtime' / 'montaje.mjs', Path(__file__).resolve().parent / 'remotion' / 'montaje.mjs'):
        if p.exists():
            return p
    return None


_TRAE = {}


def _la_trae(bundle):
    """¿Ese paquete lleva la composición «Montaje»? (uno anterior a la 6.14 no: entonces, la Edición PRO de siempre)"""
    f = Path(bundle) / 'bundle.js'
    try:
        clave = (str(f), f.stat().st_mtime_ns)
        if clave not in _TRAE:
            b = f.read_bytes()
            _TRAE[clave] = any(x in b for x in (b'id: "Montaje"', b'id:"Montaje"'))
        return _TRAE[clave]
    except OSError:
        return False


def disponible():
    import edicion_pro_remotion as RM
    return bool(RM.disponible() and _mjs() and _la_trae(RM.bundle()))


_TARJETA = {}
_SONDA = ("<html><body><script>const g=document.createElement('canvas').getContext('webgl2');const e=g&&g.getExtension('WEBGL_debug_renderer_info');"
          "document.body.innerText='TARJETA['+(g?(e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'webgl2'):'nada')+']'+(g&&g.getExtension('EXT_color_buffer_float')&&g.getExtension('EXT_float_blend')?'':' SIN_FLOAT');</script></body></html>")


def tarjeta():
    """Con qué dibuja Chrome en este equipo («NVIDIA GeForce RTX…», «Apple M2», «Intel UHD…», «SwiftShader» = sin tarjeta). Se mira una vez por sesión (~1 s)."""
    if 'nombre' in _TARJETA:
        return _TARJETA['nombre']
    import re
    import tempfile

    import edicion_pro_remotion as RM
    nombre = ''
    try:
        if not RM.SIN_GPU['si']:
            with tempfile.TemporaryDirectory(prefix='cc_tarjeta_') as d:
                f = Path(d) / 'sonda.html'
                f.write_text(_SONDA, encoding='utf-8')
                r = subprocess.run([RM._chrome(), '--headless', '--use-gl=angle', '--use-angle=' + ('metal' if sys.platform == 'darwin' else 'd3d11'), f'--user-data-dir={d}/perfil', '--dump-dom', f.as_uri()], capture_output=True, timeout=40,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0) if sys.platform == 'win32' else 0)
                m = re.search(r'TARJETA\[(.*?)\]( SIN_FLOAT)?', r.stdout.decode('utf-8', 'replace'))
                nombre = '' if not m or m.group(2) or m.group(1) == 'nada' else m.group(1)
    except Exception:
        _registrar('mirar la tarjeta')
    _TARJETA['nombre'] = nombre
    return nombre


def calidad(pedida=None):
    """'alta' con tarjeta propia (o Apple), 'media' con una integrada y 'ligera' sin ninguna que valga."""
    if pedida in CALIDADES:
        return pedida
    n = tarjeta().lower()
    if not n or 'swiftshader' in n or 'basic render' in n or 'llvmpipe' in n:
        return 'ligera'
    return 'media' if any(x in n for x in ('intel', 'uhd', 'iris', 'radeon(tm) graphics', 'vega')) and 'arc' not in n else 'alta'


def _node(trabajo, orden, al_decir, cancelado=None, mudo=240.0):
    """Lanza montaje.mjs y pasa cada novedad. Lanza Cortado si se cancela; RuntimeError si acaba mal."""
    import edicion_pro_remotion as RM
    import procesos_hijos
    f = Path(trabajo) / 'orden_node.json'
    archivos_seguros.escribir_json(f, dict(orden, bundle=str(RM.bundle()), navegador=RM._chrome()))
    mjs = _mjs()
    p = subprocess.Popen([RM._node(), str(mjs), str(f)], cwd=str(mjs.parent), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', env=RM.entorno(), **RM.opciones_proceso())
    procesos_hijos.atar(p)
    t, errores, cola = {'t': time.monotonic()}, [], []
    threading.Thread(target=lambda: cola.extend(p.stderr.read()[-2000:].splitlines()), daemon=True).start()

    def vigila():
        while p.poll() is None:
            if (cancelado and cancelado()) or time.monotonic() - t['t'] > mudo:
                t['corta'] = 'cancelado' if cancelado and cancelado() else 'mudo'
                procesos_hijos.matar(p)
                return
            time.sleep(0.4)
    threading.Thread(target=vigila, daemon=True).start()
    for linea in p.stdout:
        t['t'] = time.monotonic()
        try:
            r = json.loads(linea)
        except ValueError:
            continue
        if r.get('error'):
            errores.append(str(r['error']))
        al_decir(r)
    p.wait()
    if t.get('corta') == 'cancelado':
        raise Cortado()
    if p.returncode or errores or t.get('corta'):
        raise RuntimeError((errores or cola or [t.get('corta') or f'node {p.returncode}'])[0][:400])


# ------------------------------------------------------------------------------------------------------------------ los objetos dibujados
def dibujar_objetos(plan, carpeta, fps=30, al_estado=None):
    """Los objetos del tema de los planos «objeto» (remotion/src/tema), animados con alfa y pasados a cuadros sueltos. Al plan: objeto = {carpeta, total, fps, desde, prop}.
    El que no salga deja su plano en «limpio»."""
    import av
    from PIL import Image

    import edicion_pro_remotion as RM
    piden = [p for p in plan['planos'] if p.get('dibujo') and p.get('objeto_id')]      # (los «objeto» y el cierre, con el dibujo del tema)
    trabajos = []
    for i, p in enumerate(piden):
        dur = p['fin'] - p['ini'] + 0.1
        ident = f"obj_{i:02d}_{p['objeto_id']}"
        props = dict(p['dibujo'], golpes=[round(p['golpe'] - p['ini'], 3)], sale=0.0, _dur=round(dur, 3), _fps=fps, _ancho=900, _alto=900, zona=[0, 0, 900, 900])
        sal = RM.salida_para('MotionTema', props, Path(carpeta) / 'objetos')
        trabajos.append((p, ident, sal, {'id': 'MotionTema', 'props': props, 'salida': str(sal)}))
    hechos = RM.renderizar([t[3] for t in trabajos], al_estado) if trabajos else {}

    def guarda(x, ruta):
        Image.fromarray(x).save(ruta, quality=92, method=1, exact=True)
    for p, ident, sal, _ in trabajos:
        d = Path(carpeta) / ident
        try:
            if not hechos.get(str(sal)):
                raise RuntimeError('no se animó')
            if not (d / 'listo').exists():
                d.mkdir(parents=True, exist_ok=True)
                with av.open(str(sal)) as c, ThreadPoolExecutor(6) as varios:
                    van = [varios.submit(guarda, f.to_ndarray(format='rgba'), d / f'{n:04d}.webp') for n, f in enumerate(c.decode(video=0))]
                    [x.result() for x in van]
                (d / 'listo').write_text(str(len(van)))
            n = int((d / 'listo').read_text())
            p['objeto'] = {'carpeta': ident, 'total': n, 'fps': fps, 'desde': p['ini'], 'prop': 1}
        except Exception:
            _registrar(f"el objeto «{p.get('objeto_id')}»")
            if p['tipo'] == 'objeto':
                p['tipo'] = 'limpio'
    return plan


# ------------------------------------------------------------------------------------------------------------------------------ el sonido
def voz_del_montaje(video, plan, carpeta):
    """La voz (estéreo, 48 kHz) cortada como el montaje: cada corte con su fundido corto; en los tramos sin voz (vel ≠ 1), silencio."""
    import sonido_skill as SK
    import mirada  # noqa: F401  (sus dependencias de audio)
    o = SK.leer_audio(str(video))
    n = int(plan['fin'] * SR)
    v = np.zeros((2, n), np.float32)
    ent, sal = int(0.03 * SR), int(0.07 * SR)
    for x in plan['tramos']:
        if x.get('vel', 1) != 1 or x.get('mudo'):
            continue
        a0, b0 = max(0.0, x['src'] - 0.02), x['src'] + (x['t1'] - x['t0']) + 0.05
        a = o[:, int(a0 * SR):int(b0 * SR)].copy()
        if a.shape[1] < ent + sal:
            continue
        a[:, :ent] *= np.linspace(0, 1, ent, dtype=np.float32)
        a[:, -sal:] *= np.linspace(1, 0, sal, dtype=np.float32)
        k = int((x['t0'] - (x['src'] - a0)) * SR)
        if k < 0:
            a, k = a[:, -k:], 0
        m = min(a.shape[1], n - k)
        if m > 0:
            v[:, k:k + m] += a[:, :m]
    return v


def limita(x, tope=TOPE_DB):
    """La curva del tope: pico real (×4) ≤ `tope` dBTP en cada canal y también al sumar los dos (el altavoz del móvil). Mira 4 ms por delante y suelta en 90 ms."""
    from numpy.lib.stride_tricks import sliding_window_view
    n = x.shape[1]
    k = np.arange(-12, 13)
    pico = np.zeros(n, np.float32)
    for c in (x[0], x[1], 0.70710678 * (x[0] + x[1])):
        pico = np.maximum(pico, np.abs(c))
        for d in (0.25, 0.5, 0.75):
            h = np.sinc(k - d) * np.hanning(27)[1:-1]
            pico = np.maximum(pico, np.abs(np.convolve(c, h / h.sum(), mode='same')))
    g = np.minimum(1.0, 10 ** ((tope - 0.15) / 20) / np.maximum(pico, 1e-9))
    w = 192
    q = sliding_window_view(np.pad(g, (0, w), mode='edge'), w + 1).min(1)[:n]
    if q.min() >= 1.0:
        return np.ones(n, np.float32)
    a, y, o = math.exp(-1 / (0.09 * SR)), 1.0, np.empty(n)
    for i, u in enumerate(q.tolist()):
        y = u if u < y else u + (y - u) * a
        o[i] = y
    return np.minimum(1.0, np.convolve(np.pad(o, (w - 1, 0), mode='edge'), np.ones(w) / w, mode='valid')[:n]).astype(np.float32)


def sonido(video, plan, carpeta, estilo, fps=30, con_sfx=True, musica=None):
    """La mezcla del montaje y sus pistas sueltas. → {'mezcla': wav, 'voz': wav, 'eventos': […], 'musica': wav o None}
    `musica`: {'d': lo que decidió «Todo por ti», 'palabras': las del vídeo sin cortar} para componerle la suya (musica_propia)."""
    import sonido_oido as O
    import sonido_planos as SP
    import sonido_skill as SK
    dir_ = Path(carpeta) / 'sonido'
    dir_.mkdir(parents=True, exist_ok=True)
    v = voz_del_montaje(video, plan, carpeta)
    lu = O.lufs(v)
    if np.isfinite(lu) and lu > -60:
        v *= 10 ** ((-15.0 - lu) / 20)
    n, efectos, eventos, cama, banda, tono = v.shape[1], np.zeros_like(v), [], None, None, None
    try:
        m = v[:, :v.shape[1] // 2400 * 2400]
        import sonido_fino as FI
        b, o = FI.medir_voz(m)
        cama = O.Cama(O.lufs_bloques(m), [{'start': p['start'], 'end': p['end'], 'word': p['word']} for p in plan.get('palabras') or []] or [{'start': 0, 'end': plan['fin']}], b, o)
    except Exception:
        _registrar('la medida de la voz')
    if musica and cama is not None:
        import musica_propia
        banda, tono = musica_propia.del_montaje(video, musica.get('palabras'), plan, musica['d'], cama, dir_ / 'musica.wav')
    if con_sfx and cama is not None:
        try:
            (dir_ / 'efectos').mkdir(exist_ok=True)
            for i, (e, x, cuadro) in enumerate(SP._audios(SP.del_montaje(plan, estilo, fps, plan.get('temas') or ()), estilo, fps, cama, {'tono': tono} if tono else None)):
                k = int(round(cuadro / fps * SR))
                q = min(x.shape[1], n - k)
                if q <= 0:
                    continue
                efectos[:, k:k + q] += x[:, :q]
                np.save(dir_ / 'efectos' / f'{i:02d}.npy', x[:, :q])
                eventos.append({'archivo': str(dir_ / 'efectos' / f'{i:02d}.npy'), 'muestra': k, 'nombre': SP._nombre(e), 'ambiente': e['rol'].startswith('amb:'), 't': e['t'], 'que': e.get('que')})
        except Exception:
            _registrar('los sonidos')
            eventos = []
    x = v + efectos
    if banda is not None:
        q = min(n, banda.shape[1])
        x[:, :q] += banda[:, :q]
    lu = O.lufs(x)
    g = 10 ** ((LUFS_FINAL - lu) / 20) if np.isfinite(lu) and lu > -60 else 1.0
    x = x * g
    curva = limita(x)
    cola = int(0.12 * SR)
    curva[-cola:] *= np.linspace(1, 0, cola, dtype=np.float32)
    SK._escribir_wav(dir_ / 'mezcla.wav', x * curva)
    SK._escribir_wav(dir_ / 'voz.wav', v * g * curva)
    np.save(dir_ / 'curva.npy', curva * g)
    return {'mezcla': dir_ / 'mezcla.wav', 'voz': dir_ / 'voz.wav', 'eventos': eventos, 'curva': dir_ / 'curva.npy', 'musica': dir_ / 'musica.wav' if banda is not None else None}


# ------------------------------------------------------------------------------------------------------------------------------- el vídeo
def _h264(ruta, W, H, fps, q):
    """Un trozo del vídeo final, listo para pegarse con los demás sin volver a comprimir."""
    import av
    from fractions import Fraction
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    o = av.open(str(ruta), 'w')
    s = o.add_stream('libx264', rate=Fraction(fps))
    c = s.codec_context
    c.width, c.height, c.pix_fmt = W, H, 'yuv420p'
    c.options = {'crf': str(q['crf']), 'preset': q['preset'], 'x264-params': 'keyint=60'}
    c.color_primaries = c.color_trc = c.colorspace = c.color_range = 1
    return o, s, False


_DIRECTO = {'si': True}


def _con_directo(hazlo, reserva):
    """Primero por el camino directo; si falla por lo que sea (y no porque se cancele), por el de siempre."""
    if _DIRECTO['si']:
        try:
            return hazlo()
        except Cortado:
            raise
        except Exception:
            _registrar('la entrega directa de los cuadros')
            _DIRECTO['si'] = False
    return reserva()


def _unir(trozos, mezcla, salida, fps):
    """Los trozos H.264 uno detrás de otro (sin volver a comprimir) y el sonido en AAC."""
    import av
    salida = Path(salida)
    tmp = salida.with_name(salida.stem + '.parcial.mp4')
    with av.open(str(tmp), 'w', options={'movflags': '+faststart'}) as o, av.open(str(mezcla)) as au:
        vs = None
        ao = o.add_stream('aac', rate=SR)
        ao.codec_context.bit_rate = 320000
        base = 0
        for f in trozos:
            with av.open(str(f)) as c:
                s = c.streams.video[0]
                if vs is None:
                    vs = o.add_stream_from_template(s)
                    vs.time_base = s.time_base
                paq = [p for p in c.demux(s) if p.dts is not None]
                cero = min(p.pts for p in paq)
                cuadro = round(1 / fps / float(s.time_base))
                for p in paq:
                    p.pts, p.dts = p.pts - cero + base, p.dts - cero + base
                    p.stream = vs
                    o.mux(p)
                base += cuadro * len(paq)
        for f in au.decode(audio=0):
            for p in ao.encode(f):
                o.mux(p)
        for p in ao.encode(None):
            o.mux(p)
    return archivos_seguros.poner_aunque_este_abierto(tmp, salida)


def _props(plan, medios, q, **mas):
    limpio = {k: v for k, v in plan.items() if k not in ('palabras',)}
    limpio['voz'] = [[str(w['word']), round(float(w['start']), 3)] for w in plan.get('palabras') or []]      # (cada palabra con su segundo: la usan los planos propios de los estilos)
    return dict({'plan': limpio, 'medios': dict({k: v for k, v in medios.items() if k != 'casa'}, tramos=plan['tramos'], salida_fps=plan.get('fps', 30)), 'tomas': q['tomas'], 'escala': q['escala'], 'dur': plan['fin']}, **mas)


def muestras(plan, medios, carpeta, segundos, salida, cal='vista', formato='jpeg', cancelado=None):
    q = CALIDADES[cal]
    _node(carpeta, {'medios': str(carpeta), 'medios2': medios.get('casa'), 'props': _props(plan, medios, q, muestras=[round(float(s), 4) for s in segundos]), 'muestras': str(salida), 'formato': formato}, lambda r: contar(f"Montaje, cuadros sueltos: {r['aviso']}") if r.get('aviso') else None, cancelado)
    return sorted(Path(salida).glob('*.' + ('png' if formato == 'png' else 'jpeg')), key=lambda p: int(p.stem.split('-')[-1]))


TROZO = 420                     # cuadros por trozo, como mucho y más o menos: abrir la página cuesta más que dibujar cincuenta; y si uno falla, solo se repite ese


def partir(plan, n, fps=30, ala_vez=1, trozo=TROZO):
    """[(desde, hasta)…] en cuadros, todos de largo parecido (así `ala_vez` navegadores acaban juntos) y cortando donde cambia el plano, si cambia por ahí cerca."""
    cortes = sorted({min(n, max(0, int(math.ceil(p['ini'] * fps - 1e-3)))) for p in plan['planos']} | {0, n})
    m = max(1, math.ceil(n / trozo), min(ala_vez, n // 60))
    out, a = [], 0
    for k in range(1, m + 1):
        justo = round(n * k / m)
        b = min(cortes, key=lambda c: abs(c - justo))
        if k == m or abs(b - justo) > 0.14 * n / m:
            b = justo
        if b > a:
            out.append((a, b))
            a = b
    return out


def _aparte(hazlo, nombre):
    """Lo hace en otro hilo mientras se sigue; `espera()` devuelve lo que dio (o lanza su error)."""
    caja = {}

    def va():
        try:
            caja['da'] = hazlo()
        except Exception as e:                                                # noqa: BLE001
            caja['error'] = e
    h = threading.Thread(target=va, daemon=True, name=nombre)
    h.start()

    def espera(tope=None):
        h.join(tope)
        if 'error' in caja:
            raise caja['error']
        if 'da' not in caja:
            raise RuntimeError(f'«{nombre}» no acabó')
        return caja['da']
    return espera


def _medios(video, plan, trabajo, fps, avisar, para, fino, comun):
    """Los cuadros y la máscara. Con `comun` (una carpeta), los de todas las propuestas de ese vídeo: la primera los saca y las demás los encuentran hechos."""
    mas = {'fino': True} if fino else {}
    if comun:
        try:
            import render_sin_resolve as RSR
            tr = MM.amplio(plan['tramos'], float(RSR.medir_video(str(video)).get('duracion') or 1e9))
            m = MM.preparar(video, tr, tr[-1]['t1'], fps, comun, avance=avisar, cancelado=para, **mas)
            if m is None:
                return None, comun
            if MM.caben(m, plan['tramos']):
                return dict(m, tramos=plan['tramos']), comun
        except Exception:
            _registrar('los cuadros de todas las propuestas')
    return MM.preparar(video, plan['tramos'], plan['fin'], fps, trabajo, avance=avisar, cancelado=para, **mas), trabajo


def montar(video, plan, salida, trabajo, progreso=None, cancelado=None, cal=None, fino=False, con_sfx=True, comun=None, musica=None):
    """Graba el plan entero. `progreso(f, texto)`."""
    avisar, t0 = progreso or (lambda f, t='': None), time.time()
    para = cancelado or (lambda: False)
    trabajo, fps = Path(trabajo), int(plan.get('fps', 30))
    trabajo.mkdir(parents=True, exist_ok=True)
    cal = calidad(cal)
    q = CALIDADES[cal]
    avisar(0.02, 'Recortando a la persona…')
    objetos = _aparte(lambda: dibujar_objetos(plan, trabajo, fps), 'montaje-objetos')                  # (no les hacen falta los cuadros: van a la vez que el recorte)
    medios, casa = _medios(video, plan, trabajo, fps, lambda f: avisar(0.02 + 0.40 * f, 'Recortando a la persona…'), para, fino, Path(comun) if comun else None)
    if medios is None or para():
        raise Cortado()
    medios = dict(medios, casa=str(casa))
    if not medios['persona_vista']:
        raise NoVale('no se distingue a una persona en el vídeo')
    if cal != 'ligera':
        import montaje_placa
        medios = montaje_placa.placa(medios, casa)                         # (con la cámara quieta, el fondo de verdad detrás de ella y un recorte más limpio)
    if any(p.get('prof') for p in plan['planos']):                            # (a qué distancia está cada cosa del fondo; si no se puede, todo sale igual)
        import montaje_prof
        medios = montaje_prof.poner(medios, video, casa, plan['planos'], cal)
    avisar(0.42, 'Dibujando los objetos…')
    objetos()
    suena = _aparte(lambda: sonido(video, plan, trabajo, int(plan['estilo']), fps, con_sfx, musica), 'montaje-sonido')
    n, procesos = int(round(plan['fin'] * fps)), 1 if cal == 'ligera' else 2
    trozos = [{'desde': a, 'hasta': b - 1, 'salida': str(trabajo / 'trozos' / f'{cal}_{a:05d}.mp4')} for a, b in partir(plan, n, fps, procesos, TROZO // 2 if cal == 'ligera' else TROZO)]
    info = {}

    def dice(r):
        if r.get('motor'):
            info['motor'] = r['motor']
        if r.get('progreso') is not None:
            avisar(0.48 + 0.48 * float(r['progreso']), 'Grabando…')
    orden = {'medios': str(trabajo), 'medios2': medios.get('casa'), 'props': _props(plan, medios, q), 'trozos': trozos, 'procesos': procesos, 'hilos': 2, 'crf': q['crf'], 'preset': q['preset']}
    W, H = medidas(medios, q['escala'])

    def directo():
        import montaje_directo as MD
        for t in trozos:
            Path(t['salida']).unlink(missing_ok=True)
        cintas = {(i, 0): MD.Cinta(t['desde'], t['hasta'] - t['desde'] + 1, lambda t=t: _h264(t['salida'], W, H, fps, q), _mete) for i, t in enumerate(trozos)}
        with MD.Recibe(W, H, cintas) as r:
            _node(trabajo, dict(orden, directo=r.url), dice, para)
            [x.espera() for x in cintas.values()]

    try:
        _con_directo(directo, lambda: _node(trabajo, orden, dice, para))
    except RuntimeError as e:                                                 # otra vez, solo lo que falta y sin tarjeta si fue ella
        _registrar('una tanda')
        faltan = [t for t in trozos if not Path(t['salida']).exists() or Path(t['salida']).stat().st_size < 5000]
        import edicion_pro_remotion as RM
        if 'mudo' in str(e) or 'GL' in str(e) or 'context' in str(e).lower():
            RM.SIN_GPU['si'] = True
        _node(trabajo, dict(orden, trozos=faltan or trozos, procesos=1), dice, para)
    caja = suena(300)
    avisar(0.97, 'Uniendo…')
    salida = _unir([t['salida'] for t in trozos], caja['mezcla'], salida, fps)
    avisar(1.0, '')
    return {'ok': True, 'ruta': str(salida), 'motor': info.get('motor'), 'calidad': cal, 'cuadros': n, 'segundos': round(time.time() - t0, 1), 'medios': medios, 'sonido': caja, 'con_audio': True}

def montar_propuesta(video, palabras, dur, d, mirada, idioma, salida, trabajo, progreso=None, cancelado=None, propuesta=None):
    """Lo mismo que propuestas_obra.montar, por planos: `d` es la decisión de todo_por_ti (estilo, perfil, sonido…). Lanza NoVale si este vídeo no da para ello.
    → {'ok', 'ruta', 'obra': {'montaje': True, …}}; con esa `obra`, `capas()` hace la ficha para ordenar_entrega."""
    import montaje_pro as MP
    import render_sin_resolve as RSR
    med = RSR.medir_video(str(video))
    por = MP.conviene(med, mirada, dur, palabras)
    if not por and not disponible():
        por = 'falta el motor de animación'
    if por:
        raise NoVale(por)
    letra = propuesta or (d.get('letra') if d.get('letra') in ('A', 'B', 'C') else None) or {'no': 'A', 'sobria': 'A', 'sobrio': 'A', 'media': 'B', 'medio': 'B', 'espectaculo': 'C'}.get(str(d.get('ritmo') or d.get('densidad') or ''), 'B')
    plan = MP.planear(palabras, dur, d.get('estilo') or 'Kinetic', idioma, d.get('perfil') or d, mirada, letra, vertical=med['alto'] >= 1.55 * med['ancho'])
    mal = MP.comprobar(plan) if plan else ['no salió ningún plano']
    if mal:
        raise NoVale('; '.join(mal[:2]))
    r = montar(video, plan, salida, trabajo, progreso, cancelado, cal='vista' if min(med['ancho'], med['alto']) < 900 else None, con_sfx=d.get('sonido') != 'nada', fino=d.get('recorte') == 'fino', comun=Path(trabajo).parent / f'montaje_{Path(str(video)).stem[:40]}',
               musica=None if d.get('sonido') == 'nada' else {'d': dict(d, musica=((d.get('mirada') or mirada or {}).get('oido') or {}).get('musica')), 'palabras': palabras})      # (lo mismo que todo_por_ti.direccion: callado, o el vídeo ya trae la suya)
    r['obra'] = {'montaje': True, 'plan': plan, 'medios': r['medios'], 'sonido': r['sonido'], 'calidad': r['calidad'], 'trabajo': str(trabajo)}
    return r


# ------------------------------------------------------------------------------------------------------------------ por capas (para los editores)
PISTA = {'fondo': 'V2', 'detras': 'V3', 'persona': 'V4', 'motions': 'V5', 'textos': 'V6', 'acabado': 'V7'}
_T = ('fondo', 'detras', 'persona', 'motions', 'textos', 'acabado')
CAPAS_DE = {'gancho': _T, 'nombre': ('fondo', 'detras', 'persona', 'motions', 'textos', 'acabado'), 'brote': _T, 'vertigo': ('fondo', 'detras', 'persona', 'textos', 'acabado'), 'estudio': ('motions', 'textos', 'acabado'),
            'puente': ('motions', 'textos', 'acabado'), 'balanza': ('fondo', 'detras', 'persona', 'textos', 'acabado'), 'red': _T, 'impacto': ('fondo', 'detras', 'persona', 'textos', 'acabado'), 'muro': ('fondo', 'persona', 'motions', 'textos', 'acabado'),
            'cierre': ('fondo', 'motions', 'textos', 'acabado'), 'limpio': ('fondo', 'persona', 'textos', 'acabado'), 'objeto': _T, 'cifra': ('fondo', 'detras', 'persona', 'textos', 'acabado'), 'estampa': ('fondo', 'detras', 'persona', 'textos', 'acabado')}


def capas_de(plan, p):
    """Las capas de ese plano, de atrás adelante. En el Estilo 3, «limpio» lleva una selección y un cursor delante de ella."""
    cs = CAPAS_DE[p['tipo']]
    return tuple(x for x in _T if x in cs or x == 'motions') if int(plan.get('estilo') or 1) == 3 and p['tipo'] == 'limpio' else cs


def nombre_plano(i, p):
    """«03 Ingeniería»: lo que se busca en la línea de tiempo."""
    x = p.get('clave') or {}
    t = (x.get('texto') if isinstance(x, dict) else '') or next((q.get('texto') for k in ('arco', 'nombre', 'lineas') for q in (p.get(k) or [])[:1]), '') or p.get('objeto_id') or (f"{p['valor']:g}" if p.get('valor') is not None else '')
    if not t:
        from montaje_pro import FLOJAS, _pl                                  # (la palabra que más dice, no «Y lo»)
        ws = [w.strip('.,;:¿?¡!') for b in p.get('bloques') or [] for f in b['filas'] for w in str(f['texto']).split()]
        t = max(ws, key=lambda w: (_pl(w) not in FLOJAS, len(w)), default='') or p['tipo']
    return f"{i:02d} {str(t).strip(' ¿?¡!.,').capitalize()[:28]}"


def _codificador(ruta, w, h, fps, alfa):
    import av
    from fractions import Fraction
    o = av.open(str(ruta), 'w')
    s = o.add_stream('prores_ks', rate=Fraction(fps))
    c = s.codec_context
    c.width, c.height, c.pix_fmt = w, h, 'yuva444p10le' if alfa else 'yuv422p10le'
    c.options = dict({'profile': '4' if alfa else '2', 'vendor': 'apl0'}, **({'alpha_bits': '8'} if alfa else {}))
    c.color_primaries = c.color_trc = c.colorspace = 1
    c.color_range = 1
    return o, s


def _mete(o, s, rgba, alfa, n):
    import av
    from av.video.reformatter import ColorRange, Colorspace
    if rgba.ndim == 2:                                                        # (ya viene en YUV 4:2:0, BT.709: tal cual al codificador)
        f = av.VideoFrame.from_ndarray(rgba, format='yuv420p')
        f.colorspace, f.color_range = Colorspace.ITU709, ColorRange.MPEG
    else:
        f = av.VideoFrame.from_ndarray(np.ascontiguousarray(rgba if alfa else rgba[..., :3]), format='rgba' if alfa else 'rgb24')
        f = f.reformat(format=s.codec_context.pix_fmt, dst_colorspace=Colorspace.ITU709, dst_color_range=ColorRange.MPEG)
    f.pts, f.time_base = n, 1 / s.codec_context.framerate
    for p in s.encode(f):
        o.mux(p)


def medidas(medios, escala=1.0):
    """(ancho, alto) de lo que se graba: el lado corto a 1080 × escala, con la forma del vídeo (la misma cuenta que MontajePro.tsx)."""
    u = 1080 / min(medios['ancho'], medios['alto'])
    return tuple(int(math.floor(medios[k] / 2 * escala * u + 0.5)) * 2 for k in ('ancho', 'alto'))


def _claves(cams, medios, escala=1.0, nativo=1.0):
    """El encuadre de cada plano como fotogramas clave para el vídeo original (V1): x e y en px del proyecto y escala en % de los píxeles del ARCHIVO, que es como
    la cuentan los editores (`nativo` = ancho del proyecto entre ancho del archivo). Solo los que hacen falta."""
    W, H = medidas(medios)                                                   # (la cámara va en px de diseño: el lado corto, 1080)

    def una(c):
        s = max(1.0, min(4.0, c['s']))
        x, y = (max(-L / 2 * (s - 1), min(L / 2 * (s - 1), (L / 2 - v) * s)) for L, v in ((W, c['cx']), (H, c['cy'])))
        return {'t': round(c['t'], 4), 'escala': round(s * 100 * nativo, 2), 'x': round(x * escala, 1), 'y': round(y * escala, 1)}

    def pocas(q):
        if len(q) < 3:
            return q
        a, b, m, j = q[0], q[-1], 0.0, 0
        for i in range(1, len(q) - 1):
            k = (q[i]['t'] - a['t']) / max(1e-6, b['t'] - a['t'])
            d = max(abs(q[i][n] - (a[n] + (b[n] - a[n]) * k)) / t for n, t in (('escala', 0.5 * nativo), ('x', 2.0), ('y', 2.0)))
            if d > m:
                m, j = d, i
        return pocas(q[:j + 1])[:-1] + pocas(q[j:]) if m > 1 else [a, b]
    return pocas([una(c) for c in cams])


def capas(video, plan, obra, trabajo, progreso=None, cancelado=None, original=None):
    """Cada plano separado por capas con transparencia, los sonidos sueltos y su ficha (capas.json) con rutas absolutas: lo que pide ordenar_entrega.entregar.
    `obra`: lo que devolvió montar(). `original`: el vídeo del usuario ya en un formato que abran los editores (si no, el suyo)."""
    from PIL import Image
    avisar, para, trabajo, fps = progreso or (lambda f, t='': None), cancelado or (lambda: False), Path(trabajo), int(plan.get('fps', 30))
    medios, q = obra['medios'], CALIDADES[obra.get('calidad') if obra.get('calidad') in ('alta', 'media') else 'ligera']
    escala = 1.0 if q['escala'] >= 1 else q['escala']
    W, H = medidas(medios, escala)
    casa, video_f, trabajos = trabajo / 'capas', [], []
    for i, p in enumerate(plan['planos'], 1):
        a, b = math.ceil(p['ini'] * fps - 1e-3), math.ceil(p['fin'] * fps - 1e-3)
        cs, nom = capas_de(plan, p), nombre_plano(i, p)
        sal = [casa / PISTA[c] / f'{i:02d}_{c}.mov' for c in cs]
        for c, s in zip(cs, sal):
            s.parent.mkdir(parents=True, exist_ok=True)
            video_f.append({'pista': PISTA[c], 'archivo': str(s), 'nombre': nom, 'ini': round(a / fps, 4), 'fin': round(b / fps, 4), 'entrada': 0.0, 'alfa': c != cs[0]})
        trabajos.append({'desde': a / fps, 'dur': (b - a) / fps, 'capas': list(cs), 'dir': str(casa / f'tira_{i:02d}'), '_sal': sal, '_n': b - a})
    cams = {}
    orden = {'medios': str(trabajo), 'medios2': medios.get('casa'), 'props': _props(plan, medios, dict(q, escala=escala)), 'capas': [{k: v for k, v in t.items() if k[0] != '_'} for t in trabajos], 'hilos': 2}
    abiertos, espera = {}, {}

    def cierra(i):
        for o, s in abiertos.pop(i, []):
            for p in s.encode(None):
                o.mux(p)
            o.close()

    def llega(r):
        if r.get('progreso') is not None:
            avisar(float(r['progreso']), 'Separando las capas…')
        if r.get('cam'):
            cams.setdefault(r['cam'].get('plano', 0), {})[round(r['cam']['t'], 4)] = r['cam']
        if r.get('capa') is None:
            return
        i, t = r['capa'], trabajos[r['capa']]
        if i not in abiertos:
            abiertos[i], espera[i] = [_codificador(s, W, H, fps, k > 0) for k, s in enumerate(t['_sal'])], [0, {}]
        toca = espera[i]
        toca[1][r['cuadro']] = r['ruta']
        while toca[0] in toca[1]:
            ruta = toca[1].pop(toca[0])
            tira = np.asarray(Image.open(ruta).convert('RGBA'))
            for k, (o, s) in enumerate(abiertos[i]):
                _mete(o, s, tira[:, k * W:(k + 1) * W], k > 0, toca[0])
            Path(ruta).unlink(missing_ok=True)
            toca[0] += 1
        if toca[0] >= t['_n']:
            cierra(i)

    def directo():
        import montaje_directo as MD
        cintas = {(i, k): MD.Cinta(0, t['_n'], lambda s=s, k=k: (*_codificador(s, W, H, fps, k > 0), k > 0), _mete) for i, t in enumerate(trabajos) for k, s in enumerate(t['_sal'])}
        with MD.Recibe(W, H, cintas) as r:
            _node(trabajo, dict(orden, directo=r.url), llega, para)
            [x.espera() for x in cintas.values()]

    def por_fotos():
        _node(trabajo, orden, llega, para)
        [cierra(i) for i in list(abiertos)]
    _con_directo(directo, por_fotos)
    v1, nativo = [], 1.0
    try:
        import render_sin_resolve as RSR
        nativo = W / RSR.medir_video(str(original or video))['ancho']
    except Exception:
        _registrar('medir el vídeo original')
    for i, p in enumerate(plan['planos'], 1):
        c = [cams[i - 1][t] for t in sorted(cams.get(i - 1) or {})]
        for x in plan['tramos']:                                              # (el original, cortado: un clip por tramo y plano; donde no hay voz, no hace falta)
            a, b = max(p['ini'], x['t0']), min(p['fin'], x['t1'])
            if x.get('vel', 1) != 1 or b - a < 2 / fps or p['tipo'] == 'cierre':
                continue
            suyas = [k for k in c if a - 1e-3 <= k['t'] < b + 1e-3]
            v1.append({'pista': 'V1', 'archivo': str(original or video), 'nombre': nombre_plano(i, p) + ' (original)', 'ini': round(a, 4), 'fin': round(b, 4), 'entrada': round(x['src'] + a - x['t0'], 4), 'alfa': False, 'mov': _claves(suyas, medios, escala, nativo) if len(suyas) > 1 else [] if abs(nativo - 1) < 1e-3 else [{'t': round(a, 4), 'escala': round(100 * nativo, 2), 'x': 0, 'y': 0}]})
    textos = []
    try:
        from montaje_pro import frases
        textos = [{'ini': round(f[0]['t0'], 2), 'fin': round(max(f[-1]['t1'], f[0]['t0'] + 0.6), 2), 'texto': ' '.join(str(w['word']) for w in f)} for f in frases([dict(w, t0=w['start'], t1=w['end']) for w in plan.get('palabras') or []])]
    except Exception:
        _registrar('los subtítulos')
    from propuestas_obra import NOTA_MUSICA
    suena = pistas(plan, obra['sonido'], trabajo, fps)
    return {'fps': fps, 'ancho': W, 'alto': H, 'dur': plan['fin'], 'video': v1 + video_f, 'audio': suena, 'notas': [NOTA_MUSICA] if any(a['pista'] == 'A4' for a in suena) else [],
            'marcas': [{'t': round(p['ini'], 3), 'nombre': nombre_plano(i, p)} for i, p in enumerate(plan['planos'], 1)], 'textos': textos}


def pistas(plan, son, trabajo, fps=30):
    """La voz, cada sonido y el ambiente por separado, ya con su volumen y con la curva del tope: sumados son la mezcla."""
    import sonido_planos as SP
    import sonido_skill as SK
    curva, dir_, out = np.load(son['curva']), Path(trabajo) / 'capas' / 'sonido', []
    dir_.mkdir(parents=True, exist_ok=True)
    SP.escribir_wav24(dir_ / 'Voz.wav', SK.leer_audio(str(son['voz'])))
    out.append({'pista': 'A1', 'archivo': str(dir_ / 'Voz.wav'), 'nombre': 'Voz', 'ini': 0.0, 'fin': plan['fin'], 'db': 0})
    n, aire = 0, None
    for e in son.get('eventos') or []:
        x, k = np.load(e['archivo']), e['muestra']
        x = x * curva[k:k + x.shape[1]]
        if e['ambiente']:                                                     # (los ambientes, en un solo archivo, como sonido_planos.entregar)
            aire = np.zeros((2, len(curva)), np.float32) if aire is None else aire
            aire[:, k:k + x.shape[1]] += x
            continue
        n += 1
        nom = f"{n:02d} {e['nombre']}"
        f = dir_ / f'{nom}.wav'
        SP.escribir_wav24(f, x)
        out.append({'pista': 'A2', 'archivo': str(f), 'nombre': nom, 'ini': round(k / SR, 4), 'fin': round((k + x.shape[1]) / SR, 4), 'db': 0})
    if aire is not None:
        SP.escribir_wav24(dir_ / 'Ambiente.wav', aire)
        out.append({'pista': 'A3', 'archivo': str(dir_ / 'Ambiente.wav'), 'nombre': 'Ambiente', 'ini': 0.0, 'fin': plan['fin'], 'db': 0})
    if son.get('musica'):                                                     # (sola en su pista, para poder apagarla)
        x = SK.leer_audio(str(son['musica']))[:, :len(curva)]
        SP.escribir_wav24(dir_ / 'Musica.wav', x * curva[:x.shape[1]])
        out.append({'pista': 'A4', 'archivo': str(dir_ / 'Musica.wav'), 'nombre': 'Musica', 'ini': 0.0, 'fin': plan['fin'], 'db': 0})
    return out
