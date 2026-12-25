# CineCaptions · By Cinema Productions
# 1_codigo/motions_estilo.py — v6.14: los motions de siempre, con el material del estilo de captions (neón, volumen, pegatina, línea).
"""
La píldora, el título, la lista, la ruta, el concepto, las cajas misterio y el avión eran iguales en los nueve estilos (tarjetas oscuras, violeta o el color
del video). Ahora se dibujan con el taller de los motions del tema (remotion/src/tema/base.tsx) en remotion/src/estilo. `vestir` le da a cada pieza la PIEL
del estilo (`pielE`: letra, colores, acabado) y el instante en que aterriza (`golpe`); el componente de siempre, al verla, saca su versión nueva.

    vestir(plan, op, piel)          al aplicar, tras los estilos del usuario: lo que él eligió en Efectos (una variante) se queda como está; sus colores mandan
    fuera_los_viejos(plan, op)      tachado, persianas y texto mixto ya no se eligen solos: los hace mejor el caption mismo (edicion_pro_unisono); a mano, sí
"""
import re
from pathlib import Path

# componente → sección de Efectos (estilos_pro) y segundos que tarda en aterrizar desde que empieza su clip
CON_PIEL = {'AcompananteT5': ('pildora', 0.30), 'TituloNeonK': ('kit', 0.30), 'ListaRazonesK': ('kit', 0.30), 'RutaK': ('kit', 0.30), 'ConceptoK': ('kit', 0.32), 'MisterioK': ('kit', 0.30),
            'AvionPapel': ('kit', None)}
# Dibujadas (estilo/Kit8.tsx) pero SIN MIRAR todavía en los nueve estilos: al darlas por buenas, a CON_PIEL con ('kit', 0.30) o ('emojis'…) según su sección
POR_VER = ('RuedaK', 'AbanicoK', 'RecorteK', 'SeleccionK', 'CalendarioK', 'RedNeonK', 'VisorRec', 'AroCara')
VIEJOS = {'TachadoRojo': 'kit:tachado', 'Persianas': 'kit:persianas', 'MixtoK': 'kit:mixto'}


def vestir(plan, op, piel, piezas=None):
    """Cambia las piezas del plan (o `piezas`). Devuelve cuántas llevan ya el material de su estilo. Nunca lanza."""
    n = 0
    try:
        import estilos_pro as EST
        elegido = {}
        for p in (plan.get('piezas') or []) if piezas is None else piezas:
            seccion, aterriza = CON_PIEL.get(str(p.get('remotion') or ''), (None, None))
            if not seccion or not piel or p.get('quitar'):
                continue
            if seccion not in elegido:
                elegido[seccion] = EST.resolver(seccion, op)
            variante, colores = elegido[seccion]
            if variante is not None:                                   # (el usuario eligió cómo la quiere)
                continue
            mia = dict(piel)
            for hueco, clave in (('acento', 'c1'), ('acento2', 'c2')):
                if re.fullmatch(r'#[0-9a-fA-F]{6}', str(colores.get(hueco) or '')):
                    mia[clave] = colores[hueco]
            v = p.setdefault('valores', {})
            otra_vez = bool(v.get('pielE'))                            # (el mismo plan, para otro destino: la piel se renueva, el adelanto no se repite)
            v['pielE'] = mia
            if aterriza is not None:
                if p['remotion'] == 'AcompananteT5' and not otra_vez:  # (empezaba con su palabra: ahora empieza antes y aterriza en ella)
                    p['ini'] = round(max(0.0, float(p['ini']) - 0.16), 3)
                v['golpe'] = aterriza
                p['golpe'] = round(float(p['ini']) + aterriza, 3)
                p['golpes'] = [p['golpe']]
            n += 1
    except Exception:
        try:
            import registro
            registro.excepcion(origen='motions con el material del estilo')
        except Exception:
            pass
    return n


