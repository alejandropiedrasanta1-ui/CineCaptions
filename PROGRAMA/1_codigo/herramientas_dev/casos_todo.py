# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/casos_todo.py — las pruebas de «Todo por ti» (grupo «Todo por ti» de simular_equipos.py, que las importa al final).
"""La decisión, la mirada, el repaso, la lectura de los captions, las tres propuestas y su cola (tema `todo-por-ti`). Nada de Resolve, ni de Remotion, ni de modelos."""
import contextlib
import importlib
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import threading
import time
import types

if __name__ == '__main__':                       # también sueltas:  $PY 1_codigo/herramientas_dev/casos_todo.py [parte del nombre] [--veces 20]
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    veces = int(sys.argv.pop(sys.argv.index('--veces') + 1)) if '--veces' in sys.argv else 1
    sys.argv = [sys.argv[0], *([a for a in sys.argv[1:] if a != '--veces'] or ['Todo por ti'])]
    import simular_equipos as _todas
    import casos_todo  # noqa: F401
    _todas.CASOS[:] = [c for c in _todas.CASOS if c[0] == 'Todo por ti'] * veces                      # (una carrera entre hilos solo se ve repitiendo)
    sys.exit(_todas.main())

_P = sys.modules['__main__'] if hasattr(sys.modules['__main__'], 'CASOS') else sys.modules['simular_equipos']
caso, esperar, parches = _P.caso, _P.esperar, _P.parches
CODIGO, RAIZ, _pro_de_mentira, principal = _P.CODIGO, _P.RAIZ, _P._pro_de_mentira, _P.principal
import ajustes_ui  # noqa: E402
import ia_texto  # noqa: E402


GUIONES = {
    'negocio': 'El ochenta por ciento de los negocios cierra antes de cinco años. Te doy tres errores que cometí. Primero, no separar tu dinero del de la empresa. Tu negocio crece si mides tus ventas.',
    'casa': 'Mira esta casa. Tiene tres habitaciones, dos baños y una cocina abierta. La terraza tiene vista. Cuesta doscientos mil dólares. Escríbenos y agenda tu visita.',
    'boda': 'Hoy nos casamos. Cuando te vi caminar hacia el altar supe que toda mi vida era para llegar aquí. Prometo cuidarte y elegirte siempre. Te amo.',
    'anuncio': '¡Hoy estrenamos la hamburguesa doble con queso! Papas gratis. ¡Solo este fin de semana al dos por uno! Ven a nuestro restaurante o pide por WhatsApp.',
    'duelo': 'Perdí a mi padre cuando tenía doce años. Mi madre trabajaba de noche en un hospital. El día que me gradué ella ya no estaba. Este título es de los dos.',
    'humor': 'Cuando tu suegra dice que solo viene a tomar café y trae maletas. Jajaja, no, no. Yo ya estaba buscando hotel. ¡Trajo hasta la licuadora!',
    'tutorial': 'Te enseño a quitar el fondo de una foto en tu celular en tres pasos. Primero abre la aplicación y selecciona la imagen. Segundo, toca copiar y pégala.',
    'fiesta': '¡Llegó el gran día! Valeria cumple quince años y esta noche hay fiesta. Vals con sus chambelanes y música en vivo. ¡Que empiece el baile!',
    'noticia': 'El gobierno anunció que el precio de la gasolina subirá el lunes. Según el ministerio, la medida afecta a millones de conductores. El congreso votará la ley.'}


def _dichas(texto, paso=0.4):
    return [{'word': w, 'start': round(k * paso, 2), 'end': round(k * paso + 0.8 * paso, 2)} for k, w in enumerate(texto.split())]


class _TallerDeMentira:
    """Hace de propuestas_obra sin otro proceso: `pedidos` apunta lo que le encargan; `espera` (un Event) lo tiene grabando hasta que se suelte."""
    pedidos, espera = [], None

    def __init__(self, buzon, suave=False):
        self.suave, self.corto = suave, threading.Event()

    def hacer(self, t, decir):
        _TallerDeMentira.pedidos.append((t['modo'], t['letra'], self.suave))
        decir({'p': 0.5, 't': 'Grabando…'})
        while t['modo'] == 'entera' and self.espera is not None and not self.espera.is_set() and not self.corto.is_set():
            time.sleep(0.01)
        if self.corto.is_set():
            return {'ok': False, 'muerto': True}
        if t['modo'] == 'muestra':
            return {'ok': True, 'clip': t['salida'], 'portada': t['portada']}
        return {'ok': True, 'ruta': f"{t['base']}/Propuesta {t['letra']}/1 Video final/Propuesta {t['letra']}.mp4", 'carpeta': f"{t['base']}/Propuesta {t['letra']}", 'faltan': [], 'sin': ['kit']}

    def despedir(self):
        pass

    def matar(self):
        self.corto.set()


def _hasta_que(que, s=8.0):
    fin = time.time() + s
    while time.time() < fin:
        if que():
            return True
        time.sleep(0.01)
    return False


@contextlib.contextmanager
def _todo_de_mentira(preguntar=None, marcas=None, tarjeta=False):
    """todo_por_ti con sus archivos y las preferencias en una carpeta temporal, sin leer ningún video y con la IA de `preguntar(modo, datos)` (None = no hay)."""
    import archivos_seguros
    import posiciones_pro
    import propuestas
    import todo_por_ti as TT
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_todo_'))
    prefs = casa / 'preferencias.json'

    def pregunta(modo, datos, *_a, **_k):
        return preguntar(modo, datos() if callable(datos) else datos) if preguntar else None
    try:
        archivos_seguros.escribir_json(prefs, {'go_pack': 'VIRAL', 'plantilla': 'VIRAL', 'go_edicion_pro': False, 'go_edicion_pro_estilos': ['Tema4'], 'pro_emojis': False,
                                               'pro_estilos': {'gancho': {'v': 'lima', 'c': {}}}, 'go_todo_por_ti': True})
        with parches((ajustes_ui, 'PREFS', prefs), (TT, 'ARCHIVO', casa / 'todo_por_ti.json'), (ia_texto, 'preguntar', pregunta), (TT, '_con_tarjeta', lambda: tarjeta),
                     (posiciones_pro, 'leer', lambda ruta: marcas or {}), (ia_texto, 'liberar', lambda *a, **k: None), (ia_texto, 'devolver', lambda *a: None),
                     (propuestas, 'CASA', casa / 'propuestas'), (propuestas, 'VIDEOS', casa / 'Videos'), (propuestas, '_Obrero', _TallerDeMentira), (propuestas, '_SESIONES', {}),
                     (propuestas, '_COLA', {'hilo': None, 'cedida': False, 'tarea': None}), (propuestas, 'PANTALLA', None),
                     (propuestas, '_hay_sitio', lambda *a: True), (propuestas, '_EQUIPO', {'ram': 32.0})):
            yield TT, prefs, casa
    finally:
        TT.terminar()
        _hasta_que(lambda: not any(h.name in ('guardar-propuestas', 'propuestas-cola', 'propuestas', 'parar-taller') for h in threading.enumerate()), 3.0)
        shutil.rmtree(casa, ignore_errors=True)


def _en_un_hilo(f):
    r = []

    def corre():
        try:
            r.append((f(), None))
        except BaseException as e:
            r.append((None, e))
    h = threading.Thread(target=corre)
    h.start()
    h.join(60)
    return r[0]


@caso('Todo por ti')
def decide_sin_ia_y_sin_tarjeta_como_un_editor():
    """«Que escoja»: con las palabras solas (equipo sin tarjeta ni IA) cada video sale con lo suyo, y no siempre lo mismo."""
    vale = {'negocio': 'Tema4 Referencia', 'casa': 'Tema6 Tema8', 'boda': 'Tema9 Tema8', 'anuncio': 'Tema5 Kinetic', 'duelo': 'Tema9', 'humor': 'Tema7 VIRAL', 'tutorial': 'VIRAL Referencia',
            'fiesta': 'Kinetic Tema5', 'noticia': 'Tema7 Referencia'}
    with _todo_de_mentira() as (TT, _p, _c):
        d = {k: TT.decidir('no_existe.mp4', _dichas(t), None, 'es') for k, t in GUIONES.items()}
        mal = {k: x['estilo'] for k, x in d.items() if x['estilo'] not in vale[k].split()}
        esperar(not mal, f'elige mal: {mal}')
        esperar(len({x['estilo'] for x in d.values()}) >= 6, f"siempre lo mismo: {[x['estilo'] for x in d.values()]}")
        triste, anuncio = d['duelo'], d['anuncio']
        esperar(triste['densidad'] == 'sobria' and not (triste['kit'] or triste['emojis'] or triste['gancho'] or triste['pildora']) and triste['sonido'] == 'nada', f'el testimonio triste: {triste}')
        esperar(anuncio['densidad'] == 'espectaculo' and anuncio['kit'] and anuncio['gancho'] and anuncio['sonido'] == 'fuerte', f'el anuncio: {anuncio}')
        esperar(d['humor']['emojis'] and not d['boda']['emojis'] and not d['casa']['emojis'], 'los emojis, con la broma; no en una boda ni en una casa')
        import motions_opciones
        import pro_lateral_ui as LAT
        fuera = {i for g in LAT.QUITADAS for i in LAT.ids_de(g)}
        for k, x in d.items():
            esperar(all(c in motions_opciones.CLAVES and 2 <= len(f.split()) <= 7 for c, f in x['motivos']), f"{k}: motivos {x['motivos']}")
            esperar(not fuera & set(x['motions']), f'{k}: trae de vuelta lo que el usuario quitó: {fuera & set(x["motions"])}')
        vacio = TT.decidir('no_existe.mp4', [], None, 'es')
        esperar(vacio['estilo'] and vacio['motivos'], f'sin una palabra también decide: {vacio}')


@caso('Todo por ti')
def la_ia_vota_pero_no_rompe_la_edicion():
    """La IA de texto y la que ve suman; una respuesta rara (una fiesta donde hay un duelo) no pone emojis ni luces en un testimonio."""
    loca = {'director': {'genero': 'humor', 'tono': 'divertido', 'intencion': 'celebrar', 'seriedad': 0.0, 'energia': 1.0, 'estilos': ['1', '5', '3']}, 'modelo': 'google/gemma-4-E4B-it'}
    with _todo_de_mentira(lambda modo, datos: loca if modo == 'director' else None) as (TT, _p, _c):
        d = TT.decidir('x.mp4', _dichas(GUIONES['duelo']), None, 'es', mirada={})
        esperar(d['ia'] == 'gemma4' and d['estilo'] in ('Tema9', 'Referencia', 'Tema8') and not d['emojis'] and d['densidad'] != 'espectaculo', f'{d}')
    pedidos = []

    def cuerda(modo, datos):
        pedidos.append(datos)
        return {'director': {'genero': 'viajes', 'tono': 'elegante', 'intencion': 'vender', 'seriedad': 0.3, 'energia': 0.4, 'estilos': ['6', '8', '2']}, 'modelo': 'google/gemma-4-E4B-it'} \
            if modo == 'director' else None
    vista = {'v': 1, 'fuente': 'gemma4', 'tipo': 'lugar', 'genero': 'viajes', 'ambiente': 'elegante', 'resumen': 'vistas de un hotel junto al mar', 'luz': 0.5, 'persona': 0.2, 'acento': '#2EA8FF',
             'oido': {'fuente': 'gemma4', 'energia': 0.3, 'emocion': 'tranquila', 'musica': True, 'risas': []},
             'momentos': [{'ini': 0.0, 'fin': 9.0, 't': 4.0, 'plano': 'sin_persona', 'caras': [], 'persona': None, 'huecos': {}, 'ensena': 'piscina', 'objeto': None}]}
    with _todo_de_mentira(cuerda) as (TT, _p, _c):
        d = TT.decidir('x.mp4', _dichas('Despierta aquí mañana. Reserva hoy y quédate tres noches frente al mar.'), 9.0, 'es', mirada=vista)
        esperar(d['estilo'] == 'Tema6' and d['vio'] and d['luz'] == '#2EA8FF' and d['ritmo'] == 'no', f'{d}')      # (con música debajo no se cortan las pausas)
        esperar(pedidos and 'piscina' in pedidos[0]['ficha'] and 'música' in pedidos[0]['ficha'], f'la IA de texto no supo lo que se ve: {pedidos}')


