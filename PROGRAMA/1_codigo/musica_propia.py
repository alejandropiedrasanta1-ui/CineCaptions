# -*- coding: utf-8 -*-
# 1_codigo/musica_propia.py — La música de «Todo por ti»: se compone y se toca con código para CADA video, en el carácter de su estilo. No hay grabaciones de
# nadie ni nada hecho por una IA: no hay que citarla ni pagarla. Va en su propia pista (se apaga con un clic) y siempre por debajo de la voz.
#   preparar(ctx, filas, cama, carpeta)   (lo mismo que devuelve sonido_musica.preparar + 'propia' y 'tono', o None si este video no lleva; el hilo que la graba)
#   componer(...)                         las notas: pulso (los cortes y la palabra del gancho caen en el tiempo), forma, acordes y final
#   tocar(...)                            las notas → WAV por trozos (un video largo no llena la memoria), ya mezclado con la voz medida (sonido_oido.Cama)
# Los instrumentos están en musica_instrumentos y lo que toca cada estilo en musica_partituras. La misma edición da siempre la misma música.
import hashlib
import math
import os
import threading
from pathlib import Path

import numpy as np

import musica_instrumentos as I
import musica_partituras as P

SR = I.SR
VERSION = 1
ORIGEN = 'Música propia'
ESTILO = {'Kinetic': 1, 'Referencia': 2, 'VIRAL': 3, **{f'Tema{k}': k for k in range(4, 10)}}       # pack → partitura
MINIMO_S, LARGO_S, APERTURA_S = 6.0, 600.0, 90.0    # más corto no da tiempo a nada · más largo: solo acompaña el arranque
BAJO, HUECO, CERCA = 15.0, 8.5, 12.0                # dB por debajo de la voz: mientras habla, en los huecos y lo más que se le acerca un golpe
SIN_VOZ = -20.0                                     # LUFS cuando nadie habla en todo el video
RESTO = {1: 0.04, 2: 0.30, 3: 0.03, 4: 0.02, 5: 0.12, 6: 0.30, 7: 0.06, 8: 0.22, 9: 0.30}           # lo que queda sonando en el silencio de antes del golpe
TONOS = {4: (-1, 0, 1, 2)}                          # semitonos que puede moverse cada estilo (los demás, dos arriba o abajo)
FRASES = ((2, 2, 3, 3), (3, 3, 3, 2), (1, 2, 2, 3), (3, 4, 3, 3), (2, 3, 3, 4))
RESPIRO = (1, 1, 1, 2)                              # cada ~50 s la música afloja para que la vuelta se note
PEDAL = {'fieltro': 0.30, 'cuerda': 0.22, 'arpa': 0.25}     # lo que tarda en callar una nota larga cuando cambia el acorde (s)
LARGAS = ('colchon', 'cuerdas', 'laton', 'fondo', 'solo')   # estas se funden solas con el acorde siguiente, menos con el último: ahí callan para que cierre limpio
BLOQUE = 0.05                                       # s: los de la Cama
CACHE_MB = 140
YA_SUENA = 0.40                                     # desde aquí el video ya trae música (medido: voz sola o con ruido, hasta 0,35; con música debajo, de 0,41 en adelante)


# ------------------------------------------------------------------------------------------------ ¿lleva música?
def direccion(ctx, prefs=None):
    """Lo que decidió «Todo por ti» si a este video le toca música propia; si no, None (nadie la pidió, calla a propósito o el video ya trae la suya)."""
    d = (ctx or {}).get('_direccion')
    if not isinstance(d, dict) or not d.get('estilo') or d.get('callado') or d.get('musica') is True:
        return None
    import director_sonido_musica as MU
    import sonido_musica as M
    return d if M.activa(prefs) and not MU.de_go(ctx.get('plan_efectos')) else None


def trae_musica(ctx, d, con_voz):
    """¿El video ya suena con música? En la duda, sí: dos músicas a la vez es peor que ninguna."""
    if not con_voz and d.get('musica') is False:    # (sin nadie que hable, un motor o el aire parecen música para esta medida: ahí manda lo que oyó «Todo por ti»)
        return False
    import director_sonido_musica as MU
    import director_sonido_voz as V
    recorte = ctx.get('recorte') or {}
    segs = [tuple(x) for x in recorte.get('segmentos') or []] or None
    try:
        diag, medidas, _g = V.analizar(ctx.get('video'), segs, ctx.get('palabras') or [])
    except IndexError:                              # (un video sin pista de sonido)
        return False
    return MU.en_la_fuente(diag, medidas)['confianza'] >= YA_SUENA


