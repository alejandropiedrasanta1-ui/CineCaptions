# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/verificar_apariencias.py — v6.14: el programa abre sin pantalla en cada apariencia, con y sin la letra Clash Display.
"""
python verificar_apariencias.py <carpeta de salida> [--claves plano,metal] [--con-tarjeta]

Por cada una de las trece (las diez nuevas y las tres clásicas), en su propio proceso y con una carpeta de usuario de mentira:
  - abre la ventana, pasa por las cuatro páginas y por las pestañas de Ajustes, y corre un GO de mentira en Inicio: ninguna excepción ni error en el Registro
  - guarda una foto de Inicio y otra de Ajustes (solo la interfaz: no hay nada del usuario) → <salida>/apariencias.jpg, una lámina con todas
  - en Estilo y en Efectos mira lo pintado (v6.15): que cada dibujo resalte de su tecla, que cada nombre quepa en su tarjeta y que ningún título salga cortado
  - dice si Inicio salió con la animación grande o con su versión ligera (sin OpenGL 3.3, como en las máquinas de GitHub sin pantalla, toca la ligera)
La primera se repite sin Clash (la letra que no se puede tener en el repositorio): tiene que abrir igual, en Poppins.
Con --con-tarjeta dibuja además las diez grandes con el OpenGL de verdad del equipo: su primer cuadro y uno a mitad del GO (→ go_grandes.jpg). Cada una en su
proceso y con dos minutos: sin tarjeta (las máquinas de GitHub) va por programa, a veces a segundos por cuadro. Si no puede, es un aviso.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve()
CODIGO = AQUI.parent.parent
sys.path.insert(0, str(CODIGO))
sys.path.insert(0, str(AQUI.parent))


class Mirada:
    """Lo que solo se ve en lo pintado, en las apariencias con escenario. `mal`: lo que no llega."""
    ELEGIDA, SIN_ELEGIR = 2.3, 1.8                             # contraste con su tecla de la cuarta parte del dibujo que más resalta (medido el 2026-12-25: 2,4 y 1,9 las peores)

    def __init__(self):
        self.mal = []

    @staticmethod
    def _puntos(im):
        import numpy as np
        from PySide6.QtGui import QImage
        im = im.convertToFormat(QImage.Format.Format_RGBA8888)
        return np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), im.bytesPerLine() // 4, 4)[:, :im.width()].astype(float)

    def _contraste(self, t, elegida):
        import motions_opciones as mo
        import numpy as np
        import opciones_ui
        import vestido
        from escena_lienzo import Pose
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QImage, QPainter
        from qt_kit import QColorReal

        def foto():
            im = QImage(256, 256, QImage.Format.Format_ARGB32_Premultiplied)
            im.fill(QColorReal(vestido.AP.fondo[0]))
            p = QPainter(im)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            t.dibuja(p, QRectF(48, 48, 160, 160), Pose(128, 128))
            p.end()
            return self._puntos(im)[..., :3]

        def luz(c):
            c = c / 255
            return np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)
        antes, pinta, dibuja = t.v['elegido'].x, opciones_ui.pintar_latido, mo.dibujar
        try:
            t.v['elegido'].x = 1.0 if elegida else 0.0
            con = foto()
            opciones_ui.pintar_latido = mo.dibujar = lambda *a, **k: None
            sin = foto()
        finally:
            t.v['elegido'].x, opciones_ui.pintar_latido, mo.dibujar = antes, pinta, dibuja
        suyos = np.abs(con - sin).max(axis=2) > 10
        if suyos.sum() < 200:
            return 0.0
        a, b = luz(con)[suyos], luz(sin)[suyos]
        return float(np.percentile((np.maximum(a, b) + 0.05) / (np.minimum(a, b) + 0.05), 75))

    def teclas(self, donde, teclas):
        for t in teclas:
            if t.latido is None:
                continue
            for elegida, pide in ((True, self.ELEGIDA), (False, self.SIN_ELEGIR)):
                c = self._contraste(t, elegida)
                if c < pide:
                    self.mal.append(f"{donde}: el dibujo «{t.dibujo}» {'elegido' if elegida else 'sin elegir'} casi no se ve en su tecla ({c:.1f})")

    def nombres(self, donde, cartas):
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QFontMetricsF
        for c in cartas:
            if not c.visible or c.r.width() < 30:              # (las que esperan fuera de la vista)
                continue
            pie = c.pie(QRectF(c.r))
            f, lineas = c._nombre(pie)
            ancho, alto = max(QFontMetricsF(f).horizontalAdvance(x) for x in lineas), f.pixelSize() * (0.74 + 1.07 * (len(lineas) - 1))
            if ancho > pie.width() + 1 or alto > pie.height() + 1:
                self.mal.append(f'{donde}: el nombre «{c.op.nombre}» no cabe en su tarjeta ({ancho:.0f}×{alto:.0f} en {pie.width():.0f}×{pie.height():.0f})')

    def titulo(self, donde, placas):
        for texto, pm in placas:
            a = self._puntos(pm.toImage())[..., 3]
            borde = max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max())
            if borde > 24:
                self.mal.append(f'{donde}: el título «{texto}» llega cortado al borde de su placa ({borde:.0f} de 255)')

    def pagina(self, donde, escena):
        self.nombres(donde, escena.cartas)
        self.titulo(donde, [(k[0], pm) for k, pm in escena.titulo._pm.items()])


def mirar(w, app, bombear):
    """Recorre Estilo, todas las secciones de Efectos y el Corrector mirando lo pintado: [lo que no llega]."""
    import efectos_escena
    import escenario_ui
    import estilos_escena
    m = Mirada()
    w.ir_a('nuevo', animar=False)
    bombear(app, 1.0)
    for e in w.findChildren(estilos_escena.EscenarioEstilos):
        m.pagina('Estilo', e)
        m.teclas('Estilo', [t for t in e.piezas if hasattr(t, 'latido')])
    w.ir_a('efectos', animar=False)
    bombear(app, 1.0)
    paginas = w.findChildren(efectos_escena.PaginaEscena)
    if not paginas:
        m.mal.append('Efectos no se abre')
    for pag in paginas:
        m.teclas('Efectos', [t for t in pag.escena.piezas if hasattr(t, 'latido')])
        for sec in list(pag._teclas):
            pag._elegir_seccion(sec)
            bombear(app, 0.9)
            m.pagina(f'Efectos › {sec}', pag.escena)
    palabras = [{'word': t, 'start': i * 0.4, 'end': i * 0.4 + 0.3} for i, t in enumerate('hoy vamos a ver cómo crear subtítulos con ritmo'.split())]
    ed = w._editor = sys.modules[type(w).__module__].WordTagWindow(w, palabras, [None] * len(palabras), 'zz_vigilante', idioma='es')      # el Corrector, con palabras
    w._editor_vacio.hide()
    w._cielo_corrector.hide()
    w._editor_capa.addWidget(ed, 1)
    w.ir_a('editor', animar=False)
    bombear(app, 0.9)
    titulos = [t for t in w.findChildren(escenario_ui.Titulo) if t.isVisible() and t._pm is not None]
    if not titulos:
        m.mal.append('Corrector: no enseña su título')
    m.titulo('Corrector', [(t._texto, t._pm) for t in titulos])
    return m.mal


def dentro(clave, salida, sin_clash):
    import faulthandler
    faulthandler.dump_traceback_later(300, exit=True)          # (en Windows ARM de GitHub se cuelga una de cada siete, cada vez con una apariencia distinta)
    faulthandler.dump_traceback_later, faulthandler.cancel_dump_traceback_later = lambda *a, **k: None, lambda: None      # (registro.py usa el mismo temporizador y lo desarmaba)
    import go_vivo
    import vestido  # noqa: F401
    if sin_clash:
        ruta = go_vivo.recurso
        go_vivo.recurso = lambda n: ruta('poppins-semibold.ttf') if n == 'clash.ttf' else ruta(n)
        vestido._LETRAS['clash'] = ('no-esta.ttf', 'Clash Display Variable')
    import verificar_mac as V
    M, app, excepciones = V._cargar_app({'go_estilo': clave, 'precargar_al_abrir': False, 'go_edicion_pro': True, 'go_pack': 'Kinetic', 'plantilla': 'Kinetic'})
    import ajustes_ui
    import qt_kit  # noqa: F401
    fallos, vistas = [], []                                    # (con el Modo PRO puesto: sin él, Efectos no está)

    def intenta(que, f):
        print('PASO ' + que, flush=True)
        try:
            return f()
        except Exception as e:                                 # (de un paintEvent llega un texto larguísimo con todos los que lo llamaron: lo útil es el final y el sitio)
            import traceback
            x = e
            while x.__cause__ or x.__context__:
                x = x.__cause__ or x.__context__
            sitio = [f'{Path(m.filename).name}:{m.lineno} {m.name}' for m in traceback.extract_tb(x.__traceback__)][-3:]
            fallos.append(f'{que}: {type(x).__name__}: …{str(x)[-140:]} en ' + ' ← '.join(reversed(sitio)))
    t0 = time.time()
    w = M.SubtitleApp()
    w._guardar_preferencias = lambda *a, **k: None
    w.resize(1440, 860)
    w.show()
    V._bombear(app, 2.5)
    abre = time.time() - t0
    def viva():                                                # (cada vez la de ahora: sin OpenGL, a mitad del GO se cambia por la ligera)
        return w.go_panel.viva
    if viva() is not None:                                     # un GO de mentira, por donde lo lleva el programa
        intenta('GO empieza', lambda: viva().empezar())
        for paso in ('timeline', 'voz', 'ia', 'diseno', 'sfx', 'resolve'):
            intenta(f'GO paso {paso}', lambda p=paso: viva().paso(p))
            V._bombear(app, 0.2)
        intenta('GO avance', lambda: viva().avance(0.6))
        V._bombear(app, 0.4)
        intenta('GO termina', lambda: viva().terminar(True))
        V._bombear(app, 0.6)
        intenta('GO reposo', lambda: viva().reposo())
    V._bombear(app, 0.4)
    nombre = clave + ('_sin_clash' if sin_clash else '')
    w.grab().scaledToWidth(720).save(str(salida / f'{nombre}_1.jpg'), 'JPG', 84)
    for p in [c for c, _n in M.SubtitleApp.PAGINAS]:
        intenta(f'página {p}', lambda p=p: w.ir_a(p, animar=False))
        V._bombear(app, 0.5)
        if w._pagina_actual not in (p, {'nuevo': 'estilos'}.get(p)):
            fallos.append(f'página {p}: no se abre')
    if vestido.PIEL is not None:
        vistas = intenta('lo pintado en Estilo y Efectos', lambda: mirar(w, app, V._bombear)) or []
    v = None
    for pest in ajustes_ui.VentanaAjustes.PESTANAS:
        def abrir(pest=pest):
            nonlocal v
            v = ajustes_ui.VentanaAjustes(w, pest)
            v.abrir()
            V._bombear(app, 0.6)
            if pest == 'interfaz':                             # (la galería de apariencias)
                w.grab().scaledToWidth(720).save(str(salida / f'{nombre}_2.jpg'), 'JPG', 84)
            getattr(v, 'cerrar', v.close)()
            V._bombear(app, 0.2)
        intenta(f'Ajustes › {pest}', abrir)
    registro = [e for e in V._errores_registro() if e.startswith('ERROR')]
    print('RESULTADO ' + json.dumps({'abre': round(abre, 1), 'inicio': type(getattr(w.go_panel, 'viva', None)).__name__, 'fallos': fallos, 'vistas': vistas, 'excepciones': excepciones,
                                     'registro': registro}, ensure_ascii=False), flush=True)
    import arranque_seguro
    arranque_seguro.salir_ya(0)                                # (como sale el programa)


def tutoriales(veces):
    """Abrir y cerrar Ajustes › Tutoriales, a veces antes de que acabe la transición: al final no puede quedar ningún video ni ninguna voz en marcha."""
    import faulthandler
    import threading
    faulthandler.dump_traceback_later(240, exit=True)
    faulthandler.dump_traceback_later, faulthandler.cancel_dump_traceback_later = lambda *a, **k: None, lambda: None
    import verificar_mac as V
    M, app, _exc = V._cargar_app({'go_estilo': 'plano', 'precargar_al_abrir': False})
    import ajustes_ui
    w = M.SubtitleApp()
    w._guardar_preferencias = lambda *a, **k: None
    w.resize(1440, 860)
    w.show()
    V._bombear(app, 1.5)
    if not veces:                                              # salir con un tutorial sonando
        v = ajustes_ui.VentanaAjustes(w, 'tutoriales')
        v.abrir()
        V._bombear(app, 3.0)
        print('RESULTADO ' + json.dumps({'sonando': sum(h.name == 'vista-slider' for h in threading.enumerate())}), flush=True)
        os._exit(0)
    for k in range(veces):
        v = ajustes_ui.VentanaAjustes(w, 'tutoriales')
        v.abrir()
        V._bombear(app, (0.05, 0.3, 0.6, 2.0)[k % 4])
        v.cerrar()
        V._bombear(app, (1.5, 0.1)[k % 2])
        print(f'PASO vuelta {k + 1}', flush=True)
    del v
    V._bombear(app, 2.5)
    vivos = [h.name for h in threading.enumerate() if h.name == 'vista-slider']
    visibles = sum(type(x).__name__ == 'VentanaAjustes' and x.isVisible() for x in app.allWidgets())
    print('RESULTADO ' + json.dumps({'videos': len(vivos), 'visibles': visibles}), flush=True)
    os._exit(0)


def colgada(e):
    """Qué había hecho un proceso que no acabó: (lo que escribió, dónde estaba)."""
    dicho = (e.stdout or b'').decode('utf-8', 'replace') if isinstance(e.stdout, (bytes, type(None))) else e.stdout
    pasos = [x[5:] for x in dicho.splitlines() if x.startswith('PASO ')]
    return dicho, pasos[-1] if pasos else 'el arranque'


def entorno(casa, clave):
    """Una casa de mentira: nada de lo que haga la prueba llega a las preferencias ni al Resolve de este equipo."""
    (casa / 'DaVinciSubtitles').mkdir(parents=True, exist_ok=True)
    (casa / 'DaVinciSubtitles' / 'preferencias.json').write_text(json.dumps({'go_estilo': clave, 'idioma': 'es', 'precargar_al_abrir': False}), encoding='utf-8')
    env = dict(os.environ, HOME=str(casa), USERPROFILE=str(casa), QT_QPA_PLATFORM='offscreen', PYTHONIOENCODING='utf-8', CINECAPTIONS_SIN_MCP='1',
               PYTHONDONTWRITEBYTECODE='1', CINECAPTIONS_PREMIERE_EXT=str(casa / 'extensiones_cep'))
    if sys.platform == 'win32':
        env.update(HOMEDRIVE=casa.drive, HOMEPATH=str(casa)[len(casa.drive):], APPDATA=str(casa / 'roaming'))
        (casa / 'roaming').mkdir(exist_ok=True)
    return env


def una(clave, salida, sin_clash=False):
    env = entorno(salida / 'casa' / (clave + ('_sin_clash' if sin_clash else '')), clave)
    try:
        p = subprocess.run([sys.executable, '-B', str(AQUI), '--una', clave, str(salida), 'sin' if sin_clash else 'con'], env=env, cwd=str(CODIGO),
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=420)
    except subprocess.TimeoutExpired as e:
        dicho, paso = colgada(e)
        r = [x for x in dicho.splitlines() if x.startswith('RESULTADO ')]
        if r:                                                  # (lo hizo todo y no llegó a salir)
            return dict(json.loads(r[-1][10:]), salida='lo hizo todo, pero el proceso no llegó a cerrarse en 7 minutos')
        return {'fallos': [f'más de 7 minutos: colgada en «{paso}»']}
    r = [x for x in p.stdout.splitlines() if x.startswith('RESULTADO ')]
    if 'Timeout (' in p.stderr:                                # colgada: la pila entera, a un archivo; en la línea, dónde estaba la ventana
        (salida / f'colgada_{clave}.txt').write_text(p.stderr, encoding='utf-8')
        ventana = p.stderr[p.stderr.rfind('hread 0x'):].splitlines()[1:9]
        return {'fallos': ['colgada más de 5 minutos en ' + ' ← '.join(x.strip().replace('File ', '').split('/')[-1].split('\\')[-1] for x in ventana)]}
    if not r:
        return {'fallos': [f'se cayó (código {p.returncode}): ' + ' ⏎ '.join((p.stderr or p.stdout).splitlines()[-5:])[-500:]]}
    return json.loads(r[-1][10:])


def grande(clave, salida):
    """Dos cuadros de la animación con OpenGL de verdad: el primero y otro con el GO a medias."""
    from PySide6.QtWidgets import QApplication
    app = QApplication(['grande'])  # noqa: F841
    import go_vivo
    from go_vivo import motor as M
    t0 = time.time()
    motor, guion = M.Motor(go_vivo.modulo(clave), 640, 360), M.Guion(('Listo',))
    motor.cuadro(guion.estado(0.0)).copy().save(str(salida / f'g_{clave}_1.jpg'), 'JPG', 88)
    guion.empezar()
    for k in range(10):
        if k in (2, 4, 6):
            guion.paso(M.PASOS[k // 2])
        guion.avance(min(0.6, k * 0.07))
        im = motor.cuadro(guion.estado(100.0 + 0.3 * k)).copy()
    im.save(str(salida / f'g_{clave}_2.jpg'), 'JPG', 88)
    print(f'GRANDE {clave} {(time.time() - t0) / 11 * 1000:.0f} ms por cuadro', flush=True)
    os._exit(0)


def hojas(salida):
    from PIL import Image
    fotos = sorted(salida.glob('g_*.jpg'))
    if fotos:
        hoja = Image.new('RGB', (4 * 404, -(-len(fotos) // 4) * 229), '#202020')
        for i, f in enumerate(fotos):
            hoja.paste(Image.open(f).convert('RGB').resize((400, 225)), (i % 4 * 404, i // 4 * 229))
            f.unlink()
        hoja.save(salida / 'go_grandes.jpg', quality=85)


def lamina(salida):
    from PIL import Image
    fotos = sorted(salida.glob('*_1.jpg'))
    if not fotos:
        return
    hoja = Image.new('RGB', (4 * 484, -(-len(fotos) // 2) * 292), '#202020')
    for i, f in enumerate(fotos):
        for j, g in enumerate((f, f.with_name(f.name.replace('_1.jpg', '_2.jpg')))):
            if g.is_file():
                im = Image.open(g).convert('RGB')
                im.thumbnail((480, 288))
                hoja.paste(im, ((i % 2 * 2 + j) * 484, i // 2 * 292))
    hoja.save(salida / 'apariencias.jpg', quality=82)
    for f in salida.glob('*_[12].jpg'):
        f.unlink()


def main():
    a = sys.argv[1:]
    if a[0] == '--tutoriales':
        return tutoriales(int(a[1]))
    if a[0] == '--una':
        return dentro(a[1], Path(a[2]), a[3] == 'sin')
    if a[0] == '--grande':
        return grande(a[1], Path(a[2]))
    salida = Path(a[0]).resolve()
    salida.mkdir(parents=True, exist_ok=True)
    import apariencias
    claves = a[a.index('--claves') + 1].split(',') if '--claves' in a else list(apariencias.ORDEN)
    lineas, mal = [], 0

    def anota(bien, texto):
        nonlocal mal
        mal += bien is False
        lineas.append(f"{'OK   ' if bien else 'AVISO' if bien is None else 'FALLA'} {texto}")
        print(lineas[-1], flush=True)
        (salida / 'apariencias.txt').write_text('\n'.join(lineas) + '\n', encoding='utf-8')
    for clave, sin in [(c, False) for c in claves] + [(claves[0], True)]:
        t0, r = time.time(), una(clave, salida, sin)
        males = r.get('fallos', []) + r.get('excepciones', []) + r.get('registro', [])
        if r.get('salida'):
            anota(None, f"{clave}: {r['salida']}")
        if r.get('vistas'):                                    # (en GitHub faltan letras y las medidas son otras: allí solo avisa)
            anota(None if os.environ.get('GITHUB_ACTIONS') or sin else False, f"{clave}{' sin Clash' if sin else ''} · " + ' | '.join(r['vistas'][:6])[:900])
        anota(not males, f"{clave}{' sin Clash' if sin else ''} · abre en {r.get('abre', '?')} s · Inicio: {r.get('inicio', '?')} · {len(males)} fallos"
              + (' · ' + ' | '.join(males[:4])[:900] if males else '') + f' · {time.time() - t0:.0f} s')
    env = entorno(salida / 'casa' / 'tutoriales', 'plano')
    try:
        p = subprocess.run([sys.executable, '-B', str(AQUI), '--tutoriales', '12'], env=env, cwd=str(CODIGO), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
        r = [json.loads(x[10:]) for x in p.stdout.splitlines() if x.startswith('RESULTADO ')]
        if 'Timeout (' in p.stderr:
            (salida / 'colgada_tutoriales.txt').write_text(p.stderr, encoding='utf-8')
        anota(bool(r) and not r[0]['videos'] and not r[0]['visibles'], 'Tutoriales, 12 veces abierta y cerrada · ' + (f"{r[0]['videos']} videos siguen en marcha, {r[0]['visibles']} ventanas a la vista" if r else
              'no acabó: ' + ((p.stderr or p.stdout).strip().splitlines() or ['?'])[-1][:300]))
    except subprocess.TimeoutExpired as e:
        dicho, paso = colgada(e)
        anota(None if 'RESULTADO ' in dicho else False, f'Tutoriales: el proceso no se cerró en 5 minutos (iba por «{paso}»' + (', ya había acabado)' if 'RESULTADO ' in dicho else ')'))
    sonaba, atascos = 0, 0
    for _vez in range(6):                                      # (la sospecha del cuelgue de Windows ARM: terminar el proceso con el video y la voz en marcha)
        try:
            p = subprocess.run([sys.executable, '-B', str(AQUI), '--tutoriales', '0'], env=env, cwd=str(CODIGO), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90)
            sonaba += '"sonando": 1' in p.stdout
        except subprocess.TimeoutExpired as e:
            atascos += 1
            sonaba += '"sonando": 1' in colgada(e)[0]
    anota(None if atascos else bool(sonaba), f'salir con un tutorial sonando, 6 veces · sonaba en {sonaba} · el proceso no se cerró en {atascos}')
    lamina(salida)
    if '--con-tarjeta' in a:
        import go_vivo
        env, bien, notas = {k: v for k, v in os.environ.items() if k != 'QT_QPA_PLATFORM'}, 0, []
        for clave in go_vivo.ORDEN:
            try:
                p = subprocess.run([sys.executable, '-B', str(AQUI), '--grande', clave, str(salida)], env=env, cwd=str(CODIGO), capture_output=True, text=True,
                                   encoding='utf-8', errors='replace', timeout=120)
                ok = [x for x in p.stdout.splitlines() if x.startswith('GRANDE ')]
                bien += bool(ok)
                notas.append(ok[0][7:] if ok else f'{clave}: ' + (((p.stderr or p.stdout).strip().splitlines() or [f'código {p.returncode}'])[-1])[:160])
            except subprocess.TimeoutExpired:
                notas.append(f'{clave}: más de 2 minutos')
        anota(True if bien == 10 else None, f'animaciones grandes con el OpenGL de este equipo: {bien} de 10 · ' + ' | '.join(notas))
        hojas(salida)
    anota(mal == 0, f'[final] {mal} fallos')
    return 1 if mal else 0


if __name__ == '__main__':
    sys.exit(main())
