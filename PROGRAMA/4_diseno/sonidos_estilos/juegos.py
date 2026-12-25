# CineCaptions · By Cinema Productions
# 4_diseno/sonidos_estilos/juegos.py — la familia sonora de cada uno de los nueve estilos (v6.14). Se hornean con construir.py.
"""Cada estilo tiene un MATERIAL, una nota y un largo, y con ellos hace los mismos papeles:

    clave    la palabra clave de un bloque (6 tomas: distinta nota o golpe, para que nunca suene dos veces igual)
    detalle  el mismo gesto en pequeño: los captions que solo acompañan
    acento   el golpe de la frase: ataque + cuerpo + cola (3 tomas); su ataque cae EN la palabra, no antes
    paso     el corte o cambio de plano: aire de ese material (su punto más fuerte cae en el corte)
    cierre   el punto final de una frase
    subida   lo que lleva a la palabra clave más importante: crece y se corta en seco justo antes
    trazo    (Estilo 1) el aro o subrayado que se dibuja: 0,45 s frenando, como su animación

Notas: solo fundamental, quinta, octava y novena (ni mayor ni menor): encajan con cualquier música una vez puestas en su tono."""
import numpy as np

from dsp import (BIBLIO, REALES, SR, aire, alreves, azar, capas, chispas, curva, db, en_sala, eq, excitador, est, forma, modos, n_, real, ruido,
                 saturar, sub, tt, zumbido)

K = REALES / 'Interfaz (CC0)'                    # Kenney, CC0: clics e interruptores de verdad (el ataque de muchas capas)
HOJA = BIBLIO / '16_PAPEL_PAGINA'
NOTA = {1: 110.0, 2: 146.83, 3: 164.81, 4: 196.0, 5: 87.31, 6: 130.81, 7: 82.41, 8: 174.61, 9: 110.0}     # la fundamental de cada estilo
Q, N9 = 1.49831, 2 ** (14 / 12)                  # quinta y novena


# ============================================================================ 1 · Neón: tubo de gas (contacto + arco + vidrio)
def n1_clave(k):
    f = 440 * (1, Q, 2, 0.5 * N9, 1, 0.5 * Q)[k]
    dur = 0.30
    contacto = eq(real(K / f'click_kenneyaudio_switch{(4, 9, 14, 21, 27, 33)[k]}.wav', dur=0.03), ('hp', 1400, .7))
    arco = eq(zumbido(dur, 120, 60, 0.35, 0.8, k), ('hp', 1700, .8), ('pk', 3200 + 250 * k, 1.2, 7), ('lp', 7800, .7))
    arco = arco * (0.75 + 0.25 * np.sign(np.sin(2 * np.pi * (31 + 3 * k) * tt(dur))))
    vidrio = modos((f, f * 2.76, f * 5.4, f * 8.93), (.085, .05, .03, .015), (1, .5, .35, .2), dur, excitador(1.2, .3, k), k, 6)
    chis = chispas(dur, curva(dur, (0, 900), (.25, 240), (1, 0)), 3200, 9000, .0007, k)
    y = capas(dur, (contacto, -5), (forma(arco, .001, .038), -6), (vidrio, -7), (forma(chis, .0005, .06), -11), (sub(220, 118, .012, .03, .12), -9))
    return en_sala(y, .28, -19, .75, .004, .6, k, .42)


def n1_detalle(k):
    dur = .16
    vidrio = modos((880 * (1, Q, .75, N9)[k], 2430 + 180 * k), (.035, .02), (1, .4), dur, excitador(1, .4, k), k, 5)
    chis = chispas(dur, curva(dur, (0, 1100), (.3, 150), (1, 0)), 3600, 9500, .0006, 40 + k)
    return en_sala(capas(dur, (vidrio, -4), (forma(chis, .0005, .03), -6), (eq(real(K / f'click_interface_tick_00{(1, 2, 4, 1)[k]}.wav', dur=.02), ('hp', 1500)), -8)),
                   .2, -21, .7, .003, .5, k, .24)


def n1_acento(k):
    dur = .95
    t = tt(dur)
    parpadeo = np.ones(t.size)                               # el tubo prende: dos parpadeos y se queda
    for a, b, g in (((.055, .085, .12), (.12, .15, .25)), ((.05, .10, .1), (.13, .145, .3)), ((.07, .09, .15), (.105, .15, .12)))[k]:
        parpadeo[n_(a):n_(b)] = g
    parpadeo = np.convolve(parpadeo, np.ones(90) / 90, 'same')
    z = zumbido(dur, 120, 70, .55, .9, 10 + k)
    z = eq(z, ('hp', 180), ('pk', 2600, .9, 6), ('lp', 6500)) * parpadeo * curva(dur, (0, 1), (.2, .8), (.55, .3), (1, 0))
    f = 440 * (1, Q, 1)[k]
    vidrio = modos((f, f * Q, f * 2.76, f * 4.02, f * 6.8), (.42, .3, .16, .12, .06), (1, .5, .42, .3, .2), dur, excitador(1.5, .4, k), 20 + k, 9)
    golpe = saturar(capas(.4, (sub(150, 55, .03, .11, .4, .25), 0), (forma(ruido(.05, 5 + k), .0005, .009), -12)), 8)
    contacto = real(K / f'click_kenneyaudio_switch{(2, 18, 36)[k]}.wav', dur=.05)
    chis = chispas(dur, curva(dur, (0, 1700), (.12, 500), (.4, 90), (1, 0)), 2600, 9500, .0009, 60 + k)
    y = capas(dur, (contacto, -7), (golpe, -2), (z, -9), (vidrio, -9), (chis, -11))
    return en_sala(y, .9, -17, .6, .010, 1.0, k, 1.35)


