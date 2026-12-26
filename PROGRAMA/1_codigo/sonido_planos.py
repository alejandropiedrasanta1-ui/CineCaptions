# CineCaptions · By Cinema Productions
# 1_codigo/sonido_planos.py — cómo suena un MONTAJE de planos (montaje_pro) en cada estilo: sus planos, sus transiciones con dirección y su ambiente (v6.14).
"""Los sonidos viajan con el programa (biblioteca_sonido, los hace 4_diseno/sonidos_estilos): 21_ESTILOS/ESTILO_N «plano, revela, detras, arco», 23_FOLEY,
24_TRANSICIONES y 25_AMBIENTES. Aquí se decide cuál, cuándo y desde dónde; con contención (lo aprendido de la referencia del dueño): UN sonido por idea, en su
golpe; mientras se habla los textos callan; dos golpes nunca a menos de SEPARA s; el ambiente, solo en un plano de concepto y muy por debajo.

    del_montaje(plan, estilo, fps)  → [{'t', 'archivo', 'rol', 'db', 'hacia', 'que', 'dur'?}]   lo que suena (sin audio)
    hornear(eventos, carpeta, …)    → [{'pista', 'ini' (cuadro), 'archivo' (WAV), 'dur', 'db', 'que'}]   listo para colocar, con sitio para la voz
    entregar(eventos, raiz, …)      → lo mismo suelto para un proyecto editable: «4 Sonido/Efectos/NN Nombre.wav» y «Ambiente.wav» (48 kHz, 24 bits) y su parte de capas.json
    transicion(estilo, k) · ambiente_de(texto o temas)   para quien arme los planos de otra manera
`plan` = {'fin', 'planos': [{'tipo', 'ini', 'fin', 'sal'?, 'ent'?, …textos con su segundo}]} (montaje_pro)."""
import hashlib
import math
import re
from pathlib import Path

import numpy as np

SR = 48000
SEPARA = 0.32
ENTRE_TRANSICIONES = 3.5                         # s: no suena cada corte; el ojo ya lo ve
OIDO = {'plano': -9.0, 'revela': -5.0, 'detras': -7.0, 'arco': -12.0, 'foley': -10.0, 'transicion': -12.0, 'acento': -6.5, 'cierre': -10.0, 'ambiente': -24.0}      # frente a la voz (dB)
# las transiciones que son de su material (la primera, la suya); entre estilos no se repite la primera
TRANSICIONES = {1: ('luz', 'encaje', 'destello', 'iman'), 2: ('pagina', 'tela', 'gota', 'luz'), 3: ('vidrio', 'giro', 'seco', 'iman'), 4: ('gota', 'giro', 'encaje', 'tela'),
                5: ('puerta_aire', 'pagina', 'humo', 'encaje'), 6: ('tela', 'pagina', 'gota', 'seco'), 7: ('obturador', 'proyector', 'rebobina', 'seco'),
                8: ('hoja_caliente', 'luz', 'humo', 'tela'), 9: ('humo', 'proyector', 'luz', 'puerta_aire')}
# qué suena en cada tipo de plano: (rol, el campo del plano que lo marca). «foley:x» = lo que hace ese objeto
PLANOS = {'gancho': (('detras', 'ini'), ('foley:bombilla', 'clave')), 'nombre': (('detras', 'nombre'),), 'brote': (('foley:brote', 'brota'), ('arco', 'arco')), 'vertigo': (('detras', 'clave'),),
          'estudio': (('plano', 'clave'),), 'puente': (('plano', 'vuelo'), ('foley:puente', 'tramos'), ('revela', 'remate')), 'balanza': (('foley:balanza', 'clave'),), 'red': (('arco', 'clave'),),
          'impacto': (('acento', 'clave'),), 'muro': (('foley:album', 'clave'),), 'cierre': (('cierre', 'ini'),)}