def _num(d, k, si_no=0.5):
    try:
        return float(d.get(k))
    except (TypeError, ValueError):
        return si_no


def tope(d):
    """Hasta dónde sube: 4 todo · 3 sin llegar a lo más fuerte · 2 solo acompaña."""
    if d.get('sonido') == 'suave' or _num(d, 'seriedad') >= 0.75:
        return 2
    return 4 if _num(d, 'energia') >= 0.55 and _num(d, 'seriedad') < 0.6 else 3


# ------------------------------------------------------------------------------------------------ componer
def pulso(n, clave, marcas):
    """(compás en segundos, segundo del compás 0): el pulso del estilo movido hasta un 6 %, el que más cortes y golpes deja en un tiempo.
    La palabra del gancho siempre cae en el primer tiempo de un compás."""
    base, mejor = P.ESTILOS[n]['bpm'], None
    for k in range(-24, 25):
        L = 240.0 / (base * (1 + k * 0.0025))
        t0 = clave - math.ceil(clave / L - 1e-9) * L if clave else 0.0
        s = q = 0.0
        for t, p in [(0.0, 0.8), *marcas]:
            x = (t - t0) / (L / 4)
            en, medio = abs(x - round(x)) * L / 4, abs(2 * x - round(2 * x)) * L / 8
            s, q = s + p * max(math.exp(-(en / 0.045) ** 2), 0.5 * math.exp(-(medio / 0.04) ** 2)), q + p
        nota = s / q - 0.3 * abs(k) / 24
        if mejor is None or nota > mejor[0]:
            mejor = (nota, L, t0)
    return mejor[1], mejor[2]


def final_en(n, dur, L, t0):
    """El tiempo donde cae el último acorde: a unos 2,5 s del final y, si se puede, en el primero de un compás."""
    meta = 2.9 if n in (2, 6, 9) else 2.3
    ks = range(int((dur - 3.9 - t0) / (L / 4)), int((dur - t0) / (L / 4)) + 1)
    ks = [k for k in ks if 1.2 <= dur - (t0 + k * L / 4) <= 3.8] or [round((dur - 2.0 - t0) / (L / 4))]
    k = min(ks, key=lambda k: abs(dur - (t0 + k * L / 4) - meta) + (0, 1.3, 0.55, 1.3)[k % 4])
    return t0 + k * L / 4


def forma(n, L, t0, tf, clave, techo, semilla, silencios=()):
    """Los compases hasta el final: [(segundo, fuerza, letra de la vuelta, compás dentro de su frase)]. Crece hasta el gancho, estalla ahí y luego va por frases."""
    r = I.azar(semilla, 'forma')
    letras = ('ABAC', 'ABCB', 'ACAB')[int(r.integers(3))]
    orden, cada = r.permutation(len(FRASES)), max(2, round(50 / (4 * L)))
    k0 = round((clave - t0) / L) if clave else None
    total, out = max(1, math.ceil((tf - t0) / L - 1e-6)), []
    for i in range(total):
        t = t0 + i * L
        if k0 is not None and i < k0:
            v = max(1, min(techo - 1, 3) - (k0 - 1 - i))
            v = min(v, 2) if i == 0 else v
        elif k0 is not None and i <= k0 + 3:
            v = techo if i == k0 else max(2, techo - 1)
        elif k0 is None and i < 2:
            v = 1 + i
        else:
            q, fr = divmod(i - (2 if k0 is None else k0 + 4), 4)
            v = max(1, min(techo, (RESPIRO if q % cada == cada - 1 else FRASES[orden[q % len(orden)]])[fr]))
        if i == total - 1 and total > 2:
            v = max(v, min(3, techo - 1), 2)
        fin = min(t + L, tf)
        if i == 0 and fin < 0.4 * L:
            v = 1
        if sum(max(0.0, min(fin, b) - max(t, a)) for a, b in silencios) > 0.35 * L:
            v = 0
        q, fr = divmod(i - (k0 or 0), 4)
        out.append((t, v, 'A' if q < 0 else letras[q % 4], fr))
    return out


def huecos(palabras, fin, minimo=1.1):
    """Los tramos donde nadie habla."""
    out, t = [], 0.0
    for a, b in palabras:
        if a - t >= minimo:
            out.append((t, a))
        t = max(t, b)
    return out + ([(t, fin)] if fin - t >= minimo else [])


