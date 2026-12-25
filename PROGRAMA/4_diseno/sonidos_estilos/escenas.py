# CineCaptions · By Cinema Productions
# 4_diseno/sonidos_estilos/escenas.py — planos de cada estilo, transiciones con dirección, ambientes y la sala de cada estilo (v6.14).
"""PLANOS: cuatro papeles que cada estilo hace con SU material (las funciones de juegos.py), para los planos de la edición PRO:
    plano    entra un plano de concepto: pasa el aire del estilo y el objeto se posa (el golpe)
    revela   la idea grande, sin voz: se abre a los lados hasta el golpe y se va quedando en nada
    detras   la palabra gigante detrás de la persona: el acento del estilo, lejano y hondo
    arco     el texto que rodea la cabeza: sus notas pequeñas de izquierda a derecha
TRANSICIONES: dieciséis, centradas; la dirección se les da al usarlas (sonido_fino.cruzar).
AMBIENTES: 8 s con el final fundido en el principio (bucle), muy bajos: visten un plano, no lo cuentan.
SALAS: la respuesta de la habitación de cada estilo (sonido_fino.vestir se la pone a los motions)."""
import numpy as np

import foley as F
import juegos as J
from dsp import (REALES, SR, aire, alreves, azar, capas, chispas, curva, db, en_sala, eq, est, forma, modos, n_, real, respuesta, retono, ruido, saturar, sub, tt, zumbido)
from juegos import HOJA, _mesa, _vidrio

R = REALES
lin = F.lin


def _de(n, papel, k):
    return getattr(J, f'n{n}_{papel}')(k)


def _hasta_pico(x):
    k = int(.01 * SR)
    return int(np.argmax(np.convolve(np.abs(est(x)).max(0), np.ones(k) / k, 'same'))) / SR


def ancho(x, g=1.6):
    m, s = (x[0] + x[1]) / 2, (x[0] - x[1]) / 2 * g
    return np.vstack((m + s, m - s))


# ------------------------------------------------------------------------------------------------ los planos de cada estilo
SALA = {1: (.9, .6), 2: (1.5, .5), 3: (.6, .75), 4: (.9, .65), 5: (1.6, .32), 6: (1.0, .55), 7: (.25, .5), 8: (1.5, .4), 9: (2.2, .27)}


def plano(n, k):
    p, c, g = _de(n, 'paso', k), _de(n, 'clave', (k * 3 + 1) % 6), _de(n, 'detalle', k)
    t = _hasta_pico(p) + .10                                     # pasa… y a una décima se posa
    y = capas(t + est(c).shape[1] / SR + .3, (p, -4), (c, 0, t), (F.golpe_blando(82, k), -5 if n in (2, 8, 9) else -3, t), (g, -13, t + .14, .4))
    return en_sala(y, SALA[n][0], -17, SALA[n][1], .01, 1.1, k), t


def revela(n, k):
    s, c = _de(n, 'subida', 1), _de(n, 'cierre', k)
    d = est(s).shape[1] / SR
    a = _de(n, 'acento', (k + 1) % 3)
    abre = aire(2.6, curva(2.6, (0, 700), (.18, 3400), (1, 800)), 1.7, curva(2.6, (0, 0), (.16, 1), (1, 0)) ** 1.4, f'rev{n}{k}', 1)
    y = capas(d + 3.2, (s, -8), (eq(est(a), ('lp', 5200)), -3, d), (c, -5, d + .02), (abre, -11, d - .30), (sub(92, 55 if n != 2 else 73, .12, .9, 2.4, .12), -6, d))
    return ancho(en_sala(y, SALA[n][0] + .9, -9, SALA[n][1], .02, 1.6, k), 1.5), d