@caso('Todo por ti')
def no_cambia_las_preferencias_y_la_ventana_no_se_entera():
    """La decisión manda solo en ESE GO: los hilos de GO la ven, la ventana sigue viendo lo del usuario y en el disco no cambia ni un byte."""
    import edicion_pro as EP
    with _todo_de_mentira() as (TT, prefs, _c):
        antes = prefs.read_bytes()
        app = types.SimpleNamespace(plantilla_sel='VIRAL', _go_pack_forzado=None)
        d = TT.decidir('x.mp4', _dichas(GUIONES['fiesta']), None, 'es')
        TT.aplicar(d, app)
        ventana, (hilo, _e) = (EP.activado(), EP.tema_actual()), _en_un_hilo(lambda: (EP.activado(), EP.tema_actual(), EP.emojis_permitidos(), 'kit' in EP.encendidas()))
        esperar(ventana == (False, 'VIRAL') and hilo == (True, 'Kinetic', True, True), f'ventana {ventana} · hilo {hilo}')
        esperar(app.plantilla_sel == 'Kinetic' and TT.plantilla_del_usuario(app.plantilla_sel) == 'VIRAL', 'al guardar a mitad de GO va el estilo del usuario')
        _en_un_hilo(lambda: ajustes_ui.guardar_prefs({'pro_emojis': True, 'go_edicion_pro_estilos': ['Kinetic']}))
        esperar(prefs.read_bytes() == antes, 'un hilo de GO se llevó al disco algo prestado')
        EP.poner_activado(True, 'VIRAL')                    # (el usuario toca su interruptor mientras GO trabaja: eso sí se guarda, y solo eso)
        guardado = json.loads(prefs.read_text(encoding='utf-8'))
        esperar(guardado['go_edicion_pro_estilos'] == ['Tema4', 'VIRAL'] and guardado['go_pack'] == 'VIRAL', f'{guardado}')
        TT.terminar()
        esperar((app.plantilla_sel, app._go_pack_forzado) == ('VIRAL', None) and _en_un_hilo(EP.tema_actual)[0] == 'VIRAL', 'no devolvió lo del usuario')
        TT.recordar(d)
        u = TT.ultima()
        esperar(u['video'] == 'x.mp4' and u['estilo'] == 'Kinetic' and u['motivos'][0][0] == 'estilo' and 'mirada' not in u, f'{u}')


@caso('Todo por ti')
def cancelar_y_fallar_devuelven_lo_del_usuario():
    """Pase lo que pase: al terminar, fallar o cancelar pasa por _fin_tarea, y cancelar mientras la IA mira no deja nada puesto."""
    import queue
    M = principal()
    with _todo_de_mentira() as (TT, _p, _c):
        def app(cancelado=False):
            a = types.SimpleNamespace(plantilla_sel='VIRAL', _go_pack_forzado=None, msg_queue=queue.Queue(), _go_sin_resolve=True, _go_motivo='ajuste', _un_clic=True, _vig_nombre=None)

            def control():
                if cancelado:
                    raise SystemExit('GO cancelado.')
            a._punto_control_go = control
            return a
        a, caja = app(), types.SimpleNamespace(hilo=None, resultado=None)
        con_sfx, e = _en_un_hilo(lambda: TT.en_go(a, 'x.mp4', _dichas(GUIONES['duelo']), 'es', caja, True))
        esperar(e is None and con_sfx is False and a.plantilla_sel == 'Tema9' and TT.en_marcha(), f'{e} {a}')
        M.SubtitleApp._fin_tarea(a, False, 'falló')
        esperar(a.plantilla_sel == 'VIRAL' and TT.en_marcha() is None and ajustes_ui.leer_prefs is not TT._leer_con_capa, 'al fallar no devolvió el estilo')
        b = app(cancelado=True)
        _r, e = _en_un_hilo(lambda: TT.en_go(b, 'x.mp4', _dichas(GUIONES['fiesta']), 'es', caja, True))
        esperar(isinstance(e, SystemExit) and b.plantilla_sel == 'VIRAL' and TT.en_marcha() is None and TT.ultima()['estilo'] == 'Tema9', f'cancelar a mitad dejó algo puesto: {e}')
        with parches((TT, 'preferencias', lambda d: 1 / 0)):          # (un fallo nuestro tampoco: GO sigue con lo del usuario)
            c = app()
            r, e = _en_un_hilo(lambda: TT.en_go(c, 'x.mp4', _dichas(GUIONES['fiesta']), 'es', caja, True))
            esperar(e is None and r is True and c.plantilla_sel == 'VIRAL' and TT.en_marcha() is None, f'{e} {r}')
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    for nombre in ('_go_fin', '_go_fallo', '_go_cancelado', '_go_grabar_video', '_go_colocar_premiere'):
        cuerpo = fuente[fuente.index(f'def {nombre}('):]
        esperar('_fin_tarea(' in cuerpo[:cuerpo.index('\n    def ', 10)] or '_go_fin(' in cuerpo[:cuerpo.index('\n    def ', 10)], f'{nombre} no pasa por _fin_tarea')


@caso('Todo por ti')
def respeta_lo_marcado_a_mano():
    """Lo que el usuario marcó en Efectos › «Posición» para ESE video se enciende aunque el director no lo hubiera puesto; lo que mandó quitar del menú, no."""
    marcas = {s: {'modo': 'solo', 'ts': [2.0], 'cuando': 0.0} for s in ('detras', 'emoji', 'pildora', 'broll')}
    with _todo_de_mentira(marcas=marcas) as (TT, _p, _c):
        d = TT.decidir('x.mp4', _dichas(GUIONES['duelo']), None, 'es')
        esperar(d['a_mano'] == ['detras', 'emoji', 'pildora'] and d['detras'] and d['emojis'] and d['pildora'] and not d['kit'], f'{d}')
        p = TT.preferencias(d)
        esperar(p['pro_mascara'] == 'auto' and p['pro_emojis'] is True and p['pro_internet'] is False and 'acompanante' in p['pro_motions'], f'{p}')
        # y en el plan: el director quita lo que sobra, pero las marcas van aparte y siguen enteras
        TT.aplicar(dict(d, max_motions=1, mirada={'momentos': [], 'silencios': [[0.0, 2.0]]}), None)
        plan = {'_marcas': {'emoji': marcas['emoji']}, 'opciones': {}, 'piezas': [{'pieza': 'kit', 'ini': a, 'fin': a + 1.0, 'valores': {}} for a in (0.5, 4.0, 9.0)]}
        TT.ajustar_plan(plan)
        esperar([x['ini'] for x in plan['piezas']] == [4.0] and plan['_marcas']['emoji']['ts'] == [2.0], f'{plan}')


@caso('Todo por ti')
def el_repaso_corrige_lo_que_tapa_la_cara():
    """Con los fotogramas ya editados delante: lo que tapa la cara se corre al hueco más cercano; donde no cabe en ningún sitio, se quita (con su sonido, y vuelve
    el caption que escondía); lo marcado a mano no se quita; y lo que no estorba no se toca aunque la IA proteste."""
    import edicion_pro_fuera as FU
    import edicion_pro_persona as PE
    import repaso
    medidas = {'ancho': 108, 'alto': 192, 'fps': 30.0, 'duracion': 3.0}
    with _pro_de_mentira() as (_casa, video, cues, preparar, _avisos):
        def revisar(cara, vistos=(), **k):
            pro = preparar()
            with parches((PE, 'caras', lambda img: [cara + [0.9]] if cara else []), (PE, 'cuerpos', lambda img: []), (ia_texto, 'preguntar', lambda *a, **kk: {'vistos': list(vistos)} if vistos else None)):
                return pro, repaso.revisar(pro, video, medidas, cues, {'tipo': 'guion', 'pack': 'Referencia'}, palabras=_dichas('hola a todos'), **k)
        # el gráfico va de y 0,10 a 0,31 y de x 0,19 a 0,83 (el video de mentira)
        pro, r = revisar([0.35, 0.14, 0.65, 0.28])
        corridos = [c for c in pro.clips if c.get('dy') or c.get('dx')]
        esperar(r['vistos'] >= 2 and len(corridos) == 2 and all(x['por'] == 'tapaba la cara' and x['que'] == 'movido' for x in r['cambios']), f'{r}')
        esperar(all(c['dy'] > 0.15 for c in corridos), f'lo corre abajo, fuera de la cara: {[(c.get("dx"), c.get("dy")) for c in corridos]}')
        lee = FU._Clip(corridos[0], 108, 192)
        alfa = lee.en(corridos[0]['t0'] + 0.3)[..., 3]
        lee.cerrar()
        esperar(alfa[27:54, 38:70].max() == 0 and alfa.max() == 255, 'en el MP4 el clip corrido ya no pisa la cara')
        pro, r = revisar([0.10, 0.10, 0.90, 0.86])               # una cara que llena el cuadro: no cabe en ningún sitio
        esperar(not pro.clips and not pro.quitar and all(x['que'] == 'quitado' for x in r['cambios']), f'{r} {pro.clips}')
        pro, r = revisar([0.10, 0.10, 0.90, 0.86], a_mano=[0.5, 1.0])
        esperar(len(pro.clips) == 2, f'quitó lo que el usuario marcó: {r}')
        queja = [{'lee': 'bien', 'tapa': 'cara', 'encaja': False, 'nota': 'no me gusta'}] * 9
        pro, r = revisar([0.35, 0.62, 0.65, 0.80], queja)
        esperar(r['ia'] and len(pro.clips) == 2 and not r['cambios'], f'le hizo caso a la IA sin medir: {r}')
    esperar(repaso.otro_sitio([0.2, 0.1, 0.8, 0.3], [[0.3, 0.1, 0.7, 0.4]]) and repaso.otro_sitio([0.0, 0.1, 1.0, 0.8], [[0.3, 0.3, 0.7, 0.6]]) is None, 'los huecos')


@caso('Todo por ti')
def la_mirada_ligera_cubre_todo_el_video():
    """Sin la IA que ve: los momentos cubren el video entero, los cortes cuentan, y quien la usa sabe dónde está la cara y dónde callar."""
    import mirada as MI
    for dur, cortes in ((3.0, []), (24.0, [2.0, 2.2, 9.5]), (60.0, [k * 1.5 for k in range(1, 40)]), (600.0, [])):
        ts = MI.instantes(dur, cortes)
        esperar(ts[0][0] == 0.0 and abs(ts[-1][1] - dur) < 0.01 and all(abs(a[1] - b[0]) < 0.01 for a, b in zip(ts, ts[1:])) and len(ts) <= MI.N_MAX, f'{dur}: {ts}')
    esperar(any(abs(a - 9.5) < 0.01 for a, _b, _t in MI.instantes(24.0, [2.0, 2.2, 9.5])), 'un corte parte los momentos')
    med = {'plano': 'medio', 'caras': [[0.4, 0.2, 0.6, 0.35]], 'persona': [0.2, 0.15, 0.8, 1.0], 'cosas': [], 'cuerpos': 1, 'huecos': {'arriba': 0.3, 'abajo': 0.6, 'izquierda': 0.5, 'derecha': 0.5}}
    plato = {'plano': 'sin_persona', 'caras': [], 'persona': None, 'cosas': [[[0.2, 0.4, 0.8, 0.8], 0.8, 53]], 'cuerpos': 0, 'huecos': {'arriba': 0.9, 'abajo': 0.8, 'izquierda': 0.7, 'derecha': 0.7}}
    habla, come = MI._de_un_tramo((0.0, 3.0, 1.5), med, {}, 'te doy tres razones', ''), MI._de_un_tramo((3.0, 6.0, 4.5), plato, {}, 'y así queda', '')
    esperar(habla['pide'] == 'motion' and habla['hueco'] == 'abajo' and come['pide'] == 'silencio' and come['tipo'] == 'comida' and come['objeto'], f'{habla} {come}')
    m = dict(MI.VACIA, momentos=[habla, come], silencios=[[3.0, 6.0]], destacar=[1.5], oido={'risas': [5.0]})
    esperar(MI.en(m, 4.0) is come and MI.silencio(m, 3.5, 5.0) and not MI.silencio(m, 0.0, 2.0), 'en / silencio')
    esperar(MI.tapa(m, [0.35, 0.1, 0.65, 0.4], 0.0, 2.0) == 1.0 and MI.tapa(m, [0.1, 0.6, 0.9, 0.8], 0.0, 2.0) == 0.0, 'tapa')
    corto = MI.al_montaje(m, [(0.0, 2.0), (3.0, 6.0)])           # (se quitó la pausa de 2 a 3 s)
    esperar(corto['momentos'][-1]['fin'] < 5.1 and m['momentos'][-1]['fin'] == 6.0 and abs(corto['oido']['risas'][0] - 4.0) < 0.1, f'{corto["momentos"]} {corto["oido"]}')
    import numpy as np
    y = np.concatenate([0.2 * np.sin(np.arange(16000) * 0.2), np.zeros(16000), 0.18 * np.sin(np.arange(16000) * 0.3)]).astype(np.float32)
    o = MI.medir_oido(y, [{'word': 'a', 'start': 0.0, 'end': 1.0}])
    esperar(o['musica'] is False and [round(h[0]) for h in o['_huecos']] == [1] or o['_huecos'], f'{o}')
    esperar(MI.mirar('no_existe.mp4', [], None, con_ia=False)['momentos'] == [], 'un video que no está no la rompe')


