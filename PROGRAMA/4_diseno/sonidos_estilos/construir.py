# CineCaptions · By Cinema Productions
# 4_diseno/sonidos_estilos/construir.py — hornea los sonidos de los nueve estilos y de los motions en 2_recursos/biblioteca_sonido (v6.14).
"""    $PY 4_diseno/sonidos_estilos/construir.py                 # todo (~3 min): escribe los .flac y sus entradas del catálogo
    $PY 4_diseno/sonidos_estilos/construir.py 3 motions       # solo el Estilo 3 y los motions («foley faltan» = solo los objetos nuevos, «foley arbol firma» = solo esos; también: planos foley transiciones ambientes salas)
    $PY 4_diseno/sonidos_estilos/construir.py muestras        # las del control Suave / Normal / Cine (después de cambiar los sonidos o sonido_frases)
    $PY 4_diseno/sonidos_estilos/construir.py --comprobar     # cuántos hay, cuánto ocupan y si alguno falta en el catálogo (no escribe)

Salen a 48 kHz, 16 bits, FLAC (PyAV lo lee igual en Windows y en la Mac; ocupa la mitad que un WAV):
    01_SFX/21_ESTILOS/ESTILO_N/«ESTILO_N - <papel> <letra>.flac»      juegos.py
    01_SFX/22_MOTIONS/«MOTION - <gesto> <letra>.flac»                 gestos.py
y, más ligeros, en OGG Opus (van por debajo de la voz y son muchos):
    01_SFX/21_ESTILOS/ESTILO_N/«ESTILO_N - <plano|revela|detras|arco> <letra>.ogg»     escenas.py: los planos de cada estilo
    01_SFX/23_FOLEY/«FOLEY - <objeto> <letra>.ogg»                    foley.py: lo que hace cada motion del tema
    01_SFX/27_PLANOS/«PLANO - <nombre>.ogg»                           los de los pilotos (`importar <carpeta> [prefijo]`): la paleta del 1 (paleta_piloto.py) y los propios del 6, 7, 8 y 9
    01_SFX/24_TRANSICIONES/«TRANSICION - <nombre> <letra>.ogg» · 25_AMBIENTES/«AMBIENTE - <nombre>.ogg» (bucles) · 26_SALAS/«SALA - ESTILO_N.ogg»
    $PY … construir.py lista     las tres carpetas de 2_recursos/sfx_library para elegirlos a mano (Objetos, Transiciones con dirección, Ambientes en bucle)
`origen` en cada entrada: 'real' (solo grabaciones), 'mixto' o 'sintesis', y `grabaciones` = cuáles. `--origen` lo resume; quitar la síntesis entera es
UNA línea: sonido_skill.SIN_SINTESIS = True.
Los .wav de la 5.95 (Higgsfield) se quedan marcados como «retirado»: los proyectos ya hechos los siguen encontrando; GO no los elige.
Cada entrada lleva lo que el programa necesita sin volver a medir: `punto_sync` (el instante que cae en el cuadro), `sonoridad` (lo que se oye:
LUFS de sus mejores 100 ms), `juego` = 2 y, si es afinado, `raiz` (0–11, do = 0) y `nota` (Hz) para ponerlo en el tono de la música."""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import dsp                                                   # noqa: E402
import escenas                                               # noqa: E402
import foley                                                 # noqa: E402
import gestos                                                # noqa: E402
import juegos                                                # noqa: E402

LIB = dsp.RAIZ / '2_recursos' / 'biblioteca_sonido'
CATALOGO = LIB / 'catalogo_sfx.json'
LETRAS = 'ABCDEFGH'
HECHO = 'CineCaptions 6.14: capas de grabación real y síntesis propia (4_diseno/sonidos_estilos)'
AFINADOS = (1, 2, 4, 8, 9)                                   # estilos con notas de verdad (los demás son golpe y ruido)
PARA = {'clave': 'la palabra clave de un bloque', 'detalle': 'los captions que solo acompañan', 'acento': 'el golpe de la frase', 'paso': 'el corte o cambio de plano',
        'cierre': 'el punto final de una frase', 'subida': 'lo que lleva a la palabra más importante', 'trazo': 'el aro o subrayado que se dibuja'}