def n1_paso(k):
    dur = (.55, .62, .5)[k]
    fc = curva(dur, (0, 500), (.56, (4200, 3400, 5000)[k]), (1, 1200))
    a = curva(dur, (0, 0), (.56, 1), (.7, .45), (1, 0)) ** 1.6
    barrido = aire(dur, fc, 1.1, a, 100 + k, .9)
    red = np.maximum(0, np.sin(2 * np.pi * 120 * tt(dur))) ** 2
    y = capas(dur, (barrido * (.45 + .55 * red), 0), (eq(zumbido(dur, curva(dur, (0, 90), (.56, 180), (1, 100)), 40, .6, .8, k), ('hp', 300), ('lp', 5000)) * a, -9),
              (chispas(dur, 900 * a, 3000, 9000, .0008, 70 + k), -9))
    return en_sala(y, .4, -19, .7, .006, .8, k, dur + .22)


def n1_trazo(k):
    dur, T = .56, .45
    t = tt(dur)
    vel = np.where(t < T, np.maximum(0, 1 - t / T) ** 1.4, 0)          # el aro se dibuja con 1 − (1 − t/T)^2,4: esta es su velocidad
    vel = np.convolve(vel, np.ones(200) / 200, 'same')
    lee = 1 - np.maximum(0, 1 - t / T) ** 2.4
    punta = aire(dur, 2600 + 2600 * vel + 300 * k, .8, vel ** .8, 200 + k, .8)
    r = azar('grano', k)
    grano = np.interp(t, np.arange(0, dur + .01, .004), r.uniform(.35, 1, int((dur + .01) / .004) + 1))
    tono = np.sin(2 * np.pi * np.cumsum((660, 733, 587, 660, 495)[k] * (1 + .5 * lee)) / SR) * vel ** 1.2
    rotulador = real(BIBLIO / '03_CAPTIONS_TAP_TECLEO' / 'TEMA_1' / 'CAPTIONS_TEMA_1 - KINETIC dibujo del caption.wav', dur=.5, factor=(1, 1.05, .95, 1.09, .92)[k])
    y = capas(dur, (eq(rotulador, ('lp', 7500 + 500 * k)), -2), (punta * grano, -3), (chispas(dur, 1500 * vel, 3000, 8500, .0007, 80 + k), -5), (tono, -15),
              (eq(zumbido(dur, 120, 40, .5, .8, k), ('hp', 900), ('lp', 5200)) * vel, -13),
              (modos((1760 * (1, .9, 1.1, 1, .8)[k], 4100), (.03, .012), (1, .5), .12, excitador(.8, .5, k), k), -15, T - .01))
    return en_sala(y, .22, -22, .7, .004, .6, k, .66)


def n1_cierre(k):
    dur = .5
    cae = curva(dur, (0, 120), (.35, 96), (1, 52))
    z = eq(zumbido(dur, cae, 50, .7, .8, 30 + k), ('hp', 200), ('lp', 3600)) * curva(dur, (0, 1), (.3, .55), (.8, 0), (1, 0))
    y = capas(dur, (real(K / f'click_kenneyaudio_switch{(7, 23)[k]}.wav', dur=.05), -4), (z, -7), (modos((220, 440 * Q, 1210), (.2, .1, .05), (1, .4, .2), dur, excitador(2, .2), k, 6), -6))
    return en_sala(y, .5, -17, .5, .008, .8, k, .75)


def n1_subida(k):
    dur = (1.15, .8)[k]
    f = curva(dur, (0, 60), (1, 240))
    z = eq(zumbido(dur, f, 60, .5, .8, k), ('hp', 160), ('pk', 2400, 1, 5), ('lp', 7000)) * np.linspace(0, 1, n_(dur)) ** 1.8
    c = chispas(dur, 2200 * np.linspace(0, 1, n_(dur)) ** 2, 2600, 9500, .0008, 90 + k)
    v = aire(dur, curva(dur, (0, 700), (1, 6000)), 1.2, np.linspace(0, 1, n_(dur)) ** 2.4, 95 + k, 1)
    return forma(capas(dur, (z, -5), (c, -4), (v, -3)), .05, sale=.012)


# ============================================================================ 2 · Fieltro: piano con sordina y seda
def _piano(f, dur, tau, blando=.12, semilla=0):
    inar = 4e-4
    ps = [k * f * np.sqrt(1 + inar * k * k) for k in range(1, 9)]
    cuerpo = modos(ps, [tau / (1 + .55 * (k - 1)) for k in range(1, 9)], [1, .62, .30, .17, .08, .05, .03, .015], dur, excitador(5.5, blando, semilla), semilla, 3)
    fieltro = eq(forma(ruido(.09, semilla, .4), .002, .016), ('lp', 620, .7), ('hp', 90))
    madera = modos((118, 231, 402), (.045, .03, .018), (1, .6, .3), .2, excitador(4, .2, semilla), semilla)
    return cuerpo, fieltro, madera


def n2_clave(k):
    f = 293.66 * (1, Q, N9, 2, .75, 1.5 * N9 / 1.5)[k] * (1 if k != 5 else .5 * Q * 1.12246)
    c, fi, m = _piano(f, .62, .24, .16, k)
    return en_sala(capas(.62, (c, 0), (fi, -14), (m, -17)), .75, -15, .45, .010, 1.0, k, .95)