@caso('Todo por ti')
def un_modelo_sin_ojos_no_es_un_fallo():
    """Con la IA ligera (no ve ni oye) los modos nuevos contestan «sin ojos» en vez de fallar, y las respuestas en una línea se leen aunque vengan torcidas."""
    ruta = os.path.join(RAIZ, '2_recursos', 'motor_qwen', 'motor_texto.py')
    spec = importlib.util.spec_from_file_location('motor_texto_sim', ruta)
    MT = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(MT)
    with tempfile.TemporaryDirectory() as base:
        dichos = []
        with parches((MT, 'decir', lambda *a: dichos.append(a[0]))):
            for modo in ('mirar', 'escuchar', 'repaso'):
                MT.MODOS_VIENDO[modo](None, types.SimpleNamespace(model=types.SimpleNamespace()), 'Qwen/Qwen3-1.7B', 'cuda:0', {}, os.path.join(base, modo))
                esperar(json.load(open(os.path.join(base, modo), encoding='utf-8'))['sin_ojos'] is True, modo)
            with parches((MT, '_mensaje', lambda tok, s, u: s + u), (MT, 'responder', lambda *a: ['{"genero": "boda", "tono": "raro", "intencion": "enseñar", "seriedad": "7", "energia": 99, '
                                                                                                    '"estilos": ["Estilo 9", 6, "9", "42"]}'])):
                MT.dirigir(None, None, 'x', 'cpu', {'generos': ['boda'], 'tonos': ['serio'], 'estilos': {'6': 'a', '9': 'b'}}, os.path.join(base, 'd'))
        esperar(dichos == ['LISTO'] * 4, f'{dichos}')
        d = json.load(open(os.path.join(base, 'd'), encoding='utf-8'))['director']
        esperar(d == {'genero': 'boda', 'tono': '', 'intencion': 'ensenar', 'seriedad': 0.7, 'energia': 1.0, 'estilos': ['9', '6']}, f'{d}')
    esperar(MT._campos('```\nmanos con pasta | comida | «plato» | 100 200 600 700 | sí\n```', 5) == ['manos con pasta', 'comida', 'plato', '100 200 600 700', 'sí'], 'una línea con adornos')
    esperar(MT._campos('persona hablando | hablando | - | - - |', 5) == ['persona hablando', 'hablando', '', '', ''], 'huecos')
    esperar(MT._caja('y0 100 200 600 700') is None or MT._caja('100 200 600 700') == [0.2, 0.1, 0.7, 0.6], 'la caja')
    esperar(MT._numeros([1, '3', 9, 'x', 3], 4) == [0, 2], 'los números de los fotogramas')


@caso('Todo por ti')
def los_captions_que_no_se_leen_llevan_la_sombra_justa():
    """Letra blanca sobre un video casi blanco: la sombra llega a lo que se pide y va en su clip, que se LEE del disco (la 1.ª versión medía bien y grababa el alfa
    desbordado). Sobre un video oscuro no se pone nada, y el estilo del usuario no cambia."""
    import av
    import numpy as np
    import edicion_pro as EP
    import edicion_pro_fuera as FU
    import lectura as L
    import render_sin_resolve as RSR
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_lee_'))
    W, H = 270, 480
    cues = [{'start': 0.2, 'end': 1.8, 'caja': [0.4, 0.6], 'runs': [{'rol': 'extra', 'texto': 'hola a todos', 'x': 0.5, 'y': 0.45, 't': 0.2}, {'rol': 'main', 'texto': 'CASA', 'x': 0.5, 'y': 0.55, 't': 0.4}]}]
    estilo = {'tipo': 'guion', 'pack': 'Referencia'}
    try:
        def video(valor):
            ruta = casa / f'v{valor}.mp4'
            with av.open(str(ruta), 'w') as o:
                s = o.add_stream('libx264', rate=30, options={'crf': '10'})
                s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = W, H, 'yuv420p'
                for _k in range(60):
                    for p in s.encode(av.VideoFrame.from_ndarray(np.full((H, W, 3), valor, np.uint8), format='rgb24')):
                        o.mux(p)
                for p in s.encode():
                    o.mux(p)
            return ruta
        med = {'ancho': W, 'alto': H, 'fps': 30.0, 'duracion': 2.0}
        with parches((EP, 'CARPETA', casa / 'pro')):
            pro, claro = FU.Pro(), video(215)
            r = L.arreglar(pro, claro, med, cues, estilo, entero=False)
            esperar(r['mal'] == 1 and r['antes'] < 2.0 and r['despues'] >= 3.0 and r['arreglados'] == 1, f'{r}')
            sombra = [c for c in pro.clips if c.get('sombra')]
            esperar(len(sombra) == 1 and sombra[0]['z'] == FU.ORDEN['velo'] and not sombra[0]['encima'], f'{pro.clips}')
            lee = FU._Clip(sombra[0], W, H)
            a = lee.en(1.4)
            lee.cerrar()
            esperar(a[..., 3].max() > 90 and a[5, 5, 3] == 0 and a[a[..., 3] > 60][:, :3].max() < 40, f'la sombra grabada: alfa {a[..., 3].max()}')
            foto, capas = np.full((H, W, 3), 215, np.uint8), RSR.preparar(cues, W, H, estilo=estilo)
            FU.Capas.poner(foto, a, foto)
            RSR.componer(foto, capas, 1.4)
            de_verdad = min(x['razon'] / x['pide'] for x in L.medir(foto, capas, 1.4))
            esperar(de_verdad >= 0.93, f'con la sombra que se grabó, el contraste no llega: {L.medir(foto, capas, 1.4)}')
            pro = FU.Pro()
            r = L.arreglar(pro, video(20), med, cues, estilo, entero=False)
            esperar(not r['mal'] and not pro.clips, f'sobre negro no hace falta nada: {r}')
            app = types.SimpleNamespace(_go_cues_render=cues, _go_render_estilo=estilo)
            with parches((ajustes_ui, 'leer_prefs', lambda: {'temas_mejoras': False})):
                esperar(L.en_go(app, None, claro, med, True) is None, 'con las mejoras apagadas no toca nada')
            with parches((ajustes_ui, 'leer_prefs', lambda: {})):
                esperar(len(L.en_go(app, None, claro, med, True).clips) == 1, 'sin la PRO también va la sombra')
    finally:
        shutil.rmtree(casa, ignore_errors=True)
    esperar(round(L.razon(1.0, 0.0), 1) == 21.0 and L.luz(np.array([[255, 255, 255]], np.uint8))[0] > 0.999, 'la cuenta de WCAG')


@caso('Todo por ti')
def el_corrector_sigue_con_lo_que_eligio_la_ia():
    """Tras un GO de «Todo por ti», el Corrector se abre y regenera con ESE estilo (también lo ve la ventana); lo que se toque ahí vale para ese video y no llega a
    las preferencias; al salir vuelve lo del usuario."""
    import edicion_pro as EP
    with _todo_de_mentira() as (TT, prefs, casa):
        video = casa / 'cliente.mp4'
        video.write_bytes(b'x' * 100)
        antes = prefs.read_bytes()
        TT.recordar(TT.decidir(str(video), _dichas(GUIONES['fiesta']), None, 'es', mirada={}))
        app = types.SimpleNamespace(plantilla_sel='VIRAL', _go_pack_forzado=None)
        esperar(not TT.retomar(app, casa / 'otro.mp4') and app.plantilla_sel == 'VIRAL', 'otro video no tiene decisión')
        esperar(TT.retomar(app, video) and app.plantilla_sel == 'Kinetic' and EP.tema_actual() == 'Kinetic' and EP.emojis_permitidos(), f'{app}')
        ajustes_ui.guardar_prefs({'pro_emoji_intensidad': 'suave'})
        esperar(ajustes_ui.leer_prefs()['pro_emoji_intensidad'] == 'suave' and prefs.read_bytes() == antes, 'lo tocado en el Corrector, solo para ese video')
        TT.terminar()
        esperar(app.plantilla_sel == 'VIRAL' and EP.tema_actual() == 'VIRAL' and prefs.read_bytes() == antes, 'al salir, lo del usuario')
        TT.retomar(app, video)
        esperar(ajustes_ui.leer_prefs()['pro_emoji_intensidad'] == 'suave', 'la próxima vez se acuerda')
        TT.terminar()
        TT.poner(False)
        esperar(not TT.retomar(app, video), 'con el botón quitado manda el usuario')
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    for nombre, que in (('_on_update', 'todo_por_ti.retomar(self'), ('_gen_fin', 'todo_por_ti.terminar()')):
        cuerpo = fuente[fuente.index(f'def {nombre}('):]
        esperar(que in cuerpo[:cuerpo.index('\n    def ', 10)], f'{nombre} no llama a {que}')


@caso('Todo por ti')
def con_el_timeline_abierto_tambien_ve():
    """GO sin soltar un video trae solo el audio del timeline: se mira lo que hay en V1, cada segundo en su clip y en su sitio."""
    import mirada as MI
    import posiciones_pro
    import resolve_bridge
    tl = {'video_path': 'C:/audio/tl.wav', 'fps': 30.0, 'timeline_start_frame': 86400, 'mark_in': 86430,
          'v1': [{'inicio': 86400, 'dur': 120, 'ruta': __file__, 'desde': 2.0}, {'inicio': 86520, 'dur': 60, 'ruta': __file__, 'desde': 0.0}, {'inicio': 86580, 'dur': 60, 'nombre': 'sin archivo'}]}
    with parches((resolve_bridge, 'video_detectado', lambda *a, **k: dict(tl)), (MI, '_con_imagen', lambda v: str(v) == str(__file__))):
        f = MI._fuentes('C:/audio/tl.wav')
        esperar([(x[0], x[1], x[3]) for x in f] == [(-1.0, 3.0, 2.0), (3.0, 5.0, 0.0)], f'{f}')      # (el audio empieza en la marca de entrada: 1 s después)
        pedidos = []
        import edicion_pro_persona as PE
        with parches((PE, 'fotograma', lambda ruta, t: pedidos.append(round(t, 2)))):
            for t in (0.0, 2.5, 3.5, 9.0):
                MI._foto(f, t)
        esperar(pedidos == [3.0, 5.5, 0.5], f'cada segundo, del archivo y del punto que toca: {pedidos}')
        esperar(MI._fuentes('C:/audio/otro.wav') == [], 'un audio que no es el del timeline no se confunde')
        tl.pop('v1')
        with parches((posiciones_pro, 'fuente_imagen', lambda ruta, duracion=True: (__file__, 1.5, None))):
            esperar(MI._fuentes('C:/audio/tl.wav') == [(0.0, 1e9, __file__, 1.5)], 'con los scripts de antes, el clip más largo')
    for guion in ('CineCaptions_DetectarVideo.lua', 'CineCaptions - Detectar Video.py'):
        s = open(os.path.join(RAIZ, '2_recursos', 'resolve_scripts', guion), encoding='utf-8').read()
        esperar('"ruta"' in s and '"desde"' in s and 'GetLeftOffset' in s, f'{guion} no dice de dónde sale cada clip')


