# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/casos_sonido.py — las pruebas del sonido (grupo «Sonido» de simular_equipos.py, que las importa al final).
"""Los juegos de los estilos, el arco de cada frase, los motions con lo que hacen, los planos y las transiciones (tema `sonido-frases`)."""
import contextlib
import os
import pathlib
import shutil
import sys
import tempfile

if __name__ == '__main__':                       # también sueltas:  $PY 1_codigo/herramientas_dev/casos_sonido.py
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    sys.argv = [sys.argv[0], *(sys.argv[1:] or ['Sonido '])]
    import simular_equipos as _todas
    import casos_sonido  # noqa: F401
    sys.exit(_todas.main())

_P = sys.modules['__main__'] if hasattr(sys.modules['__main__'], 'CASOS') else sys.modules['simular_equipos']
caso, esperar, parches = _P.caso, _P.esperar, _P.parches


def _log10(v):
    import math
    return math.log10(max(float(v), 1e-9))


def _pico_real(x):
    import numpy as np
    n = 1 << (x.shape[1] - 1).bit_length()
    X = np.fft.rfft(x, n, axis=1)
    Y = np.zeros((x.shape[0], 2 * n + 1), complex)
    Y[:, :X.shape[1]] = X
    return float(abs(np.fft.irfft(Y, 4 * n, axis=1) * 4).max())


@contextlib.contextmanager
def _go_de_sonido():
    """GO sin ventana ni editores, solo su sonido: una voz de mentira de 24 s (en una carpeta temporal), sus palabras y sus bloques con palabra clave.
    go(pack[, plan_pro]) → (ctx, eventos horneados, filas, voz)."""
    import director_sonido as DS
    import director_sonido_estado as E
    import numpy as np
    import sonido_skill as SK
    frases = ('Si tu negocio no vende este video es para ti', 'Logramos vender tres mil dólares en siete días', 'Antes tardaba seis horas y ahora diez minutos',
              'Pero el secreto no es la cámara es la constancia', 'Escribe la palabra guía en los comentarios y sígueme')
    palabras, t = [], 0.6
    for fr in frases:
        for w in fr.split():
            palabras.append({'word': w, 'start': round(t, 3), 'end': round(t + 0.30, 3)})
            t += 0.40
        palabras[-1]['word'] += '.'
        t += 0.7
    bloques = []
    for i in range(0, len(palabras), 3):
        ws = palabras[i:i + 3]
        bloques.append({'start': ws[0]['start'], 'end': ws[-1]['end'], 'lines': [{'role': 'context', 'text': ws[0]['word']}, {'role': 'main', 'text': ' '.join(w['word'] for w in ws[1:]) or ws[0]['word']}]})
    n = int((t + 0.5) * SK.SR)
    r, x, eje = np.random.default_rng(4), np.zeros(n), np.arange(n) / SK.SR
    for w in palabras:
        a, b = int(w['start'] * SK.SR), int(w['end'] * SK.SR)
        f = r.uniform(170, 230)
        x[a:b] += sum(np.sin(2 * np.pi * f * h * eje[a:b]) / (1 + abs(f * h - 600) / 500) for h in range(1, 14)) * np.hanning(b - a)
    x = (x / np.abs(x).max() * 0.78 + r.standard_normal(n) * 0.0006).astype(np.float32)
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_sonido_'))
    try:
        video = casa / 'voz.wav'
        SK._escribir_wav(video, np.vstack((x, x)))
        with parches((E, 'CARPETA', casa / 'sd'), (SK, '_prefs', lambda: {}), (SK, 'biblioteca', lambda prefs=None: SK.lib_incluida()), (SK, 'log', lambda *a, **k: None),
                     (SK, 'poner_pref', lambda **k: None), (SK, 'EN_CURSO', {}), (SK, 'densidad_creadores', lambda ruta=None: {})):
            def go(pack, plan_pro=None):
                ctx = DS.contexto(str(video), palabras, pack, bloques=bloques, plan_pro=plan_pro, cortes=[], idioma='es')
                go.res = res = SK.preparar(ctx, {}, prefs={})
                esperar(res.get('sfx'), f'{pack}: el sonido no se diseñó')
                return ctx, res['sfx']['eventos'], E.cargar(str(video))['sonido_skill']['filas'], SK.leer_audio(video)
            yield go
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Sonido')
def cada_estilo_suena_en_su_palabra_bajo_la_voz_y_sin_saturar():
    """v6.14: un archivo con el nivel mal medido salía 7 dB POR ENCIMA de la voz (Estilo 2) y las mezclas llegaban a +2,4 dBTP. Los nueve estilos, de punta a
    punta (diseñar y hornear) sobre una voz de mentira: cada sonido en su palabra, por debajo de la voz, sin pasar de −1 dBTP y sin repetirse seguido."""
    import sonido_oido as O
    import sonido_skill as SK
    with _go_de_sonido() as go:
        for pack in SK.ESTILO_DE_PACK:
            ctx, eventos, filas, voz = go(pack)
            esperar(len(filas) >= 8, f'{pack}: solo {len(filas)} sonidos')
            esperar(all(f'/ESTILO_{SK.ESTILO_DE_PACK[pack]}/' in f['archivo'].upper() for f in filas), f'{pack}: suena con otro juego')
            esperar({'acento', 'pop'} <= {f['pool'] for f in filas}, f"{pack}: sin arco {[f['pool'] for f in filas]}")
            esperar(not any(a['archivo'] == b['archivo'] for a, b in zip(filas, filas[1:])), f'{pack}: el mismo sonido dos veces seguidas')
            mezcla, cama = voz.copy(), O.Cama(O.lufs_bloques(voz), ctx['palabras'])
            for e, f in zip(eventos, filas):
                x = SK.leer_audio(e['archivo'])
                i, m = int(round(e['ini'] * SK.SR)), abs(x).max(axis=0)
                mezcla[:, i:i + x.shape[1]] += x[:, :mezcla.shape[1] - i]
                if f['pool'] in ('pop', 'acento', 'detalle', 'cierre'):
                    llega = e['ini'] + int((m > m.max() * 0.03).argmax()) / SK.SR
                    esperar(abs(llega - f['segundo']) < 0.012, f"{pack}: «{f['pool']}» a {1000 * (llega - f['segundo']):+.0f} ms de su palabra")
                d = O.sonoridad_corta(x) - cama.voz
                esperar(-32 < d < -2.0, f"{pack}: {f['archivo'][-24:]} a {d:+.1f} dB de la voz")
            pico = 20 * _log10(_pico_real(mezcla))
            esperar(pico <= -0.95, f'{pack}: la mezcla llega a {pico:.2f} dBTP')


