# CineCaptions · By Cinema Productions
# 1_codigo/profundidad.py — a qué distancia está cada cosa del vídeo (IA local) y lo que se hace con eso: desenfoque de cine, poner entre medias, 2,5D y luz.
"""
v6.14. El modelo es Depth Anything V2 Small (Apache 2.0, 2_recursos/edicion_pro/modelos, 50 MB, viaja con el programa) en el motor 3.14, como MODNet:
tarjeta si la hay, procesador si no; en el Mac, SIEMPRE el procesador (profundidad_ia.py dice por qué). Sin internet. Desde el hilo de la interfaz
lanza un error: tarda segundos o minutos.

    disponible()                                        ¿está el motor y el modelo?
    mapa(rgb)                                           -> un mapa suelto (alto, ancho) float32: 0 = lo más lejos, 1 = lo más cerca
    mapas(video, t0, t1, alfa=None)                     -> Mapas, estables entre cuadros y guardados por huella
        Mapas.en(t)                                     -> el mapa pequeño de ese segundo del archivo
        Mapas.fondo(t)                                  -> el mismo SIN la persona: detrás de ella, lo que se vio ahí en otro momento
        Mapas.grande(t, rgb)                            -> al tamaño de `rgb`, con sus bordes
        Mapas.persona(t)                                -> la distancia de la persona (si se dio `alfa`)
    exportar(m, carpeta, fps, lado)                     -> NNNN.png en gris (blanco = cerca) para Remotion / three.js

Los usos, cuadro a cuadro, con y sin recorte de la persona (`alfa`: alto × ancho, 0..1; `ligero`: la mitad de detalle en lo que ya va borroso;
`z_fondo`: Mapas.fondo(t). En VÍDEO, siempre: sin él, el fondo salta en los huecos que tapan y destapan los brazos):

    desenfoque(rgb, z, alfa, fuerza)                    el fondo se va más cuanto más lejos está de la persona
    poner_entre(rgb, capa, z, prof, alfa)               una capa RGBA a la distancia `prof`: la tapa lo que esté más cerca
    camara25d(rgb, z, dx, dy, zoom, alfa)               la cámara se mueve un poco en un plano fijo (cada cosa, según su distancia)
    luz(rgb, z, alfa, …)                                una luz en la persona que cae con la distancia

Un mapa por cada CADA cuadros (los de en medio, interpolados): el modelo da otra escala en cada imagen y aquí se iguala con la anterior usando el
fondo; la persona es el ancla, así que no «respira». El borde de la persona lo da siempre el recorte, no el mapa.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
import time
from itertools import chain
from pathlib import Path

import numpy as np

MODELO = 'depth_anything_v2_small_fp16.onnx'
VERSION = 6                                             # súbela si cambia el resultado: entra en la huella
LADOS = {'alta': 518, 'media': 378, 'ligera': 294}      # lado largo del mapa (múltiplos de 14)
CARPETA = Path.home() / 'DaVinciSubtitles' / 'profundidad'
DIAS, TOPE_MB = 60, 600                                 # lo guardado: ni más días sin usarse ni más sitio que esto
TOPE_S = 3.0                                            # segundos de cálculo por segundo de vídeo que se aceptan: de ahí sale cada cuánto un mapa
LOTE = 8


# ------------------------------------------------------------------ el modelo
def ruta_modelo():
    import edicion_pro_persona as P
    return P.ruta_modelo_detector(MODELO)


def disponible() -> bool:
    try:
        import motor_compat
        return motor_compat.instalado() and ruta_modelo() is not None
    except Exception:
        return False


def _fuera_de_la_interfaz():
    if threading.current_thread() is threading.main_thread():
        qt = sys.modules.get('PySide6.QtWidgets')
        if qt is not None and qt.QApplication.instance() is not None:
            raise RuntimeError('profundidad: nunca en el hilo de la interfaz (correr_en_hilo)')


def _medida(w, h, lado):
    k = lado / float(max(w, h))
    return max(14, int(round(w * k / 14)) * 14), max(14, int(round(h * k / 14)) * 14)


def _pide(cuadros, cpu=False):
    """[n, alto, ancho, 3] uint8 → (mapas en crudo, {'gpu', 'ms'})."""
    import motor_compat
    _fuera_de_la_interfaz()
    return motor_compat._con_arreglo('profundidad', np.stack(cuadros), modelo=str(ruta_modelo()), cpu=bool(cpu))


def _normal(z):
    a, b = np.percentile(z, (1, 99))
    return np.clip((z - a) / max(1e-6, b - a), 0, 1).astype(np.float32)


def mapa(rgb, calidad='media'):
    from PIL import Image
    w, h = _medida(rgb.shape[1], rgb.shape[0], LADOS[calidad])
    return _normal(_pide([np.asarray(Image.fromarray(rgb).resize((w, h), Image.BILINEAR))])[0][0])


# ------------------------------------------------------------------ cuentas de imagen (numpy y Pillow: sin librerías nuevas)
def _talla(x, w, h, modo=None):
    """float32 [h, w] o [h, w, 3] → otra medida."""
    from PIL import Image
    modo = Image.BILINEAR if modo is None else modo
    if x.shape[:2] == (h, w):
        return x
    if x.ndim == 2:
        return np.asarray(Image.fromarray(x.astype(np.float32)).resize((w, h), modo), np.float32)
    return np.stack([_talla(x[..., i], w, h, modo) for i in range(x.shape[2])], -1)


def _caja(x, r, eje):
    """Media en una ventana de 2r+1 a lo largo de un eje (r puede no ser entero)."""
    if r < .3:
        return x
    n, k = x.shape[eje], int(np.ceil(r))
    p = [(0, 0)] * x.ndim
    p[eje] = (k + 1, k)
    c = np.cumsum(np.pad(x, p, mode='edge'), axis=eje, dtype=np.float64)
    t = lambda a: np.take(c, range(a, a + n), axis=eje)                # noqa: E731
    y = (t(2 * k + 1) - t(0)) / (2 * k + 1)
    if k > r:                                                          # (la parte que sobra, mezclada con la ventana de uno menos)
        f = r - (k - 1)
        z = (t(2 * k) - t(1)) / (2 * k - 1) if k > 1 else x
        y = y * f + z * (1 - f)
    return y.astype(np.float32)


def _suave(x, r):
    return _caja(_caja(_caja(_caja(x, r, 0), r, 1), r, 0), r, 1)


def _disco(x, r):
    """Desenfoque de lente: la media en un círculo (por franjas: cada una, una ventana horizontal corrida en vertical). Un círculo grande se hace en
    pequeño: lo que queda no tiene más detalle que ese."""
    if r < .6:
        return x
    k = int(r // 4.5)
    if k > 1:
        h, w = x.shape[:2]
        return _talla(_disco(_talla(_caja(_caja(x, k / 2, 0), k / 2, 1), max(2, w // k), max(2, h // k)), r / k), w, h)
    n = 5 if r < 4 else 7 if r < 9 else 9
    y, peso = np.zeros_like(x), 0.0
    for j in range(n):
        d = (j - (n - 1) / 2) / (n / 2)
        a = r * float(np.sqrt(1 - d * d))
        s = int(round(d * r))
        f = _caja(_caja(x, r / n, 0), a, 1)
        i = np.clip(np.arange(x.shape[0]) + s, 0, x.shape[0] - 1)
        y += f[i] * a
        peso += a
    return y / peso


def _rellena(x, w):
    """x donde w > 0 y, fuera, lo más cercano extendido (pirámide)."""
    q = [(x * w[..., None] if x.ndim == 3 else x * w, w)]
    mitad = lambda v: (lambda u: (u[::2, ::2] + u[1::2, ::2] + u[::2, 1::2] + u[1::2, 1::2]) / 4)(      # noqa: E731
        np.pad(v, [(0, v.shape[0] % 2), (0, v.shape[1] % 2)] + [(0, 0)] * (v.ndim - 2), mode='edge'))
    while min(q[-1][1].shape) > 1:
        a, b = (mitad(v) for v in q[-1])
        k = np.minimum(b * 4, 1) / np.maximum(b, 1e-6)
        q.append((a * (k[..., None] if a.ndim == 3 else k), b * k))
    a, b = q[-1]
    lleno = np.maximum(b.sum(), 1e-6)
    v = np.broadcast_to(a.sum((0, 1)) / lleno, a.shape).astype(np.float32)
    for a, b in reversed(q):
        c = 1 - b
        v = a + _talla(v, a.shape[1], a.shape[0]) * (c[..., None] if a.ndim == 3 else c)
    return v


def _sst(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ los mapas de un tramo
class Mapas:
    def __init__(self, t, z, personas=None, info=None, fondos=None):
        self.t, self.z, self.personas, self.info, self.fondos = t, z, personas, info or {}, fondos

    def _dos(self, t):
        j = int(np.clip(np.searchsorted(self.t, t) - 1, 0, len(self.t) - 1))
        k = min(j + 1, len(self.t) - 1)
        return j, k, 0.0 if k == j else float(np.clip((t - self.t[j]) / (self.t[k] - self.t[j]), 0, 1))

    def en(self, t):
        return self._entre(self.z, t)

    def fondo(self, t):
        return self._entre(self.z if self.fondos is None else self.fondos, t)

    def _entre(self, z, t):
        j, k, f = self._dos(t)
        if self.info.get('cortes') and any(self.t[j] < c <= self.t[k] for c in self.info['cortes']):
            f = float(any(self.t[j] < c <= t for c in self.info['cortes']))       # (entre dos tomas no se mezcla)
        return (z[j] * (1 - f) + z[k] * f).astype(np.float32) / 65535.

    def persona(self, t):
        if self.personas is None:
            return None
        j, k, f = self._dos(t)
        v = float(self.personas[j] * (1 - f) + self.personas[k] * f)
        return v if v >= 0 else None

    def grande(self, t, rgb):
        return ampliar(self.en(t), rgb)


def ampliar(z, rgb, r=3, eps=2e-4):
    """El mapa al tamaño de la imagen pegado a sus bordes (filtro guiado por la luz de la imagen)."""
    H, W = rgb.shape[:2]
    h, w = z.shape
    g = (rgb @ np.array([.299, .587, .114], np.float32)).astype(np.float32) / 255
    c = _talla(g, w, h)
    m = lambda v: _caja(_caja(v, r, 0), r, 1)                          # noqa: E731
    mc, mz = m(c), m(z)
    a = (m(c * z) - mc * mz) / (m(c * c) - mc * mc + eps)
    b = mz - a * mc
    return np.clip(_talla(m(a), W, H) * g + _talla(m(b), W, H), 0, 1)


def _iguala(z, ref, peso):
    """a, b para que a·z + b ≈ ref donde pesa (mínimos cuadrados sin hacer caso a lo que se aparta)."""
    x, y, w = z.ravel()[::3], ref.ravel()[::3], peso.ravel()[::3].astype(np.float64)
    a, b = 1.0, 0.0
    if w.sum() < 50:
        return a, b
    for _ in range(4):
        s = w.sum()
        mx, my = (w * x).sum() / s, (w * y).sum() / s
        v = (w * (x - mx) ** 2).sum()
        a = float((w * (x - mx) * (y - my)).sum() / v) if v > 1e-9 else 1.0
        a = min(3.0, max(1 / 3., a))
        b = float(my - a * mx)
        d = np.abs(a * x + b - y)
        w = peso.ravel()[::3] / (1 + (d / max(1e-4, 1.5 * float(np.median(d)))) ** 2)
    return a, b


def _huella(video, t0, t1, calidad, con_alfa):
    p = Path(str(video))
    s = p.stat()
    return hashlib.sha1(f'{p.resolve()}|{s.st_size}|{s.st_mtime_ns}|{t0:.3f}|{t1:.3f}|{calidad}|{con_alfa}|v{VERSION}'.encode()).hexdigest()[:16]


def _cierra(z):
    """Los mapas para el disco: 10 bits y, de cada uno, solo lo que cambia del anterior (25 s de vídeo: de 100 MB a unos pocos)."""
    z = z >> 6
    return np.concatenate([z[:1], np.diff(z, axis=0)])                 # (en uint16: lo negativo da la vuelta y vuelve al sumar)


def _abre(d):
    return np.minimum(np.cumsum(d, axis=0, dtype=np.uint16).astype(np.uint32) * 64 + 32, 65535).astype(np.uint16)


def _podar():
    try:
        suma = 0
        for f in sorted(CARPETA.glob('*.npz'), key=lambda f: -f.stat().st_mtime):
            suma += f.stat().st_size
            if time.time() - f.stat().st_mtime > DIAS * 86400 or suma > TOPE_MB * 1e6:
                f.unlink()
    except OSError:
        pass


def _cuadros(video, t0, t1):
    """(fps, ancho, alto, generador de (luz en pequeño, lee)), con lee(w, h) -> el cuadro RGB a ese tamaño, derecho. Encoge el propio descodificador y solo
    lo que se pide: pasar cada cuadro entero a RGB costaba más que el modelo."""
    import av
    import rotacion_video as RV
    with av.open(str(video)) as c:
        vs = c.streams.video[0]
        fps, k = float(vs.average_rate or 30), RV.giro(str(video))
        W, H = RV.medidas(vs.codec_context.width, vs.codec_context.height, k)

    def cuadros():
        with av.open(str(video)) as c:
            vs = c.streams.video[0]
            vs.codec_context.thread_type = 'AUTO'
            tb = float(vs.time_base)
            c.seek(max(0, int((t0 - .5) / tb)), stream=vs, backward=True, any_frame=False)
            for f in RV.fotogramas(c, vs):
                ts = float(f.pts * tb) if f.pts is not None else 0.0
                if ts < t0 - .5 / fps:
                    continue
                if ts >= t1:
                    break

                def lee(w, h, formato='rgb24', f=f):
                    a, b = (h, w) if k % 2 else (w, h)
                    return RV.derecho_nd(f.reformat(width=a, height=b, format=formato, interpolation='BILINEAR').to_ndarray(), k)
                if f.format.name in ('yuv420p', 'yuvj420p', 'nv12', 'yuv422p', 'yuv444p'):      # (la luz, saltando por su plano: gratis; encoger, 24 ms)
                    y = f.planes[0]
                    luz = np.frombuffer(y, np.uint8)[:y.line_size * f.height].reshape(f.height, y.line_size)[::max(1, f.height // 96), :f.width:max(1, f.width // 96)]
                else:
                    luz = lee(64, max(2, round(64 * H / W / 2) * 2), 'gray')
                yield luz.astype(np.float32), lee
    return fps, W, H, cuadros()


def mapas(video, t0, t1, calidad='auto', alfa=None, al_progreso=None, cada=None, cpu=False, guardar=True):
    """Los mapas de t0 a t1 (segundos del ARCHIVO). `alfa(t)` -> el recorte de la persona en ese segundo (alto × ancho, 0..1 o 0..255), o None.
    calidad: 'auto' (alta con tarjeta, ligera sin ella), 'alta', 'media', 'ligera'. None si no se pudo leer nada."""
    from PIL import Image
    _fuera_de_la_interfaz()
    archivo = CARPETA / f'{Path(str(video)).stem[:40]}_{_huella(video, t0, t1, f"{calidad}{cada or ""}{"cpu" if cpu else ""}", alfa is not None)}.npz'
    if guardar and archivo.is_file():
        try:
            d = np.load(archivo, allow_pickle=False)
            os.utime(archivo, None)
            return Mapas(d['t'], _abre(d['z']), d['p'] if d['p'].size else None, json.loads(str(d['info'])), _abre(d['f']) if d['f'].size else None)
        except Exception:
            pass
    inicio = time.time()
    fps, W, H, cuadros = _cuadros(video, t0, t1)
    primero = next(cuadros, None)                                      # (se lee UNA vez: descodificar es lo más caro en un equipo flojo)
    if primero is None:
        return None
    ms, gpu = None, ''
    if calidad == 'auto' or cada is None:                              # (una prueba con el primer cuadro: lo que tarda ESTE equipo)
        for q in (['alta', 'ligera'] if calidad == 'auto' else [calidad]):
            w, h = _medida(W, H, LADOS[q])
            x = primero[1](w, h)
            _pide([x], cpu)
            info = _pide([x, x], cpu)[1]
            ms, gpu, elegida = info['ms'], info['gpu'], q
            if ms * fps / 1000 <= 2.0 * TOPE_S:
                break
        calidad = elegida
        cada = cada or int(np.clip(np.ceil(ms * fps / 1000 / TOPE_S), 2, 8))
    w, h = _medida(W, H, LADOS[calidad])
    t, z, luces, cortes, lote, tiempos, n = [], [], [], [], [], [], 0

    def pasa():
        nonlocal gpu
        if lote:
            y, info = _pide(lote, cpu)
            gpu = info['gpu']
            tiempos.append(info['ms'])
            z.extend(y)
            lote.clear()
    antes = None
    for n, (chica, lee) in enumerate(chain([primero], cuadros)):
        corte = antes is not None and float(np.abs(chica - antes).mean()) > 26
        antes = chica
        if corte:
            cortes.append(t0 + n / fps)
        if n % cada == 0 or corte:
            t.append(t0 + n / fps)
            im = lee(w, h)
            luces.append(im.astype(np.float32).mean(-1))
            lote.append(im)
            if len(lote) >= LOTE:
                pasa()
                if al_progreso:
                    al_progreso(min(.95, n / max(1.0, (t1 - t0) * fps)))
    pasa()
    if not z:
        return None
    t = np.array(t)
    personas = None
    recortes = [None] * len(t)
    if alfa is not None:
        for j, s in enumerate(t):
            a = alfa(float(s))
            if a is not None:
                a = np.asarray(a)
                if a.dtype == np.uint8:                                # (en enteros y de un golpe: es una máscara entera por mapa)
                    recortes[j] = np.asarray(Image.fromarray(a).resize((w, h), Image.BOX), np.float32) / 255
                else:
                    a = a.astype(np.float32)
                    recortes[j] = _talla(a / (255. if a.max() > 1.5 else 1.), w, h)
    z, personas = _estables(z, luces, recortes, t, cortes)
    fondos = _fondos(z, recortes, t, cortes)
    m = Mapas(t, np.round(z * 65535).astype(np.uint16), personas,
              {'gpu': gpu, 'ms': round(float(np.median(tiempos)), 1), 'cada': cada, 'calidad': calidad, 'cuadros': n + 1, 'fps': fps, 'cortes': cortes,
               'segundos': round(time.time() - inicio, 1)}, None if fondos is None else np.round(fondos * 65535).astype(np.uint16))
    if guardar:
        try:
            CARPETA.mkdir(parents=True, exist_ok=True)
            _podar()
            tmp = archivo.with_suffix('.tmp.npz')
            f = np.array([], np.uint16) if m.fondos is None else _cierra(m.fondos)
            np.savez_compressed(tmp, t=m.t, z=_cierra(m.z), f=f, p=np.array([] if personas is None else personas, np.float32), info=json.dumps(m.info))
            os.replace(tmp, archivo)
        except OSError:
            pass
    if al_progreso:
        al_progreso(1.0)
    return m


def _estables(z, luces, recortes, t, cortes):
    """Los mapas en crudo de cada toma con la MISMA escala, sin temblor, y la distancia de la persona (−1 si no está)."""
    from PIL import Image, ImageFilter
    toma = np.searchsorted(np.array(cortes), t, side='right') if cortes else np.zeros(len(t), int)
    z, personas = np.stack(z), np.full(len(t), -1.0, np.float32)
    for k in np.unique(toma):
        ids = np.nonzero(toma == k)[0]
        ref = z[ids[0]].copy()
        for v, j in enumerate(ids):
            fuera = np.ones_like(ref) if recortes[j] is None else (recortes[j] < .05).astype(np.float32)
            if v:
                i = ids[v - 1]
                quieto = 1 / (1 + (np.abs(luces[j] - luces[i]) / 8) ** 2)
                if recortes[i] is not None:
                    fuera = fuera * (recortes[i] < .05)
                a, b = _iguala(z[j], ref, fuera * quieto)
                z[j] = a * z[j] + b
                # donde la imagen no se movió, el mapa tampoco: se queda con dos tercios del anterior
                q = .67 * np.clip(1.6 * quieto - .6, 0, 1)
                z[j] = z[j] * (1 - q) + z[i] * q
                ref = ref * .85 + z[j] * .15 if v > 1 else z[j].copy()      # (la referencia, lenta: la escala no deriva)
        a, b = np.percentile(z[ids], (1, 99))
        z[ids] = np.clip((z[ids] - a) / max(1e-6, b - a), 0, 1)
        # la persona, de ancla: su distancia cambia despacio aunque el modelo dude
        con = [j for j in ids if recortes[j] is not None and (recortes[j] > .9).sum() > 30]
        if con:
            p = np.array([np.median(z[j][recortes[j] > .9]) for j in con], np.float32)
            s = np.array([np.median(p[max(0, i - 4):i + 5]) for i in range(len(p))], np.float32)
            s = np.convolve(np.pad(s, 3, mode='edge'), np.ones(7) / 7, 'valid')
            for i, j in enumerate(con):
                borde = Image.fromarray((recortes[j] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
                z[j] = np.clip(z[j] + (s[i] - p[i]) * (np.asarray(borde, np.float32) / 255), 0, 1)
            personas[con] = s
    return z, (personas if (personas >= 0).any() else None)


def _sin_motas(z):
    """Fuera los puntos sueltos que deja una mano que pasa deprisa (se verían como agujeros en una palabra): ninguno se sale de sus cuatro vecinos."""
    p = np.pad(z, 1, mode='edge')
    a, b, c, d = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    return np.clip(z, np.minimum(np.minimum(a, b), np.minimum(c, d)), np.maximum(np.maximum(a, b), np.maximum(c, d)))


def _fondos(z, recortes, t, cortes):
    """Los mapas sin la persona. Lo que ella tapa conserva la distancia que tenía cuando se vio (antes o después, en la misma toma); lo que no se vio
    nunca, lo de al lado. Sin esto, los huecos entre los brazos y el cuerpo cambian de distancia cada vez que se destapan. None sin recortes."""
    if all(r is None for r in recortes):
        return None
    toma = np.searchsorted(np.array(cortes), t, side='right') if cortes else np.zeros(len(t), int)
    sale = np.empty_like(z)
    for k in np.unique(toma):
        ids = np.nonzero(toma == k)[0]
        ve = {}
        for j in ids:                                                  # (con margen: el mapa de ella se corre unos píxeles por fuera de su silueta)
            r = recortes[j]
            ve[j] = np.ones(z[j].shape, bool) if r is None else _caja(_caja((r > .02).astype(np.float32), 5, 0), 5, 1) < .008
        sabe, visto = np.zeros(z[0].shape, np.float32), np.zeros(z[0].shape, bool)
        for j in ids[::-1]:                                            # (de atrás adelante: lo primero que se verá en cada sitio)
            sabe, visto = np.where(ve[j], z[j], sabe), visto | ve[j]
        for j in ids:
            cambia = np.where(np.abs(z[j] - sabe) < .08, .3, 1.0)      # (poco a poco si es temblor; de golpe si se movió la cámara o algo de verdad)
            sabe = np.where(ve[j], sabe + (z[j] - sabe) * cambia, sabe)
            sale[j] = _sin_motas(sabe if visto.all() else _rellena(sabe, visto.astype(np.float32)))
    return np.clip(sale, 0, 1)


def exportar(m, carpeta, fps, lado=960, video=None, t0=None):
    """Un PNG gris por cuadro del vídeo (blanco = cerca), nombrado por su número de cuadro: round(segundo × fps). Con `video`, pegado a sus bordes."""
    from PIL import Image
    from recorte_sam import _leer
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    a, b = float(m.t[0]), float(m.t[-1])
    n = 0
    if video is not None:
        for i, (x, _g) in enumerate(_leer(video, a, b + 1 / fps, lado, lado)[3]()):
            s = a + i / fps
            Image.fromarray((m.grande(s, x) * 255 + .5).astype(np.uint8)).save(carpeta / f'{round(s * fps):04d}.png', compress_level=3)
            n += 1
        return n
    for i in range(int(round(a * fps)), int(round(b * fps)) + 1):
        z = m.en(i / fps)
        k = lado / max(z.shape)
        Image.fromarray((_talla(z, int(round(z.shape[1] * k)), int(round(z.shape[0] * k))) * 255 + .5).astype(np.uint8)).save(carpeta / f'{i:04d}.png')
        n += 1
    return n


# ------------------------------------------------------------------ los usos
def _alfa(alfa, H, W):
    if alfa is None:
        return None
    a = np.asarray(alfa, np.float32)
    return _talla(a / (255. if a.max() > 1.5 else 1.), W, H)


def _foco(z, a):
    """La distancia de la persona (o, sin recorte, la de lo que está cerca en el centro)."""
    if a is not None:
        m = _talla(a, z.shape[1], z.shape[0]) > .9
        if m.sum() > 30:
            return float(np.median(z[m]))
    h, w = z.shape
    return float(np.percentile(z[h // 4:, w // 4:3 * w // 4], 75))


def _sin_persona(rgb, z, a, k, z_fondo=None):
    """(imagen y mapa del fondo, a 1/k, sin la persona: lo de al lado extendido por debajo de ella; del mapa, mejor lo que se sabe: z_fondo)."""
    H, W = rgb.shape[:2]
    h, w = max(2, H // k), max(2, W // k)
    x, zz = _talla(rgb.astype(np.float32), w, h), _talla(z, w, h)
    if a is None:
        return x, zz
    d = _talla(a, w, h)
    r = max(1.0, 9.0 * H / 1920 / k)
    libre = (_caja(_caja((d > .02).astype(np.float32), r, 0), r, 1) < .02).astype(np.float32)
    return _rellena(x, libre), (_rellena(zz, libre) if z_fondo is None else _talla(z_fondo, w, h))


def _pon(fondo, rgb, a, persona=None):
    if a is None:
        return np.clip(fondo + .5, 0, 255).astype(np.uint8)
    p = rgb if persona is None else persona[..., :3]
    a = a[..., None]
    return np.clip(fondo * (1 - a) + p * a + .5, 0, 255).astype(np.uint8)


def desenfoque(rgb, z, alfa=None, fuerza=1.0, foco=None, persona=None, ligero=False, z_fondo=None):
    """El fondo, desenfocado según lo lejos que está de quien habla; la persona (alfa), nítida. `persona`: su recorte RGBA con el color limpio."""
    H, W = rgb.shape[:2]
    a = _alfa(alfa, H, W)
    foco = _foco(z, a) if foco is None else foco
    k = 4 if ligero else 2
    x, zz = _sin_persona(rgb, z, a, k, z_fondo)
    R = fuerza * .020 * max(H, W) / k
    c = np.clip((np.abs(zz - foco) - .05) / .55, 0, 1) if a is None else np.clip(.35 + (np.abs(zz - foco) - .05) / .6, 0, 1)
    c = _suave(c, 3.0)
    lineal = np.square(x / 255)                                        # (en luz de verdad: los puntos claros hacen bolas, no se apagan)
    niveles = [lineal] + [_disco(lineal, R * f) for f in ((.5, 1.0) if ligero else (.25, .55, 1.0))]
    en = [0.0, .5, 1.0] if ligero else [0.0, .25, .55, 1.0]
    y = np.zeros_like(lineal)
    for j, v in enumerate(niveles):
        b = np.interp(c, en, np.eye(len(en))[j]).astype(np.float32)
        y += v * b[..., None]
    y = _talla(np.sqrt(np.clip(y, 0, 1)) * 255, W, H)
    if a is None:                                                      # (lo enfocado, del original: a la mitad de tamaño perdería detalle)
        q = _talla(_sst(.0, .12, c), W, H)[..., None]
        y = rgb * (1 - q) + y * q
    return _pon(y, rgb, a, persona)


def poner_entre(rgb, capa, z, prof, alfa=None, blando=.035, sombra=.35, persona=None):
    """`capa` (RGBA del tamaño del cuadro) a la distancia `prof` (0 lejos … 1 cerca): delante de lo que está más lejos y detrás de lo demás."""
    H, W = rgb.shape[:2]
    a = _alfa(alfa, H, W)
    z = _talla(z, W, H)
    x = rgb.astype(np.float32)
    ca = capa[..., 3].astype(np.float32) / 255
    libre = 1 - _sst(prof - blando, prof + blando, z)
    if a is not None:
        libre = np.maximum(libre, _sst(.0, .5, a))                    # (dentro de la persona manda su recorte, que va encima)
    if sombra:
        k, d = 4, .008 * H
        s = _talla(ca * libre, W // k, H // k)
        s = np.roll(np.roll(_suave(s, d / k), int(d * 1.5 / k), 0), int(d * .6 / k), 1)
        x = x * (1 - sombra * _talla(s, W, H) * _sst(prof + blando, prof - blando - .2, z))[..., None]
    v = (ca * libre)[..., None]
    x = x * (1 - v) + capa[..., :3] * v
    return _pon(x, rgb, a, persona)


def camara25d(rgb, z, dx=0.0, dy=0.0, zoom=1.0, alfa=None, persona=None, fondo=None, foco=None, alcance=None, z_fondo=None):
    """El cuadro visto con la cámara corrida (dx, dy: fracción del ancho; ±0,02 ya se nota) y acercada (`zoom`): lo lejano se mueve al revés que lo
    cercano y la persona casi se queda. `fondo`: el mismo cuadro sin ella si se tiene; si no, lo de al lado extendido. `alcance`: el corrido más
    grande de todo el plano (para agrandar lo justo y que no se vean los bordes; sin él, el de este cuadro)."""
    from PIL import Image
    H, W = rgb.shape[:2]
    a = _alfa(alfa, H, W)
    foco = _foco(z, a) if foco is None else foco
    k = max(1, round(max(H, W) / 480))
    x, zz = _sin_persona(rgb, z, a, k, z_fondo)
    if fondo is None:
        fondo = rgb
        if a is not None:
            q = np.clip(_caja(_caja(a, 4, 0), 4, 1) * 4, 0, 1)[..., None]
            fondo = np.clip(rgb * (1 - q) + _talla(_sin_persona(rgb, z, a, 2)[0], W, H) * q, 0, 255).astype(np.uint8)
    zz = _suave(zz, 13.0)                                              # (muy suave: si no, un poste recto se curva donde cambia la distancia)
    tope = 1 + 2.2 * (max(abs(dx), abs(dy)) if alcance is None else alcance)
    n, m = 36, max(4, int(round(36 * W / H)))                          # (malla: el mapa ya es suave, no hace falta mover cada píxel)
    ys, xs = np.linspace(0, H, n + 1), np.linspace(0, W, m + 1)
    vy, vx = np.meshgrid(ys, xs, indexing='ij')
    d = _talla(zz, m + 1, n + 1) - foco
    ex = tope * (1 + (zoom - 1) * (1 + .8 * d))
    ox = (vx - W / 2) / ex + W / 2 + d * dx * W
    oy = (vy - H / 2) / ex + H / 2 + d * dy * W
    malla = [((int(round(xs[j])), int(round(ys[i])), int(round(xs[j + 1])), int(round(ys[i + 1]))),
              (ox[i, j], oy[i, j], ox[i + 1, j], oy[i + 1, j], ox[i + 1, j + 1], oy[i + 1, j + 1], ox[i, j + 1], oy[i, j + 1]))
             for i in range(n) for j in range(m)]
    f = np.asarray(Image.fromarray(fondo).transform((W, H), Image.MESH, malla, Image.BICUBIC), np.float32)
    if a is None:
        return f.astype(np.uint8)
    p = persona if persona is not None else np.dstack([rgb, (a * 255 + .5).astype(np.uint8)])
    pa = p[..., 3:].astype(np.float32) / 255
    p = np.dstack([(p[..., :3] * pa + .5).astype(np.uint8), p[..., 3]])    # (se mueve multiplicada: el color de fuera no se cuela en el borde)
    e = tope * zoom
    p = np.asarray(Image.fromarray(p).transform((W, H), Image.AFFINE, (1 / e, 0, W / 2 - W / 2 / e, 0, 1 / e, H / 2 - H / 2 / e), Image.BICUBIC), np.float32)
    return np.clip(f * (1 - p[..., 3:] / 255) + p[..., :3] + .5, 0, 255).astype(np.uint8)


def luz(rgb, z, alfa=None, fuerza=1.0, caida=2.6, color=(255, 226, 190), lejos=(96, 120, 190), foco=None, persona=None, z_fondo=None):
    """Una luz donde está la persona que se apaga con la distancia; lo lejano se va al color `lejos`."""
    H, W = rgb.shape[:2]
    a = _alfa(alfa, H, W)
    foco = _foco(z, a) if foco is None else foco
    if a is not None:                                                  # (el mapa del fondo, sin la persona dentro: si no, le queda un halo de luz)
        z = _sin_persona(rgb, z, a, max(1, round(max(H, W) / 480)))[1] if z_fondo is None else z_fondo
    d = np.maximum(0, foco - z) + .35 * np.maximum(0, z - foco)
    g = _talla(_suave(np.exp(-caida * d).astype(np.float32), 2.0), W, H)[..., None]
    x = np.square(rgb.astype(np.float32) / 255)
    cerca, fondo = (np.array(c, np.float32) / 255 for c in (color, lejos))
    y = x * (g * (.55 + .45 * cerca) * 1.12 + (1 - g) * .30 * fondo * 1.3)
    y = np.sqrt(np.clip(x * (1 - fuerza) + y * fuerza, 0, 1)) * 255
    q = rgb if persona is None else persona[..., :3]
    p = q * np.sqrt(np.maximum(0, 1 + fuerza * (.55 + .45 * cerca - 1 + .10)))
    return _pon(y, np.minimum(p, 255), a)
