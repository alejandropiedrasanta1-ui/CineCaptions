# CineCaptions · By Cinema Productions
# 4_diseno/sonidos_estilos/gestos.py — lo que HACE cada motion de la Edición PRO y de «Motions completo», en sonido (v6.14). Los hornea construir.py.
"""Un gesto = lo que se ve: la barra que crece y clava, el contador que rueda y para, la tarjeta que cae, el emoji que rebota (con sus tres
contactos donde los da la animación, medidos en los clips: 0 · 0,20 · 0,47 s). `SYNC` dice qué punto del sonido cae en el cuadro del motion:
'ataque' (empieza con él), 'pico' (pasa por él) o 'fin' (termina en él: lo que crece o rueda hasta clavar)."""
import numpy as np

from dsp import (BIBLIO, REALES, SR, aire, alreves, azar, capas, chispas, curva, db, en_sala, eq, excitador, forma, modos, n_, real, ruido, saturar, sub,
                 tt, zumbido)
from juegos import HOJA, K, Q, _chasquido, _lapiz, _marimba, _mesa, _piedra, _vidrio, n1_acento

R = REALES


def _pasa(dur, fc, donde, semilla, ancho=1.1, estereo=.95, filo=2.0, cuerpo=True):
    a = curva(dur, (0, 0), (donde, 1), (1, 0)) ** filo
    y = aire(dur, curva(dur, (0, fc[0]), (donde, fc[1]), (1, fc[2])), ancho, a, semilla, estereo)
    return capas(dur, (y, 0), (aire(dur, curva(dur, (0, fc[0] / 3), (donde, fc[1] / 6), (1, fc[2] / 3)), 1, a, f'{semilla}b', .5), -9)) if cuerpo else y


def desliza(k):
    d = (.32, .28, .36)[k]
    return en_sala(_pasa(d, ((600, 2900, 1500), (700, 3600, 1700), (500, 2300, 1200))[k], .5, 1000 + k), .25, -19, .6, .005, .6, k, d + .12)


def desliza_grande(k):
    d = (.62, .7)[k]
    y = capas(d, (_pasa(d, ((260, 2200, 700), (220, 1700, 500))[k], .56, 1010 + k, 1.5, 1, 1.8), 0), (aire(d, curva(d, (0, 70), (.56, 150), (1, 60)), .9, curva(d, (0, 0), (.56, 1), (1, 0)) ** 1.8, 1015 + k, .4), -6))
    return en_sala(y, .6, -16, .5, .008, 1, k, d + .25)


def sale(k):
    d = (.34, .3)[k]
    return en_sala(_pasa(d, ((2600, 1900, 500), (3000, 2100, 650))[k], .3, 1020 + k, 1.0, 1, 1.7, False), .3, -18, .55, .005, .7, k, d + .14)


def pop(k):
    f = (520, 610, 455, 690)[k]
    t = tt(.16)
    cuerpo = forma(np.sin(2 * np.pi * np.cumsum(f * (1 + .55 * (1 - np.exp(-t / .014)))) / SR), .0012, .030)
    y = capas(.18, (cuerpo, 0), (eq(real(K / f'pop_interface_drop_00{k + 1}.wav', dur=.09), ('hp', 300)), -7), (eq(forma(ruido(.02, 1030 + k), .0002, .002), ('hp', 2500)), -14))
    return en_sala(y, .18, -20, .6, .003, .5, k, .24)


def rebote(k):
    f0, y = (330, 370, 294, 415)[k], []
    for j, (t0, g, m) in enumerate(((0, 0, 1.0), (.20, -8, .84), (.47, -15, .92))):         # salta · aterriza · se asienta
        t = tt(.14)
        giro = f0 * m * ((1 + .75 * t / .14) if j == 0 else (1.35 - .35 * np.exp(-t / .02)))
        goma = forma(np.sin(2 * np.pi * np.cumsum(giro) / SR) + .25 * np.sin(4 * np.pi * np.cumsum(giro) / SR), .002, .042 if j == 0 else .022)
        y += [(goma, g, t0), (_mesa(1040 + 3 * k + j, 210 * m), g - 6, t0)]
    y.append((_pasa(.2, (700, 2600, 1800), .4, 1050 + k, 1, .9, 2, False), -13))
    return en_sala(capas(.64, *y), .22, -19, .6, .004, .6, k, .72)


