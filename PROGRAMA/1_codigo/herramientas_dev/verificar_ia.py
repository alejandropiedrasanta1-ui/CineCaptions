# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/verificar_ia.py — v6.14: ¿cada IA local carga en este equipo y contesta lo mismo que en Windows?
"""
python verificar_ia.py <carpeta de salida> [--solo viajan,tarjeta,app,bajadas,congela,sam] [--app <ejecutable compilado>]

  viajan    las que van dentro del programa (2_recursos/edicion_pro/modelos), en el procesador, por las mismas puertas que el programa (probar_ia.py)
  tarjeta   las que usan la tarjeta si la hay (CoreML en el Mac, DirectML en Windows): lo mismo, con más manga ancha (la tarjeta calcula en 16 bits)
  app       las mismas DENTRO del programa compilado (--tarea probar_ia): que el .app / .exe lleve los modelos, sus librerías y sus .py sueltos
  bajadas   E5 y TAPIR: se bajan de su origen, con su huella y con la misma función que el programa, y se comparan
  congela   (Mac) cuánto se paran los demás hilos mientras se crea una sesión de CoreML: allí el motor va dentro del programa, y un hilo parado es la ventana parada
  sam       SAM 2.1: monta el motor como el programa (Python aparte + PyTorch, SIN los modelos de voz y texto), lo baja y sigue a una persona. En un Mac
            Intel no hay: se comprueba que el programa lo sabe y se queda con el recorte de siempre

La referencia es referencia_ia.npz (de Windows, en el procesador; se rehace con --referencia, y solo si cambia un modelo o probar_ia.py). Escribe
<salida>/ia.txt y sale con 1 si algo no cuadra. Lo corren .github/workflows/verificar_mac.yml y verificar_windows.yml: en esas máquinas puede instalar; en el
equipo de alguien, `bajadas` y `sam` solo con --bajar.
"""
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve()
CODIGO = AQUI.parent.parent
REFERENCIA = AQUI.with_name('referencia_ia.npz')
EN_CI = bool(os.environ.get('CI'))
CON_TARJETA = ('modnet', 'depth_anything', 'rife', 'transnetv2')
# lo que se compara valor a valor, y cuánto se puede apartar (lo demás, por parecido)
CAJAS = {'yunet.cajas': .02, 'nanodet.personas': .02, 'nanodet.cosas': .02, 'nanodet.clases': 0, 'manos.manos': .02, 'beat_this.golpes': .045, 'tapir.camino': .01,
         'ppocr.cajas': .02}
MUESTRAS = 4096
SAM_SHA = '48c14467e5cf9e51870511feb72c89688e82dd74523142c0538b663e193ac2a7'
sys.path.insert(0, str(CODIGO))