@caso('Todo por ti')
def risas_y_musica_sin_tarjeta_y_las_manos_no_se_tapan():
    """YAMNet y las manos van por el motor de siempre (worker.py); sin los modelos, lo demás sigue igual."""
    import numpy as np
    import edicion_pro_persona as PE
    import mirada as MI
    import motor_compat
    n = 20
    notas = {g: [0.0] * n for g in ('voz', 'risa', 'llanto', 'canto', 'aplauso', 'publico', 'musica', 'silencio', 'trafico', 'viento')}
    notas.update(risa=[0.0] * 10 + [0.6] * 2 + [0.0] * 8, musica=[0.5] * n)
    base = {'fuente': 'medida', 'energia': 0.4, 'emocion': '', 'risas': [], 'musica': None, 'ambiente': ''}
    with parches((PE, 'ruta_modelo_detector', lambda nombre: nombre), (motor_compat, 'sonidos', lambda y, modelo: notas)):
        o = MI.oir_sin_tarjeta(np.zeros(16000, np.float32), dict(base))
        esperar(o['risas'] == [5.28] and o['musica'] is True, f'{o}')
    with parches((PE, 'ruta_modelo_detector', lambda nombre: None)):
        esperar(MI.oir_sin_tarjeta(np.zeros(16000, np.float32), dict(base)) == base and MI._manos(np.zeros((90, 60, 3), np.uint8), PE, [], [[0.2, 0.1, 0.8, 1.0]]) == [], 'sin modelos')
    zonas = []
    with parches((PE, 'ruta_modelo_detector', lambda nombre: nombre), (motor_compat, 'manos', lambda img, a, b, z: zonas.extend(z) or [[0.4, 0.5, 0.5, 0.6, 0.9, 0.45, 0.5, 0.45, 0.6, 1]])):
        m = MI._manos(np.zeros((1920, 1080, 3), np.uint8), PE, [], [[0.3, 0.2, 0.7, 1.0]])
        esperar(m == [{'caja': [0.4, 0.5, 0.5, 0.6], 'punta': [0.45, 0.5], 'senala': True}], f'{m}')
        z = zonas[0]
        esperar(abs((z[2] - z[0]) * 1080 - (z[3] - z[1]) * 1920) < 2 and z[1] > 0.2, f'se buscan en el torso, en un cuadrado: {z}')
    momento = {'ini': 0.0, 'fin': 5.0, 'caras': [], 'persona': None, 'objeto': None, 'manos': m}
    esperar(MI.tapa({'momentos': [momento]}, [0.38, 0.48, 0.55, 0.65], 0.0, 2.0) == 1.0, 'tapar una mano cuenta')
    ruta = os.path.join(RAIZ, '2_recursos', 'motor_compat', 'worker.py')
    s = open(ruta, encoding='utf-8').read()
    esperar("op == 'manos'" in s and "op == 'sonidos'" in s, 'el motor no las sabe hacer')


@caso('Todo por ti')
def tres_propuestas_de_verdad_distintas_con_un_solo_analisis():
    """A, B y C: tres estilos de tres familias, con otro montaje; en lo triste, las tres sobrias; «otras tres» no repite; y la voz y la imagen se miran una vez."""
    with _todo_de_mentira() as (TT, _prefs, _casa):
        cuenta = []
        de_verdad = TT.perfil
        with parches((TT, 'perfil', lambda *a, **k: cuenta.append(1) or de_verdad(*a, **k))):
            for clave, texto in GUIONES.items():
                cuenta.clear()
                ps = _dichas(texto)
                ds = TT.proponer('', ps, None, 'es', mirada={}, destino='mp4')
                quien = f"{clave}: {[(d['letra'], d['numero'], d['rumbo'], d['densidad'], d['sonido']) for d in ds]}"
                esperar([d['letra'] for d in ds] == ['A', 'B', 'C'] and len(cuenta) == 1, quien)
                esperar(len({d['numero'] for d in ds}) == 3 and len({TT.FAMILIA[d['numero']] for d in ds}) == 3 and len({d['nombre'] for d in ds}) == 3, quien)
                esperar(all(d['planos'] is None and d['montaje'] in TT.MONTAJES and len(d['nombre'].split()) <= 2 for d in ds), quien)
                esperar(ds[0]['numero'] == TT.decidir('', ps, None, 'es', mirada={}, destino='mp4')['numero'], f'la A es la decisión de siempre — {quien}')
                if clave == 'duelo':
                    esperar(all(d['numero'] in TT.SOBRIOS and d['densidad'] == 'sobria' and not d['emojis'] and not d['gancho'] and d['sonido'] in ('nada', 'suave') for d in ds), quien)
                else:
                    b = ds[1]
                    if clave == 'boda':
                        esperar(all(d['densidad'] == 'sobria' for d in ds), quien)
                        continue
                    esperar(len({d['montaje'] for d in ds}) == 3, f"cambia el montaje, no solo la letra — {quien} {[d['montaje'] for d in ds]}")
                    if b['rumbo'] == 'viva':
                        esperar(TT.ESCALA.index(b['densidad']) > TT.ESCALA.index(ds[0]['densidad']) and TT.ESTILOS[b['numero']]['e'] >= 0.6, f'con más ritmo, de verdad — {quien}')
                    else:
                        esperar(TT.ESCALA.index(b['densidad']) < TT.ESCALA.index(ds[0]['densidad']), f'más tranquila, de verdad — {quien}')
                vistas = [d['numero'] for d in ds]
                nuevas = TT.proponer('', ps, None, 'es', mirada={}, destino='mp4', vistas=vistas, vuelta=1)
                esperar([d['letra'] for d in nuevas] == ['D', 'E', 'F'] and not {d['numero'] for d in nuevas} & set(vistas) and nuevas[0]['variacion'] == 1, f'{clave}: otras tres → {[d["numero"] for d in nuevas]}')
        # con tarjeta y la persona bien encuadrada, una va «de cine»: con una letra que pueda ir detrás; y la que promete movimiento lleva dibujos
        una = {'momentos': [{'ini': 0.0, 'fin': 60.0, 'persona': [0.2, 0.3, 0.8, 1.0], 'caras': [[0.42, 0.3, 0.58, 0.45, 0.9]], 'plano': 'medio', 'texto': ''}]}
        with parches((TT, '_con_tarjeta', lambda: True)):
            for clave in ('negocio', 'tutorial', 'casa'):
                ds = TT.proponer('', _dichas(GUIONES[clave]), None, 'es', mirada=una, destino='mp4')
                quien = f"{clave}: {[(d['letra'], d['numero'], d['montaje'], d['detras'], d['motions_tema']) for d in ds]}"
                cine = [d for d in ds if d['montaje'] == 'cine']
                esperar(len(cine) == 1 and cine[0]['detras'] and not cine[0]['kit'] and cine[0]['numero'] in TT.CON_PALABRA_GRANDE, quien)
                esperar(all(d['motions_tema'] or d['montaje'] == 'pieza' for d in ds if d['densidad'] == 'espectaculo'), quien)
        with parches((TT, '_permitidos', lambda: ['2', '9'])):
            esperar(len(TT.proponer('', _dichas(GUIONES['negocio']), None, 'es', mirada={})) == 2, 'con dos estilos a la vista, dos propuestas, no tres iguales')


@caso('Todo por ti')
def las_propuestas_se_ensenan_se_graban_y_se_guardan():
    """Primero las muestras; luego los tres videos, de uno en uno: la elegida antes. Pausa, cancelar, «otras tres» y seguir donde iba al volver a abrir."""
    import propuestas as P
    with _todo_de_mentira() as (_TT, prefs, casa):
        antes = prefs.read_bytes()
        video = casa / 'Mi vídeo ñ.mp4'
        video.write_bytes(b'x' * 100)
        import mirada as MI
        import propuestas_obra as OBRA
        T = _TallerDeMentira
        T.pedidos, T.espera = [], threading.Event()
        with parches((OBRA, 'recortar', lambda v, a, b, sal, corto=360: pathlib.Path(sal).write_bytes(b'x') and (360, 640, 30.0)), (MI, 'mirar', lambda *a, **k: {}), (MI, '_con_imagen', lambda v: True),
                     (MI, '_fuentes', lambda v: [(0.0, 1e9, str(v), 0.0)]), (P, '_a_la_vez', lambda n: 1)):
            cambios = []
            s = P.lanzar(video, _dichas(GUIONES['negocio']), None, 'es', al_cambiar=lambda: cambios.append(1))
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'grabando' and T.pedidos and T.pedidos[-1][0] == 'entera'), f"{s.estado()['fase']} {T.pedidos}")
            e = s.estado()
            esperar(T.pedidos == [('muestra', 'A', False), ('muestra', 'B', False), ('muestra', 'C', False), ('entera', 'A', True)], f'{T.pedidos}')
            esperar(all(p['muestra']['estado'] == 'lista' and p['muestra']['clip'] and p['muestra']['portada'] and p['nombre'] and p['frase'] and p['motivos'] for p in e['propuestas']) and cambios, f'{e}')
            esperar('CineCaptions PRO' in e['carpeta'] and e['carpeta'].isascii(), e['carpeta'])
            d = s.elegir('C')                                                 # (la A iba por la mitad: se corta y pasa la C)
            esperar(d['letra'] == 'C' and 'muestra' not in d and 'mirada' in d and d['estilo'], f'{sorted(d)}')
            esperar(_hasta_que(lambda: T.pedidos[-1] == ('entera', 'C', True)), f'{T.pedidos}')
            T.espera.set()
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas'), f"{s.estado()}")
            esperar([x[1] for x in T.pedidos if x[0] == 'entera'] == ['A', 'C', 'A', 'B'], f'{T.pedidos}')
            esperar(all('Propuesta ' + p['letra'] in p['video']['ruta'] and p['video']['estado'] == 'lista' for p in s.estado()['propuestas']) and s.estado()['progreso'] == 1.0, 'las tres, terminadas')
            esperar(all('kit' not in [m[0] for m in p['motivos']] and p['motivos'] for p in s.estado()['propuestas']), 'promete un motion que el video no lleva')
            # otras tres, y se cierra el programa a mitad de la primera
            vistas = {p['numero'] for p in s.estado()['propuestas']}
            T.pedidos, T.espera = [], threading.Event()
            s.otras()
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'grabando' and T.pedidos and T.pedidos[-1][0] == 'entera'), f"{s.estado()['fase']} {T.pedidos}")
            esperar(not vistas & {p['numero'] for p in s.estado()['propuestas']} and s.estado()['tanda'] == 2, 'otras tres repite estilos')
            guardado = json.loads((s.casa / 'tanda.json').read_text(encoding='utf-8'))
            esperar(guardado['propuestas'][0]['video']['estado'] == 'grabando', 'en disco no consta lo que se estaba grabando')
            P.ceder()
            esperar(_hasta_que(lambda: P._COLA['hilo'] is None and not s._guardando), 'la cola no paró')
            (s.casa / 'tanda.json').write_text(json.dumps(guardado), encoding='utf-8')
            P._SESIONES.clear()
            P._COLA['cedida'], T.pedidos = False, []
            T.espera.set()
            P.al_abrir()
            esperar(_hasta_que(lambda: P._SESIONES and all(x.estado()['fase'] == 'listas' for x in P._SESIONES.values())), f'al volver a abrir: {T.pedidos}')
            esperar([x[:2] for x in T.pedidos] == [('entera', 'D'), ('entera', 'E'), ('entera', 'F')], f'sigue por donde iba, sin repetir las muestras: {T.pedidos}')
            # pausar y cancelar
            s = P.abierta(video)
            s.pausar()
            esperar(s.estado()['en_pausa'] and (s.casa / 'pausa').is_file(), 'la pausa')
            s.seguir()
            esperar(not s.estado()['en_pausa'], 'seguir')
            T.pedidos, T.espera = [], threading.Event()
            s = P.lanzar(video, _dichas(GUIONES['negocio']), None, 'es')
            esperar(_hasta_que(lambda: any(x[0] == 'entera' for x in T.pedidos)), f'{T.pedidos}')
            s.cancelar()
            time.sleep(0.1)
            e = s.estado()
            esperar(e['fase'] == 'cancelada' and all(p['video']['estado'] == 'cancelada' and p['muestra']['estado'] == 'lista' for p in e['propuestas']) and len(T.pedidos) == 4, f'{e} {T.pedidos}')
            T.espera.set()
            s.seguir()
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas'), f'seguir tras cancelar: {s.estado()}')
        esperar(prefs.read_bytes() == antes, 'nada de esto toca las preferencias')