class Pieza:
    """La música de un video, en notas."""
    __slots__ = ('n', 'dur', 'L', 't0', 'tf', 'tr', 'notas', 'bombos', 'puertas', 'compases', 'cantos', 'clave')

    @property
    def bpm(self):
        return 240.0 / self.L

    @property
    def tono(self):
        E = P.ESTILOS[self.n]
        return (E['raiz'] + self.tr) % 12, E['modo']


def _sube(acorde, tr):
    return acorde[0] + tr, tuple(m + tr for m in acorde[1])


def componer(n, dur, clave=None, palabras=(), marcas=(), silencios=(), techo=3, semilla=''):
    """Las notas de toda la pieza. `palabras` = [(ini, fin)] en orden; `marcas` = [(segundo, peso)] de los cortes y los golpes."""
    E, z = P.ESTILOS[n], Pieza()
    pasos = E.get('pasos', 16)
    if clave and not 1.2 <= clave <= dur - 4.0:
        clave = None
    z.n, z.dur, z.clave = n, dur, clave
    z.L, z.t0 = L, t0 = pulso(n, clave, marcas)
    z.tf = tf = final_en(n, dur, L, t0)
    z.tr = tr = int(I.azar(semilla, 'tono').choice(TONOS.get(n, (-2, -1, 0, 1, 2))))
    z.compases = compases = forma(n, L, t0, tf, clave, techo, semilla, silencios)
    ult = len(compases) - 1
    acordes = [_sube(E['dom'] if i == ult else E[letra][fr], tr) for i, (_t, _v, letra, fr) in enumerate(compases)]
    h, paso = P.Hoja(tf), L / pasos

    def acorde_en(t):
        return acordes[min(ult, max(0, int((t - t0) / L + 1e-6)))]

    for i, (t, v, _letra, fr) in enumerate(compases):
        P.compas(h, n, P.Compas(i, t, L, pasos, E.get('swing', 0.0), acordes[i], v, fr, semilla, i == 0, min(t + L, tf)))
    callan = [(a, b, 0.10) for a, b in silencios if b - a > 0.3]
    corte = None
    if clave:                                                       # el aire de antes, un silencio corto y todo a la vez
        corte = clave - min(0.42, max(0.22, 2 * paso))
        P.subida(h, n, corte, corte, acorde_en(corte - 0.01), paso)
        P.golpe(h, n, clave, acorde_en(clave + 0.01))
        callan.append((corte, clave - 0.004, RESTO[n]))
    z.puertas = sorted(callan)

    # lo que canta cuando nadie habla
    corchea = L / 8 if pasos == 16 else L / 12

    def rejilla(t):
        return t0 + math.ceil((t - t0) / corchea - 0.15) * corchea, corchea

    libres = huecos(palabras, tf) if palabras else [(t, t + 2 * L) for i, (t, v, _l, fr) in enumerate(compases) if fr == 0 and v >= 2 and i % 8 < 4]
    z.cantos, ultimo = 0, -9.0
    for a, b in libres:
        if corte and a < clave < b + 0.5:
            a, b = (a, corte - 0.1) if clave - a > b - clave else (clave + L / 2, b)
        b = min(b, tf - 0.15)
        fuerza = compases[min(ult, max(0, int((a + 0.2 - t0) / L)))][1]
        if b - a < 1.1 or a - ultimo < 3.5 or fuerza < 1 or any(x < b and y > a for x, y, _r in callan):
            continue
        z.cantos += bool(P.canto(h, n, max(0.0, a + 0.1), b, rejilla, acorde_en, tr, semilla))
        ultimo = b
    h.fin = dur
    P.final(h, n, tf, dur - tf, _sube(E['fin'], tr))
    if E.get('eco'):                                                # los rebotes: la misma nota, más floja y del otro lado
        pasos_eco, vuelve, _hi = E['eco']
        for t, g, f, p, que in [x for x in h.notas if x[1] in ('punta', 'canto') and x[4][0] == 'punteo']:
            for k in (1, 2, 3):
                if t + k * pasos_eco * paso < tf + 0.4 and f * vuelve ** k > 0.02:
                    h.notas.append((t + k * pasos_eco * paso, 'eco', f * vuelve ** k, -p if k % 2 else p, que))
    z.notas, z.bombos = sorted(h.notas, key=lambda x: x[0]), sorted(h.bombos)
    return z


