# CineCaptions · By Cinema Productions
# 1_codigo/efectos_a_mano.py — v6.13 (plan C16): «Poner efecto aquí»: los efectos que el usuario pone en una palabra del Editor Creativo.
"""
La palabra guarda {'efecto': {'tipo', 'asset'}} (en sus marcas, como el emoji) y al colocar salen con los demás efectos, en su instante:
    opciones() -> [(tipo, asset, nombre)]        las del programa y los efectos propios encendidos de la página Efectos
    eventos(palabras) -> [evento]                 con 'a_mano': True: el rectificador y la Edición PRO no los quitan
    con_los_de_mano(plan, palabras, video)        el plan de efectos de GO (o uno vacío) con ellos, sin el automático que caía en el mismo sitio
Un efecto a mano sale aunque los efectos automáticos estén apagados: lo pidió el usuario en esa palabra.
"""
from pathlib import Path

from i18n import tr

DE_FABRICA = (('corte', 'destello', 'Destello'), ('corte', 'fuga_de_luz', 'Fuga de luz'), ('enfasis', 'subrayado', 'Subrayado a mano'), ('enfasis', 'circulo', 'Círculo a mano'))
CERCA_S = 1.0                      # un automático del mismo tipo a menos de esto se retira: mandan los del usuario
DURACION = {'corte': 1.0, 'enfasis': 1.9}


def _propios():
    try:
        import efectos_visuales
        lista = efectos_visuales.opciones_guardadas().get('fx_propios') or []
    except Exception:
        return []
    return [e for e in lista if isinstance(e, dict) and e.get('activo', True) is not False and Path(str(e.get('ruta') or '')).is_file()]


def _id_propio(entrada):
    return str(entrada.get('id') or Path(str(entrada['ruta'])).stem)


def opciones():
    return [(t, a, tr(n)) for t, a, n in DE_FABRICA] + [('propio', _id_propio(e), str(e.get('nombre') or Path(str(e['ruta'])).stem)) for e in _propios()]


def nombre(efecto):
    """El nombre para el usuario, o None si ese efecto ya no existe (uno propio que quitó)."""
    if not isinstance(efecto, dict):
        return None
    return next((n for t, a, n in opciones() if (t, a) == (efecto.get('tipo'), efecto.get('asset'))), None)


def eventos(palabras):
    salida = []
    for p in palabras or []:
        e = p.get('efecto') if isinstance(p, dict) else None
        if not isinstance(e, dict) or nombre(e) is None:
            continue
        ini = round(max(0.0, float(p.get('start') or 0.0) - 0.05), 3)
        ev = {'tipo': e['tipo'], 'asset': e['asset'], 'ini': ini, 'a_mano': True}
        if e['tipo'] == 'enfasis':
            import efectos_extra
            import efectos_visuales
            ev.update(dur=efectos_extra.DUR_ENFASIS_S, altura=efectos_visuales.opciones_guardadas().get('fx_enfasis_altura', 'centro'))
        elif e['tipo'] == 'propio':
            import efectos_extra
            entrada = next(x for x in _propios() if _id_propio(x) == e['asset'])
            ev.update(dur=round(efectos_extra.duracion_archivo(entrada['ruta']) or 2.0, 3), entrada=entrada, modo=entrada.get('modo') or 'screen',
                      opacidad=float(entrada.get('opacidad', 100)))
        salida.append(ev)
    # dos del mismo tipo no se montan (van en la misma pista): el segundo espera a que acabe el primero o, si queda demasiado lejos de su palabra, no sale
    libre, limpios = {}, []
    for ev in sorted(salida, key=lambda x: x['ini']):
        t = max(ev['ini'], libre.get(ev['tipo'], 0.0))
        if t - ev['ini'] > 0.4:
            continue
        ev['ini'] = round(t, 3)
        libre[ev['tipo']] = t + float(ev.get('dur') or DURACION.get(ev['tipo'], 1.0))
        limpios.append(ev)
    return limpios


def visual(plan, video):
    """Copia del plan que SÍ coloca (o limpia) las pistas de efectos visuales. Un plan de solo audio —los efectos apagados o la Edición PRO al mando— no
    las tocaba; con `_sin_v1` el movimiento del propio video (Fusion sobre V1) sigue sin tocarse."""
    base = dict(plan or {'eventos': [], 'duracion': None, 'resumen': '', 'zonas': [], 'video': str(video or '')})
    if plan is None or base.get('solo_audio'):
        base.update(solo_audio=False, solo_ai=False, _sin_v1=True)
    return base


def con_los_de_mano(plan, palabras, video):
    """Un plan NUEVO (el de GO no se toca: al regenerar se vuelve a mezclar) o el mismo si no hay ninguno a mano."""
    mios = eventos(palabras)
    if not mios:
        return plan
    base = visual(plan, video)

    def choca(e):
        return any(e.get('tipo') == m['tipo'] and abs(float(e.get('ini') or 0.0) - m['ini']) < max(CERCA_S, float(m.get('dur') or 0.0)) for m in mios)
    base['eventos'] = sorted([e for e in base.get('eventos') or [] if e.get('a_mano') is not True and not choca(e)] + mios, key=lambda e: float(e.get('ini') or 0.0))
    return base