def n2_detalle(k):
    if k >= 4:                                                    # v6.14: lo pequeño del papel, para no oír siempre la misma tecla: una esquina de hoja, el roce del lápiz, un dedo en el fieltro y una cuerda apagada
        hoja = lambda i, d: eq(real(HOJA / f'PAPEL_PAGINA - Pagina {i}.wav', dur=d), ('hp', 500), ('lp', 6500))
        c, fi, m = _piano(146.83 * (3, 4, 2, 2 * Q)[k - 4], .24, .06, .05, 14 + k)
        y = ((hoja(2, .15), 0), (c, -9), (m, -13)) if k == 4 else ((eq(_lapiz(.16, 'n2l', 2), ('lp', 6000)), 0), (c, -8)) if k == 5 else ((m, 0), (fi, -4), (c, -12)) if k == 6 else ((c, 0), (hoja(5, .12), -9), (fi, -7))
        return en_sala(capas(.26, *y), .45, -17, .4, .008, .8, k, .5)
    c, fi, m = _piano(146.83 * (4, 2 * Q, 2 * N9, 3)[k], .26, .075, .05, 10 + k)
    return en_sala(capas(.26, (c, -1), (fi, -5), (m, -11)), .45, -17, .4, .008, .8, k, .5)


def n2_acento(k):
    notas = ((1, Q, 2), (1, 2, 2 * Q), (Q / 2, 1, N9))[k]
    dur, y = 1.25, []
    for j, r in enumerate(notas):
        c, fi, m = _piano(293.66 * r, dur, .55 - .06 * j, .16, 20 + 3 * k + j)
        y += [(c, -1 - 2 * j, .012 * j, (-.3, .1, .35)[j]), (fi, -13, .012 * j), (m, -14, .012 * j)]
    halo = modos((587.3, 880, 1174.7, 1762), (.5, .42, .3, .2), (1, .7, .5, .25), dur, None, k, 9) * curva(dur, (0, 0), (.16, 1), (1, .6))
    return en_sala(capas(dur, *y, (halo, -16), (_piano(146.83, dur, .6, .1, 29 + k)[0], -9)), 1.5, -13, .45, .014, 1.3, k, 1.7)


def n2_paso(k):
    dur = (.62, .7, .55)[k]
    a = curva(dur, (0, 0), (.5, 1), (1, 0)) ** 1.8
    seda = aire(dur, curva(dur, (0, 900), (.5, (2300, 1900, 2700)[k]), (1, 1100)), 1.3, a, 300 + k, 1.0, .3)
    r = azar('seda', k)
    grano = np.interp(tt(dur), np.arange(0, dur + .02, .011), r.uniform(.6, 1, int((dur + .02) / .011) + 1))
    return en_sala(capas(dur, (seda * grano, 0), (aire(dur, 420, 1.0, a, 310 + k, .6), -11)), .6, -16, .5, .01, 1, k, dur + .25)


def n2_cierre(k):
    f = 587.33 * (1, .75)[k]
    cel = modos((f, f * 2, f * 3.01, f * Q), (.62, .3, .14, .5), (1, .32, .12, .42), 1.1, excitador(3, .12, k), k, 4)
    c, fi, m = _piano(f / 2, .8, .35, .08, 40 + k)
    return en_sala(capas(1.1, (cel, -4), (c, -5), (fi, -13)), 1.5, -12, .5, .014, 1.2, k, 1.5)


def n2_subida(k):
    dur = (1.35, .95)[k]
    acorde = capas(1.6, *[(_piano(146.83 * r, 1.6, .7, .1, 50 + j)[0], -2 * j, 0, p) for j, (r, p) in enumerate(((1, -.3), (Q, .3), (2, 0), (2 * N9, .4)))])
    y = alreves(en_sala(acorde, 1.6, -2, .5, .01, 1.4, k, 2.2))[:, -n_(dur):]
    return forma(capas(dur, (y * np.linspace(0, 1, n_(dur)) ** 1.3, 0), (aire(dur, curva(dur, (0, 900), (1, 3600)), 1.1, np.linspace(0, 1, n_(dur)) ** 2.5, k, 1), -9)), .06, sale=.02)


# ============================================================================ 3 · Cristal: chasquido, vidrio y látigo
def _chasquido(semilla, f1=1650, f2=3300, brillo=0):
    r, y = azar('chas', semilla), np.zeros((2, n_(.12)))
    for i, g in ((0, .55), (r.uniform(.0035, .005), .8), (r.uniform(.008, .0105), 1.0)):        # la yema resbala y golpea la palma: tres roces en 10 ms
        z = forma(ruido(.10, f'{semilla}{i}', .35), .0002, .0075 if g < 1 else .016)
        y[:, n_(i) - 1:n_(i) - 1 + z.shape[1]] += (z * g)[:, :y.shape[1] - n_(i) + 1]
    return eq(y, ('hp', 700, .8), ('pk', f1, 2.2, 13), ('pk', f2, 2.0, 9), ('hs', 7000, .7, brillo), ('lp', 12000))


def _vidrio(dur, n, semilla, t1=.32, f0=2100, f1=9200, tau=.05):
    r, y = azar('vidrio', semilla), np.zeros((2, n_(dur)))
    for _ in range(n):
        t0 = min(t1, r.exponential(t1 / 3.2))
        f, ta = f0 * (f1 / f0) ** r.random(), tau * r.uniform(.3, 2.2)
        m = modos((f, f * r.uniform(1.4, 1.9), f * r.uniform(2.2, 2.9)), (ta, ta * .6, ta * .35), (1, .5, .3), min(.35, dur - t0), excitador(.4, .6, f), f, 3)
        g, p = r.random() ** 1.6 * np.exp(-t0 / (t1 * .6)), r.uniform(-.8, .8)
        i = int(t0 * SR)
        y[:, i:i + m.shape[1]] += (m * g * np.array([[np.sqrt((1 - p) / 2)], [np.sqrt((1 + p) / 2)]]))[:, :y.shape[1] - i]
    return y