def notas(x):
    """La nota más fuerte entre 90 y 2500 Hz (Hz)."""
    m = x.mean(axis=0)
    X = np.abs(np.fft.rfft(m * np.hanning(m.size), 1 << 17))
    f = np.fft.rfftfreq(1 << 17, 1 / dsp.SR)
    ok = (f > 90) & (f < 2500)
    return round(float(f[ok][np.argmax(X[ok])]), 1)


def escribir_flac(ruta, x):
    import av
    ruta.parent.mkdir(parents=True, exist_ok=True)
    y = (np.clip(x, -1, 1) * 8191).round().astype(np.int16) * 4      # 14 bits de verdad (ruido a −84 dB; en el video van 10-20 dB más abajo): un 25 % menos
    with av.open(str(ruta), 'w', format='flac') as c:
        s = c.add_stream('flac', rate=dsp.SR, layout='stereo')
        s.codec_context.options = {'compression_level': '12'}
        s.codec_context.format = 's16'
        pts = 0
        n = 4608
        for i in range(0, y.shape[1], n):
            fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(y[:, i:i + n].T.reshape(1, -1)), format='s16', layout='stereo')
            fr.sample_rate, fr.pts = dsp.SR, pts
            pts += fr.samples
            for p in s.encode(fr):
                c.mux(p)
        for p in s.encode(None):
            c.mux(p)


def escribir_opus(ruta, x, kbps=96):
    import av
    ruta.parent.mkdir(parents=True, exist_ok=True)
    y = np.ascontiguousarray(np.asarray(x, np.float32).T.reshape(1, -1))
    with av.open(str(ruta), 'w', format='ogg') as f:
        s = f.add_stream('libopus', rate=dsp.SR, layout='stereo')
        s.codec_context.bit_rate = int(kbps * 1000)
        for i in range(0, y.shape[1], 1920):
            t = y[:, i:i + 1920]
            fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(np.pad(t, ((0, 0), (0, 1920 - t.shape[1])))), format='flt', layout='stereo')
            fr.sample_rate, fr.pts = dsp.SR, i // 2
            for p in s.encode(fr):
                f.mux(p)
        for p in s.encode(None):
            f.mux(p)


TOMAS_FOLEY = 2                                  # (y al usarlas varían de tono y de brillo: sonido_fino.variar)
SOLO_REALES = {'ciudad', 'mar', 'sala', 'campo', 'lluvia', 'rio', 'carretera'}


def _origen(nombre=''):
    usadas = sorted(set(dsp.USADAS))
    dsp.USADAS.clear()
    return {'origen': 'real' if nombre in SOLO_REALES else 'mixto' if usadas else 'sintesis', 'grabaciones': usadas}


def _golpeado(crudo, g, **mas):
    """El audio acabado y el segundo de su golpe después de quitar lo que `acabar` recorta delante."""
    m = np.abs(dsp.est(crudo)).max(axis=0)
    fuera = max(0, int(np.flatnonzero(m > m.max() * dsp.db(-60))[0]) - 8) / dsp.SR
    return dsp.acabar(crudo, **mas), max(0.0, g - fuera)


