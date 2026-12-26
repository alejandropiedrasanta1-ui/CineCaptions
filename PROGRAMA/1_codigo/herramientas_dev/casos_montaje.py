# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/casos_montaje.py — las pruebas del montaje por planos (grupo «Montaje» de simular_equipos.py, que las importa al final).
"""El plan automático con voces simuladas de muchos temas, los cortes, el hueco sin voz, el tope del sonido y el interruptor (tema `montaje-planos`).
Los planos en sí se arman y se mueven sin tarjeta con `montaje_seco.mjs` (Node y el lienzo de mentira), si están las librerías de desarrollo."""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

if __name__ == '__main__':                       # también sueltas:  $PY 1_codigo/herramientas_dev/casos_montaje.py
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    sys.argv = [sys.argv[0], *(sys.argv[1:] or ['Montaje '])]
    import simular_equipos as _todas
    import casos_montaje  # noqa: F401
    sys.exit(_todas.main())

_P = sys.modules['__main__'] if hasattr(sys.modules['__main__'], 'CASOS') else sys.modules['simular_equipos']
caso, esperar, parches = _P.caso, _P.esperar, _P.parches

TEXTOS = {
    'casa': ('es', '¿Quieres comprar tu primera casa en Antigua? Hoy te enseño tres errores que cuestan miles de dólares. Primero, no mirar la ubicación. Una casa barata lejos del trabajo te sale cara. Segundo, olvidar los gastos: '
                   'el banco cobra hasta 3500 dólares en trámites. Y tercero, firmar sin leer el contrato. Escríbeme la palabra casa y te mando la guía gratis.'),
    'comida': ('es', 'Esta es la pizza más fácil del mundo. Solo necesitas harina, agua, sal y levadura. Amasa durante 10 minutos y deja reposar la masa una hora. Después tomate, queso y al horno a 250 grados. En ocho minutos tienes una '
                     'pizza crujiente. Guarda esta receta para el fin de semana.'),
    'negocio': ('es', 'Mi nombre es Carlos Mendoza y soy asesor financiero. El 80 por ciento de los negocios cierra en sus primeros cinco años. ¿Por qué? Porque confunden ventas con ganancias. Vender mucho no es ganar dinero. Lleva tus '
                      'cuentas, separa tu sueldo y ahorra el 10 por ciento cada mes. Así tu empresa crece de verdad.'),
    'ingles': ('en', "Hi, my name is Sarah Collins and I run a small coffee shop in Austin. Three years ago I had 200 dollars and an idea. Today we sell 400 cups every single day. The secret is not the coffee, it's the people."),
    'puentes': ('es', 'Lo que yo haría para aplicar todos los conocimientos del taller es generar más puentes de información. Justo en temas de justicia social y ambiental. Y así expandir la información.'),
    'corto': ('es', 'Nunca hagas esto con tu teléfono.'),
    'sinpunto': ('es', 'bueno hoy les quiero contar algo que me pasó ayer en la noche estaba saliendo del gimnasio y me encontré con un amigo que no veía hace diez años y me dijo algo que me cambió la vida por completo'),
}


def _voz(texto, ritmo=1.0):
    out, x = [], 0.6
    for w in texto.split():
        d = (0.075 * max(2, len(re.sub(r'\W', '', w))) + 0.05) * ritmo
        out.append({'word': w, 'start': round(x, 3), 'end': round(x + d, 3)})
        x += d + 0.02 + (0.42 if w[-1] in '.?!' else 0.16 if w[-1] in ',;:' else 0)
    return out, x + 0.8


def _planes(textos=None, vertical=True, caras=(0.085, 0.27)):
    import montaje_pro as MP
    for n in textos or TEXTOS:
        idi, t = TEXTOS[n]
        ps, d = _voz(t)
        for letra in 'ABC':
            for c in caras:
                yield n, letra, c, MP.planear(ps, d, 'Tema5', idi, propuesta=letra, vertical=vertical, mirada={'momentos': [{'ini': 0, 'fin': 99, 'plano': 'medio', 'caras': [[0.3, 0.1, 0.7, 0.1 + c]]}]})


@caso('Montaje')
def el_plan_sale_solo_y_se_puede_grabar_con_cualquier_tema():
    import montaje_pro as MP
    vistos, tres = set(), {}
    for n, letra, _c, pl in _planes():
        esperar(pl is not None, f'{n} {letra}: sin plan')
        esperar(MP.comprobar(pl) == [], f'{n} {letra}: {MP.comprobar(pl)}')
        ts = [p['tipo'] for p in pl['planos']]
        vistos |= set(ts)
        tres.setdefault(n, {})[letra] = ts
        esperar(ts[0] != 'limpio', f'{n} {letra}: empieza flojo')
        ig = [(a, b) for a, b in zip(pl['planos'], pl['planos'][1:]) if a['tipo'] == b['tipo'] and not (a['tipo'] in ('limpio', 'cifra') or a.get('objeto_id') != b.get('objeto_id'))]
        esperar(not ig, f'{n} {letra}: dos planos iguales seguidos {ts}')
        luces = [MP._luz(p) for p in pl['planos']]
        esperar(not any(a == b == 'clara' for a, b in zip(luces, luces[1:])), f'{n} {letra}: dos planos claros seguidos')
    esperar({'gancho', 'nombre', 'objeto', 'cifra', 'vertigo', 'estampa', 'puente', 'cierre'} <= vistos, f'faltan tipos: {vistos}')
    esperar(any(x['A'] != x['C'] for x in tres.values()), 'las propuestas salen iguales')
    return f'{len(tres)} temas × 3 propuestas · {len(vistos)} tipos de plano'