def rebote_fino(k):                                                  # el mismo rebote en una cuenta de vidrio: para los estilos elegantes
    f, y = (1174.7, 987.8, 1318.5)[k], []
    for j, (t0, g) in enumerate(((0, 0), (.20, -9), (.47, -16))):
        y += [(modos((f, f * 2.41, f * 4.2), (.075, .03, .015), (1, .3, .12), .25, excitador(1.6, .12, k + j), 1060 + 3 * k + j, 4), g, t0), (_mesa(1070 + 3 * k + j, 260), g - 9, t0)]
    return en_sala(eq(capas(.72, *y), ('lp', 7000)), .6, -15, .5, .008, .9, k, .95)


def tarjeta(k):
    d = .14
    cae = _pasa(d, ((900, 2100, 2600), (800, 1800, 2300), (1000, 2500, 3000))[k], .86, 1080 + k, 1.1, .8, 2.4)
    canto = real(HOJA / f'PAPEL_PAGINA - Pagina {(5, 6, 2)[k]}.wav', dur=.12)
    y = capas(.40, (cae, -9), (_mesa(1090 + k, (150, 168, 138)[k]), 0, d - .012), (eq(canto, ('hp', 420)), -6, d - .014), (sub(170, 92, .015, .035, .15), -4, d - .012))
    return en_sala(y, .22, -18, .5, .004, .6, k, .46)


def barra(k):
    d = (.35, .60, 1.0)[k]                                           # crece y clava: el «tac» es el último cuadro
    p = 1 - (1 - np.linspace(0, 1, n_(d))) ** 2.2
    tono = np.sin(2 * np.pi * np.cumsum(220 * 2 ** (1.0 * p)) / SR) + .3 * np.sin(4 * np.pi * np.cumsum(220 * 2 ** (1.0 * p)) / SR)
    a = np.minimum(1, np.linspace(0, 1, n_(d)) * 8) * (.35 + .65 * p)
    m, c = _marimba(523.25, .30, .06, 1100 + k)
    y = capas(d + .3, (eq(tono * a, ('hp', 200), ('lp', 2600)), -10), (aire(d, 900 + 3200 * p, .8, a, 1105 + k, .9), -4), (m, 0, d), (c, -9, d), (real(K / 'click_kenneyaudio_switch7.wav', dur=.03), -7, d))
    return en_sala(y, .25, -19, .6, .004, .6, k, d + .36)


def contador(k):
    d, y = (.5, .9, 1.4)[k], []                                      # los números ruedan cada vez más despacio y clavan
    n = (13, 21, 30)[k]
    ts = d * np.linspace(0, 1, n) ** 1.8
    for j, t0 in enumerate(ts[:-1]):
        tic = capas(.03, (modos((1900 + 40 * (j % 3), 3300), (.004, .0025), (1, .5), .03, excitador(.4, .5, j), 1110 + j), 0), (modos((430,), (.006,), (1,), .03, excitador(1, .3, j), j), -8))
        y.append((tic, -12 + 4 * j / n, t0, .25 * (-1) ** j))
    m, c = _marimba(587.33, .5, .11, 1120 + k)
    clava = saturar(capas(.2, (_mesa(1125 + k, 170), 0), (sub(180, 90, .012, .04, .15), -3)), 4)
    y += [(clava, 0, d), (m, -5, d), (c, -10, d)]
    return en_sala(capas(d + .5, *y), .4, -17, .6, .006, .8, k, d + .6)


def tecleo(k):
    d, y, r, t0, j = (.6, 1.2)[k], [], azar('tecleo', k), 0.0, 0
    while t0 < d:
        t = capas(.05, (modos((1500 * r.uniform(.85, 1.2), 2900 * r.uniform(.9, 1.1)), (.006, .004), (1, .6), .04, excitador(.8, .6, j), j), 0), (modos((260 * r.uniform(.9, 1.1), 510), (.010, .006), (1, .4), .05, excitador(1.5, .3, j), j), -3),
                  (real(K / f'click_kenneyaudio_click{1 + j % 5}.wav', dur=.03), -8))
        y.append((t, -6 * r.random(), t0, r.uniform(-.3, .3)))
        t0, j = t0 + r.uniform(.052, .098), j + 1
    return en_sala(capas(d + .1, *y), .14, -20, .5, .003, .4, k, d + .16)