def hacer_mas(que):
    """{ruta: (audio, entrada, kbps)} de los planos de cada estilo, el foley, las transiciones, los ambientes y las salas."""
    out = {}
    dsp.USADAS.clear()
    if not que or 'planos' in que:
        for n in range(1, 10):
            for papel, f in escenas.PLANOS.items():
                for k in range(2):
                    x, g = _golpeado(*f(n, k), sale=.12)
                    mas = {'raiz': int(round(12 * math.log2(juegos.NOTA[n] / 261.6256))) % 12} if n in AFINADOS else {}
                    out[f'01_SFX/21_ESTILOS/ESTILO_{n}/ESTILO_{n} - {papel} {LETRAS[k]}.ogg'] = (x, entrada(x, papel, g, categoria='ESTILOS', estilo=n, rol=papel, familia=f'E{n} {papel} {LETRAS[k]}',
                                                                                                             para=f'ESTILO {n}: {PLANO_PARA[papel]}', **mas, **_origen()), 96)
    if not que or 'foley' in que:
        cat = json.loads(CATALOGO.read_text(encoding='utf-8'))
        solo = [o for o in que if o in foley.FOLEY]
        for o in solo or foley.FOLEY:
            if 'faltan' in que and f'01_SFX/23_FOLEY/FOLEY - {o} A.ogg' in cat:
                continue
            for k in range(TOMAS_FOLEY):
                x, g = _golpeado(*foley.hacer(o, k), sale=.08)
                out[f'01_SFX/23_FOLEY/FOLEY - {o} {LETRAS[k]}.ogg'] = (x, entrada(x, 'foley', g, categoria='FOLEY', rol=f'foley_{o}', familia=f'F {o} {LETRAS[k]}', para=f'motion del tema «{o}»', **_origen()), 56)
    if not que or 'transiciones' in que:
        for t, f in escenas.TRANSICIONES.items():
            for k in range(2):
                x, g = _golpeado(*f(k), sale=.08)
                out[f'01_SFX/24_TRANSICIONES/TRANSICION - {t} {LETRAS[k]}.ogg'] = (x, entrada(x, 'transicion', g, categoria='TRANSICIONES', rol=f'tr_{t}', familia=f'T {t} {LETRAS[k]}', para=f'transición «{t}»: el golpe es el corte', **_origen()), 96)
    if not que or 'ambientes' in que:
        for a, f in escenas.AMBIENTES.items():
            x = escenas.bucle(f())
            x = (x / (dsp.pico_real(x) + 1e-9) * dsp.db(-9)).astype(np.float32)
            out[f'01_SFX/25_AMBIENTES/AMBIENTE - {a}.ogg'] = (x, entrada(x, 'ambiente', 0.0, categoria='AMBIENTES', rol=f'amb_{a}', familia=f'A {a}', para=f'ambiente «{a}» de 8 s en bucle, muy bajo', loop=True, **_origen(a)), 80)
    if not que or 'salas' in que:
        for n in range(1, 10):
            x = escenas.sala(n)
            x = (x / np.abs(x).max() * .7).astype(np.float32)
            out[f'01_SFX/26_SALAS/SALA - ESTILO_{n}.ogg'] = (x, entrada(x, 'sala', 0.0, categoria='SALAS', rol=f'sala_{n}', familia=f'S {n}', para=f'la habitación del Estilo {n} (respuesta para convolucionar)', solo_ejercicio=True, **_origen()), 96)
    return out


# lo mismo, para elegirlo a mano en la pantalla de sonidos (2_recursos/sfx_library): en MP3, que es lo que DaVinci y Premiere abren siempre
ACENTOS = {'banera': 'bañera', 'sarten': 'sartén', 'grafico': 'gráfico', 'cafe': 'café', 'fabrica': 'fábrica', 'arbol': 'árbol', 'oceano': 'océano', 'movil': 'móvil', 'megafono': 'megáfono', 'iman': 'imán', 'resena': 'reseña',
           'corazon': 'corazón', 'termometro': 'termómetro', 'velocimetro': 'velocímetro', 'semaforo': 'semáforo', 'bola_disco': 'bola de espejos', 'unas': 'uñas', 'rimel': 'rímel', 'cronometro': 'cronómetro', 'bascula': 'báscula',
           'calorias': 'calorías', 'avion': 'avión', 'montana': 'montaña', 'brujula': 'brújula', 'camara': 'cámara', 'album': 'álbum', 'bebe': 'cuna de bebé', 'grua': 'grúa', 'eco': 'ecología', 'saber': 'mundo del saber', 'post': 'publicación',
           'invitacion': 'invitación', 'puerta_aire': 'puerta de aire', 'hoja_caliente': 'hoja que se quema', 'pagina': 'página', 'rebobina': 'cinta que rebobina', 'encaje': 'encaje de forma', 'destello': 'destello de película',
           'alto': 'señal de alto', 'red': 'red de personas', 'plano': 'plano de una casa', 'metro': 'cinta métrica', 'sellado': 'sello', 'rio': 'río'}


def escribir_mp3(ruta, x, kbps):
    import av
    ruta.parent.mkdir(parents=True, exist_ok=True)
    y = np.ascontiguousarray(np.asarray(x, np.float32))
    with av.open(str(ruta), 'w', format='mp3') as f:
        s = f.add_stream('libmp3lame', rate=dsp.SR, layout='stereo')
        s.codec_context.bit_rate = int(kbps * 1000)
        for i in range(0, y.shape[1], 1152):
            fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(y[:, i:i + 1152]), format='fltp', layout='stereo')
            fr.sample_rate, fr.pts = dsp.SR, i
            for p in s.encode(fr):
                f.mux(p)
        for p in s.encode(None):
            f.mux(p)