def detras(n, k):
    a = _de(n, 'acento', k)
    y = capas(est(a).shape[1] / SR + .8, (eq(est(a), ('lp', 1500, .6), ('hs', 2600, .7, -5)), 0), (sub(105, 48, .05, .32, 1.2, .15), -4), (eq(est(_de(n, 'detalle', k)), ('lp', 3200)), -12, .06))
    return en_sala(y, SALA[n][0] + .7, -7, max(.2, SALA[n][1] - .15), .024, 1.8, k), 0.0


def arco(n, k):
    m = 6
    y = [(retono(est(_de(n, 'detalle', j % 4)), 2 ** ((0, 2, 7, 9, 12, 14)[j] / 24)), -7 + j, .075 * j + .004 * j * j, -.85 + 1.7 * j / (m - 1)) for j in range(m)]
    pasa = F.pasa(.55, k)
    return en_sala(capas(1.3, *y, (pasa, -15)), SALA[n][0], -16, SALA[n][1], .01, 1, k), 0.0


PLANOS = {'plano': plano, 'revela': revela, 'detras': detras, 'arco': arco}


# ------------------------------------------------------------------------------------------------ transiciones (audio, segundo del corte)
def _sopla(d, fc, donde, s, ancho_=1.3, filo=2.0):
    return aire(d, curva(d, (0, fc[0]), (donde, fc[1]), (1, fc[2])), ancho_, curva(d, (0, 0), (donde, 1), (1, 0)) ** filo, s, .9)


def tr_destello(k):                                               # la película se quema: chispa, soplo de luz y el proyector que salta un cuadro
    y = capas(1.0, (_sopla(.7, (900, 5200, 1600), .34, f'des{k}', 1.7), -3), (F.dispara(None, k), -11, .22), (F.tic(None, k), -7, .235), (F.tic(None, k + 1), -10, .275), (modos((2637, 3520, 5274), (.3, .2, .1), (1, .6, .3), .7, None, k, 9), -17, .24), (F.golpe_blando(70, k), -8, .24))
    return en_sala(y, .8, -16, .6, .01, 1, k), .24
def tr_pagina(k): return en_sala(capas(.7, (F.sobre(.55, k), 0), (_sopla(.5, (700, 2300, 900), .45, f'pg{k}'), -8), (_mesa(f'pg{k}', 150), -7, .30)), .4, -18, .55, .006, .7, k), .30
def tr_obturador(k): return en_sala(capas(.6, (F._r(f"Shutter/Shuter {(11, 13)[k]}.wav", None, .16, 1.0, ('hp', 180)), 0, .04), (F.golpe_blando(95, k), -5, .045), (_sopla(.3, (1200, 3600, 1500), .2, f'ob{k}'), -13)), .3, -18, .6, .005, .7, k), .05
def tr_iman(k): x = F.iman(.42, k); return en_sala(capas(.95, (x, 0), (F.golpe_blando(88, k), -3, .42), (F.metal(780, k) * np.exp(-tt(.9) / .10), -10, .42)), .45, -17, .5, .006, .8, k), .42
def tr_tela(k): return en_sala(capas(.75, (F.tela(.62, k), 0), (F.soplo(.6, k), -6), (F.golpe_blando(120, k), -11, .30)), .4, -19, .5, .006, .8, k), .28
def tr_vidrio(k): return en_sala(capas(1.1, (alreves(_vidrio(.45, 34, f'tva{k}', .36, 2200, 8500, .05)), -9), (_vidrio(.7, 46, f'tvb{k}', .28, 2000, 9000, .05), 0, .42), (J._chasquido(f'tv{k}', 1900, 4100, 2), -4, .41), (sub(150, 58, .03, .10, .4, .2), -4, .42)), .6, -17, .7, .006, .9, k), .42
def tr_rebobina(k):
    d = .62; f = curva(d, (0, 260), (.8, 1500), (1, 420)); y = capas(d + .3, (eq(zumbido(d, f, 10, .7, .3, k), ('hp', 300), ('lp', 5200)) * F._grano_azar(d, .011, k, .4), -9), (F._r('Tiempo/Rewinding.wav', .55 + .3 * k, d, 1.0, ('hp', 250)) * curva(d, (0, 0), (.1, 1), (.95, 1), (1, 0)), -8), (F.palanca(None, k), 0, d - .03), (F.golpe_blando(105, k), -1, d - .02))
    return en_sala(y, .25, -20, .5, .004, .6, k), d - .02