@caso('Montaje')
def nada_se_queda_quieto_ni_se_parece_al_plano_de_al_lado():
    """Lo que se le pide a cada montaje (2026-12-25): ni más de 2,5 s sin un cambio que se note, ni dos planos seguidos con el mismo fondo y tamaño, ni una palabra
    floja en grande, ni un final en seco."""
    import montaje_pro as MP
    peor, total, limpios = 0.0, 0, 0
    for n, letra, _c, pl in _planes(caras=(0.085,)):
        ps, que = pl['planos'], f'{n} {letra}'
        t = [x for p in ps for x in MP.cambios(p)] + [pl['fin']]
        for a, b in zip(t, t[1:]):
            peor = max(peor, b - a)
            esperar(b - a <= 2.75, f'{que}: {b - a:.1f} s sin que cambie nada desde el {a:.1f} ({[(p["tipo"], p["ini"], p["fin"]) for p in ps if p["ini"] <= a < p["fin"]]})')
        for a, b in zip(ps, ps[1:]):
            esperar(MP.firma(a) != MP.firma(b), f"{que}: «{a['tipo']}» y «{b['tipo']}» ({b['ini']:.1f} s) se ven igual: {MP.firma(a)}")
        seguidos = ''.join('l' if p['tipo'] == 'limpio' else '-' for p in ps)
        esperar(seguidos.count('l') <= max(1, len(ps) * 0.25) and 'lll' not in seguidos, f'{que}: demasiados planos solo con ella: {seguidos}')
        total, limpios = total + len(ps), limpios + seguidos.count('l')
        for p in ps:
            for f in (q for b in p.get('bloques') or [] for q in enumerate(b['filas'])):
                i, r = f
                if (r.get('tipo') or ('fina' if i % 2 else 'sans')) == 'fina':
                    esperar(any(MP._pl(w.strip('¿?¡!.,;:')) not in MP.FLOJAS for w in r['texto'].split()), f"{que}: «{r['texto']}» en grande no dice nada")
        luces = [MP._luz(p) for p in ps if p['tipo'] == 'estampa']
        esperar(not any(a == b == c for a, b, c in zip(luces, luces[1:], luces[2:])), f'{que}: tres estampas con la misma pared: {luces}')
        if pl['fin'] > 8:
            esperar(ps[-1]['tipo'] == 'cierre', f'{que}: acaba en seco')
    return f'como mucho {peor:.1f} s sin un cambio · {100 * limpios / total:.0f} % de planos limpios'


# de qué va cada texto, qué se tiene que ver además y qué palabra no puede salir en grande
SE_VE = {'casa': ('casa', {'ubicacion', 'recibo', 'firma', 'regalo'}, 'casa'), 'comida': ('pizza', {'trigo', 'cronometro', 'receta'}, 'pizza'), 'negocio': ('grafico', {'hucha'}, 'mendoza'), 'ingles': ('cafe', {'bombilla', 'caja_fuerte'}, 'collins'),
         'puentes': (None, {'puente', 'balanza', 'libro', 'estudio'}, None), 'corto': ('movil', set(), None), 'sinpunto': ('barra', {'abrazo'}, 'gimnasio')}


@caso('Montaje')
def se_ve_de_que_va_el_video_y_cada_cosa_que_se_nombra():
    """Un vídeo sobre comprar una casa enseña una casa antes de los 5 s, y la ubicación, los gastos, el contrato… cuando se dicen (2026-12-25)."""
    import montaje_pro as MP
    hay = {}
    for n, letra, _c, pl in _planes(caras=(0.085,)):
        ps, que, (tema, cosas, fin) = pl['planos'], f'{n} {letra}', SE_VE[n]
        vistos = [(p.get('objeto_id') or p['tipo'], p['ini']) for p in ps if p.get('objeto_id') or p['tipo'] in MP.EN_3D.values()]
        if tema:
            esperar(any(o == tema and t < MP.ABRE_S for o, t in vistos), f'{que}: a los 5 s aún no se ve «{tema}»: {vistos[:4]}')
            esperar(ps[-1]['tipo'] != 'cierre' or ps[-1].get('objeto_id') == tema, f"{que}: el cierre lleva «{ps[-1].get('objeto_id')}», no «{tema}»")
        hay.setdefault(n, set()).update(o for o, _t in vistos)
        for a, b in ((a, b) for i, a in enumerate(vistos) for b in vistos[i + 1:]):
            esperar(a[0] != b[0] or b[1] - a[1] > 5 or b[1] >= ps[-1]['ini'], f'{que}: «{a[0]}» sale dos veces casi seguidas')
        for p in ps:
            c = p.get('clave')
            if isinstance(c, dict) and '?' not in c['texto'] and len(c['texto'].split()) < 3:
                esperar(not all(MP._pl(w) in MP.MUDAS or MP._pl(w) in MP.FLOJAS for w in c['texto'].split()), f"{que}: «{c['texto']}» sola no dice nada")
        if fin and ps[-1]['tipo'] == 'cierre':
            t = MP._pl(' '.join(x['texto'] for x in ps[-1]['lineas']))
            esperar(fin in t and 'palabra' not in t, f'{que}: el cierre dice «{t}»')
    for n, (_t, cosas, _f) in SE_VE.items():
        esperar(not cosas or len(cosas & hay[n]) >= max(1, len(cosas) - 1), f'{n}: se nombran {sorted(cosas)} y solo se ven {sorted(hay[n])}')
    return ' · '.join(f'{n}: {len(v)}' for n, v in hay.items()) + ' dibujos distintos'


