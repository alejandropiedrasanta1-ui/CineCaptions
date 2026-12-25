# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/casos_instalador.py — v6.14: casos de simular_equipos.py sobre lo que viaja en el programa, qué IA se baja en cada equipo y la letra que puede faltar.
"""Los importa simular_equipos.py al final (grupo «Código»). Sin compilar, sin red y sin cargar ningún modelo."""
import os
import sys
import tempfile
import types
from pathlib import Path

_P = sys.modules['__main__'] if hasattr(sys.modules['__main__'], 'CASOS') else sys.modules['simular_equipos']
caso, esperar, parches = _P.caso, _P.esperar, _P.parches
CODIGO = Path(__file__).resolve().parent.parent
RAIZ = CODIGO.parent


def _contenido():
    ruta = str(RAIZ / '3_compilar')
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    import contenido
    return contenido


@caso('Código')
def todo_lo_nuevo_viaja_en_windows_y_en_mac():
    """La 6.14 no compilaba en ningún sistema: los guiones copiaban solo los .py sueltos y los .spec buscaban los paquetes. Ahora los dos leen contenido.py."""
    K = _contenido()
    for spec in ('3_compilar/cinecaptions.spec', '7_mac/cinecaptions_mac.spec'):
        t = (RAIZ / spec).read_text(encoding='utf-8')
        esperar('contenido.recursos(RECURSOS)' in t and 'contenido.propios(FUENTES)' in t and 'contenido.sobra(' in t, f'{spec} no usa contenido.py')
    for guion in ('3_compilar/Construir_Instalador.ps1', '7_mac/Construir_Instalador_Mac.sh'):
        t = (RAIZ / guion).read_text(encoding='utf-8')
        esperar("contenido.py" in t and 'comprobar' in t and 'preparar_letras.py' in t, f'{guion} no prepara o no comprueba el contenido')
    lineas = K.revisar()
    esperar(not [x for x in lineas if x.startswith('FALLA')], ' | '.join(x for x in lineas if x.startswith('FALLA'))[:600])
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp)
        (c / 'codigo' / 'paquete').mkdir(parents=True)
        (c / 'codigo' / 'suelta').mkdir()
        for f in ('codigo/' + K.PRINCIPAL, 'codigo/a.py', 'codigo/paquete/__init__.py', 'codigo/paquete/b.py', 'codigo/suelta/no.py'):
            (c / f).write_text('x = 1\n', encoding='utf-8')
        salida, sys.stdout = sys.stdout, open(os.devnull, 'w')
        try:
            K.fuentes(c / 'codigo', c / 'sale')
        finally:
            sys.stdout.close()
            sys.stdout = salida
        esperar((c / 'sale/paquete/b.py').is_file() and not (c / 'sale/suelta').exists(), 'no copia los paquetes, o copia carpetas que no lo son')
        with parches((K, 'PAQUETES_OBLIGATORIOS', set())):
            esperar(K.propios(c / 'sale') == ['a', 'paquete', 'paquete.b'], f'{K.propios(c / "sale")}')
    esperar(K.sobra('motor_compat/__pycache__/worker.cpython-314.pyc') and K.sobra('x\\desktop.ini') and not K.sobra('motor_compat/worker.py'), 'sobra()')


@caso('Código')
def cada_equipo_baja_solo_la_ia_que_puede_usar():
    import modelos_ia as M
    n = lambda *a, **k: [x[0] for x in M.niveles(*a, **k)]      # noqa: E731
    esperar(n(16, 32, 500) == ['ligero', 'recomendado', 'todo'], 'una tarjeta de 16 GB tiene los tres')
    esperar(n(0, 8, 500) == ['ligero'] and n(0, 16, 300, sistema='mac_intel') == ['ligero'], 'sin tarjeta ni memoria, o en un Mac Intel, solo Whisper')
    esperar(n(16, 32, 14) == ['ligero'] and n(16, 32, 40) == ['ligero', 'recomendado'], 'no se ofrece lo que no cabe en el disco')
    esperar(n(24, 64, 500) == ['ligero', 'recomendado'], 'con 24 GB Gemma cabe con Resolve abierto: «Todo» no añade nada y no se enseña')
    niv = M.niveles(16, 32, 500)
    esperar('gemma4' not in niv[1][2] and 'gemma4' in niv[2][2] and all(a[1] < b[1] for a, b in zip(niv, niv[1:])), f'{niv}')
    esperar(M.niveles(16, 32, 500, ya=set(M.PESO))[2][1] == 0, 'lo que ya está se cuenta otra vez')