# ------------------------------------------------------------------------------------------------ tocar
class Banda:
    """Toca cada nota una sola vez y la guarda mientras quepa."""

    def __init__(self):
        self.d, self.peso = {}, 0

    def nota(self, que):
        x = self.d.get(que)
        if x is None:
            x = getattr(I, que[0])(*que[1], **dict(que[2]))
            self.peso += x.nbytes
            while self.peso > CACHE_MB * 1e6 and self.d:
                self.peso -= self.d.pop(next(iter(self.d))).nbytes
            self.d[que] = x
        return x

    def energia(self, que):
        """Lo que se oye de una nota: su energía con el peso K, sumados los dos lados."""
        import sonido_oido as O
        x = self.nota(que)
        n = I.largo_fft(x.shape[1] + 512)
        y = O.filtrar_k(np.pad(x, ((0, 0), (0, n - x.shape[1]))))
        return float((y.astype(np.float64) ** 2).sum()) * (2 if x.shape[0] == 1 else 1)


def equilibrio(z, banda, semilla=''):
    """La ganancia de cada grupo de instrumentos para que suene a lo que dice su estilo (LUFS). Se mide con unos compases de muestra, nota a nota:
    no hace falta tocarlos, porque las energías de notas distintas se suman."""
    E, n, L = P.ESTILOS[z.n], z.n, z.L
    pasos = E.get('pasos', 16)

    def muestra(v, cuantos):
        h = P.Hoja()
        for i in range(cuantos):
            P.compas(h, n, P.Compas(i, i * L, L, pasos, E.get('swing', 0.0), _sube(E['A'][i], z.tr), v, i, semilla))
        return h, cuantos * L
    golpe, sube, canto = P.Hoja(), P.Hoja(), P.Hoja()
    a = _sube(E['A'][0], z.tr)
    P.golpe(golpe, n, 0.0, a)
    P.subida(sube, n, 2.0, 2.0, a, L / pasos)
    corchea = L / 8 if pasos == 16 else L / 12
    P.canto(canto, n, 0.0, 9 * corchea, lambda t: (0.0, corchea), lambda t: a, z.tr, 'muestra')
    out = {}
    for (h, seg), solo in ((muestra(3, 4), None), (muestra(4, 2), None), (muestra(1, 2), None), ((golpe, 1.2), 'golpe'), ((sube, 1.4), 'aire'), ((canto, 9 * corchea), 'canto')):
        suma = {}
        for _t, g, f, _p, que in h.notas:
            if g not in out and (solo is None or g == solo):
                suma[g] = suma.get(g, 0.0) + f * f * banda.energia(que)
        for g, e in suma.items():
            if g in E['lufs'] and e > 0:
                out[g] = 10 ** ((E['lufs'][g] + 0.691) / 20) / math.sqrt(e / (seg * SR))
    out['eco'] = out.get('punta', 0.0)
    return out


def _corta(z):
    """Cuándo calla cada nota larga: al cambiar el acorde (como quien levanta el pedal). El último acorde se deja."""
    def f(t, que):
        r = PEDAL.get(que[0])
        if t >= z.tf - 0.02 or r is None and que[0] not in LARGAS:
            return None
        if r is None:
            return z.tf, 0.28
        return min(z.tf, z.t0 + (math.floor((t - z.t0) / z.L + 0.02) + 1) * z.L), r
    return f


def _suma(buf, x, i, f, p, corta, ini):
    """Pone la nota `x`, que empieza en la muestra i, en el trozo que empieza en `ini`."""
    largo = x.shape[1]
    if corta:
        largo = min(largo, max(1, int((corta[0] + corta[1]) * SR) - i))
    a, b = max(i, ini), min(i + largo, ini + buf.shape[1])
    if b <= a:
        return
    ang = (min(1.0, max(-1.0, p)) + 1.0) * math.pi / 4
    izq, der = f * math.cos(ang) * 1.4142, f * math.sin(ang) * 1.4142
    y, z = x[0, a - i:b - i], x[-1, a - i:b - i]
    if corta and b > int(corta[0] * SR):
        w = 1 - np.clip((np.arange(a, b, dtype=np.float32) - corta[0] * SR) / (corta[1] * SR), 0, 1)
        w = w * w * (3 - 2 * w)
        y, z = y * w, z * w
    buf[0, a - ini:b - ini] += y * np.float32(izq)
    buf[1, a - ini:b - ini] += z * np.float32(der)


