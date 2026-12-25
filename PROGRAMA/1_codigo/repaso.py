# CineCaptions · By Cinema Productions
# 1_codigo/repaso.py — v6.14: el REPASO de «Todo por ti»: antes de grabar o colocar, compone unos fotogramas ya editados, los mide y se los enseña a la IA que ve.
"""
El vigilante (vigilante_pro.py) comprueba los TEXTOS de los gráficos; esto mira el RESULTADO, como un editor antes de entregar: ¿el gráfico tapa la cara o el
producto?, ¿pisa los captions?, ¿tiene que ver con lo que se dice? La IA opina (motor_texto, modo 'repaso') y las cuentas mandan: nada se quita solo porque
ella lo diga. Lo que estorba se corre al hueco limpio más cercano y, si no cabe en ninguno, se quita. Una vuelta, nunca dos.

    revisar(pro, video, medidas, cues, estilo, …) -> {'vistos', 'cambios': [{'t', 'que', 'por', 'clip'}], 'ia', 'segundos'}     (cambia `pro`: edicion_pro_fuera.Pro)

Un clip corrido lleva 'dx', 'dy' (fracciones del cuadro): los respetan edicion_pro_fuera._Clip (MP4) y a_premiere. Lo marcado a mano se corre, nunca se quita.
"""
import time
from pathlib import Path

import numpy as np

MAX_VISTOS = 10
LADO = 1056                              # se compone a este lado mayor: es el tamaño con que mira la IA, y de sobra para medir
TAPA_CARA, TAPA_CARA_IA = 0.18, 0.05     # qué parte de la cara puede quedar debajo de un gráfico: sin opinión de la IA y si ella dice que la tapa
TAPA_COSA, TAPA_COSA_IA = 0.40, 0.15
TAPA_MANO = 0.45                         # una mano que gesticula: medio tapada ya no se entiende el gesto
PISA_CAPTION = 0.10                      # y qué parte de las letras
PANTALLA = 0.80                          # más que esto del cuadro = va a pantalla completa a propósito
ZONA_V, ZONA_H = (0.05, 0.10, 0.95, 0.88), (0.03, 0.05, 0.97, 0.95)        # por dónde se puede correr un gráfico


def _momentos(clips, dur, cues):
    """Los segundos que se miran: cada gráfico ya entrado (los más largos primero) y, si faltan, algunos con solo los captions."""
    ts = []
    for c in sorted(clips, key=lambda c: -(c['t1'] - c['t0'])):
        t = round(c['t0'] + 0.6 * (c['t1'] - c['t0']), 3)
        if all(abs(t - x) > 0.2 for x in ts):
            ts.append(t)
        if len(ts) >= MAX_VISTOS - 2:
            break
    solos = [round((float(c['start']) + float(c['end'])) / 2.0, 3) for c in cues or [] if c.get('start') is not None and c.get('end') is not None]
    solos = [t for t in solos if t < dur and not any(c['t0'] <= t < c['t1'] for c in clips)]
    faltan = min(len(solos), max(2 if ts else 0, 6 - len(ts)))
    ts += [solos[int((k + 0.5) * len(solos) / faltan)] for k in range(faltan)] if faltan else []
    return sorted(ts)


def _caja(alfa):
    """La caja [x0, y0, x1, y1] (0–1) de lo que se ve de un clip, o None."""
    ys, xs = np.nonzero(alfa)
    if not len(ys):
        return None
    h, w = alfa.shape
    return [xs.min() / w, ys.min() / h, (xs.max() + 1) / w, (ys.max() + 1) / h]


def _dentro(mascara, caja):
    """Qué parte de `caja` está cubierta en `mascara`."""
    h, w = mascara.shape
    r = mascara[int(caja[1] * h):max(int(caja[1] * h) + 1, int(np.ceil(caja[3] * h))), int(caja[0] * w):max(int(caja[0] * w) + 1, int(np.ceil(caja[2] * w)))]
    return float(r.mean()) if r.size else 0.0


def otro_sitio(caja, prohibido, vertical=True):
    """(dx, dy) lo más corto posible para que `caja` no pise ninguna de las cajas prohibidas sin salirse de la zona; None si no cabe en ningún sitio."""
    x0, y0, x1, y1 = caja
    zona = ZONA_V if vertical else ZONA_H
    mejor = None
    for dy in np.arange(-0.6, 0.601, 0.02):
        if y0 + dy < zona[1] or y1 + dy > zona[3]:
            continue
        for dx in np.arange(-0.6, 0.601, 0.03):
            if x0 + dx < min(zona[0], x0) or x1 + dx > max(zona[2], x1):
                continue
            largo = abs(dy) + 0.8 * abs(dx)
            if mejor is not None and largo >= mejor[0]:
                continue
            if all(min(x1 + dx, p[2]) <= max(x0 + dx, p[0]) or min(y1 + dy, p[3]) <= max(y0 + dy, p[1]) for p in prohibido):
                mejor = (largo, round(float(dx), 3), round(float(dy), 3))
    return mejor[1:] if mejor is not None and mejor[0] <= 0.62 else None


