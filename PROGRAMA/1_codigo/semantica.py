# CineCaptions · By Cinema Productions
# 1_codigo/semantica.py — v6.14: lo que se dice, unido al motion que le toca aunque no se diga la palabra («pagué todo lo que debía» → la cadena que se rompe).
"""
multilingual-e5-small (MIT, 384 números por frase, en el procesador: motor_compat.vectores → 2_recursos/motor_compat/ia_extra.py) pone cerca las frases que significan lo
mismo en ~100 idiomas. Pesa 118 MB y no viaja con el programa: se baja una vez (`asegurar`, reanudable y con huella) a ~/DaVinciSubtitles/modelos_ia. Sin ella todo sigue
como estaba: decide el diccionario de motions_tema_lexico.

    disponible()                       ¿está el modelo en este equipo?
    asegurar(avance)                   lo baja si falta (con red); True si queda listo
    vectores(textos, para)             (n, 384); para = 'query' (lo que se dice) | 'passage' (con lo que se compara): el modelo pide ese prefijo
    parecidos(frases)                  de cada frase, {objeto del catálogo: nota}; 0 = lo que se parece a cualquier cosa, 0,065 o más = habla de eso
    afinar(cands, voz, idioma, …)      los candidatos de motions_tema.momentos: los que la frase no apoya pesan menos y entran los que nadie nombró

LOS VECTORES DEL CATÁLOGO viajan hechos (2_recursos/edicion_pro/motions_vectores.npz: uno por objeto, la media de sus palabras en los seis idiomas y de lo que se ve). Los
hace `herramientas_dev/hacer_vectores_motions.py`; un objeto nuevo o cambiado que aún no esté ahí se calcula al vuelo y se guarda en la carpeta del modelo. Nada lanza.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

CARPETA = Path.home() / 'DaVinciSubtitles' / 'modelos_ia' / 'multilingual-e5-small'
BASE = 'https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/'
ARCHIVOS = (('model_qint8_avx512_vnni.onnx', 'onnx/model_qint8_avx512_vnni.onnx', 118346824, 'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88'),
            ('tokenizer.json', 'tokenizer.json', 17082730, '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'))
IDIOMAS = ('es', 'en', 'pt', 'fr', 'it', 'de')
# Medido en 90 frases de seis idiomas. En Apple Silicon el mismo modelo da un vector con 0,9987 de parecido al de Windows (la nota se mueve ±0,004): estos tres números están
# donde ninguna de esas 90 decisiones cambia con un ruido así (con 0,06 / 0,02 / 0,03 acertaba una más y cambiaban 1,7 de media)
HABLA_DE = 0.065                     # con esta nota la frase habla de ese objeto aunque no lo nombre
NO_HABLA = 0.01                      # lo que el diccionario encontró, con menos que esto, casi siempre es otra cosa…
NO_HABLA_COMUN = 0.035               # …y si fue por una palabra corriente («familia», «semana»), con menos que esto
PESO_NUEVO = 4.0
# frases que no hablan de nada del catálogo: lo que cada objeto se parece a ellas es su cero
NEUTRAS = ('Bueno, eso es todo por hoy', 'No sé qué decirte', 'Entonces pasó lo que tenía que pasar', 'I think that is fine', 'You know what I mean', 'Let me explain it to you',
           'Eu acho que sim', 'Vamos ver isso depois', 'Je pense que oui', 'On verra bien', 'Penso di sì', 'Va bene così', 'Ich glaube schon', 'Das sehen wir später',
           'Hola, ¿cómo estás?', 'Es muy importante que lo entiendas')
_CATALOGO = {}


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Parecido entre frases · {que}')
    except Exception:
        pass


def disponible():
    try:
        return all((CARPETA / n).is_file() and (CARPETA / n).stat().st_size == tam for n, _r, tam, _h in ARCHIVOS)
    except OSError:
        return False


def asegurar(avance=None, cancelar=None):
    """Baja el modelo si falta (reanudable, con SHA-256). En un hilo: tarda lo que tarde la red."""
    if disponible():
        return True
    try:
        import descargas
        total, hecho = float(sum(a[2] for a in ARCHIVOS)), 0
        for nombre, ruta, tam, sha in ARCHIVOS:
            descargas.descargar(BASE + ruta, CARPETA / nombre, sha256=sha, tam=tam, cancelar=cancelar,
                                progreso=(lambda f, h=hecho, t=tam: avance((h + f * t) / total)) if avance else None)
            hecho += tam
        return disponible()
    except InterruptedError:
        return False
    except Exception:
        _registrar('descargar el modelo')
        return False


def vectores(textos, para='query'):
    import motor_compat
    return motor_compat.vectores([f'{para}: {t}' for t in textos], CARPETA / ARCHIVOS[0][0])


# ------------------------------------------------------------------------------------------------------------------------------ el catálogo
def _textos(nombre, ficha):
    palabras = [', '.join(x.replace('*', '').replace('_', ' ') for x in ficha['dice'].get(l, ())[:8]) for l in IDIOMAS]
    return [p or ficha['que'] for p in palabras] + [ficha['que']]


def _huella(textos):
    return hashlib.sha1('|'.join(textos).encode('utf-8')).hexdigest()[:12]


def calcular(objetos):
    """{nombre: (huella, vector de 384, su cero)} de esas fichas."""
    nombres = list(objetos)
    grupos = [_textos(n, objetos[n]) for n in nombres]
    n = len(IDIOMAS) + 1
    v = vectores([t for g in grupos for t in g], 'passage').reshape(len(nombres), n, -1)
    v = v[:, :-1].mean(axis=1) + 0.5 * v[:, -1]
    cero = (vectores(NEUTRAS) @ v.T).mean(axis=0)
    return {k: (_huella(g), v[i].astype(np.float16), float(cero[i])) for i, (k, g) in enumerate(zip(nombres, grupos))}


def _leer(ruta):
    with np.load(ruta, allow_pickle=False) as z:
        return {str(n): (str(h), v, float(c)) for n, h, v, c in zip(z['nombres'], z['huellas'], z['vectores'], z['ceros'])}


def guardar(ruta, datos):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.stem + '.parcial.npz')
    np.savez_compressed(temporal, nombres=np.array(list(datos)), huellas=np.array([d[0] for d in datos.values()]),
                        vectores=np.stack([d[1] for d in datos.values()]).astype(np.float16), ceros=np.array([d[2] for d in datos.values()], np.float32))
    temporal.replace(ruta)


def catalogo():
    """(nombres, vectores (n, 384), ceros) de TODOS los objetos de hoy."""
    if 'todo' in _CATALOGO:
        return _CATALOGO['todo']
    import motions_tema_lexico as LX
    hechos = {}
    propia = CARPETA / 'motions_vectores.npz'
    try:
        from sfx_rules import base_recursos
        rutas = (Path(base_recursos()) / 'edicion_pro' / 'motions_vectores.npz', propia)
    except Exception:
        rutas = (propia,)
    mios = {}
    for r in rutas:
        try:
            if r.is_file():
                d = _leer(r)
                hechos.update(d)
                mios = d if r is propia else mios
        except Exception:
            _registrar('leer los vectores del catálogo')
    sirven = {n: hechos[n] for n, f in LX.OBJETOS.items() if n in hechos and hechos[n][0] == _huella(_textos(n, f))}
    faltan = {n: f for n, f in LX.OBJETOS.items() if n not in sirven}
    if faltan:
        nuevos = calcular(faltan)
        sirven.update(nuevos)
        try:
            guardar(propia, {**{n: d for n, d in mios.items() if n in LX.OBJETOS}, **nuevos})
        except OSError:
            pass
    nombres = [n for n in LX.OBJETOS if n in sirven]
    r = _CATALOGO['todo'] = (nombres, np.stack([sirven[n][1] for n in nombres]).astype(np.float32), np.array([sirven[n][2] for n in nombres], np.float32))
    return r


def notas(frases):
    """(nombres, (frases, objetos)): cuánto habla cada frase de cada objeto (0 = lo de siempre)."""
    nombres, v, cero = catalogo()
    s = vectores(frases) @ v.T - cero
    return nombres, s - np.median(s, axis=1, keepdims=True)


def parecidos(frases):
    try:
        if not frases or not disponible():
            return [{} for _f in frases]
        nombres, s = notas(frases)
        return [dict(zip(nombres, (round(float(x), 4) for x in fila))) for fila in s]
    except Exception:
        _registrar('comparar')
        return [{} for _f in frases]


# ------------------------------------------------------------------------------------------------------------------------- los motions del tema
def elegir(notas_, dichos=(), vetados=(), hecha=False):
    """Lo que manda en una frase: ({objetos del diccionario que la frase apoya}, objeto que nadie nombró | '', su nota). El diccionario manda: nunca se cambia uno suyo por
    otro (probado: se perdían tantos buenos como malos). dichos: [(objeto, ¿por una palabra corriente?)] · vetados: nombrados, pero negados o de otro sentido · hecha: es un dicho."""
    quedan = {o for o, comun in dichos if notas_.get(o, 0.0) >= (NO_HABLA_COMUN if comun else NO_HABLA)}
    libres = {n: v for n, v in notas_.items() if n not in vetados}
    if quedan or hecha or not libres:
        return quedan, '', 0.0
    mejor = max(libres, key=libres.get)
    nota = libres[mejor]
    if nota < HABLA_DE or any(notas_.get(v, 0.0) >= nota - 0.01 for v in vetados):       # (lo que más pega es justo lo que se niega: «no necesitas un auto»)
        return quedan, '', nota
    return quedan, mejor, nota


def afinar(cands, voz, idioma='es'):
    """Los candidatos de motions_tema.momentos (con las mismas claves) después de leer la FRASE entera: fuera los que la frase no apoya (con cifra, solo pesan menos) y
    dentro los objetos de los que se habla sin nombrarlos, en la palabra que más se les parece. Sin modelo o ante un fallo, los mismos."""
    if not voz or not disponible():
        return cands
    try:
        import motions_tema as M
        frases = M._frases(voz)
        todas = parecidos([' '.join(str(voz[i].get('word') or '') for i in f) for f in frases])
        if not todas or not todas[0]:
            return cands
        pl, lengua = [M.plegar(M._w(p)) for p in voz], M._lengua(idioma)
        hechas, fuera, nuevos = M._hechas(pl), [], []
        for f, notas_ in zip(frases, todas):
            suyos = [m for m in cands if m['i'] in f]
            dichos = [(m['objeto'], m.get('comun')) for m in suyos]
            vetados = {o for i in f for o, _e, _k in M.buscar(pl, i, lengua)} - {o for o, _c in dichos}      # (lo nombra, pero el diccionario ya vio que es otra cosa, un dicho o un «no»)
            quedan, nuevo, nota = elegir(notas_, dichos, vetados, bool(hechas & set(f)))
            for m in suyos:
                if m['objeto'] in quedan:
                    m['peso'] += min(1.0, max(0.0, (notas_.get(m['objeto'], 0.0) - 0.03) / 0.04))      # (poco a poco: sin un escalón que dependa del procesador)
                elif m.get('cifra') or m.get('n'):
                    m['peso'] -= 2.0
                else:
                    fuera.append(id(m))
            libres = [i for i in f if i not in hechas and len(pl[i]) > 3 and not M._negada(voz, pl, i)]
            if nuevo and libres and ('anti' not in M.OBJETOS[nuevo]['marcas'] or {pl[i] for i in f} & M.LX.QUITA):
                nuevos.append((nuevo, nota, libres))
        if nuevos:
            nombres, v, _cero = catalogo()
            palabras = vectores([pl[i] for _o, _n, ls in nuevos for i in ls])
            k = 0
            for o, nota, ls in nuevos:
                pega = palabras[k:k + len(ls)] @ v[nombres.index(o)]
                k += len(ls)
                i = ls[int(pega.argmax())]
                cands.append({'objeto': o, 'i': i, 'i0': i, 't': float(voz[i]['start']), 'dicho': M._w(voz[i]), 'entrada': pl[i], 'comun': False, 'negada': False,
                              'tema': M.OBJETOS[o]['temas'][0], 'peso': PESO_NUEVO + min(1.5, (nota - HABLA_DE) * 60.0), 'k': 1.0, 'sentido': True, 'forma': ''})
        return sorted((m for m in cands if id(m) not in set(fuera)), key=lambda m: m['t'])
    except Exception:
        _registrar('afinar los motions')
        return cands