def n3_clave(k):
    c = _chasquido(k, (1650, 1420, 1850, 1500, 1720, 1350)[k], (3300, 2900, 3700, 3500, 3050, 2700)[k], 2)
    t = saturar(sub((210, 188, 232, 200, 176, 220)[k], (118, 110, 126, 98, 110, 123)[k], .012, .045, .2, .2), 5)
    return en_sala(capas(.24, (c, 0), (t, -3), (modos((2600 + 230 * k, 5150), (.016, .009), (1, .5), .08, excitador(.5, .6, k), k), -14)), .16, -16, .7, .003, .45, k, .30)


def n3_detalle(k):
    tic = eq(forma(ruido(.05, 30 + k, .5), .0002, .0055), ('hp', 3000 + 400 * k), ('pk', 6200 + 500 * k, 1.5, 6))
    return en_sala(capas(.12, (tic, 0), (sub(260, 170, .008, .018, .08), -7), (real(K / f'click_interface_select_00{(1, 3, 5, 7)[k]}.wav', dur=.035), -7)), .12, -20, .7, .003, .4, k, .16)


def n3_acento(k):
    dur = .95
    rompe = eq(forma(ruido(.12, 50 + k, .8), .0002, .020), ('hp', 900), ('pk', 3400, .8, 5))
    cuerpo = saturar(sub((150, 135, 165)[k], (52, 49, 55)[k], .035, .16, .6, .2), 9)
    y = capas(dur, (rompe, -1), (cuerpo, -1), (_chasquido(60 + k), -4), (_vidrio(dur, (54, 44, 62)[k], k), -4))
    return en_sala(y, .6, -17, .8, .006, .9, k, 1.15)


def n3_paso(k):
    dur = (.36, .32, .42)[k]
    a = np.concatenate((np.linspace(0, 1, n_(dur * .62)) ** 3.2, np.exp(-np.arange(n_(dur) - n_(dur * .62)) / n_(.028))))
    lat = aire(dur, curva(dur, (0, 420), (.62, (6200, 7000, 5400)[k]), (1, 2500)), 1.2, a, 400 + k, .9)
    y = capas(dur, (lat, 0), (_chasquido(70 + k, 2100, 4300, 3), -7, dur * .62 - .010), (aire(dur, curva(dur, (0, 130), (.62, 420), (1, 160)), 1, a, 410 + k, .5), -9))
    return en_sala(y, .22, -18, .7, .004, .5, k, dur + .14)


def n3_cierre(k):
    return en_sala(capas(.6, (sub(140, 62, .03, .10, .4, .2), 0), (_chasquido(80 + k), -5), (_vidrio(.6, 16, 90 + k, .22, 2600, 8000, .06), -9)), .5, -18, .7, .006, .8, k, .75)


def n3_subida(k):
    dur = (.95, .7)[k]
    v = alreves(_vidrio(dur, 60, 95 + k, dur * .8, 1800, 8000, .06))
    a = aire(dur, curva(dur, (0, 500), (1, 8200)), 1.2, np.linspace(0, 1, n_(dur)) ** 2.6, 420 + k, 1)
    return forma(capas(dur, (a, 0), (v, -5), (sub(48, 130, .5, 9, dur) * np.linspace(0, 1, n_(dur)) ** 2, -9)), .04, sale=.010)


# ============================================================================ 4 · Lima: madera-goma afinada, limpia y moderna
def _marimba(f, dur, tau, semilla=0, dureza=.18):
    m = modos((f, f * 3.93, f * 9.6), (tau, tau * .33, tau * .13), (1, .32, .14), dur, excitador(2.4, dureza, semilla), semilla, 3)
    clic = eq(forma(ruido(.03, semilla, .4), .0002, .003), ('hp', 1800), ('lp', 7500))
    return m, clic


def n4_clave(k):
    f = 392 * (1, Q, N9 / 1, 2 / Q, 1.5 * N9 / 2, 2)[k]
    m, c = _marimba(f, .34, .085, k)
    glide = forma(np.sin(2 * np.pi * np.cumsum(f * (1 - .16 * np.exp(-tt(.2) / .010))) / SR), .001, .045)
    return en_sala(capas(.34, (m, 0), (glide, -5), (c, -13), (sub(f / 2.6, f / 4, .010, .05, .2), -6)), .30, -19, .65, .005, .6, k, .46)


def n4_detalle(k):
    m, c = _marimba(784 * (1, .75, N9 / 1.5, Q / 1.3348)[k], .14, .028, 10 + k, .1)
    return en_sala(capas(.14, (m, 0), (c, -9)), .2, -21, .6, .004, .5, k, .22)


def n4_acento(k):
    # las tres alturas de la pila: tres notas que suben en 90 ms; la primera cae en la palabra
    escal, y = ((1, Q, 2), (Q / 2 * 1.0, 1, Q), (1, N9, 2))[k], []
    for j, r in enumerate(escal):
        m, c = _marimba(392 * r, .9, .16 + .05 * j, 20 + 3 * k + j, .22)
        y += [(m, (-1, -3, -4)[j], .045 * j, (0, -.35, .35)[j]), (c, -14, .045 * j)]
    brillo = modos((1568, 2352, 3136, 4704), (.34, .28, .2, .1), (1, .6, .45, .2), .9, excitador(3, .1), k, 11)
    return en_sala(capas(.95, *y, (saturar(sub(120, 49, .035, .20, .7, .15), 6), -2), (brillo, -16, .09)), .8, -16, .7, .009, 1, k, 1.25)


def n4_paso(k):
    dur = (.42, .48, .38)[k]
    a = curva(dur, (0, 0), (.55, 1), (1, 0)) ** 2.2
    y = aire(dur, curva(dur, (0, 700), (.55, (3000, 2500, 3500)[k]), (1, 1500)), .9, a, 500 + k, .95)
    res = aire(dur, curva(dur, (0, 588), (.55, 1176), (1, 784)), .16, a, 510 + k, .6)
    return en_sala(capas(dur, (y, 0), (res, -10)), .3, -18, .7, .005, .7, k, dur + .16)