def gestos(p):
    """Lo que hace la versión nueva de una pieza y cuándo: [(s de la línea de tiempo, gesto de sonido_motions, dB, qué es)], o None si va la de siempre (sin `pielE`).
    Los tiempos son los de estilo/Pildora.tsx y estilo/Kit.tsx: si se cambian allí, aquí también."""
    v, que = p.get('valores') or {}, str(p.get('remotion') or '')
    if not v.get('pielE') or que not in CON_PIEL:
        return None
    a = float(p.get('ini') or 0)
    g = a + float(v.get('golpe', float(v.get('entra') or 0) + 0.62 if que == 'AvionPapel' else 0.3))

    def num(clave, fabrica):
        try:
            return float(v.get(clave) if v.get(clave) not in (None, '') else fabrica)
        except (TypeError, ValueError):
            return float(fabrica)
    if que == 'AcompananteT5':
        tipo = v.get('tipo')
        if tipo == 'redes':
            return [(g, 'pop', -1, 'entra la píldora'), (g + 0.42, 'clic', 1, 'se pulsa el botón')]
        if tipo == 'lugar':
            return [(g, 'alfiler', 0, 'cae el pin con su bandera')]
        if tipo in ('cifra', 'dinero', 'tiempo'):
            return [(g + 0.70, 'contador', 0, f'la {tipo} cuenta y clava')] + ([(g, 'moneda', -1, 'llega el dinero')] if tipo == 'dinero' else [])
        return [(g, 'rebote', 0, f'entra {tipo or "la píldora"}')]
    if que == 'TituloNeonK':
        return [(g, 'sello' if v.get('numero') else 'desliza', 0, 'cae el número'), (g + 0.34, 'pop', -3, 'sale la chapa')][:2 if v.get('subtitulo') else 1]
    if que == 'ListaRazonesK':
        n = max(1, min(6, len([x for x in str(v.get('items') or '').split('|') if x.strip()]) or int(num('n', 3))))
        paso = max(num('cada', 0.22), 0.26)
        return [(g + k * paso, 'pop', -3 + 3.0 * k / n, f'llega la fila {k + 1}') for k in range(n)]
    if que == 'RutaK':
        n, paso = max(2, min(7, int(num('n', 4)))), max(0.2, num('cada', 0.26))
        return [(g, 'ruta', 1, 'el camino se dibuja'), (g + (n - 1) * paso, 'alfiler', -1, 'se clava la bandera')]
    if que == 'ConceptoK':
        return [(g, 'tarjeta', 0, 'aterriza el objeto con su palabra')]
    if que == 'MisterioK':
        n = max(1, min(5, int(num('n', 3))))
        return [(g + 0.18 * k, 'tarjeta', -3 + k, f'cae la caja {k + 1}') for k in range(n)] + ([(g + 0.55 + 0.18 * (n - 1), 'premio', 1, 'se abre la caja')] if num('revelar', 0) > 0 else [])
    return [(max(a, g - 0.45), 'avion', 0, 'el avión de papel llega')]


