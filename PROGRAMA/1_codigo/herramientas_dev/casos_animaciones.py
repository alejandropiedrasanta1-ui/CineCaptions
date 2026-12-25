# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/casos_animaciones.py — v6.15: casos de simular_equipos: las animaciones de las apariencias no se rompen, no se cortan y no se quedan apagadas.
"""Los importa simular_equipos.py (grupo «Animaciones»). Salen de lo que el usuario vio el 2026-12-25 en la 6.14: «animaciones que se ven mal o se cortan», «errores que se quitan y se ponen»."""
import sys
import types

_P = sys.modules['__main__'] if hasattr(sys.modules['__main__'], 'CASOS') else sys.modules['simular_equipos']
caso, esperar, parches = _P.caso, _P.esperar, _P.parches


def _app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv[:1])


@caso('Animaciones')
def el_raton_llega_a_la_animacion_grande_por_la_tuberia():
    """Por JSON una pareja llega como lista: «Metal líquido» y «Enjambre» caían en el primer cuadro (float() de una lista)."""
    import json
    import go_vivo_proceso as P
    from go_vivo import motor as M
    g = types.SimpleNamespace(raton=(0.0, 0.0), encima=0.0)
    escena = types.SimpleNamespace(guion=g, fps=30, nuevas=0, toca_en=0.0)
    orden = json.loads(json.dumps({'n': 'raton', 'd': [(0.25, -0.1)]}))
    P._Escena.pedir(escena, orden['n'], orden['d'])
    esperar(g.raton == (0.25, -0.1) and isinstance(g.raton, tuple), f'{g.raton!r}')
    puesto = []
    prog = types.SimpleNamespace(uniformLocation=lambda n: 1, setUniformValue=lambda *a: puesto.append(a), setUniformValue1f=lambda *a: puesto.append(a))
    M.Motor.uniformes(None, prog, uRaton=[0.25, -0.1], uT=1)
    esperar(puesto == [(1, 0.25, -0.1), (1, 1.0)], f'{puesto}')


@caso('Animaciones')
def un_tropiezo_de_la_tarjeta_no_apaga_la_animacion_para_siempre():
    """Si este equipo ya la dibujó, «sin OpenGL» es pasajero: la ligera un rato y otra vez la grande; nada queda apuntado para dos semanas. A la cuarta, hasta reiniciar."""
    import ajustes_ui
    import go_vivo_ui as U
    guardado = []
    with parches((U, '_ROTAS', {}), (U, '_HASTA', {}), (U, '_VECES', {}), (U, '_MIRADO', [True]), (U, '_PUEDE', [True]), (U, 'DESCANSO_S', -1.0), (U, '_anotar', lambda *a: None),
                 (ajustes_ui, 'guardar_prefs', guardado.append)):
        for vez in range(3):
            U._romper('plano', 'SinGrafica: sin OpenGL 3.3', todas=True)
            esperar('plano' in U._HASTA and '*' not in U._ROTAS and U.rota('metal') is None, f'vuelta {vez}: {U._ROTAS}')
            esperar(U.rota('plano') is None, 'ya descansó y sigue rota')
        U._romper('plano', 'SinGrafica: sin OpenGL 3.3', todas=True)
        esperar(U.rota('plano') and not guardado, f'a la cuarta, la ligera hasta reiniciar: {U._ROTAS} {guardado}')


@caso('Animaciones')
def un_boton_que_se_borra_no_da_error():
    """Al destruirse, Qt aún lo oculta: el vigilante preguntaba por un botón que ya no está («Internal C++ object (Boton) already deleted»)."""
    import shiboken6
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QPushButton
    _app()
    import opciones_ui as O
    b = O.en_boton(QPushButton('x'), 'copiar', 22)
    dedo, lat = b._latido_dedo, b._latido
    lat._modo = lat.CORRE
    lat._senalado = True
    shiboken6.delete(b)
    esperar(O._a_la_vista(b) is False, 'dice que se ve')
    lat.senalar(False)
    O._Dedo.eventFilter(types.SimpleNamespace(latido=lat), b, QEvent(QEvent.Type.Hide))
    del dedo