@caso('Todo por ti')
def go_usa_la_elegida_y_las_otras_dos_se_graban_al_acabar():
    """Sin pantalla, GO sigue con la A y al acabar se graban B y C; con pantalla espera la elección; cancelado, no se graba nada; con «una sola», como antes."""
    import propuestas as P
    with _todo_de_mentira() as (TT, _prefs, casa):
        video, T = casa / 'cliente.mp4', _TallerDeMentira
        video.write_bytes(b'x' * 100)
        otro_video = lambda k: video.write_bytes(b'x' * (100 + k))      # noqa: E731 (otra firma: empieza de cero)
        import mirada as MI
        import propuestas_obra as OBRA
        ps = _dichas(GUIONES['negocio'])

        def app():
            return types.SimpleNamespace(plantilla_sel='VIRAL', _go_pack_forzado=None, _go_sin_resolve=False, _punto_control_go=lambda: None, _sfx_ninguno=False, _vig_nombre=None, _recorte=None,
                                         _words_corregidas=[dict(p, word=p['word'].upper()) for p in ps], msg_queue=types.SimpleNamespace(put=lambda x: None))
        with parches((MI, 'mirar', lambda *a, **k: {}), (MI, '_con_imagen', lambda v: True), (MI, '_fuentes', lambda v: [(0.0, 1e9, str(v), 0.0)]), (TT, '_medidas', lambda v: (1080, 1920, 20.0)),
                     (P, '_a_la_vez', lambda n: 1)):
            T.pedidos, T.espera = [], None
            a = app()
            esperar(TT.en_go(a, video, ps, 'es') is True and TT.en_marcha()['letra'] == 'A' and a.plantilla_sel == TT.en_marcha()['estilo'], f'{TT.en_marcha()}')
            time.sleep(0.05)
            esperar(T.pedidos == [], f'mientras GO trabaja no se graba nada: {T.pedidos}')
            TT.fin_de_go(a, True, False)
            s = P.abierta(video)
            esperar(a.plantilla_sel == 'VIRAL' and _hasta_que(lambda: s.estado()['fase'] == 'listas'), f'{s.estado()}')
            esperar([x[:2] for x in T.pedidos] == [('entera', 'A'), ('entera', 'B'), ('entera', 'C')] and s.estado()['propuestas'][0]['video']['estado'] == 'lista', f'la elegida, la primera y también con su carpeta: {T.pedidos}')
            esperar(s.datos['palabras'][0]['word'] == ps[0]['word'].upper(), 'las tres llevan la ortografía ya corregida')
            # v6.15: se graban en la carpeta, donde las pausas no se quitan (solo en Resolve): no se prometen
            pausado = casa / 'pausado.mp4'
            pausado.write_bytes(b'y')
            q = P._nueva(pausado, ps, None, 'es', 'resolve')
            q._poner([dict(d, mirada={}, motivos=[*d['motivos'], ('ritmo', 'Fuera las pausas largas')]) for d in s.datos['propuestas']])
            esperar(all(d['motivos'] and 'ritmo' not in dict(d['motivos']) for d in q.datos['propuestas']), f"{[d['motivos'] for d in q.datos['propuestas']]}")
            # el usuario prefiere la B: el siguiente GO la pone, sin volver a pensar
            s.elegir('B')
            with parches((TT, 'proponer', lambda *a, **k: esperar(False, 'volvió a analizar'))):
                a = app()
                TT.en_go(a, video, ps, 'es')
            esperar(TT.en_marcha()['letra'] == 'B', f"{TT.en_marcha()['letra']}")
            TT.fin_de_go(a, True, False)
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas' and P._COLA['hilo'] is None), f'{s.estado()}')
            # con pantalla: espera; y con MP4, la elegida también pasa la primera por el taller
            T.pedidos, T.espera, a = [], threading.Event(), app()
            a._go_sin_resolve = True
            corte = (OBRA, 'recortar', lambda v, a_, b_, sal, corto=360: pathlib.Path(sal).write_bytes(b'x'))
            with parches((P, 'PANTALLA', lambda ses: threading.Timer(0.4, ses.elegir, ('C',)).start() or True), corte):
                otro_video(1)
                TT.en_go(a, video, ps, 'es')
            esperar(TT.en_marcha()['letra'] == 'C', f"{TT.en_marcha()['letra']}")
            a._go_mp4 = str(video)
            T.espera.set()
            hechos = len(T.pedidos)
            TT.fin_de_go(a, True, False)
            s = P.abierta(video)
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas') and [x[1] for x in T.pedidos[hechos:]] == ['C', 'A', 'B'] and s._de('C')['video']['estado'] == 'lista', f'{T.pedidos} {s.estado()}')
            esperar(_hasta_que(lambda: P._COLA['hilo'] is None), 'la cola no acaba')
            # otro GO del mismo video no tira lo hecho; y uno cancelado antes de elegir no deja la cola muda
            with parches((TT, 'proponer', lambda *a, **k: esperar(False, 'volvió a analizar'))):
                TT.en_go(app(), video, ps, 'es')
            esperar(TT.en_marcha()['letra'] == 'C' and P._COLA['cedida'], f"{TT.en_marcha()['letra']}")
            TT.fin_de_go(app(), False, True)
            esperar(not P._COLA['cedida'], 'la cola se quedó callada')
            otro_video(3)
            T.pedidos, T.espera, a = [], threading.Event(), app()
            with parches((P, 'PANTALLA', lambda ses: threading.Thread(target=lambda: _hasta_que(lambda: any(x[0] == 'entera' for x in T.pedidos)) and ses.elegir('B')).start() or True), corte):
                TT.en_go(a, video, ps, 'es')
            esperar(TT.en_marcha()['letra'] == 'B' and [x[:2] for x in T.pedidos] == [('muestra', 'A'), ('muestra', 'B'), ('muestra', 'C'), ('entera', 'A')], f'mientras mira ya se graba el video entero: {T.pedidos}')
            T.espera.set()
            TT.fin_de_go(a, True, False)
            esperar(_hasta_que(lambda: P._COLA['hilo'] is None and P.abierta(video).estado()['fase'] == 'listas'), f'{P.abierta(video).estado()}')
            T.espera = None
            # cancelado: la cola se queda quieta hasta que el usuario quiera
            T.pedidos, a = [], app()
            otro_video(2)
            TT.en_go(a, video, ps, 'es')
            TT.fin_de_go(a, False, True)
            time.sleep(0.1)
            esperar(T.pedidos == [] and P.abierta(video).estado()['en_pausa'], f'{T.pedidos}')
            P.abierta(video).seguir()
            esperar(_hasta_que(lambda: len([x for x in T.pedidos if x[0] == 'entera']) == 3), f'{T.pedidos}')
            # una sola
            P.poner_cuantas(1)
            esperar(P.cuantas() == 1 and P.para_go(app(), video, ps, 'es', None, 'resolve') is None, 'con una sola, decide como siempre')
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    esperar("'--propuesta' in sys.argv[1:2]" in fuente and 'propuestas.al_abrir()' in fuente and 'todo_por_ti.fin_de_go(self, ok, cancelado)' in fuente and "self._go_mp4 = r['ruta']" in fuente, 'enganches')


@caso('Todo por ti')
def un_equipo_con_poca_memoria_no_se_ahoga():
    """8 GB: una sola propuesta (y se dice), salvo que el usuario pida tres; sin memoria libre la cola espera y lo cuenta; y si se acaba grabando, se corta y sigue después."""
    import mirada as MI
    import propuestas as P
    import propuestas_obra as OBRA
    de_verdad, taller = P._hay_sitio, P._Obrero
    esperar(de_verdad(0, 0) is True and de_verdad(10 ** 9, 0) is False and (sys.platform != 'win32' or de_verdad(0, 10 ** 9) is False), 'la medida de la memoria')
    with _todo_de_mentira() as (_TT, _prefs, casa):
        for ram, n in ((7.8, 1), (15.9, 3), (0.0, 3)):
            with parches((P, '_EQUIPO', {'ram': ram})):
                esperar(P.cuantas() == n, f'{ram} GB → {P.cuantas()}')
        dicho = []
        with parches((P, '_EQUIPO', {'ram': 7.8}), (P, '_contar', dicho.append)):
            esperar(P.para_go(None, 'x.mp4', [], 'es', None, 'mp4') is None and '8 GB' in dicho[0], f'{dicho}')
            P.poner_cuantas(3)
            esperar(P.cuantas() == 3, 'si las pide, tres')
        video, T, ps, hay = casa / 'cliente.mp4', _TallerDeMentira, _dichas(GUIONES['negocio']), [False]
        video.write_bytes(b'x' * 100)
        T.pedidos, T.espera = [], None
        with parches((MI, 'mirar', lambda *a, **k: {}), (MI, '_con_imagen', lambda v: True), (MI, '_fuentes', lambda v: [(0.0, 1e9, str(v), 0.0)]), (P, '_a_la_vez', lambda n: 1), (P, 'ESPERA_SITIO_S', 0.02),
                     (P, '_hay_sitio', lambda *a: hay[0]), (OBRA, 'recortar', lambda v, a, b, sal, corto=360: pathlib.Path(sal).write_bytes(b'x'))):
            s = P.lanzar(video, ps, None, 'es')
            esperar(_hasta_que(lambda: any('memoria' in p['video']['texto'] for p in s.estado()['propuestas'])) and not any(x[0] == 'entera' for x in T.pedidos), f'{T.pedidos}')
            hay[0] = True
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas'), f"{s.estado()['fase']}")

        class Quieto:                                                         # (el taller de verdad, con un proceso que no hace nada)
            returncode, pid = 0, 0

            def poll(self):
                return None
        o, muertes = taller.__new__(taller), []
        o.buzon, o.n, o.leido, o.p, o.suave, o.matar = casa, 0, 0, Quieto(), True, lambda: muertes.append(1)
        reloj = [0.0]
        with parches((P, '_hay_sitio', lambda *a: False), (P, 'time', types.SimpleNamespace(time=lambda: reloj.__setitem__(0, reloj[0] + 2.0) or reloj[0], sleep=lambda s: None))):
            r = o.hacer({'modo': 'entera'}, lambda x: None)
        esperar(r.get('sin_memoria') and muertes == [1], f'{r}')


@caso('Todo por ti')
def la_cita_se_escribe_una_vez_y_llega_a_todo_lo_entregado():
    """«¿Hay que citar a alguien?»: se guarda por video, vale para lo que se graba después, para lo ya entregado y para otra tanda; vacía, nada."""
    import mirada as MI
    import ordenar_entrega
    import propuestas as P
    import propuestas_obra as OBRA
    with _todo_de_mentira() as (_TT, _prefs, casa):
        video, T, ps = casa / 'cliente.mp4', _TallerDeMentira, _dichas(GUIONES['negocio'])
        video.write_bytes(b'x' * 100)
        final = casa / 'final.mp4'
        final.write_bytes(b'x' * 50)
        T.pedidos, T.espera = [], None
        with parches((MI, 'mirar', lambda *a, **k: {}), (MI, '_con_imagen', lambda v: True), (MI, '_fuentes', lambda v: [(0.0, 1e9, str(v), 0.0)]), (P, '_a_la_vez', lambda n: 1),
                     (OBRA, 'recortar', lambda v, a, b, sal, corto=360: pathlib.Path(sal).write_bytes(b'x'))):
            s = P.lanzar(video, ps, None, 'es')
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas') and s.estado()['credito'] == '', f"{s.estado()['fase']}")
            puestas = []
            with parches((ordenar_entrega, 'entregar', lambda nombre, ruta, **k: puestas.append((k['letra'], k['credito'])))):
                s.citar('')
                s.citar('  Vídeo de Ana   López, CC BY ')
                esperar(_hasta_que(lambda: len(puestas) == 3) and puestas == [(x, 'Vídeo de Ana López, CC BY') for x in 'ABC'], f'{puestas}')
            esperar(s.estado()['credito'] == 'Vídeo de Ana López, CC BY' and _hasta_que(lambda: not s._guardando), 'no se guarda')
            esperar(json.loads((s.casa / 'tanda.json').read_text(encoding='utf-8'))['credito'] == 'Vídeo de Ana López, CC BY', 'el taller la lee de ahí al entregar')
            P._SESIONES.clear()                                               # (otro día, y se analiza de nuevo)
            esperar(P.lanzar(video, ps, None, 'es').estado()['credito'] == 'Vídeo de Ana López, CC BY', 'la vuelve a preguntar')
    r = ordenar_entrega
    esperar('credito' in r.entregar.__kwdefaults__ and "leer_json(Path(t['tanda'])" in open(os.path.join(CODIGO, 'propuestas_obra.py'), encoding='utf-8').read(), 'la entrega no recibe la cita')


