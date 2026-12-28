# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/simular_equipos.py — simula equipos de clientes (Windows y Mac) sin tocar el equipo real: dónde está Resolve, IA lenta o colgada, VRAM, drivers, tarjetas del Registro.
"""
    6_compilacion/venv315/Scripts/python.exe 1_codigo/herramientas_dev/simular_equipos.py [--rapido] [filtro]

Nació del reporte de un cliente (v5.71): Resolve Studio 21 instalado en otro disco → «No hay DaVinci Resolve en este equipo», y la IA de texto
en una RTX 5050 de 8 GB con Resolve abierto, cortada a los 100 s y desactivada para toda la sesión. Cada caso es un equipo distinto simulado
con un disco FALSO (se parchean os.path / pathlib / open), procesos falsos o funciones sustituidas; nada escribe en el proyecto ni en las
preferencias reales (los temporales van a la carpeta temporal del sistema). Sin Resolve, sin GPU y sin red.

Sale 0 si todo pasa, 1 si algo falla. --rapido salta los casos que esperan tiempos reales (IA lenta/colgada). `filtro`: solo los casos cuyo
nombre lo contenga. Añade aquí un caso por cada error que reporte un cliente: así no vuelve.
"""
import builtins
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import types

CODIGO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ = os.path.dirname(CODIGO)
sys.path.insert(0, CODIGO)
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

RAPIDO = '--rapido' in sys.argv
FILTRO = next((a for a in sys.argv[1:] if not a.startswith('--')), '')
RESULTADOS = []          # (grupo, nombre, ok, detalle)
CASOS = []


def caso(grupo, lento=False, solo_windows=False):
    # solo_windows (v5.87): el caso simula un PC con Windows (registro, rutas C:\, CUDA): en una Mac (verificar_mac.py) se salta
    def deco(f):
        CASOS.append((grupo, f, lento or ('windows' if solo_windows or grupo == 'Resolve Windows' else False)))
        return f
    return deco


def esperar(cond, detalle=''):
    if not cond:
        raise AssertionError(detalle or 'condición falsa')


# ---------------------------------------------------------------------------------------------------------------------------------------
# un disco falso: solo existen los archivos/carpetas que dice el caso (el resto del disco real sigue visible para lo que no sea Resolve)
# ---------------------------------------------------------------------------------------------------------------------------------------
def _norm(p):
    return str(p).replace('\\', '/').rstrip('/').lower()


ZONAS = ('/program files', 'program files/blackmagic design', '/applications', 'davinci resolve', 'blackmagic design', 'start menu')


@contextlib.contextmanager
def disco_falso(archivos=(), carpetas=(), contenido=None, plataforma=None, entorno=None):
    """`archivos`/`carpetas`: rutas que existen. Las rutas de las ZONAS que no estén aquí NO existen (aunque existan en este equipo).
    `contenido`: {ruta: bytes} para open(). `plataforma`: 'win32' / 'darwin' durante el caso. `entorno`: variables de entorno extra."""
    arch = {_norm(a) for a in archivos}
    carp = {_norm(c) for c in carpetas}
    for a in list(arch) + list(carp):                       # las carpetas de cada archivo también existen
        partes = a.split('/')
        for i in range(1, len(partes)):
            carp.add('/'.join(partes[:i]))
    cont = {_norm(k): v for k, v in (contenido or {}).items()}

    propias = tuple(_norm(x) for x in (RAIZ, tempfile.gettempdir(), sys.prefix, sys.base_prefix))      # el proyecto (su ruta lleva «DAVINCI RESOLVE»), temporales y Python

    def en_zona(p):
        n = _norm(p)
        return any(z in n for z in ZONAS) and not n.startswith(propias)

    reales = (os.path.isfile, os.path.isdir, os.path.exists, pathlib.Path.is_file, pathlib.Path.is_dir, pathlib.Path.exists, builtins.open)

    def isfile(p):
        return _norm(p) in arch or (False if en_zona(p) else reales[0](p))

    def isdir(p):
        return _norm(p) in carp or (False if en_zona(p) else reales[1](p))

    def exists(p):
        return _norm(p) in arch or _norm(p) in carp or (False if en_zona(p) else reales[2](p))

    def abrir(p, *a, **k):
        if isinstance(p, (str, os.PathLike)) and en_zona(p):
            n = _norm(p)
            if n in cont:
                return io.BytesIO(cont[n])
            raise FileNotFoundError(str(p))
        return reales[6](p, *a, **k)

    viejo_plat = sys.platform
    viejo_env = dict(os.environ)
    os.path.isfile, os.path.isdir, os.path.exists = isfile, isdir, exists
    pathlib.Path.is_file = lambda self: isfile(self)
    pathlib.Path.is_dir = lambda self: isdir(self)
    pathlib.Path.exists = lambda self, **k: exists(self)
    builtins.open = abrir
    if plataforma:
        sys.platform = plataforma
    os.environ.update(entorno or {})
    try:
        yield
    finally:
        os.path.isfile, os.path.isdir, os.path.exists = reales[0], reales[1], reales[2]
        pathlib.Path.is_file, pathlib.Path.is_dir, pathlib.Path.exists = reales[3], reales[4], reales[5]
        builtins.open = reales[6]
        sys.platform = viejo_plat
        os.environ.clear()
        os.environ.update(viejo_env)


@contextlib.contextmanager
def parches(*trios):
    """parches((modulo, 'nombre', valor), …) y los devuelve al salir."""
    viejos = [(m, n, getattr(m, n)) for m, n, _v in trios]
    for m, n, v in trios:
        setattr(m, n, v)
    try:
        yield
    finally:
        for m, n, v in viejos:
            setattr(m, n, v)


# ---------------------------------------------------------------------------------------------------------------------------------------
# módulos del programa
# ---------------------------------------------------------------------------------------------------------------------------------------
import ajustes_ui  # noqa: E402
import ia_texto  # noqa: E402
import instalador_scripts  # noqa: E402
import motor_voz  # noqa: E402
import registro_ayuda  # noqa: E402
import resolve_bridge  # noqa: E402
import resolve_mcp  # noqa: E402

_PRINCIPAL = {}


def principal():
    """El script principal (solo importado, sin ventana) para llamar métodos sueltos de SubtitleApp con un `self` falso."""
    if 'M' not in _PRINCIPAL:
        spec = importlib.util.spec_from_file_location('cc_main_sim', os.path.join(CODIGO, 'CineCaptions (script principal).py'))
        M = importlib.util.module_from_spec(spec)
        sys.modules['cc_main_sim'] = M
        spec.loader.exec_module(M)
        _PRINCIPAL['M'] = M
    return _PRINCIPAL['M']


WIN_DEF = r'C:\Program Files\Blackmagic Design\DaVinci Resolve'
LNK = r'C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Blackmagic Design\DaVinci Resolve\DaVinci Resolve.lnk'


def lnk_hacia(carpeta):
    """Un .lnk con el formato REAL del acceso de Blackmagic (Resolve 21, MSI; revisado 2026-11-05): banderas 0x40dd = IDList + nombre +
    ruta relativa + carpeta de trabajo + ícono, en Unicode y SIN LinkInfo (no trae LocalBasePath). La ruta relativa sube desde el .lnk."""
    import struct
    banderas = 0x1 | 0x4 | 0x8 | 0x10 | 0x40 | 0x80
    cab = struct.pack('<I', 0x4C) + b'\x01\x14\x02\x00\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00\x46' + struct.pack('<I', banderas)
    cab += b'\x00' * (0x4C - len(cab))
    idlist = b'\x14\x00' + b'\x00' * 20
    profundidad = len([p for p in LNK.split('\\')[:-1] if p]) - 1          # carpetas desde la raíz del disco hasta la del .lnk
    relativa = '..\\' * profundidad + carpeta.split(':\\', 1)[1] + '\\Resolve.exe' if carpeta[:3].upper() == LNK[:3].upper() else ''

    def cadena(t):
        return struct.pack('<H', len(t)) + t.encode('utf-16-le')
    datos = cab + struct.pack('<H', len(idlist)) + idlist + cadena('DaVinci Resolve') + cadena(relativa) + cadena(carpeta + '\\')
    return datos + cadena('C:\\WINDOWS\\Installer\\{1E0A7C6D-0000}\\ResolveIcon.exe') + b'\x00' * 4


def motivo_mp4(prefs=None):
    M = principal()
    falso = types.SimpleNamespace()
    with parches((ajustes_ui, 'leer_prefs', lambda: dict(prefs or {}))):
        return M.SubtitleApp._motivo_mp4(falso)


def detectar_win(archivos=(), carpetas=(), contenido=None, proceso=None, discos=('C',), prefs=None):
    resolve_bridge._DIR_RESOLVE[:] = [None, 0.0]
    with disco_falso(archivos, carpetas, contenido, 'win32', {'ProgramData': r'C:\ProgramData', 'APPDATA': r'C:\Users\Cliente\AppData\Roaming'}), \
            parches((resolve_bridge, '_resolve_en_marcha', lambda: proceso), (resolve_bridge, '_discos_fijos', lambda: list(discos))):
        try:
            import winreg
            with parches((winreg, 'OpenKey', _sin_registro)):
                return motivo_mp4(prefs), resolve_bridge._resolve_dir_windows()
        finally:
            resolve_bridge._DIR_RESOLVE[:] = [None, 0.0]


def _sin_registro(*a, **k):
    raise OSError('registro simulado: el instalador de Blackmagic solo deja «Version»')


# ---------------------------------------------------------------------------------------------------------------------------------------
# A. ¿Hay Resolve? (Windows)
# ---------------------------------------------------------------------------------------------------------------------------------------
@caso('Resolve Windows')
def win_ruta_normal():
    m, d = detectar_win([WIN_DEF + r'\Resolve.exe', WIN_DEF + r'\ResolveMCP.exe'])
    esperar(m is None and _norm(d) == _norm(WIN_DEF), f'{m} {d}')


@caso('Resolve Windows')
def win_otro_disco_por_acceso_del_menu():          # el caso del cliente (v5.71)
    otra = r'D:\Programas\DaVinci Resolve Studio'
    m, d = detectar_win([otra + r'\Resolve.exe', LNK], contenido={LNK: lnk_hacia(otra)}, discos=('C', 'D'))
    esperar(m is None and _norm(d) == _norm(otra), f'{m} {d}')


@caso('Resolve Windows')
def win_otro_disco_abierto_sin_acceso():
    otra = r'E:\Blackmagic\Resolve'
    m, d = detectar_win([otra + r'\Resolve.exe'], proceso=otra, discos=('C', 'E'))
    esperar(m is None and _norm(d) == _norm(otra), f'{m} {d}')


@caso('Resolve Windows')
def win_otro_disco_por_barrido_de_discos():
    otra = r'F:\Program Files\Blackmagic Design\DaVinci Resolve'
    m, d = detectar_win([otra + r'\Resolve.exe'], discos=('C', 'D', 'F'))
    esperar(m is None and _norm(d) == _norm(otra), f'{m} {d}')


@caso('Resolve Windows')
def win_usuario_con_tildes_y_espacios():
    otra = r'D:\Edición Ñandú\DaVinci Resolve'
    m, d = detectar_win([otra + r'\Resolve.exe', LNK], contenido={LNK: lnk_hacia(otra)}, discos=('C', 'D'))
    esperar(m is None and _norm(d) == _norm(otra), f'{m} {d}')


@caso('Resolve Windows')
def win_desinstalado_con_carpeta_residual():
    m, _d = detectar_win(carpetas=[WIN_DEF])
    esperar(m == 'sin_resolve', f'motivo={m} (una carpeta vacía no es Resolve)')


@caso('Resolve Windows')
def win_acceso_roto_hacia_disco_quitado():
    m, _d = detectar_win([LNK], contenido={LNK: lnk_hacia(r'G:\DaVinci Resolve')})
    esperar(m == 'sin_resolve', f'motivo={m}')


@caso('Resolve Windows')
def win_sin_resolve():
    m, _d = detectar_win()
    esperar(m == 'sin_resolve', f'motivo={m}')


@caso('Resolve Windows')
def win_ajuste_mp4_con_resolve():
    m, _d = detectar_win([WIN_DEF + r'\Resolve.exe'], prefs={'go_salida_mp4': True})        # «Video sin editores (DaVinci y Premiere)»
    esperar(m == 'ajuste', f'motivo={m}')


@caso('Resolve Windows')
def win_usar_con_premiere():
    # v5.78: «Usar con Premiere Pro»; si por algo quedaran los dos guardados, gana Premiere
    m, _d = detectar_win([WIN_DEF + r'\Resolve.exe'], prefs={'go_premiere': True, 'go_salida_mp4': True})
    esperar(m == 'premiere', f'motivo={m}')


@caso('Resolve Windows')
def win_fusionscript_sale_de_la_carpeta_real():
    otra = r'D:\DaVinci Resolve'
    resolve_bridge._DIR_RESOLVE[:] = [None, 0.0]
    with disco_falso([otra + r'\Resolve.exe', otra + r'\fusionscript.dll'], plataforma='win32'), \
            parches((resolve_bridge, '_resolve_en_marcha', lambda: otra), (resolve_bridge, '_discos_fijos', lambda: ['C', 'D'])):
        libs = [str(lib) for _m, lib in resolve_bridge._rutas_probables()]
    resolve_bridge._DIR_RESOLVE[:] = [None, 0.0]
    esperar(any(_norm(l) == _norm(otra + r'\fusionscript.dll') for l in libs), str(libs))


@caso('Resolve Windows')
def win_mcp_en_otro_disco():
    otra = r'D:\DaVinci Resolve'
    resolve_bridge._DIR_RESOLVE[:] = [None, 0.0]
    with disco_falso([otra + r'\Resolve.exe', otra + r'\ResolveMCP.exe'], plataforma='win32'), \
            parches((resolve_bridge, '_resolve_en_marcha', lambda: otra), (resolve_bridge, '_discos_fijos', lambda: ['C', 'D'])):
        r = resolve_mcp.ruta_exe()
    resolve_bridge._DIR_RESOLVE[:] = [None, 0.0]
    esperar(r is not None and _norm(r) == _norm(otra + r'\ResolveMCP.exe'), str(r))


@caso('Resolve Windows')
def win_lnk_real_de_este_equipo():
    """El acceso REAL del menú Inicio de este equipo (solo se lee): sin LinkInfo, la carpeta sale de WORKING_DIR / la ruta relativa."""
    real = os.path.join(os.environ.get('ProgramData', r'C:\ProgramData'), r'Microsoft\Windows\Start Menu\Programs\Blackmagic Design\DaVinci Resolve\DaVinci Resolve.lnk')
    if not os.path.isfile(real):
        AVISOS.append('este equipo no tiene el acceso de Resolve en el menú Inicio: caso del .lnk real sin probar')
        return
    carpetas = resolve_bridge._carpetas_del_lnk(real)
    esperar(any(os.path.isfile(os.path.join(c, 'Resolve.exe')) for c in carpetas), f'el .lnk real no dio la carpeta de Resolve: {carpetas}')


@caso('Resolve Windows')
def win_sin_resolve_no_repite_la_busqueda():
    llamadas = []
    resolve_bridge._DIR_RESOLVE[:] = [None, 0.0]
    with disco_falso(plataforma='win32'), parches((resolve_bridge, '_resolve_dir_extra', lambda: llamadas.append(1))):
        for _ in range(20):
            resolve_bridge._resolve_dir_windows()
    resolve_bridge._DIR_RESOLVE[:] = [None, 0.0]
    esperar(len(llamadas) == 1, f'sin Resolve se buscó {len(llamadas)} veces en 20 consultas (debía 1 por minuto)')


# ---------------------------------------------------------------------------------------------------------------------------------------
# B. ¿Hay Resolve? (Mac)
# ---------------------------------------------------------------------------------------------------------------------------------------
def detectar_mac(carpetas=(), archivos=(), prefs=None):
    with disco_falso(archivos, carpetas, plataforma='darwin'):
        return motivo_mp4(prefs)


@caso('Resolve Mac')
def mac_resolve_normal():
    esperar(detectar_mac(['/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/MacOS']) is None)


@caso('Resolve Mac')
def mac_resolve_studio_con_otro_nombre():
    esperar(detectar_mac(['/Applications/DaVinci Resolve Studio/DaVinci Resolve Studio.app/Contents/MacOS']) is None)


@caso('Resolve Mac')
def mac_resolve_en_applications_del_usuario():
    home = str(pathlib.Path.home()).replace('\\', '/')
    esperar(detectar_mac([home + '/Applications/DaVinci Resolve.app/Contents/MacOS']) is None)


@caso('Resolve Mac')
def mac_solo_ajustes_residuales():
    esperar(detectar_mac(['/Library/Application Support/Blackmagic Design/DaVinci Resolve']) == 'sin_resolve')


@caso('Resolve Mac')
def mac_mcp_ruta_oficial():
    exe = '/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Applications/ResolveMCP'
    with disco_falso([exe], plataforma='darwin'):
        r = resolve_mcp.ruta_exe()
    esperar(r is not None and _norm(r) == _norm(exe), str(r))


@caso('Resolve Mac')
def mac_ia_de_texto_no_se_intenta():
    # (v5.86: la Mac con Apple Silicon ya tiene el motor —caso motor_qwen_en_mac_con_apple_silicon—; la Intel sigue sin él)
    with parches((sys, 'platform', 'darwin'), (motor_voz, 'ES_MAC', True), (motor_voz, 'SOPORTADO', False)):
        esperar(motor_voz.info_instalado() is None and not ia_texto.activa(), 'en una Mac Intel no hay motor Qwen: no debe intentarse')


# ---------------------------------------------------------------------------------------------------------------------------------------
# C. IA de texto: el protocolo con el proceso del modelo (procesos falsos de verdad)
# ---------------------------------------------------------------------------------------------------------------------------------------
class _ServidorFalso(ia_texto._Servidor):
    def __init__(self, codigo):
        self.modelo = 'falso'
        self.p = subprocess.Popen([sys.executable, '-c', codigo], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.lineas = __import__('queue').Queue()
        self.errores = []
        threading.Thread(target=self._leer, daemon=True).start()
        threading.Thread(target=self._leer_err, daemon=True).start()


def _fake(cuerpo):
    return 'import sys, time, json\nsys.stdin.readline()\n' + cuerpo + '\ntry:\n    sys.stdin.readline()\nexcept Exception:\n    pass\n'


@caso('IA de texto')
def ia_respuesta_normal():
    ok, t = _ServidorFalso(_fake('print("PROGRESO|0.5", flush=True); print("LISTO|x", flush=True)')).pedir('a', 'b', lambda *a: None, timeout=30, sin_senal=5)
    esperar(ok and t == 'x', f'{ok} {t}')


@caso('IA de texto', lento=True)
def ia_lenta_con_latidos_no_se_corta():           # el caso del cliente: 8 GB + Resolve, una tanda tarda más que sin_senal
    cuerpo = 'for _ in range(7):\n    print("LATIDO|", flush=True); time.sleep(1)\nprint("LISTO|ok", flush=True)'
    with parches((ia_texto, 'AVISO_LENTA_S', 2)):
        ok, t = _ServidorFalso(_fake(cuerpo)).pedir('a', 'b', lambda *a: None, timeout=60, sin_senal=3)
    esperar(ok and t == 'ok', f'{ok} {t}')


@caso('IA de texto', lento=True)
def ia_latidos_sin_avance_se_corta():
    cuerpo = 'for _ in range(40):\n    print("LATIDO|", flush=True); time.sleep(1)\nprint("LISTO|ok", flush=True)'
    with parches((ia_texto, 'SIN_AVANCE_S', 4)):
        t0 = time.time()
        ok, t = _ServidorFalso(_fake(cuerpo)).pedir('a', 'b', lambda *a: None, timeout=60, sin_senal=3)
    esperar(not ok and 'no avanzó' in t and time.time() - t0 < 30, f'{ok} {t}')


@caso('IA de texto', lento=True)
def ia_colgada_en_silencio_se_corta():
    t0 = time.time()
    ok, t = _ServidorFalso(_fake('time.sleep(60)')).pedir('a', 'b', lambda *a: None, timeout=60, sin_senal=3)
    esperar(not ok and 'sin responder' in t and time.time() - t0 < 30, f'{ok} {t}')


@caso('IA de texto', lento=True)
def ia_tope_total_da_un_motivo_claro():
    """Revisión 5.71: al agotarse el tope total (con latidos) se informaba la última línea de stderr (la barra de carga) como motivo."""
    cuerpo = 'import sys\nsys.stderr.write("Loading checkpoint shards: 100%\\n"); sys.stderr.flush()\nfor _ in range(30):\n    print("LATIDO|", flush=True); time.sleep(1)'
    ok, t = _ServidorFalso(_fake(cuerpo)).pedir('a', 'b', lambda *a: None, timeout=4, sin_senal=3)
    esperar(not ok and 'no terminó en 4 s' in t, f'{ok} {t}')


@caso('IA de texto')
def ia_proceso_muere_da_su_error():
    ok, t = _ServidorFalso('import sys\nsys.stdin.readline()\nsys.stderr.write("CUDA out of memory\\n"); sys.exit(3)').pedir('a', 'b', lambda *a: None, timeout=30, sin_senal=5)
    esperar(not ok and 'out of memory' in t, f'{ok} {t}')


@caso('IA de texto')
def ia_linea_error():
    ok, t = _ServidorFalso(_fake('print("ERROR|RuntimeError: sin VRAM", flush=True)')).pedir('a', 'b', lambda *a: None, timeout=30, sin_senal=5)
    esperar(not ok and 'sin VRAM' in t, f'{ok} {t}')


@caso('IA de texto')
def ia_ruta_temporal_con_tildes():
    """El usuario se llama «José Peña»: el pedido viaja por un JSON en %TEMP%; el modelo lo lee y escribe la salida."""
    carpeta = tempfile.mkdtemp(prefix='cc_José Peña Ñ ')
    entrada = os.path.join(carpeta, 'pedido.json')
    salida = os.path.join(carpeta, 'pedido.out.json')
    with open(entrada, 'w', encoding='utf-8') as f:
        json.dump({'palabras': ['hola', 'canción']}, f, ensure_ascii=False)
    cuerpo = ('orden = json.loads(sys.stdin.readline())\n'
              'datos = json.load(open(orden["entrada"], encoding="utf-8"))\n'
              'json.dump({"correcciones": {"1": datos["palabras"][1].upper()}}, open(orden["salida"], "w", encoding="utf-8"), ensure_ascii=False)\n'
              'print("LISTO|" + orden["salida"], flush=True)\nsys.stdin.readline()')
    s = _ServidorFalso('import sys, json\n' + cuerpo)
    ok, t = s.pedir(entrada, salida, lambda *a: None, timeout=30, sin_senal=5)
    datos = json.load(open(salida, encoding='utf-8')) if ok else {}
    __import__('shutil').rmtree(carpeta, ignore_errors=True)
    esperar(ok and datos.get('correcciones', {}).get('1') == 'CANCIÓN', f'{ok} {t} {datos}')


@caso('IA de texto')
def ia_servidor_real_manda_latidos():
    """motor_texto.servidor() de verdad (modelo sustituido por un sleep): mientras trabaja tiene que decir LATIDO."""
    guion = ('import sys, time\nsys.path.insert(0, %r)\nimport motor_texto as m\nm.cargar = lambda p: (None, None, "repo", "cpu")\n'
             'm.calentar = lambda t, mo: None\nm.analizar_con = lambda *a: (time.sleep(%d), m.decir("LISTO", "x"))\nm.servidor(None, 3)\n'
             % (os.path.join(RAIZ, '2_recursos', 'motor_qwen'), 4 if RAPIDO else 17))
    r = subprocess.run([sys.executable, '-c', guion], input='{"entrada":"a","salida":"b"}\n', capture_output=True, text=True, timeout=90)
    lineas = r.stdout.split()
    esperar('LISTA|repo' in lineas and 'LISTO|x' in lineas and (RAPIDO or 'LATIDO|' in lineas), r.stdout + r.stderr[-400:])


# ---------------------------------------------------------------------------------------------------------------------------------------
# D. IA de texto: respaldos y desactivación (analizar() con servidores sustituidos)
# ---------------------------------------------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def ia_simulada(comportamiento):
    """comportamiento(modelo) -> (ok, texto). Escribe la salida cuando ok."""
    llamados = []

    class S:
        def __init__(self, m):
            self.modelo = m

        def vivo(self):
            return True

        def pedir(self, entrada, salida, linea, **k):
            llamados.append(self.modelo)
            ok, t = comportamiento(self.modelo)
            if ok:
                with open(salida, 'w', encoding='utf-8') as f:
                    json.dump({'correcciones': {'0': 'Hola'}, 'pesos': {}, 'emojis': {}}, f)
            return ok, t

        def cerrar(self):
            pass

    with parches((ia_texto, '_Servidor', S), (ia_texto, '_leer_cache', lambda c: None), (ia_texto, '_guardar_cache', lambda c, d: None),
                 (motor_voz, 'info_instalado', lambda: {'modelo_texto': 'gemma4'}), (motor_voz, 'modelo_texto', lambda *a, **k: 'gemma4'),
                 (ia_texto, '_respaldos', lambda m: ['1.7B'] if m != '1.7B' else []), (ia_texto, '_reg', lambda: None)):
        ia_texto._SRV['s'] = None
        ia_texto._PREFERIDO['m'] = None
        ia_texto._FALLOS.update(n=0, avisado=False)
        try:
            yield llamados
        finally:
            ia_texto._SRV['s'] = None
            ia_texto._PREFERIDO['m'] = None
            ia_texto._FALLOS.update(n=0, avisado=False)


PAL = [{'word': 'hola'}]


@caso('IA de texto')
def ia_grande_falla_ligera_salva():
    with ia_simulada(lambda m: (m == '1.7B', 'sin responder 100 s')) as ll:
        r = ia_texto.analizar(PAL)
        esperar(r['correcciones'] == {0: 'Hola'} and ll == ['gemma4', '1.7B'], f'{r} {ll}')
        ia_texto.analizar(PAL)
        esperar(ll[-1] == '1.7B' and len(ll) == 3, f'la segunda vez debe ir directa a la ligera: {ll}')


@caso('IA de texto')
def ia_dos_fallos_desactiva_sin_perder_tiempo():
    with ia_simulada(lambda m: (False, 'sin responder 100 s')) as ll:
        for _ in range(2):
            try:
                ia_texto.analizar(PAL)
            except RuntimeError:
                pass
        n = len(ll)
        esperar(not ia_texto.activa(), 'tras 2 fallos activa() debe ser False (el editor usa el diccionario)')
        try:
            ia_texto.analizar(PAL)
            esperar(False, 'debía lanzar')
        except RuntimeError as e:
            esperar('desactivada' in str(e) and len(ll) == n, f'{e} {ll}')


@caso('IA de texto')
def ia_vuelve_tras_un_fallo():
    estado = {'n': 0}

    def comp(m):
        estado['n'] += 1
        return estado['n'] > 2, 'falló'
    with ia_simulada(comp):
        try:
            ia_texto.analizar(PAL)
        except RuntimeError:
            pass
        ia_texto.analizar(PAL)
        with parches((ia_texto, 'disponible', lambda: True)):          # (en una máquina sin la IA instalada, como las de GitHub, fallaba siempre)
            esperar(ia_texto._FALLOS['n'] == 0 and ia_texto.activa(), str(ia_texto._FALLOS))


# ---------------------------------------------------------------------------------------------------------------------------------------
# E. Qué IA de texto y qué torch le tocan a cada equipo
# ---------------------------------------------------------------------------------------------------------------------------------------
TODOS = ['gemma4', '1.7B']


def elegir(total, libre, hay=TODOS):
    with parches((motor_voz, 'modelos_texto_descargados', lambda: list(hay)), (motor_voz, 'vram_total_gb', lambda: total),
                 (motor_voz, 'vram_para_ia_gb', lambda: libre)):
        return motor_voz.modelo_texto({})


@caso('Equipo y GPU')
def gpu_24gb_libre_usa_la_mejor():
    esperar(elegir(24, 22) == 'gemma4')


@caso('Equipo y GPU')
def gpu_16gb_con_resolve_baja_a_la_ligera():
    esperar(elegir(16, 7) == '1.7B', elegir(16, 7))


@caso('Equipo y GPU')
def programa_cerrado_motores_cerrados():
    """v6.02 (el usuario: «si está cerrado, ninguna IA local debe ejecutarse»): un motor que «trabaja» sin leer stdin (como cargando Gemma) sale
    solo en cuanto el proceso que lo lanzó muere de golpe; y los tres lanzadores dejan su pid en CINECAPTIONS_PADRE."""
    import subprocess
    raiz = pathlib.Path(CODIGO).parent
    for archivo in ('motor_voz.py', 'ia_texto.py', 'motor_compat.py'):
        esperar("entorno['CINECAPTIONS_PADRE'] = str(os.getpid())" in (pathlib.Path(CODIGO) / archivo).read_text(encoding='utf-8'), f'{archivo} no deja su pid')
    for carpeta, modulo in (('motor_qwen', 'motor_texto'), ('motor_compat', 'worker')):
        ruta = str(raiz / '2_recursos' / carpeta)
        hijo = f'import sys,time,os; sys.path.insert(0,{ruta!r}); import {modulo} as m; m.vigilar_padre(); print(os.getpid(),flush=True); time.sleep(40)'
        padre = ("import os,subprocess,sys,time; e=dict(os.environ); e['CINECAPTIONS_PADRE']=str(os.getpid()); "
                 f"p=subprocess.Popen([sys.executable,'-c',{hijo!r}],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=e); "
                 'print(p.stdout.readline().decode().strip(),flush=True); time.sleep(40)')
        dueno = subprocess.Popen([getattr(sys, '_base_executable', sys.executable), '-c', padre], stdout=subprocess.PIPE, text=True)
        pid = int(dueno.stdout.readline())
        dueno.kill()
        dueno.wait()
        fin = time.time() + 8
        while _pid_vivo(pid) and time.time() < fin:
            time.sleep(0.1)
        vivo = _pid_vivo(pid)
        if vivo:
            subprocess.run(['taskkill', '/F', '/PID', str(pid)] if sys.platform == 'win32' else ['kill', '-9', str(pid)], capture_output=True)
        esperar(not vivo, f'{modulo}: el motor siguió vivo con el programa cerrado')


@caso('Equipo y GPU')
def instalar_borra_las_ia_viejas():
    """v6.03 (el usuario: «que los instaladores desinstalen las IA viejas»): Qwen3.5-4B y los del motor 1.x se borran siempre; Qwen3-4B solo si
    ya están Gemma y la 1.7B (en una tarjeta mediana es la que se usa); las que sí se usan no se tocan."""
    def armar(base, repos):
        for repo in repos:
            d = pathlib.Path(base) / ('models--' + repo.replace('/', '--')) / 'blobs'
            d.mkdir(parents=True)
            (d / 'peso').write_bytes(b'x' * 2048)
    todos = ['Qwen/Qwen3.5-4B', 'Qwen/Qwen3-ASR-1.7B', 'Qwen/Qwen3-4B-Instruct-2507', 'google/gemma-4-E4B-it', 'Qwen/Qwen3-1.7B',
             'Qwen/Qwen3-ASR-1.7B-hf', 'Qwen/Qwen3-ForcedAligner-0.6B-hf', 'mobiuslabsgmbh/faster-whisper-large-v3-turbo']
    for hay_gemma, borra in ((True, {'Qwen/Qwen3.5-4B', 'Qwen/Qwen3-ASR-1.7B', 'Qwen/Qwen3-4B-Instruct-2507'}),
                             (False, {'Qwen/Qwen3.5-4B', 'Qwen/Qwen3-ASR-1.7B'})):
        with tempfile.TemporaryDirectory() as base:
            armar(base, [r for r in todos if hay_gemma or 'gemma' not in r])
            existe = lambda repo, minimo=0: (pathlib.Path(base) / ('models--' + repo.replace('/', '--'))).is_dir()   # noqa: E731
            avisos = []
            with parches((motor_voz, '_cache_hf', lambda: pathlib.Path(base)), (motor_voz, 'modelo_descargado', existe)):
                hechas = motor_voz.limpiar_ia_viejas(avisos.append)
                otra = motor_voz.limpiar_ia_viejas()
            quedan = {r for r in todos if existe(r)}
            esperar({r for r, _gb in hechas} == borra, f'gemma={hay_gemma}: borró {hechas}')
            esperar(quedan == {r for r in todos if hay_gemma or 'gemma' not in r} - borra, f'gemma={hay_gemma}: quedan {quedan}')
            esperar(len(avisos) == len(borra) and otra == [], f'avisos {avisos}; la segunda pasada {otra}')
    fuente = (pathlib.Path(CODIGO) / 'vigilancia.py').read_text(encoding='utf-8')
    esperar('motor_voz.limpiar_ia_viejas()' in fuente, 'el chequeo de arranque no limpia (las actualizaciones silenciosas van con /sinmodelo)')


def _pid_vivo(pid):
    import subprocess
    if sys.platform == 'win32':
        r = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True, errors='replace', creationflags=0x08000000)
        return str(pid) in (r.stdout or '')
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


@caso('Equipo y GPU')
def gpu_8gb_rtx5050_del_cliente():
    m = elegir(8, 2.5, ['1.7B'])
    esperar(m == '1.7B', m)
    usa = dict((c[0], c[4]) for c in motor_voz.MODELOS_TEXTO)[m]
    # MEDIDO 2026-11-05 (i5-12400 + RTX 5070 Ti, 168 palabras, 1.7B): GPU libre 23 s · GPU con 2,5 GB libres 28 s (Windows desaloja lo que no
    # se usa) · CPU 297 s. Pasarla a la CPU cuando «no cabe» sería 10 veces peor: se queda en la GPU y los LATIDOS evitan que la corten.
    esperar(usa > 2.5, 'la 1.7B debería ocupar más de 2,5 GB (si no, revisar MODELOS_TEXTO)')


@caso('Equipo y GPU')
def sin_nvidia_no_rompe():
    esperar(elegir(0, 0, ['1.7B']) == '1.7B')


@caso('Equipo y GPU', solo_windows=True)
def torch_por_driver():
    casos = {None: 'cpu', 560: 'cu128', 585: 'cu130', 595: 'cu132', 610: 'cu132', 0: 'cu128'}
    for driver, esperado in casos.items():
        with parches((motor_voz, 'hay_gpu_nvidia', lambda: driver is not None), (motor_voz, '_driver_nvidia', lambda: driver or 0)):
            v, ver = motor_voz.torch_para_este_equipo()
        esperar(v == esperado and ver == motor_voz.TORCH[v], f'driver {driver}: {v} {ver} (esperaba {esperado})')


@caso('Equipo y GPU')
def torch_soporta_rtx_50():
    """Las RTX 50 (Blackwell, sm_120) necesitan torch con CUDA 12.8 o más: ninguna variante GPU puede ser más vieja."""
    for v in ('cu128', 'cu130', 'cu132'):
        esperar(int(v[2:]) >= 128 and v in motor_voz.TORCH, v)


# ---------------------------------------------------------------------------------------------------------------------------------------
# F. El Registro explica bien cada error (la tarjeta que ve el cliente)
# ---------------------------------------------------------------------------------------------------------------------------------------
TARJETAS = [
    ('error', 'GO · timeline', 'No hay DaVinci Resolve en este equipo. Suelta un video en CineCaptions y pulsa GO: te lo devuelvo con los subtítulos puestos.',
     'Falta el video'),
    ('error', 'GO · timeline', 'Tienes elegido «Video sin editores (DaVinci y Premiere)» (Ajustes > General). Suelta un video en CineCaptions y pulsa GO, o elige «Usar con DaVinci Resolve» para trabajar con el timeline de Resolve.',
     'modo «Video sin editores»'),
    ('error', 'GO · timeline', 'Tienes elegido «Usar con Premiere Pro» (Ajustes > General). Suelta un video en CineCaptions y pulsa GO: lo coloco en Premiere Pro.',
     'GO trabaja con Premiere Pro'),
    ('error', 'GO · resolve', 'No pude colocar en Premiere Pro: Premiere Pro no contestó. Ábrelo con un proyecto y, si no se conecta, abre una vez Ventana > Extensiones > CineCaptions. Luego pulsa GO otra vez.',
     'Premiere Pro no contestó'),
    ('aviso', 'IA de texto', 'La IA de texto (1.7B) falló: la IA de texto se quedó sin responder 100 s', 'IA de texto'),
    ('aviso', 'IA de texto', 'La IA de texto falló 2 veces seguidas: sigo con el motor de reglas (sin corrección por IA) hasta reiniciar el programa.', 'IA de texto'),
    ('aviso', 'ortografía', 'La IA de texto no pudo corregir la ortografía; la corrijo con el diccionario. (RuntimeError: x)', 'IA de texto'),
    # v6.10 (errores.log real): el enlace LOCAL con Resolve no es «Sin conexión a internet»
    ('aviso', 'Resolve', 'Resolve no pudo con un script: ConnectionError: ResolveMCP se cerró', 'enlace con DaVinci Resolve'),
    ('aviso', 'Resolve', 'Resolve no pudo con un script: ResolveMCP se cerró ([Errno 22] Invalid argument)', 'enlace con DaVinci Resolve'),
    ('error', 'descarga', 'No se pudo descargar tras 4 intentos: ConnectionError: la conexión se cortó a los 10 de 20 bytes', 'internet'),
    # v6.16 (informe #217): los tres avisos del mismo certificado, a la misma tarjeta
    ('error', 'Parecido entre frases · descargar el modelo', 'ConnectionError: No se pudo descargar tras 5 intentos: <urlopen error [SSL: '
     'CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate in certificate chain>', 'intercepta la conexión'),
    ('aviso', 'motor de voz', 'Motor de voz e IA: no quedó reparado (la conexión segura con huggingface.co está interceptada por «X»); lo intento otra vez '
     'mañana. Mientras, la voz va con Whisper.', 'intercepta la conexión'),
    ('error', 'arranque', 'Falla al iniciar: Motor de IA (Qwen3) — falta el modelo de voz Qwen3-ASR: no se pudo descargar porque la conexión segura con '
     'huggingface.co está interceptada por «X»', 'intercepta la conexión'),
    # v6.10: errores que escribe el propio programa y salían como «un problema que no reconoce»
    ('error', 'ajustes', 'No pude guardar tus ajustes: otro programa (como el antivirus o una copia de seguridad) tenía abierto «preferencias.json». '
                         'Lo que ya tenías sigue intacto; vuelve a cambiar el ajuste en un momento.', 'no se guardaron'),
    ('error', 'Ajustes · Premiere Pro', 'No pude preparar Premiere Pro', 'panel de Premiere'),
    ('error', 'Ajustes · Premiere Pro', 'No pude instalar el panel de CineCaptions en Premiere Pro', 'panel de Premiere'),
    ('aviso', 'Premiere Pro', 'No pude poner al día el panel de CineCaptions para Premiere Pro.', 'panel de Premiere'),
]


@caso('Registro')
def registro_cada_error_su_tarjeta():
    malas = []
    for nivel, origen, msg, titulo in TARJETAS:
        a = registro_ayuda.explicar(types.SimpleNamespace(nivel=nivel, mensaje=msg, origen=origen, detalle=''))
        if titulo.lower() not in str(a[0]).lower():
            malas.append(f'«{msg[:60]}…» → «{a[0]}» (esperaba «{titulo}»)')
    esperar(not malas, '\n      '.join(malas))


@caso('Registro')
def registro_pasos_sin_menus_que_no_existen():
    """Los pasos de las tarjetas no pueden mandar a menús quitados de Ajustes (v5.69 quitó «Voz e IA»)."""
    viejos = re.compile(r'Ajustes\s*>\s*Voz e IA|Ajustes\s*>\s*IA\b')
    malas = [t for _p, t, _q, pasos, _i in registro_ayuda._COMPILADAS for p in pasos if viejos.search(p)]
    esperar(not malas, str(malas))


@caso('Registro')
def ningun_idioma_ofrecido_sale_en_espanol():
    """v6.10: el selector ofrece nl, tr y pl desde la 5.71 sin catálogo y quien los elegía veía todo en español. Cada idioma ofrecido carga
    un catálogo (el suyo o, si falta, el inglés)."""
    import i18n
    malas = []
    for codigo in i18n.IDIOMAS_UI:
        if codigo == 'es':
            continue
        textos, _nombres = i18n._cargar(codigo)
        if textos.get('Generar') in (None, 'Generar'):
            malas.append(f'{codigo}: «Generar» → {textos.get("Generar")!r}')
    esperar(not malas, ' | '.join(malas))


# ---------------------------------------------------------------------------------------------------------------------------------------
# Estilos (v6.10, banco de casos de los 9 estilos): habla rápida y palabras larguísimas
# ---------------------------------------------------------------------------------------------------------------------------------------
def _dicho(texto, ritmo=1.0, t0=0.3):
    """Palabras con tiempos como los da la voz: cada una dura según sus letras (~0,06 s por letra); ritmo < 1 = más rápido."""
    out, t = [], t0
    for w in texto.split():
        dur = max(0.12, 0.062 * (sum(ch.isalnum() for ch in w) or 1)) * ritmo
        out.append({'word': w, 'start': round(t, 3), 'end': round(t + dur, 3)})
        t += dur + 0.04 * ritmo + (0.25 * ritmo if w[-1:] in '.,!?' else 0.0)
    return out


@caso('Estilos')
def estilos_van_con_la_voz_aunque_se_hable_rapido():
    """Cada bloque duraba al menos 0,6 s y, si la voz ya iba por el siguiente, el siguiente se retrasaba: a ~5 palabras por segundo el Estilo 7
    acababa 4 s tarde y después del video, y los 5, 8 y 9 iban 0,54 s tarde. Ningún bloque entra más de 0,5 s después de su primera palabra ni
    acaba después del video (solo se juntan bloques cuando el retraso pasa de 0,3 s: a ritmo normal cada estilo conserva sus bloques)."""
    import mezcla_planificador as MP
    texto = ('Mira esto es una prueba de habla muy veloz para ver si los bloques aguantan el ritmo sin pisarse ni perder palabras en ningún '
             'momento del video que estamos haciendo hoy porque mucha gente habla así de rápido en sus reels y tiktoks')
    pal = _dicho(texto, ritmo=0.65)
    fin = pal[-1]['end'] + 1.0
    malas = []
    for tema in ('t3', 't4', 't5', 't7', 't8', 't9'):
        res = MP.planificar(pal, [tema], idioma='es', fin_video=fin)
        cues = sorted((res.get('kinetic') or []) + (res.get('guion') or []), key=lambda c: c['start'])
        puntero, peor = 0, 0.0
        for c in cues:
            if c['end'] > fin + 0.05:
                malas.append(f'{tema}: un bloque acaba en {c["end"]:.2f} s y el video en {fin:.2f}')
                break
            primera = next((str(r.get('texto') or '').split()[0].lower()[:5] for r in c.get('runs') or [] if str(r.get('texto') or '').strip()), '')
            for j in range(puntero, min(len(pal), puntero + 8)):
                if primera and pal[j]['word'].lower()[:5] == primera:
                    peor, puntero = max(peor, c['start'] - pal[j]['start']), j + 1
                    break
        if peor > 0.5:
            malas.append(f'{tema}: un bloque entra {peor:.2f} s tarde')
    esperar(not malas, ' | '.join(malas))


@caso('Estilos')
def estilo2_linea_larguisima_dentro_del_cuadro():
    """La línea pequeña del Estilo 2 no bajaba de zoom 0,4 y una URL con un hashtag se salía del cuadro por los dos lados (x de −164 a 1244 px);
    la palabra grande no bajaba de 0,3 y una palabra de 40 letras se pasaba de la zona segura. Toda la tinta queda dentro del cuadro."""
    import numpy as np
    import mezcla_planificador as MP
    import render_temas as RT
    pal = _dicho('El electroencefalografista y el otorrinolaringólogo hablaron anticonstitucionalmente del esternocleidomastoideo y del ácido '
                 'desoxirribonucleico en www.cinemaproductionsguatemala.com #EmprendimientoDigital2026 superextraordinariamente')
    res = MP.planificar(pal, ['t2'], idioma='es', fin_video=pal[-1]['end'] + 1.0)
    malas = []
    for c in res.get('guion') or []:
        for capa in RT.capas_de_cue({'tipo': 'guion', 'pack': 'Referencia'}, c, 1.0, 0.0, 0.0):
            a = np.asarray(capa['a'])[..., 0] if np.asarray(capa['a']).ndim == 3 else np.asarray(capa['a'])
            ys, xs = np.nonzero(a > 0.16)
            if len(xs) and (capa['x'] + xs.min() < 0 or capa['x'] + xs.max() >= 1080):
                malas.append(f'«{capa.get("rol")}» de x {capa["x"] + xs.min()} a {capa["x"] + xs.max()} (cuadro de 1080)')
    esperar(not malas, ' | '.join(malas[:4]))


@caso('Subtítulos importados')
def srt_y_vtt_dan_palabras_con_tiempos():
    """v6.10 (P28): un .srt (también en la codificación de Windows y sin líneas en blanco), un .vtt con cabecera y notas y uno automático de
    YouTube (cada bloque repite la línea del anterior) dan las palabras en orden y sin repetir; lo que no son subtítulos da ValueError."""
    import importar_subtitulos as IS
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_subs_'))
    casos_ok = {
        'a.srt': ('cp1252', '1\r\n00:00:01,000 --> 00:00:03,000\r\n<i>JUAN: Canción</i> [Música]\r\n\r\n2\r\n00:00:03,500 --> 00:00:05,000\r\n- de la mañana\r\n'),
        'b.srt': ('utf-8', '1\n00:00:01,000 --> 00:00:02,000\nuno\n2\n00:00:02,500 --> 00:00:03,000\ndos\n'),
        'c.vtt': ('utf-8', 'WEBVTT\n\nNOTE nota\n\nx\n00:01.000 --> 00:02.000 align:start\nHello <b>world</b>\n'),
        'd.vtt': ('utf-8', 'WEBVTT\n\n00:00:00.000 --> 00:00:02.000\n \nhola<00:00:00.500><c> a</c><c> todos</c>\n\n00:00:02.000 --> 00:00:04.000\n'
                           'hola a todos\nhoy<c> cocinamos</c>\n\n'),
    }
    esperado = {'a.srt': 'Canción de la mañana', 'b.srt': 'uno dos', 'c.vtt': 'Hello world', 'd.vtt': 'hola a todos hoy cocinamos'}
    malas = []
    for nombre, (cod, texto) in casos_ok.items():
        (carpeta / nombre).write_bytes(texto.encode(cod))
        try:
            pal = IS.cargar(carpeta / nombre)['palabras']
        except Exception as e:
            malas.append(f'{nombre}: {e}')
            continue
        dicho = ' '.join(w['word'] for w in pal)
        if dicho != esperado[nombre]:
            malas.append(f'{nombre}: «{dicho}» (esperaba «{esperado[nombre]}»)')
        if any(b['start'] < a['end'] for a, b in zip(pal, pal[1:])) or any(w['end'] <= w['start'] for w in pal):
            malas.append(f'{nombre}: tiempos que se pisan o vacíos')
    for nombre, texto in (('e.srt', ''), ('f.srt', 'esto no es un subtítulo\n'), ('g.srt', '1\n00:00:01,000 --> 00:00:02,000\n[Música]\n')):
        (carpeta / nombre).write_text(texto, encoding='utf-8')
        try:
            IS.cargar(carpeta / nombre)
            malas.append(f'{nombre}: se aceptó')
        except ValueError:
            pass
    esperar(not malas, ' | '.join(malas))


@caso('Subtítulos importados')
def idioma_de_un_video_no_pasa_al_siguiente():
    """v6.10: el idioma que detectó Whisper se guardaba para siempre: un GO con la voz de la caché, con Qwen o con subtítulos importados
    decía el idioma del video ANTERIOR. Tras olvidar_idioma (GO lo llama antes de cada video) sale el de las palabras."""
    import subtitle_transcriber as st
    st._IDIOMA_DETECTADO['v'] = 'en'
    pal = [{'word': w} for w in 'hoy te voy a enseñar cómo ganamos dinero con este truco que nadie te cuenta'.split()]
    st.olvidar_idioma()
    esperar(st.idioma_detectado(pal) == 'es', f'idioma: {st.idioma_detectado(pal)!r}')


@caso('Estilos')
def mp4_horizontal_deja_margen_abajo():
    """«Video sin editores» en horizontal: los Estilos 7 y 8 caían fuera del cuadro y se metían con un 3 % de margen (a ~15 px del borde, bajo la
    barra del reproductor). Un bloque que se sale por abajo queda al menos HORIZONTAL_MARGEN_Y por encima del borde; en vertical, como antes."""
    import numpy as np
    import render_sin_resolve as RSR
    def bloque(s, dx, dy):
        return [{'a': np.ones((60, 400, 1), np.float32), 'rgb': np.ones((60, 400, 3), np.float32), 'x': 760, 'y': 1050, 't0': 0.0, 't1': 1.0}]
    capas = RSR._encajar(bloque, 1.0, 0.0, 0.0, 1920, 1080)
    abajo = max(c['y'] + c['a'].shape[0] for c in capas)
    malas = [] if abajo <= 1080 * (1 - RSR.HORIZONTAL_MARGEN_Y) + 1 else [f'horizontal: acaba en y={abajo} (de 1080)']
    capas_v = RSR._encajar(lambda s, dx, dy: [dict(bloque(s, dx, dy)[0], y=1900)], 1.0, 0.0, 0.0, 1080, 1920)
    abajo_v = max(c['y'] + c['a'].shape[0] for c in capas_v)
    if abs(abajo_v - 1920 * 0.97) > 2:
        malas.append(f'vertical: acaba en y={abajo_v} (se esperaba el 3 % de siempre)')
    esperar(not malas, ' | '.join(malas))


# ---------------------------------------------------------------------------------------------------------------------------------------
# G. Telemetría de errores (v5.71): lo que llega a pagos/errores.php, con un servidor falso en 127.0.0.1
# ---------------------------------------------------------------------------------------------------------------------------------------
import http.server  # noqa: E402
import urllib.parse  # noqa: E402

import licencia  # noqa: E402
import registro  # noqa: E402
import telemetria_errores as tel  # noqa: E402

# v6.02: TODA la batería escribe su Registro en una carpeta temporal. Antes los casos sin parche propio (actualizaciones 9.99, el panel de
# Premiere…) dejaban sus líneas en el cinecaptions.log REAL del equipo («Actualización a 9.99: se instala sola…» sin que nadie actualizara).
_LOGS_SIMULACION = pathlib.Path(tempfile.mkdtemp(prefix='cc_log_sim_'))
registro.ARCHIVO = _LOGS_SIMULACION / 'cinecaptions.log'
registro.ARCHIVO_ERRORES = _LOGS_SIMULACION / 'errores.log'


class _ServidorErrores:
    """Como errores.php: formulario normal o (v5.72, con capturas) multipart. `archivos` = [{nombre: bytes}] por petición.
    `codigo_con_archivos`: el código que da si la petición trae capturas (413 = «demasiado grande»)."""
    def __init__(self):
        self.peticiones = []
        self.archivos = []
        self.codigo = 200
        self.codigo_con_archivos = None
        dueno = self

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                crudo = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                tipo = self.headers.get('Content-Type') or ''
                campos, archivos = {}, {}
                if tipo.startswith('multipart/form-data'):
                    import email.parser
                    import email.policy
                    msg = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(
                        b'Content-Type: ' + tipo.encode('ascii') + b'\r\n\r\n' + crudo)
                    for parte in msg.iter_parts():
                        nombre = parte.get_param('name', header='content-disposition')
                        if parte.get_filename():
                            archivos[nombre] = parte.get_payload(decode=True)
                        else:
                            campos[nombre] = parte.get_payload(decode=True).decode('utf-8')
                else:
                    campos = {k: v[0] for k, v in urllib.parse.parse_qs(crudo.decode('utf-8')).items()}
                dueno.peticiones.append(campos)
                dueno.archivos.append(archivos)
                codigo = dueno.codigo_con_archivos if archivos and dueno.codigo_con_archivos else dueno.codigo
                self.send_response(codigo)
                if dueno.codigo in (429, 503):
                    self.send_header('Retry-After', '3600')
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"ok":true}')

            def log_message(self, *a):
                pass
        self.srv = http.server.HTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.srv.server_port}/pagos/errores.php'

    def errores(self):
        return [e for p in self.peticiones for e in json.loads(p['errores'])]

    def cerrar(self):
        self.srv.shutdown()


@contextlib.contextmanager
def telemetria(con_licencia=True, codigo=200):
    srv = _ServidorErrores()
    srv.codigo = codigo
    carpeta = tempfile.mkdtemp(prefix='cc_tel_')
    lic = {'clave': 'CC-AAAA-BBBB-CCCC-DDDD', 'plataforma': 'cinecaptions'} if con_licencia else None
    tel._PENDIENTES.clear(), tel._COLA.clear(), tel._CONTADAS.clear(), tel._CAPTURADAS.clear(), tel._CAPTURAS_MEM.clear(), tel._RECIENTES.clear()
    tel._ESTADO.update(enviados=0, pausa_hasta=0.0, ultimo_envio={}, capturas=0)
    # (v5.72: las capturas, también en la carpeta temporal: nunca en ~/DaVinciSubtitles/errores_capturas del usuario)
    with parches((tel, 'URL', srv.url), (tel, 'ARCHIVO', pathlib.Path(carpeta) / 'errores_por_enviar.json'), (tel, 'ESPERA_LOTE_S', 0),
                 (tel, 'CAPTURAS', pathlib.Path(carpeta) / 'errores_capturas'),
                 # v5.72: la ficha del equipo NUNCA al servidor real desde las pruebas (puerto cerrado) ni su huella en ~/DaVinciSubtitles
                 (tel, 'URL_FICHA', 'http://127.0.0.1:9/nada'), (tel, 'FICHA_ENVIADA', pathlib.Path(carpeta) / 'ficha_enviada.json'),
                 (licencia, 'local', lambda: lic), (licencia, 'id_equipo', lambda: '3F2A-91BC-04DE-77A1')):
        try:
            yield srv
        finally:
            srv.cerrar()
            tel._PENDIENTES.clear(), tel._COLA.clear(), tel._CONTADAS.clear(), tel._CAPTURADAS.clear(), tel._CAPTURAS_MEM.clear(), tel._RECIENTES.clear()
            __import__('shutil').rmtree(carpeta, ignore_errors=True)


def _error(msg='GO no pudo terminar: KeyError: 7', origen='GO · colocar', detalle=''):
    casa = str(pathlib.Path.home())
    return registro.Entrada('error', msg, origen, detalle or f'Traceback:\n  File "{casa}\\Videos\\mi video.mp4", line 3\nKeyError: 7')


def _ciclo(*entradas):
    for e in entradas:
        tel._al_anotar(e)
    tel._procesar_cola()
    tel._enviar()


@caso('Telemetría de errores')
def tel_manda_el_error_sin_la_carpeta_del_usuario():
    with telemetria() as srv:
        _ciclo(_error())
        errs = srv.errores()
        esperar(len(srv.peticiones) == 1 and len(errs) == 1, f'{len(srv.peticiones)} peticiones')
        p, e = srv.peticiones[0], errs[0]
        casa = str(pathlib.Path.home())
        todo = json.dumps(p, ensure_ascii=False)
        esperar(p['clave'] == 'CC-AAAA-BBBB-CCCC-DDDD' and p['equipo'] == '3F2A-91BC-04DE-77A1' and p.get('version') and p.get('so'), str(p)[:300])
        esperar(casa.lower() not in todo.lower() and casa.replace('\\', '\\\\').lower() not in todo.lower(), 'el informe lleva la carpeta del usuario')
        esperar(re.fullmatch(r'[0-9a-f]{40}', e['firma']) and e['veces'] == 1 and e['titulo'] and 'KeyError' in e['detalle'], str(e)[:300])
        esperar(not tel._PENDIENTES and not tel.ARCHIVO.exists(), 'enviado: no debe quedar pendiente')


@caso('Telemetría de errores')
def tel_sin_rutas_ni_nombres_de_archivos_ni_lo_de_antes():
    """Revisión 5.71: «lo que pasó justo antes» decía de qué trata el video y el nombre del proyecto; las rutas de otros discos y los
    nombres de los videos salían tal cual."""
    logs = pathlib.Path(tempfile.mkdtemp(prefix='cc_log_'))           # (registro.info escribe en los logs: nunca en los del usuario)
    with telemetria() as srv, parches((registro, 'ARCHIVO', logs / 'cinecaptions.log'), (registro, 'ARCHIVO_ERRORES', logs / 'errores.log')):
        registro.info('La IA entendió el video: boda · discurso del padrino · tono emotivo', 'IA')
        registro.info('Timeline «Boda Maria Lopez» armado con tu video en el proyecto «Boda Maria Lopez»', 'GO')
        e = registro.Entrada('error', "FileNotFoundError: [Errno 2] No such file: 'D:\\Clientes\\Maria Lopez\\boda final.mp4'", 'GO · colocar',
                             'Traceback (most recent call last):\n  File "C:\\Program Files\\CineCaptions\\_internal\\colocacion.py", line 9\n'
                             '  File "E:\\Proyectos\\Juan\\entrevista.mov"\nFileNotFoundError: boda_final.MP4')
        _ciclo(e)
        todo = json.dumps(srv.peticiones, ensure_ascii=False)
        for prohibido in ('Maria', 'Lopez', 'boda', 'padrino', 'Clientes', 'Juan', 'entrevista', 'Proyectos'):
            esperar(prohibido.lower() not in todo.lower(), f'el informe lleva «{prohibido}»')
        esperar('colocacion.py' in todo and 'Program Files' in todo, 'las rutas del PROGRAMA deben quedarse (sirven para el fallo)')
        esperar('archivo.mp4' in todo.lower(), 'debía decir la extensión del archivo anonimizado')
    __import__('shutil').rmtree(logs, ignore_errors=True)


@caso('Telemetría de errores')
def tel_errores_de_arranque_se_mandan():
    """Revisión 5.71: «la sesión anterior se cortó» se anota antes de iniciar() y nunca salía."""
    logs = pathlib.Path(tempfile.mkdtemp(prefix='cc_log_'))
    with telemetria() as srv, parches((tel, 'activo', lambda: True), (tel, '_ESTADO', dict(tel._ESTADO, iniciado=False)),
                                      (registro, 'ARCHIVO', logs / 'cinecaptions.log'), (registro, 'ARCHIVO_ERRORES', logs / 'errores.log')):
        registro.registro().limpiar()
        registro.error('La sesión anterior se cortó en mitad de «GO» (prueba de arranque)', 'arranque')
        try:
            esperar(tel.iniciar(), 'iniciar() debía arrancar')
            esperar(tel.esperar_envios(45) and any('se cortó' in x['mensaje'] for x in srv.errores()), f'{srv.errores()}')   # (45 s: la Mac Intel de GitHub es lenta)
        finally:
            tel.detener()                              # (el hilo no debe seguir vivo en los casos siguientes, ni si esto falla)
    __import__('shutil').rmtree(logs, ignore_errors=True)


@caso('Telemetría de errores')
def tel_al_cerrar_lo_de_la_cola_queda_en_disco():
    with telemetria():
        tel._al_anotar(_error('Fallo justo antes de cerrar'))
        tel._al_salir()                                 # lo que corre atexit
        esperar(tel.ARCHIVO.exists() and len(tel._PENDIENTES) == 1, 'al cerrar, la cola debía quedar en disco')


@caso('Telemetría de errores')
def tel_servidor_guarda_solo_una_parte():
    with telemetria() as srv:
        viejo = tel._post
        tel._post = lambda campos, archivos=None: (srv.peticiones.append(campos), (200, None, {'ok': True, 'guardados': 1}))[1]
        try:
            _ciclo(_error('uno'), _error('dos', 'otro'), _error('tres', 'otro más'))
        finally:
            tel._post = viejo
        esperar(len(tel._PENDIENTES) == 2 and tel._ESTADO['pausa_hasta'] - time.time() > 3000,
                f'quedaban {len(tel._PENDIENTES)} (debían 2) y en pausa una hora')


@caso('Telemetría de errores')
def tel_repeticiones_sin_contar_doble():
    with telemetria() as srv:
        e = _error()
        e.veces = 3
        _ciclo(e)                                   # primera vez: 3
        e.veces = 5
        tel._al_anotar(e)
        tel._procesar_cola()                        # +2 (no 5): queda pendiente por REPETIR_S
        esperar(list(tel._PENDIENTES.values())[0]['veces'] == 2, str(tel._PENDIENTES))
        tel._enviar()
        esperar(len(srv.peticiones) == 1, 'el mismo error no se repite antes de REPETIR_S')
        for f in tel._ESTADO['ultimo_envio']:
            tel._ESTADO['ultimo_envio'][f] -= tel.REPETIR_S + 1
        tel._ESTADO['pausa_hasta'] = 0
        tel._enviar()
        esperar([x['veces'] for x in srv.errores()] == [3, 2], str([x['veces'] for x in srv.errores()]))


@caso('Telemetría de errores')
def tel_mismo_fallo_con_otros_numeros_una_firma():
    esperar(tel.firma('GO · colocar', 'Falló el clip 12 a las 10:41') == tel.firma('GO · colocar', 'Falló el clip 7 a las 11:02'))
    esperar(tel.firma('GO · colocar', 'KeyError: x') != tel.firma('GO · voz', 'KeyError: x'))


@caso('Telemetría de errores')
def tel_avisos_no_se_mandan():
    with telemetria() as srv:
        _ciclo(registro.Entrada('aviso', 'La IA de texto falló', 'IA de texto'), registro.Entrada('info', 'hola', 'x'))
        esperar(not srv.peticiones and not tel._PENDIENTES)


@caso('Telemetría de errores')
def tel_sin_red_queda_en_disco_y_sale_despues():
    with telemetria() as srv:
        url_buena = tel.URL
        tel.URL = 'http://127.0.0.1:9/nada'           # puerto cerrado = sin red
        _ciclo(_error())
        esperar(tel.ARCHIVO.exists() and len(tel._PENDIENTES) == 1 and tel._ESTADO['pausa_hasta'] > time.time(), 'debía quedar en disco y en pausa')
        tel._PENDIENTES.clear()                       # «se reinicia el programa»: lo pendiente se lee del disco
        tel._cargar()
        tel.URL = url_buena
        tel._ESTADO['pausa_hasta'] = 0
        tel._enviar()
        esperar(len(srv.errores()) == 1 and not tel.ARCHIVO.exists(), f'{len(srv.errores())} enviados')


@caso('Telemetría de errores')
def tel_sin_licencia_espera():
    with telemetria(con_licencia=False) as srv:
        _ciclo(_error())
        esperar(not srv.peticiones and len(tel._PENDIENTES) == 1, 'sin licencia no se manda, queda pendiente')


@caso('Telemetría de errores')
def tel_equipo_no_activado_se_descarta():
    with telemetria(codigo=404) as srv:
        _ciclo(_error())
        esperar(len(srv.peticiones) == 1 and not tel._PENDIENTES, 'un 404 no se reintenta')


@caso('Telemetría de errores')
def tel_servidor_saturado_espera():
    with telemetria(codigo=429) as srv:
        _ciclo(_error())
        esperar(len(tel._PENDIENTES) == 1 and tel._ESTADO['pausa_hasta'] - time.time() > 3000, 'un 429 espera su Retry-After')
        tel._enviar()
        esperar(len(srv.peticiones) == 1, 'durante la pausa no se vuelve a pedir')


@caso('Telemetría de errores')
def tel_tope_por_sesion():
    with telemetria() as srv:
        tel._ESTADO['enviados'] = tel.TOPE_SESION
        _ciclo(_error())
        esperar(not srv.peticiones, 'pasado el tope de la sesión no se manda')


@caso('Telemetría de errores')
def tel_anotar_no_bloquea_la_interfaz():
    with telemetria():
        t0 = time.perf_counter()
        for i in range(200):
            tel._al_anotar(_error(f'fallo {i}'))
        ms = (time.perf_counter() - t0) * 1000 / 200
        esperar(ms < 1.0, f'{ms:.2f} ms por error en el hilo que anota')


@caso('Telemetría de errores')
def tel_desde_el_codigo_no_manda():
    viejo = {k: os.environ.pop(k, None) for k in ('CINECAPTIONS_TELEMETRIA', 'CINECAPTIONS_SIN_TELEMETRIA')}
    tenia = hasattr(sys, 'frozen')
    try:
        esperar(not tel.activo(), 'desde el código fuente no debe mandar')
        sys.frozen = True
        esperar(tel.activo(), 'en el .exe sí')
        os.environ['CINECAPTIONS_SIN_TELEMETRIA'] = '1'
        esperar(not tel.activo(), 'CINECAPTIONS_SIN_TELEMETRIA=1 lo apaga')
    finally:
        os.environ.pop('CINECAPTIONS_SIN_TELEMETRIA', None)
        for k, v in viejo.items():
            if v is not None:
                os.environ[k] = v
        if not tenia:
            del sys.frozen


@caso('Telemetría de errores')
def tel_hilo_de_punta_a_punta():
    logs = pathlib.Path(tempfile.mkdtemp(prefix='cc_log_'))           # (registro.error escribe en los logs: nunca en los del usuario)
    with telemetria() as srv, parches((tel, 'activo', lambda: True), (tel, '_ESTADO', dict(tel._ESTADO, iniciado=False)),
                                      (registro, 'ARCHIVO', logs / 'cinecaptions.log'), (registro, 'ARCHIVO_ERRORES', logs / 'errores.log')):
        registro.registro().limpiar()                 # (iniciar() manda lo que ya haya en el Registro: solo lo de este caso)
        try:
            esperar(tel.iniciar(), 'iniciar() debía arrancar')
            registro.error('Algo salió mal en la prueba de punta a punta', 'prueba')
            # v5.88: hasta 60 s (en Windows 11 ARM, todo x64 emulado, 20 s no bastaron) y con lo que vio el servidor si falla
            t0 = time.time()
            vacio = tel.esperar_envios(60)
            esperar(vacio and len(srv.errores()) == 1,
                    f'{len(srv.errores())} errores recibidos en {time.time() - t0:.0f} s · peticiones {len(srv.peticiones)} · '
                    f'cola {len(tel._COLA)} · pendientes {len(tel._PENDIENTES)} · estado {dict((k, v) for k, v in tel._ESTADO.items() if k in ("pausa_hasta", "ultimo_codigo", "iniciado"))}')
        finally:
            tel.detener()                              # (el hilo no debe seguir vivo en los casos siguientes, ni si esto falla)
    __import__('shutil').rmtree(logs, ignore_errors=True)


def _imagen_prueba(ancho=3440, alto=1440):
    from PySide6.QtGui import QColor, QImage, QPainter
    img = QImage(ancho, alto, QImage.Format.Format_RGB32)
    img.fill(QColor('#13121a'))
    p = QPainter(img)
    p.fillRect(100, 100, ancho // 3, alto // 3, QColor('#e0246e'))
    p.end()
    return img


def _con_captura(e, tomas=('pantalla',)):
    """Lo que hace el capturador del hilo de la interfaz (sin pantalla de verdad): las imágenes en memoria para ese error. v5.73: `tomas`
    = las que salieron ('pantalla' y/o 'ventana', en ese orden, como _tomar_capturas)."""
    tel._al_anotar(e)
    tel._procesar_cola()
    medidas = {'pantalla': (3440, 1440), 'ventana': (2293, 960)}
    tel._CAPTURAS_MEM[tel.firma(e.origen, e.mensaje)] = [
        (c, _imagen_prueba(*medidas[c]), {'tipo': c, 'ancho': medidas[c][0], 'alto': medidas[c][1]}) for c in tomas]
    tel._guardar_capturas()


@caso('Telemetría de errores')
def tel_captura_va_con_su_error():
    """v5.72: la captura (JPEG reducido a 1920) viaja en multipart como «captura_<firma>», con equipo_datos, y se borra al llegar."""
    with telemetria() as srv:
        e = _error()
        _con_captura(e)
        f = tel.firma(e.origen, e.mensaje)
        esperar(tel._archivo_captura(f).exists() and tel._PENDIENTES[f].get('captura'), 'la captura debía quedar en disco con su error')
        tel._enviar()
        esperar(len(srv.peticiones) == 1, f'{len(srv.peticiones)} peticiones')
        arch = srv.archivos[0].get('captura_' + f)
        esperar(arch and arch[:3] == b'\xff\xd8\xff' and len(arch) <= tel.CAPTURA_MAX_BYTES, 'debía llegar un JPEG')
        from PySide6.QtGui import QImage
        img = QImage.fromData(arch)
        esperar(img.width() == tel.CAPTURA_ANCHO, f'ancho {img.width()} (debía reducirse a {tel.CAPTURA_ANCHO})')
        esperar(srv.errores()[0].get('captura') == 'pantalla', str(srv.errores()[0])[:200])
        datos = srv.peticiones[0].get('equipo_datos') or ''
        esperar('RAM' in datos and 'CPU' in datos and len(datos) <= 300, f'equipo_datos: {datos!r}')
        esperar(not tel._archivo_captura(f).exists() and not tel._PENDIENTES, 'enviada: la captura debía borrarse')


@caso('Telemetría de errores')
def tel_dos_capturas_pantalla_y_programa():
    """v5.73 (pedido: «2 capturas, una del programa y una de la pantalla completa»): en Windows van las dos, «captura_<firma>» (pantalla) y
    «ventana_<firma>» (la ventana del programa), con ventana: true en su error; al llegar se borran las dos."""
    with telemetria() as srv:
        e = _error()
        _con_captura(e, ('pantalla', 'ventana'))
        f = tel.firma(e.origen, e.mensaje)
        esperar(tel._archivo_captura(f).exists() and tel._archivo_captura(f, 'ventana').exists(), 'las dos debían quedar en disco')
        tel._enviar()
        esperar(len(srv.peticiones) == 1, f'{len(srv.peticiones)} peticiones')
        a = srv.archivos[0]
        esperar(a.get('captura_' + f, b'')[:3] == b'\xff\xd8\xff' and a.get('ventana_' + f, b'')[:3] == b'\xff\xd8\xff', f'archivos: {list(a)}')
        err = srv.errores()[0]
        esperar(err.get('captura') == 'pantalla' and err.get('ventana') is True, str(err)[:200])
        esperar(not list(tel.CAPTURAS.glob('*.jpg')) and not tel._PENDIENTES, 'enviadas: las dos debían borrarse')


@caso('Telemetría de errores')
def tel_solo_la_del_programa_va_como_captura():
    """v5.73: si la de pantalla falla (o en Mac), la del programa va como «captura_<firma>» con captura='ventana': un errores.php anterior
    la guarda igual."""
    with telemetria() as srv:
        e = _error()
        _con_captura(e, ('ventana',))
        f = tel.firma(e.origen, e.mensaje)
        tel._enviar()
        a = srv.archivos[0]
        esperar(('captura_' + f) in a and ('ventana_' + f) not in a, f'archivos: {list(a)}')
        err = srv.errores()[0]
        esperar(err.get('captura') == 'ventana' and not err.get('ventana'), str(err)[:200])


@caso('Telemetría de errores')
def tel_capturas_sueltas_se_limpian():
    """v5.73: al abrir, «<firma>.ventana.jpg» de un error pendiente se conserva; las que no tienen su error se borran."""
    with telemetria():
        e = _error()
        _con_captura(e, ('pantalla', 'ventana'))
        f = tel.firma(e.origen, e.mensaje)
        tel._guardar()
        huerfana = tel.CAPTURAS / (('0' * 40) + '.ventana.jpg')
        huerfana.write_bytes(b'\xff\xd8\xff')
        tel._PENDIENTES.clear()
        tel._cargar()
        esperar(tel._archivo_captura(f).exists() and tel._archivo_captura(f, 'ventana').exists(), 'las del error pendiente debían quedarse')
        esperar(tel._PENDIENTES.get(f, {}).get('ventana') and not huerfana.exists(), 'la huérfana debía borrarse')


@caso('Telemetría de errores')
def tel_captura_grande_reintenta_sin_ella():
    """v5.72: si el servidor dice 413 (o 400: PHP tiró el formulario por post_max_size), el error sale sin captura (v5.73: sin las dos)."""
    with telemetria() as srv:
        srv.codigo_con_archivos = 413
        e = _error()
        _con_captura(e, ('pantalla', 'ventana'))
        tel._enviar()
        esperar(len(srv.peticiones) == 1 and len(tel._PENDIENTES) == 1, 'con 413 el error debía quedarse')
        esperar(not any(d.get('captura') or d.get('ventana') for d in tel._PENDIENTES.values()) and not list(tel.CAPTURAS.glob('*.jpg')),
                'sin sus capturas')
        tel._ESTADO['pausa_hasta'] = 0
        tel._enviar()
        esperar(len(srv.peticiones) == 2 and not srv.archivos[1] and not tel._PENDIENTES, 'la segunda vez, sin captura y guardado')


@caso('Telemetría de errores')
def tel_capturas_una_por_error_y_tope():
    """v5.72: una captura por error DISTINTO y CAPTURAS_SESION por sesión; nada de capturas sin capturador (sin Qt)."""
    pedidas = []

    class Falso:
        class pedir:
            emit = staticmethod(pedidas.append)
    with telemetria(), parches((tel, '_ESTADO', dict(tel._ESTADO, capturador=Falso(), capturas=0))):
        for i in range(3):
            tel._al_anotar(_error('el mismo fallo'))
        esperar(len(pedidas) == 1, f'el mismo error pidió {len(pedidas)} capturas')
        for i in range(20):
            tel._al_anotar(_error(f'fallo distinto', origen=f'origen {chr(65 + i)}'))
        esperar(len(pedidas) == tel.CAPTURAS_SESION, f'{len(pedidas)} capturas (tope {tel.CAPTURAS_SESION})')
    with telemetria(), parches((tel, '_ESTADO', dict(tel._ESTADO, capturador=Falso(), capturas=0))):
        pedidas.clear()
        tel._al_anotar(_error('de la sesión anterior'), capturar=False)
        esperar(not pedidas, 'los errores de arranque no llevan captura')


@caso('Telemetría de errores')
def tel_capturas_sueltas_se_borran_al_abrir():
    with telemetria():
        tel.CAPTURAS.mkdir(parents=True, exist_ok=True)
        suelta = tel.CAPTURAS / ('a' * 40 + '.jpg')
        suelta.write_bytes(b'x')
        tel._cargar()
        esperar(not suelta.exists(), 'una captura sin su error pendiente debía borrarse')


# ---------------------------------------------------------------------------------------------------------------------------------------
# G2. Actualización obligatoria (v5.72): force_update + version_minima del version.json firmado
# ---------------------------------------------------------------------------------------------------------------------------------------
import actualizaciones  # noqa: E402


def _manifiesto(version='5.72.0', **raiz):
    archivos = {actualizaciones.clave_plataforma(): {'url': 'https://x/Instalar.exe', 'sha256': '0' * 64, 'tam': 1}}
    return dict({'estable': {'version': version, 'notas': 'x', 'fecha': '2026-11-05', 'archivos': archivos}}, **raiz)


@caso('Actualización obligatoria')
def obligatoria_solo_por_debajo_de_la_minima():
    with parches((actualizaciones, 'firma_valida', lambda d: True)):
        r = actualizaciones._interpretar(_manifiesto(force_update=True, version_minima='5.72'), '5.71')
        esperar(r['estado'] == 'nueva' and r.get('obligatoria') and r.get('minima') == '5.72', str(r))
        r = actualizaciones._interpretar(_manifiesto('5.73.0', force_update=True, version_minima='5.72'), '5.72')
        esperar(r['estado'] == 'nueva' and not r.get('obligatoria'), f'5.72 >= mínima: aviso normal, no obligatoria ({r})')
        r = actualizaciones._interpretar(_manifiesto(force_update=False, version_minima='5.72'), '5.71')
        esperar(not r.get('obligatoria'), 'force_update false: no obligatoria')
        r = actualizaciones._interpretar(_manifiesto(version_minima='5.72'), '5.71')
        esperar(not r.get('obligatoria'), 'sin force_update: no obligatoria')
        r = actualizaciones._interpretar(_manifiesto(force_update='true', version_minima='5.72'), '5.71')
        esperar(not r.get('obligatoria'), 'force_update tiene que ser true de verdad (no un texto)')


@caso('Actualización obligatoria')
def obligatoria_sin_instalador_no_bloquea():
    """Sin instalador para ESTA plataforma el programa no podría actualizarse: no se bloquea para nada."""
    with parches((actualizaciones, 'firma_valida', lambda d: True)):
        m = _manifiesto(force_update=True, version_minima='5.72')
        m['estable']['archivos'] = {}
        r = actualizaciones._interpretar(m, '5.71')
        esperar(r['estado'] == 'nueva' and not r.get('obligatoria'), str(r))


@caso('Actualización obligatoria')
def obligatoria_sin_firma_no_vale():
    """force_update va dentro de lo firmado: un manifiesto sin firma válida no obliga (ni ofrece) nada."""
    r = actualizaciones._interpretar(_manifiesto(force_update=True, version_minima='9.0'), '5.71')
    esperar(r['estado'] == 'error' and not r.get('obligatoria'), str(r))


# ---------------------------------------------------------------------------------------------------------------------------------------
# H. Reglas que ya rompieron el .exe (revisión del código)
# ---------------------------------------------------------------------------------------------------------------------------------------
def _fuentes():
    for carpeta in (CODIGO, os.path.join(RAIZ, '2_recursos', 'motor_qwen')):
        for nombre in os.listdir(carpeta):
            if nombre.endswith('.py'):
                yield os.path.join(carpeta, nombre)


@caso('Código')
def nada_se_quedo_sin_dueno():
    """v6.15: al quitar un botón o un texto no queda nadie usándolo («Tu licencia» daba error al abrirse), ni nombres sin definir, ni llamadas cuyos
    argumentos ya no encajan. Lee el código, no lo ejecuta."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import revisar_nombres
    salen = revisar_nombres.Programa().revisar()
    esperar(not salen, f'{len(salen)}: ' + ' · '.join(salen[:6]))


@caso('Código')
def codigo_sin_threadpool_lazy():
    malas = [os.path.basename(f) for f in _fuentes()
             if re.search(r'^\s*from concurrent\.futures import .*ThreadPoolExecutor', open(f, encoding='utf-8', errors='replace').read(), re.M)]
    esperar(not malas, 'Python 3.15 en el .exe: usar «from concurrent.futures.thread import ThreadPoolExecutor» en ' + ', '.join(malas))


@caso('Código')
def codigo_sin_rutas_fijas_de_resolve_fuera_del_detector():
    """Una ruta «C:\\Program Files\\Blackmagic…\\DaVinci Resolve\\<archivo>» escrita a mano falla con Resolve en otro disco."""
    patron = re.compile(r"""['"]C:\\\\Program Files\\\\Blackmagic Design\\\\DaVinci Resolve\\\\[A-Za-z]""")
    malas = []
    for f in _fuentes():
        for i, linea in enumerate(open(f, encoding='utf-8', errors='replace'), 1):
            if patron.search(linea) and not linea.lstrip().startswith('#'):
                malas.append(f'{os.path.basename(f)}:{i}')
    if malas:
        AVISOS.append('rutas fijas a archivos de Resolve (revisar si deben usar _resolve_dir_windows): ' + ', '.join(malas[:12]))


# ---------------------------------------------------------------------------------------------------------------------------------------
AVISOS = []


# ---------------------------------------------------------------------------------------------------------------------------------------
# I. Dos informes de clientes (2026-11-10). Windows, RTX 4070 Laptop de 8 GB: «Falla al iniciar: Motor de IA (Qwen3) — faltan modelos»,
#    explicado como «le faltan librerías», con la voz bien y solo sin la IA de texto. Mac 5.78: «La sesión anterior NO llegó a terminar de
#    abrir… Hay un volcado del fallo», explicado como «El programa arrancó», con «Idioma del sistema None».
# ---------------------------------------------------------------------------------------------------------------------------------------
import atexit  # noqa: E402

import salud  # noqa: E402
import vigilancia  # noqa: E402


@contextlib.contextmanager
def motor_qwen(python=True, librerias=(), torch='2.14.1+cu130', asr=True, alineador=True, texto=(), vram=8.0):
    """El motor de voz e IA en el estado pedido, solo en memoria (nada del AppData real); el resto del chequeo, sin motores ni GPU."""
    import cuda_libs
    import motor_compat
    presentes = set()
    if asr:
        presentes.add(motor_voz.REPOS_ASR['1.7B'][0])
    if alineador:
        presentes.add(motor_voz.REPO_ALINEADOR[0])
    presentes |= {repo for clave, repo, *_r in motor_voz.MODELOS_TEXTO if clave in texto}
    with parches((motor_voz, 'python_motor', lambda: types.SimpleNamespace(exists=lambda: True)),
                 (motor_voz, '_python_al_dia', lambda: python), (motor_voz, '_faltan_requisitos', lambda: list(librerias)),
                 (motor_voz, '_dist_instalada', lambda n, v=None: torch if n == 'torch' else '1'),
                 (motor_voz, 'modelo_descargado', lambda repo, minimo=0: repo in presentes), (motor_voz, 'vram_total_gb', lambda: vram),
                 (motor_compat, 'EN_PROCESO', False), (motor_compat, 'instalado', lambda: False),
                 (cuda_libs, 'diagnostico', lambda: {'estado': 'no_aplica'}), (resolve_mcp, 'ruta_exe', lambda: None)):
        yield


def _fila_qwen(**estado):
    with motor_qwen(**estado):
        return next(f for f in salud.comprobar() if f['nombre'] == 'Motor de IA (Qwen3)')


def _anotado_al_arrancar(**estado):
    """Lo que el chequeo de arranque deja en el Registro sobre el motor: [(nivel, mensaje, título de «Qué significa»)]."""
    anotado = []
    with motor_qwen(**estado), parches((registro, 'anotar', lambda nivel, mensaje, origen='', detalle='': anotado.append((nivel, str(mensaje), origen))),
                                       (vigilancia, 'avisar_equipo', lambda: None), (vigilancia, 'poner_motores_al_dia', lambda: None)):
        vigilancia.revisar_salud_al_arrancar()
    return [(n, m, registro_ayuda.explicar(types.SimpleNamespace(nivel=n, mensaje=m, origen=o, detalle=''))[0])
            for n, m, o in anotado if 'Motor de IA' in m and n in ('aviso', 'error')]      # (la nota del resumen, «con aviso: …», es info)


@caso('Informes de clientes', solo_windows=True)
def cliente_rtx4070_8gb_sin_ia_de_texto_es_aviso_y_lo_dice():
    f = _fila_qwen(texto=())
    d = f['detalle']
    esperar(f['ok'] is not False, f'la voz funciona: no es una falla ({f})')
    esperar('voz' in d and 'IA de texto' in d and 'Qwen3-1.7B' in d and 'librer' not in d, d)
    notas = _anotado_al_arrancar(texto=())
    # (error para que se vea: la ventana Registro solo enseña Errores e Información; pero no es «Falla al iniciar»)
    esperar(notas and all(n[0] == 'error' and n[1].startswith('Al abrir:') for n in notas), notas)
    esperar(all('IA de texto' in n[2] and 'librer' not in n[2] for n in notas), [n[2] for n in notas])


@caso('Informes de clientes', solo_windows=True)
def motor_qwen_cada_falta_dice_que_falta():
    casos = [(dict(python=False), 'versión anterior', 'pieza'),
             (dict(torch='2.9.0+cu126'), 'PyTorch', 'pieza'), (dict(asr=False), 'modelo de voz', 'pieza'), (dict(alineador=False), 'alineador', 'pieza')]
    malas = []
    # v5.97 (informe de un cliente de Mac tras actualizar): las librerías de una versión nueva se ponen al día solas al abrir: no es «Falla al
    # iniciar» (ni ningún error del arranque), solo una nota de que se están poniendo al día
    f = _fila_qwen(texto=('1.7B',), librerias=['transformers==5.22.2'])
    notas = _anotado_al_arrancar(texto=('1.7B',), librerias=['transformers==5.22.2'])
    if f['ok'] is not None or 'se ponen al día solas' not in f['detalle'] or any(n[0] == 'error' for n in notas):
        malas.append(f"librerías: {f['ok']} «{f['detalle']}» → {notas}")
    for estado, en_detalle, en_titulo in casos:
        f = _fila_qwen(texto=('1.7B',), **estado)
        notas = _anotado_al_arrancar(texto=('1.7B',), **estado)
        nivel, titulo = (notas[0][0], notas[0][2]) if notas else ('', '')
        if f['ok'] is not False or en_detalle not in f['detalle'] or en_titulo not in titulo or nivel != 'error':
            malas.append(f"{estado}: {f['ok']} «{f['detalle']}» → {nivel} «{titulo}»")
    esperar(not malas, '\n      '.join(malas))


@caso('Informes de clientes', solo_windows=True)
def motor_qwen_completo_sin_avisos():
    f = _fila_qwen(texto=('1.7B',))
    esperar(f['ok'] is True and 'IA de texto 1.7B' in f['detalle'], f)
    esperar(not _anotado_al_arrancar(texto=('1.7B',)))


@caso('Informes de clientes')
def mac_sesion_anterior_bien_explicada():
    mensajes = [('error', 'La sesión anterior NO llegó a terminar de abrir: el programa se quedó atascado (o se cerró) durante el arranque.', 'abrir'),
                ('aviso', 'La sesión anterior de CineCaptions no se cerró bien (se colgó o se cayó).', 'cerró'),
                ('error', 'La sesión anterior se cortó en mitad de «go», en el paso «timeline» (hace 3 min).', 'mitad'),
                ('aviso', 'macOS guardó 2 informe(s) de caída reciente(s) de CineCaptions: CineCaptions-2026-11-09.ips', 'cerró')]
    malas = []
    for nivel, msg, clave in mensajes:
        a = registro_ayuda.explicar(types.SimpleNamespace(nivel=nivel, mensaje=msg, origen='sesión', detalle=''))
        if 'arrancó' in a[0] or 'timeline' in a[0] or clave not in a[0].lower():
            malas.append(f'«{msg[:55]}…» → «{a[0]}»')
    esperar(not malas, '\n      '.join(malas))


CABECERAS = '--- sesion 2026-11-08 10:00:00 ---\n--- sesion 2026-11-09 11:00:00 ---\n'
RUIDO_COM = ('--- sesion 2026-11-09 12:00:00 ---\nWindows fatal exception: code 0x8001010d\n\nThread 0x00005928 [resolve-mcp] (most recent call first):\n'
             '  File "resolve_mcp.py", line 86 in _leer\n')
CAIDA = '--- sesion 2026-11-09 12:00:00 ---\nFatal Python error: Segmentation fault\n\nThread 0x0100 (most recent call first):\n  File "ui.py", line 10 in pintar\n'
ATASCO = '--- sesion 2026-11-09 12:00:00 ---\nTimeout (0:00:20)!\nThread 0x01 (most recent call first):\n  File "CineCaptions.py", line 7000 in __init__\n'


def _cierre_anterior(estado, volcado):
    """_revisar_cierre_anterior con la marca y el fallo_nativo.log del caso, en una carpeta temporal (sin atexit: la marca real no se toca)."""
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_sesion_'))
    (carpeta / 'sesion_abierta.flag').write_text(f'{time.time()}|{estado}', encoding='utf-8')
    (carpeta / 'fallo_nativo.log').write_text(volcado, encoding='utf-8')
    anotado = []
    try:
        with parches((registro, 'CARPETA', carpeta), (registro, 'SESION', carpeta / 'sesion_abierta.flag'),
                     (registro, 'FALLOS_NATIVOS', carpeta / 'fallo_nativo.log'), (atexit, 'register', lambda *a, **k: None),
                     (registro, 'anotar', lambda nivel, mensaje, origen='', detalle='': anotado.append((nivel, str(mensaje)))),
                     (vigilancia, 'tarea_cortada_anterior', lambda: None)):
            registro._revisar_cierre_anterior()
    finally:
        __import__('shutil').rmtree(carpeta, ignore_errors=True)
    return anotado


@caso('Informes de clientes')
def apagar_con_la_ventana_de_la_licencia_no_es_un_fallo():
    """v6.15 (visto en los Macs de prueba): quien lo abría por primera vez, dejaba la ventana de la licencia y apagaba el equipo (o se actualizaba),
    encontraba al volver «La sesión anterior NO llegó a terminar de abrir» en rojo. Una caída de verdad ahí se sigue diciendo."""
    casos = [('abriendo · ventana de licencia', CABECERAS, set()), ('abriendo · ventana de licencia', CABECERAS + CAIDA, {'error'}),
             ('abriendo · creando la ventana', CABECERAS, {'error'}), ('listo', CABECERAS, {'aviso'})]
    malas = []
    for estado, volcado, espero in casos:
        da = {n for n, _m in _cierre_anterior(estado, volcado)} & {'error', 'aviso'}
        if da != espero:
            malas.append(f'{estado!r}: {da} en vez de {espero}')
    esperar(not malas, ' · '.join(malas))


@caso('Informes de clientes')
def volcado_solo_si_lo_hay():
    """«Hay un volcado del fallo en fallo_nativo.log» salía SIEMPRE (cada arranque escribe su cabecera) y en Windows el ruido de COM parecía
    una caída: solo si la sesión anterior dejó una caída o un atasco de verdad."""
    casos = [(CABECERAS, False), (CABECERAS + RUIDO_COM, False), (CABECERAS + CAIDA, True), (CABECERAS + ATASCO, True),
             (CABECERAS + CAIDA + '--- sesion 2026-11-10 09:00:00 ---\n', False)]
    malas = []
    for volcado, hay in casos:
        dice = any('volcado' in m for _n, m in _cierre_anterior('abriendo', volcado))
        if dice != hay:
            malas.append(f'{volcado.strip().splitlines()[-1][:50]!r}: dice volcado={dice}, esperaba {hay}')
    esperar(not malas, '\n      '.join(malas))


@caso('Informes de clientes')
def arranque_atascado_deja_las_pilas():
    """Si la ventana no termina de abrir, a los N s faulthandler escribe la pila de TODOS los hilos en fallo_nativo.log (aunque luego se
    cierre a la fuerza antes del aviso de los 45 s)."""
    import faulthandler
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_atasco_'))
    archivo = open(carpeta / 'fallo_nativo.log', 'a', encoding='utf-8')
    try:
        with parches((registro, '_ARCHIVO_FALLOS', archivo)):
            registro.vigilar_arranque_nativo(1)
            time.sleep(1.6)
            registro.fin_arranque_nativo()
        archivo.flush()
        texto = (carpeta / 'fallo_nativo.log').read_text(encoding='utf-8')
        esperar('Timeout' in texto and 'File' in texto, texto[:200])
    finally:
        faulthandler.cancel_dump_traceback_later()
        archivo.close()
        __import__('shutil').rmtree(carpeta, ignore_errors=True)


@caso('Informes de clientes')
def fallo_nativo_no_crece_sin_fin():
    """El del autor pesaba 1,2 MB (428 sesiones): al abrir, si pasa del tope, el viejo pasa a fallo_nativo.log.1."""
    import faulthandler
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_rota_'))
    ruta = carpeta / 'fallo_nativo.log'
    ruta.write_bytes(b'x' * (registro.MAXIMO_FALLOS_NATIVOS + 10))
    try:
        with parches((registro, 'FALLOS_NATIVOS', ruta), (registro, '_ARCHIVO_FALLOS', None)):
            registro._fallos_nativos()
            abierto = registro._ARCHIVO_FALLOS
        faulthandler.disable()
        abierto.close()
        esperar(ruta.stat().st_size < 200 and (carpeta / 'fallo_nativo.log.1').is_file(), f'{ruta.stat().st_size} bytes')
    finally:
        __import__('shutil').rmtree(carpeta, ignore_errors=True)


@caso('Informes de clientes')
def mac_idioma_del_sistema_nunca_none():
    import locale
    import plistlib
    with parches((locale, 'getlocale', lambda *a: (None, None))):
        v = registro.idioma_del_sistema()
    esperar(v and v != 'None', v)
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_idioma_'))
    viejo = {k: os.environ.pop(k, None) for k in ('LANG', 'LC_ALL', 'LC_MESSAGES')}
    try:
        (carpeta / 'Library' / 'Preferences').mkdir(parents=True)
        with open(carpeta / 'Library' / 'Preferences' / '.GlobalPreferences.plist', 'wb') as f:
            plistlib.dump({'AppleLocale': 'es_ES', 'AppleLanguages': ['es-ES']}, f)
        with parches((locale, 'getlocale', lambda *a: (None, None)), (registro, '_idioma_qt', lambda: None), (sys, 'platform', 'darwin')):
            v = registro.idioma_del_sistema(casa=carpeta)
        esperar(v == 'es_ES', v)
    finally:
        os.environ.update({k: x for k, x in viejo.items() if x is not None})
        __import__('shutil').rmtree(carpeta, ignore_errors=True)


@caso('Informes de clientes')
def informe_dice_si_el_chequeo_sigue_en_marcha():
    with parches((salud, '_ULTIMO', {'filas': None, 'cuando': 0.0, 'empezo': time.time() - 5})):
        lineas = registro._motores()
    esperar(lineas and 'en marcha' in lineas[0], lineas)


# El mismo portátil con la 5.76 (13:07:26 y 13:07:44): «El programa lleva 46 s abriendo y no termina» con el hilo de la ventana en
# escena_go._cargar_referencia, explicado como «Un efecto visual de Inicio falló», y el monitor: «No se puede escribir en … (PermissionError:
# [WinError 32] …\.escritura.tmp): no se guardarán ajustes…», como «Detuvo la tarea».
def _bloqueado(ruta):
    return PermissionError(32, 'El proceso no tiene acceso al archivo porque está siendo utilizado por otro proceso', str(ruta))


@caso('Informes de clientes')
def monitor_escritura_con_bloqueo_de_un_momento_no_es_error():
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_escritura_'))
    real = pathlib.Path.write_text
    try:
        with parches((vigilancia, 'CARPETA', carpeta)):
            fijo = open(carpeta / '.escritura.tmp', 'a', encoding='utf-8')         # otro hilo (o el antivirus) tiene abierto el de nombre fijo
            try:
                a = dict((c, n) for c, n, _m in vigilancia._comprobaciones())
            finally:
                fijo.close()
            veces = {'n': 0}

            def falla_dos(self, *x, **k):
                if self.name.startswith('.escritura') and veces['n'] < 2:
                    veces['n'] += 1
                    raise _bloqueado(self)
                return real(self, *x, **k)
            with parches((pathlib.Path, 'write_text', falla_dos)):
                b = dict((c, n) for c, n, _m in vigilancia._comprobaciones())
            with parches((pathlib.Path, 'write_text', lambda self, *x, **k: (_ for _ in ()).throw(PermissionError(13, 'Acceso denegado', str(self))))):
                c = [(n, m) for k, n, m in vigilancia._comprobaciones() if k == 'escritura']
        restos = sorted(p.name for p in carpeta.iterdir() if p.name != '.escritura.tmp')
        esperar(a.get('escritura') is None, f'con el .tmp de antes abierto por otro: {a}')
        esperar(b.get('escritura') is None, f'con 2 bloqueos de un momento: {b}')
        esperar(c and c[0][0] == 'error' and 'Acceso denegado' in c[0][1], f'si de verdad no se puede escribir, sí debe decirlo: {c}')
        esperar(not restos, f'quedaron archivos de prueba: {restos}')
    finally:
        __import__('shutil').rmtree(carpeta, ignore_errors=True)


@caso('Informes de clientes')
def monitor_y_chequeo_de_arranque_a_la_vez():
    """El chequeo de arranque llama a revisar_ahora() en su hilo mientras el monitor hace su pasada: nunca «no se puede escribir»."""
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_escritura2_'))
    anotado = []
    try:
        with parches((vigilancia, 'CARPETA', carpeta), (vigilancia, '_MONITOR', {'v': None, 'estado': {}}),
                     (registro, 'anotar', lambda nivel, mensaje, origen='', detalle='': anotado.append((nivel, str(mensaje))))):
            for _ in range(15):
                hilos = [threading.Thread(target=vigilancia.revisar_ahora) for _h in range(3)]
                for h in hilos:
                    h.start()
                for h in hilos:
                    h.join(20)
        malas = [m for n, m in anotado if 'escribir' in m]
        esperar(not malas, malas[:2])
    finally:
        __import__('shutil').rmtree(carpeta, ignore_errors=True)


@caso('Informes de clientes')
def arranque_no_lee_la_imagen_de_la_escena():
    """escena_go leía fondo_esfera.jpg en el hilo de la ventana al crearse (y nadie usaba el resultado): en ese portátil esa lectura dejó
    el arranque 46 s parado."""
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    import escena_go
    leidas = []
    real = escena_go.QImage

    def imagen(*a, **k):
        if a and isinstance(a[0], str):
            leidas.append(a[0])
        return real(*a, **k)
    with parches((escena_go, 'QImage', imagen)):
        w = escena_go.EscenaGo()
    w.deleteLater()
    esperar(not [r for r in leidas if 'fondo_esfera' in r], leidas)


def _reparar_motor(lineas_texto, codigo_texto):
    """motor_voz.instalar() («Reparar el motor») con todo simulado (nada se baja ni se instala; listo.json en una carpeta temporal) y la descarga
    de la IA de texto (motor_texto.py --descargar) contando `lineas_texto`. Devuelve (avisos del Registro, último texto del progreso, listo.json)."""
    import cuda_libs
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_reparar_'))
    (carpeta / 'python').mkdir()
    (carpeta / 'python' / 'python.exe').write_text('', encoding='utf-8')
    anotado, progreso = [], []

    def lanzar(argumentos, on_linea, timeout=None, sin_senal=None):
        if '--comprobar' in argumentos:
            on_linea('LISTO', json.dumps({'torch': '2.14.1+cu130', 'cuda': True, 'gpu': 'NVIDIA GeForce RTX 4070 Laptop GPU', 'vram_gb': 8.0,
                                          'modelo_auto': '1.7B'}))
        return 0, []

    def lanzar_texto(script, argumentos, on_linea, timeout=None, sin_senal=None):
        for tipo, texto in lineas_texto:
            on_linea(tipo, texto)
        return codigo_texto, []
    try:
        with parches((motor_voz, 'carpeta', lambda: carpeta), (motor_voz, 'python_motor', lambda: carpeta / 'python' / 'python.exe'),
                     (motor_voz, '_python_al_dia', lambda: True), (motor_voz, 'torch_para_este_equipo', lambda: ('cu130', '2.14.1')),
                     (motor_voz, '_dist_instalada', lambda n, v=None: '2.14.1+cu130' if n == 'torch' else '1'),
                     (motor_voz, '_faltan_requisitos', lambda: []), (motor_voz, '_lanzar', lanzar), (motor_voz, '_lanzar_script', lanzar_texto),
                     (motor_voz, '_borrar_modelos_viejos', lambda: None), (motor_voz, 'ia_texto_para_esta_gpu', lambda: ['1.7B']),
                     (cuda_libs, 'reparar', lambda **k: (True, 'GPU lista')),
                     (registro, 'anotar', lambda nivel, mensaje, origen='', detalle='': anotado.append((nivel, str(mensaje), origen)))):
            motor_voz.instalar(progreso=lambda f, t: progreso.append(t))
        listo = json.loads((carpeta / 'listo.json').read_text(encoding='utf-8'))
    finally:
        __import__('shutil').rmtree(carpeta, ignore_errors=True)
    return [(n, m, o) for n, m, o in anotado if n in ('aviso', 'error')], (progreso or [''])[-1], listo


@caso('Informes de clientes', solo_windows=True)
def reparar_dice_si_no_bajo_la_ia_de_texto():
    """«Reparar el motor» terminaba en «Motor Qwen3-ASR listo» aunque la IA de texto no se hubiera bajado (sin espacio, sin red): ahora lo dice
    en el Registro (qué no se bajó, por qué y qué hacer) y en el progreso."""
    error = ('ERROR', 'RuntimeError: no se descargó ninguna IA de texto')
    casos = {
        'disco': ([('ESTADO', 'No descargo Qwen/Qwen3-1.7B: necesita unos 6 GB libres y en el disco quedan 3.2 GB'), error], 1, ('disco', '6 GB', '3.2')),
        'disco (mensaje de antes)': ([('ESTADO', 'No descargo Qwen/Qwen3-1.7B: necesita unos 4 GB y en el disco quedan 3.2 GB libres'), error], 1,
                                     ('disco', '3.2')),
        'red': ([('ESTADO', 'Descargando Qwen/Qwen3-1.7B'), ('ESTADO', 'No pude descargar Qwen/Qwen3-1.7B: LocalEntryNotFoundError: An error happened '
                 'while trying to locate the file on the Hub'), error], 1, ('conexión',)),
    }
    malas = []
    for nombre, (lineas, codigo, debe) in casos.items():
        avisos, ultimo, listo = _reparar_motor(lineas, codigo)
        sobre = [m for _n, m, _o in avisos if 'IA de texto' in m]
        titulo = registro_ayuda.explicar(types.SimpleNamespace(nivel='aviso', mensaje=sobre[0], origen=avisos[0][2], detalle=''))[0] if sobre else ''
        if not sobre or not all(d in sobre[0] for d in debe) or 'Qwen3-1.7B' not in sobre[0] or 'sin la IA de texto' not in ultimo \
                or titulo != 'No se descargó la IA de texto' or listo.get('modelo_texto'):
            malas.append(f'{nombre}: avisos={sobre[:1]} · progreso «{ultimo}» · «{titulo}»')
    avisos, ultimo, listo = _reparar_motor([('ESTADO', 'Descargando Qwen/Qwen3-1.7B'), ('LISTO', '1.7B')], 0)
    if avisos or ultimo != 'Motor Qwen3-ASR listo' or listo.get('modelo_texto') != '1.7B':
        malas.append(f'si se bajó: avisos={avisos} · «{ultimo}» · {listo.get("modelo_texto")}')
    # y Ajustes, al terminar «Reparar», ya no lo pinta en verde como si estuviera todo
    pintado = {}
    falso = types.SimpleNamespace(motor_estado=types.SimpleNamespace(configure=lambda **k: pintado.update(k)),
                                  motor_btn=types.SimpleNamespace(configure=lambda **k: None, hide=lambda: None, setEnabled=lambda v: None))
    for texto, hay in ((None, []), ('1.7B', ['1.7B'])):
        pintado.clear()
        with parches((motor_voz, 'info_instalado', lambda: {'modelo': '1.7B', 'gpu': 'RTX 4070 Laptop', 'modelo_texto': texto}),
                     (motor_voz, 'modelos_texto_descargados', lambda: list(hay))):
            ajustes_ui.VentanaAjustes._pintar_motor(falso)
        sin = 'sin la IA de texto' in str(pintado.get('text'))
        if sin != (texto is None):
            malas.append(f'Ajustes con modelo_texto={texto}: «{pintado.get("text")}»')
    esperar(not malas, '\n      '.join(malas))


# ---------------------------------------------------------------------------------------------------------------------------------------
# J. Fallos de la interfaz que se ven (revisión con capturas de todas las pantallas, 2026-11-10)
# ---------------------------------------------------------------------------------------------------------------------------------------
def _qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@caso('Interfaz')
def proyectos_con_nombres_largos_y_repetidos():
    """Proyectos guardados: un video de 150 letras («From Klickpin.com-…», de verdad en la lista del autor) ensanchaba todas las filas y los
    botones «Abrir» y «Eliminar» quedaban FUERA de la ventana; y dos videos con el mismo nombre no se distinguían."""
    app = _qapp()
    M = principal()
    import qt_kit
    from PySide6.QtWidgets import QWidget
    largo = 'From Klickpin.com- Need fresh inspiration Save these cozy cottage garden ideas that help you plan a beautiful backyard this spring.mp4'
    items = [{'video_path': rf'C:\Videos\{largo}', 'existe': True, 'modificado_en': 1.79e9},
             {'video_path': r'C:\Clientes\Ana\PRUEBA.mp4', 'existe': True, 'modificado_en': 1.79e9},
             {'video_path': r'D:\Pruebas\PRUEBA.mp4', 'existe': False, 'modificado_en': 1.78e9}]
    padre = QWidget()
    padre.resize(1400, 900)
    with parches((M.proyectos, 'listar', lambda: [dict(i) for i in items])):
        d = M.ProyectosWindow(padre)
        d.show()
        for _ in range(20):
            app.processEvents()
            time.sleep(0.02)
        ancho = d.lista_frame.viewport().width()
        botones = [b for b in d.findChildren(qt_kit.Boton) if getattr(b, '_texto', None) in ('Abrir', 'Eliminar')
                   or (callable(getattr(b, 'text', None)) and b.text() in ('Abrir', 'Eliminar'))]
        fuera = [b.mapTo(d.lista_frame.viewport(), b.rect().topRight()).x() for b in botones
                 if b.mapTo(d.lista_frame.viewport(), b.rect().topRight()).x() > ancho]
        textos = [l.text() for l in d.findChildren(qt_kit.Etiqueta)]
        d.close()
    esperar(botones and not fuera, f'{len(botones)} botones · fuera de la ventana (x > {ancho}): {fuera[:3]}')
    esperar(any('Ana' in t for t in textos) and any('Pruebas' in t for t in textos), f'los dos «PRUEBA.mp4» deben decir su carpeta: {textos}')


@caso('Interfaz')
def registro_dice_1_anotacion():
    _qapp()
    import registro_ui
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_registro_ui_'))
    try:
        with parches((registro, 'CARPETA', carpeta), (registro, 'ARCHIVO', carpeta / 'c.log'), (registro, 'ARCHIVO_ERRORES', carpeta / 'e.log')):
            r = registro.registro()
            antes = list(r._lista)
            r._lista.clear()
            try:
                registro.error('Prueba: KeyError: 7', 'prueba')
                d = registro_ui.DialogoRegistro(None)
                texto = d._cuenta.text()
                d.close()
            finally:
                r._lista.clear()
                r._lista.extend(antes)
    finally:
        __import__('shutil').rmtree(carpeta, ignore_errors=True)
    esperar(texto.startswith('1 anotación'), texto)


@caso('Interfaz')
def editor_no_anota_lo_que_esta_en_marcha():
    """«Corrigiendo la ortografía con IA…» llegaba al Registro como OK y la línea de Inicio lo enseñaba con ✓ (como si estuviera hecho)."""
    M = principal()
    import ui_toast
    vistos = []
    with parches((ui_toast, 'mostrar', lambda padre, texto, **k: vistos.append(texto))):
        aviso = M._AvisoToast(None)
        aviso.configure(text='Corrigiendo la ortografía con IA…')
        aviso.configure(text='✓ 3 correcciones aplicadas (IA) · Ctrl+Z las deshace')
    esperar(vistos == ['✓ 3 correcciones aplicadas (IA) · Ctrl+Z las deshace'], vistos)


@caso('Interfaz')
def panel_de_emojis_no_aplasta_sus_botones():
    """El panel de emojis, como lo abre el editor de palabras (la palabra ya tiene emoji: «Quitar emoji»; y «➕ Mi PNG…»): en una sola fila
    con el estilo no cabía en sus 480 px y «Animado · 3D · Google · Sistema» salía aplastado e ilegible, con los botones cortados."""
    app = _qapp()
    M = principal()
    import emojis
    import qt_kit
    from PySide6.QtWidgets import QAbstractButton, QWidget

    class Maestro(QWidget):
        def _poner_mi_png(self, idx, ruta=None):
            return None

    maestro = Maestro()
    maestro.resize(1000, 760)
    with parches((emojis, 'estilo', lambda: 'sistema')):          # (los del sistema: nada que bajar)
        maestro.show()
        p = M.EmojiPickerWindow(maestro, 'hola', 'es', '😀', lambda *a: None, idx=0)
        p.mostrar_en(10, 10)
        for _ in range(20):
            app.processEvents()
            time.sleep(0.02)
        cortados = [(b.text(), b.sizeHint().width(), b.width()) for b in p.findChildren(QAbstractButton)
                    if b.isVisible() and b.text().strip() and b.sizeHint().width() > b.width() + 2]
        aplastados = [(s.sizeHint().width(), s.width()) for s in p.findChildren(qt_kit.Segmentado) if s.isVisible() and s.width() + 2 < s.sizeHint().width()]
        botones = [b.text() for b in p.findChildren(QAbstractButton) if b.isVisible() and b.text().strip()]
        p.cerrar()
        maestro.close()
    esperar(len(botones) >= 2, f'no se vieron los botones del panel: {botones}')
    esperar(not cortados and not aplastados, f'botones cortados (texto, pide, tiene): {cortados} · estilo aplastado (pide, tiene): {aplastados}')


@caso('Interfaz')
def botones_de_licencia_en_fila_solo_si_caben():
    """Ajustes › Ayuda: «Actualizar licencia» y «Desactivar este equipo» iban siempre en fila en 380 px; en alemán, francés o ruso el
    segundo salía cortado. Ahora van uno encima del otro cuando no caben."""
    _qapp()
    import qt_kit
    from PySide6.QtWidgets import QBoxLayout, QHBoxLayout, QWidget

    def direccion(t1, t2):
        caja = QWidget()
        fila = QHBoxLayout(caja)
        fila.setSpacing(10)
        b1, b2 = qt_kit.Boton(t1, None, tipo='neutro', alto=42, tam=14), qt_kit.Boton(t2, None, tipo='peligro', alto=42, tam=14)
        fila.addWidget(b1)
        fila.addWidget(b2)
        ajustes_ui.VentanaAjustes._acomodar_botones_licencia(types.SimpleNamespace(lic_btn=b1, lic_desact=b2, _lic_fila=fila))
        return fila.direction()

    corta, larga = direccion('Ver', 'Desactivar'), direccion('Diesen Computer deaktivieren', 'Diesen Computer deaktivieren')
    esperar(corta == QBoxLayout.Direction.LeftToRight, f'textos cortos: en fila ({corta})')
    esperar(larga == QBoxLayout.Direction.TopToBottom, f'textos largos: uno encima del otro ({larga})')


@caso('Interfaz')
def titulo_de_cabecera_cabe_en_su_sitio():
    """Panel rápido de Ajustes en francés: «À propos de CineCaptions» (26 px) no cabía y salía cortado a secas («…CineCaption»). Ahora el
    título de las cabeceras encoge la letra hasta el 70 % para caber."""
    app = _qapp()
    import qt_kit
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget
    texto = 'À propos de CineCaptions · À propos de CineCaptions'
    natural = qt_kit.Etiqueta(texto, 26, peso='extra').sizeHint().width()
    caja = QWidget()
    caja.setFixedWidth(int(natural * 0.8) + 48)            # (+ la X de cerrar y su separación)
    capa = QVBoxLayout(caja)
    capa.setContentsMargins(0, 0, 0, 0)
    cab = ajustes_ui._cabecera('RÉGLAGES', texto, lambda: None, tam=26)
    capa.addWidget(cab)
    caja.show()
    for _ in range(10):
        app.processEvents()
        time.sleep(0.02)
    titulo = next(l for l in cab.findChildren(QLabel) if l.text() == texto)
    pide, tiene = titulo.fontMetrics().horizontalAdvance(texto), titulo.contentsRect().width()
    derecha = titulo.mapTo(caja, titulo.rect().topRight()).x()
    caja.close()
    esperar(pide <= tiene + 1 and derecha <= caja.width(), f'el título pide {pide} y tiene {tiene}; acaba en x={derecha} (la caja mide {caja.width()})')


@caso('Interfaz')
def segundo_clic_en_su_boton_cierra_el_panel():
    """v5.84 (el usuario, con el chip «Estilo» de Inicio abierto: «cuando vuelva a darle clic que se cierre y si le doy otra vez que abra; va a ser
    más intuitivo en cada botón»). En Windows, Qt cierra un panel emergente con el clic de fuera y, si el panel no lleva WA_NoMouseReplay, se lo
    DEVUELVE al botón que hay debajo: pulsar el chip con su panel abierto lo cerraba y lo volvía a abrir. Sin pantalla Qt no agarra el ratón y no
    devuelve nada, así que se mira lo que lo decide: con qué marca se cierra el panel (con marca al pulsar SU botón; sin ella al pulsar en otro
    sitio, para que ese clic llegue a lo pulsado). Clics por la QWindow (el mismo reparto de Qt que un clic de verdad)."""
    app = _qapp()
    import editor_ui
    import menu_estilo_ui
    import qt_kit as ui
    import un_clic_ui
    from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QPushButton, QWidget
    cierres = []

    class Espia(QObject):
        def eventFilter(self, obj, e):
            if e.type() == QEvent.Type.Hide and isinstance(obj, QWidget) and obj.isWindow() and obj.windowType() == Qt.WindowType.Popup:
                cierres.append(obj.testAttribute(Qt.WidgetAttribute.WA_NoMouseReplay))
            return False

    def bombear(s):
        fin = time.time() + s
        while time.time() < fin:
            app.processEvents()
            time.sleep(0.01)

    def clic_en(w, punto):
        QTest.mousePress(w.windowHandle(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, punto)
        bombear(0.05)
        QTest.mouseRelease(w.windowHandle(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, punto)
        bombear(0.25)

    def probar(nombre, armar, es_menu=False):
        """armar(w, d) -> botón que abre el panel y lo deja en d['p']. Devuelve [] si va bien, o lo que falló."""
        w, d = QWidget(), {}
        w.resize(900, 700)
        boton = armar(w, d)
        w.show()
        w.activateWindow()
        bombear(0.25)
        en_boton, fuera = boton.mapTo(w, boton.rect().center()), QPoint(860, 20)

        def abierto():
            return bool(d.get('p') is not None and ui.vivo(d['p']) and d['p'].isVisible())
        visto, marcas = [], []
        if es_menu:                                  # (QMenu.exec tiene su propio bucle: el segundo clic va por temporizador, dentro)
            def dentro(punto):
                visto.append(abierto())
                n = len(cierres)
                clic_en(w, punto)
                marcas.append(cierres[n:n + 1])
            QTimer.singleShot(300, lambda: dentro(en_boton))
            clic_en(w, en_boton)
            bombear(0.4)
            visto.append(abierto())
            QTimer.singleShot(300, lambda: dentro(fuera))
            clic_en(w, en_boton)
            bombear(0.4)
            visto.append(abierto())
        else:
            for punto in (en_boton, en_boton, en_boton, fuera):
                n = len(cierres)
                clic_en(w, punto)
                visto.append(abierto())
                if len(visto) in (2, 4):
                    marcas.append(cierres[n:n + 1])
        w.close()
        bombear(0.15)
        malo = visto[:4] != [True, False, True, False] or marcas != [[True], [False]]
        return [f'{nombre}: abierto {visto[:4]}, marca al pulsar su botón / fuera {marcas}'] if malo else []

    def chip(w, nombre, valor, abrir):
        c = un_clic_ui.ChipGo('ph.palette', nombre, valor, 'verde', None, menu=True, padre=w)
        c.move(300, 600)
        c.resize(c.sizeHint())
        c.clicked.connect(lambda: abrir(c))
        return c

    def estilo(w, d):
        packs = [{'nombre': f'Tema {i}', 'etiqueta': f'Estilo {i}', 'sirve': True} for i in range(1, 10)]
        return chip(w, 'Estilo', '7', lambda c: d.__setitem__('p', menu_estilo_ui.abrir(w, packs, 'Tema 7', lambda n: None, lambda: None, ancla=c)))

    def menu(w, d):
        b = QPushButton('Menos…', w)
        b.setGeometry(40, 40, 120, 36)

        def abrir():
            m = ui.Menu(w)
            m.agregar('uno', lambda: None)
            d['p'] = m
            m.mostrar(b.mapToGlobal(QPoint(0, b.height() + 6)), ancla=b)
        b.clicked.connect(abrir)
        return b

    def letras(w, d):
        b = QPushButton('Del estilo', w)
        b.setGeometry(300, 600, 160, 36)

        def abrir():
            t = editor_ui.TarjetaColores.__new__(editor_ui.TarjetaColores)        # (solo el método: sin armar toda la tarjeta)
            t._aj, t._poner, t.window = {'fuente_principal': ''}, (lambda c, v: None), (lambda: w)
            antes = {id(x) for x in w.findChildren(editor_ui._PopupLetras)}
            editor_ui.TarjetaColores._abrir_letras(t, 'fuente_principal', b)
            nuevos = [x for x in w.findChildren(editor_ui._PopupLetras) if id(x) not in antes]
            d['p'] = nuevos[-1] if nuevos else None
        b.clicked.connect(abrir)
        return b

    espia = Espia()
    app.installEventFilter(espia)
    try:
        fallos = (probar('chip «Estilo»', estilo) + probar('ui.Menu de un botón', menu, es_menu=True)
                  + probar('letras de «Colores y letra»', letras))
    finally:
        app.removeEventFilter(espia)
    esperar(not fallos, ' | '.join(fallos))


# la raíz de un «antivirus» inventado (solo el certificado, sin su clave), sin los campos que Python 3.13+ exige y Windows no
_RAIZ_ANTIVIRUS = (
    'MIIBhzCCAS2gAwIBAgIBATAKBggqhkjOPQQDAjBEMR8wHQYDVQQKDBZBbnRpdmlydXMgZGUgUHJ1ZWJhIFNBMSEwHwYDVQQDDBhBbnRpdmlydXMgZGUgUHJ1ZWJhIFJvb3QwHhcNMjYx'
    'MjE5MTk1ODQxWhcNMjcwNDA2MTk1ODQxWjBEMR8wHQYDVQQKDBZBbnRpdmlydXMgZGUgUHJ1ZWJhIFNBMSEwHwYDVQQDDBhBbnRpdmlydXMgZGUgUHJ1ZWJhIFJvb3QwWTATBgcqhkjO'
    'PQIBBggqhkjOPQMBBwNCAARTkQK7BjDCUr8063r8xyS7Cb40pR3PfunB/+oGvEvkZtcbbE/9jnHrFXJH9Gp0dMTDwmPMWcv+zNPaqvcZk+LCoxAwDjAMBgNVHRMEBTADAQH/MAoGCCqG'
    'SM49BAMCA0gAMEUCIQCHB/VF76FPqQpolr80eydPfLs7L2evNCBerQS5KHT3BAIgcQ6rgSL31CBLsub/jiD/p+/G1PSgWsRLF/yJG3Atkd4=')


@caso('Informes de clientes', solo_windows=True)
def antivirus_que_analiza_el_https():
    """Informe #217 (6.15): Qwen3-ASR no se bajaba nunca con CERTIFICATE_VERIFY_FAILED, porque solo se miraba certifi y no el almacén de Windows."""
    import base64
    import ssl
    import certificados
    import licencia
    der = base64.b64decode(_RAIZ_ANTIVIRUS)
    real = ssl.enum_certificates

    def confia(contexto):
        return any('Antivirus de Prueba Root' in str(c['subject']) for c in contexto.get_ca_certs())
    with parches((ssl, 'enum_certificates', lambda almacen: real(almacen) + ([(der, 'x509_asn', True)] if almacen == 'ROOT' else []))):
        c = certificados.contexto()
        esperar(confia(c), 'las descargas no miran el almacén de Windows')
        esperar(c.verify_mode == ssl.CERT_REQUIRED and c.check_hostname, 'se dejó de comprobar el certificado o el nombre del sitio')
        esperar(not c.verify_flags & ssl.VERIFY_X509_STRICT, 'el modo estricto rechaza las raíces de muchos antivirus')
        esperar(not confia(licencia._ssl()), 'la licencia NO debe fiarse del almacén de Windows (se podría contestar en lugar de la tienda)')
    esperar(certificados._quien_firma(der) == 'Antivirus de Prueba Root', certificados._quien_firma(der))
    # el motivo del último intento sale en el chequeo de arranque; con otro motivo, el texto de siempre
    with tempfile.TemporaryDirectory() as tmp:
        mv = types.SimpleNamespace(carpeta=lambda: pathlib.Path(tmp))
        esperar(salud._reparar_motor(mv) == salud.REPARAR_MOTOR, 'sin marca')
        frase = f'{certificados.FRASE} huggingface.co está interceptada por «X»'
        with parches((certificados, 'por_que_falla', lambda *a: frase)):
            esperar(vigilancia._motivo_de_red(RuntimeError('ConnectError: Se procesó correctamente una cadena de certificados, pero…')) == frase, 'en español')
            esperar(vigilancia._motivo_de_red(OSError(28, 'No space left on device')) is None, 'el disco lleno no es de la red')
        (pathlib.Path(tmp) / 'instalacion_auto.json').write_text(json.dumps({'fallo': 1, 'motivo': frase}), encoding='utf-8')
        esperar('interceptada por «X»' in salud._reparar_motor(mv), salud._reparar_motor(mv))


@caso('Informes de clientes')
def arranque_lento_y_escritura_bien_explicados():
    pila = ('Hilo principal:\n  File "CineCaptions (script principal).py", line 6785, in _build_ui\n  File "escena_go.py", line 419, in __init__\n'
            '  File "escena_go.py", line 450, in _cargar_referencia\n')
    casos = [('error', 'arranque', 'El programa lleva 46 s abriendo y no termina: algo se quedó esperando.', pila, 'abrir', 'efecto'),
             ('error', 'monitor', 'No se puede escribir en ~\\DaVinciSubtitles (PermissionError: [WinError 32] El proceso no tiene acceso al archivo '
              'porque está siendo utilizado por otro proceso): no se guardarán ajustes, marcas ni el registro.', '', 'carpeta', 'no dejó escribir')]
    malas = []
    for nivel, origen, msg, detalle, debe, no_debe in casos:
        a = registro_ayuda.explicar(types.SimpleNamespace(nivel=nivel, mensaje=msg, origen=origen, detalle=detalle))
        if debe not in a[0].lower() or no_debe in a[0].lower() or a[3] == 'bloquea':
            malas.append(f'«{msg[:45]}…» → «{a[0]}» ({a[3]})')
    esperar(not malas, '\n      '.join(malas))


# ---------------------------------------------------------------------------------------------------------------------------------------
# Cancelar GO y cerrar (auditoría 5.85; errores.log real del 2026-11-10): cancelar no es un fallo, no deja nada en marcha y cerrar no se cuelga
# ---------------------------------------------------------------------------------------------------------------------------------------
_BARRA_CARGA = ('Loading weights:   0%|          | 0/707 [00:00<?, ?it/s]\rLoading weights:  10%|#         | 73/707 '
                '[00:00<00:00, 727.31it/s]\rLoading')


class _RegistroEspia:
    def __init__(self):
        self.lineas = []

    def __getattr__(self, nivel):
        return lambda msg, *a, **k: self.lineas.append((nivel, str(msg)))


def _proceso_vivo(pid, espera_s=2.0):
    """¿Sigue vivo el proceso `pid` pasados `espera_s` segundos?"""
    if sys.platform.startswith('win'):
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x00100000, False, int(pid))            # SYNCHRONIZE
        if not h:
            return False
        try:
            return k.WaitForSingleObject(h, int(espera_s * 1000)) == 0x102      # WAIT_TIMEOUT: sigue vivo
        finally:
            k.CloseHandle(h)
    fin = time.time() + espera_s
    while time.time() < fin:
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        time.sleep(0.1)
    return True


@caso('Cancelar GO')
def cancelar_durante_la_voz_no_lanza_otra_pasada():
    """Cancelar con Qwen3-ASR transcribiendo: el motor residente muerto contaba como fallo («El motor de voz residente no pudo (Loading
    weights…): pruebo con una pasada suelta») y se lanzaba OTRA pasada del modelo DESPUÉS de cancelar."""
    espia, lanzados = _RegistroEspia(), []

    class ServidorCancelado:
        def vivo(self):
            return True

        def pedir(self, *a, **k):
            motor_voz.cancelar()                               # (el usuario pulsa Cancelar a mitad)
            return False, _BARRA_CARGA

    wav = os.path.join(tempfile.mkdtemp(prefix='cc_cancelar_'), 'audio.wav')
    open(wav, 'wb').close()
    viejo, salida = motor_voz._SRV_VOZ['s'], None
    try:
        with parches((motor_voz, '_audio_16k', lambda m: wav), (motor_voz, 'modo_gpu', lambda: 'residente'), (motor_voz, '_reg', lambda: espia),
                     (motor_voz, '_lanzar', lambda *a, **k: lanzados.append(a) or (1, [])), (motor_voz, 'abortar', lambda: False)):
            motor_voz._SRV_VOZ['s'] = ServidorCancelado()
            try:
                motor_voz.transcribir(wav, 'es')
                salida = 'terminó sin cancelar'
            except SystemExit as e:
                salida = f'SystemExit: {e}'
            except Exception as e:
                salida = f'{type(e).__name__}: {e}'
    finally:
        motor_voz._SRV_VOZ['s'] = viejo
        if hasattr(motor_voz, 'permitir'):
            motor_voz.permitir()
    esperar(not lanzados, f'tras Cancelar se lanzaron {len(lanzados)} pasadas sueltas más ({salida})')
    esperar(not [x for x in espia.lineas if x[0] in ('aviso', 'error')], f'avisos de fallo tras Cancelar: {espia.lineas}')
    esperar(salida and salida.startswith('SystemExit'), f'debía salir como cancelación: {salida}')


@caso('Cancelar GO')
def motor_cortado_a_mitad_no_queda_vivo():
    """Cancelar llega a mitad de una pasada suelta (SystemExit desde su avance): el proceso del motor seguía vivo con el modelo en la GPU."""
    carpeta = tempfile.mkdtemp(prefix='cc_motor_')
    script, marca = os.path.join(carpeta, 'motor_falso.py'), os.path.join(carpeta, 'pid.txt')
    with open(script, 'w', encoding='utf-8') as f:
        f.write('import os, sys, time\nopen(sys.argv[1], "w").write(str(os.getpid()))\nprint("PROGRESO|0.1", flush=True)\n'
                'for _ in range(300):\n    time.sleep(0.1)\nprint("LISTO|x", flush=True)\n')

    def avance(tipo, texto):
        if tipo == 'PROGRESO':
            raise SystemExit('GO cancelado.')

    salida = None
    with parches((motor_voz, 'python_motor', lambda: pathlib.Path(sys.executable)), (motor_voz, 'esperar_puesta_al_dia', lambda: None),
                 (motor_voz, 'carpeta', lambda: pathlib.Path(carpeta))):
        try:
            motor_voz._lanzar_script(pathlib.Path(script), [marca], avance, sin_senal=60)
            salida = 'terminó'
        except SystemExit:
            salida = 'cancelado'
    pid = int(open(marca, encoding='utf-8').read())
    vivo = _proceso_vivo(pid, espera_s=3.0)
    if vivo:
        subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True) if sys.platform.startswith('win') else os.kill(pid, 9)
    esperar(salida == 'cancelado' and not vivo, f'{salida} · el proceso del motor seguía vivo tras cortarlo: {vivo}')


@caso('Cancelar GO')
def motivo_del_motor_sin_barras_de_carga():
    """El motor de voz se cierra mientras carga el modelo: el motivo del Registro era la barra «Loading weights: 10%|# …» (redibujada con \\r)."""
    codigo = ('import sys, time\nsys.stdin.readline()\nsys.stderr.write(' + repr(_BARRA_CARGA + '\n') + ')\nsys.stderr.flush()\n'
              'time.sleep(0.5)\nsys.exit(1)\n')

    class VozFalsa(motor_voz._ServidorVoz):
        def __init__(self):
            self.modelo = 'falso'
            self.p = subprocess.Popen([sys.executable, '-c', codigo], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.lineas = __import__('queue').Queue()
            self.errores = []
            self.pedido = threading.Lock()
            threading.Thread(target=self._leer, daemon=True).start()
            threading.Thread(target=self._leer_err, daemon=True).start()

    ok, motivo = VozFalsa().pedir('a.wav', 'Spanish', 'a.json', lambda *a: None, timeout=30, sin_senal=10)
    esperar(not ok and '%|' not in motivo and 'Loading' not in motivo, f'motivo: {motivo!r}')
    m = motor_voz.motivo_de_errores(['Traceback (most recent call last):', '  File "motor_qwen.py", line 3, in <module>',
                                     'torch.OutOfMemoryError: CUDA out of memory', 'Loading weights: 100%|#| 707/707 [00:01<00:00]'], '—')
    esperar(m == 'torch.OutOfMemoryError: CUDA out of memory', f'motivo de la excepción: {m!r}')


@caso('Cancelar GO')
def cancelar_mientras_abre_resolve_no_dice_que_se_cerro_solo():
    """Soltar un video y pulsar Cancelar mientras Resolve abre: Cancelar lo cierra a propósito y corta sus esperas («…(cancelado)»); GO lo tomaba
    por un fallo: «Resolve se cerró solo (…): lo vuelvo a abrir y repito» dos veces y «No pude preparar Resolve para tu video» (explicado como
    «No pude traer el audio del timeline»)."""
    M = principal()
    import colocacion
    import registro
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_cancelar_resolve_'))
    falso = types.SimpleNamespace(msg_queue=__import__('queue').Queue(), _cancelar_go=True, _go_tl_listo=threading.Event())
    for nombre in ('_go_reparar_resolve', '_go_proyecto_usuario'):
        setattr(falso, nombre, types.MethodType(getattr(M.SubtitleApp, nombre), falso))
    falso._esperar_vistas_reales = lambda *a, **k: None
    falso._go_proyecto = lambda: 'CineCaptions'
    llamadas, anotado = [], []
    r = registro.registro()
    antes = list(r._lista)
    r._lista.clear()
    resolve_mcp.cancelar_esperas()
    try:
        with parches((registro, 'CARPETA', carpeta), (registro, 'ARCHIVO', carpeta / 'c.log'), (registro, 'ARCHIVO_ERRORES', carpeta / 'e.log'),
                     (resolve_mcp, 'preparar_proyecto', lambda *a, **k: llamadas.append(1) or {'ok': False, 'motivo': 'Resolve no terminó de abrirse (cancelado)'}),
                     (resolve_mcp, 'cerrar', lambda *a, **k: None), (colocacion, 'pids_resolve', lambda: []),
                     (colocacion, 'detener_reproduccion', lambda: None)):
            M.SubtitleApp._go_timeline_del_video(falso, 'video.mp4', {'tl_ancho': 1080, 'tl_alto': 1920, 'tl_fps': 30})
        anotado = [f'{e.nivel}: {e.mensaje}' for e in r._lista if e.nivel in ('aviso', 'error')]
    finally:
        resolve_mcp.permitir_esperas()
        r._lista.clear()
        r._lista.extend(antes)
    esperar(not anotado, ' | '.join(anotado))
    esperar(len(llamadas) == 1, f'tras Cancelar se volvió a preparar Resolve ({len(llamadas)} veces en total)')
    esperar(falso._go_tl_listo.is_set(), 'el paso debía avisar de que terminó (si no, GO espera hasta 900 s)')


@caso('Cancelar GO')
def cerrar_colgado_sale_igual():
    """Al cerrar, un atexit que no vuelve (el 2026-11-10 el programa se quedó ≥ 153 s cerrándose y, mientras, abrirlo otra vez no hacía nada):
    con el tope sale a los pocos segundos y deja las pilas de los hilos en fallo_nativo.log."""
    carpeta = tempfile.mkdtemp(prefix='cc_salida_')
    codigo = (f'import atexit, os, sys, time\nsys.path.insert(0, {CODIGO!r})\nimport registro\nfrom pathlib import Path\nc = Path({carpeta!r})\n'
              'registro.CARPETA, registro.ARCHIVO, registro.ARCHIVO_ERRORES = c, c / "c.log", c / "e.log"\n'
              'registro.FALLOS_NATIVOS = c / "fallo_nativo.log"\nregistro._fallos_nativos()\natexit.register(time.sleep, 60)\n'
              'registro.tope_de_salida(1.5)\nprint("cerrando", flush=True)\natexit._run_exitfuncs()\nos._exit(0)\n')
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, '-c', codigo], capture_output=True, text=True, timeout=40)
        salida = p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        salida = 'no salió en 40 s'
    tarda = time.time() - t0
    try:
        volcado = open(os.path.join(carpeta, 'fallo_nativo.log'), encoding='utf-8', errors='replace').read()
    except OSError:
        volcado = ''
    esperar('cerrando' in salida and tarda < 20 and 'Timeout (' in volcado, f'{tarda:.0f} s · {salida.strip()[-300:]} · volcado: {volcado[-200:]!r}')
    import inspect
    fuente = inspect.getsource(principal().main)
    esperar('tope_de_salida(' in fuente and fuente.index('tope_de_salida(') < fuente.index('_run_exitfuncs'), 'main() no pone el tope antes de los atexit')


# ---------------------------------------------------------------------------------------------------------------------------------------
# Datos del usuario y GO (auditoría 5.85): un archivo bloqueado un momento no borra nada; GO no reutiliza el audio de otro timeline
# ---------------------------------------------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def _abierto_en_exclusiva(ruta, segundos):
    """Abre `ruta` en exclusiva (nadie más puede ni leerla) durante `segundos`, como un antivirus o una copia de seguridad (solo Windows)."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    k.CreateFileW.restype = wintypes.HANDLE
    listo = threading.Event()

    def bloquear():
        h = k.CreateFileW(str(ruta), 0x80000000, 0, None, 3, 0, None)            # GENERIC_READ, sin compartir, OPEN_EXISTING
        listo.set()
        time.sleep(segundos)
        k.CloseHandle(h)
    hilo = threading.Thread(target=bloquear, daemon=True)
    hilo.start()
    listo.wait(5)
    try:
        yield
    finally:
        hilo.join(segundos + 5)


@caso('Datos del usuario')
def preferencias_bloqueadas_un_momento_no_se_borran():
    """El antivirus abre preferencias.json en exclusiva mientras se guarda un cambio: mezclar_json lo daba por «roto» y guardaba SOLO el cambio
    (se perdían todas las demás preferencias; reproducido con 0,45 s)."""
    if not sys.platform.startswith('win'):
        return
    import archivos_seguros
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_prefs_'))
    ruta = carpeta / 'preferencias.json'
    original = {'tema': 'azul', 'acento': 'verde', 'motor_voz': 'qwen3', 'go_pack': 'Kinetic', 'idioma_ui': 'es', 'recetas': [1, 2, 3]}
    malas = []
    for segundos, debe_guardar in ((0.45, True), (1.8, False)):
        ruta.write_text(json.dumps(original), encoding='utf-8')
        with _abierto_en_exclusiva(ruta, segundos):
            ok = archivos_seguros.mezclar_json(ruta, {'pagina': 'inicio'})
        final = json.loads(ruta.read_text(encoding='utf-8'))
        if any(final.get(k) != v for k, v in original.items()):
            malas.append(f'bloqueo {segundos} s: quedaron {sorted(final)}')
        if bool(ok) != debe_guardar or (debe_guardar and final.get('pagina') != 'inicio'):
            malas.append(f'bloqueo {segundos} s: devolvió {ok} (se esperaba {debe_guardar})')
    esperar(not malas, ' | '.join(malas))


@caso('Datos del usuario')
def vocabulario_bloqueado_no_se_borra():
    """Corregir una palabra con vocabulario.json bloqueado un momento: se reescribía con SOLO la palabra nueva (de 5 términos quedaba 1)."""
    if not sys.platform.startswith('win'):
        return
    import vocabulario
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_vocab_'))
    ruta = carpeta / 'vocabulario.json'
    terminos = {t: {'veces': 2, 'de': [t.lower()], 'ultimo': 1.0} for t in ('Xela', 'FIFA', 'iPhone', 'DJ', 'U2')}
    ruta.write_text(json.dumps({'version': 1, 'terminos': terminos}), encoding='utf-8')
    with parches((vocabulario, 'RUTA', ruta)):
        with _abierto_en_exclusiva(ruta, 0.4):              # (un momento: la lectura fallaba al instante y la escritura, con reintentos, pasaba)
            ok = vocabulario.aprender_par('chakira', 'Shakira')
        quedan = sorted(json.loads(ruta.read_text(encoding='utf-8'))['terminos'])
        esperar(ok and 'Shakira' in quedan and set(terminos) <= set(quedan), f'quedaron {quedan} (devolvió {ok})')


@caso('Datos del usuario')
def go_sin_resultado_nuevo_no_usa_el_audio_de_otro_timeline():
    """Resolve Free: GO en el timeline A y luego en el B; el resultado de B tarda más de 6 s en llegar. Antes contaba como bueno y GO seguía
    con el render de A (seguía en video_var): colocaba en B los captions de A."""
    M = principal()
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_detectar_'))
    render_a = carpeta / 'Timeline A 2026-11-11 10-00-00.wav'
    render_a.write_bytes(b'RIFF')
    mio = carpeta / 'mi_video.mp4'
    mio.write_bytes(b'x')
    falso = types.SimpleNamespace(_video_de_resolve=str(render_a))
    motivo = 'Resolve terminó, pero no entregó un resultado nuevo (el último es de hace 3 min). Haz clic en tu timeline en Resolve y repite GO.'
    import registro
    with parches((resolve_bridge, 'ejecutar', lambda *a, **k: (True, '')), (resolve_bridge, 'esperar_video_detectado', lambda *a, **k: (None, motivo)),
                 (registro, 'CARPETA', carpeta), (registro, 'ARCHIVO', carpeta / 'c.log'), (registro, 'ARCHIVO_ERRORES', carpeta / 'e.log')):
        estado, err = M.SubtitleApp._go_detectar_en_resolve(falso)
    usar = lambda e, r: M.SubtitleApp._go_audio_que_usar(falso, e, str(r))      # noqa: E731
    casos = {('sin resultado nuevo + render de A', estado, render_a): 'fallo', ('error del Puente + render de A', 'error', render_a): 'fallo',
             ('resultado de ahora', 'ok', render_a): 'timeline', ('error + un archivo elegido por el usuario', 'error', mio): 'archivo'}
    malas = [f'{n}: {usar(e, r)} (se esperaba {d})' for (n, e, r), d in casos.items() if usar(e, r) != d]
    esperar(estado != 'ok' and err == motivo and not malas, f'detectar devolvió ({estado}, {err[:40]}…) · ' + ' | '.join(malas))


@caso('Datos del usuario')
def sonido_del_usuario_se_guarda_sin_write_text():
    """sfx_modo.json, favoritos, carpetas propias, volúmenes y recortes se escribían con write_text: un corte a mitad los dejaba a medias, se
    leían «de fábrica» y el guardado siguiente pisaba lo elegido sin dejar copia. Ahora van por archivos_seguros y uno roto se aparta como .roto."""
    import ast
    import sfx_rules
    arbol = ast.parse(pathlib.Path(CODIGO, 'sfx_rules.py').read_text(encoding='utf-8'))
    con_write = sorted(f.name for f in ast.walk(arbol) if isinstance(f, ast.FunctionDef) and f.name in ('_escribir_lista', '_escribir_dic', 'guardar_modo')
                       and any(isinstance(n, ast.Attribute) and n.attr in ('write_text', 'write_bytes') for n in ast.walk(f)))
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_sfx_'))
    modo = carpeta / 'sfx_modo.json'
    modo.write_text('{"modo": "simple", "donde": "principal", "sonidos": ["TAP_POP.mp3", "Bass', encoding='utf-8')      # (cortado a mitad)
    with parches((sfx_rules, 'ARCHIVO_MODO', modo), (sfx_rules, 'CARPETA_USUARIO', carpeta)):
        sfx_rules.guardar_modo(donde='todas')
        quedo = json.loads(modo.read_text(encoding='utf-8'))
    roto = modo.with_name(modo.name + '.roto')
    esperar(not con_write and roto.is_file() and quedo.get('donde') == 'todas',
            f'con write_text: {con_write} · copia .roto: {roto.is_file()} · guardado: {quedo.get("donde")}')


@caso('Datos del usuario')
def licencia_con_el_archivo_abierto_un_momento_sigue_activa():
    """licencia.dat leído sin reintentos: si el antivirus lo abría en exclusiva justo al comprobarla, la licencia salía como «no hay» (y se
    escribía a mano, sin fsync: tras un corte de luz podía quedar vacío)."""
    if not sys.platform.startswith('win'):
        return
    import licencia
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_licencia_'))
    ruta = carpeta / 'licencia.dat'
    with parches((licencia, '_archivo', lambda: ruta)):
        licencia._guardar({'equipo': licencia.id_equipo(), 'clave': 'CC-PRUEBA-0000', 'plataforma': 'cinecaptions', 'cliente': 'Prueba'})
        esperar(licencia.local() is not None, 'la licencia recién guardada no se lee')
        with _abierto_en_exclusiva(ruta, 0.4):
            datos = licencia.local()
    esperar(datos is not None and datos.get('clave') == 'CC-PRUEBA-0000', f'con el archivo abierto 0,4 s por otro programa: {datos}')


def _errores_del_registro(funcion):
    """Corre `funcion` con el Registro en una carpeta temporal y devuelve los (origen, mensaje) de los errores que anotó."""
    import registro
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_reg_'))
    r = registro.registro()
    antes = list(r._lista)
    r._lista.clear()
    try:
        with parches((registro, 'CARPETA', carpeta), (registro, 'ARCHIVO', carpeta / 'c.log'), (registro, 'ARCHIVO_ERRORES', carpeta / 'e.log')):
            funcion()
        return [(e.origen, e.mensaje) for e in r._lista if e.nivel == 'error']
    finally:
        r._lista.clear()
        r._lista.extend(antes)


@caso('Datos del usuario')
def preferencias_que_no_se_guardan_lo_dice_el_registro():
    """guardar_prefs devolvía False (archivo bloqueado, disco lleno) y nadie lo miraba: los ajustes volvían atrás al reiniciar sin explicación."""
    import archivos_seguros
    with parches((archivos_seguros, 'mezclar_json', lambda *a, **k: False)):
        if hasattr(ajustes_ui, '_PREFS_FALLO_DICHO'):
            ajustes_ui._PREFS_FALLO_DICHO[0] = False
        errores = _errores_del_registro(lambda: (ajustes_ui.guardar_prefs({'pagina': 'inicio'}), ajustes_ui.guardar_prefs({'pagina': 'sfx'})))
    esperar(len(errores) == 1, f'errores en el Registro: {errores} (uno solo, aunque falle dos veces)')


@caso('Datos del usuario')
def go_sin_emojis_ni_sonidos_lo_dice_el_registro():
    """Un fallo al preparar los emojis o los sonidos de GO devolvía {} en silencio: GO salía sin ellos y el Registro no decía nada."""
    M = principal()
    import emojis
    import sfx_rules
    falso = types.SimpleNamespace(msg_queue=__import__('queue').Queue(), _un_clic=False, plantilla_sel='', video_var=types.SimpleNamespace(get=lambda: ''))

    def roto(*a, **k):
        raise KeyError('fallo de prueba de los emojis')

    def roto_sfx(*a, **k):                          # (otro texto: el Registro junta en una línea el MISMO mensaje repetido en < 4 s)
        raise KeyError('fallo de prueba de los sonidos')
    with parches((emojis, 'asignar', roto), (sfx_rules, 'cargar_reglas', roto_sfx)):
        errores = _errores_del_registro(lambda: (M.SubtitleApp._preparar_emojis(falso, [{'texto': 'hola'}], []),
                                                 M.SubtitleApp._preparar_sfx(falso, [{'texto': 'hola'}])))
    origenes = sorted(o for o, _m in errores)
    esperar(origenes == ['GO · emojis', 'GO · sonidos'], f'errores en el Registro: {errores}')


@caso('Datos del usuario')
def free_sin_sidecar_nuevo_no_usa_el_viejo():
    """Resolve Free 21.1 (sin `io`) solo lee el sidecar «.json.lua»: si no se podía escribir (el antivirus lo tenía abierto), el fallo se tragaba
    y quedaba el del GO ANTERIOR, que Resolve colocaba sin que nadie se enterara."""
    import archivos_seguros
    import registro
    import sidecar_lua
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_sidecar_'))
    manifiesto = carpeta / 'subtitles_manifest.json'
    for s in sidecar_lua.rutas_sidecar(manifiesto):
        s.write_text('return {video = "VIDEO_ANTERIOR"}\n', encoding='utf-8')
    real = archivos_seguros.escribir_texto

    def bloqueado(ruta, *a, **k):
        if str(ruta).endswith('.lua'):
            raise PermissionError(13, 'El proceso no tiene acceso al archivo porque está siendo utilizado por otro proceso', str(ruta))
        return real(ruta, *a, **k)
    r = registro.registro()
    antes = list(r._lista)
    r._lista.clear()
    try:
        with parches((archivos_seguros, 'escribir_texto', bloqueado), (resolve_mcp, 'ruta_exe', lambda: None), (registro, 'CARPETA', carpeta),
                     (registro, 'ARCHIVO', carpeta / 'c.log'), (registro, 'ARCHIVO_ERRORES', carpeta / 'e.log')):
            ok = sidecar_lua.escribir_sidecar(manifiesto, {'video': 'VIDEO_NUEVO'})
        errores = [e.mensaje for e in r._lista if e.nivel == 'error']
    finally:
        r._lista.clear()
        r._lista.extend(antes)
    viejos = [s.name for s in sidecar_lua.rutas_sidecar(manifiesto) if s.exists() and 'VIDEO_ANTERIOR' in s.read_text(encoding='utf-8')]
    esperar(ok is False and not viejos and errores, f'devolvió {ok!r} · siguen los del GO anterior: {viejos} · errores en el Registro: {errores}')


# ---------------------------------------------------------------------------------------------------------------------------------------
# Scripts de Resolve y packs (auditoría 5.85)
# ---------------------------------------------------------------------------------------------------------------------------------------
def _codigo_de(ruta, nombres):
    """Las funciones y asignaciones `nombres` de un archivo (también funciones anidadas), ejecutadas aparte: para probar los scripts de
    Resolve sin Resolve."""
    import ast
    arbol = ast.parse(pathlib.Path(ruta).read_text(encoding='utf-8'))
    trozos = [n for n in ast.walk(arbol) if (isinstance(n, ast.FunctionDef) and n.name in nombres)
              or (isinstance(n, ast.Assign) and n in arbol.body and any(getattr(t, 'id', '') in nombres for t in n.targets))]
    ns = {'Path': pathlib.Path}
    exec(compile(ast.Module(body=trozos, type_ignores=[]), str(ruta), 'exec'), ns)
    return ns


@caso('Scripts de Resolve y packs')
def agrandar_con_un_fallo_no_deja_la_palabra_al_cuadrado():
    """Studio, palabra grande del estilo «guion» con zoom 2: si una herramienta del macro fallaba DESPUÉS de agrandar RestingSize, la función
    devolvía False y quien llama ponía además ZoomX = 2 (la palabra a ×4). El .lua (su gemelo) da por hecho el tamaño y sigue."""
    # (v6.06: + comp_de y su caché: desde la 6.04 agrandar_sin_zoom pide el comp por comp_de; sin ellos el caso fallaba con NameError)
    ns = _codigo_de(os.path.join(RAIZ, '2_recursos', 'resolve_scripts', 'CineCaptions.py'), ('AGRANDAR_LUXE', '_COMP_CLIP', 'comp_de', 'agrandar_sin_zoom'))

    class Herramienta:
        def __init__(self, **v):
            self.v = v

        def GetInput(self, e):
            return self.v.get(e)

        def SetInput(self, e, x):
            self.v[e] = x
    tam = Herramienta(RestingSize=0.1, StartSize=0.1, EndSize=0.1)

    class Comp:
        def FindTool(self, nombre):
            if nombre == 'glow1':
                raise RuntimeError('FindTool falló')
            return tam if nombre == 'sizeCtrl' else None
    item = types.SimpleNamespace(GetFusionCompByIndex=lambda i: Comp())
    hecho = ns['agrandar_sin_zoom'](item, 2.0)
    esperar(hecho is True and abs(tam.v['RestingSize'] - 0.2) < 1e-9, f'devolvió {hecho} con RestingSize {tam.v["RestingSize"]} (×2 ya hecho)')


@caso('Scripts de Resolve y packs')
def informe_lee_bien_la_version_del_puente():
    """instalacion_scripts.txt y el diagnóstico del Puente decían «sin_lectura (del programa v5.84)»: tomaban la primera línea con VERSION y
    comillas, que es un comentario del Puente."""
    ns = _codigo_de(os.path.join(CODIGO, 'instalador_scripts.py'), ('_version_del_puente_en',))
    texto = pathlib.Path(RAIZ, '2_recursos', 'resolve_scripts', 'CineCaptions_Puente.lua').read_text(encoding='utf-8')
    version = re.search(r'^local VERSION = "([^"]+)"', texto, re.M).group(1)
    leida = ns['_version_del_puente_en'](pathlib.Path(RAIZ, '2_recursos', 'resolve_scripts'))
    esperar(leida.startswith(version + ' '), f'leyó «{leida}» (el Puente es la {version})')


@caso('Scripts de Resolve y packs')
def gemelos_emoji_solo_con_la_caja_de_dos_valores():
    """El emoji de un bloque se pone encima o debajo de su caja (arriba, abajo). El .py (Studio) solo usa la caja si tiene 2 valores; el .lua
    (Free) también con la de 4 de la línea de los Estilos 3 y 7: tomaba x0 por «arriba» y el emoji salía lejos de su línea."""
    carpeta = pathlib.Path(RAIZ, '2_recursos', 'resolve_scripts')
    py = len(re.findall(r'isinstance\(caja, \(list, tuple\)\) and len\(caja\) == 2', (carpeta / 'CineCaptions.py').read_text(encoding='utf-8')))
    lua_texto = (carpeta / 'CineCaptions_Subtitulos.lua').read_text(encoding='utf-8')
    lua_bien = len(re.findall(r'type\(caja\) == "table" and #caja == 2 and tonumber\(caja\[1\]\)', lua_texto))
    lua_todos = len(re.findall(r'type\(caja\) == "table" and .*tonumber\(caja\[1\]\) and tonumber\(caja\[2\]\)', lua_texto))
    esperar(py >= 2 and lua_bien == lua_todos == py, f'.py comprueba 2 valores en {py} sitios; .lua en {lua_bien} de {lua_todos}')


@caso('Scripts de Resolve y packs')
def los_scripts_que_ya_no_se_usan_salen_de_resolve():
    """v6.15: los tres del SFX Lab seguían en el menú de Resolve Free sin que nadie los lanzara. Se borran del programa Y de Resolve (con copia), sin
    tocar un script propio del usuario; y toda acción del Puente tiene su archivo."""
    import instalador_scripts as ins
    origen = pathlib.Path(RAIZ, '2_recursos', 'resolve_scripts')
    tabla = re.search(r'local SCRIPTS = \{(.*?)\n\}', (origen / 'CineCaptions_Puente.lua').read_text(encoding='utf-8'), re.S).group(1)
    acciones = dict(re.findall(r'^\s*(\w+) = "([^"]+)"', tabla, re.M))
    sin_archivo = [v for v in acciones.values() if not (origen / v).is_file()]
    aun_estan = [n for n in ins.NOMBRES_VIEJOS if (origen / n).exists()]
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_scripts_'))
    menu = casa / 'Scripts' / 'Utility'
    menu.mkdir(parents=True)
    for n in ('CineCaptions_InsertarSFX.lua', 'CineCaptions_SfxMarcadores.lua', 'CineCaptions_SfxReemplazar.lua', 'RCS_Puente.lua', 'CineCaptions_Puente.lua', 'Mi_script.lua'):
        (menu / n).write_text('-- prueba', encoding='utf-8')
    with parches((ins, 'raices_scripts_resolve', lambda: [casa / 'Scripts']), (pathlib.Path, 'home', staticmethod(lambda: casa))):
        ins.retirar_scripts_viejos()
    quedan, copias = sorted(p.name for p in menu.iterdir()), len(list((casa / 'DaVinciSubtitles' / 'respaldo_scripts_viejos').glob('*')))
    esperar(not sin_archivo and not aun_estan and set(acciones) >= {'detectar', 'subtitulos', 'efectos', 'edicion_pro'} and quedan == ['CineCaptions_Puente.lua', 'Mi_script.lua'] and copias == 4,
            f'acciones sin archivo: {sin_archivo} · viejos que aún viajan: {aun_estan} · en el menú: {quedan} · copias: {copias}')


@caso('Scripts de Resolve y packs')
def todo_pack_de_fabrica_tiene_revision_del_bin():
    """Sin revisión, un pack cambiado no se vuelve a importar en los proyectos que ya tienen su bin («Base títulos dinámicos» no la tenía)."""
    import plantillas
    faltan = sorted({p.nombre for p in plantillas.packs_incorporados() if p.incorporado} - set(plantillas.REVISION_BIN))
    esperar(not faltan, f'packs de fábrica sin REVISION_BIN: {faltan}')


# ---------------------------------------------------------------------------------------------------------------------------------------
# Arranque seguro (v5.85, Mac «no abre»): hijos de librerías que no reabren el programa, copias atascadas que se quitan, arranque con tope
# ---------------------------------------------------------------------------------------------------------------------------------------
_HIJO_CONGELADO = r'''
import sys, runpy
sys.frozen = True
sys.argv = ARGV
sys.path.insert(0, CODIGO)
import multiprocessing.resource_tracker as rt
rt.main = lambda fd: print('TRACKER', fd, flush=True)       # el resource_tracker de verdad: aquí solo dice que lo llamaron
try:
    runpy.run_path(SCRIPT, run_name='__main__')
    print('SIGUIO', flush=True)
except SystemExit as e:
    print('SALIDA', e.code, 'Qt' if 'PySide6.QtWidgets' in sys.modules else 'sin Qt', flush=True)
'''


def _como_hijo_congelado(argv, casa):
    """Corre el script principal como el .exe/.app congelado (sys.frozen) con `argv`, con HOME en `casa`. → (segundos, salida)."""
    codigo = (_HIJO_CONGELADO.replace('ARGV', repr(argv)).replace('CODIGO', repr(CODIGO))
              .replace('SCRIPT', repr(os.path.join(CODIGO, 'CineCaptions (script principal).py'))))
    entorno = dict(os.environ, HOME=casa, USERPROFILE=casa, QT_QPA_PLATFORM='offscreen')
    t0 = time.time()
    p = subprocess.run([sys.executable, '-c', codigo], capture_output=True, text=True, timeout=120, env=entorno, cwd=casa,
                       encoding='utf-8', errors='replace')
    return time.time() - t0, (p.stdout + p.stderr).strip()


@caso('Arranque seguro')
def hijo_de_libreria_no_reabre_el_programa():
    """El .exe/.app lanzado como Python por una librería («-B -S -I -c …»: el resource_tracker de multiprocessing, que en la 5.84 abría
    CineCaptions invisible y con el candado) corre SOLO su código y sale, sin Qt, sin candado y sin marca de sesión. Un arranque normal sigue."""
    casa = tempfile.mkdtemp(prefix='cc_hijo_')
    marca = os.path.join(casa, 'hijo.txt')
    pruebas = [
        (['CineCaptions', '-B', '-S', '-I', '-c', 'from multiprocessing.resource_tracker import main;main(9)'], 'TRACKER 9'),
        (['CineCaptions', '-B', '-S', '-I', '-c', "import sys; open(sys.argv[1], 'w').write('ok')", marca], 'SALIDA 0 sin Qt'),
        (['CineCaptions', '-I', '-m', 'platform'], 'SALIDA 0 sin Qt'),
    ]
    for argv, espera in pruebas:
        tarda, salida = _como_hijo_congelado(argv, casa)
        esperar(espera in salida and 'SALIDA 0 sin Qt' in salida and tarda < 30, f'{argv[1:]}: {tarda:.1f} s · {salida[-300:]}')
    esperar(open(marca).read() == 'ok', 'el hijo «-c» no corrió su código con sus argumentos')
    for resto in ('.cinecaptions.lock', 'DaVinciSubtitles'):
        esperar(not os.path.exists(os.path.join(casa, resto)), f'un hijo dejó {resto}: arrancó parte del programa')
    # un arranque normal (una --tarea desconocida) no lo corta la guardia: llega a tareas_instalador
    estado = os.path.join(casa, 'estado.txt')
    _, salida = _como_hijo_congelado(['CineCaptions', '--tarea', 'no_existe', estado], casa)
    esperar('Tarea desconocida' in (open(estado, encoding='utf-8').read() if os.path.exists(estado) else ''), f'--tarea: {salida[-300:]}')
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    esperar(fuente.index('arranque_seguro.atender_hijo()') < fuente.index('import datetime'), 'la guardia debe ir antes de cargar el programa')


@caso('Arranque seguro')
def como_interprete_solo_reconoce_hijos():
    import arranque_seguro as A
    si = [['x', '-c', 'print(1)'], ['x', '-B', '-S', '-I', '-c', 'c', 'a'], ['x', '-X', 'utf8', '-m', 'mod'], ['x', '-OO', '-m', 'm']]
    no = [['x'], ['x', 'C:/videos/a.mp4'], ['x', '--tarea', 'verificar', 'e.txt'], ['x', '--reinicio'], ['x', '-psn_0_123'],
          ['x', '-c'], ['x', 'video -c.mp4'], ['x', '--multiprocessing-fork', 'pipe_handle=5']]
    malos = [a for a in si if A.como_interprete(a) is None] + [a for a in no if A.como_interprete(a) is not None]
    esperar(not malos, f'mal reconocidos: {malos}')
    esperar(A.como_interprete(['x', '-B', '-c', 'c', 'a', 'b']) == ('-c', 'c', ['a', 'b']), 'el resto de argumentos se pierde')


@caso('Arranque seguro')
def copia_atascada_solo_si_lo_esta():
    """Se cierra la copia del candado SOLO si es un hijo de librería o lleva minutos «abriendo» fuera de la licencia; ante la duda, nunca."""
    import arranque_seguro as A
    exe = '/Applications/CineCaptions.app/Contents/MacOS/CineCaptions'
    ahora = 10_000.0
    tracker = {'exe': exe, 'cmd': exe + ' -B -S -I -c from multiprocessing.resource_tracker import main;main(9)', 'edad': 30}
    normal = {'exe': exe, 'cmd': exe, 'edad': 600}
    con_video = {'exe': exe, 'cmd': exe + ' /Users/x/mi -c video.mp4', 'edad': 600}
    ajeno = {'exe': '/usr/bin/python3', 'cmd': '/usr/bin/python3 -c pass', 'edad': 600}
    casos = [
        ('hijo de librería', tracker, None, True),
        ('abriendo 6 min', normal, (ahora - 360, 'abriendo · creando la ventana'), True),
        ('abriendo 1 min', normal, (ahora - 60, 'abriendo · creando la ventana'), False),
        ('en la licencia 20 min', normal, (ahora - 1200, 'abriendo · ventana de licencia'), False),
        ('abierta y lista', normal, (ahora - 3600, 'listo'), False),
        ('marca de una sesión vieja', dict(normal, edad=30), (ahora - 3600, 'abriendo · antes de la ventana'), False),
        ('video con « -c » en el nombre', con_video, (ahora - 3600, 'listo'), False),
        ('otro programa', ajeno, (ahora - 3600, 'abriendo'), False),
        ('sin datos del proceso', None, (ahora - 3600, 'abriendo'), False),
    ]
    malos = []
    for nombre, info, marca, debe in casos:
        r = A.copia_atascada(999_999, info=info or {}, marca=marca or (ahora, 'listo'), ahora=ahora, ejecutable=exe)
        if bool(r) != debe:
            malos.append(f'{nombre}: {r!r}')
    esperar(not malos, '; '.join(malos))
    esperar(A._edad_ps('1-02:03:04') == 93784 and A._edad_ps(' 05:06') == 306, 'etime de ps mal leído')
    yo = A.info_proceso(os.getpid())
    esperar(yo is not None and yo.get('edad') is not None and yo['edad'] >= 0, f'info del propio proceso: {yo}')


@caso('Arranque seguro')
def candado_ocupado_por_copia_atascada_se_libera():
    """Otra copia con el candado de una sola ventana y atascada: se cierra y esta abre (antes: «ya se encuentra en ejecución» hasta reiniciar).
    Si la copia está bien, sigue viva y esta solo la trae al frente."""
    import arranque_seguro as A
    M = principal()
    casa = tempfile.mkdtemp(prefix='cc_candado_')
    candado = os.path.join(casa, '.cinecaptions.lock')
    tomar = ('import msvcrt, os, time\nf = open(r"%s", "w+")\nmsvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)\n' if sys.platform.startswith('win')
             else 'import fcntl, os, time\nf = open(r"%s", "w+")\nfcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)\n') % candado
    tomar += ('f.write(str(os.getpid())); f.flush()\nopen(r"%s", "w").write(str(os.getpid()))\nprint("tengo", flush=True)\ntime.sleep(120)\n'
              % os.path.join(casa, '.cinecaptions.pid'))
    vieja_home = pathlib.Path.__dict__.get('home')
    viejos = (A.es_cinecaptions, A.leer_marca, A.TOPE_ABRIENDO_S, M._traer_instancia_existente_al_frente)
    resultado = {}
    try:
        pathlib.Path.home = classmethod(lambda cls: pathlib.Path(casa))
        A.es_cinecaptions = lambda info, ejecutable=None: bool(info)
        A.TOPE_ABRIENDO_S = 1
        M._traer_instancia_existente_al_frente = lambda pid=None: None
        for estado, debe_abrir in (('listo', False), ('abriendo · creando la ventana', True)):
            dueno = subprocess.Popen([sys.executable, '-c', tomar], stdout=subprocess.PIPE, text=True)
            try:
                esperar(dueno.stdout.readline().strip() == 'tengo', 'el proceso de prueba no tomó el candado')
                time.sleep(3)
                A.leer_marca = lambda ruta=None, e=estado: (time.time() - 2, e)
                M._NOTAS_ARRANQUE.clear()
                abrio = M._asegurar_instancia_unica()
                try:                                      # (el python.exe de un venv es un lanzador: termina un instante después del de verdad)
                    dueno.wait(3)
                except subprocess.TimeoutExpired:
                    pass
                vivo = dueno.poll() is None
                resultado[estado] = (abrio, vivo, list(M._NOTAS_ARRANQUE))
            finally:
                if M._SINGLE_INSTANCE_LOCK is not None:
                    M._SINGLE_INSTANCE_LOCK.close()
                    M._SINGLE_INSTANCE_LOCK = None
                if dueno.poll() is None:
                    dueno.kill()
                dueno.wait(10)
    finally:
        if vieja_home is not None:
            pathlib.Path.home = vieja_home
        else:
            del pathlib.Path.home
        A.es_cinecaptions, A.leer_marca, A.TOPE_ABRIENDO_S, M._traer_instancia_existente_al_frente = viejos
        M._NOTAS_ARRANQUE.clear()
    abrio, vivo, notas = resultado.get('listo', (None, None, None))
    esperar(abrio is False and vivo is True and not notas, f'con una copia que funciona: {resultado.get("listo")}')
    abrio, vivo, notas = resultado.get('abriendo · creando la ventana', (None, None, None))
    esperar(abrio is True and vivo is False and notas and 'atascada' in notas[0], f'con una copia atascada: {resultado.get("abriendo · creando la ventana")}')


_ARRANQUE_COLGADO = r'''
import os, sys, threading, time
sys.path.insert(0, __CODIGO__)
from pathlib import Path
import registro, vigilancia
c = Path(__CARPETA__)
registro.CARPETA, registro.ARCHIVO, registro.ARCHIVO_ERRORES = c, c / "c.log", c / "e.log"
vigilancia.CARPETA = c
vigilancia.ARRANQUE_SIN_PULSO_S = 1.5
registro._PULSO_UI['t'] = time.time()
if __LATE__:                                 # una interfaz viva (p. ej. un diálogo esperando al usuario) sigue latiendo
    def latir():
        while True:
            registro._PULSO_UI['t'] = time.time(); time.sleep(0.2)
    threading.Thread(target=latir, daemon=True).start()
vigilancia.vigilar_arranque(45, tope_s=1.0)
time.sleep(9)
print("sigue vivo", flush=True)
os._exit(0)
'''


@caso('Arranque seguro')
def arranque_atascado_se_cierra_solo():
    """Sin ventana pasado el tope y con la interfaz sin latir: se anota, la marca lo dice y el proceso sale (suelta el candado). Con la
    interfaz latiendo (un diálogo esperando al usuario) no se toca."""
    resultados = {}
    for late in (False, True):
        carpeta = tempfile.mkdtemp(prefix='cc_arranque_')
        codigo = _ARRANQUE_COLGADO.replace('__CODIGO__', repr(CODIGO)).replace('__CARPETA__', repr(carpeta)).replace('__LATE__', repr(late))
        p = subprocess.run([sys.executable, '-c', codigo], capture_output=True, text=True, timeout=60, encoding='utf-8', errors='replace')
        try:
            marca = open(os.path.join(carpeta, 'sesion_abierta.flag'), encoding='utf-8').read()
        except OSError:
            marca = ''
        try:
            errores = open(os.path.join(carpeta, 'e.log'), encoding='utf-8', errors='replace').read()
        except OSError:
            errores = ''
        resultados[late] = (p.returncode, (p.stdout + p.stderr).strip()[-200:], marca, 'no terminó de abrir' in errores)
    codigo, salida, marca, anotado = resultados[False]
    esperar(codigo == 3 and 'sigue vivo' not in salida and 'cortado' in marca and anotado, f'atascado: {resultados[False]}')
    codigo, salida, marca, anotado = resultados[True]
    esperar(codigo == 0 and 'sigue vivo' in salida and 'cortado' not in marca, f'interfaz latiendo: {resultados[True]}')
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    esperar('vigilar_arranque(45, tope_s=' in fuente, 'main() no pone el tope del arranque')
    esperar("_marcar_sesion('abriendo · ventana de licencia')" in fuente, 'la ventana de licencia no se marca (contaría como atascada)')


@caso('Arranque seguro')
def postinstall_mac_limpia_y_pone_topes():
    """El postinstall quita los hijos huérfanos de la 5.84 (antes y después de las tareas) y ninguna tarea puede colgar el instalador."""
    texto = open(os.path.join(RAIZ, '7_mac', 'pkg', 'scripts', 'postinstall'), encoding='utf-8').read()
    esperar('\r' not in texto, 'postinstall con CRLF: bash no lo corre en la Mac')
    esperar(texto.count('limpiar_huerfanos') >= 3, 'falta limpiar_huerfanos antes o después de las tareas')
    esperar('pgrep -P 1 -f' in texto and 'con_tope "$TOPE"' in texto, 'faltan la limpieza de huérfanos o el tope por tarea')


# ---------------------------------------------------------------------------------------------------------------------------------------
# v5.86 (pedido: «en Mac aún no están todos los estilos y funciones»): el recorte de persona y el motor de voz e IA Qwen3 también en la Mac
# ---------------------------------------------------------------------------------------------------------------------------------------
def _cargar_archivo(nombre, *ruta):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, *ruta))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@contextlib.contextmanager
def _casa_falsa():
    """Path.home() en una carpeta temporal (y de vuelta al salir, también si falla)."""
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_casa_'))
    original = pathlib.Path.__dict__.get('home')
    pathlib.Path.home = classmethod(lambda cls: casa)
    try:
        yield casa
    finally:
        # (v5.87, visto en la Mac Intel de GitHub: en Python 3.13 `home` no está en Path.__dict__ sino en su clase madre; poner None aquí dejaba
        # Path.home roto para todos los casos siguientes)
        if original is not None:
            pathlib.Path.home = original
        else:
            del pathlib.Path.home
        import shutil
        shutil.rmtree(casa, ignore_errors=True)


@contextlib.contextmanager
def _torch_falso(cuda=False, mps=True, gb=10.7):
    """Un torch de mentira para elegir dispositivo y modelo en los scripts del motor (aquí no hay torch)."""
    t = types.SimpleNamespace(float32='f32', bfloat16='bf16', float16='f16',
                              cuda=types.SimpleNamespace(is_available=lambda: cuda, get_device_properties=lambda i: types.SimpleNamespace(
                                  total_memory=gb * 1024 ** 3), is_bf16_supported=lambda: True),
                              backends=types.SimpleNamespace(mps=types.SimpleNamespace(is_available=lambda: mps)),
                              mps=types.SimpleNamespace(recommended_max_memory=lambda: gb * 1024 ** 3))
    viejo, viejo_plat = sys.modules.get('torch'), sys.platform
    sys.modules['torch'] = t
    sys.platform = 'darwin'
    try:
        yield t
    finally:
        sys.platform = viejo_plat
        if viejo is None:
            sys.modules.pop('torch', None)
        else:
            sys.modules['torch'] = viejo


@caso('Datos del usuario')
def go_sin_video_con_video_sin_editores_no_es_un_error():
    """Informe de un cliente (5.84, Windows, Resolve Studio abierto): con «Video sin editores» elegido y ningún video, GO paraba en rojo
    («Error · Detuvo la tarea» en el paso timeline). Desde la 5.85 GO no arranca: Inicio dice qué hacer y el Registro guarda un
    AVISO (no un error). Lo mismo con Premiere y sin Resolve; con un video, o con Resolve, GO sigue."""
    import registro as R
    M = principal()
    video = tempfile.NamedTemporaryFile(suffix='.mp4', delete=False)
    video.close()
    malos = []
    try:
        for motivo, hay_video, pide in (('ajuste', False, True), ('premiere', False, True), ('sin_resolve', False, True),
                                        ('ajuste', True, False), (None, False, False)):
            anotado, reposo = [], []
            falso = types.SimpleNamespace(_go_archivo=None, video_var=types.SimpleNamespace(get=lambda v=hay_video: video.name if v else ''),
                                          _motivo_mp4=lambda m=motivo: m, go_panel=types.SimpleNamespace(reposo=lambda aviso='', **k: reposo.append(aviso)))
            falso._texto_pide_video = lambda m, f=falso: M.SubtitleApp._texto_pide_video(f, m)
            falso._secuencia_premiere = lambda elegido: ''            # (v5.94: sin Premiere conectado, como en este caso)
            with parches((R, 'aviso', lambda *a, **k: anotado.append(('aviso', a))), (R, 'error', lambda *a, **k: anotado.append(('error', a)))):
                r = M.SubtitleApp._go_pide_video(falso)
            if r != pide or (pide and ([n for n, _a in anotado] != ['aviso'] or not reposo or not reposo[0])) \
                    or (not pide and anotado):
                malos.append(f'{motivo} con video={hay_video}: {r} {anotado} {reposo}')
        # v5.87: con Resolve conectado (el caso del informe) la línea de Inicio dice también cómo volver a usar el timeline
        falso = types.SimpleNamespace(_estado_sistema={'modo': 'studio'})
        texto = M.SubtitleApp._texto_pide_video(falso, 'ajuste')
        if 'Usar con DaVinci Resolve' not in texto:
            malos.append(f'con Resolve conectado no dice cómo volver al timeline: «{texto}»')
        if 'Usar con DaVinci Resolve' in M.SubtitleApp._texto_pide_video(types.SimpleNamespace(), 'ajuste'):
            malos.append('sin Resolve conectado habla de Resolve')
    finally:
        os.unlink(video.name)
    esperar(not malos, '; '.join(malos))


@caso('Mac: estilos y motores')
def actualizar_en_mac_se_instala_y_vuelve_a_abrir():
    """El usuario: «en Mac al actualizar no se actualiza bien, no se abre solo, tengo que cerrarlo y volverlo a abrir». Hasta la 5.86 la Mac
    solo abría el .dmg; ahora saca el .pkg, deja un script aparte que espera a que el programa se cierre, lo instala y lo vuelve a abrir, y el
    programa se cierra (como en Windows)."""
    import plistlib
    import actualizaciones as A
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='cc_act_'))
    montaje = tmp / 'montado'
    montaje.mkdir()
    (montaje / 'Instalar_CineCaptions.pkg').write_bytes(b'pkg de prueba')
    dmg = tmp / 'CineCaptions_Mac_AppleSilicon_9.99.dmg'
    dmg.write_bytes(b'dmg')
    ordenes, lanzados = [], []

    def run(orden, **k):
        ordenes.append(orden[:2])
        salida = plistlib.dumps({'system-entities': [{'mount-point': str(montaje)}]}) if orden[1] == 'attach' else b''
        return types.SimpleNamespace(returncode=0, stdout=salida, stderr=b'')
    try:
        with parches((A.subprocess, 'run', run), (A.subprocess, 'Popen', lambda orden, **k: lanzados.append((orden, k))),
                     (A, 'carpeta_descargas', lambda: tmp)):
            ok = A._instalar_mac(dmg, 'contraseña')
        esperar(ok and (tmp / 'CineCaptions_Mac_AppleSilicon_9.99.pkg').read_bytes() == b'pkg de prueba', 'no sacó el .pkg del .dmg')
        esperar(['hdiutil', 'attach'] in ordenes and ['hdiutil', 'detach'] in ordenes, f'el .dmg no se monta y desmonta: {ordenes}')
        orden, k = lanzados[0]
        esperar(orden[0] == '/bin/bash' and orden[2] == str(os.getpid()) and orden[4] == A.APP_MAC and k.get('start_new_session'),
                f'el script no queda aparte esperando a ESTE programa: {orden} {k}')
        esperar(os.path.isabs(orden[3]), f'el .pkg va con ruta relativa (el script corre en otra carpeta y installer no lo encuentra): {orden[3]}')
        script = (tmp / 'actualizar_mac.sh').read_text(encoding='utf-8')
        esperar('kill -0 "$PID"' in script and 'installer -pkg "$PKG" -target /' in script and 'with administrator privileges' in script
                and '/usr/bin/open "$APP"' in script and 'open -W "$PKG"' in script, 'al script le falta esperar, instalar, el respaldo o reabrir')
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    esperar("elif sys.platform == 'darwin':" in fuente and 'despues(600, lambda: QApplication.instance().quit(), self)' in fuente,
            'en la Mac el programa no se cierra tras lanzar la actualización')


# ---------------------------------------------------------------------------------------------------------------------------------------
# v5.87 (pedido: «que notifiquen si sale una versión nueva aunque esté cerrado, que auto lo descargue y se instalen, Mac y Windows»)
# ---------------------------------------------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def _fondo_falso(estado_comprobar, abierto=False, plataforma='win32', fallar=False, root=False, usuario=False, respuesta=None):
    """actualizar_fondo con red, descarga, instalador y notificaciones de mentira; devuelve lo que pasó. v5.90: `usuario` = alguien frente
    a la Mac (se abre la tarjeta de aviso_mac, de mentira: queda en hecho['tarjetas']); `respuesta` = lo que elige en ella; `abierto` puede
    ser una función (el programa se abre a mitad)."""
    import actualizaciones
    import actualizar_fondo as F
    hecho = {'notificaciones': [], 'descargas': 0, 'instalaciones': [], 'abiertos': 0, 'tarjetas': [], 'motivos': [], 'cerradas': 0, 'pedidos': []}

    def tarjeta(modo, r, vieja='', **extra):
        hecho['tarjetas'].append(modo)
        hecho['motivos'].append(extra.get('motivo'))
        ident = f'id{len(hecho["tarjetas"])}'
        if modo == 'preguntar' and respuesta:
            hecho['pedidos'] = hecho['pedidos'] + [{'accion': respuesta, 'id': ident, 'pid': 4242}]
        return ident
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_fondo_'))
    archivo = {'url': 'https://x/CineCaptions_9.99.exe', 'sha256': 'ab' * 32, 'tam': 10}

    def descargar(arch, version_local='', **k):
        hecho['descargas'] += 1
        if fallar:
            raise RuntimeError('sin conexión')
        p = carpeta / 'CineCaptions_9.99.exe'
        p.write_bytes(b'x' * 10)
        return p
    viejo_plat = sys.platform
    sys.platform = plataforma
    try:
        with parches((actualizaciones, 'comprobar', lambda v, canal_beta=False, timeout=12: (
                         {'estado': estado_comprobar, 'version': '9.99', 'archivo': archivo} if estado_comprobar == 'nueva' else {'estado': estado_comprobar})),
                     (actualizaciones, 'descargar', descargar), (F, 'carpeta_estado', lambda: carpeta), (F, 'version_instalada', lambda: '5.87'),
                     (F, 'programa_abierto', lambda casa=None: abierto() if callable(abierto) else abierto),
                     (F, 'notificar', lambda t, titulo='CineCaptions': hecho['notificaciones'].append(t)),
                     (F, 'usuario_de_la_mac', lambda: ('ana', 501, carpeta) if usuario else None), (F, 'tarjeta_mac', tarjeta),
                     (F, 'cerrar_tarjeta_mac', lambda: hecho.__setitem__('cerradas', hecho['cerradas'] + 1)),
                     (F, '_instalar_windows', lambda ruta: hecho['instalaciones'].append(('win', str(ruta))) or True),
                     (F, '_instalar_mac', lambda ruta: hecho['instalaciones'].append(('mac', str(ruta))) or True),
                     (F, '_abrir_como_usuario', lambda: hecho.__setitem__('abiertos', hecho['abiertos'] + 1)),
                     (F, 'es_root', lambda: root), (F, '_tomar_pedidos', lambda: hecho.get('pedidos', [])),
                     (F, 'ESPERA_RESPUESTA_S', 0), (F, 'MARGEN_RESPUESTA_S', 1.5),
                     (F, '_textos', lambda: (lambda t, **k: t.format(**k)))):
            yield F, hecho, carpeta
    finally:
        sys.platform = viejo_plat
        import shutil
        shutil.rmtree(carpeta, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def con_el_programa_cerrado_avisa_descarga_e_instala():
    """Windows (tarea programada): hay versión nueva y CineCaptions está cerrado → notificación, descarga comprobada e instalador en
    silencio. Mac (servicio de root): lo mismo, instala sin contraseña y avisa al terminar."""
    with _fondo_falso('nueva', plataforma='win32') as (F, hecho, _c):
        r = F.correr()
    esperar(r == 'instalando' and hecho['descargas'] == 1 and hecho['instalaciones'] and hecho['instalaciones'][0][0] == 'win'
            and len(hecho['notificaciones']) == 1 and '9.99' in hecho['notificaciones'][0], f'Windows: {r} {hecho}')
    with _fondo_falso('nueva', plataforma='darwin', root=True) as (F, hecho, _c):
        r = F.correr()
    esperar(r == 'instalada' and hecho['instalaciones'][0][0] == 'mac' and len(hecho['notificaciones']) == 2, f'Mac: {r} {hecho}')


@caso('Actualizaciones con el programa cerrado')
def con_el_programa_abierto_no_toca_nada():
    """Con CineCaptions abierto la tarea de fondo no descarga ni instala (lo hace el programa al cerrarse); al día, tampoco."""
    with _fondo_falso('nueva', abierto=True) as (F, hecho, _c):
        r = F.correr()
    esperar(r == 'abierto' and not hecho['descargas'] and not hecho['instalaciones'] and not hecho['notificaciones'], f'abierto: {r} {hecho}')
    with _fondo_falso('al_dia') as (F, hecho, _c):
        r = F.correr()
    esperar(r == 'al_dia' and not hecho['descargas'], f'al día: {r} {hecho}')
    with _fondo_falso('error') as (F, hecho, _c):
        r = F.correr()
    esperar(r == 'sin_red' and not hecho['descargas'], f'sin red: {r} {hecho}')


@caso('Actualizaciones con el programa cerrado')
def un_fallo_no_se_reintenta_enseguida_salvo_un_pedido():
    """Si la descarga falla, la tarea de cada 4 h no lo vuelve a intentar hasta pasadas REINTENTO_S; un pedido del programa (Mac: «Actualizar»
    o al cerrar) sí, y al final vuelve a abrir el programa aunque falle."""
    with _fondo_falso('nueva', fallar=True, plataforma='darwin', root=True) as (F, hecho, _c):
        r1 = F.correr()
        r2 = F.correr()
        hecho['pedidos'] = [{'reabrir': True, 'pid': 1}]
        r3 = F.correr()
    esperar((r1, r2, r3) == ('fallo', 'espera', 'fallo') and hecho['abiertos'] == 1, f'{(r1, r2, r3)} {hecho}')


@caso('Actualizaciones con el programa cerrado')
def programa_abierto_lo_dice_el_candado():
    """La tarea sabe si CineCaptions está abierto por el MISMO candado que usa el programa (~/.cinecaptions.lock), tomado por otro proceso."""
    import actualizar_fondo as F
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_casa_'))
    try:
        esperar(F.programa_abierto(casa) is False, 'sin archivo de candado cuenta como abierto')
        listo = casa / 'listo'
        codigo = ('import msvcrt, sys, time, pathlib\n' if sys.platform.startswith('win') else 'import fcntl, sys, time, pathlib\n') + (
            f"f = open(r'{casa / '.cinecaptions.lock'}', 'w+')\n"
            + ("msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)\n" if sys.platform.startswith('win') else "fcntl.flock(f.fileno(), fcntl.LOCK_EX)\n")
            + f"pathlib.Path(r'{listo}').write_text('1')\ntime.sleep(20)\n")
        dueno = subprocess.Popen([getattr(sys, '_base_executable', sys.executable), '-c', codigo])   # (sin el lanzador del venv: kill mata al dueño)
        try:
            for _ in range(100):
                if listo.exists():
                    break
                time.sleep(0.05)
            esperar(F.programa_abierto(casa) is True, 'con el candado tomado por otro proceso no lo ve abierto')
        finally:
            dueno.kill()
            dueno.wait(5)
        esperar(F.programa_abierto(casa) is False, 'con el candado libre lo sigue viendo abierto')
    finally:
        import shutil
        shutil.rmtree(casa, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def windows_tarea_programada_sin_permisos_de_administrador():
    """La tarea de Windows: XML válido, cada CADA_H h, «en cuanto se pueda» si el equipo estaba apagado, sin permisos de administrador
    (LeastPrivilege, sin disparador de inicio de sesión ni carpeta propia: los dos piden administrador), con el .exe instalado y la tarea
    nueva; el desinstalador la quita."""
    import xml.etree.ElementTree as ET
    import actualizar_fondo as F
    exe = r'C:\Users\Ana Pérez\AppData\Local\Programs\CineCaptions\CineCaptions.exe'
    texto = F.xml_tarea(exe, r'EQUIPO\Ana Pérez')
    raiz = ET.fromstring(texto.split('?>', 1)[1])
    ns = {'t': 'http://schemas.microsoft.com/windows/2004/02/mit/task'}
    esperar(raiz.find('.//t:TimeTrigger/t:Repetition/t:Interval', ns).text == f'PT{F.CADA_H}H', 'sin repetición cada CADA_H h')
    esperar(raiz.find('.//t:Settings/t:StartWhenAvailable', ns).text == 'true', 'sin «en cuanto se pueda»')
    esperar(raiz.find('.//t:Principal/t:RunLevel', ns).text == 'LeastPrivilege', 'pide administrador')
    esperar(raiz.find('.//t:LogonTrigger', ns) is None and '\\' not in F.NOMBRE_TAREA, 'disparador o carpeta que piden administrador')
    esperar(raiz.find('.//t:Exec/t:Command', ns).text == f'"{exe}"' and raiz.find('.//t:Exec/t:Arguments', ns).text == '--tarea actualizar_fondo',
            'la acción no corre el .exe instalado con la tarea')
    cs = open(os.path.join(RAIZ, '3_compilar', 'Instalador.cs'), encoding='utf-8').read()
    esperar(f'/Delete /TN \\"{F.NOMBRE_TAREA}\\" /F' in cs, 'el desinstalador no quita la tarea programada')
    import tareas_instalador
    esperar('actualizar_fondo' in tareas_instalador.TAREAS, 'falta la tarea actualizar_fondo')


@caso('Actualizaciones con el programa cerrado')
def mac_servicio_de_root_seguro_y_sin_contrasena():
    """El .pkg pone el servicio del sistema (de root): al encender, cada 4 h y al momento con un pedido (QueueDirectories); no lo recarga
    si ya corre (podría ser él quien instala); carpetas de root (la de pedidos con sticky bit). El servicio solo lee pedidos de archivos
    normales; el desinstalador lo quita. «Actualizar» en la Mac va por el servicio (sin contraseña) si está."""
    texto = open(os.path.join(RAIZ, '7_mac', 'pkg', 'scripts', 'postinstall'), encoding='utf-8').read()
    for pieza in ('<key>QueueDirectories</key>', '<key>StartInterval</key><integer>3600</integer>', '<key>RunAtLoad</key><true/>',
                  'launchctl print "system/$ETIQUETA" >/dev/null 2>&1 || launchctl bootstrap system "$PLIST"', 'chmod 1777 "$COMPARTIDA/pedidos"',
                  'chown root:wheel "$PLIST"', '[ -L "$COMPARTIDA" ]', '<string>actualizar_fondo</string>'):
        esperar(pieza in texto, f'al postinstall le falta: {pieza}')
    esperar(texto.index('ETIQUETA="com.cinemaproductions') < texto.index('USUARIO=$(stat'), 'el servicio se pone después de salir sin usuario')
    des = open(os.path.join(RAIZ, '7_mac', 'Desinstalar_CineCaptions.command'), encoding='utf-8').read()
    esperar('launchctl bootout "system/$ETIQUETA"' in des and 'launchctl bootout "gui/$(id -u)/$ETIQUETA"' in des
            and 'ETIQUETA="com.cinemaproductions.cinecaptions.actualizar"' in des, 'el desinstalador no quita los servicios')
    import actualizar_fondo as F
    import actualizaciones as A
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_ped_')) / 'pedidos'
    carpeta.mkdir()
    (carpeta / 'pedido_1.json').write_text(json.dumps({'reabrir': True, 'pid': 123, 'dmg': '/x.dmg'}))
    (carpeta / 'grande.json').write_text('{"a": "' + 'x' * 5000 + '"}')
    try:
        with parches((F, 'PEDIDOS_MAC', carpeta), (sys, 'platform', 'darwin'), (F, 'es_root', lambda: False)):
            pedidos = F._tomar_pedidos(carpeta)
        esperar(pedidos == [{'reabrir': True, 'pid': 123, 'dmg': '/x.dmg'}] and not list(carpeta.iterdir()),
                f'pedidos mal leídos o sin vaciar: {pedidos} {list(carpeta.iterdir())}')
        llamado = []
        with parches((sys, 'platform', 'darwin'), (F, 'pedir_al_servicio', lambda reabrir=True, dmg=None: llamado.append((reabrir, dmg)) or True)):
            ok = A._instalar_mac('/tmp/CineCaptions_9.99.dmg', 'contraseña')
        esperar(ok and llamado == [(True, '/tmp/CineCaptions_9.99.dmg')], f'«Actualizar» en la Mac no va por el servicio: {llamado}')
    finally:
        import shutil
        shutil.rmtree(carpeta.parent, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def mac_avisa_con_la_tarjeta_de_cinecaptions_y_deja_elegir():
    """v5.90 (el usuario: «en Mac sigue sin recibir actualizaciones… que notifique de verdad, con más permiso y control»; MEDIDO en Macs de
    GitHub: la notificación de osascript no salía en pantalla). Con alguien frente a la Mac el servicio descarga y PREGUNTA con la tarjeta de
    CineCaptions (sin notificaciones invisibles): «Actualizar ahora» instala y abre la tarjeta del final; «Más tarde» la aplaza (la pasada
    siguiente no vuelve a preguntar ni a descargar); sin respuesta se instala sola; si se abre el programa mientras pregunta, se cierra la
    tarjeta y no instala; «Actualizar» desde el programa enseña «instalando» y lo vuelve a abrir; un fallo lo dice en palabras claras."""
    # v5.92 (el usuario: «que si la recibe se instale y se vuelva a abrir con la versión nueva»): «Actualizar ahora» abre CineCaptions al
    # terminar (sin la tarjeta del final); si nadie elige, se instala sola y queda la tarjeta «Abrir CineCaptions»
    with _fondo_falso('nueva', plataforma='darwin', root=True, usuario=True, respuesta='instalar') as (F, hecho, _c):
        r = F.correr()
    esperar(r == 'instalada' and hecho['tarjetas'] == ['preguntar'] and hecho['instalaciones'] and hecho['abiertos'] == 1
            and not hecho['notificaciones'], f'«Actualizar ahora»: {r} {hecho}')
    with _fondo_falso('nueva', plataforma='darwin', root=True, usuario=True, respuesta='luego') as (F, hecho, _c):
        r1 = F.correr()
        r2 = F.correr()
        pospuesta = F._leer_estado().get('pospuesta') or {}
    esperar((r1, r2) == ('pospuesta', 'pospuesta') and hecho['tarjetas'] == ['preguntar'] and hecho['descargas'] == 1 and not hecho['instalaciones']
            and pospuesta.get('version') == '9.99' and float(pospuesta.get('hasta') or 0) > time.time() + 3 * 3600, f'«Más tarde»: {(r1, r2)} {hecho} {pospuesta}')
    t0 = time.time()
    with _fondo_falso('nueva', plataforma='darwin', root=True, usuario=True) as (F, hecho, _c):
        r = F.correr()
    esperar(r == 'instalada' and hecho['tarjetas'] == ['preguntar', 'hecha'] and hecho['abiertos'] == 0 and time.time() - t0 < 15,
            f'sin respuesta: {r} {hecho}')
    with _fondo_falso('nueva', plataforma='darwin', root=True, usuario=True) as (F, hecho, _c):
        hecho['pedidos'] = []
        F.tarjeta_mac = lambda modo, r, vieja='', **k: (hecho['tarjetas'].append(modo),
                                                         hecho.__setitem__('pedidos', [{'accion': 'instalar', 'id': 'c1', 'sola': True}]) if modo == 'preguntar' else None,
                                                         'c1')[-1]
        r = F.correr()
    esperar(r == 'instalada' and hecho['tarjetas'] == ['preguntar', 'hecha'] and hecho['abiertos'] == 0,
            f'la cuenta atrás de la tarjeta acabó (sola): {r} {hecho}')
    # v5.92 (MEDIDO en Macs de GitHub: instalada, pero CineCaptions no se abría): la tarjeta ES CineCaptions; `open` sin -n solo la traía
    # al frente. Se cierra la tarjeta y se abre una instancia nueva; el botón «Abrir CineCaptions» de la tarjeta, igual
    import actualizar_fondo as F2
    ordenes, cerradas = [], []
    viejo_plat = sys.platform
    with parches((F2, 'es_root', lambda: False), (F2, 'cerrar_tarjeta_mac', lambda: cerradas.append(1)),
                 (F2, 'app_instalada', lambda: pathlib.PurePosixPath('/Applications/CineCaptions.app')),
                 (F2.subprocess, 'run', lambda orden, **k: ordenes.append(list(orden)))):
        sys.platform = 'darwin'
        try:
            F2._abrir_como_usuario()
        finally:
            sys.platform = viejo_plat
    esperar(cerradas and ordenes == [['/usr/bin/open', '-n', '/Applications/CineCaptions.app']], f'reabrir: {ordenes} {cerradas}')
    fuente_aviso = open(os.path.join(CODIGO, 'aviso_mac.py'), encoding='utf-8').read()
    esperar("['/usr/bin/open', '-n', str(actualizar_fondo.app_instalada())]" in fuente_aviso, '«Abrir CineCaptions» de la tarjeta sin -n')
    vistas = []
    with _fondo_falso('nueva', plataforma='darwin', root=True, usuario=True, abierto=lambda: vistas.append(1) or len(vistas) > 1) as (F, hecho, _c):
        r = F.correr()
    esperar(r == 'abierto' and hecho['cerradas'] == 1 and not hecho['instalaciones'], f'se abrió mientras preguntaba: {r} {hecho}')
    with _fondo_falso('nueva', plataforma='darwin', root=True, usuario=True) as (F, hecho, _c):
        hecho['pedidos'] = [{'reabrir': True, 'pid': 1}]
        r = F.correr()
    esperar(r == 'instalada' and hecho['tarjetas'] == ['instalando'] and hecho['abiertos'] == 1, f'«Actualizar» desde el programa: {r} {hecho}')
    with _fondo_falso('nueva', plataforma='darwin', root=True, usuario=True, fallar=True) as (F, hecho, _c):
        hecho['pedidos'] = [{'reabrir': False, 'pid': 1}]
        r = F.correr()
    esperar(r == 'fallo' and hecho['tarjetas'] == ['instalando', 'fallo'] and hecho['motivos'][-1] == 'Se cortó la descarga (revisa internet).',
            f'fallo: {r} {hecho}')
    with _fondo_falso('nueva', plataforma='darwin', root=True, usuario=True) as (F, hecho, _c):
        hecho['pedidos'] = [{'accion': 'luego', 'id': 'viejo', 'pid': 99999}]                     # una respuesta que llegó tarde no instala
        r = F.correr()
    esperar(r == 'instalada' and hecho['tarjetas'][0] == 'preguntar', f'respuesta tardía tratada como pedido: {r} {hecho}')


@caso('Actualizaciones con el programa cerrado')
def la_misma_version_ya_bajada_no_se_vuelve_a_bajar():
    """v5.90 (medido en Macs de GitHub: el servicio bajaba los 711 MB en CADA pasada y macOS dejaba un informe por escribir más de 1 GB en
    minutos): la versión ya descargada y comprobada se reutiliza; si el archivo que hay no cuadra con el SHA-256 firmado, se baja otra vez."""
    import actualizaciones as A
    datos = b'instalador de prueba ' * 5000
    archivo = {'url': 'https://x/CineCaptions_Mac_AppleSilicon_9.99.dmg', 'sha256': hashlib.sha256(datos).hexdigest(), 'tam': len(datos)}
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_reusa_'))
    bajadas = []

    class Resp(io.BytesIO):
        headers = {'Content-Length': str(len(datos))}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    try:
        with parches((A, 'carpeta_descargas', lambda: carpeta), (A, '_abrir', lambda url, v, t: bajadas.append(url) or Resp(datos))):
            r1 = A.descargar(archivo, '9.98')
            r2 = A.descargar(archivo, '9.98')
            pathlib.Path(r2).write_bytes(b'roto')
            r3 = A.descargar(archivo, '9.98')
        esperar(len(bajadas) == 2 and r1 == r2 == r3 and pathlib.Path(r3).read_bytes() == datos, f'bajadas {len(bajadas)} (se esperaban 2)')
    finally:
        import shutil
        shutil.rmtree(carpeta, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def mac_se_instala_sin_contrasena():
    """v5.91 (el usuario: «omite que pida contraseña para poderse instalar»): sin .pkg que abrir (en /Applications un .pkg SIEMPRE pide
    contraseña) y un paquete OCULTO, sin la app, para el servicio de root de las 5.87-5.90 (busca *.pkg con pathlib, que ve los ocultos); su
    postinstall copia la app del disco que queda junto a él antes de lo de siempre. Fondo a 600 × 360 (y al doble).
    v5.92 (el usuario: «necesito que funcione el instalador como el de CineSlide»): el disco trae «Instalar CineCaptions.app» (sin enlace a
    Aplicaciones) y la app OCULTA, «.CineCaptions.app»."""
    import importlib.util as iu
    from PIL import Image
    sh = open(os.path.join(RAIZ, '7_mac', 'Construir_Instalador_Mac.sh'), encoding='utf-8').read()
    esperar('pkgbuild --nopayload --scripts' in sh and 'productbuild' not in sh and 'ditto "$APP" "$STAGE/.CineCaptions.app"' in sh
            and 'ditto "$INSTALADOR" "$STAGE/Instalar CineCaptions.app"' in sh
            and 'cp "$PKG" "$STAGE/.Actualizar CineCaptions.pkg"' in sh, 'el disco no se arma con el instalador + la app y el paquete ocultos')
    espec = iu.spec_from_file_location('ajustes_dmg_prueba', os.path.join(RAIZ, '7_mac', 'dmg', 'ajustes_dmg.py'))
    mod = iu.module_from_spec(espec)
    mod.__dict__['defines'] = {'stage': '/tmp/stage', 'fondo': '/tmp/fondo.tiff', 'icono': None}
    espec.loader.exec_module(mod)
    nombres = [os.path.basename(f) for f in mod.files]
    esperar(nombres == ['Instalar CineCaptions.app', '.CineCaptions.app', '.Actualizar CineCaptions.pkg']
            and mod.symlinks == {'CineCaptions.app': '.CineCaptions.app'} and mod.format == 'ULFO'
            and set(mod.icon_locations) == set(nombres) | {'CineCaptions.app'} and mod.icon_locations['Instalar CineCaptions.app'] == (300, 168),
            f'ajustes del disco: {nombres} {getattr(mod, "symlinks", None)}')
    esperar('-D formato=UDRW' in sh and 'chflags -h hidden "$MONTADO/CineCaptions.app"' in sh and 'hdiutil convert "$DMG_RW" -format ULFO' in sh,
            'el enlace de la 5.91 no se esconde antes de comprimir el disco')
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_oculto_'))
    try:
        (carpeta / '.Actualizar CineCaptions.pkg').write_bytes(b'x')
        esperar([p.name for p in carpeta.glob('*.pkg')] == ['.Actualizar CineCaptions.pkg'], 'pathlib no ve el paquete oculto')
    finally:
        import shutil
        shutil.rmtree(carpeta, ignore_errors=True)
    tam = (Image.open(os.path.join(RAIZ, '7_mac', 'dmg', 'fondo.png')).size, Image.open(os.path.join(RAIZ, '7_mac', 'dmg', 'fondo@2x.png')).size)
    esperar(tam == ((600, 360), (1200, 720)) and mod.window_rect[1] == (600, 388), f'fondo {tam} ventana {mod.window_rect}')
    post = open(os.path.join(RAIZ, '7_mac', 'pkg', 'scripts', 'postinstall'), encoding='utf-8').read()
    esperar('copiar_app_del_disco "${1:-$PACKAGE_PATH}" || exit 1' in post and '"${PAQUETE%.pkg}.dmg"' in post
            and 'chown -R root:wheel "$APP.nuevo"' in post and post.index('copiar_app_del_disco "${1') < post.index('ETIQUETA="com.'),
            'el postinstall no copia la app del disco antes de lo demás')
    esperar('\r' not in post, 'el postinstall tiene CRLF (bash en la Mac no lo corre)')
    esperar('for N in .CineCaptions.app CineCaptions.app' in post, 'el postinstall no busca la app oculta del disco nuevo')


@caso('Actualizaciones con el programa cerrado')
def mac_instalador_deja_el_motor_bajando():
    """v5.92 (el usuario: «que el motor de voz e IA empiece a bajarse desde el instalador, para que el primer GO no tenga que esperarlo»):
    el paso 7 lanza `--tarea motor_fondo` APARTE (nueva sesión, sin ventana: QT offscreen) salvo que el motor ya esté o ya se baje; la tarea
    baja Whisper y, en Apple Silicon, el motor Qwen3 (sin sitio, o si falla, deja la marca para que CineCaptions no lo reintente hoy); una
    sola instalación ENTRE procesos: con el candado en otro proceso, `instalando()` da su avance y una segunda `instalar()` no empieza."""
    import shutil
    import archivos_seguros
    import instalar_mac as IM
    import motor_voz as MV
    import vigilancia as V
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_motor_fondo_'))
    lanzados = []
    try:
        with parches((MV, 'carpeta', lambda: casa / 'motor_qwen')):
            # lanzar: sin compilar no; ya instalado (Apple Silicon) no; si no, aparte y sin ventana
            with parches((MV, 'instalando', lambda: None), (MV, 'SOPORTADO', True), (MV, 'instalado', lambda: True)):
                esperar(IM.lanzar_motor_de_fondo() == 'ya', 'con el motor instalado lo vuelve a bajar')
            with parches((MV, 'instalando', lambda: (0.3, 'x'))):
                esperar(IM.lanzar_motor_de_fondo() == 'lanzado' and not lanzados, 'con otro bajándolo lanza un segundo')
            with parches((MV, 'instalando', lambda: None), (MV, 'SOPORTADO', False), (subprocess, 'Popen', lambda orden, **k: lanzados.append((orden, k)))):
                esperar(not hasattr(sys, 'frozen'), 'el banco corre compilado')
                try:
                    IM.lanzar_motor_de_fondo()
                    esperar(False, 'sin compilar lanzó el motor')
                except RuntimeError:
                    pass
                sys.frozen = True
                try:
                    esperar(IM.lanzar_motor_de_fondo() == 'lanzado', 'no lo lanzó')
                finally:
                    del sys.frozen
            orden, k = lanzados[0]
            esperar(orden[1:3] == ['--tarea', 'motor_fondo'] and k.get('start_new_session') and k['env'].get('QT_QPA_PLATFORM') == 'offscreen'
                    and 'CINECAPTIONS_AVANCE' not in k['env'], f'lanzado mal: {orden} {sorted(k)}')
            # la instalación del motor Qwen3: sin sitio, con fallo y bien (la marca la lee vigilancia._motor_ia_en_mac)
            est = IM._Recoge()
            marca = casa / 'motor_qwen' / 'instalacion_auto.json'
            base = ((MV, 'SOPORTADO', True), (MV, 'asegurar_listo', lambda: None), (MV, 'instalando', lambda: None))
            with parches(*base, (V, '_gb_libres', lambda c: 3.0)):
                esperar(IM._instalar_qwen(est).startswith('sin sitio') and 'disco' in (archivos_seguros.leer_json(marca, {}) or {}).get('motivo', ''),
                        'sin sitio no deja la marca')

            def falla(**k):
                raise RuntimeError('sin red')
            with parches(*base, (V, '_gb_libres', lambda c: 80.0), (MV, 'instalar', falla)):
                esperar(IM._instalar_qwen(est).startswith('falló') and 'sin red' in archivos_seguros.leer_json(marca, {}).get('motivo', ''), 'el fallo no deja la marca')
            with parches(*base, (V, '_gb_libres', lambda c: 80.0), (MV, 'instalar', lambda **k: '1.7B'),
                         (MV, 'info_instalado', lambda: {'modelo_texto': 'gemma4'})):
                esperar(IM._instalar_qwen(est).startswith('Qwen3-ASR 1.7B') and archivos_seguros.leer_json(marca, {}).get('listo'), 'bien y sin la marca de listo')
            with parches((MV, 'SOPORTADO', False)):
                esperar(IM._instalar_qwen(est) == 'no_aplica', 'en una Intel intenta el motor Qwen3')
            # una sola instalación entre procesos (solo donde hay flock: la Mac)
            if os.name == 'posix':
                listo = casa / 'tomado'
                codigo = (f'import sys, time, pathlib\nsys.path.insert(0, {CODIGO!r})\nimport motor_voz as MV\n'
                          f'MV.carpeta = lambda: pathlib.Path({str(casa / "motor_qwen")!r})\nassert MV._tomar_candado_procesos()\n'
                          'MV._CANDADO["t"] = 0\nMV._guardar_avance(0.42, "Bajando la voz")\n'
                          f'pathlib.Path({str(listo)!r}).write_text("1")\ntime.sleep(6)\n')
                hijo = subprocess.Popen([sys.executable, '-c', codigo])
                try:
                    for _ in range(100):
                        if listo.exists():
                            break
                        time.sleep(0.1)
                    esperar(MV.instalando() == (0.42, 'Bajando la voz'), f'no ve la instalación del otro proceso: {MV.instalando()}')
                    try:
                        MV.instalar()
                        esperar(False, 'empezó una segunda instalación')
                    except RuntimeError:
                        pass
                finally:
                    hijo.wait(timeout=20)
                esperar(MV.instalando() is None, 'el candado sigue tomado al acabar el otro proceso')
            else:
                esperar(MV._tomar_candado_procesos() is True and MV.instalando() is None, 'Windows: el candado entre procesos estorba')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def mac_instalador_como_cineslide():
    """v5.92 (el usuario: «necesito que funcione el instalador como el de CineSlide»): «Instalar CineCaptions.app» (ventana nativa en Swift)
    copia la app oculta del disco y le pide el resto en UNA pasada (`--tarea pasos_mac`): pasos 3-7 con su texto en el idioma de la Mac,
    lo que falla queda de aviso y sigue; el Dock queda con UNA CineCaptions (la de otras rutas se quita); la actualización encuentra la app
    oculta; los scripts de bash y Swift sin CRLF."""
    import plistlib
    import shutil
    import actualizaciones as A
    import actualizar_fondo as F
    import instalador_scripts as INS
    import instalar_mac as IM
    import tareas_instalador as TI
    esperar('pasos_mac' in TI.TAREAS, 'falta la tarea pasos_mac')
    for nombre in ('instalador/instalar.sh', 'instalador/instalador_mac.swift', 'Construir_Instalador_Mac.sh'):
        esperar(b'\r' not in open(os.path.join(RAIZ, '7_mac', *nombre.split('/')), 'rb').read(), f'{nombre} tiene CRLF')
    sh = open(os.path.join(RAIZ, '7_mac', 'instalador', 'instalar.sh'), encoding='utf-8').read()
    esperar('--tarea pasos_mac' in sh and 'mv "$NUEVO" "$APP"' in sh and 'xattr -dr com.apple.quarantine "$APP"' in sh
            and 'avance FIN' in sh and 'sudo' not in sh and 'osascript' not in sh, 'instalar.sh no hace los pasos sin contraseña')
    # v5.92 (revisión independiente): solo herramientas de macOS (`lipo` es de las Command Line Tools: en una Mac sin ellas saltaba «¿instalar
    # las herramientas?»), versiones sin la caché de cfprefsd, las tarjetas del aviso cerradas antes de abrir y FIN con la ruta instalada
    codigo_sh = '\n'.join(l for l in sh.splitlines() if not l.lstrip().startswith('#'))
    for herramienta in ('lipo', 'otool', 'codesign', 'xcrun', 'python3', 'defaults read'):
        esperar(herramienta not in codigo_sh, f'instalar.sh usa {herramienta} (no está en todas las Mac o tiene caché)')
    esperar('file -b "$ORIGEN/Contents/MacOS/CineCaptions"' in sh and 'pkill -f -- "--tarea aviso_mac"' in sh and 'avance FIN "$VERSION\t$APP"' in sh
            and 'PROPIA="$HOME/Applications/CineCaptions.app"' in sh and "trap '" in sh, 'instalar.sh sin los arreglos de la revisión')
    sw = open(os.path.join(RAIZ, '7_mac', 'instalador', 'instalador_mac.swift'), encoding='utf-8').read()
    esperar('av.appFinal ?? appInstalada()' in sw and 'cerrarTarjetasDelAviso()' in sw and 'where v.hasPrefix("CineCaptions")' in sw
            and '.terminateCancel' not in sw, 'la ventana sin los arreglos de la revisión')
    cons = open(os.path.join(RAIZ, '7_mac', 'Construir_Instalador_Mac.sh'), encoding='utf-8').read()
    esperar('for A in arm64 x86_64' in cons and 'lipo -create' in cons, 'el instalador no se compila universal')
    # la app oculta del disco nuevo (y la del de la 5.91)
    raiz = pathlib.Path(tempfile.mkdtemp(prefix='cc_disco92_'))
    try:
        for disco, nombre in (('nuevo', '.CineCaptions.app'), ('v591', 'CineCaptions.app')):
            (raiz / disco / nombre / 'Contents' / 'MacOS').mkdir(parents=True)
            (raiz / disco / nombre / 'Contents' / 'MacOS' / 'CineCaptions').write_text('x')
        (raiz / 'vacio').mkdir()
        esperar(A.app_en_montajes([str(raiz / 'vacio'), str(raiz / 'nuevo')]) == raiz / 'nuevo' / '.CineCaptions.app', 'no encuentra la app oculta')
        esperar(A.app_en_montajes([str(raiz / 'v591')]) == raiz / 'v591' / 'CineCaptions.app', 'ya no encuentra la de la 5.91')
        esperar(A.app_en_montajes([str(raiz / 'vacio')]) is None, 'encuentra una app donde no hay')
    finally:
        shutil.rmtree(raiz, ignore_errors=True)
    # el Dock: una sola CineCaptions, la de /Applications; las demás apps se quedan
    dock = {'persistent-apps': [
        {'tile-data': {'file-data': {'_CFURLString': 'file:///Applications/Safari.app/'}}},
        {'tile-data': {'file-data': {'_CFURLString': 'file:///Users/ana/Applications/CineCaptions.app/'}}}]}
    ordenes = []

    def run(orden, **k):
        ordenes.append(list(orden))
        if orden[:2] == ['/usr/bin/defaults', 'export']:
            return types.SimpleNamespace(returncode=0, stdout=plistlib.dumps(dock), stderr=b'')
        if orden[:2] == ['/usr/bin/defaults', 'import']:
            dock.clear()
            dock.update(plistlib.loads(k['input']))
        return types.SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
    with parches((IM.subprocess, 'run', run)):
        r1 = IM.fijar_en_dock('/Applications/CineCaptions.app')
        rutas = [IM._ruta_tile(t) for t in dock['persistent-apps']]
        esperar(r1 == 'fijada' and rutas == ['/Applications/Safari.app', '/Applications/CineCaptions.app']
                and ['/usr/bin/killall', 'Dock'] in ordenes, f'Dock: {r1} {rutas}')
        ordenes.clear()
        esperar(IM.fijar_en_dock('/Applications/CineCaptions.app') == 'ya_estaba' and not any(o[:2] == ['/usr/bin/defaults', 'import'] for o in ordenes),
                'la segunda vez la vuelve a poner')
    # los pasos 3-7: el avance en el archivo de la ventana, en el idioma de la Mac; un fallo queda de aviso y sigue
    avance = pathlib.Path(tempfile.mkdtemp(prefix='cc_avance_')) / 'avance.txt'
    try:
        def fuentes(est):
            raise OSError('sin permiso')
        for idioma, esperado in (('es', ['PASO\t3/7', 'OK\t14 scripts en el menú de Resolve', 'PASO\t4/7', 'AVISO\tCineCaptions las ofrece al abrirse',
                                          'PASO\t5/7', 'OK\tCada hora, sin contraseña', 'PASO\t6/7', 'OK\tFijada en el Dock',
                                          'PASO\t7/7', 'OK\tBajando en segundo plano']),
                                 ('en', ['PASO\t3/7', 'OK\t14 scripts in the Resolve menu', 'PASO\t4/7', 'AVISO\tCineCaptions offers them when it opens',
                                         'PASO\t5/7', 'OK\tEvery hour, no password', 'PASO\t6/7', 'OK\tPinned to the Dock',
                                         'PASO\t7/7', 'OK\tDownloading in the background'])):
            avance.write_text('', encoding='utf-8')
            est = IM._Recoge()
            with parches((TI, '_tarea_scripts', lambda e: e.ok('14 scripts listos')), (TI, '_tarea_fuentes', fuentes),
                         (INS, 'resolve_esta_instalado', lambda: True), (INS, '_nuestros_scripts', lambda: list(range(14))),
                         (F, 'asegurar_programada', lambda exe=None: 'creada'), (F, 'app_instalada', lambda: pathlib.Path('/Applications/CineCaptions.app')),
                         (IM, 'fijar_en_dock', lambda app, reiniciar=True: 'fijada'), (IM, 'lanzar_motor_de_fondo', lambda: 'lanzado')):
                os.environ['CINECAPTIONS_AVANCE'] = str(avance)
                try:
                    IM.pasos(est, idioma)
                finally:
                    os.environ.pop('CINECAPTIONS_AVANCE', None)
            lineas = avance.read_text(encoding='utf-8').splitlines()
            esperar(lineas == esperado and est.final == 0, f'{idioma}: {lineas} {est.texto}')
    finally:
        shutil.rmtree(avance.parent, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def mac_reemplaza_la_app_sin_dejarla_a_medias():
    """v5.91: la actualización con un disco nuevo copia la app junto a la instalada (ditto) y las cambia de nombre: nunca queda una app a
    medias; si la copia falla, la instalada sigue como estaba. El servicio del usuario reemplaza la que el usuario arrastró; con un disco de
    antes (solo .pkg) el del usuario no puede (haría falta la contraseña) y el de root usa installer."""
    import shutil
    import actualizaciones as A
    import actualizar_fondo as F
    raiz = pathlib.Path(tempfile.mkdtemp(prefix='cc_reemplazo_'))
    vieja, disco = raiz / 'Applications' / 'CineCaptions.app', raiz / 'disco' / 'CineCaptions.app'
    for app, texto in ((vieja, 'vieja'), (disco, 'nueva')):
        (app / 'Contents' / 'MacOS').mkdir(parents=True)
        (app / 'Contents' / 'MacOS' / 'CineCaptions').write_text(texto)
    llamadas = []

    def run(orden, **k):
        llamadas.append(orden[0])
        if orden[0] == '/usr/bin/ditto':
            if 'romper' in hecho:
                return types.SimpleNamespace(returncode=1, stderr='No space left on device', stdout='')
            shutil.copytree(orden[1], orden[2])
        return types.SimpleNamespace(returncode=0, stderr='', stdout='')
    hecho = set()
    try:
        with parches((F, 'es_root', lambda: False), (F, 'app_instalada', lambda: vieja), (F.subprocess, 'run', run)):
            F._reemplazar_app(disco)
            esperar((vieja / 'Contents' / 'MacOS' / 'CineCaptions').read_text() == 'nueva' and sorted(p.name for p in vieja.parent.iterdir()) == ['CineCaptions.app'],
                    f'no quedó la nueva sola: {sorted(p.name for p in vieja.parent.iterdir())}')
            esperar('/usr/sbin/chown' not in llamadas, 'el servicio del usuario intentó cambiar el dueño a root')
            hecho.add('romper')
            (disco / 'Contents' / 'MacOS' / 'CineCaptions').write_text('otra')
            try:
                F._reemplazar_app(disco)
                esperar(False, 'una copia rota no lanzó')
            except RuntimeError:
                pass
            esperar((vieja / 'Contents' / 'MacOS' / 'CineCaptions').read_text() == 'nueva' and sorted(p.name for p in vieja.parent.iterdir()) == ['CineCaptions.app'],
                    'con la copia rota la instalada no se quedó como estaba')
        instaladas = []
        with parches((A, 'montar_dmg', lambda dmg: ['/Volumes/x']), (A, 'desmontar', lambda m: None), (A, 'app_en_montajes', lambda m: None),
                     (F, 'es_root', lambda: False)):
            try:
                F._instalar_mac('/tmp/viejo.dmg')
                esperar(False, 'el servicio del usuario «instaló» un disco con .pkg')
            except RuntimeError as e:
                esperar('contraseña' in str(e), str(e))
        with parches((A, 'montar_dmg', lambda dmg: ['/Volumes/x']), (A, 'desmontar', lambda m: None),
                     (A, 'app_en_montajes', lambda m: pathlib.Path('/Volumes/x/CineCaptions.app')), (F, 'es_root', lambda: False),
                     (F, '_reemplazar_app', lambda o: instaladas.append(str(o)))):
            esperar(F._instalar_mac('/tmp/nuevo.dmg') is True and instaladas == [str(pathlib.Path('/Volumes/x/CineCaptions.app'))], f'{instaladas}')
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def mac_servicio_del_usuario_sin_contrasena():
    """v5.91: el programa crea al abrirse el servicio DEL USUARIO (LaunchAgent: al iniciar sesión, cada hora y con un pedido) que apunta a la
    app que el usuario arrastró, y que se quita solo si la app ya no está. No lo crea si la Mac tiene el de root de antes ni si la app corre
    desde el disco o sin moverla («trasladada» por macOS); «Actualizar» y cerrar le dejan el pedido en su carpeta."""
    import plistlib
    import actualizar_fondo as F
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_agente_'))
    app = pathlib.Path('/Applications/CineCaptions.app')
    ordenes = []
    cargado = {'v': False}

    def run(orden, **k):
        ordenes.append(list(orden))
        if orden[:2] == ['/bin/launchctl', 'print']:
            return types.SimpleNamespace(returncode=0 if cargado['v'] else 113, stdout='', stderr='')
        if orden[:2] == ['/bin/launchctl', 'bootstrap']:
            cargado['v'] = True
        return types.SimpleNamespace(returncode=0, stdout='', stderr='')
    exe = str(app / 'Contents' / 'MacOS' / 'CineCaptions')
    getuid_antes = getattr(os, 'getuid', None)
    os.getuid = lambda: 501                                                         # (en Windows no existe)
    try:
        with parches((sys, 'platform', 'darwin'), (pathlib.Path, 'home', classmethod(lambda c: casa)),
                     (F, 'servicio_root_mac', lambda: False), (F, 'app_instalada', lambda: app), (F.subprocess, 'run', run)):
            r1 = F.asegurar_programada(exe)
            r2 = F.asegurar_programada(exe)
            plist = plistlib.loads(F.plist_usuario().read_bytes())
            esperar((r1, r2) == ('creada', 'al_dia') and plist['ProgramArguments'][3] == str(app / 'Contents' / 'MacOS' / 'CineCaptions')
                    and plist['QueueDirectories'] == [str(F.pedidos_usuario())] and plist['StartInterval'] == 3600 and plist['RunAtLoad'] is True
                    and 'bootout' in plist['ProgramArguments'][2] and F.servicio_mac() == 'usuario', f'{(r1, r2)} {plist}')
            esperar(F.pedir_al_servicio(reabrir=True, dmg='/tmp/x.dmg') and len(list(F.pedidos_usuario().glob('pedido_*.json'))) == 1,
                    'el pedido no quedó en la carpeta del usuario')
            with parches((F, 'servicio_root_mac', lambda: True)):
                esperar(F.asegurar_programada(exe) == 'al_dia' and F.carpeta_pedidos() == F.PEDIDOS_MAC, 'con el servicio de root no manda él')
            with parches((F, 'app_instalada', lambda: pathlib.Path('/Volumes/CineCaptions 5.91/CineCaptions.app'))):
                esperar(F.asegurar_programada(exe) == 'no_aplica' and F.app_de_paso(), 'abierta desde el disco y crea el servicio')
            esperar(F.app_de_paso('/private/var/folders/x/T/AppTranslocation/ABC/d/CineCaptions.app'), 'no reconoce la app trasladada')
    finally:
        if getuid_antes is None:
            del os.getuid
        else:
            os.getuid = getuid_antes
        import shutil
        shutil.rmtree(casa, ignore_errors=True)
    vig = open(os.path.join(CODIGO, 'vigilancia.py'), encoding='utf-8').read()
    esperar("(sys.platform.startswith('win') or sys.platform == 'darwin') and getattr(sys, 'frozen', False)" in vig,
            'el programa no crea el servicio al abrirse en la Mac')


@caso('Actualizaciones con el programa cerrado')
def actualizar_no_deja_la_pantalla_vacia():
    """v5.91 (el usuario: «tardó bastante para que se empezara a instalar… que muestre rápido el proceso, todo inmediato»). Windows: la
    ventana de «Actualizar» ya no se cierra a los 1,5 s; espera a VER la ventana del instalador (Windows lo revisa antes de abrirlo) y como
    mucho 2 min. Mac con el disco nuevo y la app del usuario: se reemplaza a sí misma con la ventana de progreso a la vista y se vuelve a
    abrir al cerrarse (sin esperar al servicio); con la app de root o abierta desde el disco no lo intenta."""
    import actualizaciones as A
    import actualizar_fondo as F
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    esperar('actualizaciones.ventana_del_instalador_visible()' in fuente and 'limite = time.time() + 120' in fuente,
            'la ventana de «Actualizar» no espera a la del instalador')
    with parches((A, '_INSTALADOR', {'pid': None})):
        esperar(A.ventana_del_instalador_visible() is True, 'sin instalador lanzado se queda esperando')
    if sys.platform.startswith('win'):
        p = subprocess.Popen([getattr(sys, '_base_executable', sys.executable), '-c', 'import time; time.sleep(20)'], creationflags=0x08000000)
        try:
            with parches((A, '_INSTALADOR', {'pid': p.pid})):
                esperar(A.ventana_del_instalador_visible() is False, 'un proceso sin ventana cuenta como instalador a la vista')
                p.kill()
                p.wait(10)
                esperar(A.ventana_del_instalador_visible() is True, 'con el instalador ya cerrado se queda esperando')
        finally:
            if p.poll() is None:
                p.kill()
    raiz = pathlib.Path(tempfile.mkdtemp(prefix='cc_aqui_'))
    app = raiz / 'Applications' / 'CineCaptions.app'
    app.mkdir(parents=True)
    lanzados, reemplazos = [], []
    try:
        base = ((sys, 'platform', 'darwin'), (F, 'app_instalada', lambda: app), (A, 'montar_dmg', lambda d: ['/Volumes/x']),
                (A, 'desmontar', lambda m: None), (A.subprocess, 'Popen', lambda *a, **k: lanzados.append(a[0])))
        frozen_antes = getattr(sys, 'frozen', None)
        sys.frozen = True
        try:
            with parches(*base, (A, 'app_en_montajes', lambda m: pathlib.Path('/Volumes/x/CineCaptions.app')),
                         (F, '_reemplazar_app', lambda o, borrar_viejo=True: reemplazos.append(borrar_viejo) or app.with_name('CineCaptions.app.viejo'))):
                esperar(A.instalar_aqui_mac('/tmp/n.dmg') is True and reemplazos == [False] and lanzados
                        and lanzados[0][4:] == [str(os.getpid()), str(app.with_name('CineCaptions.app.viejo')), str(app)],
                        f'no se reemplazó a la vista: {reemplazos} {lanzados}')
            with parches(*base, (A, 'app_en_montajes', lambda m: None)):
                esperar(A.instalar_aqui_mac('/tmp/viejo.dmg') is None, 'con un disco de antes lo intentó aquí')
            with parches(*base, (F, 'app_instalada', lambda: pathlib.Path('/Volumes/CineCaptions 5.91/CineCaptions.app'))):
                esperar(A.instalar_aqui_mac('/tmp/n.dmg') is None, 'abierta desde el disco y lo intentó')
        finally:
            if frozen_antes is None:
                del sys.frozen
            else:
                sys.frozen = frozen_antes
    finally:
        import shutil
        shutil.rmtree(raiz, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def tarjeta_de_la_mac_se_ve_responde_y_se_cierra_sola():
    """v5.90: la tarjeta (aviso_mac) se pinta en sus cuatro momentos; su respuesta llega al servicio como pedido (la lee _tomar_pedidos);
    solo cuenta el resultado de ESTA instalación (un fallo viejo no la cierra); es una tarea del programa; el servicio la abre con
    `open -n` como el usuario y la tarjeta del aviso anterior se cierra al cambiar el id."""
    import actualizar_fondo as F
    import aviso_mac as AV
    import tareas_instalador
    from PySide6.QtCore import QTimer
    esperar('aviso_mac' in tareas_instalador.TAREAS, 'falta la tarea aviso_mac')
    esperar(AV.resultado({'instalada': '9.99'}, '9.99', 100) == 'hecha' and AV.resultado({'version': '9.99', 'fallo_ts': 200}, '9.99', 100) == 'fallo'
            and AV.resultado({'version': '9.99', 'fallo_ts': 50}, '9.99', 100) is None and AV.resultado({'instalada': '9.98'}, '9.99', 0) is None,
            'resultado() mal')
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_aviso_'))
    pedidos = carpeta / 'pedidos'
    pedidos.mkdir()
    try:
        with parches((F, 'PEDIDOS_MAC', pedidos), (sys, 'platform', 'darwin'), (F, 'es_root', lambda: False)):
            esperar(AV.responder('luego', 'abc'), 'responder() no dejó la respuesta')
            leidos = F._tomar_pedidos(pedidos)
        esperar(len(leidos) == 1 and leidos[0].get('accion') == 'luego' and leidos[0].get('id') == 'abc', f'respuesta mal leída: {leidos}')
        _qapp()
        tamanos = {}
        for modo in ('bajando', 'preguntar', 'instalando', 'hecha', 'fallo'):
            ruta = carpeta / f'aviso_{modo}.json'
            ruta.write_text(json.dumps({'id': 'x', 'modo': modo, 'version': '9.99', 'vieja': '9.98', 'notas': 'Uno. Dos más largo que el primero. Tres.',
                                        'url': 'https://x', 'espera_s': 120, 'motivo': 'Se cortó la descarga (revisa internet).',
                                        'avance': 0.35}), encoding='utf-8')

            def mirar(modo=modo, ruta=ruta):
                from PySide6.QtWidgets import QApplication
                for w in QApplication.topLevelWidgets():
                    if w.isVisible() and type(w).__name__ == 'Tarjeta':
                        w.grab()
                        tamanos[modo] = (w.width(), w.height())
                        if modo == 'instalando':                         # el servicio abrió otra tarjeta: esta se cierra sola
                            ruta.write_text(json.dumps({'id': 'otra', 'modo': 'cerrada'}), encoding='utf-8')
                        else:
                            w.close()
            QTimer.singleShot(400, mirar)
            with parches((F, 'PEDIDOS_MAC', pedidos)):
                AV.mostrar(str(ruta))
        esperar(set(tamanos) == {'bajando', 'preguntar', 'instalando', 'hecha', 'fallo'} and all(w == AV.ANCHO and 120 < h < 400 for w, h in tamanos.values()),
                f'tarjetas: {tamanos}')
        # v5.92 (el usuario: «que la notifique incluso si está cerrado»): el aviso sale MIENTRAS baja (si va para largo), con su porcentaje;
        # una versión ya bajada (100 % de golpe) no la saca
        import archivos_seguros
        reloj = {'t': 1000.0}
        sacadas = []
        aviso = carpeta / 'aviso_bajando_servicio.json'
        archivos_seguros.escribir_json(aviso, {'id': 'idB', 'modo': 'bajando', 'version': '9.99'})
        reloj_falso = types.SimpleNamespace(time=lambda: reloj['t'], sleep=time.sleep, strftime=time.strftime)
        with parches((F, 'time', reloj_falso), (F, 'archivo_aviso', lambda: aviso),
                     (F, 'tarjeta_mac', lambda modo, r, vieja='', **k: sacadas.append((modo, k.get('avance'))) or 'idB')):
            pr = F._avisar_mientras_baja({'version': '9.99'}, '9.98')
            pr(10, 100)
            esperar(not sacadas, 'el aviso salió antes de saber si la descarga va para largo')
            reloj['t'] += 3
            pr(30, 100)
            reloj['t'] += 1.5
            pr(60, 100)
            ya = F._avisar_mientras_baja({'version': '9.99'}, '9.98')
            reloj['t'] += 5
            ya(100, 100)
        esperar(sacadas == [('bajando', 0.3)] and archivos_seguros.leer_json(aviso, {}).get('avance') == 0.6, f'aviso mientras baja: {sacadas} {archivos_seguros.leer_json(aviso, {})}')
    finally:
        import shutil
        shutil.rmtree(carpeta, ignore_errors=True)
    fuente = open(os.path.join(CODIGO, 'actualizar_fondo.py'), encoding='utf-8').read()
    esperar("'/usr/bin/open', '-n', '-a', str(app)" in fuente and "'--tarea', 'aviso_mac', '/dev/null'" in fuente and "'asuser'" in fuente,
            'el servicio no abre la tarjeta como el usuario')


@caso('Actualizaciones con el programa cerrado')
def el_motor_de_las_animaciones_no_deja_otro_icono_en_el_mac():
    """v6.15 (MEDIDO en un Mac de GitHub contando los iconos del Dock): el proceso de las animaciones ES CineCaptions; al presentarse al sistema
    como programa normal, macOS lo contaba como otra CineCaptions y dejaba su icono en «recientes» para siempre. Antes de presentarse pone en su
    ficha EN MEMORIA que no lleva icono; una ficha que no se deja escribir no se toca (tumbaría el proceso); fuera de la Mac no hace nada."""
    import ctypes

    import aviso_mac as AV
    import go_vivo_proceso as P
    pasos = []

    class Funcion:
        def __init__(self, nombre, devuelve=None):
            self.nombre, self.devuelve = nombre, devuelve

        def __call__(self, *a):
            pasos.append((self.nombre,) + a)
            return self.devuelve(*a) if callable(self.devuelve) else self.devuelve

    def biblioteca(clase):
        cf = types.SimpleNamespace(CFBundleGetMainBundle=Funcion('paquete', 11), CFBundleGetInfoDictionary=Funcion('ficha', 22),
                                   CFStringCreateWithCString=Funcion('texto', lambda a, t, c: t), CFDictionarySetValue=Funcion('poner'))
        objc = types.SimpleNamespace(object_getClassName=Funcion('clase', clase), objc_getClass=Funcion('NSApplication', 0), sel_registerName=Funcion('sel', 0))
        return lambda ruta: cf if 'CoreFoundation' in ruta else objc if 'libobjc' in ruta else types.SimpleNamespace()
    with parches((sys, 'platform', 'darwin'), (ctypes.cdll, 'LoadLibrary', biblioteca(b'__NSDictionaryM'))):
        esperar(AV._ficha_sin_icono() is True and [x for x in pasos if x[0] == 'poner'] == [('poner', 22, b'LSUIElement', b'1')], f'la ficha: {pasos}')
        pasos.clear()
        AV._sin_icono_en_el_dock()
        orden = [x[0] for x in pasos]
        esperar('poner' in orden and 'NSApplication' not in orden[:orden.index('poner')], f'se presenta antes de quitarse el icono: {orden}')
    pasos.clear()
    with parches((sys, 'platform', 'darwin'), (ctypes.cdll, 'LoadLibrary', biblioteca(b'__NSDictionaryI'))):
        esperar(AV._ficha_sin_icono() is False and not [x for x in pasos if x[0] == 'poner'], 'escribe en una ficha que no se deja')
    pasos.clear()
    with parches((sys, 'platform', 'win32')):
        esperar(AV._ficha_sin_icono() is False and AV._sin_icono_en_el_dock() is None and not pasos, 'toca algo fuera de la Mac')
    fuente = open(P.__file__, encoding='utf-8').read()
    fuente = fuente[fuente.index("avisar(a='hola'"):]
    esperar(-1 < fuente.find('aviso_mac._sin_icono_en_el_dock()') < fuente.find('import QGuiApplication') < fuente.find('QGuiApplication(_letras'),
            'el motor abre Qt antes de quitarse el icono')


@caso('Actualizaciones con el programa cerrado')
def programa_abierto_descarga_sola_e_instala_al_cerrar():
    """Con el programa abierto, la versión nueva se descarga sola y se instala SIN ventanas al cerrarlo (Windows: /silencioso /noabrir
    /sinmodelo; Mac: el servicio, sin contraseña). Sin descarga terminada, cerrar no instala nada."""
    import actualizaciones as A
    M = principal()
    lanzados = []
    ruta = pathlib.Path(tempfile.mkdtemp(prefix='cc_cerrar_')) / 'Instalar_CineCaptions_9.99.exe'
    ruta.write_bytes(b'x')
    try:
        falso = types.SimpleNamespace(_predescarga={'version': '9.99', 'ruta': str(ruta)}, _instalador_lanzado=False)
        with parches((A, 'instalar', lambda r, aviso_mac='', silencioso=False: lanzados.append((r, silencioso)) or True)):
            ok = M.SubtitleApp._instalar_al_cerrar(falso)
            falso2 = types.SimpleNamespace(_predescarga={'version': '9.99', 'ruta': None}, _instalador_lanzado=False)
            ok2 = M.SubtitleApp._instalar_al_cerrar(falso2)
        esperar(ok and lanzados == [(str(ruta), True)] and falso._instalador_lanzado and not ok2, f'{ok} {ok2} {lanzados}')
        con_silencio = []
        with parches((A.subprocess, 'Popen', lambda orden, **k: con_silencio.append(orden)), (sys, 'platform', 'win32')):
            A.instalar(str(ruta), silencioso=True)
        esperar(con_silencio and con_silencio[0][1:] == ['/silencioso', '/noabrir', '/sinmodelo'], f'Windows al cerrar: {con_silencio}')
    finally:
        import shutil
        shutil.rmtree(ruta.parent, ignore_errors=True)


@caso('Mac: estilos y motores')
def instalar_a_mano_con_la_vieja_abierta_la_cierra_y_abre_la_nueva():
    """Quien actualiza desde la 5.86 (o instala el .pkg a mano) tiene la versión VIEJA abierta mientras el .pkg reemplaza sus archivos: el
    postinstall la cierra con SIGTERM (y el programa, con SIGTERM, cierra la ventana como el botón: guarda) y al terminar abre la nueva."""
    texto = open(os.path.join(RAIZ, '7_mac', 'pkg', 'scripts', 'postinstall'), encoding='utf-8').read()
    esperar('\r' not in texto, 'postinstall con CRLF')
    esperar('pgrep -f "^$BIN\\$"' in texto and 'kill -TERM "$P"' in texto and 'pkill -9 -f "^$BIN\\$"' in texto,
            'el postinstall no cierra la versión vieja abierta (solo la ventana: la orden exacta)')
    esperar('ESTABA_ABIERTO" = 1 ]' in texto and '/usr/bin/open "$APP"' in texto, 'el postinstall no vuelve a abrir la versión nueva')
    M = principal()
    capturado, hechos = {}, []
    import signal as S
    ventana = types.SimpleNamespace(close=lambda: hechos.append('close'))
    app = types.SimpleNamespace(quit=lambda: hechos.append('quit'))
    with parches((sys, 'platform', 'darwin'), (S, 'signal', lambda s, f: capturado.update({s: f})),
                 (M.ui.QTimer, 'singleShot', staticmethod(lambda ms, f: f())), (M.QApplication, 'instance', staticmethod(lambda: app))):
        M._cerrar_bien_al_terminar(ventana)
        manejador = capturado.get(getattr(S, 'SIGTERM', 15))
        esperar(manejador is not None, 'no hay manejador de SIGTERM en la Mac')
        manejador(15, None)
    esperar(hechos == ['close', 'quit'], f'SIGTERM no cierra la ventana como el botón: {hechos}')


@caso('Mac: estilos y motores')
def descargas_viejas_de_actualizacion_se_quitan():
    """El instalador de la última actualización (hasta 1,2 GB en la Mac: .dmg + .pkg) se quedaba en la carpeta temporal hasta la siguiente;
    al abrir se quita lo que tenga más de una hora (lo reciente puede ser una actualización en marcha)."""
    import actualizaciones as A
    raiz = pathlib.Path(tempfile.mkdtemp(prefix='cc_tmp_'))
    c = raiz / 'cinecaptions_actualizacion'
    c.mkdir()
    viejo, nuevo = c / 'CineCaptions_Mac_AppleSilicon_5.86.dmg', c / 'Instalar_CineCaptions_5.87.exe'
    viejo.write_bytes(b'x' * 1000)
    nuevo.write_bytes(b'y' * 10)
    os.utime(viejo, (time.time() - 7200, time.time() - 7200))
    try:
        with parches((A.tempfile, 'gettempdir', lambda: str(raiz))):
            quitados = A.limpiar_descargas_viejas()
        esperar(quitados == 1000 and not viejo.exists() and nuevo.exists(), f'quitados={quitados} viejo={viejo.exists()} nuevo={nuevo.exists()}')
    finally:
        import shutil
        shutil.rmtree(raiz, ignore_errors=True)


@caso('Mac: estilos y motores')
def tipografias_de_los_estilos_viajan_todas():
    """El usuario (5.87): «en Mac tiene problemas de faltan tipografías». El Estilo 2 usaba Poppins ExtraBold y Light y no venían en fonts/:
    en una Mac sin Poppins la tarjeta decía «Faltan 2 tipografías» en rojo y no había botón que lo arreglara."""
    import plantillas
    import fuentes_sistema as F
    incluidas = F._indice_incluidas()
    sin_archivo = sorted({f'{p.nombre}: {fam} {est}' for p in plantillas.packs_incorporados() if p.nombre in plantillas.FABRICA
                          for fam, est in p.fuentes() if F._buscar(incluidas, fam, est, exacto=True) is None})
    esperar(not sin_archivo, f'letras de los estilos que no vienen en fonts/: {sin_archivo}')
    lic = open(os.path.join(RAIZ, '2_recursos', 'fonts', 'LICENCIAS.txt'), encoding='utf-8').read()
    faltan_lic = sorted({F._buscar(incluidas, fam, est, exacto=True).name for p in plantillas.packs_incorporados()
                         if p.nombre in plantillas.FABRICA for fam, est in p.fuentes()} - {n for n in lic.split() if '.' in n})
    esperar(not faltan_lic, f'letras de los estilos sin su licencia en LICENCIAS.txt: {faltan_lic}')


@caso('Mac: estilos y motores')
def tipografias_que_faltan_se_instalan_al_abrir():
    """Si la tarea «fuentes» del instalador no corrió (o el usuario borró alguna), al abrir el programa se instalan solas las que traemos y
    faltan en el sistema, sin preguntar ni administrador; lo que no se pudo queda en el Registro."""
    import vigilancia as V
    import instalar_fuentes as I
    pedidas = []
    r = _RegistroEspia()
    with parches((I, 'faltantes', lambda pares: ([(('Poppins', 'Light'), pathlib.Path('Poppins-Light.ttf')),
                                                   (('Poppins', 'ExtraBold'), pathlib.Path('Poppins-ExtraBold.ttf'))], [('Rara', 'Regular')])),
                 (I, 'instalar', lambda rutas, progreso=None: (pedidas.extend(rutas) or [pathlib.Path('a'), pathlib.Path('b')],
                                                               [('X.ttf', 'sin permiso')]))):
        V._tipografias_al_dia(r)
    esperar(sorted(p.name for p in pedidas) == ['Poppins-ExtraBold.ttf', 'Poppins-Light.ttf'], f'no instala las que faltan: {pedidas}')
    esperar(any(n == 'info' and 'instalé 2' in m for n, m in r.lineas), f'no lo dice en el Registro: {r.lineas}')
    esperar(any(n == 'aviso' and 'X.ttf' in m for n, m in r.lineas), f'el fallo no queda en el Registro: {r.lineas}')
    r2, llamadas = _RegistroEspia(), []
    with parches((I, 'faltantes', lambda pares: ([], [])), (I, 'instalar', lambda *a, **k: llamadas.append(a) or ([], []))):
        V._tipografias_al_dia(r2)
    esperar(not llamadas and not r2.lineas, 'con todo instalado no debe tocar nada ni escribir en el Registro')


@caso('Mac: estilos y motores')
def deslizador_con_trackpad_pasa_una_tarjeta_por_gesto():
    """El usuario (5.87): «mejor el deslizador, con la Mac va muy rápido». Un deslizamiento del trackpad son ~30 eventos y luego la inercia;
    antes cada evento pasados 0,16 s movía una tarjeta (un gesto saltaba 5-8). Ahora: trackpad = una tarjeta por gesto, ratón = una por muesca."""
    _qapp()
    import estilos_slider as ES
    from PySide6.QtCore import QPoint, QPointF, Qt as Q
    from PySide6.QtGui import QWheelEvent
    reloj = [100.0]
    c = ES.CarruselPacks(alto=540, flexible=True)
    c.poner_cartas([ES.Carta(f'p{i}', f'Pack {i}') for i in range(9)], centrar='p0')

    def evento(px, ang, fase):
        return QWheelEvent(QPointF(10, 10), QPointF(10, 10), QPoint(*px), QPoint(*ang), Q.MouseButton.NoButton,
                           Q.KeyboardModifier.NoModifier, fase, False)

    def mandar(px, ang, fase, dt=0.012):
        reloj[0] += dt
        c.desplazar_con_rueda(evento(px, ang, fase))

    F = Q.ScrollPhase
    with parches((ES.time, 'perf_counter', lambda: reloj[0])):
        mandar((0, 0), (0, 0), F.ScrollBegin)                          # Mac: un deslizamiento largo hacia la izquierda + inercia
        for _ in range(30):
            mandar((-9, 0), (-18, 0), F.ScrollUpdate)
        mandar((0, 0), (0, 0), F.ScrollEnd)
        for _ in range(40):
            mandar((-6, 0), (-12, 0), F.ScrollMomentum, dt=0.016)
        esperar(c._obj == 1, f'un gesto del trackpad debe pasar UNA tarjeta, pasó a la {c._obj}')
        mandar((0, 0), (0, 0), F.ScrollBegin, dt=0.4)                  # otro gesto: otra tarjeta
        for _ in range(12):
            mandar((-8, 0), (-16, 0), F.ScrollUpdate)
        mandar((0, 0), (0, 0), F.ScrollEnd)
        esperar(c._obj == 2, f'el segundo gesto no pasó a la siguiente: {c._obj}')
        mandar((0, 0), (0, 0), F.ScrollBegin, dt=0.4)                  # un roce mínimo no mueve
        mandar((-5, 0), (-10, 0), F.ScrollUpdate)
        mandar((0, 0), (0, 0), F.ScrollEnd)
        esperar(c._obj == 2, f'un roce del trackpad no debe mover: {c._obj}')
        for _ in range(25):                                            # touchpad de Windows: pasos chicos sin fase ni píxeles
            mandar((0, 0), (0, 15), F.NoScrollPhase)
        esperar(c._obj == 1, f'el touchpad sin fase debe pasar una (hacia atrás): {c._obj}')
        for i in range(3):                                             # rueda de ratón: una por muesca
            mandar((0, 0), (0, -120), F.NoScrollPhase, dt=0.3)
        esperar(c._obj == 4, f'la rueda del ratón debe pasar una por muesca: {c._obj}')
    c.deleteLater()


@caso('Código')
def rutas_e_imports_con_las_mayusculas_exactas():
    """v5.88 (el usuario: «diferentes modelos de Mac y varios entornos»): en una Mac con el disco «APFS (sensible a mayúsculas)» —lo usan
    muchos editores— `base_recursos() / 'Fonts'` no encuentra `fonts/` e `import Plantillas` no carga plantillas.py; en Windows y en la Mac
    normal funciona y nadie lo ve. Se revisan las rutas que cuelgan de los recursos y los imports del propio código."""
    import ast
    recursos = pathlib.Path(RAIZ) / '2_recursos'
    exactos, por_minus = set(), {}
    for p in recursos.rglob('*'):
        if '__pycache__' in p.parts or 'node_modules' in p.parts:
            continue
        rel = p.relative_to(recursos).as_posix()
        exactos.add(rel)
        por_minus.setdefault(rel.lower(), rel)
    modulos = {p.stem for p in pathlib.Path(CODIGO).glob('*.py')} | {p.name for p in pathlib.Path(CODIGO).iterdir() if p.is_dir()}
    modulos_min = {m.lower(): m for m in modulos}
    raices = ('base_recursos', 'BASE_RECURSOS', 'RECURSOS', '_carpeta', 'carpeta_recursos', 'recursos')

    def cadena(nodo):
        partes = []
        while isinstance(nodo, ast.BinOp) and isinstance(nodo.op, ast.Div):
            partes.append(nodo.right)
            nodo = nodo.left
        partes.reverse()
        return nodo, partes

    malos = []
    for py in sorted(pathlib.Path(CODIGO).glob('*.py')):
        try:
            arbol = ast.parse(py.read_text(encoding='utf-8'))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for nodo in ast.walk(arbol):
            if isinstance(nodo, (ast.Import, ast.ImportFrom)):
                nombres = [a.name for a in nodo.names] if isinstance(nodo, ast.Import) else ([nodo.module] if nodo.module and not nodo.level else [])
                for n in nombres:
                    raiz_mod = n.split('.')[0]
                    if raiz_mod not in modulos and raiz_mod.lower() in modulos_min:
                        malos.append(f'{py.name}:{nodo.lineno} import {raiz_mod} (el archivo es {modulos_min[raiz_mod.lower()]})')
            elif isinstance(nodo, ast.BinOp) and isinstance(nodo.op, ast.Div):
                base, partes = cadena(nodo)
                fuente = ast.unparse(base)
                if not any(r in fuente for r in raices) or not partes or not all(isinstance(x, ast.Constant) and isinstance(x.value, str) for x in partes):
                    continue
                rel = '/'.join(x.value.replace('\\', '/').strip('/') for x in partes)
                if rel.lower() in por_minus and rel not in exactos:
                    malos.append(f'{py.name}:{nodo.lineno} «{rel}» (en disco: «{por_minus[rel.lower()]}»)')
    esperar(not malos, 'mayúsculas distintas del disco: ' + ' · '.join(sorted(set(malos))[:12]))


@caso('Datos del usuario')
def video_de_nombre_largo_en_carpeta_profunda_sin_rutas_largas():
    """v5.88: Windows solo deja pasar de 260 caracteres con LongPathsEnabled (viene apagado; en el equipo del autor está encendido y nunca
    se veía). El MP4 de «Video sin editores», la capa y el proyecto de Premiere van JUNTO al video: con un nombre largo (los de Klickpin
    pasan de 150 letras) en una carpeta profunda, escribirlos fallaba. Ahora el nombre se recorta con «…» y, si ni así cabe, va a Videos."""
    import archivos_seguros as AS
    import render_sin_resolve as RSR
    import premiere
    # (absoluta en cada sistema: en la Mac «C:/…» es relativa y .resolve() le pegaba la carpeta de trabajo delante)
    raiz = 'C:/Users/José Núñez' if sys.platform.startswith('win') else '/Users/José Núñez'
    carpeta = pathlib.Path(raiz + '/OneDrive - Empresa/Clientes 2026/Boda Ana y Luis/Material del dron/Exportados finales')
    video = carpeta / (('From Klickpin.com-Video de la boda en la hacienda con los novios bailando ' * 3).strip() + '.mp4')
    sin = (lambda: False)
    with parches((AS, 'rutas_largas_permitidas', sin), (RSR, 'rutas_largas_permitidas', sin)):
        for ruta in (RSR.ruta_de_salida(video), RSR.ruta_de_capa(video), pathlib.Path(premiere._proyecto_junto_al_video(video))):
            esperar(len(str(ruta)) + AS.MARGEN_TEMPORAL <= AS.TOPE_RUTA_WIN, f'{len(str(ruta))} letras: {ruta.name}')
            esperar(ruta.parent == carpeta.resolve() or ruta.parent == carpeta, f'no queda junto al video: {ruta.parent}')
            esperar('…' in ruta.name and ruta.name.startswith('From Klickpin.com-Video'), f'nombre recortado raro: {ruta.name}')
        hondo = pathlib.Path('C:/' + '/'.join(['carpeta de proyectos muy larga'] * 8)) / 'v.mp4'
        esperar(not RSR._carpeta_escribible(RSR.ruta_de_salida(hondo)), 'una carpeta donde ni recortando cabe debe mandar el MP4 a Videos')
    corto = carpeta / 'boda.mp4'
    with parches((AS, 'rutas_largas_permitidas', sin), (RSR, 'rutas_largas_permitidas', sin)):
        esperar(RSR.ruta_de_salida(corto).name == 'boda (CineCaptions).mp4', 'un nombre que cabe no se toca')
    with parches((AS, 'rutas_largas_permitidas', lambda: True), (RSR, 'rutas_largas_permitidas', lambda: True)):
        esperar('…' not in RSR.ruta_de_salida(video).name, 'con rutas largas (o en Mac) el nombre va entero')
    # un nombre de más de ~190 letras: sus datos en DaVinciSubtitles tampoco caben → GO lo dice al empezar (antes fallaba a mitad)
    import queue
    import emojis
    M = principal()
    falso = types.SimpleNamespace(_un_clic=True, _cancelar_go=False, msg_queue=queue.Queue(), _go_caducado=lambda: False)
    largo = carpeta / ('Video ' * 45 + '.mp4')
    with parches((AS, 'rutas_largas_permitidas', sin), (M.licencia, 'vigente', lambda: True), (M, 'guardar_log_de_error', lambda *a: None),
                 (M.ui, 'prioridad_hilo', lambda *a: None), (emojis, 'precalentar_secuencias', lambda *a, **k: None)):
        M.SubtitleApp._run_pipeline(falso, largo, 'es', False, 42, 2)
    msgs = []
    while not falso.msg_queue.empty():
        msgs.append(falso.msg_queue.get())
    esperar(any(t == 'error' and 'demasiado largo' in str(m) for t, m in msgs), f'GO no avisa del nombre largo: {msgs[:3]}')


@caso('Equipo y GPU', solo_windows=True)
def instalador_dice_que_equipos_de_windows_no_sirven():
    """v5.88 (el usuario: «prueba diferentes modelos de Windows»): el instalador se ponía en Windows 7/8, en Windows de 32 bits y en Windows 10
    en ARM (solo emula x86) y luego el programa no abría sin decir por qué. Se compila `Programa.Compatibilidad` de Instalador.cs TAL CUAL
    (csc de .NET Framework) y se prueba con cada equipo."""
    import re as _re
    texto = open(os.path.join(RAIZ, '3_compilar', 'Instalador.cs'), encoding='utf-8').read()
    m = _re.search(r'// INICIO Compatibilidad[^\n]*\n(.*?)// FIN Compatibilidad', texto, _re.S)
    esperar(m is not None, 'Instalador.cs sin las marcas de Compatibilidad')
    esperar('Compatibilidad(BuildDeWindows(), Environment.Is64BitOperatingSystem, MaquinaNativa())' in texto,
            'el instalador ya no revisa el equipo antes de instalar')
    casos = [(7601, True, 0x8664, 'versión anterior'), (9600, True, 0x8664, 'versión anterior'), (19045, False, 0x014C, '32 bits'),
             (19045, True, 0xAA64, 'ARM'), (22631, True, 0xAA64, None), (19045, True, 0x8664, None), (26100, True, 0x8664, None),
             (0, True, 0, None)]
    llamadas = '\n'.join(f'        Console.WriteLine(Programa.Compatibilidad({b}, {str(x).lower()}, {n}) ?? "OK");' for b, x, n, _ in casos)
    # (salida en UTF-8: con la página de códigos de la consola, las tildes llegaban rotas según desde dónde se corriera el banco)
    prueba = ('using System;\nstatic class Programa\n{\n' + m.group(1) + '}\nstatic class P\n{\n    static void Main()\n    {\n'
              + '        Console.OutputEncoding = new System.Text.UTF8Encoding(false);\n' + llamadas +
              '\n    }\n}\n')
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='cc_cs_'))
    try:
        (tmp / 'p.cs').write_text(prueba, encoding='utf-8')
        csc = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Microsoft.NET', 'Framework64', 'v4.0.30319', 'csc.exe')
        r = subprocess.run([csc, '/nologo', '/codepage:65001', f'/out:{tmp / "p.exe"}', str(tmp / 'p.cs')], capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=120)
        esperar(r.returncode == 0, f'no compila: {r.stdout[-400:]}')
        sal = subprocess.run([str(tmp / 'p.exe')], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30).stdout.splitlines()
        for (b, x, n, debe), linea in zip(casos, sal):
            ok = (linea == 'OK') if debe is None else (debe in linea)
            esperar(ok, f'Windows {b} {"x64" if x else "x86"} máquina {n:#x}: «{linea}» (se esperaba {debe or "OK"})')
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


@caso('Actualizaciones con el programa cerrado')
def mac_cerrar_con_la_descarga_a_medias_la_encarga_al_servicio():
    """v5.88 (el usuario: «en Mac no está descargando la actualización»): al encontrar la 5.88 la app empieza a bajarla sola (745 MB); si
    se cerraba antes de acabar, _instalar_al_cerrar no hacía nada y la Mac esperaba hasta 4 h al servicio. Ahora se le encarga al cerrar
    (sin reabrir); en Windows sigue igual (la tarea programada)."""
    import actualizar_fondo as F
    M = principal()
    pedidos = []
    hilo = threading.Thread(target=lambda: time.sleep(0.5))
    hilo.start()
    for plataforma, debe in (('darwin', True), ('win32', False)):
        falso = types.SimpleNamespace(_predescarga={'version': '9.99', 'ruta': None, 'hilo': hilo}, _instalador_lanzado=False)
        pedidos.clear()
        with parches((sys, 'platform', plataforma), (F, 'pedir_al_servicio', lambda reabrir=True, dmg=None: pedidos.append((reabrir, dmg)) or True)):
            ok = M.SubtitleApp._instalar_al_cerrar(falso)
        esperar(bool(ok) == debe and (pedidos == [(False, None)]) == debe and falso._instalador_lanzado == debe,
                f'{plataforma}: ok={ok} pedidos={pedidos} lanzado={falso._instalador_lanzado}')
    falso = types.SimpleNamespace(_predescarga={'version': M.APP_VERSION, 'ruta': None}, _instalador_lanzado=False)
    pedidos.clear()
    with parches((sys, 'platform', 'darwin'), (F, 'pedir_al_servicio', lambda reabrir=True, dmg=None: pedidos.append((reabrir, dmg)) or True)):
        esperar(not M.SubtitleApp._instalar_al_cerrar(falso) and not pedidos, 'la misma versión que la instalada no se encarga')
    hilo.join()


@caso('Actualizaciones con el programa cerrado')
def ventana_de_actualizar_ensena_la_descarga_de_fondo():
    """v5.88: «Actualizar» con la descarga de fondo en marcha esperaba a que acabara con la ventana en 0 % y 0 MB (parecía parada: «en
    Mac no está descargando»). Ahora enseña su avance y Cancelar deja de esperar."""
    app = _qapp()
    import actualizaciones as A
    import actualizar_ui
    from PySide6.QtWidgets import QWidget
    M = principal()
    vistos = []
    real_poner = actualizar_ui.PanelActualizacion.poner_descarga

    def espia(self, h, t, *a, **k):
        vistos.append((h, t))
        return real_poner(self, h, t, *a, **k)
    pre = {'version': '9.99', 'ruta': None, 'hechos': 0, 'total': 1000}

    def bajando():
        for i in range(1, 11):
            pre['hechos'] = i * 100
            time.sleep(0.12)
    hilo = threading.Thread(target=bajando, daemon=True)
    pre['hilo'] = hilo
    ventana = QWidget()
    ventana._predescarga = pre
    ventana._descargando_actualizacion = False
    ventana._instalador_lanzado = False
    r = {'version': '9.99', 'archivo': {'url': 'https://x/CineCaptions_9.99.dmg', 'sha256': '0' * 64, 'tam': 1000}, 'notas': ''}
    with parches((actualizar_ui.PanelActualizacion, 'poner_descarga', espia),
                 (A, 'descargar', lambda *a, **k: (_ for _ in ()).throw(RuntimeError('prueba: sin red'))),
                 (M.messagebox, 'askyesno', lambda *a, **k: False), (M.registro, 'error', lambda *a, **k: None)):
        hilo.start()
        M.SubtitleApp._descargar_actualizacion(ventana, r)
        t0 = time.time()
        while time.time() - t0 < 4 and (hilo.is_alive() or getattr(ventana, '_descargando_actualizacion', False)):
            app.processEvents()
            time.sleep(0.03)
        for _ in range(20):
            app.processEvents()
            time.sleep(0.02)
    intermedios = sorted({h for h, _t in vistos if 0 < h < 1000})
    esperar(len(intermedios) >= 3, f'la ventana no enseñó el avance de la descarga de fondo: {sorted(set(vistos))[:12]}')
    ventana.deleteLater()


@caso('Mac: estilos y motores')
def intel_con_rosetta_en_chip_apple_se_actualiza_a_apple_silicon():
    """v5.88: quien instaló por error la versión Intel en una Mac con chip de Apple la abre con Rosetta: platform.machine() dice «x86_64» y
    cada actualización volvía a traer la Intel (más lenta, sin el motor de IA de Apple Silicon). Con Rosetta (sysctl.proc_translated = 1)
    le toca la de Apple Silicon; una Mac Intel de verdad sigue en Intel."""
    import platform as P
    import actualizaciones as A
    casos = [('x86_64', '1', 'mac_arm64'), ('x86_64', '0', 'mac_x86_64'), ('x86_64', None, 'mac_x86_64'), ('arm64', '0', 'mac_arm64')]
    for maquina, traducido, debe in casos:
        def run(orden, **k):
            if traducido is None:
                raise FileNotFoundError('sin sysctl')
            return types.SimpleNamespace(returncode=0, stdout=traducido + '\n', stderr='')
        with parches((sys, 'platform', 'darwin'), (P, 'machine', lambda m=maquina: m), (A, '_ROSETTA', {}),
                     (__import__('subprocess'), 'run', run)):
            sale = A.clave_plataforma()
        esperar(sale == debe, f'{maquina} con proc_translated={traducido}: {sale} (debía {debe})')


@caso('Mac: estilos y motores')
def mac_no_toca_escritorio_ni_descargas_por_su_cuenta():
    """v5.88: macOS pregunta «¿Permitir que CineCaptions acceda a los archivos de tu carpeta Escritorio / Descargas?» en cuanto una app
    MIRA algo dentro. La biblioteca de sonidos buscaba ~/Desktop/SFX (solo existe en el Windows del autor) en cada GO y la limpieza del
    arranque buscaba una carpeta vieja en Descargas: dos avisos de permisos que el cliente no entiende."""
    import sonido_skill as S
    M = principal()
    tocadas = []
    reales = {n: getattr(pathlib.Path, n) for n in ('is_dir', 'exists', 'iterdir', 'is_file', 'stat')}

    def espia(nombre):
        def f(self, *a, **k):
            tocadas.append(str(self))
            return reales[nombre](self, *a, **k)
        return f
    protegidas = [str(pathlib.Path.home() / n) for n in ('Desktop', 'Downloads', 'Descargas', 'Documents')]
    with parches((sys, 'platform', 'darwin'), *[(pathlib.Path, n, espia(n)) for n in reales]):
        S.biblioteca(prefs={})
        M.SubtitleApp._podar_renders_viejos(types.SimpleNamespace())
    malas = sorted({t for t in tocadas if any(t == p or t.startswith(p + os.sep) for p in protegidas)})
    esperar(not malas, f'en la Mac se tocan carpetas protegidas: {malas[:4]}')


@caso('Mac: estilos y motores')
def preferencias_sin_modo_no_dejan_sin_estilos():
    """Cliente de Mac (5.86): «sigue sin verse los estilos… solo dice no hay plantilla de básicos». Unas preferencias sin «modo» (o con el
    modo básico guardado) abrían en SUBTÍTULOS BÁSICOS: sin plantillas y con su selector oculto, la página Estilo no enseñaba ningún estilo."""
    M = principal()
    casos = [({}, 'dinamico'), ({'tema_ui': 'oscuro', 'motor_voz': 'qwen3'}, 'dinamico'), ({'modo': 'normal'}, 'dinamico'),
             ({'dinamico': False}, 'dinamico'), ({'modo': 'raro'}, 'dinamico'), ({'modo': 'dinamico'}, 'dinamico'),
             ({'modo': 'destacados'}, 'destacados'), (None, 'dinamico')]
    malos = [f'{p} → {M.modo_al_abrir(p)}' for p, debe in casos if M.modo_al_abrir(p) != debe]
    esperar(not malos, '; '.join(malos))
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    esperar('modo_al_abrir(p, self.MODOS.values())' in fuente, '_cargar_preferencias no usa modo_al_abrir')
    import plantillas
    plantillas.invalidar_packs()
    nombres = {p.nombre for p in plantillas.listar_packs()}
    esperar(all(n in nombres for n in plantillas.FABRICA), f'no cargan los estilos de fábrica: {sorted(set(plantillas.FABRICA) - nombres)}')


@caso('Mac: estilos y motores')
def recorte_de_persona_tambien_en_mac():
    """«Captions detrás de ti», la persona delante de la PRO, la cara del Kinetic y las posiciones PRO: hasta la 5.85 la Mac los apagaba
    (disponible() False y el motor dentro del programa rechazaba mate, caras y cuerpos)."""
    import edicion_pro_persona as P
    import motor_compat
    with parches((motor_compat, 'EN_PROCESO', True), (motor_compat, 'instalado', lambda: True)):
        esperar(P.disponible(), 'el recorte sigue apagado con el motor dentro del programa (Mac)')
        pedidos = []
        falso = types.SimpleNamespace(atender=lambda op, datos: pedidos.append(op) or {'ok': True}, _LOCK=threading.Lock(), _MODELOS={},
                                      _ACTIVOS=0, _ULTIMO_USO=0.0)
        with parches((motor_compat, '_worker', lambda: falso)):
            s = motor_compat._EnProceso()
            for op in ('mate', 'caras', 'cuerpos', 'descargar_modnet'):
                s.pedir(op, {})
    esperar(pedidos == ['mate', 'caras', 'cuerpos', 'descargar_modnet'], f'el motor de la Mac no atiende el recorte: {pedidos}')


@caso('Mac: estilos y motores')
def coreml_que_no_da_lo_mismo_vuelve_a_la_cpu():
    """La tarjeta de Apple (CoreML) se queda solo si su primer alfa es igual al de la CPU (≤ 2/255); si no, todo el recorte va en la CPU y vale
    el alfa de la CPU. (En las Macs de GitHub, 0,04/255 en Apple Silicon y 0,01/255 en Intel: se quedó la tarjeta.)"""
    import numpy as np
    W = _cargar_archivo('worker_sim', '2_recursos', 'motor_compat', 'worker.py')
    ref = np.linspace(0, 1, 64, dtype=np.float32).reshape(1, 1, 8, 8)

    class Sesion:
        def __init__(self, *a, **k):
            pass

        def get_inputs(self):
            return [types.SimpleNamespace(name='x')]

        def run(self, _salidas, _entradas):
            return [ref]
    ort = types.SimpleNamespace(SessionOptions=lambda: types.SimpleNamespace(), InferenceSession=Sesion)
    for desvio, queda in ((0.5 / 255, True), (10 / 255, False)):
        W._MATE.update(gpu='CoreMLExecutionProvider', igual_cpu=None)
        W._MODELOS.clear()
        W._MODELOS[('onnx', 'm', 8, 8)] = 'sesión de la tarjeta'
        a = W._comparar_con_cpu(ort, 'm', None, ref[0, 0] + desvio)
        if queda:
            esperar(W._MATE['gpu'] == 'CoreMLExecutionProvider' and W._MATE['igual_cpu'] and ('onnx', 'm', 8, 8) in W._MODELOS
                    and ('onnx', 'm') not in W._MODELOS, f'con {desvio * 255:.1f}/255 no se quedó la tarjeta: {W._MATE}')
        else:
            esperar(W._MATE['gpu'] == '' and ('onnx', 'm', 8, 8) not in W._MODELOS and np.array_equal(a, ref[0, 0]),
                    f'con {desvio * 255:.0f}/255 no volvió a la CPU: {W._MATE}')
    texto = open(os.path.join(RAIZ, '2_recursos', 'motor_compat', 'worker.py'), encoding='utf-8').read()
    esperar("'MLComputeUnits': 'CPUAndGPU'" in texto, 'CoreML sin limitar a la tarjeta (el Neural Engine calcula en 16 bits)')


@caso('Mac: estilos y motores')
def motor_qwen_en_mac_con_apple_silicon():
    """El motor de voz e IA en la Mac con Apple Silicon: su carpeta y su Python (el portátil, comprobado con sha256), torch de PyPI con «mps»,
    las IA de texto según la memoria unificada (Gemma entera: pide más que en NVIDIA) y nada de nvidia-smi. En la Mac Intel: no hay motor."""
    with _casa_falsa() as casa, parches((motor_voz, 'ES_MAC', True), (motor_voz, 'SOPORTADO', True),
                                         (motor_voz, '_VRAM', {'gb': None})):
        base = casa / 'Library' / 'Application Support' / 'CineCaptions' / 'motor_qwen'
        esperar(motor_voz.carpeta() == base, f'carpeta del motor: {motor_voz.carpeta()}')
        esperar(motor_voz.python_motor() == base / 'python' / 'bin' / 'python3.14', f'Python del motor: {motor_voz.python_motor()}')
        esperar(motor_voz._sitio() == base / 'python' / 'lib' / 'python3.14' / 'site-packages', f'site-packages: {motor_voz._sitio()}')
        esperar(motor_voz.torch_para_este_equipo() == ('mps', motor_voz.TORCH_MAC), f'torch: {motor_voz.torch_para_este_equipo()}')
        esperar(motor_voz._torch_valido(motor_voz.TORCH_MAC) and not motor_voz._torch_valido(motor_voz.TORCH_MAC + '+cpu'), 'torch válido en la Mac')
        with parches((subprocess, 'run', lambda *a, **k: (_ for _ in ()).throw(AssertionError(f'subprocess en la Mac: {a[0]}')))):
            esperar(motor_voz.hay_gpu_nvidia() is False, 'busca NVIDIA en la Mac')
        esperar(motor_voz._sin_dyld({'DYLD_LIBRARY_PATH': '/Applications/CineCaptions.app/Contents/Frameworks', 'PATH': '/usr/bin'}) ==
                {'PATH': '/usr/bin'}, 'el Python del motor hereda las DYLD_* del programa empaquetado')
        url, sha = motor_voz.PYTHON_MAC
        esperar(url.startswith('https://github.com/astral-sh/python-build-standalone/') and 'aarch64-apple-darwin' in url and len(sha) == 64,
                f'Python portátil de la Mac: {url}')
        esperar(motor_voz.info_instalado() is None, 'instalado sin nada en la carpeta')
        motor_voz.python_motor().parent.mkdir(parents=True)
        motor_voz.python_motor().write_bytes(b'')
        (base / 'listo.json').write_text(json.dumps({'version': motor_voz.VERSION_ENTORNO, 'modelo': '1.7B', 'modelo_texto': '1.7B'}))
        esperar((motor_voz.info_instalado() or {}).get('modelo') == '1.7B', 'no lee el listo.json de la Mac')
        for gb, quiere in ((10.7, ['1.7B']), (16.0, ['4B']), (24.0, ['gemma4', '1.7B'])):
            motor_voz._VRAM['gb'] = gb
            esperar(motor_voz.ia_texto_para_esta_gpu() == quiere, f'{gb} GB: {motor_voz.ia_texto_para_esta_gpu()} (quería {quiere})')
        with parches((motor_voz, 'modelos_texto_descargados', lambda: ['gemma4', '1.7B']), (motor_voz, 'vram_para_ia_gb', lambda: 12.0)):
            esperar(motor_voz.modelo_texto() == '1.7B', f'Mac con 12 GB libres: {motor_voz.modelo_texto()} (Gemma entera no cabe)')
            with parches((motor_voz, 'ES_MAC', False)):
                esperar(motor_voz.modelo_texto() == 'gemma4', 'en Windows con 12 GB libres Gemma sí cabe (5,25 GB quedan en la RAM)')
        with parches((motor_voz, 'SOPORTADO', False)):
            esperar(motor_voz.info_instalado() is None, 'Mac Intel: cuenta como instalado')
            try:
                motor_voz.instalar()
                esperar(False, 'Mac Intel: instalar no falló')
            except RuntimeError:
                pass


@caso('Mac: estilos y motores')
def scripts_del_motor_eligen_la_tarjeta_de_apple():
    """motor_qwen.py y motor_texto.py (corren en el Python del motor): en la Mac, «mps» en bf16 y el modelo según lo que Metal deja usar."""
    Q = _cargar_archivo('motor_qwen_sim', '2_recursos', 'motor_qwen', 'motor_qwen.py')
    T = _cargar_archivo('motor_texto_sim', '2_recursos', 'motor_qwen', 'motor_texto.py')
    malos = []
    for gb, voz, texto in ((5.3, '0.6B', '1.7B'), (10.7, '1.7B', '1.7B'), (16.0, '1.7B', '4B'), (24.0, '1.7B', 'gemma4')):
        with _torch_falso(mps=True, gb=gb):
            d, dtype, mem = Q.elegir_dispositivo('auto')
            if (d, dtype, round(mem, 1)) != ('mps', 'bf16', gb) or Q.elegir_modelo('auto', d, mem) != voz:
                malos.append(f'voz {gb} GB: {d} {dtype} {mem:.1f} {Q.elegir_modelo("auto", d, mem)}')
            if T.elegir('auto') != (texto, 'mps', 'bf16'):
                malos.append(f'texto {gb} GB: {T.elegir("auto")}')
    with _torch_falso(mps=False):
        if Q.elegir_dispositivo('auto')[0] != 'cpu' or T.elegir('auto')[1] != 'cpu':
            malos.append('sin tarjeta no va a la CPU')
    with _torch_falso(cuda=True, mps=False, gb=16.0):
        if Q.elegir_dispositivo('auto')[0] != 'cuda:0' or T.elegir('auto') != ('gemma4', 'cuda:0', 'bf16'):
            malos.append('NVIDIA cambió')
    esperar(not malos, '; '.join(malos))


@caso('IA de texto')
def la_ia_ligera_no_llena_los_subtitulos_de_ruido():
    """v6.13 (banco de 7 textos con Qwen3-1.7B): palabras vacías como clave, frases inventadas, correcciones que no corrigen y emojis de fuera."""
    T = _cargar_archivo('motor_texto_sim', '2_recursos', 'motor_qwen', 'motor_texto.py')
    palabras = 'Nosotros duplicamos las bentas en tres meses. Vendimos 250 casas y la comisión fue del 7,5%. El secreto está ahí.'.split()
    respuesta = json.dumps({'correcciones': [[3, 'bentas', 'ventas'], [6, 'meses', 'meses'], [7, 'Vendimos', 'vendimos'], [15, '7,5%', '7.5%']], 'frases': [
        {'f': 1, 'principal': [2, 'las'], 'secundaria': [1, 'duplicamos'], 'emoji': '\U0001F465'},          # la principal no vale: pasa la secundaria; 👥 no está
        {'f': 2, 'principal': [8, '250'], 'secundaria': [7, 'Vendimos'], 'emoji': '\U0001F4B0'},
        {'f': 7, 'principal': [12, 'comisión'], 'secundaria': [13, 'del'], 'emoji': '\U0001F4CA'},             # una 2.ª «frase» inventada dentro de la 2
        {'f': 3, 'principal': [17, 'secreto'], 'secundaria': [3, 'ventas'], 'emoji': '\U0001F4B0'}]})           # la secundaria es de otra frase; emoji repetido
    pedidos = []
    T.decir = lambda *a: None
    T._mensaje = lambda tok, sistema, usuario: pedidos.append((sistema, usuario)) or usuario
    T.responder = lambda tok, modelo, mensajes, tope, etiqueta='': pedidos.append(tope) or [respuesta for _ in mensajes]
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_ia_'))
    try:
        def correr(idioma):
            (casa / 'e.json').write_text(json.dumps({'idioma': idioma, 'palabras': palabras}), encoding='utf-8')
            T.analizar_con(None, None, 'repo', 'cuda:0', str(casa / 'e.json'), str(casa / 's.json'))
            return json.loads((casa / 's.json').read_text(encoding='utf-8'))
        r = correr('es')
        esperar(r['correcciones'] == {'3': 'ventas'}, f'correcciones {r["correcciones"]}')
        esperar(r['pesos'] == {'1': 1.0, '8': 1.0, '7': 0.6, '17': 1.0}, f'pesos {r["pesos"]}')
        esperar(r['emojis'] == {'8': '\U0001F4B0'}, f'emojis {r["emojis"]}')
        esperar(pedidos[0][0] is T.SISTEMA and 'Son 3 frases' in pedidos[0][1] and pedidos[1] < 500, 'instrucciones en español')
        pedidos.clear()
        correr('pt')
        esperar(pedidos[0][0] is T.SISTEMA_EN and 'Portuguese' in pedidos[0][1], 'un video en portugués recibe las instrucciones en español (y la IA lo «corrige» al español)')
        # la ligera: texto natural (sin números) y contesta con la palabra; una tilde dudosa en una palabra repetida no se toca
        palabras = 'Hoy la jente quiere mas dinero y mas tiempo. ¿Sabes cual es el error? La jente gasta.'.split()
        respuesta = json.dumps({'frases': [{'f': 1, 'principal': 'dinero', 'secundaria': 'jente', 'emoji': '\U0001F4B0'}, {'f': 2, 'principal': 'el', 'secundaria': 'error', 'emoji': None},
                                           {'f': 3, 'principal': 'gasta', 'secundaria': None, 'emoji': '\U0001F4B0'}],
                                'correcciones': [['jente', 'gente'], ['mas', 'más'], ['cual', 'cuál'], ['hoy', 'hoy']]})
        pedidos.clear()
        (casa / 'e.json').write_text(json.dumps({'idioma': 'es', 'palabras': palabras}), encoding='utf-8')
        T.analizar_con(None, None, T.REPOS['1.7B'], 'cuda:0', str(casa / 'e.json'), str(casa / 's.json'))
        r = json.loads((casa / 's.json').read_text(encoding='utf-8'))
        esperar(pedidos[0][0] is T.SISTEMA_LIGERO and '[0]' not in pedidos[0][1] and 'F1: Hoy la jente' in pedidos[0][1], f'texto de la ligera: {pedidos[0][1][:80]}')
        esperar(r['correcciones'] == {'2': 'gente', '15': 'gente', '10': 'cuál'}, f'ligera, correcciones {r["correcciones"]}')
        esperar(r['pesos'] == {'5': 1.0, '2': 0.6, '13': 1.0, '16': 1.0}, f'ligera, pesos {r["pesos"]}')
        esperar(set(r['emojis']) == {'5', '16'}, f'ligera, emojis {r["emojis"]}: una frase sin emoji en medio deja repetirlo')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('IA de texto')
def un_corte_no_deja_el_modelo_entero_sin_tokenizador():
    """v6.13: el modelo se da por entero con config.json y los pesos: si la red se va antes de lo pequeño, tiene que seguir contando como a medias."""
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_hub_'))
    orden = []
    D = _cargar_archivo('descargas_ia_sim2', '2_recursos', 'motor_qwen', 'descargas_ia.py')

    def snapshot_download(repo_id, revision=None, ignore_patterns=None):
        orden.append(('pequeños', tuple(ignore_patterns)) if ignore_patterns else 'todo')
        if ignore_patterns and len(orden) == 1:
            raise OSError('sin red')
    hub = types.SimpleNamespace(constants=types.SimpleNamespace(HF_HUB_CACHE=str(casa)), hf_hub_url=lambda *a, **k: 'http://x', snapshot_download=snapshot_download)
    util = types.SimpleNamespace(WeakFileLock=lambda *a, **k: contextlib.nullcontext(), build_hf_headers=lambda: {})
    D._grandes = lambda repo: ('v1', [('model.safetensors', 'a' * 64, 100)])
    D.bajar = lambda url, parcial, destino, *a: (orden.append('pesos'), os.makedirs(os.path.dirname(destino), exist_ok=True), open(destino, 'wb').close())
    viejos = {n: sys.modules.get(n) for n in ('huggingface_hub', 'huggingface_hub.utils')}
    sys.modules.update({'huggingface_hub': hub, 'huggingface_hub.utils': util})
    try:
        try:
            D.descargar_repo('uno/dos')
            esperar(False, 'el corte no llegó a quien llama')
        except OSError:
            esperar('pesos' not in orden, 'bajó los pesos antes que lo pequeño')
        D.descargar_repo('uno/dos')
        esperar(orden[1:] == [('pequeños', ('model.safetensors',)), 'pesos', 'todo'], f'{orden}')
        # los restos de descargas cortadas: fuera solo si el modelo ya está entero y llevan más de un día
        for repo, entero in (('Qwen/Qwen3-1.7B', True), ('google/gemma-4-E4B-it', False)):
            b = casa / ('models--' + repo.replace('/', '--')) / 'blobs'
            b.mkdir(parents=True)
            for n, h in (('viejo', 200000), ('hoy', 60)):
                (b / f'{n}.incomplete').write_bytes(b'x' * 1000)
                os.utime(b / f'{n}.incomplete', (time.time() - h,) * 2)
        with parches((motor_voz, '_cache_hf', lambda: casa), (motor_voz, 'modelo_descargado', lambda r, m=0: r == 'Qwen/Qwen3-1.7B')):
            esperar([r for r, _gb in motor_voz.limpiar_trozos()] == ['Qwen/Qwen3-1.7B'], 'no dice qué borró')
        quedan = sorted(p.parts[-3][8:14] + '/' + p.name.split('.')[0] for p in casa.glob('models--*/blobs/*.incomplete'))
        esperar(quedan == ['Qwen--/hoy', 'google/hoy', 'google/viejo'], f'{quedan}')
    finally:
        for n, m in viejos.items():
            sys.modules.pop(n, None) if m is None else sys.modules.__setitem__(n, m)
        shutil.rmtree(casa, ignore_errors=True)


@caso('Equipo y GPU')
def la_voz_no_se_apaga_por_un_video_sin_voz_o_en_turco():
    """v6.13: dos clips de solo música, o dos videos en un idioma sin alineador, contaban como avería: Qwen3 se apagaba también para el español y se
    lanzaba la reparación. Y con 4,2-6,5 GB libres GO tiraba el modelo que acababa de precargar para lanzar otro que no cabía."""
    import contextlib as C
    Q = _cargar_archivo('motor_qwen_sim2', '2_recursos', 'motor_qwen', 'motor_qwen.py')
    pedidos = []

    class Ent(dict):
        def to(self, *a):
            return self
    cero = types.SimpleNamespace(shape=(2, 3))
    M = Q.Motor.__new__(Q.Motor)
    textos = [{'transcription': 'Merhaba dünya', 'language': 'Turkish'}, {'transcription': 'Hola mundo', 'language': 'Spanish'}]
    class Ids:
        def __getitem__(self, k):
            return self
    M.proc = types.SimpleNamespace(apply_transcription_request=lambda **k: Ent(input_ids=cero), decode=lambda *a, **k: textos)
    M.asr = types.SimpleNamespace(device='cpu', dtype=None, generate=lambda **k: Ids())
    M.proc_al = types.SimpleNamespace(prepare_forced_aligner_inputs=lambda audio, transcript, language: (pedidos.extend(language), (Ent(input_ids=cero), transcript))[1],
                                      decode_forced_alignment=lambda **k: [[1], [2]])
    M.alineador = type('A', (), {'device': 'cpu', 'dtype': None, 'config': types.SimpleNamespace(timestamp_token_id=0), '__call__': lambda s, **k: types.SimpleNamespace(logits=0)})()
    viejo = sys.modules.get('torch')
    sys.modules['torch'] = types.SimpleNamespace(inference_mode=C.nullcontext)
    try:
        r = M.transcribir(['a', 'b'], None)
    finally:
        sys.modules.pop('torch', None) if viejo is None else sys.modules.__setitem__('torch', viejo)
    esperar(pedidos == [None, 'Spanish'] and [x[1] for x in r] == ['Turkish', 'Spanish'], f'al alineador {pedidos}, detectados {[x[1] for x in r]}')
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_voz_'))
    sueltos = []

    class Srv:
        modelo, listo = '1.7B', True

        def vivo(self):
            return True

        def pedir(self, wav, idioma, salida, linea, contexto=''):
            pathlib.Path(salida).write_text(json.dumps({'idioma': '', 'palabras': [], 'modelo': 'x', 'dispositivo': 'cuda', 'segundos': 1}), encoding='utf-8')
            linea('LISTO', salida)
            return True, ''

        def cerrar(self):
            sueltos.append(self)
    fallos = dict(motor_voz._FALLOS)
    try:
        with parches((motor_voz, '_audio_16k', lambda m: str(casa / 'a.wav')), (motor_voz, 'modelo_voz_para_ahora', lambda: '1.7B'), (motor_voz, 'vram_para_ia_gb', lambda: 10.0),
                     (motor_voz, 'modo_gpu', lambda: 'secuencial'), (ia_texto, 'liberar', lambda: None), (ia_texto, 'precargar', lambda: sueltos.append('precarga del texto')), (ia_texto, 'hace_falta', lambda: True)):
            motor_voz._FALLOS.update(n=0, avisado=False)
            for _ in range(2):
                motor_voz._SRV_VOZ['s'] = Srv()
                esperar(motor_voz.transcribir(str(casa / 'v.mp4'), 'auto') == [], 'palabras de donde no hay')
        esperar(motor_voz._FALLOS['n'] == 0, f'{motor_voz._FALLOS["n"]} «averías» por dos clips sin voz')
        esperar(len(sueltos) == 2 and 'precarga del texto' not in sueltos, 'la tarjeta tiene que quedar libre para Whisper')
        s = Srv()
        s.listo = False
        esperar(not motor_voz._otro_mejor(s, '0.6B') and motor_voz._otro_mejor(Srv(), '0.6B') and not motor_voz._otro_mejor(Srv(), '1.7B'), 'cambia de modelo mientras aún carga')
    finally:
        motor_voz._FALLOS.update(fallos)
        motor_voz._SRV_VOZ['s'] = None
        shutil.rmtree(casa, ignore_errors=True)
    import cuda_libs
    import motor_compat
    import subtitle_transcriber as ST
    with parches((ST, '_CUDA_FALLO', {'v': False}), (motor_compat, 'cuda_disponible', lambda: True)):
        with parches((cuda_libs, 'tipo_de_calculo', lambda *a, **k: None)):
            esperar(ST._hay_cuda_usable() is False, 'una tarjeta de 2 GB intenta Whisper en float16')
        with parches((cuda_libs, 'tipo_de_calculo', lambda *a, **k: 'int8_float16')):
            esperar(ST._hay_cuda_usable() is True, 'una de 4 GB sí')
    import cache_voz
    import vocabulario
    esperar(cache_voz._generacion('qwen3') in ('936f7e0b4a', '4a25bdf64d') and cache_voz._generacion('whisper') == '', 'lo ya transcrito con la 6.12 deja de valer')
    esperar(vocabulario.huella_contexto('Xela, FIFA') == vocabulario.huella_contexto('FIFA, Xela') != vocabulario.huella_contexto('FIFA'), 'el orden del vocabulario repite la transcripción')


@caso('Equipo y GPU')
def el_motor_compartido_carga_modelos_en_cualquier_programa():
    """v6.13 (2026-12-24): con transformers 5.27 en el motor, Tráiler automático (usa el mismo Python) no cargaba ningún modelo: «Kernels are not
    available». El ajuste va en el motor, no en cada programa; y se pone aunque no falte ninguna librería."""
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_kern_'))
    try:
        with parches((motor_voz, '_sitio', lambda: casa), (motor_voz, 'carpeta', lambda: casa), (motor_voz, 'SOPORTADO', True), (motor_voz, 'python_motor', lambda: casa), (motor_voz, '_python_al_dia', lambda: True),
                     (motor_voz, '_torch_valido', lambda v: True), (motor_voz, '_dist_instalada', lambda n: '2.15.0'), (motor_voz, '_faltan_requisitos', lambda: [])):
            esperar(motor_voz.completar_requisitos() == [], 'instaló algo')
        limpio = {k: v for k, v in os.environ.items() if k != 'USE_HUB_KERNELS'}
        def ve(**extra):
            return subprocess.run([sys.executable, '-c', f"import site; site.addsitedir({str(casa)!r}); import os; print(os.environ.get('USE_HUB_KERNELS'))"], env=dict(limpio, **extra),
                                  capture_output=True, text=True, timeout=30).stdout.strip()
        esperar(ve() == 'NO', f'otro programa ve {ve()!r}')
        esperar(ve(USE_HUB_KERNELS='YES') == 'YES', 'pisa lo que el otro programa decidió')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Equipo y GPU')
def cerrar_el_programa_no_deja_el_motor_a_medias():
    """v6.13 (2026-12-24, PC del usuario): se cerró la app mientras pip ponía al día el motor: 3 librerías nuevas y 15 viejas. pip tiene que acabar
    solo, y la sesión siguiente esperarlo antes de mirar qué falta."""
    import pip_motor
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_pip_'))
    try:
        falso = casa / 'falso_pip.py'                  # escribe una línea y «instala» un paquete cada 0,3 s, como pip
        falso.write_text("import sys, time, pathlib\nd = pathlib.Path(sys.argv[1])\nfor k in range(6):\n    print('Instalando', k, flush=True)\n    (d / f'paquete{k}').write_text('ok')\n    time.sleep(0.3)\n",
                         encoding='utf-8')
        app = casa / 'app.py'
        app.write_text(f"import sys, os, pathlib\nsys.path.insert(0, {str(CODIGO)!r})\nimport pip_motor\nd = pathlib.Path({str(casa)!r})\n"
                       "pip_motor.correr([sys.executable, str(d / 'falso_pip.py'), str(d)], dict(os.environ), 60, d)\n", encoding='utf-8')
        p = subprocess.Popen([sys.executable, '-B', str(app)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        t0 = time.time()
        while not (casa / 'paquete1').exists() and time.time() - t0 < 20:
            time.sleep(0.05)
        p.kill()                                       # se cierra el programa de golpe
        p.communicate()
        antes = len(list(casa.glob('paquete*')))
        esperar(2 <= antes < 6 and (casa / '.pip.pid').exists(), f'el caso no prueba nada: {antes} paquetes')
        resto = casa / 'python' / 'Lib' / 'site-packages' / '~ransformers'
        resto.mkdir(parents=True)
        esperar(pip_motor.esperar(casa) is True, 'no esperó al pip que seguía')
        esperar(len(list(casa.glob('paquete*'))) == 6, f'pip se quedó en {len(list(casa.glob("paquete*")))} de 6')
        esperar(not resto.exists() and not (casa / '.pip.pid').exists() and pip_motor.esperar(casa) is False, 'restos')
        codigo, cola = pip_motor.correr([sys.executable, '-c', "print('a'); raise SystemExit('ERROR: sin red')"], dict(os.environ), 30, casa)
        esperar(codigo == 1 and cola[-1] == 'ERROR: sin red', f'{codigo} {cola}')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Cancelar GO')
def cancelar_no_corta_el_mantenimiento_pero_si_la_espera():
    """v6.13: Cancelar mataba también al pip que ponía al día el motor y la descarga de la IA buena (y no se reintentaba en 24 h); y si GO esperaba a
    ese pip, no cortaba la espera."""
    import colocacion
    import procesos_hijos
    muertos = []
    procesos_hijos.proteger(200)
    try:
        with parches((colocacion, 'cerrar_resolve_a_la_fuerza', lambda *a, **k: True), (colocacion, '_procesos_hijos', lambda pid: [100, 200, 201] if pid == os.getpid() else [201] if pid == 200 else []),
                     (subprocess, 'run', lambda orden, *a, **k: muertos.append(int(orden[3])) or types.SimpleNamespace(returncode=0)), (sys, 'platform', 'win32'), (resolve_mcp, 'cerrar', lambda: None)):
            colocacion.parar_todo()
    finally:
        procesos_hijos.desproteger(200)
    esperar(muertos == [100], f'mató {muertos}: 200 es el pip y 201 su hijo')
    dichos, salio = [], []
    def go():
        try:
            motor_voz.esperar_puesta_al_dia(60, status_callback=dichos.append, cortable=True)
            salio.append('siguió')
        except BaseException as e:
            salio.append(type(e).__name__)
    motor_voz._LOCK_REQUISITOS.acquire()
    try:
        h = threading.Thread(target=go, daemon=True)
        h.start()
        time.sleep(0.8)
        esperar(h.is_alive() and len(dichos) == 1, f'no dice por qué espera: {dichos}')
        motor_voz._CANCELADO.set()
        h.join(5)
        esperar(salio and salio[0] != 'siguió', f'Cancelar no corta la espera: {salio}')
    finally:
        motor_voz._CANCELADO.clear()
        motor_voz._LOCK_REQUISITOS.release()


@caso('IA de texto')
def cada_respuesta_se_guarda_a_nombre_de_quien_la_dio():
    """v6.13: con la ligera cargada y sitio para Gemma, su respuesta se guardaba como de Gemma. Y sin nada en el menú, el modelo no se toca."""
    F = ia_texto._firma
    s = lambda m: types.SimpleNamespace(modelo=m)
    esperar(F('gemma4', s('1.7B')) == '1.7B' and F('1.7B', s('gemma4')) == '1.7B' and F('gemma4', s('gemma4')) == 'gemma4' and F('4B', None) == '4B', 'la firma')
    import edicion_pro_kit7 as K7
    veces = []
    with parches((ia_texto, '_consulta', lambda *a, **k: veces.append(1) or (None, 'x')), (ia_texto, 'disponible', lambda: True), (K7, 'menu_para_ia', lambda *a, **k: {})):
        esperar(ia_texto.motions(['hola a todos'], 'es') == [] and not veces, 'corre el modelo con el menú vacío')
    # un emoji nunca contradice la frase, tampoco con la IA
    w = [{'word': x, 'start': k * 0.4, 'end': k * 0.4 + 0.3} for k, x in enumerate('Para nada es amor'.split())]
    ia_texto.marcar_fin_de_frase(w)
    esperar(ia_texto.emojis_de_ia(w, {3: '\u2764\ufe0f'}, 'es', ['base', 'base', 'base', 'main']) == {}, 'un corazón en «para nada es amor»')
    w = [{'word': x, 'start': k * 0.4, 'end': k * 0.4 + 0.3} for k, x in enumerate('Esto es puro amor'.split())]
    ia_texto.marcar_fin_de_frase(w)
    esperar(3 in ia_texto.emojis_de_ia(w, {3: '\u2764\ufe0f'}, 'es', ['base', 'base', 'base', 'main']), 'y en «puro amor» sí')


@caso('IA de texto')
def el_vigilante_revisa_todos_los_graficos_y_no_repite():
    """v6.13: el programa recortaba la lista a 40 (el motor admite 160 desde la 6.12) y, sin caché, repetir GO cargaba el modelo solo para esto."""
    import vigilante_pro as V
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_vig_'))
    pedidos = []

    def consulta(datos, *a, **k):
        pedidos.append(len(datos['items']))
        return {'malos': [{'i': 50, 'motivo': 'otro tema'}], 'segundos': 1.0}, ''
    piezas = lambda: [{'pieza': 'texto', 'valores': {'texto': 'Receta de paella'}, 'ini': k * 2.0, 'fin': k * 2.0 + 1.5} for k in range(60)]
    palabras = [(k * 0.5, 'bitcoin') for k in range(260)]
    try:
        with parches((ia_texto, '_consulta', consulta), (ia_texto, 'disponible', lambda: True), (ia_texto, 'cabe_ahora', lambda *a, **k: True),
                     (ia_texto, '_carpeta_cache', lambda: casa), (motor_voz, 'modelo_texto', lambda *a, **k: '1.7B')):
            for vez in range(2):
                p = piezas()
                V.revisar_ia(p, palabras, 'es')
                esperar([k for k, x in enumerate(p) if x.get('quitar')] == [50], f'vez {vez}: quitó {[k for k, x in enumerate(p) if x.get("quitar")]}')
            esperar(pedidos == [60], f'pedidos a la IA: {pedidos}')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('IA de texto')
def la_ia_de_texto_adelanta_los_pesos_solo_si_caben():
    """v6.13: leer 16 GB de Gemma por adelantado en un equipo con 12 GB libres echaría de la memoria a los demás programas."""
    T = _cargar_archivo('motor_texto_sim', '2_recursos', 'motor_qwen', 'motor_texto.py')
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_pesos_'))
    try:
        (casa / 'model.safetensors').write_bytes(b'x' * 1_000_000)
        T.ruta_local = lambda repo: str(casa)
        falso = types.SimpleNamespace(virtual_memory=lambda: types.SimpleNamespace(available=libre[0]))
        viejo = sys.modules.get('psutil')
        sys.modules['psutil'] = falso
        try:
            libre = [1_200_000]
            esperar(T.adelantar_pesos('gemma4') is None, 'lee los pesos aunque no quepan')
            libre[0] = 2_000_000
            h = T.adelantar_pesos('gemma4')
            esperar(h is not None and (h.join(5) or not h.is_alive()), 'no los adelanta con sitio de sobra')
            esperar(T.adelantar_pesos('auto') is None, 'con «auto» no se sabe cuál leer')
        finally:
            if viejo is None:
                sys.modules.pop('psutil', None)
            else:
                sys.modules['psutil'] = viejo
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('IA de texto')
def la_voz_de_respaldo_no_se_corta_mientras_baja():
    """v6.16 (el usuario, al instalar: «La descarga del modelo Whisper no avanza», con 912 MB ya bajados): huggingface_hub 2.x no enseña `constants` como
    atributo hasta que alguien lo importa; el motor medía otra carpeta y cortaba. Aquí, un huggingface_hub igual de perezoso."""
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_whisper_'))
    hub, repo = casa / 'hub', 'mobiuslabsgmbh/faster-whisper-large-v3-turbo'
    for ruta, texto in (('huggingface_hub/__init__.py', "def __getattr__(n):\n    raise AttributeError(f'No huggingface_hub attribute {n}')\n"),
                        ('huggingface_hub/constants.py', f'HF_HUB_CACHE = {str(hub)!r}\n'), ('faster_whisper/__init__.py', ''),
                        ('faster_whisper/utils.py', f"_MODELS = {{'t': {repo!r}}}\nlisto = []\ndef download_model(n, local_files_only=False):\n"
                                                    "    if not local_files_only: raise AssertionError('baja sin retomar')\n    if not listo: raise OSError('no está')\n    return n\n")):
        (casa / ruta).parent.mkdir(exist_ok=True)
        (casa / ruta).write_text(texto, encoding='utf-8')
    propios = lambda n: n.split('.')[0] in ('huggingface_hub', 'faster_whisper')
    viejos = {n: sys.modules.pop(n) for n in list(sys.modules) if propios(n)}
    sys.path.insert(0, str(casa))
    W = _cargar_archivo('worker_descarga', '2_recursos', 'motor_compat', 'worker.py')
    vistos, soltar = [], threading.Event()
    blobs = hub / ('models--' + repo.replace('/', '--')) / 'blobs'
    try:
        listo = vars(importlib.import_module('faster_whisper.utils'))['listo']
        esperar(hasattr(W._descargas_ia(), 'descargar_repo'), 'no encuentra el descargador que retoma')
        W.emitir = lambda tipo, valor='': vistos.append((tipo, valor))
        W._certificados_de_windows = lambda: None
        W.SIN_AVANCE_S = 2

        def baja(que, avisar):
            esperar(que == repo, que)
            blobs.mkdir(parents=True, exist_ok=True)
            for i in range(6):                                              # 3,6 s creciendo: más que SIN_AVANCE_S
                with open(blobs / 'x.incomplete', 'ab') as f:
                    f.write(b'x' * 2_000_000)
                time.sleep(.6)
            listo.append(1)
        W._MATE['descargas_ia'] = types.SimpleNamespace(descargar_repo=baja)
        W._descargar_modelo('t')
        mb = [int(v.split('|')[1].split()[0]) for t, v in vistos if t == 'PROGRESO' and v.endswith('MB')]
        esperar(mb == sorted(mb) and mb[-1] >= 10, f'no ve crecer la descarga: {mb}')
        listo.clear()
        W._MATE['descargas_ia'] = types.SimpleNamespace(descargar_repo=lambda que, avisar: soltar.wait(20))
        try:
            W._descargar_modelo('t')
            esperar(False, 'una descarga colgada no se corta')
        except RuntimeError as e:
            esperar('no avanza' in str(e), str(e))
        # sus trozos huérfanos: fuera cuando el modelo ya está entero
        os.utime(blobs / 'x.incomplete', (time.time() - 200000,) * 2)
        with parches((motor_voz, '_cache_hf', lambda: hub), (motor_voz, '_whisper_entero', lambda m: False)):
            esperar(motor_voz.limpiar_trozos() == [] and (blobs / 'x.incomplete').exists(), 'borra el trozo de un modelo a medias')
        with parches((motor_voz, '_cache_hf', lambda: hub)):
            esperar(not motor_voz._whisper_entero(5), 'da por entero un Whisper sin pesos')
            (blobs.parent / 'snapshots' / 'v').mkdir(parents=True)
            (blobs.parent / 'snapshots' / 'v' / 'model.bin').write_bytes(b'x' * 10)
            esperar(motor_voz._whisper_entero(5) and not motor_voz._whisper_entero(50), 'no reconoce el Whisper entero')
        with parches((motor_voz, '_cache_hf', lambda: hub), (motor_voz, '_whisper_entero', lambda m: True)):
            motor_voz.limpiar_trozos()
            esperar(not (blobs / 'x.incomplete').exists(), 'el trozo huérfano se queda')
    finally:
        soltar.set()
        sys.path.remove(str(casa))
        for n in [n for n in sys.modules if propios(n)]:
            del sys.modules[n]
        sys.modules.update(viejos)
        shutil.rmtree(casa, ignore_errors=True)


@caso('IA de texto')
def la_descarga_de_una_ia_sigue_donde_se_corto():
    """v6.13: huggingface_hub 2.x no retoma (cada intento, otro nombre): Gemma 4 se quedó con 15,2 de 16 GB y habría empezado de cero."""
    import hashlib
    import http.server
    D = _cargar_archivo('descargas_ia_sim', '2_recursos', 'motor_qwen', 'descargas_ia.py')
    datos = os.urandom(3_000_000)
    sha, rangos, cortes = hashlib.sha256(datos).hexdigest(), [], [1]

    class Servidor(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            rangos.append(self.headers.get('Range'))
            ini = int(rangos[-1][6:-1]) if rangos[-1] else 0
            self.send_response(206 if ini else 200)
            self.send_header('Content-Length', str(len(datos) - ini))
            self.end_headers()
            self.wfile.write(datos[ini:ini + 500_000] if cortes and cortes.pop() else datos[ini:])
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_descarga_'))
    try:
        for n, trozo, hace in (('.a1.incomplete', datos[:2_000_000], 9999), ('.b2.incomplete', datos[:900_000], 9999), ('.vivo.incomplete', b'x' * 10, 0)):
            (casa / (sha + n)).write_bytes(trozo)
            os.utime(casa / (sha + n), (time.time() - hace,) * 2)
        esperar(D.adoptar(str(casa), sha, len(datos)) == 2_000_000, 'no recogió el trozo más grande')
        parcial, destino = casa / (sha + '.incomplete'), casa / 'v' / 'model.safetensors'
        D.bajar(f'http://127.0.0.1:{srv.server_port}/x', str(parcial), str(destino), len(datos), sha, espera=lambda s: None)
        esperar(destino.read_bytes() == datos and rangos == ['bytes=2000000-', 'bytes=2500000-'], f'{rangos}')
        esperar(sorted(p.name[64:] for p in casa.iterdir() if p.is_file()) == ['.vivo.incomplete'], 'quedan trozos huérfanos o borró el que otro escribe')
        parcial.write_bytes(b'0' * len(datos))
        try:
            D.bajar('http://127.0.0.1:9/x', str(parcial), str(destino), len(datos), sha, espera=lambda s: None)
            esperar(False, 'dio por bueno un archivo dañado')
        except D.TrozoMalo:
            esperar(not parcial.exists(), 'el trozo dañado se queda')
    finally:
        srv.shutdown()
        shutil.rmtree(casa, ignore_errors=True)


@caso('Mac: estilos y motores')
def una_sola_instalacion_del_motor_y_su_avance():
    """La Mac instala el motor sola al abrir y Ajustes podría pedir otra: la segunda falla al momento, y Ajustes ve el avance (instalando())."""
    vistos = []

    def falso(pr, aviso, modelo):
        pr(0.4, 'Descargando PyTorch')
        vistos.append(motor_voz.instalando())
        try:
            motor_voz.instalar()
            vistos.append('la segunda no falló')
        except RuntimeError:
            vistos.append('segunda rechazada')
        return '0.6B'
    with parches((motor_voz, '_instalar', falso)):
        r = motor_voz.instalar()
    esperar(r == '0.6B' and vistos == [(0.4, 'Descargando PyTorch'), 'segunda rechazada'], f'{r} {vistos}')
    esperar(motor_voz.instalando() is None and not motor_voz._LOCK_INSTALAR.locked(), 'la instalación quedó «en marcha»')
    import salud
    with parches((motor_voz, 'instalando', lambda: (0.42, 'x'))):
        fila = salud._fila_motor_qwen(motor_voz)
    esperar(fila['ok'] is None and '42 %' in fila['detalle'], f'a medias cuenta como falla al arrancar: {fila}')


@caso('Mac: estilos y motores')
def la_mac_instala_el_motor_sola_al_abrir():
    """Sin instalador que lo haga, la Mac con Apple Silicon instala el motor al abrir, en segundo plano; si falla, lo dice y no lo reintenta solo
    hasta pasado un día; ya instalado, solo pone al día sus librerías. Nada de esto en la Mac Intel."""
    import vigilancia
    avisos, llamadas = [], []
    reg = types.SimpleNamespace(info=lambda m, o='': avisos.append(('info', m)), ok=lambda m, o='': avisos.append(('ok', m)),
                                aviso=lambda m, o='': avisos.append(('aviso', m)))
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_motor_'))
    marca = carpeta / 'instalacion_auto.json'
    estado = {'instalado': False, 'fallar': False, 'libre': 100.0}

    def instalar(**k):
        llamadas.append('instalar')
        if estado['fallar']:
            raise RuntimeError('sin conexión')
        estado['instalado'] = True
        return '1.7B'

    def correr():
        vigilancia._MOTORES_AL_DIA['v'] = None
        vigilancia._motor_ia_en_mac()
        hilo = vigilancia._MOTORES_AL_DIA['v']
        if isinstance(hilo, threading.Thread):
            hilo.join(10)
    try:
        with parches((vigilancia, '_registro', lambda: reg), (vigilancia, 'MAC_IA_ESPERA_S', 0), (motor_voz, 'SOPORTADO', True),
                     (vigilancia, '_gb_libres', lambda c: estado['libre']),
                     (motor_voz, 'carpeta', lambda: carpeta), (motor_voz, 'asegurar_listo', lambda: None), (motor_voz, 'instalar', instalar),
                     (motor_voz, 'instalado', lambda: estado['instalado']),
                     (motor_voz, 'info_instalado', lambda: {'modelo_texto': '1.7B', 'gpu': 'Apple M2'} if estado['instalado'] else None),
                     (motor_voz, 'completar_requisitos', lambda **k: llamadas.append('al día') or [])):
            correr()
            esperar(llamadas == ['instalar'] and 'listo' in json.loads(marca.read_text()), f'no lo instaló solo: {llamadas} {avisos}')
            estado.update(instalado=False, fallar=True)
            llamadas.clear()
            correr()
            esperar(llamadas == ['instalar'] and json.loads(marca.read_text()).get('fallo') and any(n == 'aviso' for n, _m in avisos),
                    f'un fallo no queda anotado: {llamadas} {avisos}')
            llamadas.clear()
            correr()
            esperar(not llamadas, f'lo reintenta enseguida tras un fallo: {llamadas}')
            with parches((motor_voz, 'asegurar_listo', lambda: {'modelo_texto': '1.7B'})):
                correr()
            esperar(llamadas == ['al día'], f'ya instalado debía solo poner al día las librerías: {llamadas}')
            llamadas.clear()
            with parches((motor_voz, 'SOPORTADO', False)):
                correr()
            esperar(not llamadas, f'en la Mac Intel intenta instalar: {llamadas}')
            # v5.87: sin sitio en el disco no empieza (antes bajaba GB hasta llenarlo), lo dice y lo reintenta mañana
            marca.unlink()
            avisos.clear()
            estado.update(libre=5.0, fallar=False)
            correr()
            esperar(not llamadas and any(n == 'aviso' and 'GB' in m for n, m in avisos) and json.loads(marca.read_text()).get('fallo'),
                    f'con 5 GB libres empezó a instalar o no lo dijo: {llamadas} {avisos}')
    finally:
        vigilancia._MOTORES_AL_DIA['v'] = None
        import shutil
        shutil.rmtree(carpeta, ignore_errors=True)


# ---------------------------------------------------------------------------------------------------------------------------------------
# K. Premiere Pro (v5.87, el usuario: «pule más la comunicación con Premiere Pro y que funcione en Mac Premiere Pro»)
# ---------------------------------------------------------------------------------------------------------------------------------------
import premiere  # noqa: E402
import premiere_textos  # noqa: E402
import render_sin_resolve  # noqa: E402
from fractions import Fraction  # noqa: E402


@contextlib.contextmanager
def _entorno_premiere():
    """Una cola y unas extensiones de Premiere en una carpeta temporal (nunca las del usuario) y las cachés limpias."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='cc_premiere_'))
    viejo = {k: os.environ.get(k) for k in ('CINECAPTIONS_PREMIERE_COLA', 'CINECAPTIONS_PREMIERE_EXT', 'CINECAPTIONS_PREMIERE_EXE',
                                            'CINECAPTIONS_PREMIERE_MOGRT')}
    os.environ['CINECAPTIONS_PREMIERE_COLA'] = str(tmp / 'cola')
    os.environ['CINECAPTIONS_PREMIERE_EXT'] = str(tmp / 'ext')
    for k in ('CINECAPTIONS_PREMIERE_EXE', 'CINECAPTIONS_PREMIERE_MOGRT'):
        os.environ.pop(k, None)
    premiere._PLANTILLAS.clear()
    try:
        yield tmp
    finally:
        for k, v in viejo.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        premiere._PLANTILLAS.clear()
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def _latido(cola, **extra):
    cola.mkdir(parents=True, exist_ok=True)
    (cola / 'latido.json').write_text(json.dumps(dict({'t': time.time() * 1000, 'version': '26.5.2', 'proyecto': 'p.prproj', 'panel': 2}, **extra)),
                                      encoding='utf-8')


@caso('Premiere')
def premiere_mac_rutas_de_la_cola_y_el_panel():
    viejo = {k: os.environ.pop(k, None) for k in ('CINECAPTIONS_PREMIERE_COLA', 'CINECAPTIONS_PREMIERE_EXT')}
    try:
        with parches((sys, 'platform', 'darwin')):
            cola, ext = premiere.carpeta_cola(), premiere.carpeta_extensiones()
    finally:
        os.environ.update({k: v for k, v in viejo.items() if v is not None})
    base = pathlib.Path.home() / 'Library' / 'Application Support'
    esperar(cola == base / 'CineCaptions' / 'premiere' and ext == base / 'Adobe' / 'CEP' / 'extensions', f'{cola} · {ext}')


@caso('Premiere')
def premiere_mac_plantilla_dentro_de_la_app():
    # en Mac la «Basic Title» va dentro de la .app (la carpeta exacta no la publica Adobe): se busca sin entrar en Frameworks ni PlugIns
    with _entorno_premiere() as tmp:
        app = tmp / 'Applications' / 'Adobe Premiere Pro 2026' / 'Adobe Premiere Pro 2026.app'
        senuelo = app / 'Contents' / 'Frameworks' / 'X.framework' / 'Essential Graphics' / 'Basic Title.mogrt'
        buena = app / 'Contents' / 'Resources' / 'Plantillas' / 'Essential Graphics' / 'Basic Title.mogrt'
        senuelo.parent.mkdir(parents=True)
        senuelo.write_bytes(b'x')
        esperar(premiere.plantilla_texto(app) is None, 'entró en Frameworks a buscar la plantilla')
        premiere._PLANTILLAS.clear()
        buena.parent.mkdir(parents=True)
        buena.write_bytes(b'x')
        r = premiere.plantilla_texto(app)
        esperar(r is not None and _norm(r) == _norm(buena), f'no encontró la de Resources: {r}')


@caso('Premiere')
def premiere_plantilla_la_dice_el_panel():
    # v5.87: el panel (rev 15) dice en el latido la plantilla que encontró su Premiere; queda en disco y sirve con Premiere cerrado
    with _entorno_premiere() as tmp:
        mogrt = tmp / 'otra' / 'Basic Title.mogrt'
        mogrt.parent.mkdir(parents=True)
        mogrt.write_bytes(b'x')
        _latido(tmp / 'cola', t=1000, plantilla=str(mogrt), rev=15)
        with parches((premiere, 'ejecutable', lambda: None)):
            r = premiere.plantilla_texto()
        esperar(r is not None and _norm(r) == _norm(mogrt), str(r))


@caso('Premiere')
def premiere_mac_abre_con_open_y_el_proyecto():
    vistos = []

    class _P:
        def __init__(self, args, **k):
            vistos.append(list(args))
    with parches((sys, 'platform', 'darwin'), (subprocess, 'Popen', _P)):
        ok = premiere.abrir('/Applications/Adobe Premiere Pro 2026/Adobe Premiere Pro 2026.app', '/Users/x/v (CineCaptions).prproj')
    esperar(ok and vistos == [['open', '-a', '/Applications/Adobe Premiere Pro 2026/Adobe Premiere Pro 2026.app', '/Users/x/v (CineCaptions).prproj']],
            str(vistos))


@caso('Premiere')
def premiere_mac_modo_depuracion_con_defaults():
    vistos = []

    def run(args, **k):
        vistos.append(list(args))
        return types.SimpleNamespace(returncode=1 if args[1] == 'read' else 0, stdout='', stderr='')
    with parches((sys, 'platform', 'darwin'), (subprocess, 'run', run)):
        cambiado = premiere._modo_depuracion()
    escritos = [a for a in vistos if a[1] == 'write']
    esperar(cambiado and [a[2] for a in escritos] == [f'com.adobe.CSXS.{n}' for n in premiere.CSXS]
            and all(a[3:] == ['PlayerDebugMode', '1'] for a in escritos), str(vistos))


@caso('Premiere')
def premiere_en_su_pantalla_de_inicio_le_abre_el_proyecto():
    # v5.87: Premiere abierto sin proyecto (su pantalla de inicio): el panel no carga ni late. Antes GO esperaba 4 min y fallaba;
    # ahora le pasa el proyecto junto al video (como un doble clic) y el panel, ya cargado, coloca
    with _entorno_premiere() as tmp:
        abiertos = []
        video = tmp / 'v.mp4'
        video.write_bytes(b'x')
        pedido = {'id': 'abc', 'proyecto_nuevo': str(tmp / 'v (CineCaptions).prproj'), 'textos': [], 'sfx': []}
        with parches((premiere, 'instalar_panel', lambda: {'ok': True, 'instalado': False, 'ruta': '', 'texto': ''}),
                     (premiere, 'ejecutable', lambda: pathlib.Path('C:/Premiere/Adobe Premiere Pro.exe')),
                     (premiere, 'abierto', lambda: True), (premiere, 'panel_vivo', lambda *a, **k: bool(abiertos)),
                     (premiere, 'abrir', lambda exe=None, proyecto=None: abiertos.append(proyecto) or True),
                     (premiere, 'resultado', lambda i: {'ok': True, 'id': i} if abiertos else None),
                     (premiere, 'ESPERA_INICIO_S', 0.3)):
            r = premiere.colocar(pedido, espera_abrir_s=6)
        esperar(r.get('ok') and len(abiertos) == 1 and abiertos[0] is not None and pathlib.Path(abiertos[0]).is_file(),
                f'r={r} abiertos={abiertos}')


@caso('Premiere')
def premiere_se_cierra_mientras_coloca():
    # v5.87 (visto en real: Premiere se cayó colocando y GO esperó 300 s para decir «¿hay una ventana abierta?»): se dice en segundos
    with _entorno_premiere():
        t0 = time.time()
        with parches((premiere, 'instalar_panel', lambda: {'ok': True, 'instalado': False, 'ruta': '', 'texto': ''}),
                     (premiere, 'ejecutable', lambda: pathlib.Path('C:/Premiere/Adobe Premiere Pro.exe')),
                     (premiere, 'abierto', lambda: False), (premiere, 'panel_vivo', lambda *a, **k: True),
                     (premiere, 'enviar', lambda p: p['id']),            # (sin pedido.json en la cola = el panel ya lo tomó)
                     (premiere, 'resultado', lambda i: None), (premiere, 'MIRAR_PROCESO_S', 0.05)):
            r = premiere.colocar({'id': 'x', 'textos': [], 'sfx': []}, espera_abrir_s=30, espera_colocar_s=30)
    esperar(r.get('causa') == 'premiere_cerrado' and time.time() - t0 < 5, f'{r} en {time.time() - t0:.1f} s')


@caso('Premiere')
def premiere_panel_viejo_se_avisa():
    with _entorno_premiere() as tmp:
        _latido(tmp / 'cola', rev=premiere.rev_instalada() - 1)
        viejo = premiere.panel_viejo()
        txt = premiere.textos_estado({'conectado': True, 'nombre': 'Adobe Premiere Pro 2026', 'panel_viejo': True})
        _latido(tmp / 'cola', rev=premiere.rev_instalada())
        nuevo = premiere.panel_viejo()
    # (v5.95: conectado = verde aunque el panel sea el de antes; el aviso va en el texto)
    esperar(premiere.rev_instalada() >= 15 and viejo and not nuevo and txt[1] == 'ok' and 'reinícialo' in txt[0], f'{premiere.rev_instalada()} {viejo} {nuevo} {txt}')


@caso('Resolve Windows')
def correcciones_en_davinci_solo_tocan_lo_corregido():
    # v5.95 («Aplicar correcciones en DaVinci»): solo los clips del bloque corregido; si cambia la forma, o un bloque sin tocar sale distinto
    # (lo colocado se generó con otras opciones), no se manda nada. Y el código de Studio retoca el clip que tiene ESE texto en ESE fotograma.
    import retoque_resolve as RR
    viejos = [{'start': 0.0, 'end': 1.0, 'runs': [{'k': 'v', 't': 0.0, 'fin': 1.0, 'x': 0.4, 'y': 0.6, 'texto': 'hola', 'size': 0.1},
                                                  {'k': 'v', 't': 0.5, 'fin': 1.0, 'x': 0.6, 'y': 0.6, 'texto': 'mundo', 'size': 0.1}]},
              {'start': 1.0, 'end': 2.0, 'runs': [{'k': 'v', 't': 1.0, 'fin': 2.0, 'x': 0.5, 'y': 0.6, 'texto': 'adios', 'size': 0.1}]}]
    nuevos = json.loads(json.dumps(viejos))
    nuevos[0]['runs'][0].update(texto='holaaa', x=0.38)
    nuevos[0]['runs'][1].update(x=0.63)
    r = RR.comparar(viejos, nuevos)
    otra_forma = json.loads(json.dumps(nuevos))
    otra_forma[0]['runs'][1]['k'] = 'v clave'
    otra_base = json.loads(json.dumps(nuevos))
    otra_base[1]['runs'][0]['x'] = 0.55

    class Tool:
        ID = 'TextPlus'

        def __init__(self, t):
            self.e = {'StyledText': t}

        def GetInput(self, k):
            return self.e.get(k)

        def SetInput(self, k, v):
            self.e[k] = v

    class Item:
        def __init__(self, ini, texto, pan):
            self.ini, self.tool, self.p = ini, Tool(texto), {'Pan': pan, 'Tilt': -192.0}

        GetStart = lambda s: s.ini
        GetFusionCompByIndex = lambda s, i: types.SimpleNamespace(FindTool=lambda n: s.tool if n == 'Template' else None, GetToolList=lambda: {1: s.tool})
        GetProperty = lambda s, k: s.p.get(k, 0.0)

        def SetProperty(self, k, v):
            self.p[k] = v
            return True

    items = [Item(100, 'hola', -108.0), Item(115, 'mundo', 108.0), Item(130, 'adios', 0.0), Item(100, 'otro clip', 0.0)]
    tl = types.SimpleNamespace(GetSetting=lambda k: {'timelineFrameRate': '30', 'timelineResolutionWidth': '1080', 'timelineResolutionHeight': '1920'}[k],
                               GetStartFrame=lambda: 100, GetTrackCount=lambda t: 2, GetTrackName=lambda t, i: ('ES-K1', 'Video 1')[i - 1],
                               GetItemListInTrack=lambda t, i: items if i == 1 else [])
    g = {'resolve': None, 'project': types.SimpleNamespace(GetCurrentTimeline=lambda: tl)}
    exec(RR.codigo_studio({'accion': 'retocar', 'L': 'ES', 'offset': 0, 'cambios': r.get('cambios') or []}), g)
    res = g['result']
    esperar(r['ok'] and len(r['cambios']) == 2 and r['bloques'] == 1 and r['palabras'] == 1
            and RR.comparar(viejos, otra_forma) == {'ok': False, 'motivo': 'forma'} and RR.comparar(viejos, otra_base) == {'ok': False, 'motivo': 'base'}
            and RR.comparar(viejos, viejos[:1])['motivo'] == 'bloques' and res['ok'] and res['hechos'] == 2 and not res['faltan']
            and items[0].tool.e['StyledText'] == 'holaaa' and abs(items[0].p['Pan'] - (-129.6)) < 0.01 and abs(items[1].p['Pan'] - 140.4) < 0.01
            and items[2].tool.e['StyledText'] == 'adios' and items[3].tool.e['StyledText'] == 'otro clip', f'{r} {res}')


@caso('Premiere')
def premiere_panel_se_pone_al_dia_al_abrir_cinecaptions():
    # v5.95 (video de un cliente, 5.94 + Premiere 2027: «reinicio Premiere y CineCaptions y sigue "reinícialo para estrenar el panel nuevo"»):
    # el panel de antes seguía en las extensiones de Adobe porque solo se copiaba en Ajustes o al colocar; ahora estado() lo pone al día
    with _entorno_premiere() as tmp:
        instalado = tmp / 'ext' / premiere.PANEL
        __import__('shutil').copytree(premiere.origen_panel(), instalado)
        jsx = instalado / 'jsx' / 'colocar.jsx'
        jsx.write_text(re.sub(r'CC\.REV\s*=\s*\d+', 'CC.REV = 1', jsx.read_text(encoding='utf-8')), encoding='utf-8')
        _latido(tmp / 'cola', rev=1, panel=2)
        premiere._AL_DIA.clear()
        try:
            with parches((premiere, '_modo_depuracion', lambda: False), (premiere, 'ejecutable', lambda: None)):
                antes = premiere._iguales(premiere.origen_panel(), instalado)
                e1 = premiere.estado()
                al_dia = premiere._iguales(premiere.origen_panel(), instalado)
                marca = premiere._marca_panel().is_file()
                _latido(tmp / 'cola', rev=premiere.rev_instalada(), panel=premiere.PANEL_SECUENCIA, secuencia='Mi secuencia')
                e2 = premiere.estado()
                linea = premiere.textos_estado(e2)
        finally:
            premiere._AL_DIA.clear()
    esperar(not antes and al_dia and marca and e1['panel_viejo'] and not e1['trae_secuencia'] and not e2['panel_viejo']
            and e2['secuencia'] == 'Mi secuencia' and 'Mi secuencia' in linea[0] and linea[1] == 'ok', f'{antes} {al_dia} {marca} {e1} {e2} {linea}')


@caso('Mac: estilos y motores')
def mac_reabierto_por_el_servicio_usa_la_casa_del_usuario():
    # v5.96 (la dueña: «en Mac me piden la licencia otra vez»): el servicio de root reabre el programa con `sudo -u`, que en macOS conserva
    # HOME=/var/root; el programa (ya como el usuario) buscaba la licencia y las preferencias en la casa de root. Se corrige al arrancar.
    import arranque_seguro
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='cc_casa_'))
    (tmp / 'ana').mkdir()
    (tmp / 'root').mkdir()
    falso_pwd = types.SimpleNamespace(getpwuid=lambda uid: types.SimpleNamespace(pw_dir=str(tmp / 'ana'), pw_name='ana'))
    viejo_home, viejo_pwd, tenia = os.environ.get('HOME'), sys.modules.get('pwd'), hasattr(os, 'getuid')
    viejo_uid = getattr(os, 'getuid', None)
    sys.modules['pwd'] = falso_pwd
    try:
        with parches((sys, 'platform', 'darwin')):
            os.environ['HOME'] = str(tmp / 'root')
            os.getuid = lambda: 501
            puesta = arranque_seguro.casa_del_usuario()
            home_usuario = os.environ.get('HOME')
            ya_bien = arranque_seguro.casa_del_usuario()            # con la casa correcta no toca nada
            os.environ['HOME'] = str(tmp / 'root')
            os.getuid = lambda: 0                                   # las tareas de root siguen con su casa
            de_root = arranque_seguro.casa_del_usuario()
            home_root = os.environ.get('HOME')
        fuera_de_mac = arranque_seguro.casa_del_usuario()
    finally:
        if viejo_home is None:
            os.environ.pop('HOME', None)
        else:
            os.environ['HOME'] = viejo_home
        if viejo_pwd is None:
            sys.modules.pop('pwd', None)
        else:
            sys.modules['pwd'] = viejo_pwd
        if tenia:
            os.getuid = viejo_uid
        else:
            del os.getuid
        __import__('shutil').rmtree(tmp, ignore_errors=True)
    esperar(puesta == str(tmp / 'ana') and home_usuario == str(tmp / 'ana') and ya_bien is None and de_root is None
            and home_root == str(tmp / 'root') and (fuera_de_mac is None or sys.platform == 'darwin'),
            f'{puesta} {home_usuario} {ya_bien} {de_root} {home_root}')


@caso('Mac: estilos y motores')
def licencia_no_se_pierde_si_el_sistema_no_da_su_identificador():
    # v5.96: si una vez no se puede leer el identificador del equipo (ioreg sin ruta, Mac ocupada), antes se usaba la tarjeta de red, que
    # cambia: el ID salía distinto y la licencia guardada ya no valía. Ahora vale el ID con el que se guardó la licencia.
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='cc_lic_'))
    viejo_cache = dict(licencia._CACHE)

    def falla():
        raise RuntimeError('sin identificador')
    try:
        with parches((licencia, '_carpeta', lambda: tmp)):
            licencia._CACHE['equipo'] = '3F2A-91BC-04DE-77A1'
            licencia._guardar({'clave': 'CC-AAAA-BBBB-CCCC-DDDD', 'equipo': '3F2A-91BC-04DE-77A1', 'plataforma': 'cinecaptions', 'ultima_ok': time.time()})
            licencia._CACHE['equipo'] = None
            with parches((licencia, '_id_bruto', falla)):
                con_licencia = licencia.id_equipo()
                vale = licencia.vigente()
                licencia._CACHE['equipo'] = None
                licencia._archivo().unlink()
                sin_licencia = licencia.id_equipo()                 # sin licencia guardada: el respaldo de siempre (con forma de ID)
    finally:
        licencia._CACHE.update(viejo_cache)
        __import__('shutil').rmtree(tmp, ignore_errors=True)
    esperar(con_licencia == '3F2A-91BC-04DE-77A1' and vale and re.fullmatch(r'[0-9A-F]{4}(-[0-9A-F]{4}){3}', sin_licencia)
            and sin_licencia != con_licencia, f'{con_licencia} {vale} {sin_licencia}')


@caso('Premiere')
def premiere_colocando_sigue_conectado_y_en_verde():
    # v5.95 (captura del autor con GO en «70 de 211»: la tarjeta decía «conectando… si no conecta reinícialo»): mientras coloca, el panel no
    # late; con progreso reciente el estado es conectado y verde. Sin avance ni pedido en curso queda «abierto» (verde: detectado), y ámbar
    # solo si arrancó antes de instalarse el panel (hay que reiniciarlo).
    with _entorno_premiere() as tmp:
        cola = tmp / 'cola'
        _latido(cola, t=(time.time() - 40) * 1000, rev=premiere.rev_instalada(), panel=3)       # el último latido, de hace 40 s
        with parches((premiere, 'poner_al_dia', lambda: None), (premiere, 'ejecutable', lambda: pathlib.Path('C:/Premiere/Adobe Premiere Pro.exe')),
                     (premiere, 'abierto', lambda: True), (premiere, 'falta_reiniciar', lambda: False)):
            sin = premiere.estado()
            with parches((premiere, 'falta_reiniciar', lambda: True)):
                viejo = premiere.estado()
            (cola / 'progreso.json').write_text(json.dumps({'id': 'x', 'hechos': 70, 'total': 211}), encoding='utf-8')
            con = premiere.estado()
            (cola / 'progreso.json').unlink()
            (cola / 'pedido.en_curso.json').write_text('{}', encoding='utf-8')
            tomado = premiere.estado()
    t_sin, t_con = premiere.textos_estado(sin), premiere.textos_estado(con)
    t_viejo = premiere.textos_estado(viejo)
    esperar(not sin['conectado'] and sin['abierto'] and t_sin[1] == 'ok' and t_viejo[1] == 'aviso' and 'reinícialo' in t_viejo[0] and con['conectado'] and con['trabajando'] and t_con[1] == 'ok'
            and 'colocando' in t_con[0] and tomado['conectado'] and tomado['trabajando'], f'{sin} {con} {tomado} {t_con}')


@caso('Premiere')
def premiere_falta_reiniciar_si_el_panel_llego_despues():
    # v5.94 (informe 5.93, causa sin_panel): el panel se instaló con Premiere ya abierto → GO pide reiniciarlo (no «Premiere no contestó»)
    with _entorno_premiere() as tmp:
        (tmp / 'cola').mkdir(parents=True)
        (tmp / 'cola' / 'panel_instalado.json').write_text(json.dumps({'t': time.time()}), encoding='utf-8')
        abiertos, dichos = [], []
        comunes = ((premiere, 'instalar_panel', lambda: {'ok': True, 'instalado': False, 'ruta': '', 'texto': ''}),
                   (premiere, 'ejecutable', lambda: pathlib.Path('C:/Premiere/Adobe Premiere Pro.exe')),
                   (premiere, 'abierto', lambda: True), (premiere, 'panel_vivo', lambda *a, **k: False),
                   (premiere, 'abrir', lambda exe=None, proyecto=None: abiertos.append(proyecto) or True), (premiere, 'ESPERA_INICIO_S', 0.2))
        pedido = {'id': 'a', 'proyecto_nuevo': str(tmp / 'v.prproj'), 'textos': [], 'sfx': []}
        with parches(*comunes, (premiere, '_inicio_premiere', lambda: time.time() - 500)):
            r = premiere.colocar(dict(pedido), aviso=dichos.append, espera_abrir_s=1)
        esperar(r.get('causa') == 'reiniciar' and not abiertos and r.get('detalle') and dichos and dichos[0].startswith('Cierra Premiere'),
                f'{r} · {abiertos} · {dichos}')
        with parches(*comunes, (premiere, '_inicio_premiere', lambda: time.time() + 5)):
            r = premiere.colocar(dict(pedido), espera_abrir_s=1)
        esperar(r.get('causa') == 'sin_panel' and len(abiertos) == 1, f'{r} · {abiertos}')


@caso('Premiere')
def premiere_trae_la_secuencia_abierta():
    # v5.94 (un cliente: «agarra un audio de la timeline que no es»): GO sin video pide al panel el audio de la secuencia abierta
    with _entorno_premiere() as tmp:
        cola = tmp / 'cola'
        _latido(cola)                                          # panel 2: no sabe
        esperar(not premiere.puede_traer_secuencia() and premiere.traer_secuencia().get('causa') == 'reiniciar', 'panel anterior')
        _latido(cola, panel=3, secuencia='Mi edición')
        esperar(premiere.secuencia_abierta() == 'Mi edición' and not premiere.es_de_cinecaptions('Mi edición')
                and premiere.es_de_cinecaptions('v (CineCaptions)') and premiere.es_de_cinecaptions('v (CineCaptions) 2'), 'nombres')
        visto = {}

        def panel():                                           # el panel de mentira: toma el pedido, escribe el WAV y contesta
            for _ in range(200):
                try:
                    p = json.loads((cola / 'pedido.json').read_text(encoding='utf-8'))
                    break
                except (OSError, ValueError):
                    time.sleep(0.02)
            (cola / 'pedido.json').unlink()
            visto.update(p)
            pathlib.Path(p['salida']).write_bytes(b'RIFF' + b'0' * 2000)
            (cola / 'resultado.json').write_text(json.dumps({'ok': True, 'id': p['id'], 'ruta': p['salida'], 'secuencia': 'Mi: edición?',
                'id_secuencia': 'abc-1', 'ancho': 1080, 'alto': 1920, 'fps': 29.97002997, 'duracion': 12.5}), encoding='utf-8')
        respaldo = tmp / 'Videos' / 'CineCaptions'               # (v6.04: premiere pide la carpeta ya hecha a carpeta_de_respaldo)
        respaldo.mkdir(parents=True, exist_ok=True)
        with parches((render_sin_resolve, 'carpeta_de_respaldo', lambda: respaldo), (premiere, 'panel_vivo', lambda *a, **k: True)):
            h = threading.Thread(target=panel, daemon=True)
            h.start()
            r = premiere.traer_secuencia(espera_s=10)
            h.join(5)
        wav = pathlib.Path(r.get('ruta') or 'x')
        esperar(r.get('ok') and visto.get('tipo') == 'audio' and wav.is_file() and wav.name == 'Mi edición (Premiere).wav', f'{r} · {visto}')
        m = render_sin_resolve.medidas_de(wav, r)
        esperar((m['ancho'], m['alto'], m['solo_audio']) == (1080, 1920, False) and m['fps'] == Fraction(30000, 1001) and m['cuadros'] == 375, str(m))
        p = premiere.armar_pedido(wav, {'ruta': str(wav), 'solo_audio': True}, [], 'Estilo 4', secuencia=r)
        esperar(p['en_secuencia'] == 'abc-1' and p['secuencia'] == 'Mi: edición? (CineCaptions)' and p['proyecto_nuevo'] is None
                and p['solo_audio'] is False, json.dumps(p)[:400])


@caso('Premiere')
def premiere_textos_llevan_su_animacion():
    import numpy as np
    a = np.zeros((40, 200), dtype=np.float32)
    a[10:30, 20:180] = 1.0
    capa = {'rgb': np.zeros((40, 200, 3), dtype=np.float32), 'a': a, 'x': 440, 'y': 900, 't0': 2.0, 't1': 3.5, 'entrada': 0.09,
            'tipo': 'kinetic', 'k': 'hero lima', 'rol': 'main', 'pack': 'Kinetic', 'em': 80.0}
    an = premiere_textos.animacion(capa, (540.0, 925.0), 30.0)
    esperar(an and {'op', 'es', 'gi'} <= set(an) and an['op'][0][1] < 5 and an['es'][0][1] < 60 and an['op'][-1][0] < 1.5
            and all(len(v) <= 20 for v in an.values()), json.dumps(an)[:400])
    seco = premiere_textos.animacion(dict(capa, entrada=0.0), (540.0, 925.0), 30.0)
    esperar(seco is None, 'una pieza de corte seco (la caja del Estilo 3) no debe animarse')


@caso('Premiere')
def premiere_letra_instalada_con_premiere_abierto():
    # una letra instalada DESPUÉS de abrir Premiere no la ve hasta reiniciarlo: esa vez va Arial (Premiere pararía con «Resolver fuentes»)
    with _entorno_premiere() as tmp:
        f = tmp / 'Letra.ttf'
        f.write_bytes(b'x')
        antes = premiere_textos._PREMIERE_DESDE[0]
        try:
            premiere_textos._PREMIERE_DESDE[0] = time.time() - 100
            no_la_ve = premiere_textos._la_ve_premiere(('Letra', 'Regular'), str(f))
            premiere_textos._PREMIERE_DESDE[0] = time.time() + 100
            la_ve = premiere_textos._la_ve_premiere(('Letra', 'Regular'), str(f))
            premiere_textos._PREMIERE_DESDE[0] = None
            cerrado = premiere_textos._la_ve_premiere(('Letra', 'Regular'), str(f))
        finally:
            premiere_textos._PREMIERE_DESDE[0] = antes
    esperar(not no_la_ve and la_ve and cerrado, f'{no_la_ve} {la_ve} {cerrado}')


@caso('Premiere')
def premiere_letra_registrada_pero_no_cargada():
    # v5.87 (Estilo 6 real: «Instrument Serif» registrada y con su archivo, pero Windows NO la tenía cargada en la sesión: Premiere la
    # cambiaba en silencio por otra más ancha y las palabras se montaban). Con Premiere abierto va Arial; cerrado, se carga y va la suya
    PT = premiere_textos
    cargadas = []

    def cargar(ruta):
        cargadas.append(ruta)
        PT._FAMILIAS[:] = [{'poppins', 'poppinsextrabold', 'instrumentserif'}]
        return True
    resultados = []
    try:
        with parches((PT, '_cargar_en_la_sesion', cargar), (sys, 'platform', 'win32')):
            for corre in (True, False):
                PT._FAMILIAS[:] = [{'poppins', 'poppinsextrabold', 'inter24pt24pt'}]
                PT._PREMIERE_CORRE[0], PT._PREMIERE_DESDE[0] = corre, None
                resultados.append((corre, PT._la_ve_premiere(('Poppins', 'ExtraBold'), 'p.ttf', 'Poppins-ExtraBold'),
                                   PT._la_ve_premiere(('Inter 24pt', 'Bold'), 'i.ttf', 'Inter24pt-Bold'),
                                   PT._la_ve_premiere(('Instrument Serif', 'Regular'), 'y.ttf', 'InstrumentSerif-Regular')))
    finally:
        PT._FAMILIAS.clear()
        PT._PREMIERE_CORRE[0] = False
    esperar(resultados == [(True, True, True, False), (False, True, True, True)] and cargadas == ['y.ttf', 'y.ttf'], f'{resultados} {cargadas}')


# ------------------------------------------------------------------------------------------------------------------ 6.12
@caso('GO', solo_windows=True)
def motor_auxiliar_sin_internet_sigue_con_el_de_antes():
    """v6.12: recién actualizado el programa y sin internet, pip fallaba y GO se quedaba sin voz teniendo un motor entero."""
    import motor_compat as MC
    fijados = {'av': '2', 'regex': '9'}
    base = pathlib.Path(tempfile.mkdtemp(prefix='cc_mc_'))
    (base / 'python').mkdir()
    (base / 'python' / 'python.exe').write_bytes(b'')

    def sin_red(*a, **k):
        raise RuntimeError('pip: sin internet')
    try:
        for versiones, carga, sirve in (({'av': '1', 'regex': '9'}, 'ok', True), ({'av': '1', 'regex': '9'}, '', False), ({'av': '1'}, 'ok', False)):
            MC._ANTERIOR.update(datos=None, hasta=0.0)
            with parches((MC, 'carpeta', lambda: base), (MC, '_versiones', lambda v=versiones: dict(v)), (MC, '_fijados', lambda: dict(fijados)),
                         (MC, '_instalar', sin_red), (MC, '_appdata_de_claude', lambda: False), (MC, 'EN_PROCESO', False),
                         (subprocess, 'run', lambda *a, c=carga, **k: types.SimpleNamespace(returncode=0 if c else 1, stdout=c, stderr=''))):
                try:
                    datos = MC.instalar()
                except RuntimeError:
                    datos = None
                esperar(bool(datos) is sirve, f'{versiones} carga={carga!r}: {datos}')
                esperar(MC.instalado() is sirve, 'instalado() no dice lo mismo')
    finally:
        MC._ANTERIOR.update(datos=None, hasta=0.0)
        shutil.rmtree(base, ignore_errors=True)


@caso('GO')
def video_sin_sonido_lo_dice_y_componer_es_exacto():
    """v6.12: un video sin pista de audio acababa en «tuple index out of range»; y componer pinta solo los píxeles con algo: igual que antes."""
    import av
    import numpy as np
    import render_sin_resolve as RSR
    import subtitle_transcriber as ST
    ruta = pathlib.Path(tempfile.mkdtemp(prefix='cc_mudo_')) / 'mudo.mp4'
    try:
        with av.open(str(ruta), 'w') as o:
            s = o.add_stream('mpeg4', rate=10)
            cc = s.codec_context
            cc.width, cc.height, cc.pix_fmt = 64, 64, 'yuv420p'
            for _ in range(3):
                for p in s.encode(av.VideoFrame.from_ndarray(np.zeros((64, 64, 3), np.uint8), format='rgb24')):
                    o.mux(p)
            for p in s.encode(None):
                o.mux(p)
        esperar(ST.sin_audio(ruta) is True, 'no ve que el video es mudo')
        esperar(ST.sin_audio(ruta.with_name('no_existe.mp4')) is False, 'ante la duda no debe decir que es mudo')
        import motor_voz                                                          # v6.15: ni prueba los motores ni descarga otro modelo
        tocado = []
        with parches((motor_voz, 'motor_para', lambda *a, **k: tocado.append('motor') or 'qwen3'), (motor_voz, 'transcribir', lambda *a, **k: tocado.append('voz') or [])):
            try:
                ST.transcribe(str(ruta), 'es', 'large-v3-turbo')
                dicho = ''
            except ValueError as e:
                dicho = str(e)
        esperar('no tiene sonido' in dicho and not tocado, f'transcribir un video mudo: {dicho!r} {tocado}')
    finally:
        shutil.rmtree(ruta.parent, ignore_errors=True)
    rng = np.random.default_rng(3)
    a = np.where(rng.random((40, 60, 1)) < 0.2, rng.random((40, 60, 1)), 0).astype(np.float32)
    for x, y in ((10, 20), (-15, -8), (70, 90)):
        c = {'a': a, 'rgb': (rng.random((40, 60, 3)) * 255).astype(np.float32), 'x': x, 'y': y, 't0': 0.0, 't1': 9.0, 'entrada': 0.2, 'sube': 7}
        fondo = rng.integers(0, 256, (120, 100, 3), dtype=np.uint8)
        for t in (0.05, 0.1, 3.0, 8.98):
            uno, otro = fondo.copy(), fondo.copy()
            RSR.componer(uno, [dict(c)], t)
            RSR.componer(otro, [dict(c, _px=())], t)          # (_px vacío = la cuenta de siempre, con todos los píxeles)
            esperar(np.array_equal(uno, otro), f'no es idéntico en x={x} t={t}')


@caso('Resolve Windows')
def los_audios_del_usuario_en_una_pista_sfx_no_se_borran():
    """v6.12: una pista «SFX» con efectos cortos puestos A MANO se daba por nuestra y se vaciaba al generar. Ahora cuenta de qué archivo salen."""
    ruta = pathlib.Path(__file__).resolve().parents[2] / '2_recursos' / 'resolve_scripts'
    spec = importlib.util.spec_from_file_location('cc_script_studio', ruta / 'CineCaptions.py')
    S = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(S)

    def pista(*clips):
        def clip(archivo, dur):
            medio = types.SimpleNamespace(GetClipProperty=lambda k: archivo) if archivo is not None else None
            return types.SimpleNamespace(GetDuration=lambda: dur, GetMediaPoolItem=lambda: medio)
        items = [clip(*c) for c in clips]
        return types.SimpleNamespace(GetItemListInTrack=lambda tipo, i: items, GetIsTrackLocked=lambda tipo, i: False)
    S._anotar_sfx_nuestros([{'sfx_eventos': [{'sfx_archivo': 'D:\\Sonidos\\Pop.wav'}]}], {'sfx_library': 'E:\\Biblio', 'sfx_archivos': {'x': ['D:/otro/a.wav']}})
    propio = 'C:\\Users\\ana\\DaVinciSubtitles\\sfx_volumen\\a.wav'
    for clips, reutilizable in (([], True), ([(propio, 40)], True), ([('d:/sonidos/pop.wav', 40)], True), ([('E:/biblio/z.wav', 9)], True),
                                ([('D:\\Boda\\mi_golpe.wav', 40)], False), ([(propio, 40), ('D:\\Boda\\risa.wav', 9)], False), ([(None, 9)], False),
                                ([(propio, 9000)], False)):
        esperar(S._pista_audio_reutilizable(pista(*clips), 1, 600) is reutilizable, f'{clips}: debía ser {reutilizable}')
    lua = (ruta / 'CineCaptions_Subtitulos.lua').read_text(encoding='utf-8')
    esperar('or not NOMBRES.audio_es_nuestro(it)' in lua and 'NOMBRES.anotar_sfx_nuestros(cues, track)' in lua, 'el gemelo .lua no lo comprueba')


@caso('Resolve Windows')
def sin_sonidos_se_retiran_solo_los_que_puso_go():
    """v6.13: GO con los sonidos apagados sobre el mismo timeline dejaba sonando los de la vez anterior. Se retiran SOLO los que fabricó GO, clip a
    clip y en las pistas «SFX», «SFX 2»…; lo del usuario y lo del AI Sound Director no se toca."""
    import sfx_rules
    M = principal()
    ruta = pathlib.Path(__file__).resolve().parents[2] / '2_recursos' / 'resolve_scripts'
    spec = importlib.util.spec_from_file_location('cc_script_studio_sfx', ruta / 'CineCaptions.py')
    S = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(S)
    go, director = 'C:\\Users\\ana\\DaVinciSubtitles\\sfx_volumen\\a_g80_x.wav', 'C:\\Users\\ana\\DaVinciSubtitles\\sound_director\\ab\\sfx\\g.wav'
    a_mano, biblioteca = 'D:\\Boda\\risa.wav', 'E:\\CineCaptions\\sfx_library\\Hits\\hit.wav'

    class Tl:
        def __init__(self, *pistas):
            self.p = [(n, [types.SimpleNamespace(GetMediaPoolItem=lambda r=r: types.SimpleNamespace(GetClipProperty=lambda k: r)) for r in c]) for n, c in pistas]
        GetTrackCount = lambda self, t: len(self.p) if t == 'audio' else 0
        GetTrackName = lambda self, t, i: self.p[i - 1][0]
        GetIsTrackLocked = lambda self, t, i: self.p[i - 1][0] == 'SFX 9'
        GetItemListInTrack = lambda self, t, i: list(self.p[i - 1][1])

        def DeleteClips(self, xs, ripple=False):
            for _n, c in self.p:
                c[:] = [x for x in c if x not in xs]
            return True
    t = Tl(('SFX', [go, go]), ('SFX 2', [go, a_mano, biblioteca]), ('SFX 9', [go]), ('AI SFX IMPACTS', [director]), ('SFX-MARCADORES', [go]), ('MUSICA', [go]))
    esperar(S._retirar_sfx_de_go(t, 'SFX', 'prueba') == 3, 'no retiró los tres de GO')
    esperar([len(c) for _n, c in t.p] == [0, 2, 1, 1, 1, 1], f'quedó {[len(c) for _n, c in t.p]}')
    # la app solo lo pide con los sonidos apagados o cuando ningún bloque lleva sonido; con el director al mando, no
    esperar('retirar_sfx' not in sfx_rules.marcar_retirada({'retirar_sfx': {}}, True), 'lo pide con los sonidos encendidos')
    esperar(sfx_rules.marcar_retirada({}, False)['retirar_sfx']['nombre_pista_audio'], 'no lo pide con los sonidos apagados')
    for modo, encendidos, ninguno, pide in (('dinamico', False, False, True), ('dinamico', True, True, True), ('normal', True, True, False), ('dinamico', True, False, False)):
        falso = types.SimpleNamespace(sfx_var=types.SimpleNamespace(get=lambda: encendidos), _sfx_ninguno=ninguno)
        man = {}
        M.SubtitleApp._marcar_sfx_retirados(falso, man, modo)
        esperar(('retirar_sfx' in man) is pide, f'{modo} encendidos={encendidos} ninguno={ninguno}: {man}')
    # todo lo que GO manda a Resolve sale de su propia carpeta: si no, no se podría distinguir de uno arrastrado a mano
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_sfx_'))
    try:
        (casa / 'hit.wav').write_bytes(b'RIFF0000')
        with parches((sfx_rules, 'CARPETA_SFX_VOLUMEN', casa / 'sfx_volumen'), (sfx_rules, 'con_volumen', lambda r, *a, **k: r)):
            copia = pathlib.Path(sfx_rules.para_resolve(str(casa / 'hit.wav')))
            esperar(copia.parent.name == 'sfx_volumen' and copia.read_bytes() == b'RIFF0000', f'viaja el original: {copia}')
    finally:
        shutil.rmtree(casa, ignore_errors=True)
    lua = (ruta / 'CineCaptions_Subtitulos.lua').read_text(encoding='utf-8')
    esperar('NOMBRES.retirar_sfx_de_go, timeline, manifest.retirar_sfx.nombre_pista_audio' in lua and '"davincisubtitles/sfx_volumen/"' in lua, 'el gemelo .lua no lo hace')


@caso('Datos del usuario')
def un_estilo_se_duplica_se_exporta_y_se_importa():
    """v6.13 (plan P4 y P5): copia y .ccestilo de los estilos del usuario. Un archivo de otra persona no puede escribir fuera ni dejar nada a medias."""
    import zipfile
    import mezcla_planificador as MP
    import pack_compartir as PC
    import plantillas
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_estilos_'))
    packs = casa / 'plantillas'
    try:
        with parches((plantillas, 'CARPETA_PACKS', packs), (plantillas, 'ARCHIVO_DESCRIPCIONES', packs / 'descripciones.json')):
            plantillas.invalidar_packs()
            looks = [p['look'] for p in MP.PRINCIPALES_CREA[:3]]
            MP.crear_estilo('Mi boda', looks, {'color_principal': '#FF8800'}, base_texto=MP.BASES_CREA[0]['id'])
            plantillas.guardar_descripcion('Mi boda', 'para bodas')
            # duplicar: la página ya rellena, y la copia tal cual
            d = PC.datos_para_copiar('Mi boda')
            esperar(d['temas'] == looks and d['ajustes']['color_principal'] == '#FF8800' and d['base'] == MP.BASES_CREA[0]['id'], f'datos: {d}')
            copia = PC.duplicar('Mi boda')
            otra = PC.duplicar(copia)
            esperar(len({'Mi boda', copia, otra}) == 3 and otra.count('(') == 1, f'nombres: {copia} / {otra}')
            p, q = plantillas.buscar_pack('Mi boda'), plantillas.buscar_pack(copia)
            esperar(q is not None and q.looks == p.looks and q.ajustes == p.ajustes and plantillas.leer_descripciones().get(copia) == 'para bodas', 'la copia no es igual')
            # un pack importado (con su .drb): se copia con sus archivos
            (packs / 'De un curso' / 'v').mkdir(parents=True)
            (packs / 'De un curso' / 'v' / 'pack.drb').write_bytes(b'drb' * 500)
            (packs / 'De un curso' / 'pack.json').write_text(json.dumps({'version': 2, 'nombre': 'De un curso', 'formatos': {'v': {'drb': 'v/pack.drb'}}}), encoding='utf-8')
            plantillas.invalidar_packs()
            esperar(PC.datos_para_copiar('De un curso') is None, 'un pack importado no abre «Crea tu estilo»')
            # exportar e importar (aquí ya existe: entra con otro nombre) y en un equipo limpio
            for nombre in ('Mi boda', 'De un curso'):
                f = PC.exportar(nombre, casa / nombre)
                esperar(f.suffix == '.ccestilo' and f.is_file() and not list(casa.glob('*.parcial')), f'{f}')
                nuevo, _av = PC.importar(f)
                esperar(nuevo == nombre + ' 2' and plantillas.buscar_pack(nuevo) is not None, f'importado como {nuevo}')
            with parches((plantillas, 'CARPETA_PACKS', casa / 'otro'), (plantillas, 'ARCHIVO_DESCRIPCIONES', casa / 'otro' / 'descripciones.json')):
                plantillas.invalidar_packs()
                esperar(PC.importar(casa / 'Mi boda.ccestilo')[0] == 'Mi boda' and plantillas.buscar_pack('Mi boda').looks == looks, 'en otro equipo')
                esperar(PC.importar(casa / 'De un curso.ccestilo')[0] == 'De un curso' and plantillas.buscar_pack('De un curso').ruta_drb('v').read_bytes() == b'drb' * 500, 'sin su .drb')
            plantillas.invalidar_packs()
            for nombre in ('Tema4', 'Kinetic'):
                try:
                    PC.exportar(nombre, casa / 'x')
                    esperar(False, 'exporta uno del programa')
                except ValueError:
                    pass
            # archivos que no valen: error claro y la lista igual que antes
            antes = sorted(x.name for x in packs.iterdir())
            bueno = json.dumps({'version': 2, 'nombre': 'x', 'guion': 'mezcla', 'looks': looks, 'formatos': {'v': {'mezcla': True}}})
            ficha = {'tipo': PC.TIPO, 'formato': 1, 'nombre': 'x'}
            malos = {'sube': (ficha, {'estilo/pack.json': bueno, 'estilo/../../fuera.json': '{}'}), 'absoluta': (ficha, {'estilo/pack.json': bueno, 'estilo/C:/fuera.json': '{}'}),
                     'red': (ficha, {'estilo/pack.json': json.dumps({'version': 2, 'nombre': 'x', 'formatos': {'v': {'drb': '\\\\\\\\malo\\\\c\\\\a.drb'}}})}),
                     'drb fuera': (ficha, {'estilo/pack.json': json.dumps({'version': 2, 'nombre': 'x', 'formatos': {'v': {'drb': '../otro/pack.drb'}}})}),
                     'nuevo': ({**ficha, 'formato': 99}, {'estilo/pack.json': bueno}), 'look raro': (ficha, {'estilo/pack.json': bueno.replace(looks[0], 't99:1')}),
                     'otro': ({'tipo': 'zip'}, {'estilo/pack.json': bueno}), 'vacío': (ficha, {}), 'roto': (ficha, {'estilo/pack.json': '{'}), 'muchos': (ficha, {f'estilo/{i}.png': '' for i in range(300)}),
                     'lista': ([1], {'estilo/pack.json': bueno}), 'formato raro': ({**ficha, 'formato': 'a'}, {'estilo/pack.json': bueno})}
            for que, (fi, archivos) in malos.items():
                f = casa / 'malo.ccestilo'
                with zipfile.ZipFile(f, 'w') as z:
                    z.writestr(PC.FICHA, json.dumps(fi))
                    for n, t in archivos.items():
                        z.writestr(n, t)
                try:
                    PC.importar(f)
                    esperar(False, f'«{que}» entró')
                except ValueError as e:
                    esperar(len(str(e)) > 20 and 'invalid' not in str(e), f'{que}: {e}')
            (casa / 'malo.ccestilo').write_bytes(b'no soy un zip')
            try:
                PC.importar(casa / 'malo.ccestilo')
                esperar(False, 'entró un archivo cualquiera')
            except ValueError:
                pass
            esperar(sorted(x.name for x in packs.iterdir()) == antes and not list(casa.glob('estilo_nuevo_*')) and not list(casa.rglob('fuera.json')), 'dejó restos')
    finally:
        plantillas.invalidar_packs()
        shutil.rmtree(casa, ignore_errors=True)


@caso('Datos del usuario')
def sonidos_repetidos_al_agregar_una_carpeta():
    """v6.13 (plan S13): el mismo audio con otro nombre se reconoce por su contenido; ocultarlo no toca el archivo, y vuelve si cambia o si se pierde el otro."""
    import sfx_audio
    import sonidos_duplicados as D
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_repes_'))
    try:
        lib, mia, otra = casa / 'lib', casa / 'Mis sonidos', casa / 'Otra'
        for c in (lib / 'Pop', mia, otra):
            c.mkdir(parents=True)
        (lib / 'Pop' / 'pop.wav').write_bytes(b'A' * 900)
        (otra / 'risa.wav').write_bytes(b'B' * 900)
        for n, b in (('copia de pop.wav', b'A' * 900), ('risa 2.wav', b'B' * 900), ('nuevo.wav', b'C' * 900), ('zz igual que nuevo.wav', b'C' * 900), ('vacio.wav', b''), ('vacio2.wav', b'')):
            (mia / n).write_bytes(b)
        with parches((D, 'ARCHIVO', casa / 'dup.json')):
            D._MEMO.clear()
            total, rep = D.revisar(mia, [str(otra)], lib)
            esperar(total == 6 and sorted(pathlib.Path(r).name for r in rep) == ['copia de pop.wav', 'risa 2.wav', 'zz igual que nuevo.wav'], f'{total} {rep}')
            D.ocultar(rep)
            ver = lambda: [p.name for p in sfx_audio.catalogo(lib, [mia])['Mis sonidos']]
            esperar(ver() == ['nuevo.wav', 'vacio.wav', 'vacio2.wav'] and len(list(mia.iterdir())) == 6, f'se ven {ver()}')
            (mia / 'risa 2.wav').write_bytes(b'D' * 901)                  # el usuario lo cambia por otro sonido
            (lib / 'Pop' / 'pop.wav').unlink()                             # y el que «ya tenía» desaparece
            esperar('risa 2.wav' in ver() and 'copia de pop.wav' in ver(), f'no vuelven: {ver()}')
            D.olvidar(mia)
            esperar(len(ver()) == 6, 'olvidar no los devuelve')
    finally:
        D._MEMO.clear()
        shutil.rmtree(casa, ignore_errors=True)


@caso('Resolve Windows')
def el_asistente_dice_el_paso_que_falta():
    """v6.13 (plan K6): cada situación de Resolve (Studio y Free) señala UN paso por arreglar, el primero, y con todo bien no pide nada."""
    import asistente_resolve as AR
    base = {'instalado': True, 'abierto': True, 'edicion': 'free', 'proyecto': 'Boda', 'conectado': False, 'modo': None, 'ocupado': False, 'api_cerrada': False,
            'scripts': True, 'scripts_viejos': False, 'mac_tienda': None, 'fallo': ''}
    casos = (({'instalado': False, 'abierto': False, 'proyecto': None}, 'instalado', None), ({'abierto': False, 'proyecto': None}, 'abierto', 'abrir'), ({'proyecto': None}, 'proyecto', 'frente'),
             ({'scripts': False}, 'scripts', 'scripts'), ({'scripts_viejos': True}, 'scripts', 'scripts'), ({'mac_tienda': 'aislado'}, 'scripts', None), ({}, 'puente', 'puente'),
             ({'conectado': True, 'modo': 'puente', 'proyecto': None}, None, None), ({'edicion': 'studio', 'api_cerrada': True}, 'ordenes', 'reconectar'),
             ({'edicion': 'studio', 'ocupado': True}, 'ordenes', 'frente'), ({'edicion': 'studio', 'fallo': 'no contestó en 10 s'}, 'ordenes', 'reconectar'),
             ({'edicion': 'studio', 'conectado': True, 'modo': 'mcp'}, None, None), ({'edicion': 'studio', 'conectado': True, 'modo': 'mcp', 'proyecto': None}, 'proyecto', 'frente'),
             ({'edicion': 'desconocida', 'abierto': False, 'proyecto': None}, 'abierto', 'abrir'))
    for cambios, clave, accion in casos:
        d = {**base, **cambios}
        lista = AR.pasos(d)
        mal = [p for p in lista if p.estado == 'mal']
        esperar([p.clave for p in mal] == ([clave] if clave else []), f'{cambios}: falta {[p.clave for p in mal]}')
        esperar(not mal or (mal[0].accion == accion and (mal[0].ayuda or mal[0].boton)), f'{cambios}: {mal}')          # v6.15: si el botón ya lo dice, sin frase
        esperar(AR.listo(lista) is (clave is None) and AR.resumen(d, lista), f'{cambios}: resumen')
        esperar(('puente' in [p.clave for p in lista]) is (d['edicion'] != 'studio'), f'{cambios}: a Studio no se le pide el Puente')


@caso('Resolve Windows')
def el_punto_de_resolve_va_en_verde_si_esta_instalado():
    """v6.15 (el usuario, con el punto en ámbar por tener Resolve cerrado: «debe de estar en verde porque sí está instalado»): cerrado o recién abierto = verde, que GO lo
    abre y se conecta solo; ámbar, solo si de verdad falta algo; rojo, sin el programa. Lo que dice el punto y lo que hace GO salen de los mismos datos."""
    import apariencias
    import colocacion
    import colorsys
    import resolve_bridge as B
    import resolve_mcp
    import vestido
    mcp = {'conectado': False, 'mcp': True, 'motivo': 'Resolve está cerrado', 'version': '21.2.2.7', 'producto': 'DaVinci Resolve Studio', 'mudo': False}
    sin, base = {'conectado': False, 'mcp': False}, dict(modo='manual', proceso=False, instalado=True, programa=True, scripts=(14, 14), edicion='studio')
    casos = (('Studio 21 cerrado', dict(mcp=mcp), 'ok', True), ('sin saludar aún', dict(mcp=dict(mcp, version=None, producto=None)), 'ok', True),
             ('se comprobó y no contesta', dict(mcp=dict(mcp, mudo=True)), 'aviso', True), ('recién abierto', dict(mcp=mcp, proceso=True), 'ok', True),
             ('abierto y mudo', dict(mcp=mcp, proceso=True, tarda=True), 'aviso', True), ('conectado', dict(mcp=dict(mcp, conectado=True), proceso=True, modo='mcp'), 'ok', True),
             ('Studio 20 cerrado', dict(mcp=sin), 'ok', False), ('Free 20 cerrado', dict(mcp=sin, edicion='free'), 'ok', True),
             ('Free 20 sin scripts', dict(mcp=sin, edicion='free', scripts=(0, 14)), 'aviso', False), ('Free 20 abierto', dict(mcp=sin, edicion='free', proceso=True), 'ok', True),
             ('Free 20 con el Puente', dict(mcp=sin, edicion='free', proceso=True, modo='puente'), 'ok', True),
             ('sin instalar', dict(mcp=sin, edicion='desconocida', instalado=False, programa=False, scripts=(0, 14)), 'error', False),
             ('desinstalado, con su carpeta de ajustes', dict(mcp=sin, programa=False), 'error', False))
    for nombre, cambios, tono, listo in casos:
        d = {**base, **cambios}
        punto, go = colocacion.punto_de_conexion(d), colocacion.detectar_resolve(d)
        esperar(punto[0] == tono and punto[1] and punto[2], f'{nombre}: {punto}')
        esperar(go['listo'] is listo, f'{nombre}: GO dice {go}')
    # la vigilancia: 90 s de margen al abrirse, un solo aviso al pasarlos y se borra al conectar
    hay = {'conectado': False}
    with parches((colocacion, 'resolve_en_proceso', lambda: True), (colocacion, 'pids_resolve', lambda: [1]), (resolve_mcp, 'ruta_exe', lambda: None), (B, 'es_studio', lambda: True),
                 (B, 'puente_activo', lambda *a, **k: False), (B, '_puente_en_pausa', lambda *a, **k: False), (B, 'disponible', lambda pasivo=False: hay['conectado']),
                 (B, '_AUTO', dict(B._AUTO, ultimo=None, sin_contestar=0.0))):
        visto = [(B.asegurar_conexion()['cambio'], B.tarda_en_contestar()) for _ in range(2)]
        B._AUTO['sin_contestar'] -= B.ESPERA_AL_ABRIR_S + 1
        visto += [(B.asegurar_conexion()['cambio'], B.tarda_en_contestar()) for _ in range(2)]
        hay['conectado'] = True
        visto.append((B.asegurar_conexion()['cambio'], B.tarda_en_contestar()))
    esperar(visto == [(True, False), (False, False), (True, True), (False, True), (True, False)], f'la vigilancia: {visto}')
    # verde de verdad y que se vea, en las 13 (AP.bien es turquesa, durazno o ámbar en siete)
    for a in apariencias.TODAS.values():
        for fondo in filter(None, (a.panel, '#1A1D2B', '#E9E4DA')):
            c = vestido.color_de_estado('ok', fondo)
            tono = colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))[0] * 360
            esperar(120 <= tono <= 165 and apariencias.contraste(c, fondo) >= 2.9, f'{a.clave}: {c} sobre {fondo} (tono {tono:.0f}°)')


@caso('Resolve Windows')
def un_efecto_puesto_a_mano_llega_al_timeline():
    """v6.13 (plan C16): «Poner efecto aquí» sale en su palabra aunque los efectos automáticos estén apagados, sin tocar el movimiento del video, y al
    quitarlo se va del timeline. Con el colocar_efectos.py de verdad sobre un Resolve falso."""
    import contextlib
    import io
    import efectos_a_mano as EM
    import efectos_visuales as EV
    import resolve_falso as RF
    import resolve_mcp
    M = principal()
    pal = [{'word': 'hola', 'start': 0.5, 'end': 0.9}, {'word': 'mira', 'start': 2.0, 'end': 2.4, 'efecto': {'tipo': 'corte', 'asset': 'destello'}},
           {'word': 'esto', 'start': 2.5, 'end': 3.0, 'efecto': {'tipo': 'corte', 'asset': 'fuga_de_luz'}}, {'word': 'aquí', 'start': 6.0, 'end': 6.5, 'efecto': {'tipo': 'corte', 'asset': 'fuga_de_luz'}},
           {'word': 'ya', 'start': 8.0, 'end': 8.2, 'efecto': {'tipo': 'propio', 'asset': 'borrado'}}]
    evs = EM.eventos(pal)
    esperar([(e['asset'], e['ini']) for e in evs] == [('destello', 1.95), ('fuga_de_luz', 5.95)], f'{evs}')        # el de «esto» se montaría con el anterior
    auto = {'eventos': [{'tipo': 'corte', 'ini': 2.3, 'asset': 'destello'}, {'tipo': 'corte', 'ini': 9.0, 'asset': 'destello'}, {'tipo': 'v1', 'ini': 0.0}], 'video': 'v.mp4'}
    mez = EM.con_los_de_mano(auto, pal, 'v.mp4')
    esperar(sorted(e['ini'] for e in mez['eventos'] if e['tipo'] == 'corte') == [1.95, 5.95, 9.0] and len(auto['eventos']) == 3 and not mez.get('_sin_v1'), f'{mez}')
    esperar(EM.con_los_de_mano(auto, pal[:1], 'v.mp4') is auto and EM.con_los_de_mano(None, pal[:1], '') is None, 'sin efectos a mano, el plan de siempre')
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_mano_'))
    try:
        tl = RF.Timeline()
        mp = RF.MediaPool(tl)
        proyecto = RF.Proyecto(tl, mp)
        resolve = RF.Resolve(proyecto)

        def correr(script, timeout=0):
            spec = importlib.util.spec_from_file_location('cc_colocar_mano', str(script))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.RUTA_JSON, mod.resolve, mod.project = str(casa / 'plan.json'), resolve, proyecto
            with contextlib.redirect_stdout(io.StringIO()):
                mod.main()
            return True, 'ok'
        info = lambda codigo, timeout=0: (True, {'timeline': 'x', 'ancho': 1080, 'alto': 1920, 'fps': 30.0, 'inicio': tl.GetStartFrame()}, None) if codigo is EV._INFO_TIMELINE else (True, [], None)
        app = types.SimpleNamespace(_efectos_plan=None, video_var=types.SimpleNamespace(get=lambda: str(casa / 'v.mp4')), msg_queue=types.SimpleNamespace(put=lambda x: None), _offset_frames=lambda: 0)
        app._con_efectos_a_mano = lambda p, v: M.SubtitleApp._con_efectos_a_mano(app, p, v)
        con_marcas = lambda ps: (M, 'cargar_marcas', lambda *a, **k: (ps, [None] * len(ps)))
        base = ((EV, 'PLAN_JSON', casa / 'plan.json'), (resolve_mcp, 'ruta_exe', lambda: 'x'), (resolve_mcp, 'script', info), (resolve_mcp, 'ejecutar_py', correr),
                (EV, 'comps_de_v1', lambda *a, **k: esperar(False, 'toca el movimiento del video')))
        fx = lambda: sorted((tl.GetTrackName('video', x.pista), x.ini - tl.GetStartFrame()) for x in tl.items if x.tipo == 'video' and tl.GetTrackName('video', x.pista).startswith('FX'))
        with parches(*base, con_marcas(pal)):
            M.SubtitleApp._colocar_efectos(app)
            esperar([i for _p, i in fx()] == [43, 163], f'en el timeline: {fx()}')            # (el fogonazo tiene su pico a los 15 fotogramas: cae en la palabra)
            M.SubtitleApp._colocar_efectos(app)
            esperar(len(fx()) == 2, f'al repetir se apilan: {fx()}')
        with parches(*base, con_marcas(pal[:1])):
            M.SubtitleApp._colocar_efectos(app)
            esperar(fx() == [], f'al quitarlos se quedan: {fx()}')
            esperar(M.SubtitleApp._colocar_efectos(app) == '', 'sin nada que hacer vuelve a llamar a Resolve')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Interfaz')
def reglas_de_sonido_del_usuario():
    """v6.13 (plan S9): palabras por idioma, frases, comodín, patrón y prioridad, por el motor de sonido de GO (sonido_skill)."""
    import sfx_mis_reglas as R
    si = lambda lista, texto, **k: R.cumple(lista if isinstance(lista, dict) else {'': [lista]}, texto.split()[0], {'desde_aqui': texto, **k})
    for entrada, texto, vale in (('oferta', '¡Oferta! solo hoy', True), ('oferta', 'ofertas de hoy', False), ('vend*', 'vendimos mucho', True), ('vend*', 'revender', False),
                                 ('gratis hoy', 'Gratis, hoy mismo', True), ('gratis hoy', 'gratis mañana', False), (r'/\d+ ?(%|pesos)/', '50% más', True), (r'/\d+ ?(%|pesos)/', 'son 50 pesos', False)):
        esperar(si(entrada, texto) is vale, f'{entrada} | {texto}')
    listas = {'es': ['hola'], 'en': ['hello'], '': ['wow']}
    esperar((si(listas, 'hello', idioma='es'), si(listas, 'hello', idioma='en'), si(listas, 'hello'), si(listas, 'wow', idioma='es')) == (False, True, True, True), 'listas por idioma')
    for malo in ('/(a+)+b/', '/((a+)b)+/', '/(a|a)*/', '/(a?){30}a/', '/[/', '/.*/', '***', '¿?'):
        esperar(R.problema(malo), f'deja pasar {malo}')
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_reglas_'))
    try:
        import sonido_skill as SK
        with parches((R, 'ARCHIVO', casa / 'mis.json')):
            mia = lambda i, p, pr, s: R.normalizar({'id': f'mia_{i}', 'palabras': {'': [p]}, 'prioridad': pr, 'sonido': s})
            for r in (mia(1, 'luna', 'baja', 'ding'), mia(2, 'dinero', 'normal', 'error'), mia(3, 'boom', 'alta', 'impacto'), mia(4, 'dinero', 'baja', 'pop')):
                R.guardar(r)
            esperar(len(R.leer()) == 4 and R.normalizar({'id': 'mia_9', 'palabras': {'': []}}) is None and R.normalizar({'id': 'x', 'palabras': {'': ['a']}}) is None, f'{R.leer()}')
            pal = [{'word': w, 'start': k * 2.0, 'end': k * 2.0 + 0.4} for k, w in enumerate(('luna', 'dinero', 'boom', 'luna', 'nada'))]
            mios = R.eventos(pal, 'es')
            esperar([(e['segundo'], e['pool_mia']) for e in mios] == [(0.0, 'ding'), (2.0, 'error'), (4.0, 'impacto'), (6.0, 'ding')], f'{mios}')
            auto = [{'segundo': t, 'tipo': 'texto_grande', 'detalle': 'Estilo 1', 'fuerza': 9} for t in (0.05, 2.05, 4.05, 8.0)]
            sale = [(e['segundo'], e['tipo'], e['pool']) for e in SK.elegir(auto + mios, 'dinamico')]
            esperar(sale == [(0.05, 'texto_grande', 'pop'), (2.0, 'mia', 'error'), (4.0, 'mia', 'impacto'), (6.0, 'mia', 'ding'), (8.0, 'texto_grande', 'pop')], f'suenan {sale}')
            R.quitar('mia_3')
            esperar([r['id'] for r in R.leer()] == ['mia_1', 'mia_2', 'mia_4'], 'quitar')
            esperar(all(p in SK.POOLS for p, _n in R.SONIDOS), 'un sonido de la lista no existe en el motor')
        # S13: dos archivos con el mismo audio no cuentan como dos variantes
        (casa / 'a.wav').write_bytes(b'A' * 500)
        (casa / 'b.wav').write_bytes(b'A' * 500)
        (casa / 'c.wav').write_bytes(b'C' * 500)
        esperar(SK._sin_iguales(['b.wav', 'a.wav', 'c.wav'], casa) == ['b.wav', 'c.wav'], 'variantes repetidas')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Estilos')
def el_estilo_2_ensena_la_cifra_entera():
    """v6.13: «430 mil dólares» salía «$1,000», «noventa y nueve pesos» «$9» y «doscientos cincuenta dólares» «$50» en la palabra grande."""
    import guion_planificador as G
    malos = []
    for dicho, espera in (('Gané 430 mil dólares en un año', '$430,000'), ('Son noventa y nueve pesos nada más', '$99'), ('Invertí doscientos cincuenta dólares', '$250'),
                          ('Tengo treinta y cinco años', '35'), ('Tres mil quinientos quetzales al mes', 'Q3,500'), ('Cuesta 50 dólares hoy', '$50'), ('fue del 7,5% exacto', '7.5%'),
                          ('Vale $9.99 al mes', '$9.99'), ('ninety nine percent of you', '99%'), ('Dos millones de dólares', '$2,000,000'),
                          ('El iPhone 15 es caro', None), ('Tardé 3 días en hacerlo', None), ('en 2026 todo cambia', None), ('nació en dos mil veintiséis', None), ('un anillo de 24k', None)):
        pal = G._preparar([{'word': w, 'start': k * 0.4, 'end': k * 0.4 + 0.33} for k, w in enumerate(dicho.split())])
        import tipo_planificador as TP
        hay = [t for t, _g in G.cifras(TP.pegar_sueltas(pal, saltar=G.cantidades_sueltas(pal))).values()]
        if hay != ([espera] if espera else []):
            malos.append(f'{dicho}: {hay}')
    esperar(not malos, ' · '.join(malos))


@caso('GO')
def el_estilo_7_tiene_sonidos_y_los_motions_no_suenan_dos_veces():
    """v6.13: los captions del Estilo 7 (una línea, sin palabra clave) quedaban en silencio; y la PRO repetía cada motion que la biblioteca ya sonorizó."""
    import director_sonido as DS
    import director_sonido_estado as E
    import director_sonido_sfx as SFX
    import sonido_skill as SK
    import wave
    bloques = [{'start': k * 1.6, 'end': k * 1.6 + 1.4, 'fin_hablado': k * 1.6 + 1.3, 'lines': [{'role': 'context', 'text': f'frase numero {k}'}]} for k in range(12)]
    palabras = [{'word': w, 'start': b['start'] + j * 0.4, 'end': b['start'] + j * 0.4 + 0.3} for b in bloques for j, w in enumerate(b['lines'][0]['text'].split())]
    def suenan(pack):
        return [e['tipo'] for e in SK.elegir(SK.etiquetas_de_go({'pack': pack, 'bloques': bloques, 'palabras': palabras}), SK.estilo_de_pack(pack))]
    esperar(len(suenan('Tema7')) >= 6, f'Estilo 7: {suenan("Tema7")}')
    esperar(set(suenan('VIRAL')) <= {'texto_chico'}, f'el Estilo 3 no tenía que cambiar: {suenan("VIRAL")}')
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_pro_'))
    try:
        with wave.open(str(casa / 'a.wav'), 'wb') as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(48000)
            w.writeframes(b'\x00\x40' * 4800 + b'\x00\x00' * 4800)
        sonidos = [{'archivo': str(casa / 'a.wav'), 'ini': int(t * 30), 'pista': 'PRO-UI', 'que': 'tarjeta'} for t in (5.3, 12.2, 16.0)]
        estado = {'sonido_skill': {'estilo': 'dinamico', 'filas': [{'visual': 5.0, 'por_que': 'PRO: tarjeta'}, {'visual': 12.0, 'por_que': 'PRO: tarjeta'}, {'visual': 14.0, 'por_que': 'caption «x»'}]}}
        def quedan(est):
            hechos = []
            with parches((E, 'cargar', lambda v: json.loads(json.dumps(est))), (E, 'guardar', lambda *a, **k: None), (E, 'carpeta_de', lambda v: casa),
                         (SFX, 'fabricar', lambda d, *a, **k: hechos.extend(round(e['ancla']) for e in d['eventos']) or {'eventos': [], 'puestos': []})):
                DS.redisenar_pro({'video': 'x.mp4'}, sonidos)
            return sorted(hechos)
        esperar(quedan(estado) == [16], f'con la biblioteca: {quedan(estado)} (5 y 12 ya sonaban)')
        esperar(quedan({}) == [5, 12, 16], f'sin ella, como siempre: {quedan({})}')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Estilos')
def motions_completo_no_inventa_datos_ni_ensena_articulos():
    """v6.13: «Nos vemos pronto» sacaba a pantalla completa una cuenta atrás de 03 días 12 h 45 min, «En lugar de…» un mapa con «Cómo llegar» y un
    video en francés la lista «Vous / Avez / Cette»."""
    import motions_completo as M
    malos = []
    def escena(idioma, dicho):
        w = [{'texto': x, 't0': k * 0.45, 't1': k * 0.45 + 0.4, 'ini': k * 0.45, 'fin': k * 0.45 + 0.4, 'start': k * 0.45, 'end': k * 0.45 + 0.4} for k, x in enumerate(dicho.split())]
        p = M.planificar([{'palabras': w, 't0': 0.0, 't1': len(w) * 0.45, 'ini': 0.0, 'fin': len(w) * 0.45}], len(w) * 0.45 + 1, idioma=idioma, ia=False)
        return json.dumps(p['escenas'][:1], ensure_ascii=False, default=str)
    for idioma, dicho, si, no in (('es', 'Nos vemos pronto amigos', '', '"cuenta"'), ('es', 'Quedan 500 cupos nada más', '500', '"cuenta"'), ('es', 'Quedan 5 días para la boda', '["05", "00", "00"]', ''),
                                  ('es', 'Faltan dos semanas para el estreno', '["14", "00", "00"]', ''), ('es', 'En lugar de gastar tu dinero', '', '"lugar"'), ('es', 'El mejor lugar de la ciudad', '"lugar"', ''),
                                  ('es', 'La gasolina sube otra vez', '', 'clips'), ('es', 'Mándame los clips y las fotos', '47 clips', ''), ('en', 'You may think this is easy', '', 'MAY'), ('en', 'We launch on May 12', '"fecha"', ''),
                                  ('en', 'I live in a small town', '', '"rec"'), ('en', 'The event takes place in Madrid', '"lugar"', ''), ('en', 'Our plans start at the end of summer', 'Option C', 'Opción'),
                                  ('fr', 'Vous avez besoin de cette méthode dans votre vie', 'Méthode', 'Vous'), ('pt', 'Trabalho nisso há 10 anos', ' anos', 'años'), ('es', 'Llevo 10 años editando videos', ' años', ''),
                                  ('de', 'Heute zeige ich euch wirklich diesen Trick', 'Trick', 'Euch')):
        e = escena(idioma, dicho)
        if (si and si not in e) or (no and no in e):
            malos.append(f'{dicho}: {e[:150]}')
    esperar(not malos, ' · '.join(malos))


@caso('Datos del usuario')
def la_ventana_de_tu_licencia_se_abre_activa_y_vuelve_a_activar():
    """v6.15 (visto en la revisión): al quitarle un texto a la ventana, con la licencia ACTIVA daba error al abrirla y se quedaba sin «Desactivar este
    equipo». La clave es inventada y no se toca ni la tienda ni la licencia guardada."""
    _qapp()
    import licencia
    import ventana_licencia as VL
    datos = {'cliente': 'Persona de prueba', 'correo': 'nadie@ejemplo.invalid', 'clave': 'AAAA-BBBB-CCCC-DDDD', 'usados': 1, 'limite': 2, 'ultima_ok': 1700000000}
    with parches((licencia, 'local', lambda: dict(datos)), (licencia, '_vigente', lambda *a, **k: True)):
        d = VL.DialogoLicencia(None)
    v = d.v
    try:
        esperar(d.ok and v.modo_activa and not v.b_desactivar.isHidden(), 'con la licencia activa falta «Desactivar este equipo»')
        esperar(v.fila_compra.isHidden() and v.b_prueba.isHidden(), 'con la licencia activa no se ofrece comprar ni probar')
        d._fin_refrescar(types.SimpleNamespace(ok=False, codigo=sorted(licencia.CODIGOS_DEFINITIVOS)[0], mensaje='Ya no vale', datos={}))
        esperar(not d.ok and not v.modo_activa and v.b_desactivar.isHidden() and v.txt.isEnabled(), 'si la tienda la retira, vuelve a pedir la clave')
    finally:
        v.close()
        v.deleteLater()


@caso('Datos del usuario')
def tres_dias_de_prueba_y_luego_la_licencia():
    """v6.13 (pedido: «da 3 días de prueba y luego pídeles la licencia o que lo compren»): una vez por computadora, con el programa completo, y sin
    poder reiniciarla borrando la carpeta, reinstalando, atrasando el reloj, editando el archivo o copiándolo de otro equipo."""
    import prueba_gratis as P
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_prueba_'))
    reloj, clave = [1_800_000_000.0], r'Software\CineCaptionsSimulacion%d' % os.getpid()
    dia = 86400.0
    def ahora(t):
        reloj[0] = t
        P._CACHE.update(leido=False)
    def borrar_registro():
        if sys.platform.startswith('win'):
            import winreg
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, clave)
            except OSError:
                pass
    t0 = reloj[0]
    try:
        with parches((licencia, '_carpeta', lambda: casa / 'licencia'), (P, '_CLAVE_REG', clave), (P, '_archivo_mac', lambda: casa / 'estado'), (P, 'time', types.SimpleNamespace(time=lambda: reloj[0])),
                     (licencia, 'id_equipo', lambda: equipo[0])):
            equipo = ['AAAA-BBBB-CCCC-DDDD']
            P._CACHE.update(leido=False)
            esperar(P.disponible() and not licencia.vigente() and licencia.comprobar().codigo == 'sin_licencia', 'la primera vez no se ofrece')
            esperar(P.empezar() and licencia.vigente() and licencia.comprobar().ok and licencia.comprobar().codigo == 'prueba', 'no arranca')
            licencia.exigir()                                  # el motor también la acepta
            esperar(licencia.resumen()['activa'] and '3' in licencia.resumen()['detalle'] and not P.disponible(), f'{licencia.resumen()}')
            ahora(t0 + 2.6 * dia)
            esperar(licencia.vigente() and '10' in P.cuanto_queda(), f'a los 2,6 días: {P.cuanto_queda()}')
            # trampas, con la prueba en marcha
            shutil.rmtree(casa / 'licencia')                   # borra la carpeta (o «Borrar mis datos» y reinstala)
            ahora(t0 + 2.7 * dia)
            esperar(P.estado()['usada'] and not P.disponible() and abs(P.estado()['quedan_s'] - 0.3 * dia) < 60, 'borrar la carpeta la reinicia')
            esperar((casa / 'licencia' / 'prueba.dat').exists(), 'no repone la copia borrada')
            borrar_registro()                                  # y ahora la otra copia
            ahora(t0 + 2.8 * dia)
            esperar(P.estado()['usada'] and abs(P.estado()['quedan_s'] - 0.2 * dia) < 60, 'borrar la otra copia la reinicia')
            ahora(t0 + 0.5 * dia)                              # atrasa el reloj
            esperar(not licencia.vigente() and P.estado()['reloj'], f'atrasar el reloj a una hora intermedia la alarga: {P.estado()}')
            ahora(t0 + 2.8 * dia - 1800)                       # media hora de diferencia: normal
            esperar(licencia.vigente(), 'un ajuste pequeño del reloj la corta')
            ahora(t0 + 2.85 * dia)
            esperar(licencia.vigente() and P.estado()['quedan_s'] < 0.16 * dia, 'con la fecha buena no sigue donde estaba')
            ahora(t0 - 5 * dia)
            esperar(not licencia.vigente() and P.estado()['reloj'], 'con la fecha antes de empezar sigue abierta')
            # el final
            ahora(t0 + 3 * dia + 1)
            r = licencia.comprobar()
            esperar(not licencia.vigente() and not r.ok and r.codigo == 'prueba_terminada' and not P.empezar(), f'al acabar: {r.codigo}')
            esperar(licencia.resumen()['nivel'] == 'error' and r.mensaje == licencia.mensaje_sin_licencia(), 'no pide la licencia o la compra')
            ahora(t0 + 1 * dia)
            esperar(not licencia.vigente(), 'terminada, atrasar el reloj la revive')
            # editada a mano, o copiada a otra computadora
            f = casa / 'licencia' / 'prueba.dat'
            d = json.loads(f.read_text(encoding='utf-8'))
            d['datos']['inicio'] = t0 + 2.9 * dia
            f.write_text(json.dumps(d), encoding='utf-8')
            borrar_registro()
            ahora(t0 + 3 * dia)
            esperar(not licencia.vigente() and not P.disponible(), 'editar el archivo da otra prueba')
            # una licencia de verdad manda siempre, y con ella no se ofrece
            licencia._guardar({'plataforma': 'cinecaptions', 'clave': 'CC-AAAA-BBBB-CCCC-DDDD', 'equipo': equipo[0], 'ultima_ok': time.time()}, en_linea=True)
            esperar(licencia.vigente() and licencia.resumen()['hay_clave'] and not P.disponible(), 'la licencia deja de valer')
    finally:
        borrar_registro()
        P._CACHE.update(leido=False)
        shutil.rmtree(casa, ignore_errors=True)


@caso('GO')
def repetir_go_no_repite_el_trabajo_pesado():
    """v6.13: el diccionario buscaba cada palabra desconocida en CADA aparición (56 s de más con 8,7 min de voz) y, con la PRO, cada GO volvía a leer el
    video entero para buscar los cortes (~114 s con 10 min en 4K)."""
    import cortes_cache as C
    import efectos_visuales as E
    import emojis_conceptos as EC
    import ortografia as O
    buscadas = []
    dic = types.SimpleNamespace(candidates=lambda p: buscadas.append(p) or set(), word_frequency={})
    with parches((O, '_corrector', lambda i: dic), (O, 'revisar', lambda ps, i: set(range(len(ps)))), (O, '_por_clave', lambda c: {}), (O, '_variante_que_suena_igual', lambda b, i: 'réels' if b == 'reels' else None), (O, '_MEJORES', {})):
        r = O.corregir_fonetico([{'word': w} for w in ('reels', 'Reels,', 'hook', 'REELS', 'hook')], 'es')
    esperar(buscadas == ['reels', 'hook'], f'buscó {buscadas}')
    esperar(r == {0: 'réels', 1: 'Réels,', 3: 'RÉELS'}, f'cada aparición, con su caso y sus signos: {r}')
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_cortes_'))
    leidos = []
    try:
        v = casa / 'v.mp4'
        v.write_bytes(b'x' * 100)
        hasta = [10.0]
        def lee(video, por_fotograma=None, **k):
            leidos.append(1)
            por_fotograma(None, hasta[0])
            return [(3.0, 40.0)]
        with parches((C, 'CARPETA', casa / 'cache'), (E, 'detectar_cortes', lee), (E, 'duracion_video', lambda x: 10.5)):
            esperar(C.cortes(v) == C.cortes(v) == [(3.0, 40.0)] and len(leidos) == 1, f'leyó el video {len(leidos)} veces')
            os.utime(v, (1, 1))
            hasta[0] = 4.0                             # el video cambió, y esta vez la lectura se corta a mitad
            C.cortes(v), C.cortes(v)
            esperar(len(leidos) == 3, 'guardó una lista a medias')
    finally:
        shutil.rmtree(casa, ignore_errors=True)
    malos = {w: EC.concepto(w) for w in ('preciosa', 'plátano', 'comercio', 'placer', 'bolsa', 'Date', 'cuento') if EC.concepto(w)}
    esperar(not malos and EC.concepto('precios') == 'money_bag' and EC.concepto('festivales') == EC.concepto('festival'), f'emojis de otra palabra: {malos}')


@caso('Estilos')
def decir_mensaje_no_borra_los_motions_del_final():
    """v6.13: «mensaje», «compra» o «entre» pasado el 55 % del video creaban una ficha final que quitaba todo lo de después y que luego no salía."""
    import edicion_pro_planificador as PL
    base = 'Hoy vamos a hablar de cómo ganar más dinero con tu proyecto. La gente cree que necesita suerte. Empezamos con tres pasos sencillos. Primero ahorra el 10% de lo que ganas. Después invierte en ti. '
    ps = (base + 'Mi mensaje es simple. Te doy tres razones para empezar hoy. El 80% de la gente no lo hace.').split()
    w = [{'word': x, 'start': k * 0.4, 'end': k * 0.4 + 0.33} for k, x in enumerate(ps)]
    def tarde(texto=None, **kw):
        return [p['pieza'] for p in PL.planificar(texto or w, len(ps) * 0.4 + 1, idioma='es', con_ia=False, **kw)['piezas'] if p['ini'] > 13]
    esperar(tarde() == ['cta'], f'con la ficha permitida, como siempre: {tarde()}')
    sin = tarde(permitido=lambda m: m != 'ograf:cta')
    esperar('cta' not in sin and 'cifra' in sin, f'sin la ficha: {sin}')
    otra = [dict(p, word='entre') if p['word'] == 'mensaje' else p for p in w]
    esperar('cta' not in tarde(otra), '«entre» en español no pide nada')


@caso('Interfaz')
def cada_emocion_con_su_estilo():
    """v6.13 (plan C14): con el reparto por emoción, cada emoción se queda con un estilo en todo el video y lo tranquilo va con el primero."""
    import emociones as E
    for texto, e in (('¿Quieres vender más?', 'pregunta'), ('Hoy vamos al centro', 'calma'), ('Me encanta esta boda hermosa', 'alegria'), ('Cuidado con este error', 'alerta'),
                     ('Son 250 invitados', 'dato'), ('¡Vamos ya!', 'fuerza'), ('perdona, te enganchas al plan', 'calma'), ('I love this', 'alegria'), ('El mal día', 'alerta'),
                     # v6.13: raíces que atrapaban otra palabra, y negaciones (pero «no cometas este error» sigue siendo un aviso)
                     ('los precios suben cada año', 'calma'), ('no tengas ganas de parar', 'calma'), ('amortizar la hipoteca', 'calma'), ('we are painting the house', 'calma'),
                     ('esto no es un problema', 'calma'), ('ya no tengo miedo', 'calma'), ("it isn't bad", 'calma'), ('hazlo sin miedo', 'calma'), ('no soy feliz', 'calma'),
                     ('No cometas este error', 'alerta'), ('no pierdas tu dinero', 'alerta'), ('que no te engañen', 'alerta'), ('Nunca te rindas', 'alerta'), ('es una casa preciosa', 'alegria'),
                     ('hemos ganado el premio', 'alegria')):
        esperar(E.emocion(texto) == e, f'{texto}: {E.emocion(texto)}')
    textos = ['Hola a todos', '¿Lista?', 'Me encanta', '¿Vienes?', 'Bien', 'Son 20']
    esperar(E.repartir(textos, 4) == [0, 1, 2, 1, 0, 3] and E.repartir(textos, 2) == [0, 1, 1, 1, 0, 1] and E.repartir(textos, 1) == [0] * 6, f'{E.repartir(textos, 4)}')
    import mezcla_planificador as MP
    looks = [p['look'] for p in MP.PRINCIPALES_CREA if p['look'].startswith('t2')][:3]
    dicho = 'Hoy vamos a preparar toda la fiesta juntos. ¿Quieres saber cómo se organiza una fiesta grande? Ahora vamos a ver la lista completa de cosas. ¿Sabes cuánto cuesta el salón de la fiesta?'
    ps = dicho.split()
    pal = [{'word': w, 'start': k * 0.4, 'end': k * 0.4 + 0.35} for k, w in enumerate(ps)]
    turnos = MP.planificar(pal, looks, 'es', fin_video=len(ps) * 0.4 + 1)
    emo = MP.planificar(pal, looks, 'es', fin_video=len(ps) * 0.4 + 1, reparto='emocion')
    esperar(json.dumps(turnos, default=str) == json.dumps(MP.planificar(pal, looks, 'es', fin_video=len(ps) * 0.4 + 1, reparto=''), default=str), 'sin pedirlo, se turnan como siempre')
    esperar(json.dumps(turnos, default=str) != json.dumps(emo, default=str), 'pedirlo no cambia nada')
    # como llega en GO: sin signos (ia_texto.sin_signos los quita antes de planificar) tiene que repartir lo mismo
    sin = [dict(p) for p in pal]
    ia_texto.sin_signos(sin)
    esperar(not any('?' in p['word'] for p in sin), 'el caso no prueba nada')
    vistos = []
    with parches((E, 'repartir', lambda textos, n: vistos.append([E.emocion(t) for t in textos]) or [0] * len(textos))):
        for q in (pal, sin):
            MP.planificar(q, looks, 'es', fin_video=len(ps) * 0.4 + 1, reparto='emocion')
    esperar('pregunta' in vistos[0] and vistos[0].count('pregunta') == vistos[1].count('pregunta'), f'en GO no ve las preguntas: {vistos}')


@caso('Datos del usuario')
def marcas_de_dos_videos_con_el_mismo_nombre_y_pack_estropeado():
    """v6.12: «bodaA/video.mp4» y «bodaB/video.mp4» comparten marcas: cada una dice de qué video es. Y un pack.json raro no vacía la lista de estilos."""
    import plantillas
    M = principal()
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_marcas_'))
    try:
        A, B = str(casa / 'bodaA' / 'video.mp4'), str(casa / 'bodaB' / 'video.mp4')
        w = [{'word': 'hola', 'start': 0.0, 'end': 0.4}]
        with parches((M, 'ruta_marcas', lambda n: casa / f'{n}.marcas.json')):
            M.guardar_marcas('video', w, [None], A)
            esperar(M.cargar_marcas('video', A) and not M.cargar_marcas('video', B), 'B recibe el texto de A')
            M.guardar_marcas('video', w, [None], B)
            esperar(M.cargar_marcas('video', B) and not M.cargar_marcas('video', A), 'lo corregido en B queda como de A')
            esperar(M.cargar_marcas('video') is not None, 'sin decir el video, como siempre')
        for nombre, texto in (('Raro', '{"nombre": "Raro", "formatos": [1]}'), ('Bueno', '{"nombre": "Bueno", "version": 2, "formatos": {}}')):
            (casa / 'packs' / nombre).mkdir(parents=True)
            (casa / 'packs' / nombre / 'pack.json').write_text(texto, encoding='utf-8')
        with parches((plantillas, 'carpeta_de_packs', lambda: casa / 'packs')):
            esperar(len(plantillas._listar_packs()) >= len(plantillas.packs_incorporados()), 'la lista de estilos quedó vacía')
            esperar(plantillas.buscar_pack('Raro') is None, 'buscar_pack debe decir que no está')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Datos del usuario', solo_windows=True)
def todo_dentro_de_la_carpeta_elegida():
    """v6.13 (pedido: «que no salga nada de esa carpeta o disco»): con la marca del instalador, datos, motores, modelos, vídeos, candados y temporales van
    dentro de la carpeta elegida; una instalación de las de antes no cambia, y una carpeta con cosas del usuario no se toca."""
    import actualizaciones
    import ubicacion as U
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_ubicacion_'))
    b, hogar, local = casa / 'Disco/CineCaptions', casa / 'usuario', casa / 'usuario/AppData/Local'
    antes, tmp_antes, avisos = dict(os.environ), tempfile.tempdir, list(U.AVISOS)
    enlaces = (hogar / 'DaVinciSubtitles', local / 'CineCaptions')
    try:
        (b / 'Programa').mkdir(parents=True)
        local.mkdir(parents=True)
        exe = b / 'Programa/CineCaptions.exe'
        exe.write_text('x')
        os.environ['LOCALAPPDATA'] = str(local)
        sys.frozen = getattr(sys, 'frozen', False)
        with parches((sys, 'frozen', True), (sys, 'executable', str(exe)), (U.Path, 'home', classmethod(lambda c: hogar))):
            U._BASE.update(v=None, leida=False)
            esperar(U.base() is None and U.preparar() is None and U.videos() is None and U.carpeta_candados() == hogar and not os.path.lexists(enlaces[0]), 'una instalación de antes cambió de sitio')
            (b / U.MARCA).write_text('{}', encoding='utf-8')
            U._BASE.update(v=None, leida=False)
            esperar(U.preparar() == b.resolve() and U.carpeta_candados() == b.resolve() / 'Datos' and U.videos() == b.resolve() / 'Videos', f'{U.base()}')
            fuera = [k for k in ('HF_HUB_CACHE', 'HF_HOME', 'TORCH_HOME', 'XDG_DATA_HOME', 'XDG_CACHE_HOME', 'NUMBA_CACHE_DIR', 'MPLCONFIGDIR', 'TEMP', 'TMP') if not os.environ.get(k, '').startswith(str(b.resolve()))]
            esperar(not fuera and tempfile.gettempdir().startswith(str(b.resolve())), f'fuera de la carpeta: {fuera} {tempfile.gettempdir()}')
            (enlaces[0] / 'preferencias.json').write_text('MIAS', encoding='utf-8')
            esperar((b / 'Datos/preferencias.json').read_text(encoding='utf-8') == 'MIAS' and all(os.path.isjunction(x) for x in enlaces), 'los enlaces no llevan a la carpeta')
            esperar(actualizaciones.donde_esta() == ['/dir=' + str(b / 'Programa')], f'la actualización iría a otro sitio: {actualizaciones.donde_esta()}')
            os.rmdir(enlaces[0])                                     # movió la carpeta a mano: el enlace apunta a otro sitio
            enlaces[0].mkdir()
            (enlaces[0] / 'suyo.txt').write_text('no tocar')
            del U.AVISOS[:]
            U.reparar_enlaces(b.resolve())
            esperar((enlaces[0] / 'suyo.txt').exists() and not os.path.isjunction(enlaces[0]) and len(U.AVISOS) == 1, f'tocó una carpeta del usuario o no avisó: {U.AVISOS}')
            viejo, nuevo = b / 'Temp/viejo.tmp', b / 'Temp/nuevo.tmp'
            for x in (viejo, nuevo):
                x.write_text('x')
            os.utime(viejo, (time.time() - 9 * 86400,) * 2)
            U.limpiar_temporales()
            esperar(nuevo.exists() and not viejo.exists(), 'los temporales')
    finally:
        os.environ.clear()
        os.environ.update(antes)
        tempfile.tempdir, U.AVISOS[:] = tmp_antes, avisos
        if sys.__dict__.get('frozen') is False:
            del sys.frozen
        U._BASE.update(v=None, leida=False)
        for x in enlaces:
            if os.path.isjunction(x):
                os.rmdir(x)
        shutil.rmtree(casa, ignore_errors=True)


@caso('Creativo')
def ajustar_tiempos_sobre_la_onda():
    """v6.13 (plan C11): mover un borde empuja a la vecina sin dejarla sin tiempo ni pasarla; con «Quitar pausas» el tiempo del video original se mueve igual y
    el audio que se enseña es el del original recortado."""
    import copy
    import numpy as np
    import tiempos_onda as T
    P = [{'word': 'a', 'start': 0.0, 'end': 1.0}, {'word': 'b', 'start': 1.0, 'end': 2.0}, {'word': 'c', 'start': 2.5, 'end': 3.0}]
    def con(f, *a):
        p = copy.deepcopy(P)
        f(p, *a)
        return [(x['start'], x['end']) for x in p]
    esperar(con(T.mover_inicio, 1, 0.6) == [(0.0, 0.6), (0.6, 2.0), (2.5, 3.0)], f'{con(T.mover_inicio, 1, 0.6)}')
    esperar(con(T.mover_inicio, 1, -5) == [(0.0, 0.05), (0.05, 2.0), (2.5, 3.0)], 'se comió a la anterior')
    esperar(con(T.mover_fin, 1, 99) == [(0.0, 1.0), (1.0, 2.95), (2.95, 3.0)], f'{con(T.mover_fin, 1, 99)}')
    esperar(con(T.mover_fin, 1, 0) == [(0.0, 1.0), (1.0, 1.05), (2.5, 3.0)], 'se quedó sin tiempo')
    esperar(con(T.mover_palabra, 1, 9) == [(0.0, 1.0), (1.5, 2.5), (2.5, 3.0)], f'{con(T.mover_palabra, 1, 9)}')
    q = [dict(P[0], src_start=0.0, src_end=1.0), dict(P[1], src_start=5.0, src_end=6.0)]            # 4 s de pausa quitados entre las dos
    T.mover_fin(q, 1, 2.2)
    esperar((q[1]['end'], q[1]['src_end']) == (2.2, 6.2), f'{q[1]}')
    esperar(T.trozos(q, 0.0, 2.2) == [(0.0, 1.0, 0.0), (1.0, 2.2, 4.0)], f'{T.trozos(q, 0.0, 2.2)}')
    v = T.picos(np.concatenate([np.zeros(1000), np.ones(1000) * 0.5]).astype(np.float32), 10)
    esperar(len(v) == 10 and v[:5].max() == 0 and v[5:].min() > 0.9 and len(T.picos(np.zeros(0), 4)) == 4, f'{v}')


@caso('Edición PRO')
def las_tiras_de_remotion_devuelven_los_mismos_clips():
    """v6.13: los clips se pintan juntos en una tira y se reparten sin recomprimir: mismos fotogramas, mismo orden y con alfa; si un trozo falla, el clip que lo
    necesitaba no se escribe (se hará suelto)."""
    import av
    import numpy as np
    import edicion_pro_tiras as T
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_tiras_'))
    try:
        pend = [{'id': f'c{i}', 'salida': casa / f'c{i}.mov', 'props': {'_dur': d, '_fps': 30, '_ancho': 64, '_alto': 64}} for i, d in enumerate((1.0, 1.5, 0.5))]
        pend.append({'id': 'op', 'salida': casa / 'op.mp4', 'opaco': True, 'props': {'_dur': 5}})
        (tira,) = T.armar(pend, casa, paralelo=2)
        esperar(tira['frames'] == 90 and [c[1:] for c in tira['clips']] == [(0, 30), (30, 45), (75, 15)] and [(z['desde'], z['hasta']) for z in tira['trozos']] == [(0, 44), (45, 89)], f'{tira}')
        esperar(T.armar(pend[2:3], casa, paralelo=2) == [], 'un clip corto no compensa la tira')
        for z in tira['trozos']:
            with av.open(z['salida'], 'w') as o:
                s = o.add_stream('prores_ks', rate=30, options={'profile': '4444'})
                s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = 64, 64, 'yuva444p10le'
                for k in range(z['desde'], z['hasta'] + 1):
                    x = np.full((64, 64, 4), 128, np.uint8)
                    x[..., :3] = k * 2
                    for p in s.encode(av.VideoFrame.from_ndarray(x, format='rgba')):
                        o.mux(p)
                for p in s.encode():
                    o.mux(p)
        esperar(T._cortar(tira, {tira['trozos'][0]['salida']}) == [str(casa / 'c0.mov')] and not (casa / 'c1.mov').exists(), 'escribió un clip a medias')
        esperar(len(T._cortar(tira, {z['salida'] for z in tira['trozos']})) == 3, 'faltan clips')
        for salida, desde, n in tira['clips']:
            with av.open(salida) as c:
                st = c.streams.video[0]
                f = [x.to_ndarray(format='rgba')[32, 32] for x in c.decode(st)]
                esperar(st.codec_context.pix_fmt.startswith('yuva444') and len(f) == n and all(abs(int(x[0]) - (desde + i) * 2) <= 3 and abs(int(x[3]) - 128) <= 3 for i, x in enumerate(f)), f'{salida}: {len(f)} {f[:2]}')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Estilos')
def estilos_a_7_palabras_por_segundo_sin_retraso():
    """v6.14: a ~7 palabras por segundo el retraso se sumaba bloque tras bloque (Estilo 3: 4,3 s tarde; 7: 2,5 s; 5, 8 y 9: 1,2 s). Ningún bloque entra
    más de 0,45 s después de su primera palabra, y el corte seco del Estilo 7 no deja su bloque encima del siguiente (sin_cola)."""
    import linea_planificador as LP
    texto = ('Mira lo que pasa cuando grabas todos los días sin parar y publicas cada video a la misma hora porque la gente te empieza a buscar y entonces '
             'vendes mucho más sin gastar ni un solo quetzal en anuncios de verdad y si además le pones subtítulos bonitos la gente se queda hasta el final')
    pal, t = [], 0.3
    for w in texto.split():
        d = 0.0265 * max(2, len(w)) + 0.022
        pal.append({'word': w, 'start': round(t, 3), 'end': round(t + d * 0.92, 3)})
        t += d
    malas = []
    for n, modulo, extra in ((3, 'linea', {}), (5, 'tipo', {}), (7, 'linea', {'perfil': LP.ROJO}), (8, 'ambar', {}), (9, 'editorial', {})):
        cues = __import__(modulo + '_planificador').planificar(pal, idioma='es', fin_video=t + 1.0, **extra)['cues']
        dichas, peor = 0, 0.0
        for c in cues:
            peor = max(peor, c['start'] - pal[dichas]['start'])
            dichas += sum(len(str(r.get('texto') or '').split()) for r in c['runs'] if not r.get('exacto'))
        if peor > 0.45 or dichas != len(pal):
            malas.append(f'Estilo {n}: {peor:.2f} s tarde, {dichas} de {len(pal)} palabras')
        if n == 7 and not all(r.get('sin_cola') or r.get('exacto') for c in cues for r in c['runs']):
            malas.append('Estilo 7: la blanca lleva cola y pisa el bloque siguiente')
    esperar(not malas, ' | '.join(malas))


@caso('Estilos')
def estilo5_no_pierde_la_enie_ni_las_tildes():
    """v6.14: la serif de encima tapaba la virgulilla y las tildes de la palabra grande («NIÑOS» se leía «NINOS»). Su línea de base queda por encima de
    ellas; sin tildes debajo sigue mordiendo a la grande como siempre."""
    import tipo_planificador as TP
    import viral_captions as VC
    f = VC._fuente(TP.GRANDE, 100)
    for arriba, grande, letra in (('para todos los', 'NIÑOS', 'Ñ'), ('es muy', 'FÁCIL', 'Á'), ('el secreto para', 'VENDER', '')):
        s, g = TP.maquetar([(arriba, 's'), (grande, 'g')], 1080, 1920)
        em = g['cap'] / TP.CAP[TP.GRANDE]
        base_serif, techo = s['arriba'] + s['cap'], g['abajo'] - em * (-f.getbbox(letra, anchor='ls')[1] / 100.0 if letra else TP.CAP[TP.GRANDE])
        if letra:
            esperar(base_serif <= techo + 2, f'«{arriba}» baja {base_serif - techo:.0f} px dentro de la «{letra}» de {grande}')
        else:
            esperar(base_serif > techo + 5, f'la serif ya no muerde a {grande}')


@caso('Estilos')
def estilos_4_8_y_9_en_horizontal_como_el_mp4():
    """v6.14: en un timeline 16:9 de Resolve salían a 1/2,4 del tamaño del MP4 (el 8, a 22 px de letra en 1080p: no se leía)."""
    import ambar_planificador, editorial_planificador, pila_planificador
    import render_sin_resolve as RSR
    pal, s = _dicho('Hoy vendemos autos'), RSR.encaje(1920, 1080)[0]
    for n, plan in ((4, pila_planificador), (8, ambar_planificador), (9, editorial_planificador)):
        def letra(ancho, alto):
            return max(r['size'] for c in plan.planificar(pal, idioma='es', ancho_tl=ancho, alto_tl=alto)['cues'] for r in c['runs']) * ancho
        esperar(0.85 < letra(1920, 1080) / (letra(1080, 1920) * s) < 1.2, f'Estilo {n}: {letra(1920, 1080) / (letra(1080, 1920) * s):.2f} veces la letra del MP4')


@caso('Estilos')
def otro_alfabeto_lleva_letra_suplente():
    """v6.14: en ruso las letras de los Estilos 1, 2, 3, 5, 6, 7 y 9 no tienen esos signos y el MP4 enseñaba cuadritos. Con texto latino, la de siempre."""
    import fuentes_sistema as FS
    try:
        FS.fijar_alfabeto('Hoy, ¿qué tal el jalapeño?')
        esperar(FS.ALFABETO == '' and 'anton' in str(FS.ruta_de_fuente('Anton', 'Regular')).lower(), 'cambió la letra de un texto en español')
        FS.fijar_alfabeto('Сегодня я покажу вам секрет')
        for par in (('Anton', 'Regular'), ('Barlow Semi Condensed', 'Bold'), ('DM Serif Text', 'Italic'), ('Poppins', 'Light')):
            codigos = FS._codigos_de_cmap(FS.ruta_de_fuente(*par)) or ()
            esperar(all(ord(c) in codigos for c in 'СегодняПОКАЖУ'), f'{par[0]}: cuadritos en ruso')
    finally:
        FS.fijar_alfabeto('')


@caso('Estilos')
def estilo2_el_remate_tras_una_linea_corta_no_encoge():
    """v6.14: la pastilla (Amro 3) no tiene su ancho medido, así que su mínimo era 0 y «y / Listo» salía a la quinta parte (zoom 0,18). Y en el MP4 es la
    pastilla dorada de Resolve, con su texto tal cual, no «LISTO» naranja."""
    import guion_captions as GC
    import guion_editor
    import render_temas as RT
    pal = _dicho('Hoy te enseño el secreto para vender más autos en Guatemala. Es muy fácil: primero grabas el video, después publicas, y listo.')
    cues = guion_editor.planear([dict(w) for w in pal], None, 'Referencia', ancla='medio', fin_video=pal[-1]['end'] + 1, idioma='es', automatico=True)['cues']
    pastillas = [r for c in cues for r in c['runs'] if r.get('rol') == 'main' and r.get('estilo') == 3]
    ancho = GC.construir_cues([{'t0': 0, 't1': 1, 'estilo': 3, 'lineas': [('M', [('Listo', 0.0, 3)], 0.5, 0.5, GC.ancho_aprox('Listo', 3) / 1080.0)]}])[0]['runs'][0]
    esperar(pastillas, 'la frase ya no lleva pastilla: cambiar la del caso')
    esperar(all(float(r.get('zoom') or 1.0) > 0.85 for r in pastillas + [ancho] if len(r['texto']) <= 6), f'encogida: {pastillas}')
    sp = RT._elemento_guion({'pack': 'Referencia'}, {'estilo': 3}, dict(ancho, rol='main', estilo=3), 1.0)[0]
    esperar(sp.espec['txt'] == 'Listo' and sp.espec['caja'] and sp.espec['em'] > 100, f'sin su pastilla: {sp.espec["txt"]} {sp.espec["em"]:.0f} px')


@caso('Estilos')
def los_9_estilos_en_cuadrado_4_5_y_horizontal():
    """v6.14: en un timeline cuadrado de Resolve los 9 estilos caían al «diseño de siempre», y en 16:9 los 1, 2, 5 y 6. Con las funciones de verdad de la
    app: cada uno escribe SUS bloques, dentro del cuadro, sin las piezas que solo valen en 9:16, y queda anotado en el Registro. En vertical, igual."""
    from unittest import mock
    import kinetic_captions as KC
    import plantillas
    M, casa, notas = principal(), pathlib.Path(tempfile.mkdtemp(prefix='cc_formato_')), []
    pal = _dicho('Mañana vendimos $1,250,000 dólares nuevos. Es muy fácil: después publicas el video, y listo.')

    def generar(pack, ancho, alto):
        app = mock.MagicMock(_go_sin_resolve=False, _un_clic=True, _ancho_timeline=ancho, _alto_timeline=alto, _kitneon=None)
        app._formato_forzado.return_value, app._fin_video.return_value, app._emojis_permitidos.return_value = None, pal[-1]['end'] + 1, False
        app._formato_en_juego.return_value = plantillas.formato_de(ancho, alto)
        app._offset_frames.return_value, app._con_pack_personalizado.side_effect = 0, lambda _p, pista: pista
        app._encajar_en_el_timeline.side_effect = lambda *a: M.SubtitleApp._encajar_en_el_timeline(app, *a)
        p = plantillas.buscar_pack(pack)
        quien = M.SubtitleApp._generar_con_guion if pack in ('Referencia', 'Tema6') else M.SubtitleApp._generar_con_kinetic
        hecho = quien(app, p, [dict(w) for w in pal], None, {}, 'prueba', 'es', lambda *_a: None)
        esperar(hecho, f'{pack} en {ancho}×{alto}: el diseño de siempre')
        return json.loads(pathlib.Path(hecho[1]['data_path']).read_text(encoding='utf-8'))['cues']
    try:
        cambiadas = ''
        with parches((M.st, 'SHARED_FOLDER', casa), (M.registro, 'info', lambda t, *_a, **_k: notas.append(t)), (sys, 'stdout', io.StringIO())):
            for pack in ('Kinetic', 'Referencia', 'VIRAL', 'Tema4', 'Tema5', 'Tema6', 'Tema7', 'Tema8', 'Tema9'):
                encaja = pack in ('Kinetic', 'Referencia', 'Tema5', 'Tema6')
                notas.clear()
                if pack == 'Tema5':
                    generar(pack, 1080, 1920)
                    esperar(not notas, f'{pack}: tocó el vertical')
                for ancho, alto in ((1080, 1080), (1920, 1080)) + (((1080, 1350),) if pack == 'Referencia' else ()) if encaja else ((1080, 1080),):
                    notas.clear()
                    cues = generar(pack, ancho, alto)
                    esperar(len(notas) == (1 if encaja else 0), f'{pack} en {ancho}×{alto}: {len(notas)} notas en el Registro')
                    cambiadas += ''.join(notas)
                    for r in (r for c in cues for r in c['runs']):
                        k = str(r.get('k') or '')
                        esperar(0.02 < r['x'] < 0.98 and 0.05 < r['y'] < 0.98, f'{pack} en {ancho}×{alto}: «{r.get("texto")}» en {r["x"]:.2f}, {r["y"]:.2f}')
                        esperar(not k.startswith('k tape') and r.get('estilo') not in (3, 6, 7, 8), f'{pack} en {ancho}×{alto}: pieza solo vertical ({k or r.get("estilo")})')
                        if k.startswith('k hero') and ancho == 1920:
                            letra = r['size'] * KC.K_PX * ancho / 1080.0
                            esperar(60 < letra < 420, f'Estilo 1 horizontal: letra de {letra:.0f} px')
                    for c in cues:
                        esperar(not isinstance(c.get('caja'), list) or len(c['caja']) != 2 or 0.0 <= c['caja'][0] < c['caja'][1] <= 1.0, f'{pack}: caja {c.get("caja")}')
        esperar('pegatinas' in cambiadas and 'remates' in cambiadas, 'la frase ya no lleva pegatina o remate: cambiar la del caso')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Premiere')
def premiere_estilo5_la_serif_se_lee_sobre_la_grande():
    """v6.14: la serif blanca iba sin el hueco que hacen Resolve y el MP4, y además debajo de la grande (el orden de la lista es el de apilado)."""
    import premiere_textos as PT
    linea = {'par': ('DM Serif Text', 'Italic'), 'em': 90.0, 'rx': 0.0, 'ry': 0.0, 't': 0.0, 'ancho': 300.0, 'pasos': []}
    capa = {'x': 0, 'y': 0, 't0': 0.0, 't1': 1.0, 'tipo_lineas': [dict(linea, txt='más autos en', grande=False), dict(linea, txt='GUATEMALA', grande=True)]}
    with parches((PT, 'fuente_de', lambda par: ('x.ttf', 'X'))):
        abajo, encima = PT._lineas_tipo(capa, set(), 1080)
    esperar(abajo['texto'] == 'GUATEMALA' and not abajo['contorno'] and encima['contorno'] > 2, f'{abajo["texto"]} · contorno {encima["contorno"]}')


# ---------------------------------------------------------------------------------------------------------------------------------------
# v6.14: la Edición PRO fuera de Resolve (edicion_pro_fuera): Premiere Pro y el MP4 de «Video sin editores». Sin Chrome: los clips son de mentira
# ---------------------------------------------------------------------------------------------------------------------------------------
@contextlib.contextmanager
def _pro_de_mentira(con_clips=True):
    """Un video de 3 s (108×192, gris), un caption, una píldora, un emoji y Motions completo, con `aplicar` REAL y Remotion, los sonidos y la IA de mentira.
    Da (casa, video, cues, preparar, avisos): preparar(**opciones del plan) → edicion_pro_fuera.preparar."""
    import av
    import numpy as np
    import edicion_pro as EP
    import edicion_pro_fuera as FU
    import edicion_pro_remotion as RM
    import edicion_pro_sonido as PS
    import edicion_pro_persona as PE
    import edicion_pro_temas as TM
    import motions_completo as MCO
    import vigilante_pro as VG
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_pro_'))

    def video(ruta, n, color, alfa=False, audio=False):
        with av.open(str(ruta), 'w') as o:
            s = o.add_stream('prores_ks' if alfa else 'libx264', rate=30, options={'profile': '4444'} if alfa else {'crf': '10'})
            s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = 108, 192, 'yuva444p10le' if alfa else 'yuv420p'
            a = o.add_stream('aac', rate=48000, layout='stereo') if audio else None
            x = np.zeros((192, 108, 4), np.uint8)
            x[...] = color + (255,)
            if alfa:
                x[..., 3] = 0
                x[20:60, 20:90, 3] = 255
            for _k in range(n):
                for p in s.encode(av.VideoFrame.from_ndarray(x if alfa else np.ascontiguousarray(x[..., :3]), format='rgba' if alfa else 'rgb24')):
                    o.mux(p)
            for k in range(0, n * 1600 - 1024 if a else 0, 1024):
                f = av.AudioFrame.from_ndarray(np.full((2, 1024), 0.05, np.float32), format='fltp', layout='stereo')
                f.sample_rate, f.pts = 48000, k
                for p in a.encode(f):
                    o.mux(p)
            for s_ in (s, a) if a else (s,):
                for p in s_.encode():
                    o.mux(p)
        return ruta

    def remotion(trabajos, *_a, **_k):
        if not con_clips:
            return {}
        for t in trabajos:
            video(t['salida'], int(round(t['props']['_dur'] * 30)), (250, 0, 0) if t['id'] == 'AcompananteT5' else (0, 0, 250), alfa=True)
        return {str(t['salida']): True for t in trabajos}

    try:
        fuente = video(casa / 'cliente.mp4', 90, (120, 120, 120), audio=True)
        motions = video(casa / 'motions.mp4', 90, (0, 200, 0))
        tono = casa / 'pop.wav'
        with av.open(str(tono), 'w') as o:
            s = o.add_stream('pcm_s16le', rate=48000, layout='stereo')
            f = av.AudioFrame.from_ndarray(np.full((1, 9600), 3000, np.int16), format='s16', layout='stereo')
            f.sample_rate = 48000
            for p in list(s.encode(f)) + list(s.encode()):
                o.mux(p)
        cues = [{'start': 0.2, 'end': 2.8, 'caja': [0.5, 0.6], 'runs': [{'rol': 'main', 'texto': 'Hola', 'x': 0.5, 'y': 0.55, 't': 0.2}]}]
        (casa / 'cues.json').write_text(json.dumps({'cues': cues}), encoding='utf-8')
        (casa / 'manifiesto.json').write_text(json.dumps({'tracks': [{'style': 'guion', 'language': 'es', 'data_path': str(casa / 'cues.json')}]}), encoding='utf-8')
        avisos = []

        def preparar(efectos=None, **opciones):
            op = {'pro_motions_modo': 'auto', 'pro_mascara': 'no', 'pro_ia_local': False, 'pro_sonidos': True, 'pro_estilos': {}, 'pro_motions_completo': True,
                  'pro_emojis': False, '_menu': ['pildora', 'motions_completo'], **opciones}
            piezas = [{'pieza': 'acomp', 'remotion': 'AcompananteT5', 'capa': 'delante', 'ini': 0.5, 'fin': 1.5, 'valores': {'tipo': 'cifra', 'valor': '6'}},
                      {'pieza': 'escena', 'remotion': 'EscenaT5', 'capa': 'iconos', 'ini': 1.0, 'fin': 2.0, 'valores': {'tipo': 'icono'}}]
            plan = {'video': str(fuente), 'duracion': 3.0, 'idioma': 'es', 'piezas': piezas, 'opciones': op, 'emojis': True}
            return FU.preparar(plan, fuente, 108, 192, 30, 3.0, efectos)

        with parches((EP, 'CARPETA', casa / 'pro'), (EP, 'MANIFIESTO', casa / 'manifiesto.json'), (EP, 'soltar_gpu', lambda *a, **k: None),
                     (EP, '_con_ganancia', lambda ruta, db: ruta), (PE, 'disponible', lambda: False), (RM, 'renderizar', remotion), (TM, 'piezas', lambda *a, **k: []),
                     (PS, 'nivel_voz', lambda *a: -20.0), (PS, 'disenar', lambda *a, **k: [{'pista': 'PRO-TEXTURA', 'ini': 15, 'archivo': str(tono), 'dur': 0.2, 'db': 0.0}]),
                     (MCO, 'crear', lambda *a, **k: motions), (MCO, 'sonidos', lambda *a, **k: [{'pista': 'PRO-WHOOSH', 'ini': 30, 'archivo': str(tono), 'dur': 0.2, 'db': 0.0}]),
                     (VG, 'revisar_plan', lambda *a: []), (registro, 'anotar', lambda nivel, mensaje, origen='', detalle='': avisos.append((nivel, str(mensaje))))):
            yield casa, fuente, cues, preparar, avisos
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Edición PRO')
def la_pro_llega_a_premiere_y_al_mp4_con_clips_sonidos_y_motions():
    """Hasta la 6.13 GO planificaba la PRO con Premiere y con «Video sin editores» y la tiraba sin decirlo («Edición PRO: Sí» y un video solo con captions)."""
    import av
    import edicion_pro_fuera as FU
    import render_sin_resolve as RSR
    with _pro_de_mentira() as (casa, video, cues, preparar, avisos):
        pro = preparar()
        pildora = pro.clips[0]['t0']                                       # (v6.14: empieza 0,16 s antes de lo planeado, 0,5 s, para aterrizar en su palabra)
        esperar(abs(pildora - 0.34) <= 0.017 and [(c['t0'], c['encima']) for c in pro.clips[1:]] == [(1.0, True)] and not pro.clips[0]['encima'], f'clips {pro.clips}')
        esperar(pro.motions and len(pro.sonidos) == 1 and len(pro.sonidos_motions) == 1 and not pro.faltan, f'{pro.motions} {pro.sonidos} {pro.sonidos_motions} {pro.faltan}')
        r = RSR.renderizar(video, cues, salida=casa / 'cliente (CineCaptions).mp4', estilo={'tipo': 'guion', 'pack': 'Referencia'}, pro=pro)
        with av.open(r['ruta']) as c:
            cuadros = {k: f.to_ndarray(format='rgb24')[40, 50].tolist() for k, f in enumerate(c.decode(c.streams.video[0])) if k in (6, 24, 50, 80)}
        rojo, azul = [k for k, x in cuadros.items() if x[0] > x[2] + 100], [k for k, x in cuadros.items() if x[2] > x[0] + 100]
        esperar(rojo == [24] and azul == [50], f'en el MP4 cada clip sale en su sitio y a su hora: {cuadros}')
        with av.open(FU.grabar_motions(pro, video, 3.0, r['ruta'])) as c:
            esperar('(CineCaptions motions)' in c.name and c.streams.audio and c.streams.video[0].frames == 90, f'el video de motions: {c.name}')
        texto, imagen = {'t0': 0.2, 't1': 2.8, 'x': 54.0, 'y': 100.0, 'pista': 0}, {'ruta': 'caja.png', 't0': 0.2, 't1': 2.8, 'x': 54.0, 'y': 100.0, 'pista': 0}
        piezas = FU.a_premiere(pro, {'ancho': 108, 'alto': 192, 'fps': 30.0, 'duracion': 3.0, 'carpeta': str(casa / 'elementos'), 'textos': [texto], 'imagenes': [imagen],
                                     'carriles_texto': 1, 'carriles_imagen': 1}, video)
        carril = {'motions' if 'motions' in i['ruta'] else 'caja' if 'caja' in i['ruta'] else round(i['t0'], 3): i['pista'] for i in piezas['imagenes']}
        esperar(carril == {round(pildora, 3): 0, 'caja': 1, 1.0: 3, 'motions': 4} and (piezas['carriles_imagen'], piezas['carriles_texto']) == (2, 3),
                f'en Premiere: píldora, caja, texto, emoji y motions encima de todo: {carril}')      # (el carril 2 es el del texto)
        esperar(all(pathlib.Path(i['ruta']).is_file() and casa / 'elementos' in pathlib.Path(i['ruta']).parents for i in piezas['imagenes'] if i['ruta'] != 'caja.png'),
                'los clips van junto a las piezas del proyecto: la caché de la PRO se limpia sola')
        esperar(not [a for a in avisos if a[0] != 'info'], f'{avisos}')
    fuente = open(os.path.join(CODIGO, 'CineCaptions (script principal).py'), encoding='utf-8').read()
    for nombre in ('_go_grabar_video', '_go_colocar_premiere'):
        cuerpo = fuente[fuente.index(f'def {nombre}('):]
        esperar('edicion_pro_fuera.de_go(self' in cuerpo[:cuerpo.index('\n    def ', 10)], f'{nombre} no pide la Edición PRO')


@caso('Edición PRO')
def lo_que_un_destino_no_lleva_queda_en_el_registro():
    """Nada se pierde callado: ni un gráfico de Resolve, ni la persona, ni el movimiento de cámara, ni las animaciones que no salieron."""
    import edicion_pro as EP
    import edicion_pro_fuera as FU
    datos = {'graficos': [{'capa': 'delante', 'ini': 0, 'archivo': 'x.ograf', 'nombre': 'Cifra'}], 'encima': [{'ini': 0, 'fin': 30, 'modo': 'magic', 'cues': []}], 'sonidos': []}

    def aplicar(plan, **_k):
        plan['_datos'] = datos
        return True, ''
    avisos = []
    efectos = {'eventos': [{'tipo': 'v1', 'ini': 0.0, 'zoom': 'suave', 'intro_gancho': None}, {'tipo': 'propio', 'ini': 1.0, 'asset': 'mi_logo', 'entrada': {'ruta': 'no_existe.gif'}}]}
    with parches((EP, 'aplicar', aplicar), (EP, 'medir', lambda v: (108, 192, 3.0, 30.0)), (registro, 'anotar', lambda n, m, origen='', detalle='': avisos.append(str(m)))):
        app = types.SimpleNamespace(_pro_plan={'piezas': [1], 'opciones': {}}, _efectos_plan=efectos)
        FU.de_go(app, 'v.mp4', {'ancho': 108, 'alto': 192, 'fps': 30, 'duracion': 3.0}, 'el MP4')
        dicho = ' '.join(avisos)
        esperar(all(x in dicho for x in ('el MP4', 'gráficos editables', 'Captions detrás de ti', 'movimiento de cámara', 'mi_logo')), dicho or 'no dijo nada')
        pro = FU.Pro()
        pro.gris = [(0.0, 1.0)]                      # (con la secuencia abierta de Premiere `video` es un .wav: no hay imagen que copiar)
        avisos.clear()
        FU.a_premiere(pro, {'ancho': 108, 'alto': 192, 'fps': 30.0, 'duracion': 3.0, 'carpeta': tempfile.gettempdir(), 'textos': [], 'imagenes': [], 'carriles_texto': 0,
                            'carriles_imagen': 0}, 'secuencia.wav')
        esperar('blanco y negro' in ' '.join(avisos), f'{avisos}')


@caso('Edición PRO')
def en_un_video_horizontal_la_pro_sabe_donde_estan_los_captions():
    """v6.14 (probando el MP4 en 1920×1080): el manifiesto lleva los captions en el diseño vertical y el MP4 los encaja en el cuadro; la PRO los creía en
    otro sitio y la barra de una cifra salía encima del texto. Y los clips del kit neón, solo verticales, no se piden en horizontal (se dice), ni su
    «Motions completo», que salía casi vacío con los textos fuera del cuadro: va con las tarjetas de los demás estilos."""
    import edicion_pro as EP
    import edicion_pro_fuera as FU
    import render_sin_resolve as RSR
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_pro_h_'))
    try:
        man = casa / 'manifiesto.json'
        man.write_text(json.dumps({'tracks': [{'style': 'guion', 'language': 'es', 'data_path': str(casa / 'cues.json'), 'plantilla': {'pack': 'Referencia'}}]}), encoding='utf-8')
        est = {'tipo': 'guion', 'pack': 'Referencia'}
        with parches((EP, 'MANIFIESTO', man)):
            for w, h, caja in ((1920, 1080, [0.5, 0.6]), (1920, 1080, [0.3, 0.5, 0.7, 0.6]), (1080, 1080, [0.5, 0.6]), (1080, 1920, [0.5, 0.6])):      # (los Estilos 3 y 7 dan 4 números)
                cues = [{'start': 0.2, 'end': 2.8, 'caja': caja, 'runs': [{'rol': 'main', 'texto': 'NEGOCIO', 'x': 0.5, 'y': 0.55, 't': 0.2, 'zoom': 1.0, 'estilo': 1}]}]
                (casa / 'cues.json').write_text(json.dumps({'cues': cues}), encoding='utf-8')
                tinta = RSR._tinta(RSR.preparar(cues, w, h, estilo=est))
                medio = (tinta[1] + tinta[3]) / 2.0 / h
                with FU._captions_en_el_cuadro(w, h):
                    b = EP._bloques_captions()[0]
                    encajado = json.loads(pathlib.Path(json.loads(EP.MANIFIESTO.read_text(encoding='utf-8'))['tracks'][0]['data_path']).read_text(encoding='utf-8'))['cues']
                    igual = RSR._tinta(RSR.preparar(encajado, w, h, estilo=est))
                esperar(b['arriba'] < medio < b['abajo'], f'{w}×{h}: el texto está en {medio:.3f} y la PRO lo cree en {b["arriba"]:.3f}–{b["abajo"]:.3f}')
                esperar(igual == tinta, f'{w}×{h}: al medir sus letras no se encajan dos veces ({igual} / {tinta})')
                esperar(EP.MANIFIESTO == man, 'el manifiesto de verdad vuelve a su sitio')
        avisos = []
        with parches((FU, 'preparar', lambda plan, *a, **k: (avisos.append(plan.get('kitneon_motions') or plan.get('_palabras')), None)[1]), (registro, 'anotar', lambda n, m, origen='', detalle='': avisos.append(str(m)))):
            app = types.SimpleNamespace(_pro_plan={'tema': 'neon', 'kitneon_motions': [{'ini': 1, 'fin': 2}], '_palabras': [{'word': 'hola'}]}, _efectos_plan=None, _kitneon={'escena': [1]})
            FU.de_go(app, 'v.mp4', {'ancho': 1920, 'alto': 1080, 'fps': 30, 'duracion': 3.0}, 'el MP4')
        esperar(avisos[0] is None and 'solo existen en vertical' in avisos[-1], f'{avisos}')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


@caso('Edición PRO')
def un_4k_se_graba_sin_llenar_la_memoria():
    """v6.14 (medido con un 4K vertical de 17 s): el MP4 llegaba a 12 GB. Los captions dibujados esperaban en coma flotante (2 GB por minuto de voz) y el
    zoom del gancho duplicaba cada fotograma. Ahora los captions van comprimidos, sin perder nada, y el zoom trabaja en 8 bits."""
    import numpy as np
    import edicion_pro_fuera as FU
    import intros_gancho as IG
    import render_sin_resolve as RSR
    cues = [{'start': k * 1.0, 'end': k + 0.95, 'caja': [0.5, 0.6], 'runs': [{'rol': 'main', 'texto': 'IMPOSIBLE', 'x': 0.5, 'y': 0.55, 't': k + 0.1}]} for k in range(8)]
    est = {'tipo': 'guion', 'pack': 'Referencia'}
    antes, ahora = RSR.preparar(cues, 2160, 3840, estilo=est), RSR.preparar(cues, 2160, 3840, estilo=est, guardadas=True)
    peso = sum(c['a'].nbytes + c['rgb'].nbytes for c in antes)
    pesa = sum(len(c['guardada'][1]) + len(c['guardada'][2]) for c in ahora)
    esperar(pesa < peso * 0.04 and not any('a' in c for c in ahora), f'{peso / 1e6:.0f} MB → {pesa / 1e6:.0f} MB')
    ventana = RSR._Abiertas(ahora)
    for t in (0.05, 0.5, 3.5, 7.9):
        a, b = np.full((3840, 2160, 3), 90, np.uint8), np.full((3840, 2160, 3), 90, np.uint8)
        RSR.componer(a, antes, t)
        RSR.componer(b, ventana.en(t), t)
        esperar(np.array_equal(a, b) and len(ventana.abiertas) <= 1, f'en {t} s el dibujo es el mismo y solo está abierto lo que se ve ({len(ventana.abiertas)})')
    foto = np.random.default_rng(3).integers(0, 255, (12, 7, 3), np.uint8).repeat(16, 0).repeat(16, 1)
    for z in IG.ZOOMS:
        viejo, nuevo = (IG.zoom_np(foto / np.float32(255), z, 0.08) * 255 + 0.5).clip(0, 255).astype(np.uint8), FU._zoom_gancho(foto, z, 0.08)
        esperar(np.abs(viejo.astype(int) - nuevo).max() <= 2, f'el zoom «{z}» es el mismo ({np.abs(viejo.astype(int) - nuevo).max()})')


@caso('Edición PRO')
def un_video_hdr_sale_en_color_normal_y_con_su_etiqueta():
    """v6.14: un video HDR (HLG de iPhone, PQ) salía apagado y verdoso en el MP4; y todos, con la matriz BT.601 sin decirlo: el reproductor corría los colores."""
    import av
    import numpy as np
    import edicion_pro as EP
    import edicion_pro_fuera as FU
    import render_sin_resolve as RSR
    CS = av.video.reformatter.Colorspace
    for trc, blanco, gris in ((18, 0.75, 0.47), (16, 0.58, 0.40)):                       # el blanco de 203 nits y un gris medio, en HLG y en PQ
        for señal, minimo, maximo in ((blanco, 222, 240), (gris, 95, 150)):
            fr = av.VideoFrame.from_ndarray(np.full((64, 64, 3), int(señal * 65535), np.uint16), format='rgb48le').reformat(format='yuv420p10le', dst_colorspace=CS.ITU709)
            x = RSR.LectorRGB(types.SimpleNamespace(codec_context=types.SimpleNamespace(color_trc=trc)))(fr)[30, 30].astype(int)
            esperar(minimo <= x.min() and x.max() <= maximo and np.ptp(x) <= 3, f'transferencia {trc}, señal {señal}: {x}')
    with _pro_de_mentira() as (casa, video, cues, preparar, _avisos):
        import render_sin_resolve
        with parches((RSR, 'componer', lambda arr, capas, t: arr.__setitem__(slice(None), (224, 40, 40)))):
            r = render_sin_resolve.renderizar(video, cues, salida=casa / 'rojo.mp4', estilo={'tipo': 'guion', 'pack': 'Referencia'})
        with av.open(r['ruta']) as c:
            cc = c.streams.video[0].codec_context
            fr = next(c.decode(c.streams.video[0]))
            y, cb, cr = (int(np.frombuffer(p, np.uint8)[0]) for p in fr.planes)
        esperar((int(cc.colorspace), int(cc.color_trc)) == (1, 1), f'sin etiqueta BT.709: {cc.colorspace} {cc.color_trc}')
        rojo = [1.164 * (y - 16) + 1.793 * (cr - 128), 1.164 * (y - 16) - 0.213 * (cb - 128) - 0.533 * (cr - 128), 1.164 * (y - 16) + 2.112 * (cb - 128)]
        esperar(max(abs(a - b) for a, b in zip(rojo, (224, 40, 40))) <= 6, f'el rojo se ve {rojo}')
        # en Premiere, a un video HDR no se le pone encima su propia persona recortada (saldría de otro color); en el MP4, sí. Y nada dura más que el video
        datos = {'encima': [{'ini': 0, 'fin': 200, 'modo': 'clip', 'archivo': str(video), 'cues': []}]}
        with parches((EP, 'aplicar', lambda plan, **_k: (plan.__setitem__('_datos', datos), (True, ''))[1]), (FU, '_es_hdr', lambda v: True), (FU, '_persona', lambda e, w, h: e['archivo'])):
            premiere, mp4 = (FU.preparar({'piezas': [1], 'opciones': {}}, video, 108, 192, 30, 3.0, mp4=m) for m in (False, True))
        esperar(not premiere.clips and 'HDR' in premiere.faltan[0], f'{premiere.clips} {premiere.faltan}')
        esperar(mp4.clips[0]['persona'] and mp4.clips[0]['t1'] == 3.0 and not mp4.faltan, f'{mp4.clips} {mp4.faltan}')
    arr, limpio, recorte = np.zeros((4, 4, 3), np.uint8), np.full((4, 4, 3), 77, np.uint8), np.zeros((4, 4), np.uint8)
    recorte[1, 1] = 255
    FU.Capas.poner(arr, recorte, limpio)
    esperar(arr[1, 1].tolist() == [77] * 3 and arr.sum() == 231, 'la persona vuelve con los píxeles del propio fotograma')


@caso('Edición PRO')
def un_caption_detras_de_la_persona_se_tiene_que_leer():
    """v6.14 (viendo «El 96%» detrás de una melena: se leía el 29 %): se mide qué parte de las letras asoma y el caption sube lo justo o se queda delante."""
    import numpy as np
    import edicion_pro as EP
    import edicion_pro_persona as PE
    W, H = 1080, 1920
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_detras_'))
    cue = {'start': 1.0, 'end': 2.8, 'caja': [0.508, 0.612], 'runs': [{'rol': 'complement', 'texto': 'El', 't': 1.0, 'x': 0.5, 'y': 0.5235},
                                                                       {'rol': 'main', 'texto': '96%', 't': 1.2, 'x': 0.5, 'y': 0.5803, 'estilo': 17, 'zoom': 1.1}]}

    def persona(coronilla, ancho):
        """Un busto: una cabeza (con su pelo) de `ancho` (fracción del cuadro) y los hombros."""
        yy, xx = np.mgrid[0:512, 0:288] / np.array([512.0, 288.0])[:, None, None]
        a = (((xx - 0.5) / (ancho / 2)) ** 2 + ((yy - coronilla - 0.13) / 0.13) ** 2 < 1) | ((yy > coronilla + 0.2) & (abs(xx - 0.5) < 0.4))
        c = a[::4, ::4]
        ys, xs = np.nonzero(c)
        caja = (xs.min() / 72, ys.min() / 128, (xs.max() + 1) / 72, (ys.max() + 1) / 128)
        q = {'bbox': caja, 'area': 0.3, 'puntos': [(0.5, coronilla + 0.12)], 'cabeza': {'alto': 0.2, 'ancho': ancho}, 'silueta': PE._silueta(a.astype(np.float32), c, 4, caja)}
        esperar(abs(PE.silueta(q).mean() - a[int(caja[1] * 512):, int(caja[0] * 288):int(caja[2] * 288)].mean()) < 0.02, 'la silueta guardada es la de la persona')
        json.dumps(q)                                                          # (va a la caché en disco)
        return {'personas': [q], 'arriba': caja[1], 'abajo': 1.0, 'izq': caja[0], 'der': caja[2]}
    info = {'fps': 30.0, 'inicio': 0, 'v1': [{'ini': 0, 'fin': 300, 'izq': 0, 'ruta': 'v.mp4', 'fps': 30.0, 'res': f'{W}x{H}'}]}
    try:
        (casa / 'cues.json').write_text(json.dumps({'cues': [cue]}), encoding='utf-8')
        (casa / 'm.json').write_text(json.dumps({'tracks': [{'style': 'guion', 'language': 'es', 'data_path': str(casa / 'cues.json'), 'plantilla': {'pack': 'Referencia'}}]}), encoding='utf-8')
        with parches((EP, 'MANIFIESTO', casa / 'm.json')):
            b, = EP._bloques_captions()

            def va(coronilla, ancho, sin_silueta=False):
                det = persona(coronilla, ancho)
                if sin_silueta:
                    det['personas'][0].pop('silueta')
                with parches((EP, '_personas', lambda r, t: det)):
                    e, motivo = EP._detras_bloque(b, info, 'v.mp4', W, H, EP.INTENSIDAD_DETRAS['media'], None, [], False)
                    with parches((EP, 'VISIBLE_DETRAS', 0.0), (EP, 'LETRA_DETRAS', 0.0)):
                        antes, _m = EP._detras_bloque(b, info, 'v.mp4', W, H, EP.INTENSIDAD_DETRAS['media'], None, [], False)
                return e, motivo, antes
            tinta = EP._tinta_de_bloque(b, W, H)
            lee = lambda e, *p: EP.se_ve_detras(tinta, [EP._persona_en_cuadro(persona(*p), tinta[2], tinta[3])], 0.0, -e['subir'])
            e, _m, antes = va(0.30, 0.12)                                      # (cabeza estrecha: la media ya valía, pero el 6 no se veía)
            conjunto, letra = lee(antes, 0.30, 0.12)
            esperar(conjunto >= 0.65 and letra < 0.3 and e and lee(e, 0.30, 0.12)[1] >= 0.45, f'de cada letra tiene que verse la parte de arriba: {conjunto} {letra} {e and lee(e, 0.30, 0.12)}')
            e, _m, antes = va(0.30, 0.42)                                      # (una melena más ancha que «96%»: sube, y sigue detrás)
            esperar(antes['se_ve'] < 0.6, f'la medida no ve el problema: {antes["se_ve"]}')
            esperar(e and e['subir'] > antes['subir'] + 0.005 and 0.65 <= e['se_ve'] < 0.95 and lee(e, 0.30, 0.42)[1] < 0.8 and b['arriba'] - e['subir'] >= 0.13 - 0.005,
                    f'melena: {e and (e["subir"], e["se_ve"])} (antes {antes["subir"]:.3f}, {antes["se_ve"]})')
            e, motivo, antes = va(0.19, 0.42)                                  # (y con la cabeza arriba, no hay sitio para subir: delante, y se dice)
            esperar(antes and e is None and motivo == EP.MOTIVOS_DETRAS['tapado'], f'sin sitio: {e and (e["subir"], e["se_ve"])} {motivo}')
            e, motivo, _a = va(0.30, 0.42, sin_silueta=True)                   # (una detección sin silueta: con la caja de la cara)
            esperar(motivo == EP.MOTIVOS_DETRAS['tapado'] or e['se_ve'] >= 0.65, f'sin silueta: {e} {motivo}')
        # de paso: el emoji de un caption no se monta en el calendario que hay a su lado (horizontal)
        calendario = {'pieza': 'plantilla', 'capa': 'delante', 'ini': 1.0, 'fin': 3.0, 'alto': 0.22, 'valores': {'x': 74, 'y': 38, 'escala': 0.85}}
        bloque = {'ini': 2.0, 'fin': 4.0, 'arriba': 0.607, 'abajo': 0.8, 'xs': [0.45, 0.55], 'letras': (0.297, 0.705)}      # (el de la prueba)
        (_i, _f, caja), = EP._estorbos_emoji([calendario, dict(calendario, capa='subs')], 1920, 1080)
        solo, junto = (EP._sitio_emoji(bloque, 0.0, [], 0.16, 0.09, 'lado', 1920, 1080, x) for x in ((), [caja]))
        esperar(EP._choca(*solo, 0.09, 0.16, caja) and not EP._choca(*junto, 0.09, 0.16, caja), f'el emoji: {solo} → {junto}, calendario {caja}')
    finally:
        shutil.rmtree(casa, ignore_errors=True)


def _voz_de(texto, paso=0.32):
    """Las palabras de un texto con sus tiempos (0,32 s cada una; 0,35 s de aire tras cada punto)."""
    t, out = 0.2, []
    for w in texto.split():
        out.append({'word': w, 'start': round(t, 3), 'end': round(t + paso - 0.04, 3)})
        t += paso + (0.35 if w[-1] in '.?!' else 0.0)
    return out


def _bloques_de_voz(voz, n=4):
    out = []
    for k in range(0, len(voz), n):
        g = voz[k:k + n]
        out.append({'ini': g[0]['start'], 'fin': (voz[k + n]['start'] if k + n < len(voz) else g[-1]['end'] + 0.4), 'arriba': 0.5, 'abajo': 0.6, 'xs': [0.5],
                    'palabras': [(p['word'], p['start']) for p in g]})
    return out


@caso('Edición PRO')
def el_motion_cae_en_su_palabra_y_dice_lo_que_se_dice():
    """v6.14: una cifra, unos pasos, un antes y un ahora… y el golpe, en el instante en que se DICE su palabra (no al empezar la frase). «Dos, corta» no es una cifra."""
    import edicion_pro_unisono as UN
    voz = _voz_de('El noventa y seis por ciento de las personas te busca. Logramos vender $2,500 en una semana. Primero graba el video. Segundo corta lo aburrido. '
                  'Tercero publica siempre. Antes tardaba seis horas ahora tardo diez minutos. Escribe la palabra guía en los comentarios.')
    mo = {m['tipo']: m for m in UN.momentos(voz, 'es')}
    esperar({'porcentaje', 'dinero', 'pasos', 'tiempo', 'cta'} <= set(mo), f'solo salen {sorted(mo)}')
    dicho = {p['word'].strip('.,').lower(): p['start'] for p in reversed(voz)}
    esperar(abs(mo['porcentaje']['t'][0] - dicho['noventa']) < 0.01 and abs(mo['tiempo']['t'][1] - dicho['diez']) < 0.01, 'el golpe no cae en su palabra')
    esperar(float(mo['dinero']['numero']) == 2500.0, f"«$2,500» leído como {mo['dinero']['numero']}")
    esperar(len(mo['pasos']['t']) == 3 and 'guia' in UN.plegar(mo['cta']['motivo']), f"pasos {mo['pasos']['t']}, llamada {mo['cta']['motivo']}")


@caso('Edición PRO')
def sobrio_medio_y_espectaculo_se_notan_y_no_se_pisan():
    """v6.14: más motions cuanta más densidad; ninguno monta a otro ni cae donde ya hay algo (una pieza de tema); en un video largo no se quedan a medias."""
    import edicion_pro_unisono as UN
    base = ('El noventa por ciento de la gente te busca. Antes tardaba seis horas ahora tardo diez minutos. Es imposible sin ayuda. Logramos vender tres mil dólares. '
            'Conecta WhatsApp Instagram y tu página web. ¿Qué prefieres la opción A o la opción B? Primero graba. Segundo corta. Tercero publica. Comenta la palabra guía. ')
    voz = _voz_de(base * 4)
    bl, fin = _bloques_de_voz(voz), voz[-1]['end'] + 1
    n = {}
    for d in ('sobria', 'media', 'espectaculo'):
        van = sorted(UN.elegir(voz, bl, 'es', fin, d, vetado=[(0.0, 6.0)]), key=lambda m: m['ini'])
        n[d] = len(van)
        esperar(all(a['fin'] <= b['ini'] + 1e-6 for a, b in zip(van, van[1:])), f'{d}: dos a la vez')
        esperar(all(m['ini'] >= 6.0 for m in van), f'{d}: cae encima de lo que ya había')
        esperar(all(m['ini'] - 0.35 <= m['t'][0] <= m['fin'] for m in van), f'{d}: un golpe fuera de su pieza')
    esperar(n['sobria'] < n['media'] < n['espectaculo'], f'no se nota la diferencia: {n}')
    esperar(UN.elegir([], [], 'es', 5, 'media') == [] and UN.elegir(voz, [], 'es', 5, 'media') == [], 'sin voz o sin captions tiene que quedar vacío')


@caso('Edición PRO')
def si_el_motion_no_sale_su_caption_vuelve():
    """v6.14: el caption que va DENTRO de su motion se apaga; si ese clip no se grababa (Chrome sin memoria), el video se quedaba sin esas palabras."""
    import edicion_pro as EP
    a = {'pieza': 'unisono', 'ini': 1.0, 'fin': 3.0, '_bloques': [1.0], '_archivo': 'a.mov'}
    b = {'pieza': 'unisono', 'ini': 5.0, 'fin': 7.0, '_bloques': [5.0], '_archivo': 'b.mov'}
    otra = {'pieza': 'pildora', 'ini': 8.0, 'fin': 9.0}
    plan, sin_c, sin_e = {'piezas': [a, b, otra]}, [[29, 89], [149, 209]], [[29, 89], [149, 209]]
    n = EP._devolver_captions(plan, [{'ini': 30, 'archivo': 'C:/x/a.mov'}], sin_c, sin_e, 30.0)
    esperar(n == 1 and sin_c == [[29, 89]] and sin_e == [[29, 89]] and plan['piezas'] == [a, otra], f'{n} {sin_c} {sin_e}')
    esperar(EP._devolver_captions(plan, [{'ini': 30, 'archivo': 'C:/x/a.mov'}], sin_c, sin_e, 30.0) == 0, 'la segunda vez no tiene nada que hacer')


@caso('Edición PRO')
def cada_pieza_dice_cuando_aterriza_y_lo_generico_cede_al_tema():
    """v6.14: 'golpe' en todas las piezas (el sonido lo necesita) y, donde hay un motion del tema del que se habla, ninguno genérico encima."""
    import edicion_pro as EP
    voz = _voz_de('Mira esta casa nueva. Es enorme.')
    plan = {'_voz': voz, 'piezas': [{'pieza': 'kit', 'capa': 'delante', 'ini': 0.2, 'fin': 2.0, 'motivo': '«casa»'}, {'pieza': 'emoji', 'capa': 'iconos', 'ini': 4.0, 'fin': 5.0},
                                    {'pieza': 'tema', 'capa': 'delante', 'ini': 0.6, 'fin': 2.4, 'golpe': 0.84}, {'pieza': 'kit', 'capa': 'delante', 'ini': 0.5, 'fin': 1.0, '_marca': True}]}
    EP.poner_golpes(plan)
    esperar([round(p['golpe'], 2) for p in plan['piezas']] == [0.84, 4.25, 0.84, 0.75], f"{[p['golpe'] for p in plan['piezas']]}")
    esperar(EP._sitio_al_tema(plan) == [(0.6, 2.4)] and [p['pieza'] for p in plan['piezas']] == ['emoji', 'tema', 'kit'], f"{[p['pieza'] for p in plan['piezas']]}")


@caso('Edición PRO')
def un_remotion_mudo_se_corta_y_no_espera_un_cuarto_de_hora():
    """v6.14: Chrome abierto y sin contestar dejaba el GO 15 minutos esperando. La vigía lo corta tras un rato sin señales, y dice por qué."""
    import subprocess
    import edicion_pro_tiras as TI
    p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], stdout=subprocess.PIPE)
    with parches((TI, 'SILENCIO_S', 0.3)):
        t0 = time.monotonic()
        v = TI.vigia(p, 50)
        p.wait(timeout=20)
        for _ in range(40):
            if v['motivo']:
                break
            time.sleep(0.05)
    esperar(time.monotonic() - t0 < 20 and 'sin dar señales' in v['motivo'], f'motivo: {v["motivo"]!r}')


@caso('Edición PRO')
def el_estilo_1_no_se_pisa_y_remata_sin_alargar_el_video():
    """v6.14 (video real, cuerpo entero): un bloque se iba cuando el siguiente ya entraba, los cortos no se leían, y el cierre morado tapaba a la persona y sumaba 1,2 s."""
    import kit_neon as KN
    import kit_neon_motions as KM
    voz = _voz_de('Hola mi nombre es Isabel Palma de Guaráz. Estudio la carrera de Ingeniería Ambiental y lo que yo haría para aplicar todos los conocimientos es generar '
                  'más puentes de información en temas de justicia social y así expandir toda la data que está dentro de Wikipedia.')
    dur = voz[-1]['end'] + 1.5
    escena = KN.escena_captions(voz, 'es', fin_video=dur)
    for e, sig in zip(escena, escena[1:]):
        esperar(e['a']['tout'] + e['a']['dout'] <= sig['t0'] + 0.03, f"{e['a']['items'][0]['txt']!r} aún se va cuando entra {sig['a']['items'][0]['txt']!r}")
        esperar(e['a']['tout'] - e['t0'] >= 0.75, f"{e['a']['items'][0]['txt']!r} dura {e['a']['tout'] - e['t0']:.2f} s")
    esperar(all(it['size'] >= 30 for e in escena for it in e['a']['items']), 'una línea demasiado pequeña')
    KN.colocar(escena, None, base=1440.0)
    fondos = [KN._tinta(e['a'])[3] for e in escena]
    esperar(max(fondos) <= 1441 and min(fondos) >= 1380, f'las alturas bailan: {[round(x) for x in fondos]}')
    mo = KM.escena_motions(voz, 'es', dur, cortes=[], video=None, usuario=None)
    esperar(all(m['fin'] <= dur + 0.01 for m in mo), f"un motion alarga el video: {[(m['fn'], m['fin']) for m in mo]}")
    ult = KM.ajustar_captions(escena, mo)[-1]
    esperar(any(m.get('cierre') for m in mo) and ult['a'].get('vive') and ult['a']['tout'] >= dur and not any(p['motivo'] == 'motion neón «remate»' for p in KM.piezas(mo)), 'no hay remate')


@caso('Edición PRO')
def la_primera_palabra_tras_un_silencio_entra_cuando_suena():
    """v6.14: «Hola» sonaba en 1,0 s y venía marcada en 1,3: su caption salía tarde. Las que van seguidas no se tocan."""
    import wave
    import numpy as np
    import tiempos_voz
    with tempfile.TemporaryDirectory() as base:
        d = pathlib.Path(base)
        x = np.random.default_rng(3).normal(0, 20, 16000 * 4)
        for a, b in ((1.0, 1.25), (1.32, 2.2)):
            x[int(a * 16000):int(b * 16000)] += 9000 * np.sin(np.arange(int(b * 16000) - int(a * 16000)) * 0.12)
        with wave.open(str(d / 'v.wav'), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(16000)
            w.writeframes(np.clip(x, -32000, 32000).astype('<i2').tobytes())
        voz = [{'word': 'Hola', 'start': 1.32, 'end': 1.6}, {'word': 'amigos', 'start': 1.6, 'end': 2.2}]
        s = tiempos_voz.afinar(voz, d / 'v.wav')
        esperar(abs(s[0]['start'] - 1.0) < 0.05 and s[1]['start'] == 1.6 and voz[0]['start'] == 1.32, f'{s}')
    esperar(tiempos_voz.afinar(voz, 'no_existe.wav') == voz, 'sin audio tiene que devolver lo mismo')


@caso('Edición PRO')
def en_el_cuadro_cero_se_ve_a_la_persona():
    """v6.14: el primer cuadro es la miniatura en una red social: la luz del gancho lo tapaba con una mancha lisa."""
    import numpy as np
    import intros_gancho as IG
    n = np.ones((40, 24), np.float32)
    with parches((IG, '_luz', lambda nombre: [(n, n * 0.5)] * 40)):
        cuadros = IG.colorear({'id': 'x', 'luz': 'x', 'fogonazo': 0.95}, {'acento': '#33AAFF'}, 54, 96, 30.0)
    esperar(np.percentile(cuadros[0].max(axis=2), 60) < 0.15 * 255, f'el cuadro 0 sale tapado ({np.percentile(cuadros[0].max(axis=2), 60) / 255:.0%})')
    esperar(max(np.percentile(c.max(axis=2), 60) for c in cuadros) < 0.68 * 255, 'la luz llega a tapar del todo a la persona')


@caso('Edición PRO')
def la_mezcla_no_pasa_de_menos_uno_y_la_voz_no_se_toca():
    """v6.14: el golpe del gancho a tope llevaba la mezcla a +2,3 dBTP y el MP4 bajaba TODO el video. Ahora se recoge solo ese instante."""
    import numpy as np
    import render_sin_resolve as RSR
    t = np.arange(RSR.SR * 2) / RSR.SR
    voz = np.stack([0.4 * np.sin(2 * np.pi * 220 * t)] * 2).astype(np.float32)
    x = voz.copy()
    x[:, 2000:6000] += (1.1 * np.sin(2 * np.pi * 11987 * t[:4000] + 0.7)).astype(np.float32)
    y = RSR.limitar_pico(x)
    f = np.fft.rfft(y[0])
    real = np.fft.irfft(np.concatenate([f, np.zeros(len(f) * 7)]), len(y[0]) * 8) * 8          # el pico verdadero, a 8 veces la frecuencia
    esperar(np.abs(real).max() <= 10 ** (-1.0 / 20) + 1e-3, f'pico verdadero {20 * np.log10(np.abs(real).max()):.2f} dBTP')
    esperar(np.array_equal(y[:, 8000:], voz[:, 8000:]), 'la voz de después del golpe cambió')


@caso('Edición PRO')
def los_motions_de_siempre_llevan_el_material_de_su_estilo():
    """v6.14: la píldora, la lista… eran iguales en los nueve estilos. Con el estilo en Automático llevan su piel y aterrizan en su palabra; una variante elegida por el
    usuario se respeta, y tachado, persianas y texto mixto ya no se eligen solos."""
    import estilos_pro as EST
    import motions_estilo as ME
    piel = {'c1': '#C8FF1E', 'c2': '#FF3FC0', 'acabado': 'neon'}
    def plan():
        return {'piezas': [{'pieza': 'acomp', 'remotion': 'AcompananteT5', 'ini': 2.0, 'fin': 4.0, 'valores': {'tipo': 'cifra', 'y': 66}}, {'pieza': 'kit', 'remotion': 'ListaRazonesK', 'ini': 5.0, 'fin': 8.0, 'valores': {'n': 3}},
                           {'pieza': 'kit', 'remotion': 'MixtoK', 'ini': 9.0, 'fin': 11.0, 'valores': {}}, {'pieza': 'persianas', 'remotion': 'Persianas', 'ini': 12.0, 'fin': 13.0, 'valores': {}, '_marca': True}]}
    with parches((EST, 'resolver', lambda clave, op=None, est=None: (None, {'acento': '#FF0000'} if clave == 'kit' else {}))):
        p = ME.fuera_los_viejos(plan(), {})
        n = ME.vestir(p, {}, piel)
        antes = p['piezas'][0]['ini']
        ME.vestir(p, {}, piel)                                         # (otro destino con el mismo plan)
        esperar(p['piezas'][0]['ini'] == antes, 'vestida dos veces, la píldora se adelantó dos veces')
    a, b = p['piezas'][0], p['piezas'][1]
    esperar(n == 2 and [x['remotion'] for x in p['piezas']] == ['AcompananteT5', 'ListaRazonesK', 'Persianas'], f"{n} {[x['remotion'] for x in p['piezas']]}")
    esperar(a['valores']['pielE']['c1'] == '#C8FF1E' and b['valores']['pielE']['c1'] == '#FF0000' and abs(a['golpe'] - a['ini'] - a['valores']['golpe']) < 1e-6, f"{a['golpe']} {a['ini']} {b['valores']['pielE']}")
    with parches((EST, 'resolver', lambda clave, op=None, est=None: ({'id': 'blanca'}, {}))):
        esperar(ME.vestir(plan(), {}, piel) == 0, 'la variante que eligió el usuario se cambió')


@caso('Edición PRO')
def cada_motion_se_puede_dibujar_solo_en_su_trozo_del_cuadro():
    """v6.14: Chrome tarda según lo grande que es el lienzo; pero cada tamaño distinto es otra tira. Todos con el mismo, y solo si hay bastante que dibujar."""
    import motions_estilo as ME
    base = {'_ancho': 1080, '_alto': 1920, '_fps': 30, '_dur': 3.0}
    def pildora(k, y=66):
        return {'id': 'AcompananteT5', 'props': dict(base, pielE={'acabado': 'neon'}, y=y), 'salida': f'x/{k}.mov'}
    vieja = {'id': 'AcompananteT5', 'props': dict(base, y=66), 'salida': 'x/b.mov'}
    titulo = {'id': 'TituloNeonK', 'props': dict(base, pielE={'acabado': 'neon'}, y=30), 'salida': 'x/t.mov'}
    esperar(ME.chicos([pildora(k) for k in range(9)]) == [], 'está apagado de fábrica')
    with parches((ME, 'A_TROZOS', True)):
        esperar(ME.chicos([pildora(0), vieja]) == [], 'con un clip suelto no compensa')
        r = ME.chicos([pildora(k, 40 + 4 * k) for k in range(6)] + [vieja, titulo])
    esperar(len(r) == 6 and len({(c['props']['_ancho'], c['props']['_alto']) for _t, c, _d in r}) == 1, f'{len(r)} clips, tamaños {({(c["props"]["_ancho"], c["props"]["_alto"]) for _t, c, _d in r})}')
    for t, c, (x, y) in r:
        p, medio = c['props'], t['props']['y'] * 19.2
        esperar(p['_vista'] == [1080, 1920, x, y] and c['salida'] != t['salida'] and y <= medio - 170 and y + p['_alto'] >= medio + 100, f'la píldora se corta: {medio} en {y} + {p["_alto"]}')
    hook = {'top': 1150, 'items': [{'k': 'esp', 'txt': 'es generar más', 't': 0.2, 'size': 44}, {'k': 'big', 'txt': 'información', 't': 0.6, 'size': 120}], 'deco': [], 'tout': 2.0}
    c = ME.caja({'id': 'KitNeon', 'props': dict(base, escena=[{'fn': 'hook', 'a': hook}])})
    esperar(c and c[1] <= 1060 and c[1] + c[3] >= 1440 and c[3] < 700, f'la franja del caption: {c}')
    esperar(ME.caja({'id': 'KitNeon', 'props': dict(base, escena=[{'fn': 'barrido', 'args': [1.0]}])}) is None, 'la cortinilla ocupa todo el cuadro')


@caso('Edición PRO')
def la_silueta_de_la_persona_se_hace_una_vez_para_todo_el_video():
    """v6.14: cada motion que pasa por detrás recortaba a la persona por su cuenta (minutos por clip). Ahora, por segundos y guardada: la segunda vez no se calcula."""
    import av
    import numpy as np
    import edicion_pro_persona as PE
    veces = []
    def forma(rgb):
        veces.append(1)
        return np.full((36, 20), 0.5, np.float32)
    with tempfile.TemporaryDirectory() as base:
        d = pathlib.Path(base)
        with av.open(str(d / 'v.mp4'), 'w') as o:
            s = o.add_stream('mpeg4', rate=10)
            s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = 72, 128, 'yuv420p'
            for k in range(40):
                for q in s.encode(av.VideoFrame.from_ndarray(np.full((128, 72, 3), k * 6, np.uint8), format='rgb24')):
                    o.mux(q)
            for q in s.encode():
                o.mux(q)
        with parches((PE, 'MASCARAS', d / 'm'), (PE, '_forma_persona', forma)):
            fps, a = PE.siluetas(d / 'v.mp4', 1.2, 2.6)
            una = len(veces)
            _f, b = PE.siluetas(d / 'v.mp4', 1.0, 3.0)
    esperar(abs(fps - 10) < 0.01 and 13 <= len(a) <= 16 and 19 <= len(b) <= 21, f'{fps} {len(a)} {len(b)}')
    esperar(una <= 11 and len(veces) == una, f'se recortó de más: {una} y luego {len(veces) - una}')
    esperar(a[0].dtype == np.uint8 and 126 <= int(a[0].mean()) <= 129, 'la silueta no es la que dio el modelo')


@caso('Edición PRO')
def los_sonidos_de_los_motions_nuevos_caen_cuando_se_mueven():
    """v6.14: al rehacer los motions cambiaron sus tiempos: motions_estilo.gestos dice cuándo hace cada uno lo suyo (la caja que se abre, el botón que se pulsa)."""
    import motions_estilo as ME
    import sonido_motions as SM
    def g(que, **v):
        return ME.gestos({'remotion': que, 'ini': 10.0, 'fin': 14.0, 'valores': dict({'pielE': {'c1': '#C8FF1E'}, 'golpe': 0.3}, **v)})
    esperar(ME.gestos({'remotion': 'MisterioK', 'ini': 10.0, 'valores': {'n': 3}}) is None, 'sin piel va la de siempre, con sus sonidos de siempre')
    esperar([round(x[0], 2) for x in g('MisterioK', n=3, revelar=2)] == [10.3, 10.48, 10.66, 11.21], f"{g('MisterioK', n=3, revelar=2)}")
    esperar([round(x[0], 2) for x in g('AcompananteT5', tipo='redes')] == [10.3, 10.72], f"{g('AcompananteT5', tipo='redes')}")
    esperar(len(g('ListaRazonesK', items='Idea|Equipo|Clientes|Caja', n=3)) == 4, 'una por fila que se ve')
    for que in ME.CON_PIEL:
        for t, gesto, _db, _q in g(que, numero='3', subtitulo='x', n=3, revelar=1):
            esperar(10.0 <= t < 14.0 and gesto in SM.PRO_LINEA, f'{que}: {t} {gesto}')


@caso('Edición PRO')
def si_remotion_no_saca_los_clips_se_dice_y_no_se_culpa_a_resolve():
    """GO acababa «con Edición PRO» sin ninguna animación; y un «Timed out» del motor de animaciones se explicaba como «Resolve está ocupado»."""
    with _pro_de_mentira(con_clips=False) as (_casa, _video, _cues, preparar, avisos):
        pro = preparar(pro_motions_completo=False)
        dichos = [m for n, m in avisos if n == 'aviso']
        esperar(any('2 de 2 animaciones no salieron' in m for m in dichos) and 'Remotion' in ' '.join(pro.faltan), f'{dichos} {pro.faltan}')
    tira = 'Remotion: un trozo de la tira falló (Timed out after 30000ms while setting up the headless browser.); esos clips se hacen de uno en uno.'
    casos = [('PRO', tira, 'ninguno'), ('edición pro', dichos[0], 'parcial'), ('motions', 'Motions completo: Remotion no pudo hacer el video de motions.', 'parcial')]
    for origen, mensaje, impacto in casos:
        a = registro_ayuda.explicar(types.SimpleNamespace(nivel='aviso', mensaje=mensaje, origen=origen, detalle=''))
        esperar(a.impacto == impacto and 'nimaciones' in a.titulo and not any('Resolve' in p for p in a.pasos), f'{mensaje[:40]} → {a}')


@caso('Edición PRO')
def un_mp4_sin_subtitulos_no_se_da_por_bueno():
    """Un MP4 salió «Listo» sin una sola letra: un error al dibujar (memoria, una letra que no abre) se callaba palabra a palabra."""
    import render_sin_resolve as RSR
    import render_temas as RT
    bien, vistas, avisos = RT.texto, set(), []
    cues = [{'start': 0.2, 'end': 2.8, 'caja': [0.5, 0.6], 'runs': [{'rol': 'main', 'texto': t, 'x': 0.5, 'y': y, 't': 0.2, 'estilo': 1} for t, y in (('Hola', 0.5), ('Ana', 0.6))]}]
    estilo = {'tipo': 'guion', 'pack': 'Tema6'}

    def siempre(*_a, **_k):
        raise MemoryError()

    def una_punta(txt, *a, **k):
        if txt not in vistas:
            vistas.add(txt)
            raise MemoryError()
        return bien(txt, *a, **k)

    def una_letra(txt, *a, **k):
        if 'ana' in str(txt).lower():
            raise OSError('cannot open resource')
        return bien(txt, *a, **k)
    with parches((registro, 'anotar', lambda n, m, origen='', detalle='': avisos.append(str(m))), (RSR, '_PERDIDAS_DICHAS', set())):
        with parches((RT, 'texto', una_punta)):
            esperar(len(RSR.preparar(cues, 270, 480, estilo=estilo)) == 2 and not avisos, f'una punta de memoria se repite sola: {avisos}')
        with parches((RT, 'texto', una_letra)):
            esperar(len(RSR.preparar(cues, 270, 480, estilo=estilo)) == 1 and 'na»' in ' '.join(avisos), f'la palabra que falta se dice: {avisos}')
        with parches((RT, 'texto', siempre)):
            try:
                RSR.exigir_letras(RSR.preparar(cues, 270, 480, estilo=estilo), cues)
            except RuntimeError as e:
                a = registro_ayuda.explicar(types.SimpleNamespace(nivel='error', mensaje=f'No pude grabar el video: RuntimeError: {e}', origen='GO', detalle=''))
                esperar('subtítulos' in a.titulo and a.impacto == 'bloquea', f'{a}')
            else:
                raise AssertionError('sin una sola letra y GO lo daba por bueno')
    texto = open(os.path.join(CODIGO, 'render_sin_resolve.py'), encoding='utf-8').read()
    esperar(texto.count('        exigir_letras(capas, cues)') == 2, 'lo miran el MP4 y la capa de Premiere')


@caso('Edición PRO')
def el_motor_de_personas_que_se_cae_sigue_en_la_cpu():
    """La tarjeta gráfica tumbaba el motor (DirectML: el proceso muere sin mensaje), cada consulta lo reabría y lo perdía, y la PRO tapaba caras."""
    import numpy as np
    import queue
    import motor_compat as MO
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_motor_'))
    pedidos = []

    class Cpu:
        def pedir(self, op, datos, on_linea=None, **_k):
            pedidos.append((op, os.environ.get('CINECAPTIONS_MATE_CPU')))
            np.save(datos['salida'], np.ones((4, 4), np.float32))
    caido = object.__new__(MO._Servidor)                    # el de verdad, con su tubería cerrada y Windows diciendo aún que vive
    caido.p = types.SimpleNamespace(stdin=io.BytesIO(), poll=lambda: None)
    caido.lineas, caido.errores, caido.pedido, caido.cerrado = queue.Queue(), [], threading.Lock(), False
    caido.lineas.put(None)
    servidor = {'s': caido}
    antes = os.environ.pop('CINECAPTIONS_MATE_CPU', None)
    try:
        with parches((MO, '_SERVIDOR', servidor), (MO, 'instalado', lambda: True), (MO, 'carpeta', lambda: casa), (MO, '_servidor', lambda: servidor['s'] or Cpu())):
            esperar(MO.mate(np.zeros((8, 8, 3), np.uint8)).shape == (4, 4) and pedidos == [('mate', '1')] and servidor['s'] is None, f'{pedidos} {servidor}')
        W = _cargar_archivo('worker_cpu', '2_recursos', 'motor_compat', 'worker.py')
        ort = types.SimpleNamespace(SessionOptions=types.SimpleNamespace, get_available_providers=lambda: ['DmlExecutionProvider', 'CPUExecutionProvider'],
                                    InferenceSession=lambda _r, sess_options=None, providers=None: providers)
        esperar(W._sesion_mate(ort, 'modnet.onnx', 512, 288) == ['CPUExecutionProvider'], 'el motor nuevo volvía a la tarjeta')
    finally:
        os.environ.pop('CINECAPTIONS_MATE_CPU', None)
        if antes:
            os.environ['CINECAPTIONS_MATE_CPU'] = antes
        shutil.rmtree(casa, ignore_errors=True)


@caso('Edición PRO')
def el_emoji_no_tapa_letras_y_la_pildora_no_lo_repite():
    """El emoji caía sobre la «I» de «Instagram»; la píldora repetía su dibujo o la palabra grande («LUGAR · Editar»), o decía «# 6» a secas."""
    import numpy as np
    import edicion_pro as EP
    import edicion_pro_temas as TM
    import edicion_pro_tema5_acomp as AC
    import render_sin_resolve as RSR
    casa = pathlib.Path(tempfile.mkdtemp(prefix='cc_emoji_'))
    W, H = 1080, 1920
    cue = {'start': 1.0, 'end': 2.6, 'estilo': 3, 'caja': [0.4957, 0.6243], 'runs': [
        {'rol': 'complement', 'texto': 'Instagram', 't': 1.0, 'x': 0.4356, 'y': 0.5112}, {'rol': 'context', 'texto': 'y tu', 't': 1.3, 'x': 0.692, 'y': 0.5112},
        {'rol': 'main', 'texto': 'Página', 't': 1.5, 'x': 0.5, 'y': 0.5754, 'estilo': 3, 'salto': 0.2}]}
    try:
        (casa / 'cues.json').write_text(json.dumps({'cues': [cue]}), encoding='utf-8')
        (casa / 'm.json').write_text(json.dumps({'tracks': [{'style': 'guion', 'language': 'es', 'data_path': str(casa / 'cues.json'), 'plantilla': {'pack': 'Referencia'}}]}), encoding='utf-8')
        with parches((EP, 'MANIFIESTO', casa / 'm.json'), (EP, '_assets_emoji', lambda eid, variante: {'src': 'x'})):
            bloques = EP._bloques_captions()
            (emoji,), _v = EP._emojis_pro(bloques, [], {}, {}, W, H, {'pro_emojis': True, 'pro_emoji_intensidad': 'media', 'pro_estilos': {}})
            v, tapa = emoji['valores'], 0
            lado = 0.82 * v['tamano'] / 100.0 * W                                  # (el dibujo ocupa ~82 % de su caja)
            x0, y0 = v['x'] / 100.0 * W - lado / 2, v['y'] / 100.0 * H - lado / 2
            for c in RSR.preparar([cue], W, H, estilo={'tipo': 'guion', 'pack': 'Referencia'}):
                a = np.asarray(c['a'])[..., 0] > 0.4
                tapa += int(a[max(0, int(y0 - c['y'])):max(0, int(y0 + lado - c['y'])), max(0, int(x0 - c['x'])):max(0, int(x0 + lado - c['x']))].sum())
            esperar(tapa == 0, f'el emoji tapa {tapa} px de letra')
            pildoras = TM.piezas({}, '', 'es', W, H, 30.0, [], {'piezas': [emoji], 'opciones': {}}, con_emojis=True)
            esperar(not [p for p in pildoras if p.get('pieza') == 'acomp'], f'píldora a la vez que el emoji: {pildoras}')
    finally:
        shutil.rmtree(casa, ignore_errors=True)

    def dicen(*bloques):
        bl = [{'ini': 2.0 * n, 'fin': 2.0 * n + 1.9, 'palabras': [{'texto': w.strip('*'), 't': 0.3 * i, 'grande': '*' in w} for i, w in enumerate(b.split())]} for n, b in enumerate(bloques)]
        return [(c['valores']['tipo'], c['valores'].get('valor') or c['valores'].get('texto'), c['valores'].get('unidad')) for c in AC.acompanantes(bl, 'es', dur=60, con_emojis=True)]
    esperar(dicen('Antes tardaba 6', 'horas en total')[:1] == [('tiempo', '6', 'horas')], f"{dicen('Antes tardaba 6', 'horas en total')}")
    esperar(not dicen('Antes tardaba 6') and not dicen('en *Editar* un'), f"{dicen('Antes tardaba 6')} {dicen('en *Editar* un')}")
    esperar(dicen('en el Centro Intercultural')[:1] == [('sticker', 'Centro Intercultural', None)], 'el sitio de verdad se queda sin píldora')


@caso('Edición PRO')
def el_blanco_y_negro_solo_con_el_kit_de_motions():
    """Con solo la píldora encendida, el video se ponía en blanco y negro al decir «errores» o «terrible»: nada en el menú lo nombraba."""
    import edicion_pro as EP
    import edicion_pro_planificador as PL
    menu = []
    with parches((EP, 'opciones_menu', lambda op: dict(op, _menu=list(menu), pro_ia_local=False)), (EP, 'medir', lambda v: (108, 192, 9.0, 30.0)), (EP, 'hay_motions', lambda op=None: False),
                 (EP, 'soltar_gpu', lambda *a, **k: None), (EP, '_referencias', lambda plan: None), (PL, 'planificar', lambda *a, **k: {'piezas': [], 'gris': [(4.0, 5.6)]})):
        for encendido, sale in (('pildora', []), ('kit', [(4.0, 5.6)])):
            menu[:] = [encendido]
            gris = EP.planificar('', [], 9.0, opciones={})['gris']
            esperar(gris == sale, f'solo «{encendido}»: {gris}')


@caso('Apariencia')
def el_guion_de_la_animacion_encola_los_pasos_y_espera_al_final():
    """v6.14: un GO de 2 segundos (todo en caché) o uno con pasos saltados: la animación los cuenta TODOS, de uno en uno, y solo entonces enseña su final. Un error corta ya; cancelar
    la deja en reposo."""
    from go_vivo import motor as M
    g, t, visto = M.Guion(('Listo',)), [0.0], []

    def corre(s):
        for _ in range(int(s * 60)):
            t[0] += 1 / 60
            e = g.estado(t[0])
            if not visto or visto[-1] != (e['modo'], e['k']):
                visto.append((e['modo'], e['k']))
        return e
    corre(0.5)
    g.empezar()
    g.paso('timeline')
    g.paso('ia')                                               # (la voz, de la caché: GO se la salta)
    e = corre(0.2)
    g.terminar(True)
    esperar(e['modo'] == 'trabaja' and e['k'] == 0, 'el primer paso no se ve entero')
    e = corre(1.0)
    esperar(e['modo'] == 'trabaja', 'el final se comió los pasos que faltaban')
    e = corre(6.0)
    esperar(e['modo'] == 'final' and e['pct'] == 100, f"sin final: {e['modo']} {e['pct']} %")
    esperar([k for m, k in visto if m == 'trabaja'] == [0, 1, 2, 3, 4, 5], f'pasos vistos: {visto}')
    g.reposo()
    esperar(corre(0.1)['modo'] == 'reposo', 'cancelar no la deja en reposo')
    g.empezar()
    g.avance(0.4)
    corre(1.0)
    g.terminar(False)
    e = corre(0.1)
    esperar(e['modo'] == 'error' and e['pct'] < 100, f"el error no corta: {e['modo']} {e['pct']} %")


@caso('Apariencia')
def animacion_rota_pasa_a_su_version_ligera():
    """v6.14: sin OpenGL 3.3, con un shader que no compila o con cualquier error, Inicio pasa a la versión ligera de la MISMA apariencia (nunca al astrolabio oscuro: quedaba un parche
    negro en la página amarilla), también a mitad de un GO y por donde iba; se anota UNA vez y no se vuelve a intentar hasta reiniciar."""
    app = _qapp()
    from PySide6.QtWidgets import QWidget
    import ajustes_ui
    import escena_go
    import go_ligero
    import go_vivo_proceso
    import go_vivo_ui as G
    import registro
    import un_clic_ui
    fondo = QWidget()
    fondo.resize(1200, 760)
    pagina = QWidget(fondo)
    pagina.resize(1200, 760)
    panel = un_clic_ui.PanelGo(padre=pagina)
    panel.setGeometry(20, 100, 1160, 640)
    v = types.SimpleNamespace(fondo=fondo, go_panel=panel, escena_go=escena_go.EscenaGo(fondo), _paginas={'inicio': pagina}, _pagina_actual='inicio')
    panel.conectar_escena(v.escena_go)
    dicho = []
    with parches((ajustes_ui, 'leer_prefs', lambda *a, **k: {'go_estilo': 'plano'}), (go_vivo_proceso, 'PRUEBA', 'rota'), (G, '_ROTAS', {}),
                 (registro, 'info', lambda m, *a: dicho.append(m)), (go_vivo_proceso, '_ARM', {'v': False})):          # (en Windows ARM no hay animación grande)
        esperar(G.elegida() == 'plano', 'no lee la apariencia guardada')
        fondo.show()
        G.montar(v)
        esperar(panel.viva is not None and panel.boton.isHidden() and not v.escena_go.isVisible(), 'no puso la animación grande')
        panel.empezar()
        panel.paso('voz')
        t0 = time.time()
        while type(panel.viva) is not go_ligero.VistaLigera and time.time() - t0 < 30:
            app.processEvents()
            time.sleep(0.02)
        ligera = panel.viva
        esperar(type(ligera) is go_ligero.VistaLigera and ligera.clave == 'plano', f'la animación rota se quedó puesta: {type(ligera).__name__}')
        esperar(panel.boton.isHidden() and not v.escena_go.isVisible() and ligera.isVisible(), 'salió la escena de siempre')
        esperar(panel.boton.estado == 'trabajando' and ligera.hace == 'trabaja' and ligera._e['k'] == 1, 'el GO en marcha se perdió')
        G.montar(v)
        esperar(panel.viva is ligera and G.elegida() is None and len(dicho) == 1, f'lo volvió a intentar o lo dijo {len(dicho)} veces')
        fin = []
        ligera.en_final.connect(lambda: fin.append(1))
        ligera.terminar(True)
        esperar(_hasta(lambda: fin, 12), 'la ligera no llega a su final')
    panel.reposo(forzar=True)
    fondo.hide()
    G.cerrar_todo()
    esperar(not G._VIVOS and not G._LIBRES, 'quedó un proceso de la animación en marcha')
    fondo.deleteLater()


def _hasta(f, s=30.0):
    """Atiende la ventana hasta que se cumpla (o pasen s segundos)."""
    app, t0 = _qapp(), time.time()
    while not f() and time.time() - t0 < s:
        app.processEvents()
        time.sleep(0.01)
    return bool(f())


@caso('Apariencia')
def las_diez_apariencias_tienen_su_go_ligero():
    """v6.14: Plano es la de fábrica, también para quien no tiene tarjeta gráfica: cada apariencia con animación se dibuja sin OpenGL en reposo, trabajando, al final y al fallar, sobre
    su propio fondo y con un sitio donde pulsar."""
    app = _qapp()
    import apariencias
    import go_ligero
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QColor, QImage
    foto = QImage(576, 1024, QImage.Format.Format_RGB32)
    foto.fill(QColor(10, 200, 30))
    for a in apariencias.TODAS.values():
        if not a.animacion:
            continue
        vistos = []
        for modo in ('reposo', 'trabaja', 'final', 'error'):
            v = go_ligero.VistaLigera(a.animacion, None)
            v.resize(960, 600)
            v._pedir_lienzo()
            v._tener_lienzo(v._pedido, go_ligero.F._componer(v.m, 960, 600, 1.0, ''))
            v._entra = 1.0
            if modo != 'reposo':
                v.empezar()
                v.palabras(['así', 'de', 'fácil'])
                v.foto(foto)
                v.avance(0.47)
                v.paso('voz')
                for _ in range(40):
                    v._t0 -= 0.1
                    v._estado()
                if modo != 'trabaja':
                    v.terminar(modo == 'final')
                    for _ in range(90):
                        v._t0 -= 0.1
                        v._estado()
                esperar(v._e['modo'] == modo, f"{a.clave}: se queda en {v._e['modo']}")
            im = QImage(960, 600, QImage.Format.Format_RGB32)
            v.render(im)
            vistos.append(bytes(im.copy(300, 120, 360, 360).constBits()))
            esperar(v.camino(960, 600).contains(QPointF(480, 295)) and not v.camino(960, 600).contains(QPointF(60, 60)), f'{a.clave}: no se sabe dónde pulsar')
            v.cerrar()
        esperar(len(set(vistos)) == 4, f'{a.clave}: dos momentos salen iguales')
    app.processEvents()


@caso('Apariencia')
def el_proceso_de_la_animacion_se_lanza_al_abrir():
    """v6.14: se lanza antes que nada, con la animación elegida (Plano, de fábrica), para que compile mientras se abre el programa. Si ya se vio que no hay OpenGL 3.3, ni se intenta;
    a las dos semanas o con otra versión, se vuelve a probar."""
    import json
    import tempfile
    from pathlib import Path

    import go_vivo_proceso as P
    from version import APP_VERSION
    with tempfile.TemporaryDirectory() as casa:
        prefs = Path(casa) / 'DaVinciSubtitles' / 'preferencias.json'
        prefs.parent.mkdir()

        def con(**k):
            prefs.write_text(json.dumps(k), encoding='utf-8')
            with parches((Path, 'home', classmethod(lambda cls: Path(casa))), (P, '_ARM', {'v': False})):          # (en Windows ARM no hay animación grande)
                return P._apariencia()
        esperar(con() == 'plano' and con(go_estilo='una-que-no-existe') == 'plano', 'no lanza la de fábrica')
        esperar(con(go_estilo='astrolabio_vivo') == 'astrolabio', 'no lanza la elegida')
        esperar(con(go_sin_grafica={'version': APP_VERSION, 'cuando': time.time() - 60}) is None, 'la lanza sin tarjeta gráfica')
        esperar(con(go_sin_grafica={'version': APP_VERSION, 'cuando': time.time() - 15 * 86400}) == 'plano', 'no vuelve a probar nunca')
        esperar(con(go_sin_grafica={'version': '6.0', 'cuando': time.time()}) == 'plano', 'no vuelve a probar con otra versión')


@caso('Apariencia')
def la_animacion_se_dibuja_en_otro_proceso():
    """v6.14: con el motor en un hilo de la app, alguna vez se congelaba el programa entero. Vive en un proceso hijo: órdenes por una tubería e imágenes por memoria compartida. Parada
    no dibuja; el proceso se aprovecha para la siguiente; al salir no queda ninguno."""
    import go_vivo_proceso as P
    import go_vivo_ui as G
    from PySide6.QtGui import QColor, QImage
    foto = QImage(576, 1024, QImage.Format.Format_RGB32)
    foto.fill(QColor(10, 20, 30))
    with parches((P, 'PRUEBA', 'falso')):
        t = G.Taller('plano', ventana=(640, 360), arranque=0)
        t.marcha(60)
        esperar(_hasta(lambda: t.cuadros > 3), 'no llega ninguna imagen')
        pid = t.pid_hijo
        esperar(pid and pid != os.getpid(), 'dibuja en el proceso de la app')
        esperar((t.imagen.width(), t.imagen.height()) == (640, 360) and t.estado['modo'] == 'reposo', f'{t.imagen.width()} px, {t.estado}')
        t.pedir('empezar')
        t.pedir('foto', foto)
        t.medir(800, 600)
        esperar(_hasta(lambda: t.estado['modo'] == 'trabaja' and t.imagen.width() == 800 and t.imagen.pixelColor(5, 5).blue() == 200), 'no le llegan las órdenes o la foto')
        esperar(not t._fotos, 'la memoria de la foto se queda ocupada')
        t.marcha(0)
        _hasta(lambda: False, 0.4)
        n = t.cuadros
        _hasta(lambda: False, 0.4)
        esperar(t.cuadros == n, 'parada sigue dibujando')
        t.cerrar()
        u = G.Taller('metal', ventana=(320, 200), tope=(480, 270), adaptar=False, arranque=0)
        u.marcha(30)
        esperar(_hasta(lambda: u.cuadros > 1) and u.pid_hijo == pid, 'no aprovecha el proceso que ya estaba en marcha')
        ultima = u.imagen
        hijo = u._hijo
        G.cerrar_todo()
        esperar(ultima.pixelColor(3, 3).alpha() == 255, 'la última imagen de una tarjeta se fue con su taller')
        esperar(hijo.esperar(5) and not G._VIVOS and not G._LIBRES, 'el proceso sigue vivo al salir')


@caso('Apariencia')
def inicio_no_dice_nada_solo_los_botones():
    """v6.15 (el usuario, con «Abre Resolve con tu proyecto» delante: «que no diga nada en ninguna apariencia, solo los botones deja»): quieto, al cancelar y al acabar bien (también con
    avisos), Inicio no escribe nada; solo contesta si GO no pudo empezar (20 s, y el refresco de cada poco no lo borra) o si falló. El video elegido es un botón con su nombre y su ✕."""
    app = _qapp()
    from PySide6.QtWidgets import QWidget
    import apariencias
    import registro
    import un_clic_ui
    M = principal()
    dichos = lambda p: [x for x in ('' if p.titulo.isHidden() else p.titulo._texto, p.linea.text()) if x.strip()]
    malos = []

    def mirar(cuando, quiere=False):
        app.processEvents()
        if bool(dichos(panel)) != quiere:
            malos.append(f'{clave or "clásica"}, {cuando}: {dichos(panel)}')
    con_piel = next(a.clave for a in apariencias.TODAS.values() if a.animacion)
    for clave in ('', con_piel):
        padre = QWidget()
        padre.resize(1160, 700)
        panel = un_clic_ui.PanelGo(padre=padre)
        panel.setGeometry(0, 0, 1160, 700)
        if clave:
            import go_ligero
            panel.poner_viva(go_ligero.VistaLigera(clave, padre), padre)
        padre.show()
        mirar('recién abierto')
        panel.reposo()
        mirar('quieto')
        panel.reposo('Primero arrastra tu video')
        panel.reposo()                                                      # (el refresco de cada poco)
        mirar('GO sin video', True)
        panel.reposo(forzar=True)
        mirar('tras el aviso')
        panel.empezar()
        panel.paso('voz')
        panel.linea.configure(text='Transcribiendo la voz')
        mirar('trabajando')
        panel.linea.configure(text='Bajando la voz: 3,2 de 9,6 GB')
        esperar(panel.linea.text() == '3,2 de 9,6 GB', f'la medida de una descarga: «{panel.linea.text()}»')
        panel.cancelado()
        mirar('cancelado')
        esperar(panel.boton.estado == 'listo', f'cancelado se queda en {panel.boton.estado}')
        for avisos in (0, 1):
            panel.empezar()
            with parches((registro, 'registro', lambda n=avisos: types.SimpleNamespace(lista=lambda: [types.SimpleNamespace(tiempo=time.time() + 9, nivel='aviso')] * n))):
                panel.terminar(True, 'esto no se escribe')
            mirar(f'acabado con {avisos} avisos')
            panel.reposo(forzar=True)
        panel.empezar()
        with parches((registro, 'registro', lambda: types.SimpleNamespace(lista=lambda: []))):
            panel.terminar(False, 'No pude leer el audio del video')
        mirar('fallo', True)
        panel.reposo(forzar=True)
        mirar('tras Refrescar')
        padre.hide()
        padre.deleteLater()
    esperar(not malos, '; '.join(malos))
    # el video elegido: un botón más, y su ✕ lo suelta
    hecho = []
    var = types.SimpleNamespace(v='x.mp4', set=lambda t: setattr(var, 'v', t))
    falso = types.SimpleNamespace(_go_archivo='x.mp4', video_var=var, _pintar_go_reposo=lambda **k: hecho.append(k))
    M.SubtitleApp._quitar_video_go(falso)
    esperar(falso._go_archivo is None and var.v == '' and hecho == [{'forzar': True}], f'el ✕ del video no lo suelta: {falso} {hecho}')


@caso('Apariencia')
def los_iconos_que_se_piden_existen():
    """v6.15: la tarjeta «Voz» del Inicio «Proceso» salía con un círculo vacío: pedía «ph.waveform», que esta versión de Phosphor no trae (qtawesome no avisa). Ningún .py pide uno que no esté."""
    import importlib.util as u
    fuentes = pathlib.Path(u.find_spec('qtawesome').origin).parent / 'fonts'
    hay = json.loads(next(fuentes.glob('phosphor*charmap*.json')).read_text(encoding='utf-8'))
    esperar(len(hay) > 1000, f'la fuente de iconos trae {len(hay)}')
    faltan = []
    for f in [*pathlib.Path(CODIGO).glob('*.py'), *pathlib.Path(CODIGO, 'pieles').glob('*.py')]:
        for n, linea in enumerate(f.read_text(encoding='utf-8').split('\n'), 1):
            faltan += [f'{f.name}:{n} ph.{i}' for i in re.findall(r"['\"]ph\.([a-z0-9-]+)['\"]", linea) if i not in hay]
    esperar(not faltan, '; '.join(faltan))


@caso('Apariencia')
def si_el_proceso_de_la_animacion_cae_se_relanza_una_vez():
    """v6.14: si se cierra solo o deja de dar imágenes, se lanza otro y se le cuenta por dónde iba el GO; a la segunda, se rinde (Inicio vuelve al Astrolabio) sin esperar a nadie."""
    import go_vivo_proceso as P
    import go_vivo_ui as G
    import registro
    for prueba in ('muere', 'colgada'):
        dicho, mal = [], []
        with parches((P, 'PRUEBA', prueba), (G, 'CALLADO_S', 1.0), (registro, 'info', lambda m, *a: dicho.append(m))):
            t = G.Taller('plano', ventana=(320, 200), arranque=0)
            t.fallo.connect(mal.append)
            t.marcha(60)
            t.pedir('empezar')
            t.pedir('paso', 'ia')
            esperar(_hasta(lambda: t._caidas == 1), f'{prueba}: no se entera')
            esperar(t.imagen is not None and [x[0] for x in t._guion] == ['empezar', 'paso'], f'{prueba}: se queda sin imagen o sin saber por dónde iba')
            esperar(_hasta(lambda: mal, 40), f'{prueba}: a la segunda no se rinde')
            esperar(len(mal) == 1 and len(dicho) == 1 and 'se lanza otro' in dicho[0] and not t.vivo(), f'{prueba}: {mal} {dicho}')
        G.cerrar_todo()


@caso('Apariencia')
def el_go_desde_resolve_usa_el_clip_que_ya_conoce():
    """v6.14: con el timeline de Resolve no hay archivo del usuario, pero la detección del audio ya trae la ruta del clip principal: de ahí sale la foto del final. La de otro GO, no."""
    import tempfile

    import go_vivo_ui as G
    import resolve_bridge
    ahora = time.time()
    with tempfile.NamedTemporaryFile(suffix='.mp4') as v:
        d = {'clip_principal': v.name, 'detectado_en': int(ahora)}
        with parches((resolve_bridge, 'video_detectado', lambda: d), (G, 'sacar_foto', lambda r, al=None: ('foto', r))):
            esperar(G.foto_del_timeline(ahora) == ('foto', v.name), 'no usa el clip principal')
            esperar(G.foto_del_timeline(ahora + 60) is None, 'usa el clip de un GO anterior')
            d['clip_principal'] = None                          # (clip compuesto o multicámara)
            esperar(G.foto_del_timeline(ahora) is None, 'sin clip principal')


@caso('Apariencia')
def las_palabras_del_final_salen_de_su_video():
    """v6.14: de 2 a 4 palabras seguidas y cortas, con la principal de su bloque; sin transcripción, ninguna (la animación usa «Listo»)."""
    import go_vivo_ui as G
    bloque = lambda *l: {'lines': [{'role': r, 'text': t} for r, t in l]}
    p = G.palabras_de([bloque(('context', 'esto es una cosa'), ('complement', 'cualquiera')), bloque(('context', 'así de'), ('main', '¡FÁCIL!'))])
    esperar(p == ['así', 'de', 'FÁCIL'], f'{p}')
    esperar(G.palabras_de([bloque(('main', 'electroencefalografista supercalifragilístico'))]) == [] and G.palabras_de(None) == [], 'palabras que no caben')


# ------------------------------------------------------------------------------------------------------------------------------ v6.14: las IA locales pequeñas
def _ia_extra():
    import importlib.util
    spec = importlib.util.spec_from_file_location('ia_extra_prueba', os.path.join(RAIZ, '2_recursos', 'motor_compat', 'ia_extra.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _wav48(ruta, x):
    import wave
    with wave.open(str(ruta), 'wb') as f:
        f.setnchannels(len(x))
        f.setsampwidth(2)
        f.setframerate(48000)
        f.writeframes((x.T * 32767).astype('<i2').tobytes())
    return str(ruta)


@caso('IA local')
def la_voz_se_limpia_solo_con_ruido_de_verdad():
    """AUTO: con música, con gente de fondo, sin voz o ya limpia, no se toca; con ruido se baja solo lo que falta y nunca a cero; las risas se quedan."""
    import numpy as np
    import voz_limpia as V
    base = {'voz': 0.7, 'antes': 12.0, 'despues': 40.0, 'musica': 0.0, 'gente': 0.1, 'publico': []}
    esperar(V.decidir(base)[0] == 20.0, f'{V.decidir(base)}')
    for cambio in ({'musica': 0.9}, {'gente': 1.0}, {'voz': 0.05}, {'antes': 34.0}, {'antes': None}, {'despues': 14.0}):
        esperar(V.decidir({**base, **cambio})[0] == 0.0, f'con {cambio} se limpia')
    esperar(V.decidir({**base, 'antes': -3.0})[0] == 24.0 and V.decidir({**base, 'antes': 23.0})[0] == 9.0, 'los topes')
    esperar(V.decidir({**base, 'musica': 0.9}, 'si')[0] > 0 and V.decidir(base, 'no')[0] == 0.0, '«siempre» y «nunca»')
    x, limpia = np.ones((1, 48000 * 4), np.float32) * 0.1, np.zeros((1, 48000 * 4), np.float32)
    y = V.mezclar(x, limpia, 20.0, [2.0])
    esperar(abs(float(y[0, 100]) - 0.01) < 1e-4 and abs(float(y[0, int(2.4 * 48000)]) - 0.1) < 1e-4 and y.shape == x.shape, 'queda un resto de ruido y las risas enteras')
    # medir: voz a −20 dB y fondo a −35 dB en los huecos (tonos: 440 Hz la voz)
    t = np.arange(48000 * 8) / 48000.0
    habla = (t % 2.0) < 1.2
    voz, ruido = 0.14 * np.sin(2 * np.pi * 440 * t) * habla, 0.14 * 10 ** (-15 / 20.0) * np.sin(2 * np.pi * 900 * t)
    p = [1.0 if (k * 0.032) % 2.0 < 1.2 else 0.0 for k in range(250)]
    m = V.medir((voz + ruido).astype(np.float32), voz.astype(np.float32), p, 0.032)
    esperar(m['antes'] is not None and abs(m['antes'] - 15.0) < 1.5, f'{m}')


@caso('IA local')
def la_voz_limpia_no_se_desfasa_y_llega_a_resolve_premiere_y_mp4():
    """El filtro de ia_extra con una red que no toca nada devuelve la MISMA señal (0 muestras de desfase); y el WAV va al MP4, a «AI VOICE» (Free y Studio) y al panel de Premiere."""
    import types
    import numpy as np
    import director_sonido
    import motor_compat
    import premiere
    import render_sin_resolve as RSR
    import voz_activa
    import voz_limpia as V
    X, carpeta = _ia_extra(), pathlib.Path(tempfile.mkdtemp(prefix='cc_voz_'))
    modelo = pathlib.Path(RAIZ) / '2_recursos' / 'edicion_pro' / 'modelos' / 'deepfilternet3'

    class Red:
        def run(self, _que, e):
            n = e['feat_erb'].shape[2]
            c = np.zeros((1, 5, n, 96, 2), np.float32)
            c[0, 2, :, :, 0] = 1.0
            return np.ones((1, 1, n, 32), np.float32), c
    w = types.SimpleNamespace(_sesion_cpu=lambda *_a: Red(), progreso=lambda *_a: None)
    x = np.random.default_rng(3).standard_normal((2, 48000 * 33 + 77)).astype(np.float32) * 0.1
    np.save(carpeta / 'e.npy', x)
    X.voz_limpia({'entrada': carpeta / 'e.npy', 'salida': carpeta / 's.npy', 'modelo': modelo}, w)
    y = np.load(carpeta / 's.npy')
    esperar(y.shape == x.shape and float(np.abs(y - x).max()) < 1e-4, f'el filtro cambia o corre la señal: {float(np.abs(y - x).max()):.4f}')
    ruido = np.random.default_rng(4).standard_normal(48000 * 6).astype(np.float32) * 0.05
    voz = (0.3 * np.sin(2 * np.pi * 300 * np.arange(48000 * 6) / 48000.0) * ((np.arange(48000 * 6) / 48000.0 % 2.0) < 1.2)).astype(np.float32)
    ruta = _wav48(carpeta / 'v.wav', np.stack([voz + ruido] * 2))
    p = [1.0 if (k * 0.032) % 2.0 < 1.2 else 0.0 for k in range(188)]
    notas = {g: [0.0] * 12 for g in ('voz', 'risa', 'canto', 'aplauso', 'publico', 'musica')}
    with parches((V, 'CARPETA', carpeta), (V, 'modo', lambda: 'auto'), (voz_activa, 'probabilidad', lambda *_a, **_k: (p, 0.032)), (motor_compat, 'sonidos', lambda *_a: notas),
                 (motor_compat, 'voz_limpia', lambda x, *_a, **_k: np.repeat(voz[None], len(x), 0)), (director_sonido, '_pistas_propias', lambda: ['SFX'])):
        antes, mp4 = RSR._leer_audio(ruta), RSR.mezclar_audio(ruta, [], 6.0)
        hueco = slice(int(1.4 * 48000), int(1.9 * 48000))
        esperar(float(np.std(mp4[0, hueco])) < 0.35 * float(np.std(antes[0, hueco])), 'el MP4 sigue con ruido')
        c = np.correlate(mp4[0, 48000:52000], antes[0, 47900:52100], 'valid')
        esperar(int(np.argmax(c)) == 100, f'desfase de {int(np.argmax(c)) - 100} muestras')
        plan = V.al_plan({'eventos': [{'tipo': 'corte'}]}, ruta, {'segmentos': [(0.0, 2.0), (3.0, 5.5)]})
        e = plan['eventos'][-1]
        esperar(e['tipo'] == 'voz_ai' and abs(e['dur'] - 4.5) < 0.001 and pathlib.Path(e['archivo']).is_file() and plan['eventos'][0] == {'tipo': 'corte'}, f'{e}')
        ya = {'eventos': [{'tipo': 'voz_ai', 'archivo': 'x'}]}
        esperar(V.al_plan(ya, ruta) is ya, 'el AI Sound Director ya puso la suya')
        pedido = premiere.armar_pedido(ruta, {'ruta': ruta}, [], voz=V.archivo(ruta))
        esperar(pathlib.Path(pedido['voz']['ruta']).is_file() and 'voz' not in premiere.armar_pedido(ruta, {'ruta': ruta}, [], secuencia={'id_secuencia': '1'}, voz='x.wav'), 'el pedido a Premiere')
        with parches((V, 'modo', lambda: 'no')):
            esperar(np.array_equal(V.para_mp4(ruta, antes), antes) and V.al_plan(None, ruta) is None and V.archivo(ruta) is None, 'apagada cambia algo')
    jsx = open(os.path.join(RAIZ, '2_recursos', 'premiere', 'com.cinecaptions.premiere', 'jsx', 'colocar.jsx'), encoding='utf-8').read()
    esperar('CC.ponerVoz = function' in jsx and 'res.voz = CC.ponerVoz(' in jsx and 'setMute(1)' in jsx, 'el panel de Premiere no la pone')


@caso('IA local')
def las_pausas_cortan_donde_calla_la_voz():
    """Los tiempos de la IA de voz se estiran o llegan tarde: con los tramos de Silero no se corta una sílaba, se quita más aire y no se pierde ninguna palabra."""
    import pausas
    import voz_activa as A
    ps = [('Compra', 0.80, 1.20), ('la', 1.20, 1.35), ('luz', 1.35, 3.30), ('Hola', 3.62, 3.90), ('mi', 3.90, 4.00), ('gente', 4.00, 4.30), ('fin', 6.60, 6.90)]
    ps = [{'word': w, 'start': a, 'end': b} for w, a, b in ps]
    tramos = [(0.70, 1.70), (3.32, 4.55), (6.50, 6.95)]                     # «luz» acaba en 1,70 y «Hola» empieza en 3,32
    q = A.corregir(ps, tramos)
    esperar([p['word'] for p in q] == [p['word'] for p in ps] and q[2]['end'] <= 1.81 and q[3]['start'] == 3.32 and q[0]['start'] == 0.70 and q[5]['end'] == 4.55, f'{q}')
    esperar(all(a['end'] <= b['start'] + 0.021 for a, b in zip(q, q[1:])) and ps[2]['end'] == 3.30, 'orden y copia')
    antes, ahora = pausas.calcular(ps, 8.0, 30, 'normal'), pausas.calcular(ps, 8.0, 30, 'normal', voz=tramos)
    dentro = lambda info, t: any(a <= t <= b for a, b in info['segmentos'])      # noqa: E731
    esperar(ahora['quitado'] > antes['quitado'] and all(dentro(ahora, t) for a, b in tramos for t in (a + 0.01, b - 0.01)), f'{antes} → {ahora}')
    esperar(len(pausas.remapear_palabras(ahora['palabras'], ahora['segmentos'])) == len(ps), 'se pierde una palabra')
    esperar(A.corregir(ps, []) == ps and 'palabras' not in antes, 'sin Silero, lo de siempre')
    esperar(A.en_tramos([0.0, 0.4, 0.9, 0.9, 0.9, 0.2, 0.2, 0.8, 0.9, 0.9, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.6, 0.0], 0.032) == [(0.032, 0.32)], 'une huecos cortos y no se fía de un chasquido')


@caso('IA local')
def el_sentido_de_la_frase_manda_sobre_la_palabra_suelta():
    """semantica.afinar con vectores inventados: fuera el motion que la frase no apoya, dentro el que nadie nombró; nunca en un dicho, en un «no» ni cambiando uno bueno."""
    import motions_tema as M
    import semantica as SE
    n = {'luna': 0.09, 'calendario': 0.01, 'casa': 0.0}
    esperar(SE.elegir(n, [('calendario', True)]) == (set(), 'luna', 0.09), f"{SE.elegir(n, [('calendario', True)])}")
    esperar(SE.elegir(n, [('calendario', False)], hecha=True)[1] == '' and SE.elegir(n, [], ['luna'])[1] == '', 'dichos y negaciones')
    esperar(SE.elegir({'casa': 0.04, 'plano': 0.2}, [('casa', False)]) == ({'casa'}, '', 0.0), 'el diccionario manda')
    for nota, comun, queda in ((0.022, False, True), (0.0, False, False), (0.045, True, True), (0.029, True, False)):      # (Apple Silicon mueve la nota ±0,004; los extremos, ±0,01)
        for ruido in (-0.005, 0.0, 0.005):
            esperar(('casa' in SE.elegir({'casa': nota + ruido}, [('casa', comun)])[0]) == queda, f'con {nota + ruido} cambia de idea')
    voz = [{'word': w, 'start': k * 0.4, 'end': k * 0.4 + 0.3} for k, w in enumerate('Duermo mal desde hace semanas'.split())]
    crudos = M.momentos(voz, 'es')
    import numpy as np
    with parches((SE, 'disponible', lambda: True), (SE, 'parecidos', lambda fr: [n for _f in fr]), (SE, 'catalogo', lambda: (['luna'], np.eye(1, 4, dtype=np.float32), None)),
                 (SE, 'vectores', lambda ts, para='query': np.array([[1.0 if t.startswith('duerm') else 0.1, 0, 0, 0] for t in ts], np.float32))):
        r = SE.afinar([dict(m) for m in crudos], voz, 'es')
    esperar([(m['objeto'], m['i']) for m in r if m.get('sentido')] == [('luna', 0)] and not any(m['objeto'] == 'calendario' for m in r), f'{r}')
    esperar(all(k in r[0] for k in ('t', 'dicho', 'peso', 'k', 'tema', 'comun')), 'le falta algo que planear usa')


@caso('IA local')
def sin_los_modelos_todo_sigue_igual():
    """Ni un cambio en el MP4, en el plan de Resolve, en las pausas ni en los motions si los archivos de las IA no están; y ningún error."""
    import numpy as np
    import edicion_pro_persona as PE
    import motions_tema as M
    import registro
    import render_sin_resolve as RSR
    import semantica as SE
    import voz_activa as A
    import voz_limpia as V
    carpeta, mal = pathlib.Path(tempfile.mkdtemp(prefix='cc_sin_ia_')), []
    x = np.random.default_rng(1).standard_normal((2, 48000 * 2)).astype(np.float32) * 0.05
    ruta = _wav48(carpeta / 'a.wav', x)
    with parches((V, 'CARPETA', carpeta), (V, 'modelo', lambda: None), (V, 'modo', lambda: 'auto'), (A, 'CARPETA', carpeta), (PE, 'ruta_modelo_detector', lambda _n: None),
                 (SE, 'CARPETA', carpeta), (registro, 'excepcion', lambda *a, **k: mal.append(k))):
        antes = RSR._leer_audio(ruta)
        esperar(np.array_equal(RSR.mezclar_audio(ruta, [], 2.0)[:, :antes.shape[1]], antes), 'cambia el audio')
        esperar(V.al_plan(None, ruta) is None and V.archivo(ruta) is None and A.tramos(ruta) == [], 'inventa algo')
        c = M.momentos([{'word': w, 'start': k * 0.4, 'end': k * 0.4 + 0.3} for k, w in enumerate('compramos una casa nueva'.split())], 'es')
        esperar(not SE.disponible() and SE.afinar(c, [{'word': 'casa', 'start': 0.0}], 'es') is c and SE.parecidos(['hola']) == [{}], 'los motions')
    esperar(not mal, f'{mal}')


@caso('IA local')
def las_ia_pequenas_viajan_enteras_y_con_su_licencia():
    """El motor sabe hacer lo que motor_compat le pide, los modelos y sus licencias están, el catálogo de motions tiene sus vectores y lo que pesa más de 100 MB va por descarga con huella."""
    import motions_tema_lexico as LX
    import motor_compat
    import semantica as SE
    X, modelos = _ia_extra(), pathlib.Path(RAIZ) / '2_recursos' / 'edicion_pro' / 'modelos'
    s = open(os.path.join(RAIZ, '2_recursos', 'motor_compat', 'worker.py'), encoding='utf-8').read()
    for op in X.OPERACIONES:
        esperar(f"'{op}'" in s and hasattr(motor_compat, op), f'{op}: no llega al motor')
    for f in ('deepfilternet3/deepfilter.onnx', 'deepfilternet3/deepfilter-auxiliary.bin', 'silero_vad.onnx', 'LICENCIA_deepfilternet3.txt', 'LICENCIA_silero_vad.txt'):
        esperar((modelos / f).is_file(), f'falta {f}')
    esperar(all(p.stat().st_size < 100 * 1024 * 1024 for p in modelos.rglob('*') if p.is_file()), 'un modelo no cabe en GitHub')
    esperar(all(len(sha) == 64 and tam > 0 for _n, _r, tam, sha in SE.ARCHIVOS) and '/resolve/main/' not in SE.BASE, 'descarga sin huella o sin versión fija')
    v = SE._leer(modelos.parent / 'motions_vectores.npz')
    viejos = [n for n, f in LX.OBJETOS.items() if n not in v or v[n][0] != SE._huella(SE._textos(n, f))]
    esperar(len(viejos) <= len(LX.OBJETOS) // 4, f'vectores del catálogo sin rehacer (herramientas_dev/hacer_vectores_motions.py): {viejos[:12]}')
    if viejos:
        AVISOS.append(f'{len(viejos)} motions sin su vector al día: python 1_codigo/herramientas_dev/hacer_vectores_motions.py')


# ---------------------------------------------------------------------------------------------------------------------------------------
# v6.14, rapidez de las IAs: la prioridad de los motores, la IA de texto que se prepara en la RAM mientras habla la voz, el aparcado entre GO y GO, el paso
# grabado que falla y el motor que se queda sin programa. Con un motor falso que habla el mismo protocolo (sin torch, sin tarjeta).
# ---------------------------------------------------------------------------------------------------------------------------------------
MOTOR_FALSO = r'''
import json, sys, time
def di(x): sys.stdout.write(x + '\n'); sys.stdout.flush()
modelo = sys.argv[sys.argv.index('--modelo') + 1]; espera = '--espera' in sys.argv
visto = ['espera' if espera else 'tarjeta']
di('LISTA|x')
for l in sys.stdin:
    l = l.strip()
    if l == 'salir': break
    if l == 'aparcar': visto.append('aparcar'); di('APARCADA|0.60')
    elif l == 'tarjeta': visto.append('tarjeta'); time.sleep(0.6); di('OCUPADA|')
    elif l:
        d = json.loads(l); visto.append('pedido')
        if modelo == 'gemma4' and 'SIN SITIO' in open(d['entrada'], encoding='utf-8').read(): di('ERROR|OutOfMemoryError: CUDA out of memory'); continue
        json.dump({'modelo': modelo, 'visto': visto, 'correcciones': {}, 'pesos': {}, 'emojis': {}}, open(d['salida'], 'w', encoding='utf-8')); di('LISTO|' + d['salida'])
di('FIN|')
'''


@contextlib.contextmanager
def motores_falsos(modelo='gemma4', libre=12.0, total=16.0, ram=32.0):
    carpeta = tempfile.mkdtemp(prefix='cc_motor_')
    guion = pathlib.Path(carpeta, 'motor.py')
    guion.write_text(MOTOR_FALSO, encoding='utf-8')
    antes = ia_texto._SRV['s'], motor_voz._SRV_VOZ['s'], dict(motor_voz._LIBRE)
    ia_texto._SRV['s'] = motor_voz._SRV_VOZ['s'] = None
    with parches((motor_voz, 'python_motor', lambda: sys.executable), (motor_voz, 'carpeta', lambda: pathlib.Path(carpeta)), (motor_voz, 'esperar_puesta_al_dia', lambda *a, **k: None),
                 (motor_voz, 'vram_total_gb', lambda: total), (motor_voz, 'vram_libre_gb', lambda: libre), (motor_voz, 'ram_libre_gb', lambda: ram), (motor_voz, 'resolve_abierto', lambda: True),
                 (motor_voz, 'modelo_texto', lambda *a, **k: modelo), (motor_voz, 'modelos_texto_descargados', lambda: ['gemma4', '1.7B']), (motor_voz, 'info_instalado', lambda: {'modelo_texto': 'gemma4'}),
                 (motor_voz, 'ES_MAC', False), (ia_texto, 'script', lambda: guion), (motor_voz, 'script_motor', lambda: guion), (ia_texto, '_leer_cache', lambda c: None),
                 (ia_texto, '_guardar_cache', lambda c, d: None), (ia_texto, '_reg', lambda: None)):
        ia_texto._PREFERIDO['m'], ia_texto._QUIERE_VER[0], ia_texto._SIN_PRECARGA[0], ia_texto._RETENIDA[0] = None, False, False, False
        ia_texto._FALLOS.update(n=0, avisado=False)
        try:
            yield
        finally:
            for s in (ia_texto._SRV['s'], motor_voz._SRV_VOZ['s']):
                if s is not None:
                    s.cerrar()
            ia_texto._SRV['s'], motor_voz._SRV_VOZ['s'] = antes[0], antes[1]
            motor_voz._LIBRE.update(antes[2])
            ia_texto._PREFERIDO['m'], ia_texto._QUIERE_VER[0] = None, False
            ia_texto._FALLOS.update(n=0, avisado=False)
            shutil.rmtree(carpeta, ignore_errors=True)


@caso('IA de texto')
def ia_se_prepara_en_la_ram_mientras_habla_la_voz_y_se_aparca_entre_go_y_go():
    with motores_falsos():
        esperar(ia_texto.preparar() and not ia_texto._dentro(ia_texto._SRV['s']), 'preparar() tiene que arrancar sin tocar la tarjeta')
        esperar(ia_texto._cargada() is None and motor_voz.vram_para_ia_gb() == 12.0, 'lo que espera en la RAM no cuenta como sitio que se pueda soltar')
        proceso = ia_texto._SRV['s'].p.pid
        ia_texto.precargar()
        esperar(ia_texto._cargada() == 'gemma4', 'al acabar la voz sube a la tarjeta')
        d, motivo = ia_texto._consulta({'modo': 'x'}, 'x', '')
        esperar(d and d['visto'] == ['espera', 'tarjeta', 'pedido'], f'{d} {motivo}')
        ia_texto.liberar()
        s = ia_texto._SRV['s']
        esperar(s is not None and s.vivo() and not ia_texto._dentro(s), 'soltar la tarjeta no cierra el proceso: queda aparcado')
        d, _m = ia_texto._consulta({'modo': 'x'}, 'x', '')
        esperar(d['visto'][-2:] == ['aparcar', 'pedido'] and ia_texto._SRV['s'].p.pid == proceso, f'el GO siguiente usa el mismo proceso: {d}')
        ia_texto.liberar(cerrar=True)
        esperar(ia_texto._SRV['s'] is None and not s.vivo(), 'cerrar=True lo cierra del todo')
    with motores_falsos(libre=11.2):                                        # la voz aparcada retiene 0,6 GB: con ellos la grande cabe (pide 11,5), sin ellos no
        motor_voz._SRV_VOZ['s'] = voz = motor_voz._ServidorVoz('1.7B')
        ia_texto._QUIERE_VER[0] = True
        ia_texto._SRV['s'] = grande = ia_texto._Servidor('gemma4', espera=True)
        motor_voz.liberar()
        esperar(voz.vivo() and not voz.ocupa and motor_voz.retenido_gb(voz) == 0.6 and motor_voz.vram_para_ia_gb() > 11.7, 'aparcada dice lo que retiene, y cuenta como recuperable')
        ia_texto.precargar()
        esperar(ia_texto._SRV['s'] is grande and grande.vivo() and motor_voz._SRV_VOZ['s'] is None and not voz.vivo(),
                'si a la grande le falta lo que retiene la voz, se cierra la voz: antes se tiraba la grande y entraba la ligera')
    with motores_falsos(total=8.0, libre=6.0, modelo='1.7B'):              # (en una tarjeta pequeña hasta el resto del proceso estorba a Resolve)
        ia_texto.precargar()
        s = ia_texto._SRV['s']
        ia_texto.liberar()
        esperar(ia_texto._SRV['s'] is None and not s.vivo(), 'con 8 GB se cierra, como siempre')


@caso('IA de texto')
def ia_que_ya_no_cabe_al_volver_de_la_ram_cae_a_la_ligera():
    with motores_falsos():
        ia_texto.preparar()
        d, _m = ia_texto._consulta({'modo': 'x', 'texto': 'SIN SITIO'}, 'x', '')
        esperar(d and d['modelo'] == '1.7B' and ia_texto._PREFERIDO['m'] == '1.7B', f'sin memoria para la grande tiene que contestar la ligera: {d}')
    with motores_falsos(modelo='1.7B', libre=5.0):                          # la grande esperaba en la RAM y al acabar la voz solo cabe la ligera
        ia_texto._SRV['s'] = grande = ia_texto._Servidor('gemma4', espera=True)
        ia_texto.precargar()
        esperar(ia_texto._cargada() == '1.7B' and not grande.vivo(), 'la que no cabe se cierra y sube la que sí')


@caso('IA de texto', solo_windows=True)
def motores_con_prisa_en_go_y_sin_prisa_al_elegir_video():
    import ctypes
    k = ctypes.WinDLL('kernel32')
    k.GetPriorityClass.argtypes = [ctypes.c_void_p]
    clase = lambda s: k.GetPriorityClass(int(s.p._handle))         # noqa: E731
    with motores_falsos():
        with parches((motor_voz, '_leer_preferencia', lambda: 'qwen3'), (motor_voz, 'instalado', lambda: True), (motor_voz, 'falta_de_voz', lambda: []),
                     (motor_voz, 'poniendo_al_dia', lambda: False), (motor_voz, 'modelo_voz_para_ahora', lambda: '1.7B')):
            esperar(motor_voz.preparar(), 'al elegir un video, el motor de voz se prepara')
            s = motor_voz._SRV_VOZ['s']
            esperar(clase(s) == 0x4000 and not s.en_tarjeta, 'sin prisa y sin tocar la tarjeta: Resolve puede estar usándola')
            motor_voz.precargar()
            esperar(motor_voz._SRV_VOZ['s'] is s and s.en_tarjeta and clase(s) == 0x20, 'al pulsar GO, el mismo motor sube a la tarjeta con prioridad normal (con el PC ocupado no le tocaba turno)')
            esperar(not s.ocupa and not motor_voz._otro_mejor(s, '0.6B') and motor_voz.vram_para_ia_gb() == 12.0,
                    'mientras sube, su memoria aún no es «liberable»: contándola, GO creía que cabía otro modelo y tiraba el que acababa de preparar')
            fin = time.time() + 10
            while not s.ocupa and time.time() < fin:
                time.sleep(0.05)
            esperar(s.ocupa and motor_voz.vram_para_ia_gb() > 12.0 and motor_voz._otro_mejor(s, '0.6B'), 'cuando confirma que está en la tarjeta, sí cuenta')
            ia_texto.precargar()
            esperar(clase(ia_texto._SRV['s']) == 0x20, 'la IA de texto, también')


@caso('IA de texto')
def motor_texto_sin_programa_se_cierra_y_sin_paso_grabado_sigue():
    carpeta = os.path.join(RAIZ, '2_recursos', 'motor_qwen')
    muerto = subprocess.Popen([sys.executable, '-c', 'pass'])
    muerto.wait()
    t0 = time.time()
    p = subprocess.run([sys.executable, '-B', '-c', 'import sys, time; sys.path.insert(0, sys.argv[1]); import motor_texto; motor_texto.vigilar_padre(); time.sleep(25); print("sigo")', carpeta],
                       env=dict(os.environ, CINECAPTIONS_PADRE=str(muerto.pid)), capture_output=True, text=True, timeout=60)
    esperar('sigo' not in p.stdout and time.time() - t0 < 24, 'si el programa se cerró mientras el motor arrancaba, el motor también')
    motor = importlib.util.spec_from_file_location('motor_texto_prueba', os.path.join(carpeta, 'motor_texto.py'))
    mt = importlib.util.module_from_spec(motor)
    motor.loader.exec_module(mt)
    mt.decir = lambda *a: None

    class Ids:
        shape = (1, 2)

        def __getitem__(self, _i):
            return [9, 9]
    class Salida:                                                   # noqa: E301
        def __getitem__(self, corte):
            return ['generate()', corte[1].start]
    modelo = types.SimpleNamespace(generate=lambda **k: Salida())
    tok = types.SimpleNamespace(pad_token_id=0, eos_token_id=1)
    torch = types.SimpleNamespace(inference_mode=contextlib.nullcontext)
    apagado = []

    def grabado(e):
        def generar(*a, **k):
            raise e
        return types.SimpleNamespace(sirve=lambda m: True, generar=generar, apagar=lambda: apagado.append(1))
    antes = {n: sys.modules.get(n) for n in ('torch', 'pasos_grabados')}
    try:
        sys.modules['torch'], sys.modules['pasos_grabados'] = torch, grabado(ValueError('no se dejó grabar'))
        esperar(mt._escribir_respuesta(modelo, tok, {'input_ids': Ids()}, 5) == ['generate()', 2] and apagado, 'si el paso no se graba, generate() como siempre')
        sys.modules['pasos_grabados'] = grabado(RuntimeError('CUDA out of memory'))
        try:
            mt._escribir_respuesta(modelo, tok, {'input_ids': Ids()}, 5)
            esperar(False, 'la falta de memoria tiene que llegar a responder(), que parte el lote')
        except RuntimeError:
            pass
    finally:
        for n, m in antes.items():
            sys.modules.pop(n, None) if m is None else sys.modules.__setitem__(n, m)


@caso('IA de texto')
def motores_en_espera_no_tocan_la_tarjeta_hasta_que_se_lo_digan():
    """Los dos servidores de verdad con la carga sustituida: en un equipo donde no se puede preparar en la RAM (una tarjeta sin bf16), esperar es ESPERAR: subían a la tarjeta
    a la vez que la voz."""
    carpeta = os.path.join(RAIZ, '2_recursos', 'motor_qwen')
    comun = 'import sys, time, types\nsys.path.insert(0, %r)\ntorch = types.ModuleType("torch"); torch.get_num_threads = lambda: 4; torch.set_num_threads = lambda n: None; sys.modules["torch"] = torch\n' % carpeta
    texto = ('import motor_texto as m\nm.adelantar_pesos = lambda c: None\nm.cargar = lambda p, en_ram=False: None if en_ram else (m.decir("ESTADO", "EN_TARJETA"), (None, object(), "repo", "cuda:0"))[1]\n'
             'm.calentar = lambda t, mo: None\nm.analizar_con = lambda *a: m.decir("LISTO", "x")\nm.servidor("1.7B", 3, True)\n')
    voz = ('import motor_qwen as q\nclass M: sitio = None\ndef cargar(a, b, en_ram=False):\n    if en_ram: raise q.SinRam()\n    q.decir("ESTADO", "EN_TARJETA"); return M(), "cuda:0", "1.7B"\n'
           'q.cargar_modelo = cargar; q.calentar = lambda *a: None; q.transcribir_con = lambda *a, **k: q.decir("LISTO", "x")\nq.servidor("1.7B", "auto", 3, True)\n')
    for nombre, guion, pedido in (('texto', texto, '{"entrada":"a","salida":"b"}'), ('voz', voz, '{"audio":"a","salida":"b"}')):
        p = subprocess.Popen([sys.executable, '-B', '-u', '-c', comun + guion], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        lineas = []
        h = threading.Thread(target=lambda: [lineas.append(x.strip()) for x in p.stdout], daemon=True)
        h.start()
        fin = time.time() + 60
        while not any(x.startswith('LISTA|') for x in lineas) and p.poll() is None and time.time() < fin:
            time.sleep(0.05)
        time.sleep(0.4)
        antes = list(lineas)
        try:
            p.stdin.write('tarjeta\n' + pedido + '\nsalir\n')
            p.stdin.flush()
        except OSError:
            pass
        p.wait(timeout=60)
        h.join(5)
        esperar(any(x.startswith('LISTA|') for x in antes) and 'ESTADO|EN_TARJETA' not in antes, f'{nombre}: esperando no puede ocupar la tarjeta: {antes} {p.stderr.read()[-600:]}')
        i = lineas.index('ESTADO|EN_TARJETA') if 'ESTADO|EN_TARJETA' in lineas else -1
        esperar(i >= 0 and lineas.count('ESTADO|EN_TARJETA') == 1 and 'OCUPADA|' in lineas[i:] and 'LISTO|x' in lineas[i:], f'{nombre}: cuando se lo dicen, sube una vez y contesta: {lineas}')


@caso('IA de texto')
def ias_se_preparan_para_solo_el_ultimo_video_y_no_durante_un_go():
    import preparar_ias as PI
    hechas = []
    with parches((PI, 'ESPERA_S', 0.05), (PI, '_quiere', lambda: True), (PI, '_ojos', lambda: False), (motor_voz, 'motor_para', lambda c: 'qwen3'), (motor_voz, 'preparar', lambda: hechas.append('voz')),
                 (ia_texto, 'preparar', lambda ojos=False, prisa=True: hechas.append(('texto', ojos, prisa))), (ia_texto, 'precargar', lambda: hechas.append('tarjeta')),
                 (motor_voz, 'modo_gpu', lambda: 'secuencial')):
        for h in [PI.al_elegir_video(v) for v in ('a.mp4', 'b.mp4', 'c.mp4')]:
            h.join(10)
        esperar(hechas == ['voz', ('texto', False, False)], f'pasar de un video a otro prepara las IAs una sola vez: {hechas}')
        hechas.clear()
        PI.al_elegir_video('d.mp4', ocupado=lambda: True).join(10)
        PI.al_elegir_video('d.mp4', con_texto=lambda: False).join(10)
        esperar(hechas == ['voz'], f'con un GO en marcha nada, y sin IA de texto en ese GO solo la voz: {hechas}')
        hechas.clear()
        PI.texto_en_go()
        with parches((motor_voz, 'modo_gpu', lambda: 'residente')):
            PI.texto_en_go()
        esperar(hechas == [('texto', False, True), 'tarjeta'], f'al pulsar GO: en la RAM si la tarjeta es de la voz, directa si caben las dos: {hechas}')


sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import casos_sonido  # noqa: E402,F401 (el grupo «Sonido»)
import casos_animaciones  # noqa: E402,F401 (el grupo «Animaciones»)
import casos_todo  # noqa: E402,F401 (el grupo «Todo por ti»)
import casos_montaje  # noqa: E402,F401 (el grupo «Montaje»)
import casos_planos  # noqa: E402,F401 (los 15 planos propios, también en «Montaje»)
import casos_instalador  # noqa: E402,F401 (lo que viaja en el programa y qué IA se baja: en «Código»)


def _video_de_prueba(ruta, cuadro, segundos, fps=30, w=96, h=160):
    """Un MP4 con lo que devuelva cuadro(t) (alto, ancho, 3)."""
    import av
    import numpy as np
    with av.open(str(ruta), 'w') as c:
        s = c.add_stream('libx264', rate=fps)
        s.codec_context.width, s.codec_context.height, s.codec_context.pix_fmt = w, h, 'yuv420p'
        s.codec_context.options = {'crf': '10'}
        for k in range(int(segundos * fps)):
            for p in s.encode(av.VideoFrame.from_ndarray(np.ascontiguousarray(cuadro(k / fps)), format='rgb24')):
                c.mux(p)
        for p in s.encode(None):
            c.mux(p)
    return str(ruta)


@caso('IA local')
def el_pulso_sigue_a_la_musica_y_el_golpe_cae_en_el_compas():
    """ritmo.py: con los golpes de verdad (también si la canción cambia de velocidad) y el gancho en el primer tiempo; sin ritmo o sin modelo, bpm.py como siempre."""
    import bpm
    import edicion_pro_persona as PE
    import ritmo
    golpes, t = [], 0.4
    while t < 30:
        golpes.append(t)
        t += 0.5 + 0.02 * (t / 30.0)                                         # (se va frenando: un tempo fijo acabaría a contratiempo)
    i = ritmo.resumir(golpes, golpes[::4])
    esperar(i and 112 < i['bpm'] < 120 and i['ia'], f'{i and i["bpm"]}')
    g = bpm.golpes_hasta(i, 40.0, 1.0)
    esperar(all(abs(a - (b - 1.0)) < 0.002 for a, b in zip(g, golpes[2:])) and g[-1] > 39.0, 'no son los de la música o no sigue después del último')
    d = bpm.desplazamiento_para(i, 2.7)
    esperar(any(abs(c - d - 2.7) < 0.002 for c in golpes[::4]) and d >= 0, f'el gancho no cae en un primer tiempo: {d}')
    esperar(ritmo.resumir([0.5, 1.7, 1.9, 4.0, 4.2, 7.0, 7.1, 8.0, 9.9], []) is None, 'una voz no es un ritmo')
    fijo = {'bpm': 120.0, 'periodo': 0.5, 'fase': 0.25, 'beats': [], 'confianza': 1.0}
    esperar(bpm.golpes_hasta(fijo, 1.3) == [0.25, 0.75, 1.25] and bpm.desplazamiento_para(fijo, 1.0) == 0.25, 'lo de antes ha cambiado')
    with parches((PE, 'ruta_modelo_detector', lambda _n: None)):
        esperar(ritmo.afinar('x.mp3', fijo) is fijo and ritmo.del_video('x.mp4', {'musica': True}) == {}, 'sin modelo')


@caso('IA local')
def la_camara_lenta_no_toca_la_voz_ni_la_duracion_y_es_un_clip_para_todos():
    """camara_lenta.py: solo en un hueco sin voz, con movimiento y sin corte de plano; empieza y acaba en su cuadro; un .mov ya hecho, debajo de los captions; si el equipo es lento, nada."""
    import av
    import numpy as np
    import camara_lenta as C
    import edicion_pro_fuera as FUERA
    import motor_compat
    esperar(abs(C.curva(0.0)) < 1e-9 and abs(C.curva(1.0) - 1.0) < 1e-9 and all(C.curva(k / 200) < C.curva((k + 1) / 200) for k in range(200)), 'la curva vuelve atrás')
    esperar((C.curva(0.51) - C.curva(0.49)) / 0.02 < 0.45 and (C.curva(0.01) - C.curva(0.0)) / 0.01 < 1.1, 'no frena en el centro o sale de golpe')
    ps = [{'word': 'uno', 'start': 0.2, 'end': 2.0}, {'word': 'dos', 'start': 3.4, 'end': 5.0}, {'word': 'tres', 'start': 7.0, 'end': 8.0}]
    h = C.huecos(ps, 8.0, [(6.6, 8.0)])
    esperar(h == [(2.08, 3.32), (5.08, 6.52)], f'{h}')
    corte = lambda a, b: [(a + k * 0.1, 40.0 if k == 6 and a > 4 else 5.0) for k in range(12)]      # noqa: E731
    r = C.elegir(h, corte, 8.0)
    esperar(len(r) == 1 and 2.08 <= r[0]['t0'] < r[0]['t1'] <= 3.32, f'{r}')
    esperar(C.elegir(h, lambda a, b: [(a + k * 0.1, 0.4) for k in range(12)], 8.0) == [] and C.elegir(h, corte, 8.0, [(2.0, 3.4)]) == [], 'sin movimiento o en un sitio ocupado')
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_lenta_'))

    def bola(t):
        a = np.full((160, 96, 3), 30, np.uint8)
        x = int(10 + 25 * t)
        a[70:86, x:x + 10] = (250, 250, 250)
        return a
    v, hechos = _video_de_prueba(carpeta / 'v.mp4', bola, 3.0), []

    def falso(cuadros, pares, _m, progreso=None):
        hechos.extend(pares)
        return np.stack([(cuadros[i] * (1 - t) + cuadros[i + 1] * t).astype(np.uint8) for i, t in pares]), True
    with parches((C, 'modelo', lambda: 'rife'), (motor_compat, 'intermedios', falso)):
        sal = C.grabar(v, 1.0, 2.0, 96, 160, 30.0, carpeta)
        esperar(sal is not None and hechos, 'no sale el clip')
        with av.open(str(sal)) as c:
            xs = [float((f.to_ndarray(format='rgb24')[78, :, 0] > 140).nonzero()[0].mean()) for f in c.decode(video=0)]
        esperar(len(xs) == 30 and abs(xs[0] - 39.5) < 2 and abs(xs[-1] - 63.6) < 3 and all(b >= a - 0.6 for a, b in zip(xs, xs[1:])), f'{len(xs)} cuadros: {xs[0]} → {xs[-1]}')
        esperar(xs[16] - xs[13] < 0.6 * (xs[8] - xs[5]), 'no se frena en el centro')
        with parches((C, 'TOPE_CUADRO_S', -1.0)):
            esperar(C.grabar(v, 0.5, 1.7, 96, 160, 30.0, carpeta) is None and not list(carpeta.glob('*.tmp.mov')), 'en un equipo lento debe dejarlo')
    esperar(FUERA.ORDEN['fondo'] < FUERA.ORDEN['subs'] and C.en_el_plan({}, {}, {}, v, 96, 160, carpeta) == [], 'capa y apagada')
    lua = open(os.path.join(RAIZ, '2_recursos', 'resolve_scripts', 'CineCaptions_EdicionPro.lua'), encoding='utf-8').read()
    esperar('fondo = "PRO-FONDO"' in lua, 'Resolve no conoce esa capa')


@caso('IA local')
def lo_pegado_sigue_al_punto_y_no_salta():
    """seguimiento.py: el clip queda centrado en el punto en cada cuadro, no tiembla ni salta si el punto se pierde y va horneado (vale en los cuatro destinos)."""
    import av
    import numpy as np
    import edicion_pro_fuera as FUERA
    import seguimiento as S
    t = [k * 0.05 for k in range(24)]
    c = S.limpiar({'t': t, 'x': [0.3 + 0.35 * k for k in t], 'y': [0.4 + 0.1 * np.sin(4 * k) for k in t], 'visto': [0.9] * 24})
    roto = S.limpiar({'t': t, 'x': [0.3] * 10 + [0.95] * 2 + [0.32] * 12, 'y': [0.4] * 24, 'visto': [0.9] * 24})
    esperar(max(roto['x']) < 0.4 and S.limpiar({'t': t, 'x': t, 'y': t, 'visto': [0.1] * 24}) is None, 'un salto imposible o un punto que nunca se ve')
    carpeta = pathlib.Path(tempfile.mkdtemp(prefix='cc_pegado_'))
    etiqueta = np.zeros((24, 40, 4), np.uint8)
    etiqueta[4:20, 4:36] = 255
    from fractions import Fraction
    FUERA._grabar_alfa(carpeta / 'e.mov', iter([etiqueta] * 3), 40, 24, Fraction(30))
    g = S.grafico(carpeta / 'e.mov', c, 200, 320, 30.0, carpeta)
    esperar(g and g['capa'] == 'delante' and g['ini'] == 0 and g['frames'] == 34, f'{g}')
    peor = 0.0
    with av.open(g['archivo']) as v:
        for k, f in enumerate(v.decode(video=0)):
            ys, xs = (f.to_ndarray(format='rgba')[..., 3] > 128).nonzero()
            x, y, _v = S.donde(c, k / 30.0)
            peor = max(peor, abs(xs.mean() + 0.5 - x * 200), abs(ys.mean() + 0.5 - y * 320))
    esperar(peor < 1.2, f'se separa {peor:.1f} px del punto')
    with parches((S, 'CARPETA', carpeta)):
        esperar(not S.disponible() and S.seguir('x.mp4', 0, 1, 0.5, 0.5) is None, 'sin modelo')


@caso('IA local')
def los_captions_y_los_motions_no_pisan_el_texto_que_ya_trae_el_video():
    """textos_imagen: distingue sus subtítulos, un rótulo clavado y un letrero de la calle; los nueve estilos van a otra altura solo si así se pisan menos MIENTRAS se ven los dos, y «Todo por ti» sabe que ya viene subtitulado."""
    import types
    import numpy as np
    import edicion_pro_persona as PE
    import letra_al_video as L
    import motions_tema as M
    import motor_compat
    import textos_imagen as TI
    X = _ia_extra()
    p = np.zeros((1, 1, 960, 544), np.float32)
    p[0, 0, 100:120, 50:250], p[0, 0, 600:630, 100:400], p[0, 0, 800:803, 10:13] = 0.9, 0.95, 0.9      # dos líneas y una mota
    p[0, 0, 300:320, 50:250] = 0.4                                             # (pasa el corte de 0,3 pero no es segura)
    red = types.SimpleNamespace(run=lambda *_a: [p], get_inputs=lambda: [types.SimpleNamespace(name='x')])
    ruta = pathlib.Path(tempfile.mkdtemp(prefix='cc_txt_')) / 'e.npy'
    np.save(ruta, np.zeros((960, 540, 3), np.uint8))
    r = X.textos({'entrada': ruta, 'modelo': 'm'}, types.SimpleNamespace(_sesion_cpu=lambda *_a: red))['textos']
    esperar(len(r) == 2 and r[0][1] < 100 / 960 and r[0][3] > 120 / 960 and r[1][0] < 100 / 544, f'{r}')
    fotos = [(k, [[0.5 - a, 0.62, 0.5 + a, 0.66], [0.05, 0.9, 0.25, 0.93], [0.6 + 0.02 * k, 0.1, 0.9 + 0.02 * k, 0.14]]) for k, a in enumerate((0.1, 0.3, 0.2, 0.35, 0.15, 0.25))]
    c = TI.clasificar(fotos)
    esperar(c['captions'] and c['captions'][1] < 0.62 and c['captions'][3] > 0.66 and c['fijos'] == [[0.05, 0.9, 0.25, 0.93]] and len(c['escena']) == 6, f'{c}')
    esperar(TI.clasificar([(k, [[0.3, 0.62, 0.7, 0.66]]) for k in range(5)])['captions'] is None, 'un rótulo quieto no son subtítulos')
    with parches((TI, 'modelo', lambda: 'm'), (motor_compat, 'textos', lambda *_a: [[0.4, 0.3, 0.6, 0.4, 0.9], [0.2, 0.8, 0.6, 0.83, 0.9], [0.2, 0.84, 0.7, 0.87, 0.9], [0.1, 0.1, 0.13, 0.11, 0.9]])):
        esperar(TI.de_foto(np.zeros((960, 540, 3), np.uint8), [[0.35, 0.25, 0.65, 0.45]]) == [[0.2, 0.8, 0.7, 0.87]], 'lo de la cara y lo diminuto, fuera; dos líneas, un bloque')
    cues = [{'start': k, 'end': k + 1.0, 'caja': [0.60, 0.68], 'runs': []} for k in range(4)]
    visto = {'fondo': [(k + 0.5, np.full((96, 54, 3), 90, np.uint8)) for k in range(4)], 'estorbos': [(k + 0.5, [[0.35, 0.2, 0.65, 0.4]], []) for k in range(4)], 'escrito': {}}
    antes = L._altura(cues, visto)
    suyos = lambda y0, y1, ts=(0.5, 1.5, 2.5, 3.5): {'captions': [0.15, y0, 0.85, y1], 'fijos': [], 'vistos': [[t, [0.2, y0, 0.8, y1]] for t in ts]}      # noqa: E731
    d = L._altura(cues, dict(visto, escrito=suyos(0.58, 0.72)))
    esperar(antes == 0.0 and (0.68 + d <= 0.585 or 0.60 + d >= 0.715), f'{antes} → {d}')
    esperar(L._altura(cues, dict(visto, escrito=suyos(0.58, 0.72)), 0.02) == d, 'el estilo que va abajo no sube lo que hace falta')
    esperar(L._altura(cues, dict(visto, escrito=suyos(0.58, 0.72)), quieto=True) == d and L._altura(cues, visto, quieto=True) == 0.0, 'el Estilo 3 solo se mueve por esos subtítulos')
    esperar(L._altura(cues, dict(visto, escrito=suyos(0.70, 0.78))) == antes, 'no se tocan: se queda donde estaba')
    esperar(L._altura(cues, dict(visto, escrito=suyos(0.0, 1.0))) == antes, 'no hay sitio libre: moverse no mejora nada')
    # el caso del dueño: en el video hay una línea alta y otra baja, pero mientras se ve cada caption nuestro no se tocan
    turnos = {'captions': [0.2, 0.5, 0.8, 0.8], 'fijos': [], 'vistos': [[0.5, [0.2, 0.50, 0.8, 0.59]], [1.5, None], [2.5, [0.2, 0.70, 0.8, 0.80]], [3.5, None]]}
    esperar(L._altura(cues, dict(visto, escrito=turnos)) == antes and TI.solape([(0.60, 0.68, 0.0, 1.0)], turnos['vistos']) == 0.0, 'se mueve sin que se pisen')
    esperar(abs(TI.solape([(0.60, 0.68, 0.0, 1.0), (0.60, 0.68, 2.0, 3.0)], [[0.5, [0.2, 0.64, 0.8, 0.80]], [2.5, None]]) - 0.25) < 0.01, 'la media de lo que se pisan')
    import kit_neon as KN
    v = pathlib.Path(tempfile.mkdtemp(prefix='cc_txt1_')) / 'v.mp4'
    v.write_bytes(b'x')
    escena = [{'fn': 'hook', 't0': float(k), 'a': {'top': 1100, 'items': [1], 'tout': k + 0.9}} for k in range(4)]
    alturas = []
    for escrito in ({}, suyos(0.55, 0.75), suyos(0.0, 1.0)):
        KN._SITIOS.clear()
        with parches((KN, '_estorbos', lambda _v, ts: [(t, [], []) for t in ts]), (KN, '_tinta', lambda _a: (200.0, 1100.0, 880.0, 1280.0)), (TI, 'del_video', lambda *_a, e=escrito, **_k: e)):
            alturas.append(KN.base_de(escena, str(v)))
    KN._SITIOS.clear()
    esperar(alturas[0] == alturas[2] and (alturas[1] <= 0.56 * 1920 or alturas[1] - 180 >= 0.74 * 1920), f'el Estilo 1: {alturas}')
    import mirada as MI
    import todo_por_ti as TT
    con = lambda hay: {'captions': [0.2, 0.7, 0.8, 0.8], 'vistos': [[k * 0.5, [0.2, 0.7, 0.8, 0.8] if k < hay else None] for k in range(20)]}      # noqa: E731
    voz = [{'word': 'a', 'start': 0.0, 'end': 4.5}]
    for hay, entero in ((20, True), (10, True), (5, False)):                   # (callado, sus captions no están: cuenta lo que se habla)
        with parches((MI, '_con_imagen', lambda _v: True), (TI, 'del_video', lambda *_a, h=hay, **_k: con(h))):
            m = {'subtitulos': MI._subtitulos('v.mp4', voz)}
        esperar(MI.trae_subtitulos(m) is entero and TT._ya_subtitulado(m) is entero and m['subtitulos']['altura'] == 'abajo', f'{hay}: {m}')
    esperar(not MI.trae_subtitulos({}) and not TT._ya_subtitulado(None), 'sin saberlo no se dice nada')
    libre, ocupado = (M.sitio('palabra', 1, 8, 10, [], [(0.38, 0.27, 0.62, 0.42)], 1080, 1920, evita=e) for e in ((), [(0.16, 0.44, 0.85, 0.66)]))
    y0, y1 = ocupado[0][1] / 1920, (ocupado[0][1] + ocupado[0][3]) / 1920
    x0, x1 = ocupado[0][0] / 1080, (ocupado[0][0] + ocupado[0][2]) / 1080
    esperar(libre[0] != ocupado[0] and not (x0 < 0.85 and x1 > 0.16 and y0 < 0.66 and y1 > 0.44), f'{ocupado}')
    with parches((PE, 'ruta_modelo_detector', lambda _n: None)):
        esperar(TI.del_video('x.mp4', visto['fondo']) == {} and TI.intocables('x.mp4') == [] and L._escrito('x.mp4', visto['fondo']) == {}, 'sin modelo')


@caso('IA local')
def un_fundido_es_un_cambio_de_plano_y_un_destello_no():
    """planos.py: lo que dice TransNetV2 en cortes secos, fundidos y pasos a negro; el destello que tomaba por corte el detector de siempre se va; sin la red, lo de siempre."""
    import numpy as np
    import cortes_cache as CC
    import efectos_visuales as EV
    import motor_compat
    import planos as PL
    n = 300
    corte, trans, luz, ts = np.zeros(n), np.zeros(n), np.full(n, 90.0), np.arange(n) / 30.0
    corte[59], trans[59] = 0.9, 0.9                                            # seco: el plano nuevo empieza en el 60
    corte[118:121], trans[110:130] = 0.8, 0.9                                  # fundido
    corte[198:200], trans[190:200], luz[195:206] = 0.9, 0.9, 3.0               # se apaga…
    corte[206:208], trans[204:215] = 0.9, 0.9                                  # …y se enciende
    secos, t = PL.leer(corte, trans, luz, ts)
    esperar(secos == [2.0] and [x[2] for x in t] == ['fundido', 'negro'] and t[0][:2] == (3.667, 4.333) and t[1][:2] == (6.333, 7.167), f'{secos} {t}')
    casa, veces = pathlib.Path(tempfile.mkdtemp(prefix='cc_planos_')), []
    video = casa / 'v.mp4'
    video.write_bytes(b'x' * 500)

    class Cuadro:
        width, height = 48, 27

    def lee(_v, por_fotograma=None):
        veces.append(1)
        for k in range(n):
            por_fotograma(None if k == 7 else Cuadro(), k / 30.0)
        return [(2.0, 44.0), (8.0, 60.0)]                                      # (el de 8,0 es un destello)
    import types
    import av.video.reformatter as AR
    falso = types.SimpleNamespace(reformat=lambda *_a, **_k: types.SimpleNamespace(to_ndarray=lambda: np.zeros((27, 48, 3), np.uint8)))
    p = [0.0] * (n - 1)
    p[58] = 0.9
    with parches((CC, 'CARPETA', casa / 'cache'), (EV, 'detectar_cortes', lee), (EV, 'duracion_video', lambda _v: 10.0), (AR, 'VideoReformatter', lambda: falso)):
        with parches((PL, 'modelo', lambda: None)):
            esperar(CC.cortes(video) == [(2.0, 44.0), (8.0, 60.0)] and CC.planos(video)['transiciones'] == [] and len(veces) == 1, 'sin la red cambia algo')
        with parches((PL, 'modelo', lambda: 'm'), (motor_compat, 'cortes', lambda *_a, **_k: (p, p))):
            r = CC.planos(video)
            esperar(r['ia'] and r['cortes'] == [(2.0, 44.0)] and CC.limites(video) == [(2.0, 44.0)] and len(veces) == 2, f'{r} ({len(veces)} lecturas)')
        video.write_bytes(b'x' * 501)
        with parches((PL, 'modelo', lambda: 'm'), (motor_compat, 'cortes', lambda *_a, **_k: None)):
            esperar(CC.cortes(video) == CC.cortes(video) == [(2.0, 44.0), (8.0, 60.0)] and len(veces) == 3, 'sin tarjeta y con mucho que mirar: lo de siempre, y una sola lectura')


@caso('IA local')
def dos_personas_dos_colores_iguales_en_todos_los_destinos():
    """quien_habla: solo con dos caras fijas; bloque a bloque; el color del estilo para quien más habla; con las pausas quitadas mira el segundo bueno; apagado de fábrica."""
    import numpy as np
    import letra_al_video as L
    import mirada
    import motor_compat
    import quien_habla as Q
    izq, der = [0.2, 0.2, 0.35, 0.45], [0.65, 0.2, 0.8, 0.45]
    esperar(len(Q.personas([[izq, der]] * 5)) == 2 and Q.personas([[izq]] * 5) == [] and Q.personas([[izq, der]] + [[izq]] * 5) == [], 'cuántas personas')
    mirado = []

    def bocas(_v, t0, t1, *_a):
        mirado.append((t0, t1))
        return np.full((2, int(round((t1 - t0) * 25)), 1, 1), len(mirado))

    def habla(_voz, b, _m):
        t0, _t1 = mirado[-1]
        ts = t0 + np.arange(b.shape[1]) / 25.0
        return [list(np.where(ts < 6.0, 2.0, -1.0)), list(np.where(ts < 6.0, -1.0, 2.0))]      # (hasta el segundo 6 del video, la de la izquierda)
    cues = [{'start': float(k), 'end': k + 0.9, 'caja': [0.6, 0.7], 'runs': [{'txt': 'a', 'letra': None}]} for k in range(9)]
    sombra = {'sombra': 0.3}
    for c in cues:
        c['runs'][0]['letra'] = sombra                                         # (la misma para todas, como la deja letra_al_video)
    with parches((Q, 'modelo', lambda: 'm'), (Q, '_bocas', bocas), (motor_compat, 'habla', habla), (mirada, 'leer_audio', lambda *_a, **_k: np.zeros(16000 * 12, np.float32))):
        r = Q.voces('v.mp4', cues, [[izq, der]] * 4)
        esperar([f['persona'] for f in r] == [0] * 6 + [1] * 3, f'{r}')
        esperar(Q.pintar(cues, r, 'Tema8') == 3 and 'color' not in sombra and [bool(c['runs'][0]['letra'].get('color')) for c in cues] == [False] * 6 + [True] * 3, 'se pintan todas')
        r = Q.voces('v.mp4', cues[:6], [[izq, der]] * 4, [(0.0, 2.0), (6.0, 11.0)])
        esperar([f['persona'] for f in r] == [1, 1, 0, 0, 0, 0], f'con las pausas quitadas: {r}')
        with parches((Q, 'activo', lambda: True)):
            esperar(Q.en_go(cues, 'Tema4', 'v.mp4') == 0, 'un estilo en el que no se vería igual en los cuatro')
    esperar(Q.activo() is False and Q.en_go(cues, 'Tema8', 'v.mp4') == 0, 'encendido de fábrica')
    esperar(set(Q.ESTILOS) >= set(L._COLOR), 'los que ya cambian de color')


@caso('IA local')
def la_cancion_del_video_se_baja_o_se_quita_sin_otra_ia():
    """voz_limpia con `pro_musica_video`: solo si oye música; sin ella manda la opción de la voz; apagadas las dos, ni se mira."""
    import ajustes_ui
    import voz_limpia as V
    base = {'voz': 0.7, 'antes': 12.0, 'despues': 40.0, 'musica': 0.9, 'gente': 0.1, 'publico': []}
    esperar(V.decidir(base, 'no+bajar')[0] == 12.0 and V.decidir(base, 'auto+quitar')[0] == 45.0, 'con música')
    esperar(V.decidir(dict(base, musica=0.1), 'no+quitar')[0] == 0.0 and V.decidir(dict(base, musica=0.1), 'auto+bajar')[0] == 20.0, 'sin música')
    for prefs, sale in (({}, 'no'), ({'pro_voz_limpia': 'auto'}, 'auto'), ({'pro_musica_video': 'bajar'}, 'no+bajar'), ({'pro_voz_limpia': 'si', 'pro_musica_video': 'quitar'}, 'si+quitar'), ({'pro_musica_video': 'x'}, 'no')):
        with parches((ajustes_ui, 'leer_prefs', lambda *_a, p=prefs, **_k: p)):
            esperar(V.modo() == sale, f'{prefs} → {V.modo()}')


def main():
    t0 = time.time()
    for grupo, f, lento in CASOS:
        nombre = f.__name__
        if FILTRO and FILTRO.lower() not in (grupo + ' ' + nombre).lower():
            continue
        if lento == 'windows' and not sys.platform.startswith('win'):
            RESULTADOS.append((grupo, nombre, None, 'saltado (simula un PC con Windows)'))
            continue
        if lento is True and RAPIDO:
            RESULTADOS.append((grupo, nombre, None, 'saltado (--rapido)'))
            continue
        try:
            f()
            RESULTADOS.append((grupo, nombre, True, ''))
        except Exception as e:
            det = str(e) if isinstance(e, AssertionError) else traceback.format_exc(limit=4)
            RESULTADOS.append((grupo, nombre, False, det))
    grupo_ant = None
    for grupo, nombre, ok, det in RESULTADOS:
        if grupo != grupo_ant:
            print(f'\n== {grupo}')
            grupo_ant = grupo
        marca = 'OK  ' if ok else ('--  ' if ok is None else 'FALLA')
        print(f'  {marca} {nombre}' + (f'\n      {det.strip()}' if det and not ok else ''))
    for a in AVISOS:
        print(f'\nAVISO: {a}')
    fallos = sum(1 for r in RESULTADOS if r[2] is False)
    print(f'\n{len(RESULTADOS)} casos · {fallos} fallos · {time.time() - t0:.0f} s')
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