def n4_cierre(k):
    m, c = _marimba(784 * (1, .75)[k], .6, .19, 40 + k, .15)
    m2, _ = _marimba(392 * (1, .75)[k], .6, .16, 42 + k, .15)
    return en_sala(capas(.6, (m, -3), (m2, -2, .0), (c, -14)), .8, -15, .65, .009, 1, k, .95)


def n4_subida(k):
    dur, y, t0, paso, j = (1.0, .75)[k], [], 0.0, .17, 0
    while t0 < dur - .03:                                         # toques que se aceleran y suben
        m, c = _marimba(294 * 2 ** (1.25 * t0 / dur), .12, .035, 60 + j, .15)
        y += [(m, -20 + 20 * (t0 / dur) ** .7, t0, (-.4, .4)[j % 2])]
        t0, paso, j = t0 + paso, max(.028, paso * .82), j + 1
    return forma(capas(dur, *y, (aire(dur, curva(dur, (0, 900), (1, 6500)), 1.1, np.linspace(0, 1, n_(dur)) ** 2.8, 520 + k, 1), -5)), .01, sale=.012)


# ============================================================================ 5 · Bloque: piedra y metal, el que pega
def _piedra(semilla, f=87.31, tau=.09, dur=.45):
    r = azar('piedra', semilla)
    m = modos([f * q * r.uniform(.985, 1.015) for q in (1, 1.51, 2.34, 3.62, 5.1, 7.4)], [tau, tau * .8, tau * .5, tau * .32, tau * .2, tau * .12], (1, .75, .5, .34, .2, .12), dur, excitador(1.6, .45, semilla), semilla, 4)
    z = eq(forma(ruido(.07, semilla, .3), .0002, .010), ('lp', 2600, .8), ('hp', 140))
    pico = eq(forma(ruido(.02, f'p{semilla}', .2), .0001, .0022), ('hp', 2200), ('pk', 3600, 1.4, 6))
    return m, z, pico


def n5_clave(k):
    m, z, p = _piedra(k, 87.31 * (1, Q / 1.3348, 1.12, .89, 1.26, 1)[k], (.085, .075, .08, .095, .07, .09)[k])
    roca = eq(forma(ruido(.12, 25 + k, .5), .0003, .021), ('hp', 380), ('pk', 760 + 60 * k, 1.1, 7), ('lp', 3600))
    y = saturar(capas(.42, (m, -3), (z, -2), (roca, 0), (p, -7), (sub(130, 58, .016, .07, .3, .2), -5)), 8)
    return en_sala(y, .28, -18, .35, .005, .7, k, .5)


def n5_detalle(k):
    m, z, p = _piedra(20 + k, 174.6 * (1, 1.12, .89, 1.33)[k], .035, .18)
    return en_sala(capas(.18, (m, 0), (z, -6), (p, -9)), .2, -20, .4, .004, .6, k, .26)


def n5_acento(k):
    dur = 1.35
    m, z, p = _piedra(40 + k, 87.31, .16, .8)
    golpe = saturar(capas(dur, (sub((165, 150, 180)[k], 43.65, .045, .34, dur, .22), 0), (m, -3), (z, -4), (eq(forma(ruido(.3, 44 + k, .8), .0004, .060), ('hp', 260), ('pk', 700, .9, 5), ('lp', 2600)), -1), (p, -5)), 10)
    metal = modos([f * (1, 1.03, .97)[k] for f in (612, 987, 1483, 2210, 3170, 4380)], (.42, .36, .27, .2, .13, .08), (1, .8, .7, .5, .35, .2), dur, excitador(1, .7, k), k, 7)
    return en_sala(capas(dur, (golpe, 0), (metal, -14)), 1.5, -15, .30, .014, 1.4, k, 1.75)


def n5_paso(k):
    dur = (.62, .55, .7)[k]
    a = curva(dur, (0, 0), (.6, 1), (.75, .4), (1, 0)) ** 1.8
    y = capas(dur, (aire(dur, curva(dur, (0, 150), (.6, (1100, 1400, 900)[k]), (1, 240)), 1.6, a, 600 + k, .9, .4), 0), (aire(dur, curva(dur, (0, 60), (.6, 130), (1, 55)), .8, a, 610 + k, .3), -3),
              (aire(dur, curva(dur, (0, 900), (.6, 3800), (1, 1200)), 1, a ** 1.6, 620 + k, 1), -10))
    return en_sala(saturar(y, 3), .6, -17, .4, .008, 1, k, dur + .25)


def n5_cierre(k):
    m, z, p = _piedra(60 + k, 87.31 * (1, .75)[k], .12, .6)
    return en_sala(saturar(capas(.7, (m, 0), (z, 0), (p, -8), (sub(95, 43.65, .05, .24, .7, .1), -3)), 8), 1.1, -15, .3, .012, 1.2, k, 1.1)


def n5_subida(k):
    dur = (1.4, 1.0)[k]
    p = np.linspace(0, 1, n_(dur))
    trem = .55 + .45 * np.sin(2 * np.pi * np.cumsum(6 + 22 * p ** 2) / SR)
    y = capas(dur, (aire(dur, curva(dur, (0, 90), (1, 2600)), 1.5, p ** 2, 630 + k, .9, .3) * trem, 0), (np.sin(2 * np.pi * np.cumsum(43.65 * (1 + p ** 2)) / SR) * p ** 1.5, -3),
              (aire(dur, curva(dur, (0, 1500), (1, 8000)), 1, p ** 3.5, 640 + k, 1), -7))
    return forma(saturar(y, 4), .05, sale=.010)