def _curva_en(t, puntos):
    """El producto de las puertas (silencios) en los instantes t."""
    g = np.ones(t.size, np.float32)
    for a, b, resto in puntos:
        if b > t[0] - 0.5 and a < t[-1] + 0.5:
            baja = 0.05 if b - a < 0.5 else 0.25
            g *= np.interp(t, (a, a + baja, b - 0.004, b + 0.004), (1, resto, resto, 1)).astype(np.float32)
    return g


def _filtros(F, n):
    """(la sala, el paso banda del conjunto, lo mismo con menos presencia mientras hablan) en frecuencia."""
    f = np.fft.rfftfreq(F, 1 / SR)
    seg, brillo, pre, cuanto = P.ESTILOS[n]['sala']
    ir = I.sala(seg, brillo, pre, n)
    banda = (1 / np.sqrt(1 + (34 / np.maximum(f, 1)) ** 4) / np.sqrt(1 + (f / 15500) ** 8)).astype(np.float32)
    voz = (10 ** (-4.5 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 2000) * 0.75 * 1.7) ** 2) / 20)).astype(np.float32)
    return np.fft.rfft(ir, F) * cuanto, ir.shape[1], banda, voz


def _pase_de_notas(z, gan, banda, habla, f, seg=12.0):
    """Toca la pieza por trozos y la deja en `f` (16 bits, sin mezclar aún con la voz). Devuelve su sonoridad cada 50 ms."""
    import sonido_oido as O
    E, N = P.ESTILOS[z.n], int(round(z.dur * SR))
    B, M = int(seg * SR), int(0.2 * SR)
    largo, R = B + 2 * M, int((E['sala'][0] * 1.15 + E['sala'][2]) * SR)
    F = I.largo_fft(R + largo)
    sala, R, paso_banda, sin_presencia = _filtros(F, z.n)
    hist, em, corta = np.zeros((2, R), np.float32), [], _corta(z)
    bomba, bombos = E.get('bomba'), np.array(z.bombos or [(-99, 0)], np.float64)
    centros = (np.arange(habla.size) + 0.5) * BLOQUE
    suave = np.convolve(np.pad(habla.astype(np.float32), 3, mode='edge'), np.hanning(9)[1:-1] / np.hanning(9).sum(), 'valid')
    vivas, j = [], 0
    for a in range(0, N, B):
        ini = a - M
        while j < len(z.notas) and z.notas[j][0] * SR < ini + largo:
            t, g, fu, p, que = z.notas[j]
            vivas.append((int(round(t * SR)), g, fu, p, banda.nota(que), corta(t, que)))
            j += 1
        grupos = {}
        for i, g, fu, p, x, c in vivas:
            if g in gan:
                if g not in grupos:
                    grupos[g] = np.zeros((2, largo), np.float32)
                _suma(grupos[g], x, i, fu * gan[g], p, c, ini)
        vivas = [v for v in vivas if v[0] + v[4].shape[1] > ini + B]
        t = (np.arange(largo) + ini) / SR
        if bomba:                                                   # el bombo aparta al resto y lo deja volver
            q = np.zeros(largo, np.float32)
            for tb, g in bombos[(bombos[:, 0] > t[0] - 1.0) & (bombos[:, 0] < t[-1])]:
                k = max(0, int(tb * SR) - ini)
                q[k:] = np.maximum(q[k:], g * np.exp(-(t[k:] - tb) / 0.13))
            q = 1 - bomba[0] * q
        seco, envio = np.zeros((2, largo), np.float32), np.zeros((2, largo), np.float32)
        for g, x in grupos.items():
            if g == 'eco':
                x = I.filtro(x, 250, E['eco'][2])
            if bomba and g in bomba:
                x *= q
            seco += x
            envio += x * E['envio'].get(g, E['envio'].get('punta', 0) if g == 'eco' else 0.0)
        S = np.concatenate((hist, envio), axis=1)
        X = (np.fft.rfft(np.pad(seco, ((0, 0), (R, 0))), F) + np.fft.rfft(S, F) * sala) * paso_banda
        hist = S[:, B:B + R].copy()
        y, menos = (np.fft.irfft(W, F)[:, R + M:R + M + B].astype(np.float32) for W in (X, X * sin_presencia))
        t = t[M:M + B]
        hs = np.interp(t, centros, suave).astype(np.float32)
        y = np.tanh((y * (1 - hs) + menos * hs) * E['satura']) / E['satura'] * _curva_en(t, z.puertas)
        em.append(O.lufs_bloques(y))
        (np.clip(y[:, :N - a], -0.99, 0.99) * 32767).round().astype('<i2').T.tofile(f)
    return np.concatenate(em)[:math.ceil(N / (BLOQUE * SR))]