@caso('Código')
def elegir_ligero_no_es_una_averia():
    """Con «Ligero» el motor de voz e IA falta a propósito: vigilancia no lo «repara» bajando 30 GB al abrir, y quien viene de la 6.13 sigue como estaba."""
    import modelos_ia as M
    import motor_voz
    import vigilancia
    falso = {'v': None}
    with parches((M, '_NIVEL', falso), (M, 'guardar_nivel', lambda x: falso.update(v=x)), (motor_voz, 'info_instalado', lambda: None),
                 (motor_voz, 'instalado', lambda: False), (motor_voz, 'instalando', lambda: False), (motor_voz, 'asegurar_listo', lambda: None),
                 (motor_voz, 'SOPORTADO', True), (motor_voz, 'vram_total_gb', lambda: 16.0), (motor_voz, 'ES_MAC', False)):
        falso['v'] = 'ligero'
        esperar(M.en_espera() and vigilancia.motor_ia_roto() is None, 'lo toma por una avería')
        esperar(motor_voz.ia_texto_para_esta_gpu() == [], 'dice que falta la IA de texto')
        falso['v'] = 'todo'
        esperar(not M.en_espera() and vigilancia.motor_ia_roto() == 'no está instalado', 'sin nivel elegido ya no se repara')
        esperar(motor_voz.ia_texto_para_esta_gpu() == ['gemma4', '1.7B'], 'cambia lo de quien viene de antes')
        falso['v'] = 'recomendado'
        M.pedir_texto()
        esperar(motor_voz.ia_texto_para_esta_gpu() == ['1.7B'] and os.environ.get('CINECAPTIONS_IA_TEXTO') == '1.7B', 'Recomendado bajaría Gemma')
        falso['v'] = 'todo'
        M.pedir_texto()
        esperar('CINECAPTIONS_IA_TEXTO' not in os.environ, 'deja puesto el encargo anterior')


@caso('Código')
def el_programa_abre_sin_la_letra_que_no_puede_ir_en_el_repositorio():
    import go_vivo
    import sfx_rules
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'go_vivo').mkdir()
        (Path(tmp) / 'go_vivo' / 'poppins-semibold.ttf').write_bytes(b'x')
        with parches((sfx_rules, 'base_recursos', lambda: Path(tmp))):
            esperar(go_vivo.recurso('clash.ttf').name == 'poppins-semibold.ttf' and not go_vivo.hay('clash.ttf'), 'sin Clash no da la suplente')
            esperar(go_vivo.recurso('metal_letras.png').name == 'metal_letras.png', 'cambia lo que no debe')
            (Path(tmp) / 'go_vivo' / 'clash.ttf').write_bytes(b'x')
            esperar(go_vivo.recurso('clash.ttf').name == 'clash.ttf' and go_vivo.hay('clash.ttf'), 'con Clash no la usa')
    esperar('go_vivo/clash.ttf' in (RAIZ.parent / '.gitignore').read_text(encoding='utf-8') if (RAIZ.parent / '.gitignore').is_file() else True, 'Clash volvería al repositorio')


@caso('Código')
def hugging_face_pide_esperar_y_se_espera():
    import importlib.util
    ruta = RAIZ / '2_recursos' / 'motor_qwen' / 'descargas_ia.py'
    spec = importlib.util.spec_from_file_location('descargas_ia_calma', str(ruta))
    D = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(D)
    esperas, avisos = [], []

    class Lleno(Exception):
        def __init__(self, codigo, cabeceras):
            self.response = types.SimpleNamespace(status_code=codigo, headers=cabeceras)
    quedan = [Lleno(429, {'Retry-After': '148'}), Lleno(429, {})]

    def pide():
        if quedan:
            raise quedan.pop(0)
        return 'listo'
    esperar(D._con_calma(pide, avisos.append, esperas.append) == 'listo' and esperas == [151.0, 120.0] and len(avisos) == 2, f'{esperas}')
    for codigo, veces in ((404, 0), (429, 4)):                 # (un 404 no se arregla esperando · y tampoco se espera para siempre)
        esperas.clear()

        def nunca(codigo=codigo):
            raise Lleno(codigo, {'Retry-After': '1'})
        try:
            D._con_calma(nunca, espera=esperas.append)
            esperar(False, 'debía fallar')
        except Lleno:
            pass
        esperar(len(esperas) == veces, f'{codigo}: esperó {len(esperas)} veces')