# ============================================================================ 6 · Papel: lápiz, hoja y campanita
def _lapiz(dur, semilla, veces=1):
    r = azar('lapiz', semilla)
    t = tt(dur)
    fibra = np.interp(t, np.arange(0, dur + .01, .0021), r.random(int((dur + .01) / .0021) + 1) ** 1.8)
    pasa = np.abs(np.sin(np.pi * veces * t / dur)) ** .7
    z = aire(dur, 3300 + 1500 * pasa, 1.5, pasa, semilla, .5)
    return z * (.25 + fibra) + modos((410, 890), (.02, .01), (1, .4), dur, excitador(8, .9, semilla), semilla) * 0


def _mesa(semilla, f=160):
    r = azar('mesa', semilla)
    return capas(.14, (modos([f * q * r.uniform(.97, 1.03) for q in (1, 1.9, 3.2, 11.5, 18)], (.028, .018, .010, .006, .004), (1, .6, .35, .28, .16), .14, excitador(1.6, .3, semilla), semilla), 0),
                 (eq(forma(ruido(.02, semilla, .3), .0002, .0025), ('hp', 1500), ('lp', 6000)), -10))


def n6_clave(k):
    hoja = real(HOJA / f'PAPEL_PAGINA - Pagina {(1, 2, 3, 4, 5, 6)[k]}.wav', dur=.11, factor=(1, 1.08, .94, 1.05, 1, .92)[k])
    raya = _lapiz((.07, .09, .06, .08, .1, .07)[k], 700 + k)
    return en_sala(capas(.26, (_mesa(k, (168, 150, 182, 158, 175, 143)[k]), 0), (eq(hoja, ('hp', 500), ('hs', 6000, .7, 2)), -4), (raya, -9, .012)), .25, -18, .55, .005, .6, k, .36)


def n6_detalle(k):
    return en_sala(capas(.14, (_lapiz((.06, .075, .05, .07)[k], 720 + k), 0), (_mesa(20 + k, 210 + 18 * k), -5)), .18, -21, .55, .004, .5, k, .2)


def n6_acento(k):
    dur = 1.15
    hoja = real(HOJA / f'PAPEL_PAGINA - Pagina {(1, 3, 4)[k]}.wav', dur=.34)
    f = 1046.5 * (1, Q / 2 * 1.0, N9 / 1)[k]
    camp = modos((f, f * 2.0, f * 2.98, f * Q, f * 5.2), (.5, .3, .15, .42, .06), (1, .3, .16, .35, .08), dur, excitador(1.6, .15, k), k, 5)
    sello = capas(.3, (_mesa(30 + k, 128), 0), (sub(150, 78, .02, .06, .25, .1), -1))
    return en_sala(capas(dur, (sello, 0), (eq(hoja, ('hp', 350), ('hs', 6500, .7, 2)), -3, .004), (camp, -11)), 1.0, -15, .55, .010, 1, k, 1.4)


def n6_paso(k):
    hoja = real(HOJA / f'PAPEL_PAGINA - Pagina {(2, 1, 4)[k]}.wav', dur=.5, factor=(1, .9, 1.06)[k])
    dur = .55
    a = curva(dur, (0, 0), (.38, 1), (1, 0)) ** 1.6
    return en_sala(capas(dur, (eq(hoja, ('hp', 380), ('hs', 6000, .7, 2)), 0, .06), (aire(dur, curva(dur, (0, 900), (.38, 2600), (1, 1300)), 1.4, a, 730 + k, 1), -6)), .4, -18, .55, .006, .8, k, .75)


def n6_cierre(k):
    f = 1046.5 * (.75, 1)[k]
    camp = modos((f, f * 2, f * 2.98), (.55, .26, .12), (1, .28, .12), 1.0, excitador(1.8, .12, k), 40 + k, 5)
    return en_sala(capas(1.0, (_mesa(40 + k, 150), -3), (camp, -7), (_lapiz(.09, 740 + k), -10, .02)), 1.1, -14, .55, .010, 1, k, 1.25)


def n6_subida(k):
    dur, y, t0, paso, j = (.95, .7)[k], [], 0.0, .14, 0
    while t0 < dur - .03:                                         # las hojas pasan cada vez más deprisa
        h = real(HOJA / f'PAPEL_PAGINA - Pagina {1 + j % 6}.wav', dur=.09, factor=1 + .25 * t0 / dur)
        y += [(eq(h, ('hp', 600)), -16 + 16 * (t0 / dur) ** .8, t0, (-.3, .3)[j % 2])]
        t0, paso, j = t0 + paso, max(.024, paso * .84), j + 1
    return forma(capas(dur, *y, (aire(dur, curva(dur, (0, 1200), (1, 5200)), 1.3, np.linspace(0, 1, n_(dur)) ** 2.6, 750 + k, 1), -6)), .01, sale=.012)


# ============================================================================ 7 · Sello: máquina y goma, corte seco sin cola
def _sello(semilla, f=108, fuerte=1.0):
    r = azar('sello', semilla)
    tecla = modos([q * r.uniform(.96, 1.04) for q in (2350, 3720, 5600)], (.009, .006, .004), (1, .7, .45), .05, excitador(.35, .8, semilla), semilla)
    goma = modos([f * q for q in (1, 1.63, 2.5, 4.1)], (.034 * fuerte, .024, .015, .009), (1, .7, .45, .25), .16, excitador(1.8, .4, semilla), semilla, 2)
    papel = eq(forma(ruido(.03, semilla, .3), .0002, .0065), ('hp', 350), ('pk', 950, 1, 6), ('lp', 4200))
    return capas(.2, (tecla, -6), (goma, 0, .011), (papel, -4, .010))


def n7_clave(k):
    y = saturar(_sello(k, (108, 98, 118, 104, 92, 112)[k]), 5)
    return en_sala(y, .09, -20, .5, .002, .3, k, .2)