@caso('Todo por ti')
def una_grabacion_que_llega_tarde_no_pisa_a_go():
    """La carrera de la 6.14: al elegir, la cola cogía justo la elegida antes de que GO la reclamara, y al cortarla la devolvía a la cola (se grababa dos veces). Ahora cada
    grabación es dueña de su video mientras tenga el turno; cortar nunca se hace en el hilo que lo pide; y un GO cancelado mientras se mira no deja nada en marcha."""
    import propuestas as P
    with _todo_de_mentira() as (TT, _prefs, casa):
        import mirada as MI
        import propuestas_obra as OBRA
        video, T, ps = casa / 'cliente.mp4', _TallerDeMentira, _dichas(GUIONES['negocio'])
        video.write_bytes(b'x' * 100)
        otro_video = lambda k: video.write_bytes(b'x' * (100 + k))      # noqa: E731
        lentos, escriben, de_verdad = [], [], P.Sesion._guardar_ya

        class Lento(_TallerDeMentira):
            """Tarda en morir (como un taskkill de verdad) y aun así acaba su video."""
            def matar(self):
                lentos.append(threading.current_thread())
                time.sleep(0.2)
                super().matar()

            def hacer(self, t, decir):
                r = super().hacer(t, decir)
                return dict(r, ok=True, ruta='TARDE.mp4', carpeta='TARDE') if t['modo'] == 'entera' and r.get('muerto') else r

        def app(**k):
            return types.SimpleNamespace(**{**dict(plantilla_sel='VIRAL', _go_pack_forzado=None, _go_sin_resolve=False, _punto_control_go=lambda: None, _sfx_ninguno=False, _vig_nombre=None,
                                                   _recorte=None, _words_corregidas=None, msg_queue=types.SimpleNamespace(put=lambda x: None)), **k})
        grabando = lambda: any(x[0] == 'entera' for x in T.pedidos)      # noqa: E731
        with parches((P, '_Obrero', Lento), (P.Sesion, '_guardar_ya', lambda s: escriben.append(threading.current_thread()) or de_verdad(s)), (MI, 'mirar', lambda *a, **k: {}), (MI, '_con_imagen', lambda v: True), (MI, '_fuentes', lambda v: [(0.0, 1e9, str(v), 0.0)]), (TT, '_medidas', lambda v: (1080, 1920, 20.0)),
                     (P, '_a_la_vez', lambda n: 1), (OBRA, 'recortar', lambda v, a, b, sal, corto=360: pathlib.Path(sal).write_bytes(b'x'))):
            # elige la MISMA que la cola está grabando: pasa a ser de GO, y lo que diga la cortada ya no cuenta
            T.pedidos, T.espera, a, pide = [], threading.Event(), app(), []

            def elige(s):
                _hasta_que(grabando)
                pide.append(threading.current_thread())
                s.elegir('A')
            with parches((P, 'PANTALLA', lambda s: threading.Thread(target=elige, args=(s,)).start() or True)):
                TT.en_go(a, video, ps, 'es')
            s = P.abierta(video)
            esperar(_hasta_que(lambda: P._COLA['tarea'] is None and P._COLA['hilo'] is None), 'la cola no soltó lo cortado')
            va = s._de('A')['video']
            esperar(va['estado'] == 'editor' and va.get('ruta') != 'TARDE.mp4', f'la cortada pisó lo de GO: {va}')
            esperar(lentos and escriben and pide[0] not in lentos + escriben and threading.current_thread() not in lentos, 'cortar o escribir en el disco, en el hilo de quien elige (la pantalla)')
            T.espera.set()
            TT.fin_de_go(a, True, False)
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas') and [x[1] for x in T.pedidos if x[0] == 'entera'] == ['A', 'A', 'B', 'C'], f'la cortada y, al acabar GO, las tres: {T.pedidos}')
            # GO cancelado mientras se mira: nada en marcha, en pausa, y seguir() lo reanuda
            otro_video(1)
            T.pedidos, T.espera = [], threading.Event()

            def control():
                if grabando():
                    raise SystemExit('GO cancelado.')
            a = app(_punto_control_go=control)
            with parches((P, 'PANTALLA', lambda s: True)):
                try:
                    TT.en_go(a, video, ps, 'es')
                    esperar(False, 'el GO cancelado siguió')
                except SystemExit:
                    pass
            TT.fin_de_go(a, False, True)
            s = P.abierta(video)
            esperar(_hasta_que(lambda: P._COLA['hilo'] is None) and s.estado()['en_pausa'] and all(p['video']['estado'] == 'espera' for p in s.estado()['propuestas']), f'{s.estado()}')
            esperar(sum(x[0] == 'entera' for x in T.pedidos) == 1, f'{T.pedidos}')
            T.espera.set()
            s.seguir()
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas') and all(p['video']['estado'] == 'lista' for p in s.estado()['propuestas']), f'{s.estado()}')
            # cancelar() mientras graba: lo que la cortada diga después no la resucita
            s = P.lanzar(video, ps, None, 'es')
            T.pedidos, T.espera = [], threading.Event()
            esperar(_hasta_que(grabando), f'{T.pedidos}')
            s.cancelar()
            esperar(_hasta_que(lambda: P._COLA['hilo'] is None) and all(p['video']['estado'] == 'cancelada' for p in s.estado()['propuestas']), f"{[p['video']['estado'] for p in s.estado()['propuestas']]}")