@caso('Montaje')
def los_silencios_se_cortan_y_la_voz_sigue_con_su_imagen():
    import montaje_pro as MP
    ps, d = _voz(TEXTOS['casa'][1])
    for p in ps[12:]:
        p['start'], p['end'] = p['start'] + 3.0, p['end'] + 3.0
    tr = MP.cortar(ps, d + 3.0)
    esperar(len(tr) >= 2 and tr[-1]['t1'] < d - 0.3, f'la pausa de 3 s sigue ahí: {tr}')
    esperar(all(abs(a['t1'] - b['t0']) < 1e-6 for a, b in zip(tr, tr[1:])), 'hay huecos entre tramos')
    esperar(all(abs(x['t0'] * 30 - round(x['t0'] * 30)) < 1e-2 for x in tr), 'un corte cae entre dos cuadros')
    for p in ps:
        t = MP.al_montaje(tr, p['start'])
        esperar(abs(MP.segundo_del_video(tr, t + 1e-4) - p['start']) < 0.03, f"«{p['word']}» no casa con su imagen")
    return f'{len(tr)} tramos'


@caso('Montaje')
def el_momento_grande_va_sin_voz_y_lo_de_detras_se_corre():
    import montaje_pro as MP
    pl = next(p for n, l, c, p in _planes(['puentes']) if any(x['tipo'] == 'puente' for x in p['planos']))
    p = next(x for x in pl['planos'] if x['tipo'] == 'puente')
    mudos = [t for t in pl['tramos'] if t.get('vel', 1) != 1]
    esperar(abs(sum(t['t1'] - t['t0'] for t in mudos if t['t1'] <= p['fin'] + 1e-3) - 2.5) < 0.02, f'el hueco no mide 2,5 s: {mudos}')
    esperar(len(p['tramos']) == 5 and p['tramos'] == sorted(p['tramos']) and p['tramos'][-1] < p['remate'] < p['fin'], f'los tramos del puente: {p}')
    voz = [w for w in pl['palabras'] if p['vuelo'] + 0.2 < w['start'] < p['fin'] - 0.02]
    esperar(not voz, f'hay voz en el hueco: {voz}')
    return 'hueco de 2,5 s'


@caso('Montaje')
def solo_se_montan_los_videos_que_dan_para_ello_y_esta_apagado():
    import montaje_pro as MP
    ps, v = _voz(TEXTOS['casa'][1])[0], {'ancho': 1080, 'alto': 1920}
    esperar(MP.conviene(v, {'persona': 0.9}, 30, ps) == '', 'un vídeo normal no vale')
    for med, m, d, p in ((dict(ancho=1920, alto=1080), {}, 30, ps), (v, {'persona': 0.2}, 30, ps), (v, None, 200, ps), (v, None, 30, ps[:3]), (v, {'tipo': 'evento'}, 30, ps),
                         (v, {'momentos': [{'ini': 0, 'fin': 9, 'caras': [[0, 0, 1, 1], [0, 0, 1, 1]]}]}, 30, ps)):
        esperar(MP.conviene(med, m, d, p), f'debería decir que no: {med} {m} {d}')
    viejo = os.environ.pop('CC_MONTAJE', None)
    try:
        import ajustes_ui
        with parches((ajustes_ui, 'leer_prefs', lambda *a, **k: {})):
            esperar(MP.encendido() is False, 'de fábrica está encendido')
    finally:
        if viejo is not None:
            os.environ['CC_MONTAJE'] = viejo
    return '6 vídeos rechazados con su motivo'


@caso('Montaje')
def apagado_o_sin_sus_archivos_se_graba_lo_de_siempre():
    """La 6.14 lo lleva apagado: «Todo por ti» y las tres propuestas no pueden ni enterarse, tampoco si falta un archivo del montaje."""
    import ajustes_ui
    import montaje_obra as MO
    import montaje_pro as MP
    import propuestas_obra as PO

    class Sigue(Exception):
        pass

    def llega(*fuera):
        """¿Hasta dónde llega montar()? Lo primero que hace el camino de siempre es crear su carpeta."""
        pasa = []

        def montado(*a, **k):
            pasa.append('planos')
            raise MO.NoVale('prueba')

        def carpeta(*a, **k):
            raise Sigue()
        guardados = {m: sys.modules.get(m) for m in fuera}
        for m in fuera:
            sys.modules[m] = None                                            # (import → ImportError, como si el archivo no estuviera)
        try:
            with parches((MO, 'montar_propuesta', montado), (MO, 'contar', lambda *a: None), (PO, '_registrar', lambda *a: pasa.append('registro')), (pathlib.Path, 'mkdir', carpeta)):
                PO.montar('v.mp4', [], 5.0, {'estilo': 'Kinetic'}, {}, 'es', pathlib.Path('no_existe') / 's.mp4', pathlib.Path('no_existe') / 't')
        except Sigue:
            pasa.append('lo de siempre')
        finally:
            for m, x in guardados.items():
                if x is None:
                    sys.modules.pop(m, None)
                else:
                    sys.modules[m] = x
        return pasa
    viejo = os.environ.pop('CC_MONTAJE', None)
    try:
        for prefs in ({}, {'pro_montaje': False}, {'pro_montaje': 'true'}, {'pro_montaje': None}):
            with parches((ajustes_ui, 'leer_prefs', lambda *a, p=prefs, **k: dict(p))):
                r, sin = llega(), llega('montaje_pro')
                esperar(r == ['lo de siempre'], f'apagado ({prefs}) hace otra cosa: {r}')
                esperar(sin == ['registro', 'lo de siempre'], f'sin montaje_pro.py: {sin}')
        with parches((ajustes_ui, 'leer_prefs', lambda *a, **k: {MP.PREF: True})):
            r, sin = llega(), llega('montaje_obra')
            esperar(r == ['planos', 'lo de siempre'], f'encendido no prueba los planos: {r}')
            esperar(sin == ['registro', 'lo de siempre'], f'encendido y sin montaje_obra.py: {sin}')
    finally:
        if viejo is not None:
            os.environ['CC_MONTAJE'] = viejo
    raiz = pathlib.Path(__file__).resolve().parents[1]
    usan = [f.name for f in raiz.glob('*.py') if 'pro_montaje' in f.read_text(encoding='utf-8', errors='replace') and f.name != 'montaje_pro.py']
    esperar(not usan, f'alguien más enciende o enseña el montaje: {usan}')
    return 'apagado, sin archivos y encendido'