# los de los pilotos (27_PLANOS), donde un estilo tiene los suyos; el Estilo 1, los de montaje_pro.SONIDO (la paleta que se aprobó)
PROPIOS = {
    6: {'gancho': (('plano:E6 pluma de los titulares', 'clave'),), 'nombre': (('plano:E6 la foto se posa', 'nombre'),), 'brote': (('plano:E6 la hoja cae', 'brota'),), 'estudio': (('plano:E6 tiras que se deslizan', 'clave'),),
        'puente': (('plano:E6 el compas dibuja', 'vuelo'), ('plano:E6 los tirantes se tensan', 'tramos'), ('revela', 'remate')), 'balanza': (('plano:E6 se nivela', 'clave'),), 'red': (('plano:E6 la foto se abre', 'clave'),),
        'muro': (('plano:E6 tipos de marfil', 'clave'),)},
    7: {'gancho': (('acento', 'ini'), ('plano:E7 conocimiento choca', 'clave')), 'nombre': (('plano:E7 el nombre se congela', 'nombre'),), 'brote': (('plano:E7 engranaje', 'brota'),),
        'estudio': (('plano:E7 el cartel se despega', 'clave'),), 'puente': (('plano:E7 subida al puente', 'vuelo'), ('plano:E7 tablero encaja', 'tramos'), ('plano:E7 acorde del puente', 'remate')),
        'impacto': (('plano:E7 corte a negro', 'clave'),), 'muro': (('plano:E7 teclado', 'clave'),), 'cierre': (('plano:E7 cierre', 'ini'),)},
    8: {'gancho': (('plano:E8 bombilla prende', 'clave'),), 'brote': (('plano:E8 los engranajes andan', 'brota'), ('plano:E8 polvo de oro', 'arco')), 'estudio': (('plano:E8 compas traza', 'clave'),),
        'puente': (('plano:E8 arco del puente', 'vuelo'), ('plano:E8 luces en cadena', 'tramos'), ('revela', 'remate')), 'balanza': (('plano:E8 nivel sobre la mesa', 'clave'),),
        'red': (('plano:E8 polvo de oro', 'clave'),), 'muro': (('plano:E8 fichas', 'clave'),), 'cierre': (('plano:E8 se apaga', 'ini'),)},
    9: {'gancho': (('plano:E9 nicho asienta', 'ini'), ('plano:E9 letras del libro', 'clave')), 'nombre': (('plano:E9 cartela de porcelana', 'nombre'),), 'brote': (('plano:E9 brota la planta', 'brota'),),
        'estudio': (('plano:E9 vasija', 'clave'),), 'puente': (('plano:E9 torno', 'vuelo'), ('plano:E9 tramo del puente 1', 'tramos'), ('revela', 'remate')), 'balanza': (('plano:E9 la balanza se nivela', 'clave'),),
        'red': (('plano:E9 ondas', 'clave'),), 'muro': (('plano:E9 tomos que se ordenan', 'clave'),)}}
OTRO_PLANO = {'concepto': 'plano', 'estudio': 'plano', 'real': 'detras'}           # un tipo que no conozco: por su capa
AMBIENTE = ((r'\b(bosqu|natur|arbol|plant|ambiental|ecolog|forest|tree|jardin|selva)', 'bosque'), (r'\b(mar|playa|ocean|costa|beach|sea|isla|vacacion)', 'mar'),
            (r'\b(rio|agua|water|river|lago)\b', 'rio'), (r'\b(lluvi|rain|torment|chuva)', 'lluvia'), (r'\b(restaurant|cena|boda|fiesta|comida|evento|wedding|dinner|party|mesa)', 'sala'),
            (r'\b(obra|constru|taller|fabric|ingenier|herramient|mecanic|workshop|factory)', 'taller'), (r'\b(auto|carro|coche|carreter|manej|viaj|road|driv)', 'carretera'),
            (r'\b(campo|granja|pueblo|farm|village|estrella)', 'campo'), (r'\b(ciudad|calle|noche|edifici|oficin|negoci|city|street|night|urban|inmobiliari)', 'ciudad'))