def n7_detalle(k):
    y = capas(.08, (modos((2500 + 260 * k, 4100, 6200), (.008, .005, .003), (1, .6, .4), .06, excitador(.3, .8, k), k), 0), (modos((240 + 20 * k, 420), (.012, .008), (1, .5), .06, excitador(1, .3, k), k), -4))
    return en_sala(y, .07, -22, .5, .002, .3, k, .12)


def n7_acento(k):
    piso = saturar(capas(.34, (sub((140, 128, 150)[k], (62, 58, 65)[k], .018, .085, .34, .25), 0), (_sello(20 + k, 86, 1.4), -2),
                         (eq(forma(ruido(.12, 24 + k, .6), .0003, .026), ('hp', 180), ('pk', 700, .8, 6), ('lp', 3600)), 0)), 11)
    palma = eq(forma(ruido(.09, 27 + k, .8), .0002, .017), ('hp', 800), ('pk', 1800, 1.2, 6), ('lp', 7500))
    return forma(en_sala(capas(.36, (piso, 0), (palma, -4, .004)), .14, -15, .5, .002, .4, k, .40), .0003, sale=.05)


def n7_paso(k):
    dur = (.30, .26, .34)[k]
    a = np.concatenate((np.linspace(0, 1, n_(dur * .66)) ** 3.5, np.exp(-np.arange(n_(dur) - n_(dur * .66)) / n_(.014))))
    lat = aire(dur, curva(dur, (0, 350), (.66, (3600, 4300, 3000)[k]), (1, 1800)), 1.3, a, 800 + k, .7)
    obt = real(REALES / 'Shutter' / ('Shuter 11.wav', 'Shuter 13.wav', 'Shuter 11.wav')[k], dur=.09, factor=(1, 1, .9)[k])
    return forma(capas(dur + .05, (lat, 0), (eq(obt, ('hp', 300)), -4, dur * .66 - .004), (_sello(40 + k, 120), -7, dur * .66 - .012)), .001, sale=.03)


def n7_cierre(k):
    y = capas(.36, (_sello(50 + k, 104), -5), (_sello(54 + k, 82, 1.3), 0, (.115, .095)[k]))
    return en_sala(saturar(y, 6), .10, -19, .5, .002, .3, k, .38)


def n7_subida(k):
    dur, y, t0, j = (.84, .6)[k], [], 0.0, 0
    paso = dur / (8, 6)[k]
    while t0 < dur - .02:                                         # redoble seco, parejo, que crece
        y += [(_sello(60 + j, 96 + 5 * j), -20 + 18 * (t0 / dur), t0)]
        t0, j = t0 + paso, j + 1
    return forma(capas(dur, *y, (aire(dur, curva(dur, (0, 300), (1, 3200)), 1.3, np.linspace(0, 1, n_(dur)) ** 2.4, 810 + k, .7), -8)), .001, sale=.008)


# ============================================================================ 8 · Ámbar: kalimba y campana cálida
def _kalimba(f, dur, tau, semilla=0):
    lengua = modos((f, f * 2.0, f * 5.6, f * 10.4), (tau, tau * .35, tau * .10, tau * .05), (1, .13, .13, .05), dur, excitador(3.2, .06, semilla), semilla, 4)
    dedo = eq(forma(ruido(.04, semilla, .3), .0006, .005), ('lp', 1900), ('hp', 250))
    caja = modos((172, 318), (.05, .03), (1, .5), .2, excitador(4, .15, semilla), semilla)
    return lengua, dedo, caja


def n8_clave(k):
    f = 349.23 * (1, Q, N9, 2, .75, Q * 1.12246)[k]
    le, d, c = _kalimba(f, .75, .26, k)
    return en_sala(eq(capas(.75, (le, 0), (d, -12), (c, -11)), ('lp', 6500, .6)), .8, -15, .40, .010, 1, k, 1.05)


def n8_detalle(k):
    le, d, c = _kalimba(698.46 * (1, .75, N9 / 1.5, 1.12246)[k], .3, .075, 10 + k)
    return en_sala(eq(capas(.3, (le, 0), (d, -7), (c, -9)), ('lp', 5500, .6)), .5, -18, .4, .008, .8, k, .5)


def n8_acento(k):
    dur, r = 1.5, ((1, 2), (.75, 1.5), (1, Q))[k]
    y = []
    for j, q in enumerate(r):
        le, d, c = _kalimba(349.23 * q, dur, .55, 20 + 2 * k + j)
        y += [(le, -1 - 3 * j, .018 * j, (-.25, .3)[j]), (d, -14, .018 * j), (c, -9, .018 * j)]
    f = 174.61 * r[0]
    camp = modos((f, f * 2, f * 2.76, f * 4.07, f * 5.4), (.8, .6, .34, .2, .1), (1, .6, .22, .13, .06), dur, excitador(7, .04, k), 30 + k, 8)
    return en_sala(eq(capas(dur, *y, (camp, -5)), ('lp', 6000, .6)), 1.6, -13, .38, .014, 1.3, k, 1.9)


def n8_paso(k):
    dur = (.75, .85, .68)[k]
    a = curva(dur, (0, 0), (.5, 1), (1, 0)) ** 1.7
    return en_sala(capas(dur, (aire(dur, curva(dur, (0, 420), (.5, (1150, 950, 1350)[k]), (1, 520)), 1.3, a, 900 + k, 1, .5), 0), (aire(dur, 260, .8, a, 910 + k, .5), -8)), .8, -15, .35, .010, 1, k, dur + .3)


def n8_cierre(k):
    y = []
    for j, q in enumerate(((Q, 1), (1, .75))[k]):
        le, d, c = _kalimba(349.23 * q, 1.0, .38, 40 + 2 * k + j)
        y += [(le, -2 * (1 - j) - 1, .13 * j, (.25, -.2)[j]), (d, -14, .13 * j), (c, -12, .13 * j)]
    return en_sala(eq(capas(1.2, *y), ('lp', 6000, .6)), 1.3, -14, .4, .012, 1.2, k, 1.45)