@caso('Montaje')
def los_planos_reciben_la_voz_y_cada_uno_sabe_sus_capas():
    import montaje_obra as MO
    import montaje_pro as MP
    pl = next(p for _n, _l, _c, p in _planes(['negocio']))
    q = MO._props(pl, {'ancho': 1080, 'alto': 1920}, MO.CALIDADES['ligera'])['plan']
    esperar('palabras' not in q and len(q['voz']) == len(pl['palabras']) and q['voz'][3][0] == 'Carlos', f"la voz no llega a los planos: {q['voz'][:4]}")
    json.dumps(q)
    esperar(set(MO.CAPAS_DE) == set(MP.TIPOS), f'tipos sin capas: {set(MP.TIPOS) ^ set(MO.CAPAS_DE)}')
    for n in range(1, 10):
        for t in MP.TIPOS:
            cs = MO.capas_de({'estilo': n}, {'tipo': t})
            esperar(list(cs) == [x for x in MO._T if x in cs] and cs[-1] == 'acabado', f'Estilo {n}, {t}: capas desordenadas {cs}')
    esperar('motions' in MO.capas_de({'estilo': 3}, {'tipo': 'limpio'}) and 'motions' not in MO.capas_de({'estilo': 2}, {'tipo': 'limpio'}), 'la selección del Estilo 3 no va en su capa')
    return f'{len(MP.TIPOS)} tipos × 9 estilos'