# ------------------------------------------------------------------------------------------------ mezclar con la voz
def hablando(palabras, k):
    """Qué bloques de 50 ms llevan voz (una pausa de menos de 0,45 s sigue siendo «hablando»)."""
    h, ant = np.zeros(k, bool), None
    for a, b in palabras:
        a = ant if ant is not None and a - ant < 0.45 else a - 0.05
        h[max(0, int(a / BLOQUE)):max(0, math.ceil((b + 0.05) / BLOQUE))] = True
        ant = b
    return h


def _media(p, s):
    """Media móvil de ±s segundos (en bloques de 50 ms)."""
    w = int(s / BLOQUE)
    c = np.concatenate(([0.0], np.cumsum(p, dtype=np.float64)))
    i = np.arange(p.size)
    a, b = np.maximum(0, i - w), np.minimum(p.size, i + w + 1)
    return (c[b] - c[a]) / (b - a)


def _rampas(g, sube=0.5, baja=0.25):
    """La ganancia (dB) baja ANTES de que hablen y vuelve despacio."""
    y, s, d = g.astype(np.float64).copy(), 8 * BLOQUE / sube, 8 * BLOQUE / baja
    for i in range(1, y.size):
        y[i] = min(y[i], y[i - 1] + s)
    for i in range(y.size - 2, -1, -1):
        y[i] = min(y[i], y[i + 1] + d)
    return np.convolve(np.pad(y, 2, mode='edge'), np.array([1, 2, 3, 2, 1]) / 9, 'valid')


def ganancia(em, habla, cama, tf, menos=0.0):
    """dB que se aplican a la música cada 50 ms: sigue a la voz de este video y se le queda debajo. (curva, resumen)"""
    import sonido_oido as O
    k = em.size
    p = 10 ** (em.astype(np.float64) / 10)
    e3 = 10 * np.log10(_media(p, 1.5) + 1e-9)
    e3[min(k - 1, int(tf / BLOQUE)):] = e3[min(k - 1, int(tf / BLOQUE))]          # el último acorde se apaga solo: no se persigue
    h = habla[:k]
    vale = (em > -60) & (h if (h & (em > -60)).any() else True)
    ref = float(np.median(e3[vale])) if vale.any() else -20.0
    nivel = ref + 0.5 * np.clip(e3 - ref, -14, 14)                                # la mitad de su recorrido: lo flojo se oye y lo fuerte no tapa
    if not h.any():
        return _rampas(np.full(k, SIN_VOZ - menos) - nivel), {'voz': None}
    voz = cama.voz if cama is not None and cama.voz is not None else O.VOZ_REF
    local = np.full(k, float(voz))
    if cama is not None and cama.l.size:
        l = np.pad(cama.l, (0, max(0, k - cama.l.size)), constant_values=O.SILENCIO_LUFS)[:k].astype(np.float64)
        ok = h & (l > voz - 15)
        cuantos = _media(ok.astype(float), 3.0)
        if ok.any():
            q = np.where(ok, 10 ** (l / 10), 0.0)
            media = 10 * np.log10(np.maximum(_media(q, 3.0), 1e-9) / np.maximum(cuantos, 1e-3))
            local = np.where(cuantos > 0.15, voz + np.clip(media - 10 * np.log10(q[ok].mean()), -4, 4), voz)
            local = np.convolve(np.pad(local, 20, mode='edge'), np.ones(41) / 41, 'valid')
    g = local - np.where(h, BAJO, HUECO) - menos - nivel
    corto = 10 * np.log10(_media(p, 0.1) + 1e-9)
    for _ in range(4):                                                            # ningún golpe se acerca de más mientras habla
        falta = CERCA + menos - (local - (corto + _rampas(g)))
        g = np.where(h & (falta > 0), g - 0.8 * falta, g)
    g = _rampas(g)
    dentro = h & (em > -60)
    fuera = ~h & (em > -60)
    return g, {'voz': round(float(voz), 1), 'hablando': round(float(np.median((local - em - g)[dentro])), 1) if dentro.any() else None,
               'huecos': round(float(np.median((local - em - g)[fuera])), 1) if fuera.any() else None}