def _lista(rol, estilo, cat):
    """Las tomas de un rol: del estilo, de un objeto (foley:x), de una transición (tr:x) o de un ambiente (amb:x)."""
    clase, _, que = rol.partition(':')
    if clase == 'foley':
        base = f'01_SFX/23_FOLEY/FOLEY - {que} '
    elif clase == 'tr':
        base = f'01_SFX/24_TRANSICIONES/TRANSICION - {que} '
    elif clase == 'plano' and que:
        base = f'01_SFX/27_PLANOS/PLANO - {que}.'
    elif clase == 'amb':
        base = f'01_SFX/25_AMBIENTES/AMBIENTE - {que}.'
    else:
        base = f'01_SFX/21_ESTILOS/ESTILO_{estilo}/ESTILO_{estilo} - {rol} '
    return sorted(r for r in cat if r.startswith(base))


def transicion(estilo, k=0):
    """El nombre de la transición número k de un estilo (la suya, y luego las de su familia)."""
    t = TRANSICIONES.get(estilo) or TRANSICIONES[1]
    return t[k % len(t)]


def ambiente_de(que):
    """El ambiente que pide un texto o una lista de temas; '' si ninguno (mejor nada que uno que no viene a cuento)."""
    import unicodedata
    q = ' '.join(que) if isinstance(que, (list, tuple, set)) else str(que or '')
    q = ''.join(c for c in unicodedata.normalize('NFD', q.lower()) if unicodedata.category(c) != 'Mn')
    return next((a for rx, a in AMBIENTE if re.search(rx, q)), '')


def _segundos(v):
    """Los segundos de un campo del plano: un número, {'t'}, o una lista de ellos."""
    if isinstance(v, bool) or v is None:
        return []
    if isinstance(v, (int, float)):
        return [float(v)]
    if isinstance(v, dict):
        return _segundos(v.get('t'))
    return sorted(t for x in v for t in _segundos(x)) if isinstance(v, (list, tuple)) else []


def _textos(p):
    out = []
    for k, v in p.items():
        for x in v if isinstance(v, (list, tuple)) else [v]:
            if isinstance(x, dict) and x.get('texto'):
                out.append(str(x['texto']))
            elif k in ('fichas', 'lineas') and isinstance(x, str):
                out.append(x)
    return ' '.join(out)


def _hacia(sal, ent):
    """La dirección de un paso, por cómo corre la cámara: de lado, hacia dentro o hacia fuera; None = corte seco."""
    s, e = sal or {}, ent or {}
    dx = float(s.get('dx') or 0) or -float(e.get('dx') or 0)
    if abs(dx) > 400:
        return 'derecha' if dx > 0 else 'izquierda'
    z = float(s.get('z') or 1) if s else 1 / float(e.get('z') or 1)
    return None if not (s or e) else 'dentro' if z >= 1 else 'fuera'


def _del_uno(MP, tipo):
    return tuple(('plano:' + nombre, campo, max(-3.0, min(3.0, db / 2))) for nombre, campo, db in (getattr(MP, 'SONIDO', None) or {}).get(tipo) or ())