def _holgada(c, m=0.02):
    return [c[0] - m, c[1] - m, c[2] + m, c[3] + m]


def _capas_de_captions(cues, ts, w, h, estilo, pro, k, emoji_arriba):
    """Los captions de esos segundos, ya dibujados al tamaño del repaso y donde la PRO los deja."""
    import edicion_pro_fuera as FUERA
    import render_sin_resolve as RSR
    cerca = [c for c in cues or [] if any(float(c.get('start') or 0) - 0.1 <= t <= float(c.get('end') or 0) + 0.1 for t in ts)]
    if not cerca:
        return []
    capas = RSR.preparar(cerca, w, h, emoji_arriba=emoji_arriba, estilo=estilo)
    chico = FUERA.Pro()
    chico.quitar, chico.mover = list(pro.quitar), [(a, b, sube * k, lado * k) for a, b, sube, lado in pro.mover]
    return FUERA.ajustar(capas, chico)


def _preguntar(fotos, items, firma, idioma, al_estado):
    import ia_texto
    import mirada
    ruta = []

    def datos():
        ruta.append(mirada._npz('repaso', {'g': [mirada._a(f, *mirada._tamano(f.shape[0], f.shape[1], mirada.HUECOS_G)) for f in fotos]}))
        return {'imagenes': ruta[0], 'items': items}
    try:
        huella = [firma, [round(float(f[::16, ::16].mean()), 2) for f in fotos], items]
        r = ia_texto.preguntar('repaso', datos, huella, 'vistos', 'Cargando la IA que repasa la edición…', al_estado, ojos=True, idioma=idioma, decir='repasar la edición')
        return (r or {}).get('vistos') or []
    except Exception:
        _registrar('la IA que repasa')
        return []
    finally:
        for f in ruta:
            Path(f).unlink(missing_ok=True)


def revisar(pro, video, medidas, cues=None, estilo=None, mirada=None, palabras=None, idioma='es', al_estado=None, con_ia=True, a_mano=(), emoji_arriba=True, fotos=None, mover=True):
    """Ver la cabecera. `a_mano` = los segundos marcados por el usuario; `fotos`: una lista donde dejar (t, imagen compuesta) para enseñarlas; `mover` = False donde
    los clips no se pueden correr (Resolve): lo que estorba se quita."""
    import edicion_pro_fuera as FUERA
    import edicion_pro_persona as PE
    import mirada as MI
    import render_sin_resolve as RSR
    t_ini = time.time()
    salida = {'vistos': 0, 'cambios': [], 'ia': False, 'segundos': 0.0}
    W, H = int(medidas['ancho']), int(medidas['alto'])
    k = min(1.0, LADO / float(max(W, H)))
    w, h = int(W * k) // 2 * 2, int(H * k) // 2 * 2
    graficos = [c for c in pro.clips if FUERA.ORDEN['detras'] <= c['z'] <= FUERA.ORDEN['iconos'] and not c.get('persona') and not c.get('luz')]
    ts = _momentos(graficos, float(medidas['duracion']), cues)
    if not ts:
        return salida
    if al_estado:
        al_estado('Repasando la edición antes de entregarla…')
    capas = _capas_de_captions(cues, ts, w, h, estilo, pro, k, emoji_arriba) if cues else []
    lectores = [FUERA._Clip(c, w, h) for c in pro.clips if not c.get('luz')]
    vistas = []
    import textos_imagen
    textos = textos_imagen.intocables(video)                                  # (lo que el video ya traía escrito)
    try:
        for t in ts:
            base = PE.fotograma(video, t)
            if base is None:
                continue
            arr = np.array(MI._a(base, h, w))
            limpio = arr.copy()
            alfas, letras = [], np.zeros((h, w), bool)

            def poner(encima):
                for lee in lectores:
                    c = lee.c
                    if c['encima'] is not encima or not c['t0'] - 1e-4 <= t < c['t1']:
                        continue
                    a = lee.en(t)
                    if a is None:
                        continue
                    if a.ndim == 3 and any(c is g for g in graficos):
                        alfas.append((c, a[..., 3] > 90))
                    FUERA.Capas.poner(arr, a, limpio)
            poner(False)
            if capas:
                antes = arr.copy()
                RSR.componer(arr, capas, t)
                letras = np.abs(arr.astype(np.int16) - antes.astype(np.int16)).max(axis=2) > 60
            poner(True)
            caras = MI.cabezas(PE.caras(limpio), PE.cuerpos(limpio))
            m = MI.en(mirada, t) or {}
            manos = MI._manos(limpio, PE, PE.caras(limpio) or [], PE.cuerpos(limpio) or [])
            vistas.append({'t': t, 'textos': textos, 'manos': [q['caja'] for q in manos], 'foto': arr, 'alfas': alfas, 'letras': letras, 'caras': [[float(v) for v in c] for c in caras if (c[2] - c[0]) * (c[3] - c[1]) > 0.0006], 'objeto': m.get('objeto'),
                           'dicho': MI.dicho_en(palabras, t - 1.3, t + 1.3)})
    finally:
        for lee in lectores:
            lee.cerrar()
    if not vistas:
        return salida
    salida['vistos'] = len(vistas)
    if fotos is not None:
        fotos.extend((v['t'], v['foto']) for v in vistas)
    items = [{'dicho': v['dicho'], 'puesto': ', '.join(dict.fromkeys(str(c.get('nombre') or 'un gráfico animado') for c, _a in v['alfas'])) or 'ninguno'} for v in vistas]
    opina = _preguntar([v['foto'] for v in vistas], items, MI._firma(video) or str(video), idioma, al_estado) if con_ia else []
    salida['ia'] = bool(opina)
    hechos = []
    for n, v in enumerate(vistas):
        ia = opina[n] if n < len(opina) else {}
        for c, alfa in v['alfas']:
            if any(c is x for x in hechos) or c['z'] == FUERA.ORDEN['detras']:       # (lo que va detrás de la persona no puede taparla)
                continue
            caja = _caja(alfa)
            if caja is None or float(alfa.mean()) > PANTALLA:
                continue
            motivo = _que_falla(v, ia, alfa)
            if not motivo:
                continue
            hechos.append(c)
            marcado = any(abs(float(x) - c['t0']) <= 1.0 for x in a_mano)
            letras = _caja(v['letras'])
            sitio = None if motivo == 'no viene a cuento' or not mover else otro_sitio(
                caja, [_holgada(f) for f in v['caras']] + [_holgada(q, 0.005) for q in v['manos'] + v.get('textos', [])] + ([_holgada(letras, 0.01)] if letras else []) + ([v['objeto']] if v['objeto'] else []), h >= w)
            if sitio is not None:
                c['dx'], c['dy'] = sitio
                salida['cambios'].append({'t': c['t0'], 'que': 'movido', 'por': motivo, 'clip': c})
            elif not marcado:
                salida['cambios'].append({'t': c['t0'], 'que': 'quitado', 'por': motivo, 'clip': c})
    _quitar(pro, [x['clip'] for x in salida['cambios'] if x['que'] == 'quitado'])
    salida['segundos'] = round(time.time() - t_ini, 1)
    return salida


