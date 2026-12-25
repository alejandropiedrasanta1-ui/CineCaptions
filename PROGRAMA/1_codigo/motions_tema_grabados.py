# CineCaptions · By Cinema Productions
# motions_tema_grabados.py — v6.14: los motions del tema YA GRABADOS (pequeños .webm con transparencia): ponerlos en el cuadro es descomprimir y copiar,
# sin abrir Chrome. Dos sitios: los que vienen con el programa (2_recursos/edicion_pro/tema_grabados, con los colores de fábrica de cada estilo) y los que
# este equipo ya dibujó una vez (con SUS colores): el siguiente video los tiene al momento.
#   sirve(props)            → la clave si ese motion puede salir de una grabación (el objeto solo, sin letras ni datos), o None
#   buscar(clave)           → la ruta del .webm, o None
#   fotogramas(ruta, props) → los fotogramas ya a su tamaño, con su entrada y su salida
#   guardar(mov, clave)     → deja en el equipo lo que Chrome acaba de dibujar
# Se graban a LADO px con el golpe en GOLPE_S; quien cambie un dibujo sube DIBUJO y los regraba (herramientas_dev/grabar_motions_tema.py).
from __future__ import annotations

import hashlib
import json
import os
from fractions import Fraction
from pathlib import Path

DIBUJO = 1                                    # sube al cambiar un .tsx de remotion/src/tema: lo grabado antes deja de valer
LADO, ZONA, GOLPE_S, DURA_S, FPS = 512, 460, 0.42, 3.2, 30
MARGEN = (LADO - ZONA) // 2
AMPLIA = 1.35                                 # más grande que esto ya se vería blando: lo dibuja Chrome
SALE_S = 0.24
EN_EL_EQUIPO = 260                            # cuántos se guardan como mucho (~0,3 MB cada uno)
# los que escriben algo por dentro (un letrero, una cifra): cambian con el idioma y la letra del estilo
CON_LETRA = set('''balanza bascula batido bebe bola_disco brujula campana carta cartel chat chip cronometro deuda examen expediente firma gafete gasolina globos grafico hotel invitacion laptop libro
luna mesa metro motor movil pasaporte pastel pizarra plano post receta recibo sellado tarjeta termometro tienda trofeo ubicacion velocimetro video periodico en_vivo camiseta marcador encuesta'''.split())


def _del_programa():
    from sfx_rules import base_recursos
    return Path(base_recursos()) / 'edicion_pro' / 'tema_grabados'


def _del_equipo():
    import edicion_pro as EP
    return Path(EP.CARPETA).parent / 'motions_tema'


def _color(c):
    """Los colores, de 8 en 8: dos amarillos que nadie distingue son el mismo dibujo."""
    try:
        return '%02x%02x%02x' % tuple(min(255, int(round(int(str(c)[k:k + 2], 16) / 8.0)) * 8) for k in (1, 3, 5))
    except (ValueError, IndexError):
        return str(c)


def clave(objeto, piel):
    p = piel or {}
    datos = [DIBUJO, objeto] + [p.get(k) for k in ('acabado', 'gama', 'curva', 'recorte')] + [round(float(p.get(k) or 0.0), 1) for k in ('grosor', 'brillo', 'borde')] + [_color(p.get(k)) for k in ('c1', 'c2', 'tinta')]
    return f"{objeto}_{hashlib.sha1(json.dumps(datos).encode('utf-8')).hexdigest()[:12]}"


def sirve(props):
    import motions_tema_lexico as LX
    p = props or {}
    try:
        x, y, w, h = p['zona']
        if p.get('forma') != 'palabra' or p.get('objeto') in CON_LETRA or 'ancho' in LX.OBJETOS[p['objeto']]['marcas'] or abs(w - h) > 2 or w > ZONA * AMPLIA:
            return None
        if any(p.get(k) for k in ('v', 'partes', 'cifra', 'rotulo')) or float(p.get('kk') or 1.0) < 1.0 or p.get('energia') is not None or float(p.get('_fps') or 30) > 31:
            return None
        g = (p.get('golpes') or [9])[0]
        return clave(p['objeto'], p.get('piel')) if g <= GOLPE_S + 0.02 and float(p['_dur']) + GOLPE_S - g <= DURA_S + 0.01 else None
    except (KeyError, TypeError, ValueError):
        return None


def buscar(c):
    for carpeta in (_del_programa, _del_equipo):
        try:
            f = carpeta() / f'{c}.webm'
            if f.is_file() and f.stat().st_size > 2000:
                if carpeta is _del_equipo:
                    os.utime(f, None)                                            # (en uso: no se poda)
                return f
        except Exception:
            continue
    return None


def props_canonicas(objeto, piel):
    """Lo que se pide a Remotion para grabarlo: solo, sin salida (se añade al colocarlo) y con el golpe siempre en el mismo sitio."""
    return {'objeto': objeto, 'forma': 'palabra', 'v': {}, 'golpes': [GOLPE_S], 'zona': [MARGEN, MARGEN, ZONA, ZONA], 'piel': piel, 'sale': 0.0001, '_ancho': LADO, '_alto': LADO, '_fps': FPS, '_dur': DURA_S}