def del_montaje(plan, estilo, fps=30.0, temas=()):
    import montaje_pro as MP
    import sonido_frases as FR
    import sonido_motions as SM
    cat = SM._catalogo()
    turno, out, n_tr = FR.Turno(cat), [], 0

    def pon(t, rol, que, db=0.0, **mas):
        lista = _lista(rol, estilo, cat)
        if lista:
            clase = rol.partition(':')[0]
            out.append(dict({'t': round(max(0.0, t), 3), 'archivo': turno.elegir(lista, rol), 'rol': rol, 'db': OIDO.get({'tr': 'transicion', 'amb': 'ambiente'}.get(clase, clase), -10.0) + db, 'hacia': None, 'que': que}, **mas))

    planos = [p for p in plan.get('planos') or [] if isinstance(p, dict)]
    ambiente_hasta = -99.0
    for i, p in enumerate(planos):
        tipo = str(p.get('tipo') or '')
        capa = (MP.TIPOS.get(tipo) or {}).get('capa') or p.get('capa') or 'real'
        ini, fin = float(p.get('ini') or 0), float(p.get('fin') or 0)
        suenan = _del_uno(MP, tipo) if estilo == 1 else (PROPIOS.get(estilo) or {}).get(tipo)
        suenan = suenan or PLANOS.get(tipo) or ((OTRO_PLANO.get(capa, 'detras'), next((c for c in ('clave', 'grande', 'nombre', 'remate') if _segundos(p.get(c))), 'ini')),)
        for rol, campo, *db in suenan:
            ts = _segundos(p.get(campo))
            for k, t in enumerate(ts if '{n}' in rol else ts[:1]):      # (los tramos de un puente: cada uno su nota)
                pon(t, rol.replace('{n}', str(min(5, k + 1))), f'{tipo}: {campo}', db[0] if db else 0.0, serie='{n}' in rol)
        if i:
            hacia = _hacia(planos[i - 1].get('sal'), p.get('ent'))
            if hacia and all(ini - e['t'] >= ENTRE_TRANSICIONES for e in out if e['rol'].startswith('tr:')):       # (el corte seco no lleva nada: lo hace el golpe del plano nuevo)
                pon(ini, 'tr:' + transicion(estilo, n_tr), f'de {planos[i - 1].get("tipo")} a {tipo}', hacia=hacia)
                n_tr += 1
        if capa == 'concepto' and fin - ini >= 2.0 and ini - ambiente_hasta > 8.0:
            a = ambiente_de(_textos(p)) or ambiente_de(temas)
            if a:
                pon(ini, 'amb:' + a, f'ambiente de {tipo}', dur=round(fin - ini + .5, 3))
                ambiente_hasta = fin
    # contención: dos golpes pegados = el que más pesa (una transición cede ante el golpe del plano que trae)
    orden = {'plano:': 6, 'revela': 9, 'acento': 8, 'detras': 7, 'plano': 6, 'cierre': 6, 'foley': 5, 'arco': 4, 'tr': 3}
    peso = lambda e: orden.get(e['rol'].partition(':')[0], 1)
    quedan = []
    for e in sorted((e for e in out if not e['rol'].startswith('amb:')), key=lambda e: -peso(e)):
        if all(abs(e['t'] - x['t']) >= (.12 if e.get('serie') and x.get('serie') else SEPARA) for x in quedan):
            quedan.append(e)
    return sorted(quedan + [e for e in out if e['rol'].startswith('amb:')], key=lambda e: e['t'])


def _audios(eventos, estilo, fps, cama, dire):
    """(evento, audio, cuadro) de cada uno: su golpe en su segundo a la muestra, su dirección, su nivel frente a la voz (`cama`, sonido_oido.Cama) y sitio para ella."""
    import sonido_fino as FI
    import sonido_motions as SM
    import sonido_oido as O
    import sonido_skill as S
    cat, lib = SM._catalogo(), S.lib_incluida()
    extra = float((dire or {}).get('db') or 0.0)
    voz = cama is not None and cama.voz is not None
    for e in eventos:
        r, semilla = e['archivo'], f"{e['archivo']}|{e['t']}"
        if e['rol'].startswith('foley:'):
            x, info = SM._vestido(r, cat, lib, estilo, False, semilla, FI, O)
        else:
            x, info = S.leer_audio(lib / r), dict(cat[r])
        sync = float(info.get('punto_sync') or 0.0)
        if e.get('dur'):
            x = FI.repetir(x, float(e['dur']))
        else:
            n = x.shape[1]
            x, _db = FI.variar(x, info, semilla, FI.semitonos(info.get('raiz'), (dire or {}).get('tono')))
            sync *= x.shape[1] / max(1, n)
            x = FI.cruzar(x, sync, e.get('hacia'))
        ini = e['t'] - sync
        if ini < 0:
            x, ini = x[:, int(-ini * SR):].copy(), 0.0
            m = min(192, x.shape[1])
            x[:, :m] *= np.linspace(0, 1, m, dtype=np.float32)
        x = x * 10 ** ((O.VOZ_REF + (cama.nivel(e['t']) if voz else -4.0) + e['db'] + extra - O.sonoridad_corta(x)) / 20)
        if voz:
            x = FI.techo(FI.esquivar(x, ini, cama), ini, cama)
        x = x * min(1.0, .89 / float(np.abs(x).max() or 1))
        k = math.floor(ini * fps + 1e-6)
        yield e, np.pad(x, ((0, 0), (max(0, int(round((ini - k / fps) * SR))), 0))).astype(np.float32), int(k)