def tr_encaje(k): return en_sala(capas(.8, (F.pasa(.26, k), -9), (F.engrane(None, k)[:, n_(.27):], 0, .20), (F.metal(420, k) * np.exp(-tt(.9) / .16), -9, .235), (F.golpe_blando(72, k), -2, .235)), .5, -17, .5, .007, .9, k), .235
def tr_luz(k): d = .8; return en_sala(capas(1.2, (_sopla(d, (500, 3800, 1200), .5, f'lz{k}', 1.0, 2.4), -4), (modos((440, 659.26, 880, 1318.5), (.5, .4, .3, .2), (1, .7, .5, .3), 1.0, None, k, 10) * curva(1.0, (0, 0), (.4, 1), (1, 0)), -10)), 1.2, -13, .55, .012, 1.2, k), .40
def tr_humo(k): d = 1.0; return en_sala(eq(_sopla(d, (380, 1300, 420), .46, f'hu{k}', 1.8, 1.5), ('lp', 3600)), 1.1, -12, .35, .012, 1.3, k), .46
def tr_seco(k): return capas(.35, (F.madera((210, 180)[k], k), 0, .03), (F.golpe_blando(80, k), -2, .03), (_sopla(.12, (1200, 3200, 2000), .28, f'se{k}'), -11)), .034
def tr_giro(k): d = .72; return en_sala(capas(d, (_sopla(d, (420, 2600, 520), .5, f'gi{k}', 1.2, 1.7) * (.55 + .45 * np.sin(2 * np.pi * np.cumsum(curva(d, (0, 5), (.5, 17), (1, 6))) / SR)), 0), (F.tela(.4, k), -10, .16)), .4, -17, .55, .007, .9, k), .36
def tr_hoja_caliente(k): return en_sala(capas(.8, (F.cerilla(None, k), -5), (_sopla(.6, (500, 2700, 700), .45, f'hc{k}'), -3), (F.fuego(.5, k), -9, .2)), .5, -18, .5, .007, .9, k), .27
def tr_gota(k): return en_sala(capas(1.0, (F.gota((520, 610)[k], k), 0, .10), (F.gota((780, 900)[k], k + 1), -8, .20), (F.onda(260, k), -9, .11), (_sopla(.7, (400, 1500, 600), .3, f'gt{k}'), -14)), 1.0, -12, .5, .012, 1.2, k), .11
def tr_proyector(k): n = 9; return en_sala(capas(.75, (F._serie(lambda j: F.tic(None, k * 9 + j), np.arange(n) * .042, list(-7 + .6 * np.arange(n)), .06, .1), 0), (_sopla(.5, (800, 2600, 1300), .7, f'pr{k}'), -8), (F.palanca(None, k), -2, .378), (F.golpe_blando(90, k), -6, .38)), .3, -19, .5, .005, .7, k), .38
def tr_puerta_aire(k): d = .5; return en_sala(capas(1.0, (aire(d, curva(d, (0, 300), (1, 5200)), 1.3, lin(d, 2.6), f'pa1{k}', .9), -4), (F.chapa(150, k), -5, d), (F.golpe_blando(60, k), 0, d), (F.siseo(.4, k), -13, d)), .7, -15, .45, .009, 1.1, k), d


TRANSICIONES = {n[3:]: f for n, f in list(globals().items()) if n.startswith('tr_')}


# ------------------------------------------------------------------------------------------------ ambientes (8 s, bucle)
def _amb_real(ruta, *filtros):
    return eq(real(R / 'Ambientes' / ruta, 0.02, 9.8, 1.0, -90.0), *filtros)      # (las grabaciones duran 10 s; sin puerta: aquí el fondo ES el sonido)