def n8_subida(k):
    dur = (1.4, 1.0)[k]
    f = 174.61
    c = modos((f, f * 2, f * 2 * Q, f * 4, f * 4 * N9), (.9, .8, .6, .5, .4), (1, .8, .5, .35, .2), 1.9, excitador(8, .05), k, 9)
    y = alreves(en_sala(c, 1.7, -3, .35, .01, 1.4, k, 2.4))[:, -n_(dur):] * np.linspace(0, 1, n_(dur)) ** 1.3
    return forma(eq(capas(dur, (y, 0), (aire(dur, curva(dur, (0, 400), (1, 2200)), 1.2, np.linspace(0, 1, n_(dur)) ** 2.4, 920 + k, 1), -9)), ('lp', 6500)), .07, sale=.022)


# ============================================================================ 9 · Cine: obturador suave, piano grave y sala oscura
def n9_clave(k):
    obt = eq(real(REALES / 'Shutter' / ('Shuter 11.wav', 'Shuter 13.wav')[k % 2], dur=.07, factor=(1, 1, .92, 1.08, .95, 1.05)[k]), ('hp', 350), ('lp', 5200, .7))
    c, fi, m = _piano(220 * (1, Q, 2, N9, .75, Q * 1.12246)[k], .75, .26, .12, 60 + k)
    return en_sala(capas(.75, (c, 0), (fi, -11), (m, -14), (obt, -9)), 1.0, -14, .28, .012, 1.2, k, 1.05)


def n9_detalle(k):
    grano = eq(forma(ruido(.05, 940 + k, .5), .0008, .007), ('hp', 700), ('pk', 1500 + 200 * k, 1.2, 5), ('lp', 4500))
    return en_sala(capas(.16, (grano, 0), (modos((196 + 20 * k, 380), (.02, .012), (1, .5), .12, excitador(3, .15, k), k), -2)), .5, -17, .3, .008, .9, k, .4)


def n9_acento(k):
    dur, y = 1.6, []
    for j, q in enumerate(((.5, 1, 2 * Q), (.5, 2, 2 * N9), (.75, Q, 4))[k]):
        c, fi, m = _piano(110 * q, dur, .75 - .1 * j, .14, 80 + 3 * k + j)
        y += [(c, (-3, 0, -2)[j], .008 * j, (0, -.3, .35)[j]), (fi, -11, .008 * j), (m, -11, .008 * j)]
    return en_sala(capas(dur, *y, (sub(75, 41, .06, .3, 1.0, .08), -9), (aire(1.2, curva(1.2, (0, 900), (1, 350)), 1.4, curva(1.2, (0, 0), (.12, 1), (1, 0)), 950 + k, 1), -21)), 2.0, -11, .25, .018, 1.6, k, 2.1)


def n9_paso(k):
    dur = (.95, 1.05, .85)[k]
    a = curva(dur, (0, 0), (.52, 1), (1, 0)) ** 1.9
    return en_sala(capas(dur, (aire(dur, curva(dur, (0, 260), (.52, (900, 750, 1050)[k]), (1, 300)), 1.7, a, 960 + k, 1, .4), 0), (aire(dur, curva(dur, (0, 70), (.52, 140), (1, 70)), .9, a, 970 + k, .4), -5)), 1.1, -14, .28, .012, 1.4, k, dur + .35)


def n9_cierre(k):
    y = []
    for j, q in enumerate(((2, 2 * Q), (Q, 2 * N9))[k]):
        c, fi, m = _piano(220 * q, 1.3, .5, .1, 100 + 2 * k + j)
        y += [(c, -2 * j, .02 * j, (-.25, .3)[j]), (fi, -12, .02 * j)]
    return en_sala(capas(1.3, *y), 1.9, -11, .28, .016, 1.5, k, 1.65)


def n9_subida(k):
    dur = (1.5, 1.1)[k]
    c = capas(1.9, *[(_piano(110 * q, 1.9, .9, .06, 110 + j)[0], -2 * j, 0, p) for j, (q, p) in enumerate(((.5, 0), (1, -.3), (Q, .3)))])
    y = alreves(en_sala(c, 2.0, -2, .28, .012, 1.6, k, 2.6))[:, -n_(dur):] * np.linspace(0, 1, n_(dur)) ** 1.4
    return forma(capas(dur, (y, 0), (aire(dur, curva(dur, (0, 160), (1, 1100)), 1.6, np.linspace(0, 1, n_(dur)) ** 2.4, 980 + k, 1, .3), -7)), .08, sale=.022)


TOMAS = {'clave': 6, 'detalle': 4, 'acento': 3, 'paso': 3, 'cierre': 2, 'subida': 2}
TOMAS_DE = {(2, 'detalle'): 8}
MATERIAL = {1: 'tubo de neón: contacto, arco de 120 Hz y vidrio', 2: 'piano con sordina de fieltro y seda', 3: 'chasquido de dedos, vidrio que se rompe y látigo',
            4: 'marimba de goma, limpia, en tres alturas', 5: 'bloque de piedra con sub y metal', 6: 'lápiz, hoja de papel real y campanita', 7: 'sello de goma y máquina, seco, sin cola',
            8: 'kalimba y campana cálida', 9: 'piano grave, obturador suave y sala oscura'}


def recetas():
    """[(estilo, papel, toma, función)] de todo lo que se hornea."""
    g = globals()
    lista = [(n, p, k, g[f'n{n}_{p}']) for n in range(1, 10) for p, tomas in TOMAS.items() for k in range(TOMAS_DE.get((n, p), tomas))]
    return lista + [(1, 'trazo', k, n1_trazo) for k in range(5)]