def clic(k):
    y = capas(.09, (real(K / f'click_kenneyaudio_{("mouseclick1", "click3", "switch12")[k]}.wav', dur=.06), 0), (modos((340 + 40 * k, 760), (.012, .007), (1, .4), .08, excitador(1.2, .25, k), k), -5))
    return en_sala(y, .1, -22, .6, .002, .4, k, .13)


def interruptor(k):
    y = capas(.16, (real(K / f'click_kenneyaudio_switch{(12, 30)[k]}.wav', dur=.07), 0), (modos((640, 1280 * 1.01), (.03, .014), (1, .3), .12, excitador(1.5, .2, k), k), -5, .028), (sub(260, 150, .01, .02, .08), -7))
    return en_sala(y, .14, -20, .6, .003, .5, k, .2)


def check(k):
    f, y = (659.25, 587.33, 739.99)[k], []
    for j, (q, t0) in enumerate(((1, 0), (Q, .075))):                # dos notas que suben: hecho
        m, c = _marimba(f * q, .4, .08 + .05 * j, 1130 + 2 * k + j, .12)
        y += [(m, -3 + 3 * j, t0), (c, -13, t0)]
    return en_sala(capas(.5, *y), .4, -17, .6, .006, .8, k, .62)


def error(k):
    f, y = (233, 208)[k], []
    for j, t0 in enumerate((0, .10)):
        z = forma(np.tanh(2.2 * np.sin(2 * np.pi * f * (1 - .11 * j) * tt(.13))), .002, .05)
        y += [(eq(z, ('lp', 1800), ('hp', 150)), -2 * (1 - j), t0), (_mesa(1140 + 2 * k + j, 130), -5, t0)]
    return en_sala(capas(.3, *y), .16, -19, .4, .003, .5, k, .36)


def tacha(k):
    d = (.20, .24)[k]                                                # el trazo cruza y se clava
    v = curva(d, (0, .2), (.35, 1), (1, .15))
    raya = _lapiz(d, 1150 + k) * v
    return en_sala(capas(.42, (eq(raya, ('hp', 700)), 0), (_pasa(d, (900, 3200, 1500), .5, 1155 + k, 1, .8), -6), (_mesa(1158 + k, 128), -2, d - .02), (sub(150, 70, .02, .05, .2), -4, d - .02)), .2, -19, .5, .004, .6, k, .46)


def subraya(k):
    return en_sala(eq(_lapiz((.32, .42)[k], 1160 + k), ('hp', 600), ('lp', 7500)), .18, -21, .5, .004, .6, k, (.42, .52)[k])


def sello(k):
    m, z, p = _piedra(1170 + k, 128, .035, .2)
    return en_sala(saturar(capas(.26, (_pasa(.07, (900, 1500, 2200), .9, 1172 + k), -14), (m, 0, .055), (z, -2, .055), (p, -7, .055)), 6), .2, -18, .5, .004, .6, k, .36)


def recorte(k):
    # el recorte de papel entra de golpe y se pega: roce, palmada de papel, mesa (aterriza a 0,17 s de aparecer)
    h = real(HOJA / f'PAPEL_PAGINA - Pagina {(3, 1, 5)[k]}.wav', dur=.2, factor=(1.05, .96, 1)[k])
    return en_sala(capas(.44, (_pasa(.2, (700, 2400, 1500), .6, 1180 + k, 1.2, .9), -8), (eq(h, ('hp', 380), ('hs', 6000, .7, 2)), -2, .055), (_mesa(1185 + k, 145), 0, .165), (eq(h, ('hp', 900)), -9, .165)), .24, -18, .55, .004, .6, k, .5)


def hoja(k):
    h = real(HOJA / f'PAPEL_PAGINA - Pagina {(1, 2, 4, 6)[k]}.wav', dur=.17, factor=(1.06, 1, 1.12, .95)[k])
    return en_sala(capas(.2, (eq(h, ('hp', 450), ('hs', 6500, .7, 2)), 0), (_mesa(1190 + k, 190), -8)), .16, -21, .6, .003, .5, k, .26)


def obturador(k):
    o = real(R / 'Shutter' / ('Shuter 11.wav', 'Shuter 13.wav')[k], dur=.16)
    return en_sala(capas(.22, (eq(o, ('hp', 200)), 0), (_mesa(1200 + k, 175), -7)), .16, -20, .6, .003, .5, k, .3)