@caso('Código')
def una_pieza_sin_sitio_no_rompe_ninguna_apariencia():
    """Mac Intel de GitHub: Ajustes con «Metal líquido» se abría mientras una pieza medía 0 puntos y la página entera dejaba de pintarse (ZeroDivisionError)."""
    import pieles
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QFont, QImage, QPainter
    from pieles.base import CON_CUERPO, Estado
    im = QImage(64, 64, QImage.Format.Format_ARGB32_Premultiplied)
    p, mal = QPainter(im), []
    try:
        for clave in ('plano', 'agujero', 'metal', 'enjambre', 'autopista', 'cristal', 'astrolabio_vivo', 'garganta', 'helice', 'fabrica'):
            piel = pieles.piel(clave)
            for nombre in CON_CUERPO:
                for w, h in ((0, 12), (12, 0), (3, 3), (9, 9)):
                    e = Estado(encima=1.0, elegido=.5, t=1.0)
                    try:
                        getattr(piel, nombre)(p, QRectF(5, 5, w, h if nombre != 'deslizador' else 0), *{'titulo': ('A', QFont('Arial', 12), e), 'deslizador': (e, .5)}.get(nombre, (e,)))
                    except Exception as x:
                        mal.append(f'{clave}.{nombre} {w}×{h}: {type(x).__name__}')
    finally:
        p.end()
    esperar(not mal, ' | '.join(mal[:6]))


@caso('Código')
def la_animacion_que_no_arranca_deja_paso_a_la_ligera_y_se_recuerda():
    """Un proceso que no dice nada y otro que saluda y se queda ahí: la ligera, sin un segundo intento, y la próxima vez desde el principio. En Windows ARM, siempre."""
    import json
    import time
    import ajustes_ui
    import go_vivo_proceso as P
    import go_vivo_ui as U
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    saluda = "import os, json, time; print(json.dumps({'a': 'hola', 'pid': os.getpid()}), flush=True); time.sleep(60)"
    for que, codigo in (('mudo', 'import time; time.sleep(60)'), ('saluda y se para', saluda)):
        guardado, avisos, lanzados = [], [], []
        def orden(_ficha):
            lanzados.append(1)
            return [sys.executable, '-c', codigo]
        with parches((P, '_orden_de_lanzar', orden), (U, 'MUDO_S', 1.5), (U, 'ARRANCAR_S', 1.5), (U, '_ROTAS', {}), (U, '_MIRADO', [True]), (U, '_LIBRES', []),
                     (U, 'puede', lambda: False), (ajustes_ui, 'guardar_prefs', guardado.append)):
            t = U.Taller('plano')
            t.fallo.connect(avisos.append)
            t.marcha(30)
            fin = time.time() + 12
            while not avisos and time.time() < fin:
                app.processEvents()
                time.sleep(0.02)
            esperar(avisos and t.sin_grafica and t.muda and len(lanzados) == 1, f'{que}: {avisos} {t.sin_grafica} {len(lanzados)} lanzados')
            U._romper('plano', avisos[0], todas=t.sin_grafica, muda=t.muda)
            esperar(guardado and P.sin_grafica(json.loads(json.dumps(guardado[-1]))) and U.rota('metal'), f'{que}: no se recuerda: {guardado}')
    with parches((P, 'WIN', True), (P, '_ARM', {'v': True})):              # (v6.15: en un Mac, windows_arm() ni lo mira)
        esperar(P.sin_grafica({}) and P._apariencia() is None, 'en Windows ARM no puede lanzarse la animación grande')


@caso('Código')
def el_programa_termina_de_verdad_al_cerrarse():
    """Con hilos vivos y un candado tomado: sale con su código, sin correr nada más, y el candado queda libre."""
    import subprocess
    with tempfile.TemporaryDirectory(prefix='cc_salir_') as t:
        guion = (f"import sys, threading, time; sys.path.insert(0, {str(CODIGO)!r}); import arranque_seguro as A\n"
                 f"f = open({str(Path(t) / 'c.lock')!r}, 'w+'); threading.Thread(target=lambda: time.sleep(60)).start()\n"
                 "print('hecho', flush=True)\ntry:\n    A.salir_ya(7)\nfinally:\n    print('NO DEBIA', flush=True)\n")
        p = subprocess.run([sys.executable, '-B', '-c', guion], capture_output=True, text=True, timeout=30)
        esperar(p.returncode == 7 and p.stdout.strip() == 'hecho', f'{p.returncode} {p.stdout!r} {p.stderr[-200:]!r}')
        (Path(t) / 'c.lock').unlink()
    esperar('arranque_seguro.salir_ya(0)' in (CODIGO / 'CineCaptions (script principal).py').read_text(encoding='utf-8'), 'el programa no sale por salir_ya')


