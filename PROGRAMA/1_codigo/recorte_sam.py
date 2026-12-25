# CineCaptions · By Cinema Productions
# 1_codigo/recorte_sam.py — el recorte de CALIDAD de la persona (SAM 2.1 en el motor de IA): lee el vídeo, se lo pasa y escribe el ProRes.
"""
v6.14. OPCIONAL: el usuario lo elige («Recorte fino», pro_mascara = 'fino'); de fábrica, el recorte de MODNet. Lo pide edicion_pro_persona.
mascara_guardada(…, fino=True) para «Captions detrás de ti», los motions detrás y los planos sobre fondo. Necesita tarjeta NVIDIA o de Apple con
sitio y el motor de IA; el modelo (156 MB) se baja la primera vez que se usa, nunca antes. Si no se puede o algo falla, el de MODNet.

    se_ofrece()                   ¿enseñar la opción? (vale desde la interfaz: no espera; la primera vez mira la tarjeta en otro hilo)
    puede()                       ¿este equipo podría? (sin mirar si el modelo está ni la memoria de ahora)
    disponible(esperar_s)         ¿se puede AHORA? Si falta el modelo (156 MB) lo baja en segundo plano y espera como mucho eso
    recorte(video, t0, t1, destino, …)   -> Path del .mov (ProRes 4444, alfa recto, color sin el del fondo) | None si no sale nadie
    cerrar()                      suelta la tarjeta ya (solo, a los 45 s sin encargos)

El vídeo se lee dos veces: en la primera SAM sigue a cada persona y se junta el fondo limpio; en la segunda sale el borde fino. El trabajo de imagen
está en 2_recursos/motor_qwen/motor_recorte.py. Nunca desde el hilo de la interfaz.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

VERSION = 4                              # súbela si cambia el resultado: entra en la huella de las máscaras guardadas
VALIDADO = True                          # False = la opción no se enseña y se usa MODNet (para probar igualmente, CINECAPTIONS_RECORTE_FINO=1).
                                         # Encendido el 2026-12-25: manos, primer y primerísimo plano, dos personas, nadie, cámara en marcha,
                                         # horizontal con bandas y 4K, con menos del 0,1 % de media de más o de menos
REPO, PESO = 'facebook/sam2.1-hiera-tiny', 150_000_000
LADO = 1920                              # el recorte se calcula a este lado como mucho; en un timeline 4K se lleva a su tamaño
NECESITA_GB = 3.4                        # tarjeta libre (medido: 2,9 GB de pico con lotes de 2; 4,4 GB con 8)
TARJETA_MINIMA_GB = 5.5                  # con menos en total, ni intentarlo: Resolve ya la llena
CUBRE = .85                              # parte de la silueta de MODNet que SAM tiene que cubrir (en el peor de los cuadros mirados, 0,15 menos)
REJILLA = 64                             # la silueta de MODNet viaja así de pequeña
CADA_DETECCION = 12                      # fotogramas entre una búsqueda de personas y la siguiente
SALTO_TOMA = 26.0                        # niveles de luz de media que cambian de golpe en un corte
SIN_SENAL_S = 240                        # el motor callado tanto tiempo: colgado…
ARRANQUE_S = 480                         # …y al arrancar (importar torch y transformers con el equipo saturado: 97 s medidos)
_ESTADO = {'descarga': None, 'fallo': None, 'ofrece': None}
_LOCK, _USO = threading.Lock(), threading.Lock()
_SRV = {'s': None}


def _registro(texto, aviso=False):
    try:
        import registro
        (registro.aviso if aviso else registro.info)(texto, 'edición pro')
    except Exception:
        pass


def script():
    import motor_voz
    return motor_voz._base_recursos() / 'motor_qwen' / 'motor_recorte.py'


def modelo_listo():
    import motor_voz
    return motor_voz.modelo_descargado(REPO, PESO)


def puede():
    if _ESTADO['fallo'] or not (VALIDADO or os.environ.get('CINECAPTIONS_RECORTE_FINO')):
        return False
    try:
        import motor_voz
        return bool(motor_voz.SOPORTADO and script().is_file() and motor_voz.python_motor().exists() and not motor_voz.poniendo_al_dia()
                    and motor_voz.vram_total_gb() >= TARJETA_MINIMA_GB)
    except Exception:
        return False


def se_ofrece():
    if _ESTADO['ofrece'] is None:
        import motor_voz
        if motor_voz._VRAM['gb'] is not None:                 # (la tarjeta ya se miró: no lanza nada)
            _ESTADO['ofrece'] = puede()
            return _ESTADO['ofrece']
        _ESTADO['ofrece'] = False
        threading.Thread(target=lambda: _ESTADO.update(ofrece=puede()), daemon=True, name='recorte-ofrece').start()
    return _ESTADO['ofrece']


def _descargar():
    import motor_voz
    try:
        _registro('Bajando el modelo de recorte de calidad (SAM 2.1, 156 MB); una sola vez.')
        motor_voz._lanzar_script(script(), ['--descargar'], lambda tipo, texto: None, timeout=1800)
        if not modelo_listo():
            raise RuntimeError('la descarga no quedó entera')
        _registro('Modelo de recorte de calidad: listo.')
    except Exception as e:
        _ESTADO['fallo'] = str(e)[:200]                       # (en esta sesión, MODNet; al abrir de nuevo se retoma donde quedó)
        _registro(f'No se pudo bajar el modelo de recorte de calidad ({type(e).__name__}: {str(e)[:160]}); sigo con el normal.', aviso=True)


def preparar():
    """Baja el modelo en segundo plano si falta y el equipo puede. No espera."""
    if modelo_listo() or not puede():
        return
    with _LOCK:
        h = _ESTADO['descarga']
        if h is None or not h.is_alive():
            _ESTADO['descarga'] = h = threading.Thread(target=_descargar, daemon=True, name='recorte-modelo')
            h.start()


def _hay_sitio():
    """¿Cabe en lo que queda libre de la tarjeta? Si no, y es por nuestras propias IA (la voz, la de texto), se descargan."""
    import motor_voz
    s = _SRV['s']
    if s is not None and s.vivo():
        return True
    libre = motor_voz.vram_libre_gb()
    if libre is None or libre >= NECESITA_GB:
        return True
    motor_voz.liberar()
    try:
        import ia_texto
        ia_texto.liberar()
    except Exception:
        pass
    motor_voz._LIBRE['t'] = 0.0
    libre = motor_voz.vram_libre_gb()
    return libre is None or libre >= NECESITA_GB


def disponible(esperar_s=0.0):
    if not puede():
        return False
    if not modelo_listo():
        preparar()
        h = _ESTADO['descarga']
        if h is not None and esperar_s > 0:
            h.join(esperar_s)
        if not modelo_listo():
            return False
    return _hay_sitio()


class _Motor:
    def __init__(self):
        import motor_voz
        entorno = dict(os.environ)
        entorno.update(PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1', CINECAPTIONS_PADRE=str(os.getpid()), HF_HUB_OFFLINE='1')
        entorno.pop('PYTHONPATH', None)
        motor_voz._sin_dyld(entorno).pop('PYTHONHOME', None)
        # (prioridad normal, como el motor de MODNet: por debajo, con el equipo lleno, tardaba más de 5 min solo en arrancar)
        self.p = subprocess.Popen([str(motor_voz.python_motor()), '-s', '-u', str(script()), '--servidor'], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=entorno, creationflags=motor_voz.SIN_VENTANA,
                                  cwd=str(motor_voz.carpeta()))
        self.errores, self.senal, self.trabajando = [], time.time() + ARRANQUE_S - SIN_SENAL_S, True
        threading.Thread(target=self._errores, daemon=True, name='recorte-err').start()
        threading.Thread(target=self._vigila, daemon=True, name='recorte-vigila').start()
        self.info = self.lee()[0]

    def _errores(self):
        for linea in iter(self.p.stderr.readline, b''):
            self.errores.append(linea.decode('utf-8', 'replace').rstrip())
            del self.errores[:-40]

    def _vigila(self):
        while self.vivo():
            time.sleep(2)
            if self.trabajando and time.time() - self.senal > SIN_SENAL_S:
                self.errores.append('sin responder')
                self.p.kill()

    def vivo(self):
        return self.p.poll() is None

    def manda(self, orden, datos=None):
        self.p.stdin.write((json.dumps(orden) + '\n').encode())
        if datos is not None:
            self.p.stdin.write(np.ascontiguousarray(datos).data)
        self.p.stdin.flush()
        self.senal = time.time()

    def lee(self, forma=None):
        """(respuesta, imagen o None)"""
        linea = self.p.stdout.readline()
        self.senal = time.time()
        d = json.loads(linea) if linea else {'error': 'se cerró: ' + ' · '.join(self.errores[-3:])[-300:]}
        if d.get('error'):
            raise RuntimeError('motor de recorte: ' + d['error'])
        if 'n' not in d or forma is None:
            return d, None
        b = bytearray(int(np.prod(forma)))
        v, n = memoryview(b), 0
        while n < len(b):
            k = self.p.stdout.readinto(v[n:])
            if not k:
                raise RuntimeError('motor de recorte: se cerró a mitad')
            n += k
        return d, np.frombuffer(b, np.uint8).reshape(forma)

    def cerrar(self):
        self.trabajando = False
        try:
            self.manda({'op': 'salir'})
            self.p.wait(timeout=6)
        except Exception:
            try:
                self.p.kill()
            except Exception:
                pass
        for f in (self.p.stdin, self.p.stdout):
            try:
                f.close()
            except Exception:
                pass


def _motor():
    s = _SRV['s']
    if s is None or not s.vivo():
        _SRV['s'] = None
        _SRV['s'] = s = _Motor()
    s.trabajando, s.senal = True, time.time()
    return s


def cerrar():
    s, _SRV['s'] = _SRV['s'], None
    if s is not None:
        s.cerrar()


def _medida(w, h, tope):
    k = min(1.0, tope / float(max(w, h)))
    return max(2, int(round(w * k / 2)) * 2), max(2, int(round(h * k / 2)) * 2)


def _leer(video, t0, t1, tope, lado_max):
    """(fps, medida de trabajo, medida de salida, generador de (cuadro de trabajo, cuadro de salida)). Los cuadros, derechos (rotacion_video)."""
    import av
    import rotacion_video as RV
    from PIL import Image
    with av.open(str(video)) as c:
        vs = c.streams.video[0]
        fps, k = vs.average_rate or 30, RV.giro(str(video))
        W, H = RV.medidas(vs.codec_context.width, vs.codec_context.height, k)
    chico, grande = _medida(W, H, min(tope, lado_max)), _medida(W, H, lado_max)

    def cuadros():
        with av.open(str(video)) as c:
            vs = c.streams.video[0]
            vs.codec_context.thread_type = 'AUTO'
            tb = float(vs.time_base)
            c.seek(max(0, int((t0 - .5) / tb)), stream=vs, backward=True, any_frame=False)
            for f in RV.fotogramas(c, vs):
                ts = float(f.pts * tb) if f.pts is not None else 0.0
                if ts < t0 - .5 / float(fps):
                    continue
                if ts >= t1:
                    break
                rgb = RV.derecho_nd(f.to_ndarray(format='rgb24', **RV.sin_matriz(f)), k)
                de = lambda m: rgb if (rgb.shape[1], rgb.shape[0]) == m else np.asarray(Image.fromarray(rgb).resize(m, Image.BILINEAR))  # noqa: E731
                x = de(chico)
                yield x, (x if grande == chico else de(grande))
    return fps, chico, grande, cuadros


def _personas(rgb):
    """{'cuerpos', 'caras', 'puntos', 'forma'} en fracciones; None si no hay detector. Una cara sin cuerpo (primer plano) da también su caja.
    `puntos`: por cada cuerpo, dónde SEGURO es la persona (su cara y lo de más adentro de la silueta de MODNet). Solo con la caja, SAM puede
    entender «la ropa»: en un primer plano dejó fuera la cabeza y las manos. `forma`: esa silueta en pequeño, para comprobar lo que sigue SAM."""
    import edicion_pro_persona as P
    cu, ca = P.cuerpos(rgb), P.caras(rgb)
    if cu is None and ca is None:
        return None
    ca = [[float(v) for v in c[:4]] for c in ca or []]
    cu = [[float(v) for v in c[:4]] for c in cu or []]
    for x0, y0, x1, y1 in ca:
        cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
        if h >= .06 and not any(a <= cx <= c and b <= cy <= d for a, b, c, d in cu):
            cu.append([max(0, cx - 1.6 * w), max(0, y0 - .5 * h), min(1, cx + 1.6 * w), min(1, y1 + 4 * h)])
    if not cu:
        return {'cuerpos': [], 'caras': ca}
    a = P.mate(rgb, P.ALTO_MODELO)
    a = P._limpiar_islas(a, a > .5) > .5
    puntos = [_puntos(a, c, ca) for c in cu]
    for c in cu:                                             # (el detector corta a veces la frente o una mano: la caja, que quepa la cara entera…)
        for x0, y0, x1, y1 in ca:
            if c[0] <= (x0 + x1) / 2 <= c[2] and c[1] <= (y0 + y1) / 2 <= c[3]:
                c[:2] = min(c[0], x0 - .2 * (x1 - x0)), min(c[1], y0 - .45 * (y1 - y0))
                c[2:] = max(c[2], x1 + .2 * (x1 - x0)), c[3]
    if len(cu) == 1 and a.any():                             # (…y, si no hay nadie más, la silueta entera)
        h, w = a.shape
        ys, xs = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]
        b = cu[0]
        cu = [[min(b[0], xs[0] / w), min(b[1], ys[0] / h), max(b[2], (xs[-1] + 1) / w), max(b[3], (ys[-1] + 1) / h)]]
    cu = [[float(min(1, max(0, v))) for v in c] for c in cu]
    return {'cuerpos': cu, 'caras': ca, 'puntos': puntos, 'forma': _pequena(a).tobytes().hex()}


def _pequena(m):
    """La silueta en REJILLA × REJILLA (lo que está lleno a más de la mitad), en bits."""
    from PIL import Image
    x = np.asarray(Image.fromarray(m.astype(np.float32)).resize((REJILLA, REJILLA), Image.BOX))
    return np.packbits(x > .5)


def _puntos(m, caja, caras, n=6):
    """Las caras que caen en la caja y hasta n puntos repartidos por lo de más adentro de la silueta."""
    import edicion_pro_persona as P
    x0, y0, x1, y1 = caja
    q = [((a + c) / 2, (b + d) / 2) for a, b, c, d in caras if x0 <= (a + c) / 2 <= x1 and y0 <= (b + d) / 2 <= y1][:2]
    k = max(1, m.shape[0] // 128)
    g = m[::k, ::k].copy()
    h, w = g.shape
    g[:int(y0 * h)] = g[int(np.ceil(y1 * h)):] = False
    g[:, :int(x0 * w)] = g[:, int(np.ceil(x1 * w)):] = False
    hondo = np.zeros(g.shape)
    while g.any() and hondo.max() < 12:
        hondo += g
        g = ~P._dilatar(~g)
    ys, xs = np.nonzero(hondo >= max(2, .4 * hondo.max()))
    if not len(ys):
        return q
    lejos = np.min([np.hypot(ys - y * h, xs - x * w) for x, y in q], 0) if q else np.full(len(ys), 1e3)
    for _ in range(n):
        j = int(np.argmax(np.minimum(lejos, 40) * hondo[ys, xs]))
        if lejos[j] < 6:
            break
        q.append(((xs[j] + .5) / w, (ys[j] + .5) / h))
        lejos = np.minimum(lejos, np.hypot(ys - ys[j], xs - xs[j]))
    return q


def _primera_vuelta(m, cuadros, avance):
    luz, antes, sin_nadie, n = None, 4.0, True, 0
    for n, (x, _g) in enumerate(cuadros(), 1):
        chica = x[::max(1, x.shape[0] // 64), ::max(1, x.shape[1] // 64), 1].astype(np.float32)
        dif = float(np.abs(chica - luz).mean()) if luz is not None else 0.0
        corte = luz is not None and dif > SALTO_TOMA and dif > 4 * antes
        luz, antes = chica, (antes if corte else .8 * antes + .2 * max(1.0, dif))
        sin_nadie = sin_nadie or corte
        ve = {}
        if n == 1 or corte or n % (4 if sin_nadie else CADA_DETECCION) == 1:
            ve = _personas(x)
            if ve is None:
                raise RuntimeError('sin detector de personas')
            sin_nadie = not ve['cuerpos'] and sin_nadie
        m.manda({'op': 'mira', 'corte': corte, **ve}, x)
        avance(n)
    m.manda({'op': 'fin_mira'})
    return n, m.lee()[0]


def _a_grande(rgba, x, g):
    """El recorte llevado al tamaño de un timeline 4K: el alfa ampliado y, sobre el cuadro grande, solo lo que cambió el color del borde."""
    from PIL import Image
    if g is x:
        return rgba
    h, w = g.shape[:2]
    alfa = np.asarray(Image.fromarray(rgba[..., 3]).resize((w, h), Image.BICUBIC))
    dif = rgba[..., :3].astype(np.int16) - x
    dif = np.clip(dif * (rgba[..., 3:] > 0), -127, 127) + 128
    dif = np.asarray(Image.fromarray(dif.astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.int16) - 128
    return np.dstack([np.clip(g + dif, 0, 255).astype(np.uint8) * (alfa > 0)[..., None], alfa])


class _Calidad:
    """Lo mismo que anota el recorte de MODNet (edicion_pro_persona.calidad_mascara): por bandas, lo que cambia con la imagen quieta."""

    def __init__(self, bandas):
        self.d, self.antes, self.b = {'bandas': bandas, 'cambio': [], 'area': [], 'pixeles': 0, 'via': 'sam'}, None, bandas

    def suma(self, rgba, x):
        from PIL import Image, ImageFilter
        k = max(1, rgba.shape[0] // 960)
        a = rgba[::k, ::k, 3].astype(np.int16)
        luz = np.asarray(Image.fromarray(x[::k, ::k, 1]).filter(ImageFilter.GaussianBlur(1.5)), np.int16)
        cambio = np.zeros(a.shape[0], int)
        if self.antes is not None:
            cambio = ((np.abs(a - self.antes[0]) > 76) & (np.abs(luz - self.antes[1]) < 4)).sum(1)
        bordes = np.linspace(0, a.shape[0], self.b + 1).astype(int)[:-1]
        self.d['cambio'].append([int(v) for v in np.add.reduceat(cambio, bordes)])
        self.d['area'].append([int(v) for v in np.add.reduceat((a > 127).sum(1), bordes)])
        self.d['pixeles'], self.antes = int(a.size), (a, luz)


def recorte(video, t0, t1, destino, al_progreso=None, lado_max=1920, corte=1.0):
    """La persona recortada de t0 a t1 (segundos del ARCHIVO). None si no sale nadie. Lanza si algo falla (quien llama sigue con MODNet)."""
    with _USO:                                               # (un encargo a la vez: la tarjeta es una)
        try:
            return _recorte(video, t0, t1, Path(destino), al_progreso, int(lado_max or 1920), float(corte))
        except BaseException:
            cerrar()                                         # (a mitad de un encargo el motor no sirve para el siguiente)
            raise
        finally:
            if _SRV['s'] is not None:
                _SRV['s'].trabajando = False


def _recorte(video, t0, t1, destino, al_progreso, lado_max, corte):
    import av
    import edicion_pro_persona as P
    fps, chico, grande, cuadros = _leer(video, t0, t1, LADO, lado_max)
    total, inicio = max(1, int((t1 - t0) * float(fps))), time.time()
    avance = lambda f: al_progreso(min(1.0, f)) if al_progreso else None      # noqa: E731
    m = _motor()
    m.manda({'op': 'abre', 'w': chico[0], 'h': chico[1]})
    m.lee()
    n, info = _primera_vuelta(m, cuadros, lambda k: k % 10 or avance(.45 * k / total))
    if not n or not info.get('personas'):
        m.manda({'op': 'fin_saca'})
        m.lee()
        return None
    if info.get('cubre') is not None and (info['cubre'][0] < CUBRE or info['cubre'][1] < CUBRE - .15):
        raise RuntimeError(f'SAM no sigue a la persona entera (cubre {info["cubre"][0]:.0%}, {info["cubre"][1]:.0%} en el peor cuadro)')
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix('.tmp.mov')
    vistos, salida, fallo = queue.Queue(maxsize=24), queue.Queue(maxsize=4), []

    def pone(cola, v):
        while not fallo:
            try:
                return cola.put(v, timeout=1)
            except queue.Full:
                pass

    def manda():
        try:
            for x, g in cuadros():
                if fallo:
                    return
                pone(vistos, (x, g))
                m.manda({'op': 'saca'}, x)
            m.manda({'op': 'fin_saca'})
        except Exception as e:
            fallo.append(e)

    def codifica():
        try:
            with av.open(str(tmp), 'w') as o:
                s = o.add_stream('prores_ks', rate=fps)
                s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = *grande, 'yuva444p10le'
                s.codec_context.options = {'profile': '4', 'vendor': 'apl0', 'qscale': '4'}
                while True:
                    try:
                        im = salida.get(timeout=1)
                    except queue.Empty:
                        if fallo:
                            return
                        continue
                    if im is None:
                        break
                    for pk in s.encode(av.VideoFrame.from_ndarray(im, format='rgba')):
                        o.mux(pk)
                for pk in s.encode():
                    o.mux(pk)
        except Exception as e:
            fallo.append(e)
    hilos = [threading.Thread(target=f, daemon=True, name=f'recorte-{f.__name__}') for f in (manda, codifica)]
    for h in hilos:
        h.start()
    calidad, hechos = _Calidad(P.BANDAS_CALIDAD), 0
    try:
        while True:
            d, im = m.lee((chico[1], chico[0], 4))
            if im is None:
                break
            x, g = vistos.get(timeout=60)
            calidad.suma(im, x)
            im = _a_grande(im, x, g)
            if corte < .999:
                im = im.copy()
                im[int(round(max(0.0, corte) * grande[1])):] = 0
            pone(salida, im)
            hechos += 1
            if hechos % 10 == 0:
                avance(.45 + .55 * hechos / total)
            if fallo:
                break
    except BaseException as e:
        fallo.append(e)
    pone(salida, None)
    for h in hilos:
        h.join(120)
    if fallo or hechos != n:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise fallo[0] if fallo else RuntimeError(f'recorte: {hechos} de {n} fotogramas')
    os.replace(tmp, destino)
    try:
        P._ruta_calidad(destino).write_text(json.dumps(calidad.d), encoding='utf-8')
    except OSError:
        pass
    avance(1.0)
    _registro(f'Recorte de la persona (SAM 2.1): {n} fotogramas en {time.time() - inicio:.0f} s, {d.get("vram", 0)} GB de tarjeta.')
    return destino