def lista():
    """Las tres carpetas de sfx_library: la toma A de cada objeto, las transiciones y los ambientes."""
    sys.path.insert(0, str(LIB.parents[1] / '1_codigo'))
    import sonido_skill as S
    raiz, n, mb, puestos = LIB.parent / 'sfx_library', 0, 0, set()
    for origen, carpeta, prefijo, solo_a, kbps in (('23_FOLEY', 'Objetos', 'FOLEY - ', True, 80), ('24_TRANSICIONES', 'Transiciones con dirección', 'TRANSICION - ', False, 112), ('25_AMBIENTES', 'Ambientes en bucle', 'AMBIENTE - ', False, 80)):
        for r in sorted((LIB / '01_SFX' / origen).glob('*.ogg')):
            nombre, _, toma = r.stem[len(prefijo):].partition(' ')
            if solo_a and toma != 'A' or nombre in SOLO_REALES:  # (los ambientes grabados ya están enteros en «Ambientes»)
                continue
            texto = ACENTOS.get(nombre, nombre.replace('_', ' '))
            d = raiz / carpeta / (texto[:1].upper() + texto[1:] + (f' {toma}' if toma and not solo_a else '') + '.mp3')
            escribir_mp3(d, S.leer_audio(r), kbps)
            puestos.add(d.name)
            n, mb = n + 1, mb + d.stat().st_size / 1e6
        for viejo in (raiz / carpeta).glob('*.mp3'):              # (estas tres carpetas son solo de aquí: lo que ya no sale de una receta sobra)
            if viejo.name not in puestos:
                viejo.unlink()
    print(f'{n} sonidos para elegir a mano, {mb:.1f} MB')