@caso('Código')
def un_bloque_que_acaba_con_el_video_se_mide_una_vez():
    """Sus tres instantes caen en el mismo fotograma: apuntado dos veces, la lectura de los captions se perdía entera (KeyError 'peor') en todos los estilos."""
    import re
    t = (CODIGO / 'lectura.py').read_text(encoding='utf-8')
    trozo = re.search(r"    pedidos = \{\}\n.*?(?=    lectores = \[)", t, re.S)
    esperar(trozo, 'ha cambiado lectura.arreglar: revisa este caso')
    caja = {}
    exec('def arma(bloques, medidas, INSTANTES=(.35, .65, .92), INSTANTES_CLIP=(.5, .7, .88)):\n' + trozo.group(0) + '    return pedidos\n', caja)
    bloques = [{'t0': 9.9, 't1': 10.4, 'capas': [1], 'clip': None}, {'t0': 9.0, 't1': 9.9, 'capas': [1], 'clip': None}]
    for quienes in caja['arma'](bloques, {'duracion': 10.0}).values():
        esperar(len({id(b) for b in quienes}) == len(quienes), 'el mismo bloque, dos veces en un instante')


@caso('Código')
def al_usar_la_voz_se_baja_lo_que_quedo_para_despues():
    import modelos_ia as M
    import motor_voz
    import vigilancia
    hecho, nivel = [], {'v': 'ligero'}
    with parches((M, '_NIVEL', nivel), (M, 'guardar_nivel', lambda x: nivel.update(v=x)), (motor_voz, 'SOPORTADO', True), (motor_voz, 'instalando', lambda: False),
                 (motor_voz, 'vram_total_gb', lambda: 16.0), (M, '_memoria_gb', lambda: 32.0), (vigilancia, '_reparar_motor_ia', lambda m, r, **k: hecho.append('motor')),
                 (motor_voz, 'completar_ia_texto', lambda **k: hecho.append('texto')), (__import__('shutil'), 'disk_usage', lambda _p: types.SimpleNamespace(free=500e9))):
        M._subir(M._siguiente(), 0)
        esperar(hecho == ['motor'] and nivel['v'] == 'recomendado', f'{hecho} {nivel}')
        M._subir(M._siguiente(), 0)
        esperar(hecho == ['motor', 'texto'] and nivel['v'] == 'todo' and M._siguiente() is None, f'{hecho} {nivel}')
        nivel['v'] = 'recomendado'
        with parches((__import__('shutil'), 'disk_usage', lambda _p: types.SimpleNamespace(free=30e9))):
            M._subir(M._siguiente(), 0)
        esperar(len(hecho) == 2 and nivel['v'] == 'recomendado', 'llena un disco casi lleno')


@caso('Código')
def al_desinstalar_se_quitan_los_titulos_de_resolve_y_no_los_del_usuario():
    """v6.15: los títulos que copia instalar_motions_en_resolve se van con el programa; uno que el usuario guardó en esa carpeta se queda."""
    import instalador_scripts as I
    with tempfile.TemporaryDirectory() as d:
        raiz = Path(d)
        with parches((I, 'carpetas_templates_resolve', lambda: [raiz])):
            copiados, error = I.instalar_motions_en_resolve()
            carpeta = raiz / 'Edit' / 'Titles' / 'CineCaptions'
            esperar(not error and len(copiados) >= 5, f'no se instalaron: {len(copiados)} {error}')
            (carpeta / 'El mio.setting').write_text('del usuario', encoding='utf-8')
            quitados = I.quitar_motions_de_resolve()
            esperar(len(quitados) >= 5 and [p.name for p in carpeta.iterdir()] == ['El mio.setting'], f'quitados {len(quitados)}; quedan {[p.name for p in carpeta.iterdir()][:5]}')
            (carpeta / 'El mio.setting').unlink()
            I.quitar_motions_de_resolve()
            esperar(not carpeta.exists(), 'la carpeta vacía se queda')


@caso('Código')
def las_copias_de_vuelta_atras_no_viajan():
    """Un node.antes.exe (100 MB) que dejó una actualización de librerías iba dentro de la primera 6.15."""
    K = _contenido()
    malos = [n for n in ('edicion_pro/remotion/runtime/node.antes.exe', 'modelos/x.onnx.bak', 'a\\b.py.orig', 'c.antes') if not K.sobra(n)]
    buenos = [n for n in ('edicion_pro/remotion/runtime/node.exe', 'modelos/modnet.onnx', 'sfx/antes_del_golpe.mp3') if K.sobra(n)]
    esperar(not malos and not buenos, f'viajan {malos}; se quedan fuera {buenos}')