def hornear(eventos, carpeta, estilo, fps=30.0, cama=None, dire=None):
    """Los WAV de `eventos`, para colocarlos en DaVinci, Premiere o el MP4."""
    import sonido_motions as SM
    import sonido_skill as S
    carpeta, out = Path(carpeta), []
    carpeta.mkdir(parents=True, exist_ok=True)
    for e, x, k in _audios(eventos, estilo, fps, cama, dire):
        destino = carpeta / f"plano_{re.sub(r'[^a-z0-9]+', '_', e['rol'].lower())}_{hashlib.sha1(x.tobytes()).hexdigest()[:10]}.wav"
        if not destino.is_file():
            S._escribir_wav(destino, x)
        out.append({'pista': 'PRO-WHOOSH' if e['rol'].startswith('tr:') else 'PRO-TEXTURA', 'ini': k, 'archivo': SM._larga(destino), 'dur': round(x.shape[1] / SR, 3), 'db': 0.0, 'que': e['que'], 't': e['t'], 'rol': e['rol']})
    return out


def _nombre(e):
    """«Transicion luz», «Bombilla prende», «Palabra detras»: legible y sin acentos (va en el nombre del archivo)."""
    clase, _, que = e['rol'].partition(':')
    t = {'plano': 'Entra el plano', 'revela': 'Se abre sin voz', 'detras': 'Palabra detras', 'arco': 'Texto alrededor', 'acento': 'Golpe', 'cierre': 'Cierre'}.get(clase) if not que else re.sub(r'^E\d ', '', que).replace('_', ' ')
    t = re.sub(r'[^A-Za-z0-9 ]+', '', t or clase).strip()
    return ('Transicion ' + t) if clase == 'tr' else t[:1].upper() + t[1:]


def escribir_wav24(ruta, x):
    """48 kHz, estéreo, 24 bits: lo que pide un proyecto editable."""
    import wave
    y = (np.clip(np.asarray(x, np.float64), -1, 1).T * 8388607).round().astype('<i4')
    crudo = y.reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta), 'wb') as f:
        f.setnchannels(y.shape[1])
        f.setsampwidth(3)
        f.setframerate(SR)
        f.writeframes(crudo)


def entregar(eventos, raiz, estilo, dur, fps=30.0, cama=None, dire=None):
    """Cada efecto suelto, en su segundo, y el ambiente en un solo archivo → la lista `audio` de capas.json (rutas relativas a `raiz`). No pisa lo que ya haya
    con otro nombre; los archivos empiezan en un cuadro exacto, así que Premiere y DaVinci los ponen a la muestra."""
    raiz, audio, n, aire = Path(raiz), [], 0, None
    for e, x, k in _audios(eventos, estilo, fps, cama, dire):
        ini = k / fps
        if e['rol'].startswith('amb:'):
            aire = np.zeros((2, int(round(dur * SR))), np.float32) if aire is None else aire
            i = int(round(ini * SR))
            m = max(0, min(x.shape[1], aire.shape[1] - i))
            aire[:, i:i + m] += x[:, :m]
            continue
        n += 1
        nombre = f'{n:02d} {_nombre(e)}'
        x = x[:, :max(1, int(round((dur - ini) * SR)))]
        escribir_wav24(raiz / '4 Sonido' / 'Efectos' / (nombre + '.wav'), x)
        audio.append({'pista': 'A2', 'archivo': f'4 Sonido/Efectos/{nombre}.wav', 'nombre': nombre, 'ini': round(ini, 4), 'fin': round(ini + x.shape[1] / SR, 4), 'db': 0})
    if aire is not None:
        escribir_wav24(raiz / '4 Sonido' / 'Ambiente.wav', aire)
        audio.append({'pista': 'A3', 'archivo': '4 Sonido/Ambiente.wav', 'nombre': 'Ambiente', 'ini': 0.0, 'fin': round(dur, 4), 'db': 0})
    return audio