def _pase_de_mezcla(f, N, g, caidas, cama, seg=10.0):
    """La segunda vuelta por el archivo: nivel, respiros antes de los golpes, techo con la voz y fundidos."""
    import sonido_fino as FI
    import sonido_oido as O
    B, M = int(seg * SR), int(0.1 * SR)
    centros = (np.arange(g.size) + 0.5) * BLOQUE * SR
    previo, cola = np.zeros((0, 2), '<i2'), int(min(0.7, 0.1 * N / SR) * SR)
    for a in range(0, N, B):
        b = min(N, a + B)
        f.seek(44 + 4 * a)
        crudo = np.fromfile(f, '<i2', 2 * (min(N, b + M) - a)).reshape(-1, 2)
        x = np.concatenate((previo, crudo)).T.astype(np.float32) / 32767
        ini = a - previo.shape[0]
        t = np.arange(ini, ini + x.shape[1])
        x *= (10 ** (np.interp(t, centros, g) / 20)).astype(np.float32)
        if caidas:
            x *= O.curva_caidas(x.shape[1], [c - ini / SR for c in caidas])
        x = FI.techo(x, ini / SR, cama, 10 ** (-1.0 / 20)) if cama is not None else x
        x *= np.clip(t / (0.04 * SR), 0, 1).astype(np.float32)
        w = np.clip((N - 1 - t) / cola, 0, 1)
        x *= (w * w * (3 - 2 * w)).astype(np.float32)
        previo = np.concatenate((previo, crudo[:b - a]))[-M:]
        y = x[:, a - ini:b - ini]
        f.seek(44 + 4 * a)
        (np.clip(y, -0.89, 0.89) * 32767).round().astype('<i2').T.tofile(f)


def _cabecera(N):
    import struct
    return struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', 36 + 4 * N, b'WAVE', b'fmt ', 16, 1, 2, SR, SR * 4, 4, 16, b'data', 4 * N)


def tocar(z, destino, palabras=(), cama=None, caidas=(), menos=0.0, semilla=''):
    """La pieza → WAV (48 kHz, 16 bits, estéreo) ya a su nivel bajo la voz. Devuelve lo medido."""
    N, banda = int(round(z.dur * SR)), Banda()
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(f'{destino.stem}.{os.getpid()}.tmp')
    habla = hablando(palabras, math.ceil(z.dur / BLOQUE) + 1)
    try:
        with open(tmp, 'w+b') as f:
            f.write(_cabecera(N))
            f.flush()
            em = _pase_de_notas(z, equilibrio(z, banda, semilla), banda, habla, f)
            g, medido = ganancia(em, habla, cama, z.tf, menos)
            f.flush()
            _pase_de_mezcla(f, N, g, [c for c in caidas], cama)
        os.replace(tmp, destino)
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
    return medido


# ------------------------------------------------------------------------------------------------ la de un video
def _respiros(filas, clave, minimo=6.0):
    """Los golpes ante los que la música se aparta un momento: pocos, o parecería que falla (el del gancho ya tiene su silencio)."""
    import sonido_oido as O
    out = []
    for t in O.caidas_musica(filas):
        if (not clave or abs(t - clave) > 2.0) and (not out or t - out[-1] >= minimo):
            out.append(t)
    return out


def del_montaje(video, palabras, plan, d, cama, destino):
    """La del montaje por planos (montaje_obra), en el tiempo YA cortado: sus palabras, sus planos y su final. `palabras`: las del video sin cortar.
    → (la pista, 2×n a 48 kHz, y su tono) o (None, None) si no lleva. Nunca lanza."""
    try:
        d, dur = direccion({'_direccion': d}), round(float(plan['fin']), 3)
        if d is None or not MINIMO_S <= dur <= LARGO_S or trae_musica({'video': str(video), 'palabras': palabras or []}, d, bool(palabras)):
            return None, None
        import sonido_skill
        import sonidos_extra
        ps = [p for p in plan.get('palabras') or [] if float(p['end']) > float(p['start'])]
        habla = sorted((float(p['start']), float(p['end'])) for p in ps)
        semilla = hashlib.sha1('|'.join(map(str, (plan['estilo'], round(dur), ' '.join(str(p.get('word') or '') for p in ps[:24])))).encode()).hexdigest()[:12]
        z = componer(int(plan['estilo']), dur, sonidos_extra.palabra_del_gancho(ps, dur) if ps else None, habla, [(float(p['ini']), 1.0) for p in plan['planos'][1:]], (), tope(d), semilla)
        tocar(z, destino, habla, cama, (), 2.0 if d.get('sonido') == 'suave' else 0.0, semilla)
        return sonido_skill.leer_audio(str(destino)), z.tono
    except Exception:
        _registra()
        return None, None


