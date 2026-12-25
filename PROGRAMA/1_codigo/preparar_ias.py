# CineCaptions · By Cinema Productions
# 1_codigo/preparar_ias.py — v6.14: cuándo arrancan la voz y la IA de texto para que GO no las espere.
"""
Importar torch y abrir los pesos de las IAs es lo más largo de su espera y no necesita la tarjeta gráfica. Aquí se reparte:

    al elegir un video     las dos arrancan en la RAM, sin prisa (prioridad baja) y SIN tocar la tarjeta: Resolve o Premiere pueden estar usándola.
    al pulsar GO           la voz sube a la tarjeta (un par de segundos) y, si no caben las dos a la vez, la IA de texto espera en la RAM.
    al acabar la voz       motor_voz.transcribir la suelta y ia_texto.precargar sube la de texto.

Si no se usan se cierran solas (la voz a los 10 minutos). No se prepara nada con poca RAM, sin tarjeta NVIDIA, en una Mac (su memoria es una sola) o con la preferencia
`precargar_al_abrir` = False. Todo en hilos: llaman a nvidia-smi. Nunca lanzan.
"""
import threading
import time

ESPERA_S = 1.5                           # (quien pasa de un video a otro no arranca nada por el camino)
_TURNO = {'n': 0}


def _quiere():
    try:
        import ajustes_ui
        return ajustes_ui.leer_prefs().get('precargar_al_abrir', True) is not False
    except Exception:
        return False


def _ojos():
    try:
        import todo_por_ti
        return bool(todo_por_ti.activo())
    except Exception:
        return False


def al_elegir_video(ruta, codigo='es', con_texto=lambda: True, ocupado=lambda: False):
    """`con_texto()` = ¿el GO de ahora usaría la IA de texto?; `ocupado()` = ya hay un GO en marcha. Vuelve al momento; devuelve el hilo."""
    _TURNO['n'] += 1
    n = _TURNO['n']

    def trabajo():
        try:
            time.sleep(ESPERA_S)
            if n != _TURNO['n'] or not ruta or not _quiere() or ocupado():
                return
            import ia_texto
            import motor_voz
            ojos = _ojos()
            if motor_voz.motor_para(codigo) == 'qwen3':
                motor_voz.preparar()
            if n == _TURNO['n'] and not ocupado() and (ojos or con_texto()):
                ia_texto.preparar(ojos=ojos, prisa=False)
        except Exception:
            pass
    h = threading.Thread(target=trabajo, daemon=True, name='preparar-ias')
    h.start()
    return h


def texto_en_go(con_texto=lambda: True):
    """GO acaba de lanzar la voz: la IA de texto, a la tarjeta si caben las dos; si no, a prepararse en la RAM. En el hilo de la precarga."""
    try:
        _TURNO['n'] += 1                                     # (lo que aún esperaba para prepararse ya no hace falta)
        import ia_texto
        import motor_voz
        ojos = _ojos()
        if not (ojos or con_texto()):
            return False
        if motor_voz.modo_gpu() in ('residente', 'solapado'):
            return ia_texto.precargar()
        return ia_texto.preparar(ojos=ojos)
    except Exception:
        return False