def bosque():
    d = 10.0; r = azar('bosque'); y = [(aire(d, 480 * 2 ** (F._grano_azar(d, 1.7, 11, 0) - .5), 2.6, .45 + .55 * F._grano_azar(d, 1.3, 12, 0), 'copas', 1), -7), (aire(d, 3300, 2.0, .3 + .7 * F._grano_azar(d, .7, 13, 0), 'hojas', 1), -13),
                                       (aire(d, 6200, .8, .5 + .5 * F._grano_azar(d, .9, 6, .1), 'insec', 1), -26)]
    for j in range(7): y.append((en_sala(F.ave(None, 31 + j), 1.8, -4, .6, .03, 1.8, j, 1.6), -15 - 7 * r.random(), float(r.uniform(.3, 8.2)), float(r.uniform(-.9, .9))))
    return capas(d, *y)
def estudio(): d = 10.0; return capas(d, (eq(ruido(d, 'est', .8), ('lp', 420, .6), ('hp', 40)), 0), (eq(zumbido(d, 100, 8, 1.4, 0, 'est'), ('lp', 700)), -17), (aire(d, 1700, 2.2, .8 + .2 * F._grano_azar(d, .7, 3, .3), 'est2', 1), -15))
def taller():
    d = 10.0; r = azar('taller'); y = [(eq(zumbido(d, 100, 22, 1.0, .4, 'tal'), ('lp', 1500), ('hp', 80)), -21), (eq(ruido(d, 'tal', 1), ('lp', 900, .6)), -17), (aire(d, 1300, 1.8, .7 + .3 * F._grano_azar(d, .5, 8, .2), 'tal2', 1), -20)]
    for j in range(8): g = (F.metal, F.chapa, F.madera, F.trinquete)[j % 4]; y.append((en_sala(eq(est(g(None, j)), ('lp', 3800)), 1.6, 0, .4, .03, 1.8, j, 1.8), -5 - 8 * r.random(), float(r.uniform(.2, 8.0)), float(r.uniform(-.8, .8))))
    return capas(d, *y)


AMBIENTES = {'ciudad': lambda: _amb_real('Ambient - City Nightlife.mp3', ('hp', 60)), 'mar': lambda: _amb_real('Ambient - Beach Waves.mp3', ('hp', 60)), 'sala': lambda: _amb_real('Ambience WeddingDinner.mp3', ('hp', 120), ('lp', 6500)),
             'campo': lambda: _amb_real('Ambient - Evening Crickets.mp3', ('hp', 90)), 'lluvia': lambda: _amb_real('Ambient - Rain On Window.mp3', ('hp', 90)), 'rio': lambda: _amb_real('Ambient - Soft River Stream.mp3', ('hp', 90)),
             'carretera': lambda: _amb_real('Ambient - Car Interior.mp3', ('hp', 45)), 'bosque': bosque, 'estudio': estudio, 'taller': taller}


def bucle(x, dur=8.0, cruce=1.6):
    """`dur` s que se repiten sin costura: el final (que sigue sonando) se funde con el principio."""
    n, m = n_(dur), n_(cruce)
    w = np.sin(np.linspace(0, np.pi / 2, m))
    k = n_(.4)                                                   # parejo: un plato o una risa que sobresale se oiría dar la vuelta en cada repetición
    e = np.sqrt(np.convolve((est(x) ** 2).mean(0), np.ones(k) / k, 'same')) + 1e-9
    x = x * (np.median(e) / e) ** .6
    y = x[:, :n].copy()
    y[:, :m] = y[:, :m] * w + x[:, n:n + m] * w[::-1]
    return y


def sala(n):
    return respuesta(SALA[n][0], SALA[n][1], None, .008, 1.1, f'sala{n}')