def comprimir(mov, webm, calidad=34, rapido=False):
    """ProRes con alfa → VP9 con alfa (~0,3 MB). El color, BT.709 como el resto de la PRO."""
    import av
    tmp = Path(webm).with_suffix('.tmp.webm')
    tmp.parent.mkdir(parents=True, exist_ok=True)
    with av.open(str(mov)) as c, av.open(str(tmp), 'w') as o:
        v = c.streams.video[0]
        s = o.add_stream('libvpx-vp9', rate=FPS, options={'crf': str(calidad), 'b': '0', 'row-mt': '1', 'cpu-used': '7' if rapido else '4', 'deadline': 'realtime' if rapido else 'good', 'auto-alt-ref': '0', 'g': '96'})
        cc = s.codec_context
        cc.width, cc.height, cc.pix_fmt = v.codec_context.width, v.codec_context.height, 'yuva420p'
        cc.colorspace, cc.color_range, cc.bit_rate = 1, 1, 0                      # (sin el 0, PyAV pone 1 Mb/s y la calidad fija no cuenta)
        n = 0
        for f in c.decode(v):
            f = f.reformat(format='yuva420p')
            f.time_base, f.pts, n = Fraction(1, FPS), n, n + 1
            f.pict_type = 0                                                       # (en ProRes todos son clave; heredado, el .webm salía entero de claves y pesaba ×8)
            for p in s.encode(f):
                o.mux(p)
        for p in s.encode():
            o.mux(p)
    if n < 10:
        raise ValueError('la grabación salió corta')
    os.replace(tmp, webm)
    return Path(webm)


def _leer(webm):
    """Los fotogramas del .webm con su transparencia (hay que pedir el decodificador de libvpx: el de siempre la tira)."""
    import av
    with av.open(str(webm)) as c:
        v = c.streams.video[0]
        d = av.CodecContext.create('libvpx-vp9', 'r')
        d.extradata = v.codec_context.extradata
        for p in c.demux(v):
            for f in d.decode(p if p.size else None):
                yield f


def fotogramas(webm, props):
    """Los fotogramas (yuva444p10le, del tamaño que pide su zona) de ese motion: empieza donde toca para que el golpe caiga en su palabra, y sale encogiéndose."""
    fps, dur = float(props.get('_fps') or 30), float(props['_dur'])
    l = max(16, int(round(props['zona'][2] * LADO / ZONA)))
    total, antes = max(1, int(round(dur * fps))), GOLPE_S - float(props['golpes'][0])
    quiere, hechos, ultimo = 0, 0, None
    for k, f in enumerate(_leer(webm)):
        while hechos < total and int(round((hechos / fps + antes) * FPS)) == k:
            yield _a_su_medida(f, l, (hechos / fps - (dur - SALE_S)) / SALE_S)
            hechos += 1
        ultimo = f
        if hechos >= total:
            return
    while ultimo is not None and hechos < total:
        yield _a_su_medida(ultimo, l, (hechos / fps - (dur - SALE_S)) / SALE_S)
        hechos += 1


def _a_su_medida(f, l, s):
    """El fotograma a l×l; en la salida (s de 0 a 1) se encoge hacia abajo y se funde, igual que en MotionTema.tsx."""
    import av
    import numpy as np
    f.colorspace, f.color_range = 1, 1
    if s <= 0:
        return f.reformat(l, l, 'yuva444p10le')
    s = min(1.0, s)
    q = 4 * s ** 3 if s < 0.5 else 1 - (2 - 2 * s) ** 3 / 2                       # (la misma curva que `io` en base.tsx)
    m = max(8, int(round(l * (1 - 0.22 * q))))
    chico, out = f.reformat(m, m, 'yuva444p10le'), av.VideoFrame(l, l, 'yuva444p10le')
    x, y = int((l - m) * 0.5), min(l - m, int(round((l - m) * 0.82 + 16 * q * l / 460.0)))
    vida = min(1.0, max(0.0, (1 - s) * 2.2))
    for k, fondo in enumerate((64, 512, 512, 0)):
        de, a = np.frombuffer(chico.planes[k], np.uint16).reshape(m, -1)[:, :m], np.full((l, out.planes[k].line_size // 2), fondo, np.uint16)
        a[y:y + m, x:x + m] = (de * vida).astype(np.uint16) if k == 3 else de
        out.planes[k].update(a.tobytes())
    return out


def guardar(mov, c):
    """Lo que Chrome acaba de dibujar, para el próximo video. Nunca lanza."""
    try:
        carpeta = _del_equipo()
        comprimir(mov, carpeta / f'{c}.webm', 32, rapido=True)
        viejos = sorted(carpeta.glob('*.webm'), key=lambda f: f.stat().st_mtime)
        for f in viejos[:max(0, len(viejos) - EN_EL_EQUIPO)]:
            f.unlink(missing_ok=True)
        return True
    except Exception:
        try:
            import registro
            registro.excepcion(origen='motions del tema (guardar la grabación)')
        except Exception:
            pass
        return False