def importar(carpeta, prefijo=''):
    """WAV ya hechos (la paleta del piloto 1: paleta_piloto.py; los sonidos propios de los pilotos) → 27_PLANOS/«PLANO - <prefijo> <nombre>.ogg». El golpe: el de su
    indice.json o, si no lo trae, donde está lo más fuerte."""
    sys.path.insert(0, str(LIB.parents[1] / '1_codigo'))
    import sonido_skill as S
    carpeta = Path(carpeta)
    ind = {}
    if (carpeta / 'indice.json').is_file():
        ind = {x['archivo']: x for x in json.loads((carpeta / 'indice.json').read_text(encoding='utf-8'))['sonidos']}
    nuevas = {}
    for r in sorted(carpeta.glob('*.wav')):
        if re.match(r'(cama|pulso|ejemplo|demo|mezcla)(_|$)', r.stem):
            continue
        x = S.leer_audio(r)
        g = (ind.get(r.name) or {}).get('golpe')
        if g is None:
            k = int(.006 * dsp.SR)
            g = int(np.argmax(np.convolve(np.abs(x).max(axis=0), np.ones(k) / k, 'same'))) / dsp.SR
        x, g = _golpeado(x, float(g), sale=.08)
        nombre = (prefijo + ' ' + r.stem).strip()
        rel = f'01_SFX/27_PLANOS/PLANO - {nombre}.ogg'
        escribir_opus(LIB / rel, x, 72)
        nuevas[rel] = entrada(x, 'plano', g, categoria='PLANOS', rol=f'plano_{nombre}', familia=f'P {nombre}', para=str((ind.get(r.name) or {}).get('para') or f'sonido propio de un plano ({nombre})'), importado=True, origen='mixto', grabaciones=[])
    cat = json.loads(CATALOGO.read_text(encoding='utf-8'))
    cat.update(nuevas)
    CATALOGO.write_text(json.dumps(cat, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(nuevas)} planos importados')


PLANO_PARA = {'plano': 'entra un plano de concepto y su objeto se posa', 'revela': 'la idea grande, sin voz: se abre a los lados y cae a casi nada', 'detras': 'la palabra gigante detrás de la persona',
              'arco': 'el texto que rodea la cabeza, de izquierda a derecha'}


def instantes(x):
    """(ataque: primer instante que se oye, pico: lo más fuerte en 5 ms, fin audible) en segundos."""
    m = np.abs(x).max(axis=0)
    k = dsp.n_(.005)
    env = np.convolve(m, np.ones(k) / k, 'same')
    vivo = np.flatnonzero(m > m.max() * .03)
    return round(vivo[0] / dsp.SR, 4), round(int(np.argmax(env)) / dsp.SR, 4), round((vivo[-1] + 1) / dsp.SR, 3)


def entrada(x, papel, sync, **mas):
    ataque, pico, fin = instantes(x)
    punto = {'ataque': ataque, 'pico': pico, 'fin': round(x.shape[1] / dsp.SR, 4)}.get(sync, sync)
    mas = dict(_origen(), **mas) if 'origen' not in mas else mas
    return dict({'duracion': round(x.shape[1] / dsp.SR, 3), 'ataque': ataque, 'pico': pico, 'punto_sync': round(float(punto), 4), 'tipo_sync': sync if isinstance(sync, str) else 'golpe',
                 'fin_audible': fin, 'max_db': round(20 * math.log10(float(np.abs(x).max())), 1), 'nivel_db': -10, 'sonoridad': round(dsp.sonoridad(x), 1), 'juego': 2, 'papel': papel,
                 'tipo': papel, 'loop': False, 'solo_ejercicio': False, 'hecho_con': HECHO}, **mas)


SYNC_PAPEL = {'clave': 'ataque', 'detalle': 'ataque', 'acento': 'ataque', 'paso': 'pico', 'cierre': 'ataque', 'subida': 'fin', 'trazo': 'ataque'}


def hacer(que):
    nuevas = {}
    for n, papel, k, f in juegos.recetas():
        if que and str(n) not in que:
            continue
        x = dsp.acabar(f(k), sale=.010 if papel == 'subida' else .04)
        rel = f'01_SFX/21_ESTILOS/ESTILO_{n}/ESTILO_{n} - {papel} {LETRAS[k]}.flac'
        mas = {'categoria': 'ESTILOS', 'estilo': n, 'rol': papel, 'familia': f'E{n} {papel} {LETRAS[k]}', 'para': f'ESTILO {n} ({juegos.MATERIAL[n]}): {PARA[papel]}.'}
        if n in AFINADOS and papel in ('clave', 'detalle', 'acento', 'cierre', 'subida'):
            mas.update(raiz=int(round(12 * math.log2(juegos.NOTA[n] / 261.6256))) % 12, nota=notas(x))
        nuevas[rel] = (x, entrada(x, papel, SYNC_PAPEL[papel], **mas))
    for g, (f, tomas, sync) in gestos.GESTOS.items():
        if que and 'motions' not in que:
            continue
        for k in range(tomas):
            crudo = f(k)
            x = dsp.acabar(crudo)
            if sync == 'golpe':                               # el golpe se midió sobre la receta: se corrige lo que `acabar` quitó delante
                m = np.abs(dsp.est(crudo)).max(axis=0)
                quitado = max(0, int(np.flatnonzero(m > m.max() * dsp.db(-60))[0]) - 8) / dsp.SR
                punto = gestos.GOLPE[g][k] - quitado
            else:
                punto = sync
            nota = {'raiz': 9, 'nota': 110.0} if g == 'golpe_cine' else {}
            nuevas[f'01_SFX/22_MOTIONS/MOTION - {g} {LETRAS[k]}.flac'] = (x, entrada(x, g, punto, categoria='MOTIONS', rol=g, familia=f'M {g} {LETRAS[k]}', para=f"motion: {' '.join((f.__doc__ or g).split())}", **nota))
    return nuevas


def muestras():
    """Lo que se oye junto al control Suave / Normal / Cine: 3 caracteres × (9 estilos + los propios), OGG Opus. En un estilo, los tres con la MISMA
    ganancia: la diferencia de fuerza es parte de lo que se elige."""
    import tempfile
    sys.path.insert(0, str(dsp.RAIZ / '1_codigo'))
    import av
    import sonido_frases as FR
    import sonido_skill as S
    S.LIB_PROPIA = S.LIB_AUTOR = Path('no-hay')
    packs = {n: p for p, n in S.ESTILO_DE_PACK.items()}
    destino, total = LIB / FR.MUESTRAS, 0
    destino.mkdir(parents=True, exist_ok=True)
    for n in range(0, 10):
        with tempfile.TemporaryDirectory() as casa:
            tres = {c: FR.componer_muestra(c, packs.get(n, 'propio'), Path(casa) / c) for c in FR.CARACTERES}
        g = 0.84 / max(float(np.abs(x).max()) for x in tres.values())
        for c, x in tres.items():
            ruta = destino / f'ESTILO_{n}_{c}.ogg'
            with av.open(str(ruta), 'w', format='ogg') as f:
                s = f.add_stream('libopus', rate=dsp.SR, layout='stereo')
                s.codec_context.bit_rate = 64000
                y = np.ascontiguousarray((x * g).T.reshape(1, -1).astype(np.float32))
                for i in range(0, y.shape[1], 1920):
                    t = y[:, i:i + 1920]
                    fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(np.pad(t, ((0, 0), (0, 1920 - t.shape[1])))), format='flt', layout='stereo')
                    fr.sample_rate, fr.pts = dsp.SR, i // 2
                    for p in s.encode(fr):
                        f.mux(p)
                for p in s.encode(None):
                    f.mux(p)
            total += ruta.stat().st_size
    print(f'30 muestras · {total / 1e6:.2f} MB')