def _que_falla(v, ia, alfa):
    """Qué tiene de malo ese gráfico en ese fotograma ('' = nada). La IA baja el listón de lo que se mide; sola no quita nada salvo lo que no viene a cuento."""
    cara = max((_dentro(alfa, c) for c in v['caras']), default=0.0)
    if cara > TAPA_CARA or (ia.get('tapa') == 'cara' and cara > TAPA_CARA_IA):
        return 'tapaba la cara'
    if v['objeto']:
        cosa = _dentro(alfa, v['objeto'])
        if cosa > TAPA_COSA or (ia.get('tapa') == 'producto' and cosa > TAPA_COSA_IA):
            return 'tapaba lo que enseñas'
    if max((_dentro(alfa, q) for q in v['manos']), default=0.0) > TAPA_MANO:
        return 'tapaba una mano'
    if max((_dentro(alfa, q) for q in v.get('textos') or []), default=0.0) > TAPA_MANO:
        return 'tapaba un texto de tu video'
    tinta = int(v['letras'].sum())
    if tinta > 200 and float((v['letras'] & alfa).sum()) / tinta > PISA_CAPTION * (0.5 if ia.get('lee') == 'mal' else 1.0):
        return 'pisaba los captions'
    if ia.get('encaja') is False and len(v['alfas']) == 1 and ia.get('nota') and not _suena(v):
        return 'no viene a cuento'
    return ''


def _suena(v):
    """¿El gráfico dice algo de lo que se oye en ese momento? (con sus propios textos, si se saben; sin ellos no se le quita la razón al planificador)."""
    import mirada as MI
    texto = ' '.join(str(c.get('texto') or '') for c, _a in v['alfas'])
    suyas = {MI._plano(x) for x in texto.split() if len(MI._plano(x)) > 2}
    return not suyas or bool(suyas & {MI._plano(x) for x in v['dicho'].split()})


def _quitar(pro, fuera):
    """Quita esos clips con su sonido, y devuelve los captions que el planificador había escondido porque «ya los decía» el gráfico."""
    if not fuera:
        return
    pro.clips = [c for c in pro.clips if not any(c is x for x in fuera)]
    for c in fuera:
        otros = [o['t0'] for o in pro.clips]
        if c['t0'] > 1.2 and not any(abs(t - c['t0']) < 0.35 for t in otros):
            pro.sonidos = [s for s in pro.sonidos if not -0.35 <= float(s[0]) - c['t0'] <= 0.15]
        pro.quitar = [(a, b) for a, b in pro.quitar if not (a < c['t1'] and c['t0'] < b)]
        pro.unisono = [(a, b) for a, b in getattr(pro, 'unisono', []) if not (a < c['t1'] and c['t0'] < b)]


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'El repaso · {que}')
    except Exception:
        pass