def enfoque(k):
    y = []
    for j, t0 in enumerate((0, .085)):                               # la cámara engancha el foco: dos tonos limpios y su motor
        y.append((forma(np.sin(2 * np.pi * (2093, 1864.7)[k] * tt(.045)), .002, dur=.045, sale=.012), -3, t0))
    return en_sala(capas(.22, *y, (aire(.12, 1500, .5, curva(.12, (0, 0), (.4, 1), (1, 0)), 1210 + k, .5), -11)), .14, -20, .5, .003, .5, k, .26)


def rec(k):
    t = forma(np.sin(2 * np.pi * (1046.5, 932.3)[k] * tt(.12)), .003, dur=.12, sale=.03)
    return en_sala(capas(.2, (t, -3), (real(K / 'click_kenneyaudio_switch12.wav', dur=.04), -5)), .16, -20, .5, .003, .5, k, .26)


def neon(k):
    return n1_acento(k)[:, :n_(1.0)]


def cambio(k):
    # de rojo a verde: la corriente sube de tono y engancha
    d = .35
    f = curva(d, (0, 110), (1, 220))
    z = eq(zumbido(d, f, 40, .7, .8, 1220 + k), ('hp', 250), ('lp', 4200)) * curva(d, (0, .1), (1, 1))
    m, c = _marimba((783.99, 880)[k], .5, .13, 1225 + k)
    return en_sala(capas(d + .5, (z, -8), (_pasa(d, (600, 3600, 4200), .95, 1228 + k, 1, .9), -7), (m, 0, d), (c, -10, d), (real(K / 'click_kenneyaudio_switch30.wav', dur=.05), -6, d)), .4, -17, .6, .006, .8, k, d + .6)


def avion(k):
    d = (.95, .85)[k]                                                # cruza con aleteo y se posa a los 0,87 s
    a = curva(d, (0, 0), (.24, 1), (.7, .45), (1, 0)) ** 1.4
    alea = .72 + .28 * np.sin(2 * np.pi * np.cumsum(curva(d, (0, 34), (1, 14))) / SR)
    v = aire(d, curva(d, (0, 900), (.24, 3400), (1, 1300)), 1.0, a, 1230 + k, 1) * alea
    pan = np.linspace(-.7, .7, n_(d)) * (1 if k == 0 else -1)
    v = v * np.vstack((np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2))) * 1.4
    h = real(HOJA / 'PAPEL_PAGINA - Pagina 5.wav', dur=.1)
    return en_sala(capas(d + .15, (v, 0), (eq(h, ('hp', 700)), -10, .87 if k == 0 else .80)), .4, -18, .6, .006, .8, k, d + .3)


def alfiler(k):
    t = tt(.16)
    cae = forma(np.sin(2 * np.pi * np.cumsum(1500 * np.exp(-t / .11) + 300) / SR), .004, .09)
    m, c = _marimba((392, 440)[k], .3, .05, 1240 + k)
    return en_sala(capas(.5, (cae, -13), (m, 0, .15), (c, -6, .15), (_mesa(1245 + k, 180), -2, .15)), .25, -18, .6, .004, .6, k, .56)


def aviso(k):
    f, y = (880, 783.99)[k], []
    for j, (q, t0) in enumerate(((1, 0), (4 / 3, .11))):
        y.append((modos((f * q, f * q * 2.0, f * q * 3.01, f * q * 5.4), (.22, .12, .05, .02), (1, .3, .12, .05), .7, excitador(1.6, .1, j), 1250 + 2 * k + j, 5), -2 * (1 - j), t0))
    return en_sala(capas(.8, *y), .6, -16, .6, .007, .9, k, .95)


def mensaje(k):
    f = (620, 540, 700)[k]
    t = tt(.12)
    z = forma(np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * t / .12)) / SR), .002, .032)
    return en_sala(capas(.2, (z, 0), (eq(real(K / f'pop_interface_pluck_00{1 + k % 2}.wav', dur=.1), ('hp', 300)), -8), (_mesa(1260 + k, 240), -10)), .2, -19, .6, .004, .6, k, .28)


def ruleta(k):
    d, y = 1.05, []                                                  # gira y frena; para en su sector
    for j, t0 in enumerate(d * np.linspace(0, .93, 17) ** 1.9):
        y.append((capas(.04, (modos((1250, 2350), (.007, .004), (1, .6), .04, excitador(.6, .5, j), 1270 + j), 0), (modos((330,), (.010,), (1,), .04, excitador(1.4, .3), j), -5)), -9 + 5 * j / 16, t0, .3 * (-1) ** j))
    m, c = _marimba(523.25, .5, .12, 1280)
    return en_sala(capas(d + .5, *y, (_pasa(d, (400, 1600, 500), .25, 1281, 1.2, 1, 1.4), -12), (m, 0, d), (c, -9, d)), .35, -17, .55, .006, .8, k, d + .55)