@caso('Sonido')
def todo_por_ti_suave_deja_casi_nada_y_callado_nada():
    """v6.14: op['_direccion'] (el director «Todo por ti»): un testimonio triste no lleva golpes; «callado», ni uno; y donde el video calla, silencio."""
    import sonido_frases as FR
    with _go_de_sonido() as go:
        def con(d, pack='Tema5'):
            _c, eventos, filas, _v = go(pack, {'piezas': [], 'opciones': {'_direccion': d}})
            return eventos, filas
        _e, normal = con({'sonido': 'normal', 'tono': 'energico'})
        _e, triste = con({'sonido': 'suave', 'tono': 'serio, emotivo'})
        esperar(len(triste) <= max(3, len(normal) // 4), f'triste {len(triste)} de {len(normal)}')
        esperar(not {'acento', 'subida', 'riser', 'swoosh'} & {f['pool'] for f in triste}, f"{[f['pool'] for f in triste]}")
        esperar(con({'sonido': 'suave', 'tono': 'triste', 'callado': True})[1] == [], 'callado')
        a, b = normal[2]['segundo'] - 0.5, normal[4]['segundo'] + 0.5
        esperar(not [f for f in con({'sonido': 'normal', 'silencios': [[a, b]]})[1] if a + 0.2 < f['segundo'] < b - 0.2], 'suena donde el video calla')
        esperar(len(con(None)[1]) == len(normal), 'sin dirección, como siempre')
    esperar(FR.direccion(plan_pro={'opciones': {'_direccion': {'sonido': 'raro', 'silencios': [1, None, ['x', 2]]}}})['sonido'] == 'normal', 'una dirección torcida')


@caso('Sonido')
def cada_motion_suena_como_lo_que_hace_donde_aterriza():
    """v6.14: en Premiere y el MP4 cada motion sonaba dos veces, con un clic cualquiera, y la mezcla pasaba de 0 dB (el MP4 bajaba entonces la voz). Ahora por
    gestos: el golpe en el cuadro donde aterriza, una vez, con lo que el usuario apagó o bajó en Sonido › Edición PRO."""
    import copy
    import director_sonido as DS
    import sonido_motions as SM
    import sonido_skill as SK
    piezas = [{'pieza': 'emoji', 'remotion': 'EmojiPro', 'ini': 1.0, 'fin': 2.6, 'valores': {'variante': 'rebote'}},
              {'pieza': 'acomp', 'remotion': 'AcompananteT5', 'ini': 4.0, 'fin': 6.0, 'valores': {'tipo': 'dinero'}},
              {'pieza': 'plantilla', 'remotion': 'CalendarioK', 'ini': 8.0, 'fin': 11.2, 'valores': {'desde': 1, 'hasta': 7}},
              {'pieza': 'tachado', 'remotion': 'TachadoRojo', 'ini': 13.0, 'fin': 14.4, 'valores': {'entra': 0.05}, 'quitar': True}]
    with _go_de_sonido() as go:
        ctx, _e, filas, voz = go('Tema4', {'piezas': [dict(p) for p in piezas], 'opciones': {}})
        esperar(not any(str(f['por_que']).startswith('PRO:') for f in filas), 'los captions sonorizan otra vez los motions')
        def suenan(**op):
            return DS.sonidos_pro({'video': ctx['video'], 'piezas': copy.deepcopy(piezas), 'opciones': op, 'pack': 'Tema4'}, [], 30.0)
        r = suenan()
        gestos = [(e['gesto'], e['t']) for e in r]
        for g, t in (('rebote', 1.0 + 1 / 30), ('contador', 4.85), ('check', 10.03)):
            esperar(any(x == g and abs(u - t) < 0.035 for x, u in gestos), f'falta «{g}» en {t:.2f} s: {gestos}')
        esperar(sum(x == 'hoja' for x, _t in gestos) >= 5 and not any(13 <= t < 15 for _x, t in gestos), f'{gestos}')
        e = next(e for e in r if e['gesto'] == 'contador')
        x = SK.leer_audio(e['archivo'])
        m = abs(x).max(axis=0)
        clava = e['ini'] / 30 + int(m.argmax()) / SK.SR
        esperar(abs(clava - 4.85) < 0.02, f'la cifra clava a {1000 * (clava - 4.85):+.0f} ms')
        esperar(suenan(pro_sonidos=False) == [] and {e['pista'] for e in suenan(pro_sonidos_familias={'textura': False})} <= {'PRO-WHOOSH', 'PRO-HIT'}, 'lo que el usuario apagó')
        fuerte, suave = (SK.leer_audio(suenan(pro_sonidos_nivel=n)[0]['archivo']) for n in ('fuerte', 'suave'))
        esperar(abs(fuerte).max() > abs(suave).max() * 1.8, 'el nivel que eligió')
        esperar([e['archivo'] for e in suenan()] == [e['archivo'] for e in r], 'rehacer da los mismos archivos (un proyecto hecho no cambia)')
        crudos = [{'pista': 'PRO-WHOOSH', 'ini': 30, 'archivo': r[0]['archivo'], 'dur': 1.0, 'db': 0.0, 'que': 'x'}]
        with parches((SK, 'EN_CURSO', {})):
            esperar(DS.sonidos_pro({'video': ctx['video'], 'opciones': {}}, crudos, 30.0) is crudos, 'sin el sonido de la biblioteca en este GO, los de siempre')
        esperar(SM.gestos_de({'remotion': 'NoExiste', 'ini': 0, 'fin': 1}) is None, 'una pieza desconocida')


@caso('Sonido')
def la_biblioteca_de_estilos_esta_entera_y_lo_ya_hecho_sigue_sonando():
    """v6.14: los juegos horneados (FLAC): todos existen, acaban en silencio, a su nivel; los de la 5.95 no se eligen pero un proyecto viejo los encuentra."""
    import sonido_motions as SM
    import sonido_skill as SK
    lib = SK.lib_incluida()
    cat = SK.catalogo(lib)
    propios = {r: i for r, i in cat.items() if i.get('juego') == 2}
    esperar(len(propios) >= 260 and all((lib / r).is_file() for r in propios), 'faltan archivos: corre 4_diseno/sonidos_estilos/construir.py')
    esperar(sum((lib / r).stat().st_size for r in propios) < 24e6, 'la biblioteca creció más de 24 MB')
    for r in list(propios)[::9]:
        x = SK.leer_audio(lib / r)
        m = abs(x).max(axis=0)
        ogg, bucle = r.endswith('.ogg'), propios[r]['categoria'] in ('AMBIENTES', 'SALAS')      # (Opus va en bloques de 20 ms; un bucle y una sala no nacen del silencio)
        esperar(x.shape[0] == 2 and abs(x.shape[1] / SK.SR - propios[r]['duracion']) < (0.03 if ogg else 0.01) and (0.25 if bucle else 0.5) < m.max() < (0.95 if ogg else 0.8),
                f"{r}: {x.shape} {propios[r]['duracion']} {m.max():.2f}")
        esperar(bucle or (m[-48:].max() < 0.02 and (m[0] < 0.02 or m[0] < 0.15 * m[:96].max())), f'{r}: empieza o acaba con clic')      # (Opus adelanta un pelo un ataque que nace en 0: lo tapa el propio golpe)
    for n in range(1, 10):
        j = SK.sonidos_de_estilo(cat, n)
        esperar({'pop', 'detalle', 'acento', 'swoosh', 'cierre', 'subida', 'riser'} <= set(j) and all(propios.get(r) for v in j.values() for r in v), f'Estilo {n}: {list(j)}')
    import sonido_frases as FR
    for pack in list(SK.ESTILO_DE_PACK) + ['Mi pack']:             # las del control Suave / Normal / Cine viajan horneadas: al momento
        for c in FR.CARACTERES:
            m = pathlib.Path(FR.muestra(c, pack) or '')
            esperar(m.parent == lib / FR.MUESTRAS and 5000 < m.stat().st_size <= 100_000, f'muestra {c} de {pack}: {m}')
    papeles = {i['rol'] for r, i in propios.items() if r.startswith(SK.CARPETA_MOTIONS)}
    usados = {g for v in SM.REEL.values() for _t, g, _d in v} | {g for _x, g in SM.POR_TEXTO} | (set(SM.PRO_LINEA) - {'foley', 'foley1'})
    esperar(usados <= papeles, f'gestos sin sonido: {usados - papeles}')
    vieja = '01_SFX/21_ESTILOS/ESTILO_4/ESTILO_4 - clave 1.wav'
    with tempfile.TemporaryDirectory() as casa:
        ev = SK.hornear([{'segundo': 1.0, 'archivo': vieja, 'tipo': 'texto_grande', 'pool': 'pop', 'por_que': 'x', 'visual': 1.0}], cat, lib, casa)
        esperar(len(ev) == 1 and abs(SK.leer_audio(ev[0]['archivo'])).max() > 0.01, 'un diseño de antes ya no suena')


@caso('Sonido')
def los_sonidos_afinados_van_en_el_tono_de_la_musica():
    """v6.14: con música, los sonidos con nota se mueven a su tono (como mucho 3 semitonos); sin una tonalidad clara no se tocan."""
    import numpy as np
    import sonido_fino as FI
    sr, t = 11025, np.arange(22050) / 11025
    def cancion(raiz, notas):
        return np.concatenate([sum(np.sin(2 * np.pi * 130.81 * 2 ** ((raiz + n + o) / 12) * h * t) / h ** 1.5 for n in c for o in (0, 12) for h in (1, 2, 3)) * np.exp(-t) for c in notas * 3])
    for raiz in (0, 5, 9):
        d = FI.tonalidad_de(cancion(raiz, [(0, 4, 7), (7, 11, 14), (9, 12, 16), (5, 9, 12)]), sr)
        esperar(d in ((raiz, 'mayor'), ((raiz + 9) % 12, 'menor')), f'{raiz}: {d}')
    esperar(FI.tonalidad_de(np.random.default_rng(1).standard_normal(120000), sr) is None and FI.semitonos(None, (3, 'mayor')) == 0 and FI.semitonos(2, None) == 0, 'el ruido no tiene tono')
    esperar(max(abs(FI.semitonos(a, (b, m))) for a in range(12) for b in range(12) for m in ('mayor', 'menor')) <= 3, 'se mueven demasiado')
    x = np.stack([np.sin(2 * np.pi * 440 * np.arange(24000) / 48000)] * 2).astype(np.float32)
    y = FI.retono(x, 2 ** (2 / 12))
    f = np.fft.rfftfreq(y.shape[1], 1 / 48000)[np.abs(np.fft.rfft(y[0])).argmax()]
    esperar(abs(f - 493.9) < 4, f'dos semitonos: {f:.1f} Hz')


@caso('Sonido')
def suave_normal_y_cine_se_notan():
    """v6.14: el carácter del sonido que elige el usuario (`sonido_caracter`): Suave = pocos y bajos; Cine = pocos, con más cuerpo y más cola, y los textos callados.
    Un video triste no se vuelve de cine."""
    import sonido_frases as FR
    import sonido_oido as O
    import sonido_skill as SK
    with _go_de_sonido() as go:
        ctx, _e, _f, voz = go('Tema4')
        cama = O.Cama(O.lufs_bloques(voz), ctx['palabras'])
        r = {}
        for c in FR.CARACTERES:
            res = SK.preparar(dict(ctx), {}, prefs={'sonido_caracter': c})
            filas = SK.__dict__['EN_CURSO'][SK._clave_video(ctx['video'])].filas
            golpes = [(O.sonoridad_corta(SK.leer_audio(e['archivo'])) - cama.voz, e['dur']) for e, f in zip(res['sfx']['eventos'], filas) if f['pool'] == 'acento']
            r[c] = (len(filas), sorted(g for g, _d in golpes)[len(golpes) // 2], max(d for _g, d in golpes), {f['pool'] for f in filas})
        esperar(r['suave'][0] < r['normal'][0] * 0.75 and r['cine'][0] < r['normal'][0] * 0.75, f'cuántos: {r}')
        esperar(r['suave'][1] < r['normal'][1] - 2.5 and r['cine'][1] > r['suave'][1] + 4.0 and r['cine'][2] > r['normal'][2] + 0.6, f'golpes: {r}')
        esperar(not r['cine'][3] & {'pop', 'detalle'}, f"en Cine los textos callan: {r['cine'][3]}")
    d = FR.direccion(plan_pro={'opciones': {'_direccion': {'sonido': 'suave', 'tono': 'triste'}}}, prefs={'sonido_caracter': 'cine'})
    esperar(d['sonido'] == 'suave' and not d['cine'] and FR.caracter({'sonido_caracter': 'raro'}) == 'normal', f'{d}')


@caso('Sonido')
def cada_objeto_del_tema_suena_a_lo_que_hace_y_con_el_material_de_su_estilo():
    """v6.14 (el dueño: «agrega más SFX»): los motions del tema tienen su propio sonido (23_FOLEY), dos tomas, y se viste con el estilo sin mover el golpe."""
    import motions_tema as MT
    import numpy as np
    import sonido_fino as FI
    import sonido_motions as SM
    import sonido_oido as O
    import sonido_skill as SK
    foley, cat, lib = SM._foley(), SM._catalogo(), SK.lib_incluida()
    faltan = [o for o in MT.OBJETOS if len(foley.get(o) or []) < 2 or not all((lib / r).is_file() for r in foley[o])]
    esperar(not faltan, f'objetos sin su sonido: {faltan[:8]}')
    pieza = lambda forma, golpes, objeto='mazo': {'pieza': 'tema', 'tema': 'legal', 'golpes': golpes, 'valores': {'objeto': objeto, 'forma': forma}}
    esperar([g[1] for g in SM.gestos_de(pieza('palabra', [2.0, 2.52]))] == ['foley:mazo'], 'los ecos van dentro de su sonido')
    esperar([g[1] for g in SM.gestos_de(pieza('cuenta', [2.0, 2.17, 2.34]))] == ['foley1:mazo'] * 3, 'uno por cada cosa que cuenta')
    esperar(not any('foley' in g[1] for g in SM.gestos_de(pieza('recorrido', [2.0]))), 'un recorrido no hace el gesto del objeto')
    r = foley['mazo'][0]
    limpio = SK.leer_audio(lib / r)
    a = {n: SM._vestido(r, cat, lib, n, False, 'x', FI, O) for n in (2, 3, 5)}
    a0 = int((float(cat[r]['punto_sync']) - 0.02) * SK.SR)       # (el mazo da dos golpes iguales: se mira el primero, el de su segundo)
    golpe = lambda x: int(np.argmax(np.convolve(np.abs(x).max(axis=0), np.ones(240) / 240, 'same')[max(0, a0):max(0, a0) + 9600])) / SK.SR
    esperar(all(abs(golpe(x) - golpe(limpio)) < 0.012 for x, _i in a.values()), f"el golpe no se mueve: {golpe(limpio)} {[golpe(x) for x, _i in a.values()]}")
    def agudos(x):
        p, f = np.abs(np.fft.rfft(x[0])) ** 2, np.fft.rfftfreq(x.shape[1], 1 / SK.SR)
        return 10 * np.log10(p[f > 3000].sum() / p.sum())
    esperar(agudos(a[3][0]) > agudos(a[2][0]) + 4, f'vidrio y fieltro no suenan igual: {agudos(a[3][0]):.1f} {agudos(a[2][0]):.1f}')


@caso('Sonido')
def las_transiciones_cruzan_y_los_ambientes_dan_la_vuelta_sin_costura():
    """v6.14: 24_TRANSICIONES con dirección (lo agudo cruza; el corte no se mueve) y 25_AMBIENTES en bucle."""
    import numpy as np
    import sonido_fino as FI
    import sonido_planos as SP
    import sonido_skill as SK
    cat, lib = SK.catalogo(SK.lib_incluida()), SK.lib_incluida()
    nombres = {i['rol'][3:] for r, i in cat.items() if '/24_TRANSICIONES/' in r}
    esperar(len(nombres) >= 12 and {t for v in SP.TRANSICIONES.values() for t in v} <= nombres, f'transiciones: {sorted(nombres)}')
    r = '01_SFX/24_TRANSICIONES/TRANSICION - tela A.ogg'
    x, sync = SK.leer_audio(lib / r), float(cat[r]['punto_sync'])
    lado = lambda y, a, b: float(10 * np.log10((y[1, int(a * SK.SR):int(b * SK.SR)] ** 2).sum() / (y[0, int(a * SK.SR):int(b * SK.SR)] ** 2).sum()))
    for hacia, signo in (('derecha', 1), ('izquierda', -1)):
        y = FI.filtrar(FI.cruzar(x, sync, hacia), graves=800.0)
        antes, luego = signo * lado(y, sync - .22, sync - .05), signo * lado(y, sync + .05, sync + .25)
        esperar(antes < -4 and luego > 4, f'{hacia}: {antes:.1f} → {luego:.1f} dB')
    for r in [r for r in cat if '/25_AMBIENTES/' in r]:
        x = SK.leer_audio(lib / r)
        paso = np.abs(np.diff(x[0])).max()
        esperar(6.0 <= x.shape[1] / SK.SR <= 10.0 and abs(float(x[0, 0] - x[0, -1])) <= paso * 1.5 + .01, f'{r}: el bucle salta')
        y = FI.repetir(x, 13.0)
        esperar(y.shape[1] == 13 * SK.SR and abs(float(y[0, 0])) < 1e-6 and abs(float(y[0, -1])) < 1e-3, f'{r}: entra y sale')


@caso('Sonido')
def un_montaje_de_planos_suena_con_contencion_en_los_nueve_estilos():
    """v6.14: sonido_planos: un sonido por idea, dos golpes nunca pegados, cada estilo con los suyos y ningún archivo que falte."""
    import sonido_planos as SP
    import sonido_skill as SK
    plan = {'fin': 16.0, 'planos': [
        {'tipo': 'gancho', 'ini': 0.0, 'fin': 2.6, 'grande': {'texto': 'CÓMO', 't': .1}, 'linea': [], 'clave': {'texto': 'VENDER', 't': 1.0}, 'sal': {'dx': 1100, 's': .17}},
        {'tipo': 'vertigo', 'ini': 2.6, 'fin': 4.8, 'clave': {'texto': 'YA', 't': 3.6}, 'ent': {'dx': -900, 's': .34}},
        {'tipo': 'puente', 'ini': 4.8, 'fin': 10.0, 'clave': {'texto': 'EL BOSQUE', 't': 5.6}, 'pie': {'texto': 'de ideas', 't': 6.0}, 'vuelo': 5.4, 'tramos': [6.2, 6.4, 6.6], 'remate': 8.0, 'ent': {'z': .7, 's': .3}, 'sal': {'z': 1.5, 's': .2}},
        {'tipo': 'cierre', 'ini': 10.0, 'fin': 11.2, 'lineas': ['fin']}]}
    archivos = {}
    for n in range(1, 10):
        ev = SP.del_montaje(plan, n)
        golpes = [e for e in ev if not e['rol'].startswith('amb:')]
        esperar(4 <= len(golpes) <= 12 and all(b['t'] - a['t'] >= (0.12 if a.get('serie') and b.get('serie') else SP.SEPARA) - 1e-6 for a, b in zip(golpes, golpes[1:])), f"E{n}: {[(e['t'], e['rol']) for e in golpes]}")
        esperar(any(e['rol'] == 'amb:bosque' for e in ev), f'E{n}: el plano del bosque tiene su aire')
        esperar(any(e['hacia'] == 'derecha' for e in ev), f"E{n}: la transición va con la cámara: {[e['hacia'] for e in ev]}")
        esperar(all((SK.lib_incluida() / e['archivo']).is_file() for e in ev), f'E{n}: falta un archivo')
        archivos[n] = {e['archivo'] for e in ev if '/21_ESTILOS/' in e['archivo']}
    esperar(all(archivos[a].isdisjoint(archivos[b]) for a in archivos for b in archivos if a < b), 'cada estilo, los suyos')
    # sueltos para un proyecto editable (ENTREGA): cada efecto en su segundo, a 24 bits, y el ambiente aparte
    import wave
    with tempfile.TemporaryDirectory() as casa:
        audio = SP.entregar(SP.del_montaje(plan, 8), casa, 8, plan['fin'])
        efectos = [a for a in audio if a['pista'] == 'A2']
        esperar(len(efectos) >= 4 and [a['pista'] for a in audio].count('A3') == 1, f'{audio}')
        for a in audio:
            with wave.open(os.path.join(casa, a['archivo'])) as f:
                esperar((f.getsampwidth(), f.getframerate(), f.getnchannels()) == (3, 48000, 2) and abs(f.getnframes() / 48000 - (a['fin'] - a['ini'])) < 0.001, f'{a}')
            esperar(a['archivo'].isascii() and abs(a['ini'] * 30 - round(a['ini'] * 30)) < 0.01 and a['fin'] <= plan['fin'] + 0.001, f'{a}')


@caso('Sonido')
def se_puede_quitar_toda_la_sintesis_con_una_linea():
    """v6.14: si el dueño no quiere sonidos sintetizados, sonido_skill.SIN_SINTESIS = True: vuelven las grabaciones y GO sigue sonando."""
    import sonido_motions as SM
    import sonido_skill as SK
    with parches((SK, 'SIN_SINTESIS', True)):
        cat = SK.catalogo(SK.lib_incluida())
        malos = [r for r, i in cat.items() if i.get('juego') == 2 and i.get('origen') != 'real']
        esperar(not malos and not any(i.get('retirado') for i in cat.values()), f'queda síntesis: {malos[:4]}')
        esperar(not SM.manda({'video': 'x', '_ai_sound': True}), 'los motions vuelven a los sonidos de siempre')
        with _go_de_sonido() as go:
            _c, _e, filas, _v = go('Referencia')
            esperar(len(filas) >= 4 and not any('/22_MOTIONS/' in f['archivo'] or f['archivo'].endswith('.flac') for f in filas), f"{[f['archivo'] for f in filas][:5]}")


@caso('Sonido')
def los_motions_con_piel_suenan_con_sus_tiempos_nuevos():
    """v6.14: los motions de siempre con el material del estilo (motions_estilo) cambian de tiempos: manda quien los dibuja; sin `pielE`, la tabla de antes."""
    import motions_estilo as ME
    import sonido_motions as SM
    caja = lambda **v: {'pieza': 'kit', 'remotion': 'MisterioK', 'ini': 5.0, 'fin': 9.0, 'valores': dict({'n': 3, 'revelar': 1, 'golpe': 0.3}, **v)}
    con, sin = SM.gestos_de(caja(pielE={'id': 'x'})), SM.gestos_de(caja())
    esperar([(round(t, 2), g) for t, g, _d, _q in con] == [(round(t, 2), g) for t, g, _d, _q in ME.gestos(caja(pielE={'id': 'x'}))] and con != sin and sin, f'{con} · {sin}')
    esperar(abs(con[-1][0] - 6.21) < 0.01 and con[-1][1] == 'premio', f'la caja se abre a 1,21 s del clip: {con[-1]}')
    pildora = {'pieza': 'pildora', 'remotion': 'AcompananteT5', 'ini': 1.0, 'fin': 3.0, 'valores': {'tipo': 'dato', 'pielE': {'id': 'x'}}}
    esperar(SM.gestos_de(pildora, True)[0][1] == 'rebote_fino' and SM.gestos_de(pildora, False)[0][1] == 'rebote', 'en los estilos elegantes, el rebote de vidrio')
    with parches((ME, 'gestos', lambda p: 1 / 0)):
        esperar(SM.gestos_de(caja(pielE={'id': 'x'})) == sin, 'si eso falla, los tiempos de antes')


@contextlib.contextmanager
def _decide(pack, **cambios):
    """«Todo por ti» en marcha con ese estilo (sin IA y sin mirar el video), sin leer ni escribir las preferencias del usuario."""
    import ajustes_ui
    import todo_por_ti as TT
    with parches((ajustes_ui, 'leer_prefs', lambda: {}), (ajustes_ui, 'guardar_prefs', lambda c: None)):
        d = {**TT.decidir('', [], None, 'es', con_ia=False, mirada={}), 'estilo': pack, 'sonido': 'normal', 'mirada': {}, **cambios}
        with TT.aplicada(d):
            yield d


@caso('Sonido')
def la_musica_se_compone_para_el_video_y_solo_cuando_toca():
    """v6.15: «Todo por ti» pone música hecha con código, a la medida del video: bajo la voz, con final de verdad y los sonidos afinados a ella. Sin él, si el video ya
    trae la suya, si la decisión es callar o si es muy corto, ninguna."""
    import director_sonido_estado as E
    import director_sonido_voz as V
    import musica_propia as MP
    import numpy as np
    import sonido_oido as O
    import sonido_skill as SK
    with _go_de_sonido() as go:
        def suena(pack='Tema5'):
            go(pack)
            return ((go.res.get('capas') or {}).get('musica') or {}).get('plan') or []
        esperar(not suena(), 'sin «Todo por ti» nadie la pidió')
        for pack in ('Kinetic', 'Tema6'):
            with _decide(pack):
                ctx, _e, _f, voz = go(pack)
                plan = go.res['capas']['musica']['plan']
                m = E.cargar(ctx['video'])['sonido_musica']
                x = SK.leer_audio(plan[0]['archivo'])
                esperar(len(plan) == 1 and plan[0]['ini'] == 0 and abs(x.shape[1] - voz.shape[1]) <= 48, f'{pack}: no dura lo que el video: {plan} {x.shape} {voz.shape}')
                esperar(m['propia'] and tuple(E.cargar(ctx['video'])['sonido_skill']['tono']) == tuple(m['tono']), f"{pack}: los sonidos no van en su tono: {m.get('tono')}")
                b, cama = O.lufs_bloques(x), O.Cama(O.lufs_bloques(voz), ctx['palabras'])
                debajo = cama.voz - float(np.percentile(b[np.isfinite(b)], 50))
                esperar(9 < debajo < 24 and abs(x[:, -1]).max() == 0 and abs(x[:, -480:]).max() < 0.01, f'{pack}: {debajo:.1f} dB bajo la voz; acaba en {abs(x[:, -480:]).max():.3f}')
                antes = pathlib.Path(plan[0]['archivo']).stat().st_mtime_ns
                esperar(suena(pack)[0]['archivo'] == plan[0]['archivo'] and pathlib.Path(plan[0]['archivo']).stat().st_mtime_ns == antes, f'{pack}: el mismo video se compone dos veces')
        with _decide('Tema5', mirada={'oido': {'musica': True}}):
            esperar(not suena(), 'el oído de la IA ya oyó música')
        with _decide('Tema5'), parches((SK, '_prefs', lambda: {'sonido_musica': False})):
            esperar(MP.direccion(dict(ctx, _direccion={'estilo': 'Tema5'}), {'sonido_musica': False}) is None, 'apagada a mano')
        d = {'estilo': 'Tema5', 'sonido': 'normal', 'energia': 0.6, 'seriedad': 0.3}
        esperar(MP.direccion(dict(ctx, _direccion=dict(d, callado=True)), {}) is None, 'la decisión fue callar')
        esperar(MP.direccion(dict(ctx, _direccion=d, plan_efectos={'eventos': [{'tipo': 'musica', 'archivo': 'x.wav'}]}), {}) is None, 'GO ya puso música')
        esperar(MP.direccion(dict(ctx, _direccion=d), {}) is not None and not MP.trae_musica(dict(ctx, _direccion=d), d, True), 'la voz sola no es música')
        casa = pathlib.Path(ctx['video']).parent                      # el mismo video con música debajo: se reconoce y no se le pone otra
        n = min(x.shape[1], voz.shape[1])
        SK._escribir_wav(casa / 'con_musica.wav', np.clip(voz[:, :n] + x[:, :n], -1, 1).astype(np.float32))
        esperar(MP.trae_musica(dict(ctx, video=str(casa / 'con_musica.wav')), d, True), 'no reconoce la música que ya trae')
        with parches((V, 'analizar', lambda *a, **k: ()[0])):
            esperar(not MP.trae_musica(ctx, d, True), 'un video sin pista de sonido')
        corto = dict(ctx, _direccion=d, palabras=[p for p in ctx['palabras'] if p['end'] < 5], recorte={'segmentos': [[0.0, 5.0]], 'duracion': 5.0})
        with parches((__import__('sonido_musica'), 'duracion', lambda *a: 5.0)):
            esperar(MP.preparar(corto, [], None, casa / 'm', {}) == (None, None), 'en 5 segundos no da tiempo a nada')


@caso('Sonido')
def la_musica_no_lleva_ni_una_nota_falsa_en_los_nueve_estilos():
    """v6.15: lo que se oiría desafinado: una nota a un semitono de otra que suena a la vez y que no es de su acorde. Y la palabra del gancho, siempre en el primer tiempo."""
    import musica_partituras as P
    import musica_propia as MP
    una = {'bajo', 'contrabajo', 'punteo', 'fieltro', 'cuerda', 'arpa', 'lamina', 'celesta', 'pizzicato'}
    varias, largas = {'colchon', 'cuerdas', 'laton', 'arcos_cortos'}, {'colchon', 'cuerdas', 'laton', 'fondo', 'solo', 'arcos_cortos'}

    def alturas(que):
        quien, a, k = que[0], que[1], dict(que[2])
        if quien in una:
            return [a[0]], a[1] if len(a) > 1 and isinstance(a[1], (int, float)) else k.get('d', 1.0)
        if quien in varias:
            return list(a[0]), a[1] if len(a) > 1 else k.get('d', 1)
        if quien in ('solo', 'fondo'):
            return list(a[0]) if isinstance(a[0], (tuple, list)) else [a[0]], a[2] if quien == 'solo' else a[1]
        return [], 0
    palabras, t = [], 0.4
    while t < 60:
        palabras.append((t, t + 0.3))
        t += 1.5 if len(palabras) % 9 == 0 else 0.4
    for n, E in P.ESTILOS.items():
        for dur, clave in ((7.3, 1.9), (24.0, 4.37), (61.0, None)):
            z = MP.componer(n, dur, clave, [w for w in palabras if w[1] < dur], [(5.1, 1), (9.3, 1)], (), 4, f'caso{n}')
            esperar(z.notas and all(t < z.tf + 0.05 or t < dur for t, *_ in z.notas), f'Estilo {n}: notas después del final')
            if z.clave:
                esperar(abs((clave - z.t0) / z.L - round((clave - z.t0) / z.L)) < 1e-6, f'Estilo {n}: la palabra del gancho no cae en el primer tiempo')

            def acorde(t):
                i = max(0, min(len(z.compases) - 1, int((t - z.t0) / z.L + 1e-6)))
                _t, _v, letra, fr = z.compases[i]
                i = -1 if t >= z.tf - 1e-6 else i                     # (al llegar el acorde final se corta todo lo que sonaba)
                c = E['fin'] if i < 0 else E['dom'] if i == len(z.compases) - 1 else E[letra][fr]
                return {(m + z.tr) % 12 for m in (c[0], *c[1])}, i
            notas = sorted((t, t + min(d, 9 if que[0] in largas else 1.2), round(m)) for t, g, _f, _p, que in z.notas if g != 'eco' for ms, d in [alturas(que)] for m in ms)
            malas = []
            for i, a in enumerate(notas):
                for b in notas[i + 1:]:
                    if b[0] >= a[1]:
                        break
                    if abs(a[2] - b[2]) in (1, 13) and min(a[1], b[1]) - b[0] > 0.15:
                        (suyo, k), (_s, j) = acorde(b[0] + 0.02), acorde(a[0] + 0.02)
                        if k == j and not (a[2] % 12 in suyo and b[2] % 12 in suyo):
                            malas.append((round(b[0], 2), a[2], b[2]))
            esperar(not malas, f'Estilo {n}, {dur} s: {malas[:4]}')


@caso('Sonido')
def la_musica_viaja_sola_en_su_pista():
    """v6.15: en el MP4 va mezclada; en el proyecto para retocar, sola en la A4 (se apaga con un clic). Y los sonidos de la biblioteca van EN LUGAR de los del estilo, no encima."""
    import render_sin_resolve as RSR
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_pista_'))
    try:
        for n in ('suyo', 'bib', 'mus'):
            (casa / f'{n}.wav').write_bytes(b'x')
        suyo, bib, mus = (str(casa / f'{n}.wav') for n in ('suyo', 'bib', 'mus'))
        cues = [{'start': 0, 'end': 1, 'sfx_eventos': [{'t': 0.2, 'sfx_archivo': suyo}]}, {'start': 1, 'end': 2}]
        sfx, capa = {'eventos': [{'archivo': bib, 'ini': 0.3}]}, {'musica': {'plan': [{'archivo': mus, 'ini': 0.0}]}}
        van = lambda c: sorted((e['t'], pathlib.Path(e['sfx_archivo']).stem) for x in c for e in x.get('sfx_eventos') or [])
        esperar(RSR.con_sonido(cues, {}) is cues and RSR.con_sonido(cues, None) is cues, 'sin diseño, los cues tal cual')
        esperar(van(RSR.con_sonido(cues, {'sfx': sfx})) == [(0.3, 'bib')], 'los del estilo y los de la biblioteca, a la vez')
        esperar(van(RSR.con_sonido(cues, {'capas': capa})) == [(0.0, 'mus'), (0.2, 'suyo')], 'solo con música, los sonidos del estilo se quedan')
        todo = RSR.con_sonido(cues, {'sfx': sfx, 'capas': capa})
        esperar(van(todo) == [(0.0, 'mus'), (0.3, 'bib')] and RSR.musica_de(todo) == [(0.0, mus)] and not RSR.musica_de(cues), f'{van(todo)}')
        esperar(cues[0]['sfx_eventos'] == [{'t': 0.2, 'sfx_archivo': suyo}], 'cambió los cues del usuario')
        perdido = {'musica': {'plan': [{'archivo': str(casa / 'no_existe.wav'), 'ini': 0.0}]}}
        esperar(RSR.con_sonido(cues, {'capas': perdido}) is cues, 'un archivo que ya no está')
    finally:
        shutil.rmtree(casa, ignore_errors=True)