def caja(t):
    """(x, y, ancho, alto) px del trozo del cuadro que ocupa el dibujo de este trabajo de Remotion (con sus entradas y salidas), o None: entero."""
    p, ident = t.get('props') or {}, t.get('id')
    W, H = int(p.get('_ancho') or 0), int(p.get('_alto') or 0)
    if W < 400 or H < 400:
        return None
    U = min(W, H) / 1080.0
    x, y = W * float(p.get('x', 50) or 50) / 100.0, H * float(p.get('y', 50) or 50) / 100.0
    if ident == 'KitNeon':                                             # (los captions del Estilo 1: una franja; sus motions, entero)
        esc = p.get('escena') or []
        a = (esc[0] or {}).get('a') if len(esc) == 1 and esc[0].get('fn') == 'hook' else None
        if not a or a.get('glide') or not a.get('items'):
            return None
        import kit_neon as KN
        _x0, y0, _x1, y1 = KN._tinta(a)
        k = W / 1080.0
        r = (0, (y0 - 130) * k, W, (y1 + 120) * k)
    elif ident == 'Unisono':
        piel = p.get('piel') or {}
        cajas = [(c['x'], c['y'], c['x'] + c['w'], c['y'] + c['h']) for c in p.get('capas') or []]
        for z in (p.get('zona'), p.get('clave') if cajas else None, p.get('abraza')):
            if z:
                cajas.append((z[0], z[1], z[0] + z[2], z[1] + z[3]))
        if not cajas:
            return None
        alto_z = float((p.get('zona') or [0, 0, 0, 0])[3])
        m = (90 + (0.45 * alto_z if piel.get('acabado') else 0.2 * alto_z)) * 1.0
        r = (0, min(c[1] for c in cajas) - m, W, max(c[3] for c in cajas) + m)
    elif not p.get('pielE'):
        return None
    elif ident == 'AcompananteT5':
        r = (W / 2.0 - 400 * U, y - 230 * U, W / 2.0 + 400 * U, y + 170 * U)
    else:
        E = U * float(p.get('escala') or 1)
        n = max(1, min(6, len([i for i in str(p.get('items') or '').split('|') if i.strip()]) or int(p.get('n') or 3)))
        medidas = {'TituloNeonK': (520, 780, 260), 'ListaRazonesK': (None, 72 * n + 90, 72 * n + 90), 'RutaK': (480, 420, 280), 'ConceptoK': (450, 490, 370), 'MisterioK': (500, 780, 290)}.get(ident)
        if not medidas:
            return None
        lado, sube, baja = medidas
        r = (0 if lado is None else x - lado * E, y - sube * E, W if lado is None else x + lado * E, y + baja * E)
    x0, y0, x1, y1 = max(0, int(r[0])), max(0, int(r[1])), min(W, int(r[2]) + 1), min(H, int(r[3]) + 1)
    an, al = min(W, (x1 - x0 + 47) // 48 * 48), min(H, (y1 - y0 + 47) // 48 * 48)      # (medidas redondas: los del mismo tamaño van en una sola tira)
    if an <= 0 or al <= 0 or an * al > 0.66 * W * H:
        return None
    return max(0, min(x0, W - an)), max(0, min(y0, H - al)), an, al


# Medido (2026-12-25): 3 clips de tamaños distintos, 62-113 s a cuadro entero y 120-167 s a trozos: una tira por tamaño y el pegado cuestan más de lo que
# ahorra el lienzo. OJO: medido con otra grabación en marcha en el mismo equipo (alternando las dos formas, dos veces cada una): hay que repetirlo. Con muchos clips iguales (los captions del Estilo 1) debería compensar, pero está SIN medir: apagado hasta entonces.
A_TROZOS = False
# «Tema», con sus objetos: a su medida, entre 1,2 y 1,8 veces más rápido (sin contar abrir Chrome).
MINIMO_FOTOGRAMAS = 300


def chicos(trabajos):
    """Como motions_tema._lienzo_chico, para los de aquí: [(trabajo, el mismo dibujando solo su trozo, (x, y))]. Todos con el MISMO tamaño, para que vayan en una
    sola tira; los que piden mucho más alto que los demás se quedan a cuadro entero. Vacío si está apagado o no compensa."""
    con = []
    for t in trabajos if A_TROZOS else ():
        try:
            c = caja(t)
        except Exception:
            c = None
        if c:
            con.append((t, c))
    if not con:
        return []
    W, H = int(con[0][0]['props']['_ancho']), int(con[0][0]['props']['_alto'])
    con = [(t, c) for t, c in con if (int(t['props']['_ancho']), int(t['props']['_alto'])) == (W, H)]

    def cuadros(lista):
        return sum(float(t['props'].get('_dur') or 0) * float(t['props'].get('_fps') or 30) for t, _c in lista)
    mejor, gana = [], 0.0
    for tope in sorted({c[3] for _t, c in con}):                       # (hasta qué alto juntar: el que más dibujo ahorra)
        van = [(t, c) for t, c in con if c[3] <= tope]
        ahorro = cuadros(van) * (1.0 - max(c[2] for _t, c in van) * tope / float(W * H))
        if ahorro > gana:
            mejor, gana = van, ahorro
    if cuadros(mejor) < MINIMO_FOTOGRAMAS or gana < 0.4 * cuadros(mejor):
        return []
    an, al, out = max(c[2] for _t, c in mejor), max(c[3] for _t, c in mejor), []
    for t, (x, y, w, h) in mejor:
        x, y = max(0, min(x - (an - w) // 2, W - an)), max(0, min(y - (al - h) // 2, H - al))
        p, sal = t['props'], Path(str(t['salida']))
        out.append((t, dict(t, props=dict(p, _vista=[W, H, x, y], _ancho=an, _alto=al), salida=str(sal.with_name(sal.stem + '.hueco.mov'))), (x, y)))
    return out


def fuera_los_viejos(plan, op):
    """Quita del plan los que ya no se eligen solos. Se quedan los puestos a mano (`_marca`) y los que el usuario escogió uno a uno en la página de motions."""
    ids = set((op or {}).get('pro_motions') or [])
    a_mano = str((op or {}).get('pro_motions_modo') or '') == 'elegidos' and len([i for i in ids if str(i).startswith('kit:')]) <= 3
    plan['piezas'] = [p for p in plan.get('piezas') or [] if p.get('remotion') not in VIEJOS or p.get('_marca') or (a_mano and VIEJOS[p['remotion']] in ids)]
    return plan