def abanico(k):
    y = [(eq(real(HOJA / f'PAPEL_PAGINA - Pagina {1 + (j * 2 + k) % 6}.wav', dur=.09, factor=1 + .05 * j), ('hp', 500)), -4 + j, .08 * j, -.4 + .2 * j) for j in range(5)]
    return en_sala(capas(.55, *y, (_mesa(1290 + k, 160), -5, .32)), .22, -18, .55, .004, .6, k, .6)


def ruta(k):
    d = .8                                                           # la línea se dibuja sola: 0,8 s
    a = curva(d, (0, 0), (.1, 1), (.8, .7), (1, 0))
    r = azar('ruta', k)
    grano = np.interp(tt(d), np.arange(0, d + .02, .006), r.uniform(.4, 1, int((d + .02) / .006) + 1))
    p = np.linspace(0, 1, n_(d))
    tono = np.sin(2 * np.pi * np.cumsum((330, 294)[k] * 2 ** (.8 * p)) / SR) * a
    return en_sala(capas(d, (aire(d, 1400 + 1800 * p, .7, a, 1300 + k, .9) * grano, 0), (tono, -13)), .3, -18, .55, .005, .7, k, d + .15)


def persianas(k):
    y = [(_pasa(.12, (900, 3000 + 250 * j, 1500), .5, 1310 + 8 * k + j, .9, .8, 2, False), -6 + j, .042 * j, -.5 + .17 * j) for j in range(6)]
    return en_sala(capas(.42, *y, (_mesa(1320 + k, 150), -4, .26)), .22, -18, .55, .004, .6, k, .46)


def escena(k):
    d = (.7, .62)[k]
    t0 = d * .62
    y = capas(d + .6, (_pasa(d, ((200, 1900, 600), (240, 2300, 700))[k], .62, 1330 + k, 1.6, 1, 1.8), -2), (saturar(sub((105, 95)[k], 46, .04, .19, .6, .2), 6), 0, t0), (_mesa(1335 + k, 120), -7, t0))
    return en_sala(y, .8, -16, .45, .010, 1.1, k, d + .75)


def golpe(k):
    m, z, p = _piedra(1340 + k, 98, .10, .5)
    y = saturar(capas(.8, (sub((140, 128)[k], 48, .035, .2, .7, .2), 0), (m, -3), (z, -1), (p, -6), (_chasquido(1345 + k), -8)), 8)
    return en_sala(y, .8, -16, .45, .008, 1, k, 1.05)


def golpe_cine(k):
    """El golpe grande del carácter «Cine»: sub en la, cuerpo de piedra y una sala grande (redondo · hondo · seco). Sin material de ningún estilo: va
    DEBAJO de su acento, afinado a su nota."""
    d = (1.9, 2.3, 1.5)[k]
    m, z, p = _piedra(f'cine{k}', 110 * (1, .75, 1)[k], .16, .9)
    cuerpo = saturar(capas(d, (sub((175, 150, 200)[k], (55, 41.2, 55)[k], .045, (.40, .55, .30)[k], d, .25), 0), (m, -3), (eq(forma(ruido(.35, f'cz{k}', .9), .0006, .060), ('hp', 240), ('pk', 640, .9, 5), ('lp', 2400)), -4), (z, -7), (p, -13)), 9)
    aireado = aire(1.4, curva(1.4, (0, 2600), (1, 500)), 1.5, curva(1.4, (0, 0), (.05, 1), (1, 0)) ** 1.5, f'ca{k}', 1)
    return en_sala(capas(d, (cuerpo, 0), (aireado, -17)), (2.0, 2.5, 1.3)[k], -12, .35, .016, 1.7, k, d + .5)


def moneda(k):
    y, r = [], azar('moneda', k)
    for j in range((4, 6)[k]):                                       # monedas de verdad suenan inarmónicas y muy cortas
        f = r.uniform(3300, 5200)
        y.append((modos((f, f * 1.47, f * 2.09, f * 2.56), (.10, .07, .04, .03), (1, .7, .4, .3), .4, excitador(.35, .6, j), 1350 + 9 * k + j, 4), -1.5 * j, .062 * j + r.uniform(0, .012), r.uniform(-.5, .5)))
    return en_sala(capas(.75, *y, (_mesa(1360 + k, 210), -7)), .3, -18, .6, .005, .7, k, .8)