@caso('Todo por ti')
def la_muestra_y_la_carpeta_de_una_propuesta():
    """La muestra es el trozo con más que enseñar, con SUS palabras y SUS motions; y la carpeta entregada lleva video, miniatura, textos sueltos, voz y su ficha."""
    import av
    import numpy as np
    import propuestas as P
    import propuestas_obra as O
    import render_sin_resolve as RSR
    ps = [{'word': w, 'start': float(k), 'end': k + 0.8} for k, w in enumerate('uno dos tres cuatro cinco seis siete ocho nueve diez'.split())]
    esperar([p['word'] for p in O.palabras_en(ps, 2.9, 6.0)] == ['cuatro', 'cinco', 'seis'] and O.palabras_en(ps, 2.9, 6.0)[0]['start'] == 0.1, f'{O.palabras_en(ps, 2.9, 6.0)}')
    m = O.mirada_en({'momentos': [{'ini': 0.0, 'fin': 4.0}, {'ini': 4.0, 'fin': 9.0}, {'ini': 9.0, 'fin': 12.0}], 'silencios': [[4.2, 4.9]], 'destacar': [1.0, 5.0]}, 3.0, 8.0)
    esperar([(x['ini'], x['fin']) for x in m['momentos']] == [(0.0, 1.0), (1.0, 5.0)] and m['silencios'] == [[1.2, 1.9]] and m['destacar'] == [2.0], f'{m}')
    piezas = [{'pieza': 'tema', 'ini': 3.5, 'fin': 6.0, 'golpe': 4.0, 'golpes': [4.0, 4.2], 'valores': {}}, {'pieza': 'tema', 'ini': 0.5, 'fin': 2.0, 'golpe': 1.0}, {'pieza': 'tema', 'ini': 7.6, 'fin': 9.0, 'golpe': 7.9}]
    esperar([(p['ini'], p['fin'], p['golpes']) for p in O.piezas_en(piezas, 3.0, 8.0)] == [(0.5, 3.0, [1.0, 1.2])], f'{O.piezas_en(piezas, 3.0, 8.0)}')
    esperar(O.limpio('¿Cómo? «Año» nº 1/2: ñandú.mp4 ') == 'Como Ano no 1 2 nandu mp4', O.limpio('¿Cómo? «Año» nº 1/2: ñandú.mp4 '))
    largo = _dichas(GUIONES['negocio'])
    with _todo_de_mentira() as (TT, _p, casa):
        d = TT.proponer('', largo, None, 'es', n=1, mirada={})[0]
        a, b = P.tramo(largo, largo[-1]['end'] + 0.5, dict(d, idioma='es'))
        esperar(5.0 <= b - a <= 6.4 and b <= largo[-1]['end'] + 0.8 and any(abs(p['start'] - 0.12 - a) < 0.02 or a == 0.0 for p in largo), f'{a} {b}')
        esperar(P.tramo(ps[:3], 3.0, dict(d, idioma='es')) == (0.0, 3.0), 'un video cortito, entero')
        W, H, mp4 = 270, 480, casa / 'v.mp4'
        with av.open(str(mp4), 'w') as o:
            s = o.add_stream('libx264', rate=30)
            s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = W, H, 'yuv420p'
            au = o.add_stream('aac', rate=48000, layout='stereo')
            for _k in range(90):
                for q in s.encode(av.VideoFrame.from_ndarray(np.full((H, W, 3), 60, np.uint8), format='rgb24')):
                    o.mux(q)
            for q in s.encode():
                o.mux(q)
            for k in range(0, 48000 * 3, 1024):
                f = av.AudioFrame.from_ndarray((0.2 * np.sin(np.arange(k, k + 1024) / 20.0)).astype(np.float32)[None].repeat(2, 0), format='fltp', layout='stereo')
                f.sample_rate, f.pts = 48000, k
                for q in au.encode(f):
                    o.mux(q)
            for q in au.encode():
                o.mux(q)
        w, h, fps = O.recortar(mp4, 1.0, 2.5, casa / 'corte.mp4', corto=180)
        med = RSR.medir_video(str(casa / 'corte.mp4'))
        esperar((w, h) == (180, 320) and abs(med['duracion'] - 1.5) < 0.1 and RSR._leer_audio(str(casa / 'corte.mp4')) is not None, f'{w}x{h} {med}')
        estilo = {'tipo': 'guion', 'pack': 'Referencia'}
        cues = [{'start': 0.3, 'end': 1.4, 'caja': [0.4, 0.6], 'runs': [{'rol': 'main', 'texto': 'CASA', 'x': 0.5, 'y': 0.55, 't': 0.3}]},
                {'start': 1.6, 'end': 2.8, 'caja': [0.4, 0.6], 'runs': [{'rol': 'main', 'texto': 'GRANDE', 'x': 0.5, 'y': 0.55, 't': 1.6}]}]
        import ordenar_entrega
        app = types.SimpleNamespace(plantilla_sel='Referencia', _go_pack_forzado=None, _pro_plan=None, _efectos_plan=None, _kitneon=None, _go_cues_render=cues, _go_render_estilo=estilo)
        trabajo = casa / 'trabajo'
        trabajo.mkdir()
        obra = {'cues': cues, 'estilo': estilo, 'plan': {'ligero': True, 'piezas': []}, 'pro': None, 'escena': None, 'medidas': {'ancho': W, 'alto': H, 'fps': 30.0, 'duracion': 3.0}, 'neon': False, 'app': app, 'd': d}
        ficha, faltan = O.capas(mp4, obra, 3.0, trabajo)
        esperar(faltan == [] and [x['nombre'] for x in ficha['video'] if x['pista'] == 'V6'] == ['CASA', 'GRANDE'], f"{faltan} {[(x['pista'], x['nombre']) for x in ficha['video']]}")
        r = ordenar_entrega.entregar('Mi vídeo', mp4, letra='A', corto='Limpia', base=str(casa / 'Entregas'), movil=O.para_movil(mp4, trabajo / 'movil.mp4'), miniatura=O.imagen(mp4, 1.0, trabajo / 'm.jpg'), ficha=ficha, mover=False)
        carpeta = r['carpeta']
        esperar(carpeta.name == 'Propuesta A - Limpia' and not [x for x in r['avisos'] if 'proyecto' in x or 'falta' in x], f"{carpeta} {r['avisos']}")
        dentro = sorted(x.relative_to(carpeta).as_posix() for x in carpeta.rglob('*') if x.is_file())
        for hace_falta in ('1 Video final/Propuesta A.mp4', '1 Video final/Propuesta A (para el movil).mp4', '1 Video final/Miniatura.jpg', '2 Proyecto editable/Propuesta A (Premiere).xml', '2 Proyecto editable/Otros formatos/Propuesta A (DaVinci).xml', '2 Proyecto editable/LEEME.txt', '2 Proyecto editable/Subtitulos.srt',
                           '3 Capas/V6 Textos/01 CASA.mov', '3 Capas/V6 Textos/02 GRANDE.mov', '4 Sonido/Voz.wav'):
            esperar(hace_falta in dentro, f'falta {hace_falta}: {dentro}')
        esperar(mp4.is_file(), 'el video del usuario nunca se mueve')
        esperar(r['avisos'] == [], f"avisos que no le dicen nada al usuario: {r['avisos']}")
        leeme = (carpeta / '2 Proyecto editable' / 'LEEME.txt').read_text(encoding='utf-8-sig')
        citados = [x for x in re.findall('«([^»]+)»', leeme) if '.' in x]
        esperar(len(citados) >= 3 and all((carpeta / '2 Proyecto editable' / x).is_file() for x in citados), f'el LEEME nombra archivos que no están: {citados}')
        # «Retocar» (propuestas_ui) abre esa carpeta: lo que hay a la vista es lo que se abre con doble clic o se importa
        esperar(not [x for x in dentro if x.startswith('2 Proyecto editable/') and x.count('/') == 1 and x.endswith('.xml') and '(Premiere)' not in x], f'nombres de antes a la vista: {dentro}')
        texto = next(x for x in ficha['video'] if x['nombre'] == 'GRANDE')
        with av.open(str(carpeta / '3 Capas/V6 Textos/02 GRANDE.mov')) as c:
            f = [fr.to_ndarray(format='rgba') for fr in c.decode(video=0)]
            esperar(abs(len(f) / 30.0 - (texto['fin'] - texto['ini'])) < 0.05 and f[len(f) // 2][..., 3].max() > 200 and f[len(f) // 2][3, 3, 3] == 0, f'{len(f)} cuadros')
        cache = casa / 'cache.mov'
        shutil.copyfile(carpeta / '3 Capas/V6 Textos/02 GRANDE.mov', cache)
        import edicion_pro_fuera as FU
        falso = FU.Pro()
        falso.clips = [{'ruta': str(cache), 't0': 1.0, 't1': 2.0, 'desde': 0.0, 'encima': True, 'z': FU.ORDEN['iconos'], 'nombre': 'MotionTema', 'texto': 'libro'}]
        falso.clips[0]['texto'] = ''
        obra['plan'] = {'ligero': True, 'piezas': [{'pieza': 'tema', 'ini': 1.0, 'fin': 2.0, 'motivo': 'libro: «conocimiento»'}]}
        with parches((FU, 'de_go', lambda *a, **k: falso)):
            ficha, _f = O.capas(mp4, obra, 3.0, trabajo)
        libro = next(x for x in ficha['video'] if x['nombre'] == 'libro')
        esperar(O.no_cumple(dict(obra, pro=falso, d={'detras': True, 'kit': True})) == ['detras'] and O.no_cumple(dict(obra, pro=None, d={'detras': False, 'kit': True})) == ['kit'], 'lo que no cupo')
        pathlib.Path(libro['archivo']).unlink()
        esperar(libro['pista'] == 'V5' and cache.is_file(), 'lo de la caché se entrega con un enlace: moverlo no la vacía')


def _video_pequeno(mp4, seg=3, lado=270):
    """Un vertical gris con un tono: lo justo para grabar encima y sacarle la voz."""
    import av
    import numpy as np
    with av.open(str(mp4), 'w') as o:
        s = o.add_stream('libx264', rate=30)
        s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = lado, lado * 16 // 9, 'yuv420p'
        au = o.add_stream('aac', rate=48000, layout='stereo')
        for _k in range(30 * seg):
            for q in s.encode(av.VideoFrame.from_ndarray(np.full((lado * 16 // 9, lado, 3), 60, np.uint8), format='rgb24')):
                o.mux(q)
        for q in s.encode():
            o.mux(q)
        for k in range(0, 48000 * seg, 1024):
            f = av.AudioFrame.from_ndarray((0.2 * np.sin(np.arange(k, k + 1024) / 20.0)).astype(np.float32)[None].repeat(2, 0), format='fltp', layout='stereo')
            f.sample_rate, f.pts = 48000, k
            for q in au.encode(f):
                o.mux(q)
        for q in au.encode():
            o.mux(q)
    return mp4


def _palabra(texto, ini, fin):
    return {'start': ini, 'end': fin, 'caja': [0.4, 0.6], 'runs': [{'rol': 'main', 'texto': texto, 'x': 0.5, 'y': 0.55, 't': ini}]}


@caso('Todo por ti')
def la_elegida_se_entrega_igual_que_las_otras():
    """6.15: la elegida la hacía GO y salía sin capas ni «Retocar». Ahora, elija A, B o C, y acabe GO en Resolve (de mentira) o en un MP4, su carpeta tiene las mismas piezas que
    las otras dos; con el MP4 de GO no se graba otra vez y ese archivo no se mueve de su sitio; y lo que al final no cupo no se promete."""
    import mirada as MI
    import propuestas as P
    import propuestas_obra as O
    import render_sin_resolve as RSR
    estilo, grabados = {'tipo': 'guion', 'pack': 'Referencia'}, []

    def montar(video, palabras, dur, d, mirada, idioma, salida, trabajo, progreso=None, cancelado=None, fijas=None):
        """El montaje de verdad necesita el motor de animaciones: aquí, dos palabras grabadas sobre el video. Lo demás (capas, entrega y proyecto) es lo real."""
        grabados.append(d['letra'])
        cues = [_palabra('CASA', 0.3, 1.0), _palabra('GRANDE', 1.1, 1.8)]
        pathlib.Path(trabajo).mkdir(parents=True, exist_ok=True)
        med = RSR.medir_video(str(video))
        r = RSR.renderizar(str(video), cues, salida=salida, estilo=estilo)
        app = types.SimpleNamespace(plantilla_sel=d['estilo'], _go_pack_forzado=None, _pro_plan=None, _efectos_plan=None, _kitneon=None, _go_cues_render=cues, _go_render_estilo=estilo)
        return dict(r, obra={'cues': cues, 'estilo': estilo, 'plan': {'ligero': True, 'piezas': []}, 'pro': None, 'escena': None, 'medidas': med, 'neon': False, 'app': app, 'd': dict(d, mirada=mirada or {})})

    class DeVerdad(_TallerDeMentira):
        def hacer(self, t, decir):
            if t['modo'] == 'muestra':
                return super().hacer(t, decir)
            _TallerDeMentira.pedidos.append((t['modo'], t['letra'], bool(t.get('obra'))))
            return dict(O._hacer(dict(t, n=1)), ok=True)
    import edicion_pro as EP
    import edicion_pro_tema5 as T5
    with _todo_de_mentira() as (TT, _prefs, casa):
        T, ps = _TallerDeMentira, _dichas(GUIONES['negocio'])
        with parches((P, '_Obrero', DeVerdad), (O, 'montar', montar), (MI, 'mirar', lambda *a, **k: {}), (P, '_a_la_vez', lambda n: 1), (EP, 'MANIFIESTO', EP.MANIFIESTO), (T5, 'MANIFIESTO', T5.MANIFIESTO)):
            for destino, letra in (('resolve', 'A'), ('mp4', 'B'), ('resolve', 'C')):
                quien = f'{destino}, elige {letra}'
                video = _video_pequeno(casa / f'cliente {letra}.mp4', 2)     # (cada uno el suyo: otra tanda, otra carpeta)
                T.pedidos, T.espera = [], None
                grabados.clear()
                a = types.SimpleNamespace(plantilla_sel='VIRAL', _go_pack_forzado=None, _go_sin_resolve=destino == 'mp4', _punto_control_go=lambda: None, _sfx_ninguno=False, _vig_nombre=None, _recorte=None,
                                          _words_corregidas=None, _pro_plan={'_detras_van': 0}, _efectos_plan=None, _kitneon=None, msg_queue=types.SimpleNamespace(put=lambda x: None))
                # (GO espera; el usuario elige cuando la primera muestra ya está)
                with parches((P, 'PANTALLA', lambda s: threading.Timer(0.3, s.elegir, (letra,)).start() or True)):
                    TT.en_go(a, str(video), ps, 'es')
                s = P.abierta(str(video))
                antes = len(grabados)
                s._de(letra)['motivos'] += [('detras', 'El texto pasa detrás de ti')]
                de_go = casa / f'cliente {letra} (subtitulado).mp4'
                if destino == 'mp4':                                          # (lo que hace GO «Video sin editores»)
                    cues = [_palabra('CASA', 0.3, 1.0), _palabra('GRANDE', 1.1, 1.8)]
                    RSR.renderizar(str(video), cues, salida=de_go, estilo=estilo)
                    with parches((O, 'no_cumple', lambda obra: ['detras'])):
                        P.guardar_obra(a, str(video), cues, estilo, {'ligero': True, 'piezas': []}, None, RSR.medir_video(str(video)))
                    esperar(a._obra_go and pathlib.Path(a._obra_go['obra']).is_file(), f'{quien}: GO no guardó su edición')
                    a._go_mp4 = str(de_go)
                hechos = len(T.pedidos)
                TT.fin_de_go(a, True, False)
                esperar('detras' not in [m[0] for m in s._de(letra)['motivos']], f'{quien}: promete que el texto pasa detrás y no pasa')
                esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas' and P._COLA['hilo'] is None, 90.0), f"{quien}: {[p['video'] for p in s.estado()['propuestas']]}")
                e = s.estado()
                esperar([p['video']['estado'] for p in e['propuestas']] == ['lista'] * 3 and not any(p['video']['faltan'] for p in e['propuestas']), f"{quien}: {[p['video'] for p in e['propuestas']]}")
                esperar(T.pedidos[hechos][1] == letra and T.pedidos[hechos][2] is (destino == 'mp4'), f'{quien}: la elegida no va la primera: {T.pedidos}')
                piezas = {}
                for p in e['propuestas']:
                    c = pathlib.Path(p['video']['carpeta'])
                    piezas[p['letra']] = sorted(x.relative_to(c).as_posix().replace(f"Propuesta {p['letra']}", 'Propuesta') for x in c.rglob('*') if x.is_file())
                esperar(all(piezas.values()), f"{quien}: {[(p['video']['carpeta'], p['video']['ruta']) for p in e['propuestas']]}")
                esperar(piezas['A'] == piezas['B'] == piezas['C'], f'{quien}: no llevan lo mismo: { {k: sorted(set(v) ^ set(piezas[letra])) for k, v in piezas.items()} }')
                for hace_falta in ('1 Video final/Propuesta.mp4', '1 Video final/Propuesta (para el movil).mp4', '2 Proyecto editable/Propuesta (Premiere).xml', '2 Proyecto editable/Otros formatos/Propuesta (DaVinci).xml',
                                   '3 Capas/V6 Textos/01 CASA.mov', '3 Capas/V6 Textos/02 GRANDE.mov', '4 Sonido/Voz.wav', 'capas.json'):
                    esperar(hace_falta in piezas[letra], f'{quien}: falta {hace_falta}: {piezas[letra]}')
                import propuestas_ui
                suya = next(p for p in e['propuestas'] if p['letra'] == letra)
                esperar(propuestas_ui.EscenaPropuestas._proyecto(propuestas_ui.EscenaPropuestas, suya).endswith('2 Proyecto editable'), f'{quien}: sin «Retocar»')
                leeme = (pathlib.Path(suya['video']['carpeta']).parent / 'LEEME.txt').read_text(encoding='utf-8-sig')
                esperar(leeme.count('(DaVinci)') >= 3 and leeme.count('(Premiere)') >= 3, f'{quien}: el LEEME no dice cómo abrirlo en los dos: {leeme[:600]}')
                if destino == 'mp4':
                    esperar(letra not in grabados[antes:] and de_go.is_file() and pathlib.Path(suya['video']['ruta']).read_bytes() == de_go.read_bytes(), f'{quien}: el video final no es el que hizo GO, o se lo llevó')
                    esperar(not list(s.casa.glob('obra_*.bin')), 'la edición guardada se queda ahí para siempre')
                else:
                    esperar(grabados.count(letra) >= 1, f'{quien}: {grabados}')
                # otro GO de la misma: ya está entera, no se graba otra vez
                hechos = len(T.pedidos)
                s.elegir(letra)
                TT.en_go(a, str(video), ps, 'es')
                TT.fin_de_go(a, True, False)
                esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas' and P._COLA['hilo'] is None) and len(T.pedidos) == hechos and s._de(letra)['video']['estado'] == 'lista', f'{quien}: la repite: {T.pedidos[hechos:]}')
            # lo que GO dejó no se puede leer: se graba entera, no se queda sin carpeta
            v = s._de('C')['video']
            v.update(P.VACIO, entregada=False, de_go={'obra': str(casa / 'roto.bin'), 'mp4': str(video)})
            (casa / 'roto.bin').write_bytes(b'nada')
            grabados.clear()
            s.datos['fase'] = 'grabando'
            P._despertar()
            esperar(_hasta_que(lambda: s.estado()['fase'] == 'listas' and P._COLA['hilo'] is None, 60.0) and grabados == ['C'] and v['estado'] == 'lista', f'{grabados} {v}')
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    esperar("sys.modules['propuestas'].guardar_obra(self, video, van, estilo, plan_pro, pro, med, en_neon, emoji_arriba)" in fuente, 'el GO sin editores no guarda su edición')


@caso('Todo por ti')
def las_capas_son_lo_que_se_ve_en_el_video():
    """La letra que pasa por detrás va debajo de la persona y donde se ve; el caption que ya dice un motion no sale dos veces; con más clips de los que DaVinci aguanta, su proyecto
    lleva los textos juntos en uno, cuadro a cuadro igual."""
    import av
    import numpy as np
    import edicion_pro_fuera as FU
    import ordenar_entrega
    import paquete_editable as PE
    import propuestas_obra as O
    estilo = {'tipo': 'guion', 'pack': 'Referencia'}
    with _todo_de_mentira() as (TT, _p, casa):
        mp4 = _video_pequeno(casa / 'v.mp4', 8, 90)
        d = TT.proponer('', _dichas(GUIONES['negocio']), None, 'es', n=1, mirada={})[0]
        cues = [_palabra(f'P{k}', round(0.2 * k + 0.1, 2), round(0.2 * k + 0.28, 2)) for k in range(38)]
        pro = FU.Pro()
        pro.quitar = [(cues[2]['start'] - 0.02, cues[2]['end'])]
        pro.mover = [(cues[5]['start'], cues[5]['end'], 30.0, -8.0)]
        pro.clips = [{'ruta': str(casa / 'no.mov'), 't0': cues[5]['start'], 't1': cues[5]['end'], 'desde': 0.0, 'encima': True, 'z': FU.PERSONA, 'persona': True}]
        app = types.SimpleNamespace(plantilla_sel='Referencia', _go_pack_forzado=None, _pro_plan=None, _efectos_plan=None, _kitneon=None, _go_cues_render=cues, _go_render_estilo=estilo)
        (casa / 'trabajo').mkdir()
        obra = {'cues': cues, 'estilo': estilo, 'plan': {'ligero': True, 'piezas': []}, 'pro': pro, 'escena': None, 'medidas': {'ancho': 90, 'alto': 160, 'fps': 30.0, 'duracion': 8.0}, 'neon': False, 'app': app, 'd': d}
        with parches((FU, 'de_go', lambda *a, **k: pro)):
            ficha, faltan = O.capas(mp4, obra, 8.0, casa / 'trabajo')
        por = {x['nombre']: x for x in ficha['video']}
        esperar(not faltan and 'P2' not in por and por['P4']['pista'] == 'V6' and 'mov' not in por['P4'], f"{faltan} {por.get('P2')} {por.get('P4')}")
        esperar(por['P5']['pista'] == 'V3' and por['P5']['mov'] == [{'t': 0, 'escala': 100, 'x': -8.0, 'y': -30.0}], f"la que pasa por detrás: {por['P5']}")
        # el mismo reparto con el repaso que hizo GO: lo que quitó no vuelve, y lo que corrió va corrido
        O_, clip = FU.ORDEN, {'ruta': 'x', 't0': 1.0, 't1': 2.0, 'z': FU.ORDEN['delante'], 'nombre': 'a'}
        suyo = FU.Pro()
        suyo.clips = [dict(clip, dx=0.1, dy=-0.2)]
        quedan = O._como_en_go([clip, dict(clip, nombre='b', t0=3.0), dict(clip, z=FU.LUZ, nombre='luz')], suyo, O_)
        esperar([(c['nombre'], c.get('dx')) for c in quedan] == [('a', 0.1), ('luz', None)], f'{quedan}')
        r = ordenar_entrega.entregar('Mi vídeo', mp4, letra='A', corto='Limpia', base=str(casa / 'Entregas'), ficha=ficha, mover=False)
        c, dav = r['carpeta'], r['carpeta'] / '2 Proyecto editable/Otros formatos/Propuesta A (DaVinci).xml'
        esperar(r['avisos'] == [] and dav.is_file() and (c / '3 Capas/Juntas/Textos.mov').is_file(), f"{r['avisos']} {[x.name for x in dav.parent.glob('*')]}")
        esperar(sum(len(p['clips']) for p in PE.leer_xml(dav)['video']) <= PE.CAPAS_XML, 'DaVinci se cuelga con tantos clips')
        esperar(sum(len(p['clips']) for p in PE.leer_xml(c / '2 Proyecto editable/Propuesta A (Premiere).xml')['video']) > PE.CAPAS_XML, 'en Premiere, cada uno suelto')
        leeme = (c / '2 Proyecto editable/LEEME.txt').read_text(encoding='utf-8-sig')
        esperar('Propuesta A (DaVinci).xml' in leeme and 'un solo clip' in leeme, leeme)
        with av.open(str(c / '3 Capas/Juntas/Textos.mov')) as j:
            junto = [f.to_ndarray(format='rgba') for f in j.decode(video=0)]
        esperar(len(junto) == 240, f'{len(junto)} cuadros')
        for x in (por['P4'], por['P20'], por['P37']):
            suelto = next((c / '3 Capas/V6 Textos').glob(f"* {x['nombre']}.mov"))
            with av.open(str(suelto)) as j:
                f0 = [f.to_ndarray(format='rgba') for f in j.decode(video=0)]
            k = int(round(x['ini'] * 30))
            j = max(range(len(f0)), key=lambda q: int(f0[q][..., 3].sum()))      # (su cuadro con más letra)
            esperar(np.array_equal(junto[k + j], f0[j]) and f0[j][..., 3].max() > 100, f"{x['nombre']}: no es su cuadro: {k + j} {f0[j][..., 3].max()}")
        esperar(junto[-1][..., 3].max() == 0 or por['P37']['fin'] > 7.95, 'el hueco no es transparente')


@caso('Todo por ti')
def b_no_es_a_con_otra_letra_y_un_cartel_no_lleva_letra_detras():
    """B dibujaba los mismos objetos en los mismos segundos que A (2 de 2, 3 de 3, 8 de 9). Y donde la imagen ya trae un letrero, la palabra no pasa por detrás."""
    import mirada as MI
    import motions_tema as MT
    largo = f"{GUIONES['casa']} {GUIONES['tutorial']} {GUIONES['negocio']}"
    with _todo_de_mentira() as (TT, _p, _casa):
        ps = _dichas(largo)
        vistos = {}
        for hay in (False, True):
            with parches((TT, '_da_para_pieza', lambda *a: hay)):
                a, b = TT.proponer('', ps, None, 'es', mirada={}, destino='mp4')[:2]
            esperar(a['montaje'] == 'objetos' and b['rumbo'] == 'viva' and b['montaje'] == ('pieza' if hay else 'todo') and b['variacion'] != a['variacion'], f"{a['montaje']} {b['rumbo']} {b['montaje']}")
            vistos[hay] = [{p['valores']['objeto'] for p in MT.planear(ps, 'es', None, {}, ps[-1]['end'], d['densidad'], d['tema'], TT.direccion(d)) if p['valores'].get('objeto')} if d['motions_tema'] else set() for d in (a, b)]
        de_a, de_b = vistos[False]
        esperar(len(de_a) >= 4 and len(de_b) >= 2 and not de_a & de_b, f'A {de_a} · B {de_b}')
        # si con lo suyo se queda corta, trae también lo de la otra: antes repetir que quedarse vacía
        plan = {'piezas': [], 'duracion': ps[-1]['end'], '_voz': ps, 'idioma': 'es'}
        with parches((TT, '_da_para_pieza', lambda *a: False)):
            b = TT.proponer('', ps, None, 'es', mirada={}, destino='mp4')[1]
        TT._completar(plan, b, {})
        n = len({p['valores'].get('objeto') for p in plan['piezas']} - de_b)
        esperar(len(plan['piezas']) > len(de_b) - 1 and n >= 1, f"{[p['valores'].get('objeto') for p in plan['piezas']]}")
    m = {'momentos': [{'ini': 0.0, 'fin': 4.0, 'texto': False}, {'ini': 4.0, 'fin': 6.0, 'texto': True}]}
    esperar(MI.letreros(m, 0.0) == [(4.0, 6.0)] and MI.letreros(None) == [], f'{MI.letreros(m, 0.0)}')
    import edicion_pro as EP
    bloques = [{'ini': 1.0, 'fin': 2.0, 'arriba': 0.6, 'abajo': 0.7}, {'ini': 4.4, 'fin': 5.4, 'arriba': 0.6, 'abajo': 0.7}]
    with parches((EP, '_detras_bloque', lambda b, *a, **k: ({'ini': b['ini'], 'fin': b['fin'], 'det': None, 't_det': b['ini'], 'arriba': 0.6, 'abajo': 0.7, 'subir': 0.2, 'xs': [0.3, 0.7], 'caras': [], 'clip': None}, None)), (EP, '_avisar_marcas', lambda avisos: None)):
        van = EP._captions_detras({}, 'v.mp4', 30, [], 'espectaculo', lambda t: None, bloques=bloques, preferidos=[(0.0, 9.0)], mirada=m)
        a_mano = EP._captions_detras({}, 'v.mp4', 30, [], 'espectaculo', lambda t: None, bloques=bloques, marcas={'modo': 'solo', 'ts': [4.6]}, mirada=m)
        # el letrero que ve textos_imagen, sin IA: solo estorba si cae donde iría la palabra (aquí, del 40 al 50 % del alto)
        con = [sum(len(x['cues']) for x in EP._captions_detras({}, 'v.mp4', 30, [], 'espectaculo', lambda t: None, bloques=bloques, preferidos=[(0.0, 9.0)], mirada={'letreros': [caja]})) for caja in ([0.2, 0.42, 0.7, 0.55], [0.2, 0.05, 0.7, 0.2])]
    esperar([x['ini'] for x in van] == [1.0] and [x['ini'] for x in a_mano] == [4.4] and con == [0, 2], f'{van} {a_mano} {con}')
    # el cartel de la facultad, justo detrás de su cabeza (el vídeo donde se vio): no se promete; más abajo, sí
    una = {'momentos': [{'ini': 0.0, 'fin': 60.0, 'persona': [0.3, 0.27, 0.8, 1.0], 'caras': [[0.45, 0.28, 0.58, 0.38, 0.9]], 'plano': 'entero', 'texto': ''}]}
    esperar(TT._cabe_detras(una) and not TT._cabe_detras(dict(una, letreros=[[0.21, 0.13, 0.67, 0.27]])) and TT._cabe_detras(dict(una, letreros=[[0.0, 0.8, 0.2, 0.9]])), 'el cartel tras la cabeza')
    esperar(MI.letrero_detras(dict(una, letreros=[[0.21, 0.13, 0.67, 0.27]]), 1.0, 2.0) and not MI.letrero_detras(una, 1.0, 2.0) and 'mirada.letrero_detras(vista' in open(os.path.join(CODIGO, 'edicion_pro_tema5.py'), encoding='utf-8').read(), 'los Estilos 5 y 6')
