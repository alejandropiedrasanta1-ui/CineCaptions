# CineCaptions · By Cinema Productions
# 1_codigo/voz_limpia.py — v6.14: la voz del video sin el ruido de fondo (aire, calle, lluvia, viento), en este equipo y sin internet.
"""
DeepFilterNet3 (MIT, 8,5 MB, en el procesador: motor_compat.voz_limpia → 2_recursos/motor_compat/ia_extra.py) separa la voz del ruido. Aquí se decide si hace falta y
cuánto, se mezcla con el original para que no suene metálica y se guarda como WAV de 48 kHz con las MISMAS muestras que el audio del video (sin desfase).

    modo()                       'auto' | 'si' | 'no': la opción `pro_voz_limpia` (de fábrica 'no'; «Todo por ti» pone 'auto'), y detrás '+bajar' o '+quitar' si se
                                 pidió algo con la canción que trae el video (`pro_musica_video`; de fábrica 'no')
    preparar(video, modo)        {'archivo': WAV | None, 'mide': {…}, 'tope_db', 'porque'}      (con caché: la misma voz no se limpia dos veces)
    para_mp4(video, audio)       el audio (2, n) del MP4, limpio si toca; si no, el mismo
    evento(video, segmentos)     el evento 'voz_ai' de Resolve (pista «AI VOICE»; A1 se apaga solo si la copia quedó bien puesta), o None
    archivo(video, segmentos)    el WAV para Premiere (con las pausas quitadas, cortado igual), o None

AUTO limpia solo con ruido DE VERDAD: la voz a menos de HACE_FALTA_DB del fondo que suena en los huecos (medido, con Silero diciendo dónde no habla nadie). Nunca toca
un video con música (lo que se quitaría suena a música: YAMNet), ni uno sin voz, ni uno donde no hay un hueco en el que medir (un bar lleno: ahí no mejora). Las risas y
los aplausos se quedan como están. La transcripción oye SIEMPRE el original: con la voz limpia Whisper falla más (medido: peor en 9 de 12 casos, de 0 a −6 dB). LA CANCIÓN del video se baja
(MUSICA_DB) o se quita con la misma red: separa la voz de la música mejor que Spleeter (medido: 10 de 12 mezclas) y no pesa nada más. Si alguien canta, su voz se queda.
Nada aquí lanza: ante un fallo, suena el original.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import wave
from pathlib import Path

import numpy as np

VERSION = 2
SR = 48000
CARPETA = Path.home() / 'DaVinciSubtitles' / 'voz_limpia'
MODOS = ('auto', 'si', 'no')
MUSICA_DB = {'bajar': 12.0, 'quitar': 45.0}
HAY_MUSICA = 0.25                    # en qué parte de lo que se quitaría oye música YAMNet
HACE_FALTA_DB = 25.0                 # voz − fondo en los huecos: por encima ya suena limpio (medido: a 30 dB limpiar quita más voz que ruido)
QUEDA_DB = 32.0                      # a cuánto debe quedar el fondo: solo se baja lo que falta…
TOPE_DB = (8.0, 24.0)                # …entre esto y esto: el resto de ruido natural tapa lo metálico (medido: a 22 dB lo mejor es bajar 10; a 5 dB, 24)
BLOQUE_S, CONTEXTO_S = 240, 4        # los videos largos, por partes (la memoria no crece con la duración)
MAX_AUTO_S = 45 * 60
P_VOZ, P_CALLADO = 0.6, 0.35         # Silero: seguro que habla / seguro que no
_CERROJO = threading.Lock()          # (quien llega mientras se limpia espera y la encuentra hecha)


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Voz limpia · {que}')
    except Exception:
        pass


def _decir(texto):
    try:
        import registro
        registro.info('Voz limpia: ' + texto, 'sonido')
    except Exception:
        pass


def modo():
    try:
        import ajustes_ui
        p = ajustes_ui.leer_prefs()
        m, cancion = str(p.get('pro_voz_limpia') or 'no'), str(p.get('pro_musica_video') or 'no')
    except Exception:
        m, cancion = 'no', 'no'
    return (m if m in MODOS else 'no') + (f'+{cancion}' if cancion in MUSICA_DB else '')


def modelo():
    """La carpeta de DeepFilterNet3, o None si no viaja con este programa."""
    try:
        from sfx_rules import base_recursos
        r = Path(base_recursos()) / 'edicion_pro' / 'modelos' / 'deepfilternet3'
    except Exception:
        return None
    return r if (r / 'deepfilter.onnx').is_file() and (r / 'deepfilter-auxiliary.bin').is_file() else None


def _huella(video, *mas):
    st = os.stat(str(video))
    base = f'{os.path.normcase(os.path.abspath(str(video)))}|{st.st_size}|{st.st_mtime_ns}|v{VERSION}|{mas}'
    return hashlib.sha1(base.encode('utf-8')).hexdigest()[:24]


# ---------------------------------------------------------------------------------------------------------------------------- medir
def _bandas(x):
    """La potencia entre 100 y 8000 Hz (lo que el oído nota) cada 20 ms."""
    n = 960
    m = len(x) // n
    f = np.fft.rfftfreq(n, 1.0 / SR)
    sel, w, fuera = (f >= 100) & (f <= 8000), np.hanning(n), []
    for a in range(0, m, 3000):
        e = np.fft.rfft(x[a * n:min(m, a + 3000) * n].reshape(-1, n) * w, axis=1)[:, sel]
        fuera.append((e.real ** 2 + e.imag ** 2).sum(axis=1))
    return np.concatenate(fuera) / (n * n * 0.1875) if fuera else np.zeros(0)


def _db(a, b):
    return round(float(10.0 * np.log10(max(a, 1e-12) / max(b, 1e-12))), 1)


def medir(x, limpia, voz, paso, sonidos=None):
    """Lo que dicen los números: {'voz': parte del video con voz, 'antes'/'despues': voz − fondo en dB (None = sin huecos donde medirlo), 'musica', 'publico'}.
    x, limpia: mono a 48 kHz · voz: la probabilidad de Silero cada `paso` s · sonidos: YAMNet sobre lo que se quitaría."""
    a, b = _bandas(x), _bandas(limpia)
    p = np.interp((np.arange(len(a)) + 0.5) * 0.02, (np.arange(len(voz)) + 0.5) * paso, np.asarray(voz, np.float64)) if len(voz) else np.zeros(len(a))
    cerca = np.convolve(p > P_CALLADO, np.ones(11), 'same')[:len(p)] > 0 if len(p) else p > 1            # (100 ms a cada lado de la voz no cuentan como hueco)
    habla, hueco = p > P_VOZ, ~cerca & (a > 1e-11)                                          # (el silencio digital no es un fondo)
    r = {'voz': round(float(habla.mean()), 3) if len(p) else 0.0, 'antes': None, 'despues': None, 'musica': 0.0, 'gente': 0.0, 'publico': []}
    if habla.sum() >= 10 and hueco.sum() >= 15:
        nivel = float(np.mean(b[habla]))
        r['antes'], r['despues'] = _db(nivel, float(np.mean(a[hueco]))), _db(nivel, float(np.mean(b[hueco])))
    if sonidos and sonidos.get('musica'):
        r['musica'] = round(float(np.mean([m >= 0.25 or c >= 0.25 for m, c in zip(sonidos['musica'], sonidos.get('canto') or sonidos['musica'])])), 2)
        r['gente'] = round(float(np.mean([v >= 0.25 for v in sonidos.get('voz') or [0.0]])), 2)
        alto = [max(sonidos[g][k] for g in ('risa', 'aplauso', 'publico')) >= 0.25 for k in range(len(sonidos['musica']))] + [False]
        r['publico'] = [round(k * 0.48, 2) for k in range(len(alto) - 1) if alto[k] and (alto[k - 1] or alto[k + 1])]      # (una nota suelta es un error suyo)
    return r


def decidir(mide, como='auto'):
    """(cuántos dB bajar el fondo | 0 = dejarlo como está, por qué)."""
    como, _mas, cancion = como.partition('+')
    if cancion in MUSICA_DB and mide.get('musica', 0.0) >= HAY_MUSICA:
        return MUSICA_DB[cancion], 'la canción, más baja' if cancion == 'bajar' else 'sin la canción'
    if como == 'no':
        return 0.0, 'apagado'
    antes = mide.get('antes')
    if como != 'si':
        if mide.get('voz', 0.0) < 0.12:
            return 0.0, 'casi nadie habla'
        if mide.get('musica', 0.0) >= HAY_MUSICA:
            return 0.0, 'lleva música'
        if mide.get('gente', 0.0) >= 0.75:                                       # (lo que se quitaría son personas: risas de niños, un bar, alguien más que habla)
            return 0.0, 'lo que suena de fondo es gente'
        if antes is None:
            return 0.0, 'no hay un hueco donde medir el fondo'
        if antes >= HACE_FALTA_DB:
            return 0.0, f'ya suena limpio (el fondo está {antes:.0f} dB por debajo)'
        if mide.get('despues') is not None and mide['despues'] - antes < 6.0:
            return 0.0, 'limpiar no cambia casi nada'
    tope = min(TOPE_DB[1], max(TOPE_DB[0], QUEDA_DB - (antes if antes is not None else QUEDA_DB - 14.0)))
    return round(tope, 1), f'el fondo estaba a {antes:.0f} dB de la voz' if antes is not None else 'pedido'


def mezclar(x, limpia, tope_db, publico=()):
    """La voz limpia con el fondo `tope_db` más bajo (no a cero) y las risas y los aplausos como sonaban."""
    y = limpia + (x - limpia) * np.float32(10.0 ** (-float(tope_db) / 20.0))
    if len(publico):
        t = np.arange(x.shape[-1] // 480 + 2) * 0.01
        cubre = np.zeros(len(t))
        for k in publico:                                                    # (cada nota de YAMNet cubre 0,96 s; 80 ms de entrada y de salida)
            cubre = np.maximum(cubre, np.interp(t, [k - 0.08, k, k + 0.96, k + 1.04], [0.0, 1.0, 1.0, 0.0]))
        y += (x - y) * np.interp(np.arange(x.shape[-1]) / float(SR), t, cubre).astype(np.float32)
    return y.astype(np.float32)


# ---------------------------------------------------------------------------------------------------------------------------- limpiar
def _a_16k(x):
    """(n,) a 48 kHz → 16 kHz (media de un paso bajo corto: para oír dónde hay voz sobra)."""
    k = np.arange(-24, 25)
    h = np.sinc(k / 3.0 * 0.92) * np.hamming(len(k))
    return np.convolve(x, (h / h.sum()).astype(np.float32), 'same')[::3].astype(np.float32)


def _normal(x):
    return np.clip(x * (0.1 / max(1e-6, float(np.sqrt(np.mean(x ** 2))))), -1.0, 1.0).astype(np.float32)


def quitar_ruido(x, al_avance=None):
    """(canales, n) a 48 kHz → lo mismo sin ruido (la red entera, sin mezclar). Un video largo va por bloques con contexto, fundidos 20 ms."""
    import motor_compat
    ruta, n = modelo(), x.shape[1]
    bloque, ctx, f = BLOQUE_S * SR, CONTEXTO_S * SR, 960
    fuera = np.zeros_like(x)
    for a in range(0, n, bloque):
        b = min(n, a + bloque)
        a0, b0 = max(0, a - ctx), min(n, b + ctx)
        y = motor_compat.voz_limpia(x[:, a0:b0], ruta, progreso=(lambda v, a=a, b=b: al_avance((a + v * (b - a)) / n)) if al_avance else None)
        fuera[:, a:b] = y[:, a - a0:b - a0]
        if a:                                                                  # (la junta: 20 ms de uno a otro)
            r = np.linspace(0.0, 1.0, f, dtype=np.float32)
            fuera[:, a:a + f] = cola[:, :f] * (1.0 - r) + fuera[:, a:a + f] * r
        cola = y[:, b - a0:b - a0 + f] if b < n else None
    return fuera


def _a_wav(ruta, x):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + f'.{os.getpid()}.parcial')
    with wave.open(str(temporal), 'wb') as f:
        f.setnchannels(x.shape[0])
        f.setsampwidth(2)
        f.setframerate(SR)
        for a in range(0, x.shape[1], SR * 20):
            f.writeframes((np.clip(x[:, a:a + SR * 20], -1.0, 1.0).T * 32767.0).round().astype('<i2').tobytes())
    os.replace(temporal, ruta)


def leer_wav(ruta):
    with wave.open(str(ruta), 'rb') as f:
        d = np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, f.getnchannels())
    return (d.T / np.float32(32767.0)).astype(np.float32)


def preparar(video, como=None, audio=None, al_estado=None, al_avance=None):
    """Mide y, si toca, limpia: {'archivo': WAV | None, 'mide', 'tope_db', 'porque'}. `audio`: el (2, n) ya leído, si se tiene."""
    como = como or modo()
    nada = {'archivo': None, 'mide': {}, 'tope_db': 0.0, 'porque': 'apagado'}
    if como == 'no' or modelo() is None:
        return nada if como == 'no' else dict(nada, porque='falta el modelo')
    _CERROJO.acquire()
    try:
        clave = _huella(video, como)
        wav, ficha = CARPETA / f'{clave}.wav', CARPETA / f'{clave}.json'
        if ficha.is_file():
            d = json.loads(ficha.read_text(encoding='utf-8'))
            if not d.get('tope_db') or wav.is_file():
                os.utime(ficha)
                return dict(d, archivo=wav if d.get('tope_db') else None)
        if al_estado:
            al_estado('Escuchando si la voz tiene ruido…')
        d = _hacer(video, como, audio, wav, al_avance)
        import archivos_seguros
        archivos_seguros.escribir_json(ficha, {k: v for k, v in d.items() if k != 'archivo'})
        _decir(f"{'el fondo, ' + str(d['tope_db']) + ' dB más bajo' if d['tope_db'] else 'se queda como está'} ({d['porque']})")
        return d
    except Exception:
        _registrar('limpiar')
        return dict(nada, porque='falló')
    finally:
        _CERROJO.release()


def _hacer(video, como, audio, wav, al_avance):
    import render_sin_resolve
    import voz_activa
    x = audio if audio is not None else render_sin_resolve._leer_audio(video)
    if x is None or x.shape[1] < SR // 2:
        return {'archivo': None, 'mide': {}, 'tope_db': 0.0, 'porque': 'no tiene audio'}
    solo = como.partition('+')[0] if '+' not in como else ''                   # (con algo que hacer con la canción hay que escuchar siempre)
    if solo == 'auto' and x.shape[1] > MAX_AUTO_S * SR:
        return {'archivo': None, 'mide': {}, 'tope_db': 0.0, 'porque': 'es muy largo'}
    if x.shape[0] == 2 and np.array_equal(x[0], x[1]):                        # (casi todos los celulares: las dos orejas iguales, la mitad de trabajo)
        x = x[:1]
    medio = x.mean(axis=0)
    voz, paso = voz_activa.probabilidad(video, muestras=_a_16k(medio))
    mide = {'voz': round(float(np.mean(np.asarray(voz) > P_VOZ)), 3) if len(voz) else 0.0}
    if solo == 'auto' and mide['voz'] < 0.12:
        return {'archivo': None, 'mide': mide, 'tope_db': 0.0, 'porque': 'casi nadie habla'}
    previa = medir(medio, medio, voz, paso)                                    # (lo barato primero: con la voz ya lejos del fondo no se arranca la red)
    if solo == 'auto' and previa['antes'] is not None and previa['antes'] >= HACE_FALTA_DB + 3.0:
        return {'archivo': None, 'mide': previa, 'tope_db': 0.0, 'porque': decidir(previa)[1]}
    limpia = quitar_ruido(x, al_avance)
    sonidos = None
    try:
        import edicion_pro_persona as PE
        import motor_compat
        yam = PE.ruta_modelo_detector('yamnet.fp16.onnx')
        sonidos = motor_compat.sonidos(_a_16k(_normal(medio - limpia.mean(axis=0))), yam) if yam is not None else None
    except Exception:
        _registrar('qué se quitaría')
    mide = medir(medio, limpia.mean(axis=0), voz, paso, sonidos)
    if sonidos is None and como != 'si':                                      # (sin poder saber si es música, no se toca)
        return {'archivo': None, 'mide': mide, 'tope_db': 0.0, 'porque': 'no se sabe si lleva música'}
    tope, porque = decidir(mide, como)
    if not tope:
        return {'archivo': None, 'mide': mide, 'tope_db': 0.0, 'porque': porque}
    y = mezclar(x, limpia, tope, mide['publico'] if porque.startswith('el fondo') else ())
    _a_wav(wav, y)
    return {'archivo': wav, 'mide': mide, 'tope_db': tope, 'porque': porque}


# ------------------------------------------------------------------------------------------------------------------------- quién la usa
def para_mp4(video, audio, como=None, al_estado=None):
    """El audio del MP4 (2, n): limpio si toca; si no, el mismo arreglo que llegó."""
    como = como or modo()
    if como == 'no' or audio is None:
        return audio
    d = preparar(video, como, audio=audio, al_estado=al_estado)
    try:
        if d['archivo'] is None:
            return audio
        y = leer_wav(d['archivo'])
        if y.shape[1] != audio.shape[1]:
            return audio
        return np.repeat(y, 2, axis=0) if y.shape[0] == 1 else y
    except Exception:
        _registrar('el MP4')
        return audio


def archivo(video, segmentos=None, como=None, al_estado=None):
    """El WAV limpio para un editor (con las pausas quitadas, cortado por los mismos sitios), o None si la voz se queda como está."""
    d = preparar(video, como, al_estado=al_estado)
    if d['archivo'] is None or not segmentos:
        return d['archivo']
    try:
        ruta = d['archivo'].with_name(f"{d['archivo'].stem}_{hashlib.sha1(str(segmentos).encode()).hexdigest()[:8]}.wav")
        if not ruta.is_file():
            y, f = leer_wav(d['archivo']), 96                                  # (2 ms en cada junta: sin clic)
            trozos = []
            for a, b in segmentos:
                t = y[:, int(round(a * SR)):int(round(b * SR))].copy()
                falta = int(round(b * SR)) - int(round(a * SR)) - t.shape[1]
                t = np.pad(t, ((0, 0), (0, max(0, falta))))
                if t.shape[1] > 2 * f:
                    r = np.linspace(0.0, 1.0, f, dtype=np.float32)
                    t[:, :f] *= r
                    t[:, -f:] *= r[::-1]
                trozos.append(t)
            _a_wav(ruta, np.concatenate(trozos, axis=1))
        return ruta
    except Exception:
        _registrar('cortarla con las pausas')
        return None


def evento(video, segmentos=None, como=None, al_estado=None):
    """El evento 'voz_ai' (efectos_visuales → colocar_efectos: pista «AI VOICE», y A1 apagada solo cuando se comprueba que la copia quedó puesta), o None."""
    ruta = archivo(video, segmentos, como, al_estado)
    if ruta is None:
        return None
    with wave.open(str(ruta), 'rb') as f:
        canales, dur = f.getnchannels(), f.getnframes() / float(f.getframerate())
    return {'tipo': 'voz_ai', 'ini': 0.0, 'archivo': str(ruta), 'dur': round(dur, 3), 'asset': 'AI VOICE', 'canales': canales, 'backend': 'voz sin ruido'}


def al_plan(plan, video, recorte=None, al_estado=None):
    """El plan de Efectos con la voz limpia (GO en Resolve, Free y Studio). El mismo plan si no toca o si el AI Sound Director ya puso la suya."""
    try:
        if modo() == 'no' or any(e.get('tipo') == 'voz_ai' for e in (plan or {}).get('eventos') or []):
            return plan
        ev = evento(video, (recorte or {}).get('segmentos'), al_estado=al_estado)
        if ev is None:
            return plan
        import director_sonido
        ev['propias'] = director_sonido._pistas_propias()                       # (si el usuario tiene más audio en su timeline, colocar_efectos no apaga A1)
        plan = dict(plan) if plan else dict(director_sonido.plan_de_limpieza(video), duracion=ev['dur'])
        plan['eventos'] = list(plan.get('eventos') or []) + [ev]
        return plan
    except Exception:
        _registrar('el plan de Resolve')
        return plan


def adelantar(video, como=None):
    """La limpia en segundo plano mientras se transcribe (GO la recoge ya hecha). Vuelve al momento."""
    como = como or modo()
    if video and como != 'no' and modelo() is not None:
        threading.Thread(target=preparar, args=(str(video), como), daemon=True, name='voz-limpia').start()