def premio(k):
    f = (783.99, 698.46)[k]
    y = [(modos((f * q, f * q * 2, f * q * 2.76), (.26, .12, .06), (1, .25, .14), .8, excitador(1.6, .12, j), 1370 + 5 * k + j, 6), -5 + 1.2 * j, .062 * j, -.4 + .27 * j) for j, q in enumerate((1, 9 / 8, Q, 2))]
    return en_sala(capas(1.0, *y), .9, -14, .6, .009, 1, k, 1.25)


def tijera(k):
    y = [(eq(forma(ruido(.06, 1380 + 3 * k + j, .5), .004, .016), ('hp', 2600), ('pk', 5200, 1.4, 8)), -2 * j, .085 * j) for j in range(2)]
    y += [(modos((3100 + 200 * k, 4700, 7100), (.018, .012, .008), (1, .7, .4), .08, excitador(.4, .7, j), 1385 + j), -6, .085 * j + .018) for j in range(2)]
    h = real(HOJA / 'PAPEL_PAGINA - Pagina 6.wav', dur=.12)
    return en_sala(capas(.32, *y, (eq(h, ('hp', 800)), -8, .02)), .14, -21, .6, .003, .5, k, .36)


def latido(k):
    y = [(sub(95, 52, .02, .055, .2), -4 * j, .17 * j) for j in range(2)]
    return en_sala(capas(.45, *y, (_mesa(1390 + k, 120), -6), (_mesa(1391 + k, 110), -11, .17)), .2, -20, .4, .004, .6, k, .5)


GESTOS = {'desliza': (desliza, 3, 'pico'), 'desliza_grande': (desliza_grande, 2, 'pico'), 'sale': (sale, 2, 'pico'), 'pop': (pop, 4, 'ataque'), 'rebote': (rebote, 4, 'ataque'),
          'rebote_fino': (rebote_fino, 3, 'ataque'), 'tarjeta': (tarjeta, 3, 'golpe'), 'barra': (barra, 3, 'golpe'), 'contador': (contador, 3, 'golpe'), 'tecleo': (tecleo, 2, 'ataque'),
          'clic': (clic, 3, 'ataque'), 'interruptor': (interruptor, 2, 'ataque'), 'check': (check, 3, 'ataque'), 'error': (error, 2, 'ataque'), 'tacha': (tacha, 2, 'ataque'), 'subraya': (subraya, 2, 'ataque'),
          'sello': (sello, 2, 'golpe'), 'recorte': (recorte, 3, 'golpe'), 'hoja': (hoja, 4, 'ataque'), 'obturador': (obturador, 2, 'ataque'), 'enfoque': (enfoque, 2, 'ataque'), 'rec': (rec, 2, 'ataque'),
          'neon': (neon, 2, 'ataque'), 'cambio': (cambio, 2, 'golpe'), 'avion': (avion, 2, 'ataque'), 'alfiler': (alfiler, 2, 'golpe'), 'aviso': (aviso, 2, 'ataque'), 'mensaje': (mensaje, 3, 'ataque'),
          'ruleta': (ruleta, 1, 'golpe'), 'abanico': (abanico, 2, 'ataque'), 'ruta': (ruta, 2, 'ataque'), 'persianas': (persianas, 2, 'ataque'), 'escena': (escena, 2, 'golpe'), 'golpe': (golpe, 2, 'ataque'),
          'moneda': (moneda, 2, 'ataque'), 'golpe_cine': (golpe_cine, 3, 'ataque'), 'premio': (premio, 2, 'ataque'), 'tijera': (tijera, 2, 'ataque'), 'latido': (latido, 1, 'ataque')}
# dónde está el «golpe» de cada gesto que llega a algo (s desde que empieza): es lo que cae en el cuadro donde aterriza
GOLPE = {'tarjeta': (.128,) * 3, 'barra': (.35, .60, 1.0), 'contador': (.5, .9, 1.4), 'sello': (.055,) * 2, 'recorte': (.165,) * 3, 'cambio': (.35,) * 2, 'alfiler': (.15,) * 2, 'ruleta': (1.05,),
         'escena': (.7 * .62, .62 * .62)}