# ------------------------------------------------------------------ comparar
def resumir(a):
    """Lo que se guarda de una salida: entera si es pequeña; si no, unos 4 000 valores repartidos."""
    a = np.asarray(a)
    if a.size > MUESTRAS:
        a = a.ravel()[::a.size // MUESTRAS + 1]
    return a.astype(np.float16) if a.dtype.kind == 'f' and a.size > 200 else a


def comparar(nombre, a, r, tarjeta=False):
    """→ (¿igual?, en una frase)"""
    if a.shape != r.shape:
        return False, f'salió {a.shape} y en Windows {r.shape}'
    a, r = a.astype(np.float64).ravel(), r.astype(np.float64).ravel()
    if not np.isfinite(a).all():
        return False, 'salieron valores imposibles (nan)'
    if nombre in CAJAS:
        d = float(np.abs(a - r).max()) if a.size else 0.0
        return a.size > 0 and d <= CAJAS[nombre], f'se aparta {d:.4f} como mucho'
    rango = float(r.max() - r.min()) or 1.0
    d, c = float(np.abs(a - r).mean()) / rango, float(np.corrcoef(a, r)[0, 1]) if a.std() > 1e-9 else 0.0
    return c >= (0.990 if tarjeta else 0.998) and d <= (0.02 if tarjeta else 0.01), f'parecido {c:.5f} · se aparta {100 * d:.2f} %'


class Resumen:
    def __init__(self, salida):
        self.f, self.lineas, self.fallos = Path(salida) / 'ia.txt', [], 0

    def anota(self, bien, parte, texto):
        self.fallos += bien is False
        self.lineas.append(f"{'OK   ' if bien else 'AVISO' if bien is None else 'FALLA'} [{parte}] {texto}")
        print(self.lineas[-1], flush=True)
        self.f.write_text('\n'.join(self.lineas) + '\n', encoding='utf-8')


def contra(R, parte, lista, salidas, tarjeta=False):
    ref = np.load(REFERENCIA)
    for nombre, bien, seg, gpu, error in lista:
        if bien is None:
            R.anota(None, parte, f'{nombre}: {error}')
            continue
        if not bien:
            R.anota(False, parte, f'{nombre}: no corre ({error})')
            continue
        notas = [(k, *comparar(k, resumir(salidas[k]), ref[k], tarjeta)) for k in ref.files if k.startswith(nombre + '.')]
        if not notas:
            R.anota(None, parte, f'{nombre} · {seg} s: corre; todavía no hay referencia con la que compararla')
            continue
        R.anota(all(n[1] for n in notas), parte, f'{nombre} · {seg} s · {gpu or "procesador"} · ' + ' · '.join(f'{k.split(".")[1]}: {t}' for k, _b, t in notas))


def entorno(salida):
    env = dict(os.environ, PYTHONIOENCODING='utf-8', QT_QPA_PLATFORM='offscreen', CINECAPTIONS_SIN_MCP='1', PYTHONDONTWRITEBYTECODE='1')
    if not EN_CI:                                              # (en el equipo de alguien, nada de su carpeta)
        casa = Path(salida) / 'casa'
        (casa / 'DaVinciSubtitles').mkdir(parents=True, exist_ok=True)
        env.update(HOME=str(casa), USERPROFILE=str(casa))
    return env


# ------------------------------------------------------------------ las partes
def correr_ia(salida, nombre, cuales=None, cpu=True, tope=1500):
    """probar_ia.correr en otro proceso (el motor elige tarjeta o procesador una sola vez) → (lista, salidas)"""
    c = Path(salida) / nombre
    p = subprocess.run([sys.executable, '-B', str(AQUI), '--dentro', str(c), ','.join(cuales or ()) or '-', 'cpu' if cpu else 'tarjeta'], cwd=str(CODIGO),
                       env=entorno(salida), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=tope)
    if not (c / 'lista.json').is_file():
        raise RuntimeError('se cayó: ' + ' ⏎ '.join((p.stderr or p.stdout).splitlines()[-6:])[-600:])
    return json.loads((c / 'lista.json').read_text(encoding='utf-8')), np.load(c / 'ia.npz')


def parte_viajan(R, salida, app):
    contra(R, 'viajan', *correr_ia(salida, 'viajan'))


def parte_tarjeta(R, salida, app):
    lista, salidas = correr_ia(salida, 'tarjeta', CON_TARJETA, cpu=False)
    contra(R, 'tarjeta', lista, salidas, tarjeta=True)


def parte_app(R, salida, app):
    if not app or not Path(app).exists():
        R.anota(False, 'app', f'no hay programa compilado en {app}')
        return
    c = Path(salida) / 'app'
    c.mkdir(parents=True, exist_ok=True)
    estado = c / 'estado.txt'
    estado.unlink(missing_ok=True)
    env = entorno(salida)
    env.pop('PYTHONPATH', None)
    p = subprocess.run([str(app), '--tarea', 'probar_ia', str(estado), str(c)], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1500)
    if not (c / 'lista.json').is_file():
        R.anota(False, 'app', f'no terminó (código {p.returncode}): ' + (estado.read_text(encoding='utf-8', errors='replace') if estado.is_file() else p.stderr)[-500:].replace('\n', ' ⏎ '))
        return
    contra(R, 'app', json.loads((c / 'lista.json').read_text(encoding='utf-8')), np.load(c / 'ia.npz'))


def parte_bajadas(R, salida, app):
    """Con la función del programa: la baja, comprueba su huella y la usa."""
    for nombre, modulo in (('e5_small', 'semantica'), ('tapir', 'seguimiento')):
        t0 = time.time()
        p = subprocess.run([sys.executable, '-B', '-c', f'import sys; sys.path.insert(0, sys.argv[1]); import {modulo} as m; sys.exit(0 if m.asegurar() else 3)', str(CODIGO)],
                           env=entorno(salida), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1500)
        if p.returncode:
            R.anota(False, 'bajadas', f'{nombre}: no se pudo bajar (código {p.returncode}) ' + p.stderr[-300:].replace('\n', ' ⏎ '))
            continue
        R.anota(True, 'bajadas', f'{nombre}: bajado y con su huella en {time.time() - t0:.0f} s')
        contra(R, 'bajadas', *correr_ia(salida, nombre, (nombre,)))


CONGELADA_MS = 300                                             # con más que esto, la ventana se nota parada


def parte_congela(R, salida, app):
    if sys.platform != 'darwin':
        return
    p = subprocess.run([sys.executable, '-B', str(AQUI), '--congela'], cwd=str(CODIGO), env=entorno(salida), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1200)
    filas = [json.loads(x[8:]) for x in p.stdout.splitlines() if x.startswith('CONGELA ')]
    if not filas:
        R.anota(False, 'congela', 'no se pudo medir: ' + (p.stderr or p.stdout)[-400:].replace('\n', ' ⏎ '))
        return
    for f in filas:
        R.anota(True if f['parada'] <= CONGELADA_MS else None, 'congela', f"{f['que']} · {f['donde'] or 'procesador'} · tarda {f['tarda']:.0f} ms · los demás hilos, parados {f['parada']:.0f} ms seguidos como mucho")
    peor = max(f['parada'] for f in filas)
    R.anota(True if peor <= CONGELADA_MS else None, 'congela', f'lo peor, {peor:.0f} ms' + ('' if peor <= CONGELADA_MS else ': la ventana se nota parada; convendría el motor en un proceso aparte también en el Mac'))


def dentro_congela():
    """Un hilo que late cada 10 ms (la ventana) mientras otro crea sesiones como el programa: su hueco más largo es lo que se congela."""
    import threading
    import motor_compat as C
    import onnxruntime as ort
    import probar_ia
    w, m, latidos, vivo = C._worker(), probar_ia.modelos(), [], [True]

    def late():
        while vivo[0]:
            latidos.append(time.perf_counter())
            time.sleep(0.010)
    threading.Thread(target=late, daemon=True).start()

    def mide(que, f):
        time.sleep(0.4)
        a = time.perf_counter()
        r = f()
        b = time.perf_counter()
        time.sleep(0.05)
        ts = [x for x in list(latidos) if a - 0.05 <= x <= b + 0.05]
        parada = max((y - x for x, y in zip(ts, ts[1:])), default=b - a) * 1000
        print('CONGELA ' + json.dumps({'que': que, 'donde': (r[1].get('gpu') if isinstance(r, tuple) else w._MATE.get('gpu')) or '', 'tarda': (b - a) * 1000, 'parada': parada}, ensure_ascii=False), flush=True)
        return r
    clave = str((m / 'modnet.onnx').resolve())
    mide('sin hacer nada (la medida en vacío)', lambda: time.sleep(1.0))
    for alto, ancho in ((512, 288), (512, 896), (512, 512), (288, 512)):          # vertical, horizontal, cuadrado y el pequeño de los motions
        def crea(alto=alto, ancho=ancho):
            with w._LOCK:
                return w._sesion_mate(ort, clave, alto, ancho)
        s = mide(f'MODNet {ancho}×{alto}: crear la sesión', crea)
        x = np.zeros((1, 3, alto, ancho), np.float32)
        mide(f'MODNet {ancho}×{alto}: primer recorte', lambda s=s, x=x: s.run(None, {s.get_inputs()[0].name: x}))
        mide(f'MODNet {ancho}×{alto}: los siguientes', lambda s=s, x=x: s.run(None, {s.get_inputs()[0].name: x}))
    with w._LOCK:                                                # y lo mismo en el procesador, que con UNA sesión sirve para todos los tamaños
        w._MATE['gpu'] = ''
    s = mide('MODNet en el procesador: crear la sesión (una para todos los tamaños)', lambda: crea(512, 288))
    for alto, ancho in ((512, 288), (512, 896)):
        x = np.zeros((1, 3, alto, ancho), np.float32)
        mide(f'MODNet {ancho}×{alto} en el procesador: un recorte', lambda x=x: s.run(None, {s.get_inputs()[0].name: x}))
    foto = probar_ia.foto('fondo_02.jpg', 210, 378)[None]
    for que in ('crear y primer mapa', 'el siguiente'):
        mide(f'Depth Anything 210×378: {que}', lambda: C._con_arreglo('profundidad', foto, modelo=str(m / 'depth_anything_v2_small_fp16.onnx'), cpu=False))
    for que in ('crear y primera mirada', 'la siguiente'):       # (los dos que llegaron al final de la 6.14)
        mide(f'PP-OCRv5: {que}', lambda: (0, {'gpu': ''}, probar_ia._textos(m, False)))
        mide(f'TransNet V2: {que}', lambda: (0, {'gpu': 'según el equipo'}, probar_ia._cortes(m, False)))
    vivo[0] = False


def parte_sam(R, salida, app):
    import motor_voz
    import recorte_sam
    if not motor_voz.SOPORTADO:
        R.anota(not recorte_sam.puede() and not recorte_sam.disponible(), 'sam', 'este equipo no puede con SAM 2.1 y el programa lo sabe: recorte de siempre (MODNet)')
        return
    if not getattr(recorte_sam, 'VALIDADO', True):              # (apagado en el programa hasta que se valide: aquí solo informa, nunca es un fallo)
        anota = R.anota
        R.anota(True, 'sam', 'apagado en el programa (recorte_sam.VALIDADO): se usa MODNet. Lo que sigue es solo para saber si corre')
        R = type('Informa', (), {'anota': staticmethod(lambda bien, parte, texto: anota(bien or None, parte, texto))})
    t0, avisos = time.time(), []
    if not motor_voz.python_motor().exists():
        if sys.platform != 'darwin':
            R.anota(None, 'sam', 'sin el motor de IA instalado en este Windows: no lo monto aquí (la referencia ya es de Windows)')
            return
        motor_voz.carpeta().mkdir(parents=True, exist_ok=True)
        motor_voz._python_mac(motor_voz.carpeta())
        motor_voz._pip([f'torch=={motor_voz.TORCH_MAC}'], avisos.append)
        motor_voz.completar_requisitos(aviso=avisos.append)
        R.anota(True, 'sam', f'motor de IA montado (sin los modelos de voz y texto) en {time.time() - t0:.0f} s')
    py, guion = str(motor_voz.python_motor()), recorte_sam.script()
    env = motor_voz._sin_dyld({k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')})
    env.update(PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1')
    t0 = time.time()
    if not recorte_sam.modelo_listo():
        p = subprocess.run([py, '-s', str(guion), '--descargar'], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1800)
        if p.returncode or not recorte_sam.modelo_listo():
            R.anota(False, 'sam', 'no se pudo bajar: ' + (p.stderr or p.stdout)[-400:].replace('\n', ' ⏎ '))
            return
    pesos = next(Path(motor_voz._cache_hf()).glob('models--' + recorte_sam.REPO.replace('/', '--') + '/snapshots/*/model.safetensors'))
    import descargas
    sha = descargas.sha256_de(pesos)
    R.anota(sha == SAM_SHA, 'sam', f'modelo listo en {time.time() - t0:.0f} s · ' + ('la huella es la nuestra' if sha == SAM_SHA else f'OTRA huella: {sha}'))
    foto = Path(salida) / 'sam_foto.npy'
    np.save(foto, _foto('fondo_02.jpg', 288, 512))
    for donde in ('cpu',) + (('mps',) if sys.platform == 'darwin' else ()):
        t0, fuera = time.time(), Path(salida) / f'sam_{donde}.npz'
        p = subprocess.run([py, '-s', '-B', str(AQUI), '--sam', str(guion.parent), str(fuera), donde, str(foto)], env=env, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=1800)
        if p.returncode or not fuera.is_file():
            # (la tarjeta de un Mac de GitHub es virtual y le faltan funciones: ahí es un aviso)
            R.anota(False if donde == 'cpu' else None, 'sam', f'{donde}: no corre: ' + (p.stderr or p.stdout)[-400:].replace('\n', ' ⏎ '))
            continue
        ref = np.load(REFERENCIA)
        if 'sam.alfa' not in ref.files:
            R.anota(None, 'sam', f'{donde}: corre ({time.time() - t0:.0f} s); todavía no hay referencia de Windows con la que compararlo')
            continue
        a, r = np.load(fuera)['alfa'] > 127, ref['sam.alfa'] > 127
        iou = float((a & r).sum() / max(1, (a | r).sum())) if a.shape == r.shape else 0.0
        R.anota((iou >= 0.97) if donde == 'cpu' else (iou >= 0.95 or None), 'sam', f'{donde}: sigue a la persona {a.shape[0]} fotogramas en {time.time() - t0:.0f} s · la silueta coincide al {100 * iou:.1f} %')


# ------------------------------------------------------------------ lo que corre en el Python del motor de IA
def _foto(nombre, ancho, alto):
    from PIL import Image
    f = CODIGO.parent / '2_recursos' / 'fondos_estilos' / nombre
    return np.asarray(Image.open(f).convert('RGB').resize((ancho, alto), Image.BILINEAR))


def dentro_sam(carpeta, fuera, donde, foto):
    """Ocho fotogramas de la persona de fondo_02 con la cámara deslizándose, por el mismo camino que el programa (las dos vueltas)."""
    sys.path.insert(0, carpeta)
    os.environ['HF_HUB_OFFLINE'] = '1'
    import motor_recorte as M
    M._cargar_torch()
    from transformers import Sam2VideoModel  # noqa: F401          (antes de tapar la tarjeta: al importarse mira esas funciones por dentro)
    if donde == 'cpu':
        M.torch.cuda.is_available = lambda: False
        M.torch.backends.mps.is_available = lambda: False
        M.torch.set_num_threads(max(2, (os.cpu_count() or 4) - 1))
    sam = M.Sam()
    if sam.disp != donde:
        raise SystemExit(f'SAM fue a {sam.disp} y se pedía {donde}')
    foto = np.load(foto)                                       # (el Python del motor no trae Pillow: la foto llega ya abierta)
    cuadros = [np.ascontiguousarray(foto[:, k:k + 270]) for k in range(8)]
    r, alfas = M.Recorte(sam, 270, 512), []
    for k, c in enumerate(cuadros):
        r.mira(c, k == 0, [[0.30 - k / 270, 0.20, 0.72 - k / 270, 0.93]] if k == 0 else None, None)
    if r.fin_mira() != 1:
        raise SystemExit('no siguió a nadie')
    r.empieza_saca()
    for c in cuadros:
        alfas += [np.asarray(im)[::4, ::4, 3] for im in r.saca(c)]
    np.savez_compressed(fuera, alfa=np.stack(alfas))


def main():
    a = sys.argv[1:]
    if a[0] == '--dentro':
        import probar_ia
        lista = probar_ia.correr(a[1], None if a[2] == '-' else a[2].split(','), cpu=a[3] == 'cpu')
        (Path(a[1]) / 'lista.json').write_text(json.dumps(lista), encoding='utf-8')
        return 0
    if a[0] == '--congela':
        return dentro_congela()
    if a[0] == '--sam':
        return dentro_sam(*a[1:5])
    salida = Path(a[0]).resolve()
    salida.mkdir(parents=True, exist_ok=True)
    if '--referencia' in a:                                    # carpetas con ia.npz (viajan, e5_small, tapir) y sam_cpu.npz ya hechas en Windows
        junto = {}
        for f in sorted(salida.rglob('ia.npz')):
            d = np.load(f)
            junto.update({k: resumir(d[k]) for k in d.files})
        if (salida / 'sam_cpu.npz').is_file():
            junto['sam.alfa'] = np.load(salida / 'sam_cpu.npz')['alfa']
        np.savez_compressed(REFERENCIA, **junto)
        print(f'{REFERENCIA.name}: {len(junto)} salidas, {REFERENCIA.stat().st_size // 1024} KB')
        return 0
    app = a[a.index('--app') + 1] if '--app' in a else None
    partes = {'viajan': parte_viajan, 'tarjeta': parte_tarjeta, 'app': parte_app, 'bajadas': parte_bajadas, 'congela': parte_congela, 'sam': parte_sam}
    solo = a[a.index('--solo') + 1].split(',') if '--solo' in a else [p for p in partes if p != 'app' or app]
    if not EN_CI and '--bajar' not in a:
        solo = [p for p in solo if p not in ('bajadas', 'sam')]
    R, t0 = Resumen(salida), time.time()
    R.anota(True, 'equipo', f'{platform.platform()} · {platform.machine()} · Python {platform.python_version()} · CI={EN_CI}')
    for p in solo:
        t1 = time.time()
        try:
            partes[p](R, salida, app)
        except Exception as e:
            R.anota(False, p, f'{type(e).__name__}: {e} ⏎ ' + traceback.format_exc().splitlines()[-3].strip())
        print(f'      ({p}: {time.time() - t1:.0f} s)', flush=True)
    R.anota(R.fallos == 0, 'final', f'{R.fallos} fallos en {time.time() - t0:.0f} s')
    return 1 if R.fallos else 0


if __name__ == '__main__':
    sys.exit(main())