@caso('Montaje')
def el_fondo_sin_la_persona_sale_del_propio_video_o_no_sale():
    import montaje_placa as PL
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    W, H, n = 540, 960, 26
    az = np.random.default_rng(5)
    grande = Image.fromarray(az.integers(40, 215, (60, 40, 3), np.uint8)).resize((W + 120, H + 120), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(grande)
    for i in range(60):
        x, y = int(az.integers(0, W + 60)), int(az.integers(0, H + 60))
        d.rectangle((x, y, x + int(az.integers(8, 60)), y + int(az.integers(8, 60))), outline=tuple(int(v) for v in az.integers(0, 255, 3)), width=3)

    def video(dir_, quieto):
        for x in ('cuadros', 'alfa'):
            (dir_ / x).mkdir(parents=True)
        for i in range(n):
            dx, dy = 60 + 0.9 * i, 60 - 0.6 * i                               # (la cámara deriva, con fracciones de píxel)
            im = grande.transform((W, H), Image.AFFINE, (1, 0, dx, 0, 1, dy), Image.BICUBIC) if quieto else Image.fromarray(az.integers(0, 255, (H // 40, W // 40, 3), np.uint8)).resize((W, H), Image.BICUBIC)
            al = Image.new('L', (W, H), 0)
            x = 130 + 9 * i
            for q, c in ((im, (225, 30, 35)), (al, 255)):
                ImageDraw.Draw(q).ellipse((x, 330, x + 170, 940), fill=c)
            im.save(dir_ / 'cuadros' / f'{i:04d}.jpg', quality=95)
            al.save(dir_ / 'alfa' / f'{i:04d}.png')
        return {'persona': 'alfa', 'fondo': 'cuadros', 'crudo': True, 'persona_vista': True, 'total': n, 'ancho': W, 'alto': H, 'tiempos': [round(i / 30, 4) for i in range(n)]}
    with tempfile.TemporaryDirectory(prefix='cc_placa_') as t:
        bueno, malo = pathlib.Path(t) / 'a', pathlib.Path(t) / 'b'
        m = PL._placa(video(bueno, True), bueno) or {}                         # (sin la red de placa(): si algo revienta, que se vea; en GitHub fallaba sin decir por qué)
        d = (bueno / 'placa.json').read_text(encoding='utf-8')[:300] if (bueno / 'placa.json').is_file() else 'sin placa.json'
        esperar(m.get('placa') == 'placa.png' and len(m['placa_m']) == n, f'no saca el fondo de un vídeo con la cámara casi quieta: {d}')
        p = np.asarray(Image.open(bueno / 'placa.png')).astype(np.float32)
        ref = np.asarray(grande.transform((W, H), Image.AFFINE, (1, 0, 60 + 0.9 * (n // 2), 0, 1, 60 - 0.6 * (n // 2)), Image.BICUBIC), np.float32)
        v = p[..., 3] > 0
        dif = float(np.abs(p[..., :3] - ref)[v].mean())
        esperar(v.mean() > 0.85 and dif < 6, f'el fondo no es el de verdad: visto {v.mean():.2f}, diferencia {dif:.1f}')
        a, b, c, e, f, g = m['placa_m'][0][:6]
        esperar(abs(a - 1) < 0.004 and abs(c * W + 0.9 * (n // 2)) < 1.0 and abs(g * H + 0.6 * (n // 2)) < 1.0, f'el primer cuadro no se coloca en su sitio: {c * W:.2f} y {g * H:.2f} px')
        otro = video(malo, False)
        esperar(PL.placa(otro, malo) == otro, 'se inventa un fondo cuando todo cambia')
    return f'diferencia con el fondo de verdad: {dif:.1f} de 255'


@caso('Montaje')
def si_la_entrega_directa_falla_se_graba_por_el_camino_de_siempre():
    import montaje_obra as MO
    pasos = []

    def rompe(e):
        def f():
            pasos.append('directo')
            raise e
        return f
    with parches((MO, '_registrar', lambda *a: pasos.append('registro')), (MO, '_DIRECTO', {'si': True})):
        esperar(MO._con_directo(rompe(OSError('puerto ocupado')), lambda: pasos.append('viejo') or 'ok') == 'ok' and pasos == ['directo', 'registro', 'viejo'], f'no pasa al viejo: {pasos}')
        MO._con_directo(rompe(OSError()), lambda: pasos.append('viejo'))
        esperar(pasos[3:] == ['viejo'], f'lo vuelve a intentar en cada vídeo: {pasos}')
        MO._DIRECTO['si'] = True
        try:
            MO._con_directo(rompe(MO.Cortado()), lambda: pasos.append('MAL'))
            esperar(False, 'cancelar no cancela')
        except MO.Cortado:
            esperar('MAL' not in pasos, 'al cancelar vuelve a empezar por el otro camino')
    return 'falla → el de siempre; cancelado → nada'


@caso('Montaje')
def las_tres_propuestas_comparten_los_cuadros_y_la_mascara():
    import montaje_medios as MM
    import montaje_pro as MP
    for n in ('puentes', 'casa', 'comida'):
        idi, t = TEXTOS[n]
        ps, d = _voz(t)
        planes = [MP.planear(ps, d, 'Tema5', idi, propuesta=x) for x in 'ABC']
        tr = MM.amplio(planes[0]['tramos'], d)
        ts = [round(i / 29.97, 4) for i in range(int(d * 29.97))]             # (los cuadros que sacaría la primera)
        usa = [x for x in ts if any(q['src'] - 0.04 <= x <= q['src'] + q['t1'] - q['t0'] + 0.04 for q in tr)]
        for x, pl in zip('ABC', planes):
            esperar(MM.caben({'tiempos': usa}, [q for q in pl['tramos'] if q['src'] < d - 0.1]), f'{n}: a la {x} le faltan cuadros de los que sacó la A')
        esperar(not MM.caben({'tiempos': usa[:len(usa) // 2]}, planes[0]['tramos']), 'da por buenos unos cuadros a medias')
    return 'una sola vez para A, B y C'


@caso('Montaje')
def el_video_se_graba_en_trozos_que_no_dejan_huecos():
    """v6.15: y de largo parecido, para que los dos navegadores acaben a la vez: se corta donde cambia el plano solo si cambia por ahí cerca."""
    import math

    import montaje_obra as MO
    mas = 0
    for _n, _l, _c, pl in _planes(caras=(0.085,)):
        n = round(pl['fin'] * 30)
        cortes = {int(math.ceil(p['ini'] * 30 - 1e-3)) for p in pl['planos']} | {n}
        for ala_vez, tope in ((1, MO.TROZO), (2, MO.TROZO), (1, MO.TROZO // 2)):  # (con tarjeta, dos navegadores; sin ella, uno y trozos más cortos)
            t = MO.partir(pl, n, ala_vez=ala_vez, trozo=tope)
            esperar(t[0][0] == 0 and t[-1][1] == n and all(a[1] == b[0] and a[0] < a[1] for a, b in zip(t, t[1:])), f'huecos o repetidos: {t}')
            esperar(all(a in cortes or min(abs(a - c) for c in cortes) >= 0.14 * n / len(t) - 1 for a, _b in t), f'corta a mitad de un plano con un cambio al lado: {t} {sorted(cortes)}')
            largos = [b - a for a, b in t]
            esperar(max(largos) <= tope * 1.3 and max(largos) <= 1.8 * min(largos) + 2, f'un trozo enorme o descompensados: {t}')
            esperar(len(t) >= min(ala_vez, n // 60), f'un navegador se queda sin trozo: {t}')
            mas = max(mas, len(t))
    largo = MO.partir({'planos': [{'ini': 0}]}, 1800)
    esperar(largo[-1][1] == 1800 and len(largo) >= 1800 / MO.TROZO, f'un plano larguísimo no se parte: {largo}')
    return f'{mas} trozos como mucho en 25 s'


@caso('Montaje')
def los_cuadros_entregados_directos_llegan_en_orden_y_con_su_color():
    import threading
    import urllib.error
    import urllib.request

    import av
    import montaje_directo as MD
    import montaje_obra as MO
    import numpy as np
    W, H, n = 160, 288, 24
    tono = lambda i: (20 + 9 * i, 235 - 9 * i, 60 + 5 * i)

    def cuadro(i):
        x = np.zeros((H, W, 4), np.uint8)
        x[..., :3], x[..., 3] = tono(i), 255
        x[:H // 4] = (250, 250, 250, 255)                                    # (arriba, blanco: así se ve si llega del revés)
        return x

    def pide(url, b):
        return urllib.request.urlopen(urllib.request.Request(url, data=b, method='POST', headers={'Content-Type': 'text/plain'}), timeout=20).status
    q = {'crf': 12, 'preset': 'veryfast'}
    with tempfile.TemporaryDirectory(prefix='cc_directo_') as d:
        sal, capa = pathlib.Path(d) / 'v.mp4', pathlib.Path(d) / 'c.mov'
        cintas = {(0, 0): MD.Cinta(100, n, lambda: MO._h264(sal, W, H, 30, q), MO._mete), (1, 0): MD.Cinta(0, n, lambda: (*MO._codificador(capa, W, H, 30, True), True), MO._mete)}
        with MD.Recibe(W, H, cintas) as r:
            for url, b in ((r.url[:-3] + 'xyz/0?n=100', cuadro(0)), (r.url + '/7?n=100', cuadro(0)), (r.url + '/0?n=100', cuadro(0)[:4])):
                try:
                    pide(url, b.tobytes())
                    esperar(False, f'acepta lo que no debe: {url[-12:]}')
                except urllib.error.HTTPError as e:
                    esperar(e.code == 404, f'contesta {e.code}')
                except (ConnectionError, urllib.error.URLError):              # (cuelga sin leer el resto: también es decir que no)
                    pass
            orden = [i + (1 if i % 2 == 0 else -1) for i in range(n)]         # (dos pestañas: 1, 0, 3, 2, 5, 4…)

            def pestana(k):
                for i in orden[k::2]:
                    pide(f'{r.url}/0?n={100 + i}&c=0&v=1', cuadro(i)[::-1].tobytes())
                    pide(f'{r.url}/1?n={i}&c=0&v=0', cuadro(i).tobytes())
            hs = [threading.Thread(target=pestana, args=(k,)) for k in (0, 1)]
            [h.start() for h in hs]
            [h.join(60) for h in hs]
            [c.espera(30) for c in cintas.values()]
        for f, tol in ((sal, 5), (capa, 3)):
            with av.open(str(f)) as c:
                fs = [x.to_ndarray(format='rgb24') for x in c.decode(video=0)]
            esperar(len(fs) == n, f'{f.name}: {len(fs)} cuadros de {n}')
            peor = max(float(np.abs(x[H // 2:, W // 4:-W // 4].reshape(-1, 3).mean(0) - tono(i)).max()) for i, x in enumerate(fs))
            esperar(peor <= tol, f'{f.name}: el color se va {peor:.1f} de 255 (o el orden)')
            esperar(fs[3][10].mean() > 235, f'{f.name}: llega del revés')
        rota = {(0, 0): MD.Cinta(0, 5, lambda: MO._h264(pathlib.Path(d) / 'x.mp4', W, H, 30, q), MO._mete)}
        with MD.Recibe(W, H, rota) as r:
            pide(f'{r.url}/0?n=0', cuadro(0).tobytes())
            try:
                rota[(0, 0)].corta()
                rota[(0, 0)].espera(5)
                esperar(False, 'un vídeo a medias pasa por bueno')
            except RuntimeError:
                pass
    return f'{n} cuadros desordenados, en vídeo y en capa'


@caso('Montaje')
def los_cuadros_que_llegan_ya_en_yuv_salen_con_su_color_y_del_derecho():
    """v6.15: la página manda el vídeo final en YUV 4:2:0 (entrega.ts), una matriz de alto × 3/2 filas que se codifica tal cual: ni otro tamaño, ni del revés, ni con otro color."""
    import urllib.error
    import urllib.request

    import av
    import montaje_directo as MD
    import montaje_obra as MO
    import numpy as np
    from av.video.reformatter import ColorRange, Colorspace
    W, H, n = 160, 288, 12
    tono = lambda i: (200 - 12 * i, 40 + 14 * i, 90 + 6 * i)

    def yuv(i):
        x = np.full((H, W, 3), tono(i), np.uint8)
        x[:H // 4] = 250                                                     # (arriba, blanco)
        return av.VideoFrame.from_ndarray(x, format='rgb24').reformat(format='yuv420p', dst_colorspace=Colorspace.ITU709, dst_color_range=ColorRange.MPEG).to_ndarray()

    def pide(url, b):
        return urllib.request.urlopen(urllib.request.Request(url, data=b, method='POST', headers={'Content-Type': 'text/plain'}), timeout=20).status
    with tempfile.TemporaryDirectory(prefix='cc_yuv_') as d:
        sal = pathlib.Path(d) / 'v.mp4'
        cinta = MD.Cinta(40, n, lambda: MO._h264(sal, W, H, 30, {'crf': 12, 'preset': 'veryfast'}), MO._mete)
        with MD.Recibe(W, H, {(0, 0): cinta}) as r:
            for cola, b in (('&f=yuv', bytes(W * H * 4)), ('', yuv(0).tobytes())):      # (de un tamaño que no es el que dice)
                try:
                    pide(f'{r.url}/0?n=40&c=0{cola}', b)
                    esperar(False, f'acepta un cuadro de otro tamaño «{cola}»')
                except urllib.error.HTTPError as e:
                    esperar(e.code == 404, f'contesta {e.code}')
                except (ConnectionError, urllib.error.URLError):
                    pass
            esperar(yuv(0).shape == (H * 3 // 2, W), f'{yuv(0).shape}')
            for i in range(n):
                pide(f'{r.url}/0?n={40 + i}&c=0&f=yuv', yuv(i).tobytes())
            cinta.espera(30)
        with av.open(str(sal)) as c:
            s = c.streams.video[0].codec_context
            esperar((int(s.colorspace), int(s.color_range), int(s.color_primaries), int(s.color_trc)) == (1, 1, 1, 1), 'el archivo no dice que es BT.709 de rango limitado')
            fs = [x.to_ndarray(format='rgb24') for x in c.decode(video=0)]
    esperar(len(fs) == n, f'{len(fs)} cuadros de {n}')
    peor = max(float(np.abs(x[H // 2:, W // 4:-W // 4].reshape(-1, 3).mean(0) - tono(i)).max()) for i, x in enumerate(fs))
    esperar(peor <= 4, f'el color se va {peor:.1f} de 255 (o el orden)')
    esperar(fs[3][10].mean() > 240 and fs[3][-10].mean() < 200, 'llega del revés')
    return f'{n} cuadros, el color se va {peor:.1f} de 255 como mucho'


@caso('Montaje')
def la_musica_del_montaje_va_sola_en_su_pista_y_sumada_da_la_mezcla():
    """v6.15: con la decisión de «Todo por ti» suena la música del estilo, sola en la A4; con «sin sonido» no hay música ni efectos. Y las pistas sumadas son el MP4."""
    import wave

    import montaje_obra as MO
    import montaje_pro as MP
    import musica_propia
    import numpy as np
    import sonido_musica
    import sonido_skill as SK
    ps, dur = _voz(TEXTOS['corto'][1] + ' ' + TEXTOS['puentes'][1])
    plan = MP.planear(ps, dur, 'Tema8', 'es', propuesta='B', mirada={'momentos': [{'ini': 0, 'fin': 99, 'plano': 'medio', 'caras': [[0.3, 0.1, 0.7, 0.35]]}]})
    n = int(dur * SK.SR)
    t, voz, azar = np.arange(n) / SK.SR, np.zeros(n, np.float32), np.random.default_rng(5)
    for p in ps:                                                              # (una «voz»: un tono con armónicos y algo de aire en cada palabra)
        a, b = int(p['start'] * SK.SR), int(p['end'] * SK.SR)
        voz[a:b] += (sum(np.sin(2 * np.pi * 140 * k * t[a:b]) / k for k in range(1, 9)) * 0.10 + 0.02 * azar.standard_normal(b - a)) * np.hanning(b - a)
    leer = lambda f: SK.leer_audio(str(f))
    with tempfile.TemporaryDirectory(prefix='cc_musica_') as d, parches((musica_propia, 'trae_musica', lambda *_a: False), (sonido_musica, 'activa', lambda *_a: True)):
        d = pathlib.Path(d)
        SK._escribir_wav(d / 'voz.wav', np.stack([voz, voz]))
        van = {}
        for sonido in ('normal', 'nada'):                                     # (por donde pasa de verdad: montar_propuesta decide qué se le da a montar)
            pide = {}
            with parches((MO, 'montar', lambda *_a, **k: pide.update(k) or {'medios': {}, 'sonido': {}, 'calidad': 'alta'}), (MP, 'conviene', lambda *_a: ''), (MP, 'planear', lambda *_a, **_k: plan), (MO, 'disponible', lambda: True),
                         (__import__('render_sin_resolve'), 'medir_video', lambda *_a: {'ancho': 1080, 'alto': 1920, 'duracion': dur})):
                MO.montar_propuesta(d / 'voz.wav', ps, dur, {'estilo': 'Tema8', 'sonido': sonido, 'energia': 0.6, 'seriedad': 0.2}, None, 'es', d / 'x.mp4', d / sonido)
            son = MO.sonido(d / 'voz.wav', plan, d / sonido, 8, 30, pide['con_sfx'], pide['musica'])
            van[sonido] = son, MO.pistas(plan, son, d / sonido)
        son, pistas = van['normal']
        suya = [p for p in pistas if p['pista'] == 'A4']
        esperar(len(suya) == 1 and suya[0]['nombre'] == 'Musica', f'{[(p["pista"], p["nombre"]) for p in pistas]}')
        with wave.open(suya[0]['archivo']) as f:
            esperar((f.getsampwidth(), f.getframerate(), f.getnchannels()) == (3, 48000, 2) and abs(f.getnframes() / 48000 - plan['fin']) < 0.05, f'{f.getparams()} para {plan["fin"]} s')
        banda = leer(suya[0]['archivo'])
        esperar(np.sqrt((banda ** 2).mean()) > 1e-3, 'la pista de la música está en silencio')
        mezcla = leer(son['mezcla'])
        suma = np.zeros_like(mezcla)
        for p in pistas:
            x, k = leer(p['archivo']), round(round(p['ini'] * 30) * SK.SR / 30)   # (como la pone un editor: en su cuadro)
            q = min(x.shape[1], suma.shape[1] - k)
            suma[:, k:k + q] += x[:, :q]
        esperar(np.abs(suma - mezcla).max() < 2e-3, f'las pistas sumadas no son la mezcla: {np.abs(suma - mezcla).max():.4f}')
        esperar([p['pista'] for p in van['nada'][1]] == ['A1'], f'«sin sonido» lleva {[(p["pista"], p["nombre"]) for p in van["nada"][1]]}')
    return f'{len(pistas)} pistas; la música, {20 * np.log10(np.sqrt((banda ** 2).mean())):.0f} dB de media'


@caso('Montaje')
def con_un_paquete_sin_el_montaje_sigue_la_edicion_pro_de_siempre():
    import montaje_obra as MO
    with tempfile.TemporaryDirectory(prefix='cc_paquete_') as d:
        f = pathlib.Path(d) / 'bundle.js'
        esperar(MO._la_trae(d) is False, 'sin paquete dice que sí')
        f.write_text('({ id: "Tira" })', encoding='utf-8')
        esperar(MO._la_trae(d) is False, 'un paquete viejo dice que sí')
        f.write_text('({ id: "Tira" }), ({ id: "Montaje", component: x })', encoding='utf-8')
        os.utime(f, (1, 1))
        esperar(MO._la_trae(d) is True, 'el paquete nuevo dice que no')
    return 'viejo no, nuevo sí'


@caso('Montaje')
def el_encuadre_que_va_al_editor_no_depende_de_la_resolucion_del_video():
    import montaje_obra as MO
    esperar(MO.medidas({'ancho': 1080, 'alto': 1920}) == (1080, 1920) and MO.medidas({'ancho': 2160, 'alto': 3840}) == (1080, 1920), 'un 4K vertical no sale a 1080×1920')
    esperar(MO.medidas({'ancho': 1080, 'alto': 2340}) == (1080, 2340) and MO.medidas({'ancho': 1920, 'alto': 1080}) == (1920, 1080), 'no respeta la forma del vídeo')
    cams = [{'t': i / 30, 's': 1.4 + i * 0.01, 'cx': 600, 'cy': 900} for i in range(20)]
    a, b = (MO._claves(cams, {'ancho': w, 'alto': h}) for w, h in ((1080, 1920), (2160, 3840)))
    esperar(a == b, f'el mismo encuadre sale distinto en 4K: {a[0]} {b[0]}')
    esperar(len(a) == 2 and abs(a[0]['x'] - (540 - 600) * 1.4) < 0.2, f'un zoom recto son dos claves: {a}')
    c = MO._claves(cams, {'ancho': 1080, 'alto': 1920}, 2 / 3)
    esperar(abs(c[0]['x'] - a[0]['x'] * 2 / 3) < 0.2 and c[0]['escala'] == a[0]['escala'], 'en la versión ligera el movimiento no encoge con el cuadro')
    k = MO._claves(cams, {'ancho': 1080, 'alto': 1920}, 1.0, 0.5)
    esperar(len(k) == 2 and k[0]['escala'] == 70.0 and k[0]['x'] == a[0]['x'], f'con el original en 4K la escala no se parte por dos: {k[0]}')
    return '2 claves por zoom'


@caso('Montaje')
def el_tope_del_sonido_vale_tambien_en_el_altavoz_del_movil():
    import montaje_obra as MO
    import numpy as np
    t = np.arange(48000 * 2) / 48000
    x = np.stack([np.sin(2 * np.pi * 997 * t), np.sin(2 * np.pi * 997 * t)]).astype(np.float32) * np.linspace(0.2, 1.3, len(t), dtype=np.float32)
    y = x * MO.limita(x)
    mono = 20 * np.log10(np.abs(0.70710678 * (y[0] + y[1])).max())
    esperar(mono <= -0.95, f'sumando los dos canales llega a {mono:.2f} dB')
    esperar(np.allclose(MO.limita(x * 0.1), 1.0), 'toca lo que no se pasa')
    return f'{mono:.2f} dB en mono'


@caso('Montaje')
def los_planos_se_arman_y_se_mueven_sin_errores_en_los_nueve_estilos():
    import edicion_pro_remotion as RM
    raiz = pathlib.Path(__file__).resolve().parents[1] / 'remotion'
    if not (raiz / 'node_modules' / 'esbuild').is_dir() or not RM._node():
        return 'sin las librerías de desarrollo: no se prueba'
    casos = []
    for vertical, caras, forma in ((True, (0.085, 0.27), (1080, 1920)), (False, (0.24,), (1920, 1080))):
        for n, letra, c, pl in _planes(vertical=vertical, caras=caras):
            con_prof = len(casos) % 2 == 1                                    # (la mitad, con la profundidad del fondo puesta)
            for p in pl['planos']:
                if con_prof and p['tipo'] in ('limpio', 'vertigo', 'objeto', 'cifra'):
                    p['prof'] = {'uso': 'entre' if p['tipo'] != 'limpio' else 'camara' if p.get('quieto') else 'desenfoque', 'fuerza': 0.6}
                if p['tipo'] == 'objeto':
                    p['objeto'] = {'carpeta': 'o', 'total': 60, 'fps': 30, 'desde': p['ini'], 'prop': 1}
            casos.append({'nombre': f'{n}-{letra}-{c}', 'plan': pl, 'medios': {'ancho': forma[0], 'alto': forma[1], 'fps': 30, 'total': 100, 'tramos': pl['tramos'], **({'prof': 'prof', 'prof_persona': [0.87] * 100} if con_prof else {}), 'punto': {'x': forma[0] * 0.55, 'y': forma[1] * (0.255 if c < 0.2 else 0.15)}}})
    with tempfile.TemporaryDirectory(prefix='cc_seco_') as d:
        f = pathlib.Path(d) / 'planes.json'
        f.write_text(json.dumps(casos), encoding='utf-8')
        r = subprocess.run([RM._node(), str(pathlib.Path(__file__).with_name('montaje_seco.mjs')), str(f)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0) if sys.platform == 'win32' else 0)
        try:
            j = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            esperar(False, f'no contestó: {(r.stdout + r.stderr)[-400:]}')
    esperar(not j['fallos'], f"fallos: {j['fallos'][:3]}")
    malos = {k: v for k, v in j['texto'].items() if v[0] > 0.004 * j['letras']}
    esperar(not malos, f'texto fuera de sitio: {malos}')
    return f"{len(casos)} planes × 9 estilos · {j['momentos']} momentos"