def main():
    arg = sys.argv[1:]
    if arg in (['muestras'], ['lista']):
        muestras() if arg == ['muestras'] else lista()
        return 0
    if arg[:1] == ['importar']:
        importar(*arg[1:3])
        return 0
    cat = json.loads(CATALOGO.read_text(encoding='utf-8'))
    nuestros = [r for r, i in cat.items() if i.get('juego') == 2]
    if '--origen' in arg:
        from collections import Counter
        for c in sorted({cat[r].get('categoria') for r in nuestros}):
            print(c.ljust(14), dict(Counter(cat[r].get('origen', '?') for r in nuestros if cat[r].get('categoria') == c)))
        print('Para quitar la síntesis (sintesis y mixto): 1_codigo/sonido_skill.py, SIN_SINTESIS = True')
        return 0
    if '--comprobar' in arg:
        faltan = [r for r in nuestros if not (LIB / r).is_file()]
        mb = sum((LIB / r).stat().st_size for r in nuestros if r not in faltan) / 1e6
        print(f'{len(nuestros)} sonidos propios, {mb:.1f} MB, {len(faltan)} faltan')
        return 1 if faltan else 0
    que = [a.lower() for a in arg]
    nuevas, mas = hacer(que), hacer_mas(que)
    cat = json.loads(CATALOGO.read_text(encoding='utf-8'))    # (otra vez: hornear tarda minutos y otro horneado pudo escribirlo mientras tanto)
    if not arg:                                               # todo de nuevo: fuera lo propio que ya no tiene receta
        for r in nuestros:
            if r not in nuevas and r not in mas and not cat[r].get('importado'):
                (LIB / r).unlink(missing_ok=True)
                cat.pop(r)
    if 'foley' in que:                                        # las tomas de foley que ya no tienen receta (menos tomas, un objeto que se fue)
        vivas = {f'01_SFX/23_FOLEY/FOLEY - {o} {LETRAS[k]}.ogg' for o in foley.FOLEY for k in range(TOMAS_FOLEY)}
        for r in [r for r in cat if r.startswith('01_SFX/23_FOLEY/FOLEY - ') and r not in vivas]:
            (LIB / r).unlink(missing_ok=True)
            cat.pop(r)
    for r, (x, info) in nuevas.items():
        escribir_flac(LIB / r, x)
        cat[r] = info
    for r, (x, info, kbps) in mas.items():
        escribir_opus(LIB / r, x, kbps)
        cat[r] = info
    for r, i in cat.items():
        if '/21_ESTILOS/' in r and i.get('juego') != 2:
            i['retirado'] = '6.14'
    CATALOGO.write_text(json.dumps(cat, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    mb = sum((LIB / r).stat().st_size for r, i in cat.items() if i.get('juego') == 2) / 1e6
    print(f'{len(nuevas) + len(mas)} sonidos horneados · propios en total {mb:.1f} MB')
    return 0


if __name__ == '__main__':
    sys.exit(main())