def _registra():
    try:
        import registro
        registro.excepcion(origen=ORIGEN)
    except Exception:
        pass


def preparar(ctx, filas, cama, carpeta, prefs=None):
    """(la música de este video: {'candidatos': [una], 'elegida': 0, 'dur', 'propia', 'tono'…} o None si no lleva, el hilo que aún la está grabando o None).
    Las notas —y con ellas su tono— están al volver; el archivo, cuando acabe el hilo: así los sonidos no la esperan. Nunca lanza."""
    try:
        d = direccion(ctx, prefs)
        if d is None:
            return None, None
        import sonido_musica as M
        entera = M.duracion(ctx, filas)
        if entera < MINIMO_S:
            return None, None
        dur = round(entera if entera <= LARGO_S else APERTURA_S, 3)
        n = ESTILO.get(str(d['estilo']), 8)
        palabras = sorted((float(p['start']), float(p['end'])) for p in ctx.get('palabras') or []
                          if p.get('start') is not None and p.get('end') is not None and float(p['end']) > float(p['start']) and float(p['start']) < dur)
        if trae_musica(ctx, d, bool(palabras)):
            import registro
            registro.info('El video ya trae música: no se le pone otra.', origen=ORIGEN)
            return None, None
        import sonidos_extra
        clave = sonidos_extra.palabra_del_gancho([p for p in ctx.get('palabras') or [] if float(p.get('start') or 0) < dur], dur) if palabras else None
        marcas = [(float(t), 1.0) for t in ctx.get('cortes') or [] if 0 < float(t) < dur] \
            + [(float(f['segundo']), 1.4 if f.get('pool') in ('impacto', 'riser') else 0.7) for f in filas or [] if f.get('pool') in M.MARCAS_POOL and float(f['segundo']) < dur]
        silencios = [(float(a), min(dur, float(b))) for a, b in d.get('silencios') or [] if float(a) < dur]
        caidas, menos, arriba = _respiros(filas, clave), 2.0 if d.get('sonido') == 'suave' else 0.0, tope(d)
        semilla = hashlib.sha1('|'.join(map(str, (n, round(dur), ' '.join(str(p.get('word') or p.get('text') or '') for p in (ctx.get('palabras') or [])[:24])))).encode()).hexdigest()[:12]
        z = componer(n, dur, clave, palabras, marcas, silencios, arriba, semilla)
        voz = round(float(cama.voz), 1) if cama is not None and cama.voz is not None else None
        firma = hashlib.sha1(repr((VERSION, n, dur, clave, palabras, sorted(marcas), silencios, caidas, arriba, menos, semilla, voz)).encode()).hexdigest()[:12]
        wav = Path(carpeta) / f'propia_{firma}.wav'
        medido, hilo = {}, None

        def graba():
            try:
                medido.update(tocar(z, wav, palabras, cama, [c for c in caidas if c < dur - 1], menos, semilla))
            except Exception:
                _registra()
        if not wav.is_file() or wav.stat().st_size != 44 + 4 * int(round(dur * SR)):
            wav.unlink(missing_ok=True)
            hilo = threading.Thread(target=graba, daemon=True, name='musica-propia')
            hilo.start()
        import sonido_skill
        raiz, modo = z.tono
        nota = f'{sonido_skill.NOMBRE_NOTA[raiz]} {modo}'
        return {'candidatos': [{'pista': f'PROPIA/{firma}', 'carpeta': 'PROPIA', 'titulo': f'Hecha para este video ({nota}, {z.bpm:.0f} pulsos)', 'puntaje': 1.0, 'ini': 0.0,
                                'bpm': round(z.bpm, 2), 'detalle': medido, 'credito': None, 'wav': str(wav), 'nivel': f'{BAJO + menos:g} dB bajo la voz, {HUECO + menos:g} en los huecos'}],
                'elegida': 0, 'dur': dur, 'voz_db': voz, 'caidas': caidas, 'propia': True, 'tono': [raiz, modo], 'gancho': clave}, hilo
    except Exception:
        _registra()
        return None, None