@caso('Animaciones')
def ningun_dibujo_se_corta_en_el_borde_de_su_hueco():
    """Los de motions_opciones, a lo largo de su vuelta: lo que entra o sale se desvanece antes del filo. Y quietos se ven igual que siempre."""
    _app()
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QImage, QPainter
    import borde_suave
    import motions_opciones as mo

    def foto(clave, t, entero):
        im = QImage(64, 64, QImage.Format.Format_ARGB32_Premultiplied)
        im.fill(Qt.GlobalColor.transparent)
        p = QPainter(im)
        mo.dibujar(p, clave, QRectF(0, 0, 64, 64), t, None, 1.0, entero)
        p.end()
        return im

    def filo(im):
        return max(max(im.pixelColor(k, 0).alpha(), im.pixelColor(k, 63).alpha(), im.pixelColor(0, k).alpha(), im.pixelColor(63, k).alpha()) for k in range(0, 64, 3))
    def fuera(clave):                                       # (tocar el borde no es cortarse: hay que pasar de él)
        ms = [borde_suave._ocupa(lambda p, r, t=mo.ciclo(clave) * i / 24: mo.dibujar(p, clave, r, t, None, 1.0, True), 64, 24) for i in range(24)]
        return min((m for m in ms if m is not None), default=0) < -1.5
    cortados = [c for c in mo._TODOS if fuera(c)]
    esperar(len(cortados) > 20, f'la medida ya no ve los que se salen: {len(cortados)}')
    siguen = [c for c in cortados if max(filo(foto(c, mo.ciclo(c) * i / 24, False)) for i in range(24)) > 60]
    esperar(not siguen, f'se cortan todavía: {siguen}')
    tinta = lambda im: sum(im.pixelColor(x, y).alpha() for x in range(0, 64, 2) for y in range(0, 64, 2))      # noqa: E731
    flojos = {c: round(tinta(foto(c, mo.quieto(c), False)) / max(1, tinta(foto(c, mo.quieto(c), True))), 2) for c in cortados}
    flojos = {c: v for c, v in flojos.items() if v < 0.8}
    esperar(not flojos, f'quietos se ven a medias: {flojos}')


@caso('Animaciones')
def el_registro_cuenta_cada_error_con_su_dibujo_y_un_paso():
    """v6.15: en la tarjeta, un dibujo y qué hacer; lo demás, solo al pedirlo. Y sin errores, el escudo."""
    app = _app()
    import motions_opciones as mo
    import registro_ui as U
    from PySide6.QtWidgets import QLabel, QPlainTextEdit
    E = lambda m, o='', n='error': types.SimpleNamespace(nivel=n, mensaje=m, origen=o, detalle='Traceback…', veces=1, hora=lambda: '15:59:03', tiempo=0.0, linea=lambda: m)      # noqa: E731
    van = {'No se pudo conectar': ('Resolve', 'conexion'), '[Errno 28] No space left on device': ('voz', 'disco_lleno'), 'urlopen error timed out': ('', 'sin_red'),
           "RuntimeError: libshiboken: Internal C++ object": ('excepción', 'averia'), "[Errno 2] No such file or directory: 'x.mp4'": ('', 'archivo_mal'), 'Licencia no válida': ('', 'licencia')}
    malos = {m: U.dibujo_de(E(m, o)) for m, (o, d) in van.items() if U.dibujo_de(E(m, o)) != d}
    esperar(not malos and U.dibujo_de(E('x', n='info')) == '', f'{malos}')
    esperar(all(d in mo._TODOS for d, _r in U._DIBUJOS), 'falta un dibujo en la biblioteca')
    t = U.TarjetaEntrada(E('RuntimeError: algo', 'prueba'), True, lambda e: None)
    palabras = sum(len(x.text().split()) for x in t.findChildren(QLabel))
    esperar(palabras <= 24 and not t.findChildren(QPlainTextEdit), f'{palabras} palabras a la vista')
    t._alternar()
    app.processEvents()
    esperar(t.findChildren(QPlainTextEdit) and t._abierta, 'el detalle no se abre')
    t._alternar()
    esperar(t._cuerpo.isHidden(), 'el detalle no se cierra')


@caso('Animaciones')
def el_camino_del_asistente_dibuja_los_pasos():
    """Los cinco pasos, el que toca y el que se cumple; cada uno con un dibujo que existe."""
    _app()
    import asistente_resolve as AR
    import asistente_resolve_ui as UI
    import motions_opciones as mo
    from camino_ui import Camino, Puerta
    esperar(all(d in mo._TODOS for d in UI.DIBUJOS.values()), 'falta un dibujo')
    for d in ({'instalado': True, 'abierto': False}, {'instalado': True, 'abierto': True, 'edicion': 'studio'}, {'conectado': True, 'proyecto': True}):
        pasos = AR.pasos(d)
        esperar(all(p.clave in UI.DIBUJOS for p in pasos), f'{[p.clave for p in pasos]}')
        c = Camino()
        c.resize(520, 90)
        c.poner([(UI.DIBUJOS[p.clave], p.estado, p.titulo) for p in pasos])
        im = c.grab().toImage()
        esperar(len({im.pixelColor(x, 45).name() for x in range(0, 520, 3)}) > 4, 'no pinta nada')
    b = Puerta('chat', 'WhatsApp')
    b.resize(300, 206)
    esperar(b.accessibleName() == 'WhatsApp' and not b.grab().isNull(), 'la puerta')
