# CineCaptions · By Cinema Productions
# 4_diseno/sonidos_estilos/foley.py — el sonido propio de cada «motion del tema» (motions_tema.OBJETOS): lo que ese objeto HACE (v6.14).
"""GRANOS: un puñado de materias (madera, metal, llave, loza, agua, fuego, tela, motor…), cada una una función (dureza o nota, semilla) → audio con su
ataque en 0. FOLEY: una línea por objeto con qué grano cae cuándo, en segundos respecto a su GOLPE (0 = el cuadro donde aterriza; los demás, donde el
dibujo hace cada cosa: sus `ecos`). Se escribe  grano[*valor]:segundo[/dB][@lado]  y se separa con espacios. Dos tomas de cada uno (otra semilla, otro tono).
El material de cada estilo se le pone al usarlo (sonido_fino.vestir): aquí van limpios."""
import numpy as np

from dsp import (REALES, SR, aire, alreves, azar, capas, chispas, curva, db, en_sala, eq, excitador, est, forma, modos, n_, real, retono, ruido, saturar, sub, tt, zumbido)
from juegos import HOJA, K, _chasquido, _kalimba, _lapiz, _marimba, _mesa, _piedra, _vidrio

R = REALES
lin = lambda d, p=1.0: np.linspace(0, 1, n_(d)) ** p


def _r(ruta, ini=None, dur=None, f=1.0, *filtros):
    x = real(R / ruta, ini, dur, f)
    return eq(x, *filtros) if filtros else x


def _grano_azar(dur, paso, s, minimo=.3, fuerza=1.0):
    """Curva irregular (fibras, dientes, gotas): un valor al azar cada `paso` s."""
    r = azar('ga', s)
    e = np.arange(0, dur + 2 * paso, paso)
    return np.interp(tt(dur), e, minimo + (1 - minimo) * r.random(e.size) ** fuerza)


def _serie(f, tiempos, dbs=None, dur=.5, pan=.35):
    ts = list(tiempos)
    return capas(max(ts) + dur, *[(f(j), 0 if dbs is None else dbs[j], t, pan * (-1) ** j) for j, t in enumerate(ts)])


# ---------------------------------------------------------------------------------------------------------- las materias
def madera(v, s): f = v or 260; return capas(.22, (modos([f * q for q in (1, 1.87, 3.1, 5.2, 8.4)], (.040, .028, .016, .010, .006), (1, .6, .4, .25, .14), .2, excitador(1.1, .35, s), s, 3), 0), (eq(forma(ruido(.03, s, .3), .0002, .004), ('hp', 900), ('lp', 5200)), -8))
def golpe_blando(v, s): f = v or 95; return capas(.3, (sub(f * 1.8, f, .02, .07, .3, .12), 0), (eq(forma(ruido(.12, s, .4), .001, .022), ('lp', 900), ('hp', 120)), -4))
def metal(v, s): f = v or 620; return modos([f * q for q in (1, 1.51, 2.37, 3.42, 4.91, 6.6)], (.32, .24, .17, .11, .07, .04), (1, .7, .55, .4, .25, .15), .9, excitador(.7, .55, s), s, 5)
def chapa(v, s): return capas(.4, (metal(v or 240, s) * np.exp(-tt(.9) / .10), 0), (eq(forma(ruido(.08, s, .5), .0003, .014), ('hp', 700), ('lp', 6500)), -6))
def llave(v, s):
    y = [(modos([f * azar('ll', s, j).uniform(.97, 1.03) for f in (3150, 4420, 6100, 8300)], (.05, .035, .022, .012), (1, .8, .5, .3), .16, excitador(.3, .6, j), f'{s}{j}', 6), -2.5 * (j % 3), t, .3 * (-1) ** j) for j, t in enumerate((0, .034, .081, .118))]
    return capas(.36, *y)
def cerradura(v, s): return capas(.32, (_r(f'Interfaz (CC0)/click_kenneyaudio_switch{(3, 22, 36)[s % 3]}.wav', None, .08), 0), (chapa(310, s), -4, .055), (madera(170, s), -3, .058))
def bisagra(v, s):
    d = v or .5
    p = lin(d)
    f = 340 * (1 + .5 * np.sin(np.pi * p) + .10 * np.sin(2 * np.pi * 9 * p))
    return eq(np.sin(2 * np.pi * np.cumsum(f) / SR) * _grano_azar(d, .0055, s, 0, 3) + .6 * np.sin(2 * np.pi * np.cumsum(f * 2.63) / SR) * _grano_azar(d, .0048, s + 9, 0, 3), ('hp', 260), ('lp', 4200)) * curva(d, (0, 0), (.15, 1), (.8, .8), (1, 0))
def loza(v, s): f = v or 1450; return modos([f * q for q in (1, 1.63, 2.44, 3.6, 5.1)], (.16, .10, .07, .04, .02), (1, .7, .45, .25, .12), .5, excitador(.6, .45, s), s, 5)
def copa(v, s): f = v or 1980; return modos([f * q for q in (1, 2.32, 4.25, 6.6)], (.95, .5, .22, .09), (1, .5, .3, .15), 1.7, excitador(.8, .3, s), s, 9)
def vidrio(v, s): return _vidrio(v or .6, 34, f'fv{s}', .2, 2300, 8800, .05)
def papel(v, s): return eq(real(HOJA / f'PAPEL_PAGINA - Pagina {1 + s % 6}.wav', dur=v or .22, factor=(1, 1.07, .94)[s % 3]), ('hp', 380), ('hs', 6000, .7, 2))
def sobre(v, s): return _r(f'Papel/PAPEL ({(3, 5, 1)[s % 3]}).wav', None, v or .7, (1, 1.06, .95)[s % 3], ('hp', 300))
def cinta(v, s): return _r('Papel/Closing tape.wav', None, v or .4, (1, .92, 1.1)[s % 3], ('hp', 500))
def tela(v, s): d = v or .38; return aire(d, curva(d, (0, 700), (.35, 2300), (1, 900)), 1.5, curva(d, (0, 0), (.3, 1), (1, 0)) ** 1.4, f'te{s}', .7) * _grano_azar(d, .012, s, .35)
def cuero(v, s): return capas(.3, (tela(.26, s), -2), (golpe_blando(150, s), -3, .03))
def plumas(v, s): return eq(tela(v or .5, s), ('lp', 4200))
def gota(v, s):
    f, t = v or 780, tt(.16)
    return capas(.2, (forma(np.sin(2 * np.pi * np.cumsum(f * (1 + 1.3 * (t / .16) ** 1.6)) / SR), .002, .030), 0), (forma(np.sin(2 * np.pi * np.cumsum(f * 1.9 * (1 + .8 * t / .16)) / SR), .001, .012), -8, .012))
def gotas(v, s): r = azar('go', s); return _serie(lambda j: gota(560 + 640 * r.random(), s * 10 + j), np.sort(r.uniform(0, v or .5, 7)), list(-9 * r.random(7)), .22)
def chorro(v, s): d = v or .7; return capas(d, (_r('Naturaleza/Agua 4.mp3', 1.0 + .4 * (s % 3), d), 0), (aire(d, 1500 + 500 * lin(d), 1.3, _grano_azar(d, .017, s, .4), f'ch{s}', .8), -5)) * curva(d, (0, 0), (.08, 1), (.85, .9), (1, 0))
def llena(v, s): d = v or .8; p = lin(d); return capas(d, (chorro(d, s), -3), (eq(ruido(d, f'le{s}', .4), ('bp', 500, 2.5)) * 3 * _grano_azar(d, .02, s, .4), -6), (np.sin(2 * np.pi * np.cumsum(240 * 2 ** (1.5 * p)) / SR) * _grano_azar(d, .03, s + 5, 0, 2), -13))      # el tono sube: se llena
def burbujas(v, s): r = azar('bu', s); n = 14; return _serie(lambda j: gota(380 + 900 * r.random() ** 2, s * 20 + j), np.sort(r.uniform(0, v or .8, n)), list(-3 - 12 * r.random(n)), .2, .6)
def splash(v, s): return capas(.7, (aire(.6, curva(.6, (0, 2600), (.12, 1500), (1, 700)), 1.9, curva(.6, (0, 0), (.05, 1), (.3, .35), (1, 0)), f'sp{s}', 1), 0), (golpe_blando(130, s), -5), (gotas(.45, s), -7, .10))
def ola(v, s): d = v or 1.6; return aire(d, curva(d, (0, 380), (.45, 1500), (1, 620)), 2.0, curva(d, (0, 0), (.45, 1), (.6, .6), (1, 0)) ** 1.3, f'ol{s}', 1, .4)
def lluvia(v, s): d = v or 1.0; return capas(d, (_r('Naturaleza/Rain Light 9.mp3', .5, d), 0), (chispas(d, 120, 1500, 6000, .002, f'lu{s}', 1), -9)) * curva(d, (0, 0), (.15, 1), (.8, .8), (1, 0))
def fuego(v, s): d = v or .9; return capas(d, (aire(d, 420, 1.8, .5 + .5 * _grano_azar(d, .05, s, .3), f'fu{s}', .8, .3), -3), (chispas(d, 46, 900, 5200, .0026, f'fu{s}', .9), -2)) * curva(d, (0, 0), (.12, 1), (.8, .7), (1, 0))
def llama(v, s): d = v or .5; return aire(d, curva(d, (0, 260), (.3, 900), (1, 340)), 1.7, curva(d, (0, 0), (.2, 1), (1, 0)) ** 1.3, f'lla{s}', .7) * _grano_azar(d, .035, s, .5)
def cerilla(v, s): return capas(.6, (eq(_lapiz(.14, f'ce{s}'), ('hp', 1500)), -3), (llama(.45, s), 0, .10), (chispas(.2, 200, 2000, 7000, .001, s), -9, .08))
def siseo(v, s): d = v or .5; return aire(d, 6200, .9, curva(d, (0, 0), (.08, 1), (1, 0)) ** 1.4, f'si{s}', .7)
def frie(v, s): d = v or .7; return capas(d, (aire(d, 5200, 1.2, _grano_azar(d, .008, s, .25, 1.6), f'fr{s}', .9), 0), (chispas(d, 160, 1800, 7000, .0013, f'fr{s}', 1), -4)) * curva(d, (0, 0), (.06, 1), (.7, .7), (1, 0))
def spray(v, s): d = v or .32; return capas(d + .05, (eq(forma(ruido(.02, s), .0003, .003), ('hp', 1500)), -8), (aire(d, 7200, 1.0, curva(d, (0, 0), (.06, 1), (.75, .85), (1, 0)), f'spy{s}', .8), 0, .012))
def soplo(v, s): d = v or .5; return aire(d, curva(d, (0, 500), (.45, 1800), (1, 600)), 1.5, curva(d, (0, 0), (.45, 1), (1, 0)) ** 1.6, f'so{s}', .95)
def viento(v, s): d = v or 1.2; return aire(d, 620 * (1 + .5 * np.sin(2 * np.pi * .9 * tt(d) + s)), 1.1, curva(d, (0, 0), (.4, 1), (1, 0)), f'vi{s}', 1)
def pasa(v, s): d = v or .36; return aire(d, curva(d, (0, 700), (.5, 2900), (1, 900)), 1.1, curva(d, (0, 0), (.5, 1), (1, 0)) ** 2, f'pa{s}', .9)
def motor(v, s):
    d = v or .8
    f = 46 * (1 + .55 * curva(d, (0, 0), (.35, 1), (1, .5)))
    z = zumbido(d, f, 34, .9, .3, f'mo{s}') * (.7 + .3 * np.sign(np.sin(2 * np.pi * np.cumsum(f / 2) / SR)))
    return eq(capas(d, (z, 0), (aire(d, 520, 1.6, np.ones(n_(d)), f'mo{s}', .5) * _grano_azar(d, .011, s, .3), -9)), ('lp', 2600), ('hp', 70)) * curva(d, (0, 0), (.12, 1), (.8, .8), (1, 0))
def frena(v, s): d = v or .38; f = 1150 * (1 - .22 * lin(d)); return capas(d, (np.sin(2 * np.pi * np.cumsum(f) / SR) * _grano_azar(d, .004, s, .2), -6), (aire(d, 2300, 1.0, np.ones(n_(d)), f'fre{s}', .6) * _grano_azar(d, .006, s, .3), 0)) * curva(d, (0, 0), (.1, 1), (.6, .8), (1, 0))
def rueda(v, s): d = v or .5; return aire(d, 420, 1.4, curva(d, (0, 0), (.4, 1), (1, .1)), f'ru{s}', .5) * _grano_azar(d, .02, s, .4)
def trinquete(v, s): n = int(v or 7); return _serie(lambda j: capas(.05, (modos((1750 + 60 * (j % 3), 3300), (.005, .003), (1, .6), .04, excitador(.4, .5, j), s * 9 + j), 0), (madera(520, j), -6)), np.linspace(0, .055 * n, n), list(-5 + 5 * np.arange(n) / n), .08, .15)
def engrane(v, s): return capas(.5, (trinquete(6, s), -3), (chapa(190, s), 0, .30), (golpe_blando(80, s), -4, .30))
def cadena(v, s): r = azar('cad', s); return _serie(lambda j: metal(900 + 700 * r.random(), s * 7 + j) * np.exp(-tt(.9) / .05), np.sort(r.uniform(0, v or .35, 9)), list(-8 * r.random(9)), .25, .4)
def servo(v, s): d = v or .3; p = lin(d); f = 310 * (1 + .9 * np.sin(np.pi * p * .5)); return eq(zumbido(d, f, 12, .8, .5, f'se{s}'), ('hp', 300), ('lp', 4800)) * curva(d, (0, 0), (.1, 1), (.85, .9), (1, 0))
def bip(v, s): f = v or 1318.5; return forma(np.sin(2 * np.pi * f * tt(.09)) + .15 * np.sin(4 * np.pi * f * tt(.09)), .002, dur=.09, sale=.025)
def tecla(v, s): return _r(f'Interfaz (CC0)/click_kenneyaudio_click{1 + s % 5}.wav', None, .05, (1, 1.05, .95)[s % 3])
def teclea(v, s): return _r('Teclado y texto/Typing on Keyboard.wav', .1 + .7 * (s % 3), v or .8, 1.0, ('hp', 200))
def maquina(v, s): return _r('Teclado y texto/Typewriter copy.wav', (1.22, 1.68, 2.15)[s % 3], .12)
def dedo(v, s): return _r('Teclado y texto/Iphone Taping.wav', (0, 1.63, 2.36)[s % 3], .10)
def clic(v, s): return _r(f'Interfaz (CC0)/click_kenneyaudio_{("mouseclick1", "click3", "switch12")[s % 3]}.wav', None, .06)
def palanca(v, s): return _r(f'Interfaz (CC0)/click_kenneyaudio_switch{(12, 30, 7)[s % 3]}.wav', None, .09)
def lapiz(v, s): return eq(_lapiz(v or .3, f'lp{s}', 2), ('hp', 700), ('lp', 7500))
def tiza(v, s): d = v or .26; return capas(d, (eq(_lapiz(d, f'tz{s}', 2), ('hp', 1500), ('pk', 3600, 1.4, 6)), 0), (madera(900, s), -7))
def pincel(v, s): d = v or .4; return aire(d, 2100 + 900 * np.sin(np.pi * lin(d)), 1.2, np.sin(np.pi * lin(d)) ** .8, f'pi{s}', .4) * _grano_azar(d, .006, s, .45)
def rodillo(v, s): d = v or .32; return capas(d, (pincel(d, s), 0), (eq(ruido(d, f'rod{s}', .3), ('bp', 700, 1.2)) * _grano_azar(d, .012, s, .2, 2) * 2, -5))
def corta(v, s): return capas(.16, (eq(forma(ruido(.06, f'co{s}', .5), .003, .014), ('hp', 2400), ('pk', 5200, 1.4, 8)), 0), (modos((3300, 4900, 7200), (.02, .013, .008), (1, .7, .4), .09, excitador(.4, .7, s), s), -5, .03))
def rebana(v, s): return capas(.18, (corta(None, s), -6), (madera(330, s), 0, .028), (golpe_blando(140, s), -5, .028))
def cruje(v, s): r = azar('cr', s); return _serie(lambda j: eq(forma(ruido(.03, f'cr{s}{j}', .5), .0002, .003 + .004 * r.random()), ('hp', 900), ('pk', 2600, 1, 6)), np.sort(r.uniform(0, v or .16, 9)), list(-9 * r.random(9)), .05)
def piedra(v, s): m, z, p = _piedra(f'fo{s}', v or 130, .05, .3); return capas(.3, (m, 0), (z, -2), (p, -7))
def ladrillo(v, s): return capas(.3, (piedra(v or 210, s), 0), (eq(forma(ruido(.12, f'la{s}', .4), .001, .03), ('hp', 900), ('lp', 5000)), -7))
def martillazo(v, s): return capas(.4, (metal(v or 1450, s) * np.exp(-tt(.9) / .045), -3), (madera(190, s), 0), (golpe_blando(90, s), -2))
def mazazo(v, s): return capas(.5, (madera(v or 180, s), 0), (golpe_blando(75, s), -1), (madera(410, s + 3), -8, .004))
def hormigon(v, s): d = v or .8; return capas(d, (eq(ruido(d, f'ho{s}', .6), ('bp', 380, .8)) * _grano_azar(d, .03, s, .15, 2) * 3, 0), (_serie(lambda j: piedra(260 + 60 * (j % 4), s * 8 + j), np.linspace(0, d * .8, 9), list(-10 - 5 * azar('hg', s).random(9)), .3), -3))
def resorte(v, s): t = tt(.4); return forma(np.sin(2 * np.pi * np.cumsum(230 * (1 + .35 * np.exp(-t / .1) * np.sin(2 * np.pi * 17 * t))) / SR) + .3 * np.sin(2 * np.pi * 690 * t), .001, .11)
def tapon(v, s): t = tt(.12); return capas(.3, (forma(np.sin(2 * np.pi * np.cumsum((v or 380) * (1 + .9 * t / .12)) / SR), .001, .028), 0), (eq(forma(ruido(.1, f'ta{s}'), .0004, .015), ('hp', 1200)), -8))
def lata(v, s): return _r('Fiesta/LATA.wav', (.0, .24)[s % 2], .3)
def moneda(v, s): f = azar('mon', s).uniform(3500, 5000); return modos((f, f * 1.47, f * 2.09, f * 2.56), (.12, .08, .045, .03), (1, .7, .4, .3), .45, excitador(.35, .6, s), f'mn{s}', 4)
def monedas(v, s): return capas(1.1, (_r(('Dinero/DINERO (1).wav', 'Dinero/DINERO (3).wav')[s % 2], None, .9, 1.0, ('hp', 500)), 0), (_serie(lambda j: moneda(None, s * 9 + j), (0, .07, .13, .21), (0, -3, -4, -6), .45), -4))
def billetes(v, s): return _r('Papel/PAPEL (4).wav', .15 + .3 * (s % 3), v or .55, 1.0, ('hp', 700))
def caja(v, s): return capas(.9, (chapa(260, s), -3), (campanilla(1568, s), -4, .05), (_r('Dinero/DINERO (4).wav', None, .5, 1.0, ('hp', 1500)), -9, .06))
def campanilla(v, s): f = v or 1568; return modos((f, f * 2.0, f * 2.98, f * 5.2), (.45, .26, .12, .05), (1, .3, .16, .07), 1.0, excitador(1.3, .15, s), f'cm{s}', 5)
def campana(v, s): f = v or 523.25; return modos([f * q for q in (.5, 1, 1.19, 1.5, 2, 2.74, 4.07)], (1.3, 1.1, .8, .7, .55, .3, .15), (.5, 1, .5, .35, .5, .25, .12), 2.0, excitador(1.6, .25, s), f'ca{s}', 8)
def cajita(v, s): return _serie(lambda j: campanilla((1046.5, 1318.5, 1568, 1760, 2093)[(j * 2 + s) % 5], j), (0, .19, .38, .57), (0, -3, -2, -5), 1.0, .3)
def nota(v, s): return _marimba(v or 587.33, .4, .10, f'no{s}', .14)[0]
def tecla_piano(v, s): le, de, ca = _kalimba(v or 440, 1.0, .32, f'kp{s}'); return capas(1.0, (le, 0), (de, -14))
def brillo(v, s): return _serie(lambda j: campanilla((1174.7, 1568, 1760, 2349.3)[j] * (1, 1.1225)[s % 2], j), (0, .055, .11, .165), (-6, -4, -3, 0), 1.0, .5)
def luz(v, s): d = .7; return capas(d, (palanca(None, s), -4), (modos((440, 880, 1318), (.35, .22, .14), (1, .4, .2), d, excitador(6, .05, s), s, 8), -5, .03), (eq(zumbido(d, 110, 24, .9, .7, s), ('hp', 180), ('lp', 1600)) * np.exp(-tt(d) / .22), -13, .03))
def chispa(v, s): d = .4; return capas(d, (chispas(d, curva(d, (0, 2600), (1, 0)), 2600, 9000, .001, f'chp{s}', 1), 0), (eq(zumbido(d, 120, 50, .4, .8, s), ('hp', 900), ('lp', 7000)) * np.exp(-tt(d) / .06), -5))
def latido(v, s): return _r('Latidos/LATIDOS (5).wav', None, .55, (1, 1.05, .96)[s % 3])
def respira(v, s): d = v or .9; return aire(d, curva(d, (0, 900), (.5, 1500), (1, 700)), 1.4, curva(d, (0, 0), (.42, 1), (.52, .25), (.75, .7), (1, 0)), f're{s}', .5)
def pasos(v, s): return _serie(lambda j: capas(.2, (golpe_blando(110 + 14 * (j % 2), s + j), 0), (eq(forma(ruido(.08, f'ps{s}{j}', .4), .001, .015), ('hp', 900), ('lp', 5000)), -7)), np.arange(int(v or 4)) * .19, None, .25, .2)
def cola(v, s): return _serie(lambda j: capas(.12, (golpe_blando(170, s + j), 0), (tela(.10, s + j), -8)), (0, .15, .30, .45), (0, -2, -1, -4), .15, .5)
def ladra(v, s): return _r('Naturaleza/Dog Bark.wav', None, .23, (1, 1.05, .95)[s % 3])
def ave(v, s):
    r, y = azar('ave', s), []
    for j, t0 in enumerate((0, .11, .19)): d = .07 + .03 * r.random(); p = lin(d); y.append((np.sin(2 * np.pi * np.cumsum((3300 + 700 * r.random()) * (1 + .25 * np.sin(np.pi * p * 2) - .12 * p)) / SR) * np.sin(np.pi * p) ** .8, -4 * j, t0, .4))
    return capas(.4, *y)
def hojas(v, s): d = v or .5; return capas(d, (aire(d, 4200, 1.4, _grano_azar(d, .02, s, .1, 1.7) * np.sin(np.pi * lin(d)), f'hj{s}', 1), 0), (papel(.18, s), -11, .05))
def brota(v, s): d = v or .5; return capas(d + .2, (aire(d, 500 + 900 * lin(d), .6, curva(d, (0, 0), (.8, 1), (1, 0)), f'br{s}', .5) * _grano_azar(d, .012, s, .1, 2), 0), (cruje(.25, s), -8, d * .3), (hojas(.25, s), -5, d * .7))
def crece(v, s): d = v or .5; p = lin(d); f = 220 * 2 ** p; return capas(d, (aire(d, 700 + 2300 * p, .9, .3 + .7 * p, f'cre{s}', .8), 0), (np.sin(2 * np.pi * np.cumsum(f) / SR) * (.3 + .7 * p), -11)) * curva(d, (0, 0), (.1, 1), (.95, 1), (1, 0))
def confeti(v, s): r = azar('con', s); return _serie(lambda j: eq(forma(ruido(.03, f'cf{s}{j}', .6), .0006, .004), ('hp', 2500), ('lp', 9000)), np.sort(r.uniform(0, v or .7, 22)), list(-3 - 12 * r.random(22)), .05, .8)
def sello(v, s): m, z, p = _piedra(f'sl{s}', v or 128, .035, .2); return saturar(capas(.24, (m, 0), (z, -2), (p, -7)), 5)
def cremallera(v, s): d = v or .35; return eq(ruido(d, f'crm{s}', .4), ('hp', 1400), ('pk', 3400, 1.2, 7)) * _grano_azar(d, .0045 , s, 0, 2) * (.4 + .6 * lin(d))
def cepillo(v, s): return _serie(lambda j: pincel(.12, s * 5 + j), np.arange(5) * .105, (-3, 0, -2, 0, -3), .14, .3)
def espuma(v, s): d = v or .5; return capas(d, (aire(d, 4800, 1.1, _grano_azar(d, .01, s, .4) * np.sin(np.pi * lin(d)), f'es{s}', 1), 0), (chispas(d, 90, 1800, 5200, .002, f'es{s}', 1), -6))
def cronometro(v, s): return _r('Tiempo/TIEMPO - CRONOMETRO 1.mp3', .0, v or .9, 1.0, ('hp', 250))
def tic(v, s): return capas(.06, (modos((1900 + 120 * (s % 3), 3500), (.006, .003), (1, .5), .05, excitador(.4, .5, s), s), 0), (madera(480, s), -7))
def aguja(v, s): d = v or .5; return _serie(lambda j: tic(None, s + j), d * lin(d)[::max(1, n_(d) // 8)][:8] ** 1.6, list(-8 + np.arange(8)), .07, .1)
def onda(v, s): d = .5; f = v or 300; return capas(d, (forma(np.sin(2 * np.pi * np.cumsum(f * (1 + .6 * np.exp(-tt(d) / .05))) / SR), .003, .13), 0), (aire(d, 900, 1.2, np.exp(-tt(d) / .12), f'on{s}', 1), -8))
def iman(v, s): d = v or .4; p = lin(d); return capas(d + .2, (eq(zumbido(d, 70 + 110 * p ** 2, 24, .8, .5, s), ('hp', 140), ('lp', 2600)) * p ** 1.5, -5), (aire(d, 500 + 3200 * p ** 2, 1.0, p ** 2, f'im{s}', .8), -4), (chapa(420, s), 0, d))
def dispara(v, s): return _r('Cámara/CAMARA (7).wav', None, .42)
def carga(v, s): d = v or .6; p = lin(d); return forma(np.sin(2 * np.pi * np.cumsum(500 * 2 ** (1.4 * p)) / SR) * (.4 + .6 * p) + .15 * np.sin(4 * np.pi * np.cumsum(500 * 2 ** (1.4 * p)) / SR), .01, sale=.02)
def ruge(v, s): d = v or .9; p = lin(d); return capas(d, (aire(d, 160 + 500 * p, 2.2, p ** .8, f'rug{s}', .8, .5), 0), (sub(60, 48, .2, 1.5, d), -5))
def vuela(v, s): d = v or 1.0; return aire(d, curva(d, (0, 500), (.5, 1900), (1, 420)), 1.7, curva(d, (0, 0), (.5, 1), (1, 0)) ** 1.5, f'vu{s}', 1, .3)
def aplauso(v, s): r = azar('apl', s); return _serie(lambda j: _chasquido(f'ap{s}{j}', 1100 + 500 * r.random(), 2400), np.sort(r.uniform(0, v or .8, 16)), list(-6 - 9 * r.random(16)), .15, .9)
def chocan(v, s): return capas(.35, (_chasquido(f'ch{s}', 900, 1900, -4), 0), (golpe_blando(150, s), -2), (tela(.2, s), -9))
def _real_en(x, *puntos): return x * curva(x.shape[1] / SR + 1e-6, *puntos)[:x.shape[1]]      # (una grabación puede durar menos de lo pedido)
def maulla(v, s): return _real_en(_r(f"Naturaleza/{('Cat Meow 5.mp3', 'Cat Meow 9.wav')[s % 2]}", None, .55, (1, 1.05, .96)[s % 3], ('hp', 250)), (0, 1), (.8, .9), (1, 0))
def cencerro(v, s): f = v or 540; return capas(.6, (modos([f * q for q in (1, 1.48, 2.63, 3.9)], (.16, .11, .06, .03), (1, .8, .4, .2), .5, excitador(.6, .5, s), f'cen{s}', 4), 0), (chapa(f, s), -9))
def mastica(v, s): return _serie(lambda j: capas(.14, (cruje(.07, s * 4 + j), -4), (golpe_blando(210, s + j), 0)), np.arange(3) * .22, (0, -2, -1), .16, .1)
def pica(v, s): return _serie(lambda j: capas(.07, (madera(620, s + j), 0), (eq(forma(ruido(.03, f'pic{s}{j}', .4), .0002, .004), ('hp', 1500)), -5)), (0, .11, .20), (0, -2, -1), .1, .1)
def silba(v, s):
    d = v or .32; t = tt(d); f = 2750 + 90 * np.sin(2 * np.pi * 38 * t); a = curva(d, (0, 0), (.05, 1), (.85, .95), (1, 0))
    return capas(d, ((np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * np.sin(2 * np.pi * np.cumsum(f * 1.063) / SR)) * a * (.7 + .3 * np.sin(2 * np.pi * 38 * t)), -5), (aire(d, 3100, .5, a, f'sil{s}', .3), -4))
def cuerda(v, s):                                                 # una cuerda pulsada (Karplus-Strong): un ruido que da vueltas y se redondea
    f, d = v or 196.0, 1.1; p = int(SR / f); b = est(eq(ruido(p / SR + .002, f'cu{s}{f:.0f}'), ('lp', 5200)))[0][:p]; y = np.empty(n_(d)); b = b - b.mean()
    for i in range(0, y.size, p):
        y[i:i + p] = b[:min(p, y.size - i)]; b = .5 * (b + np.roll(b, 1)) * .996
    return y / (np.abs(y).max() + 1e-9) * curva(d, (0, 1), (.8, .5), (1, 0))
def rasguea(v, s): r = v or 1.0; fs = (110, 164.81, 220, 277.18, 329.63, 440); fs = fs[::-1] if s % 2 else fs; return capas(1.2, *[(cuerda(f * r, s), -3 - (j % 2), .013 * j, -.3 + .12 * j) for j, f in enumerate(fs)])
def piano(v, s): from juegos import _piano; c, fi, m = _piano(v or 293.66, .9, .34, .22, f'fop{s}'); return capas(.9, (c, 0), (fi, -12), (m, -13))
def bajo(v, s): return capas(.36, (saturar(sub(72, 49, .03, .12, .36, .1), 4), 0), (golpe_blando(120, s), -8))
def parche_(v, s): f = v or 165; return capas(.4, (sub(f * 1.5, f, .02, .09, .4, .15), 0), (modos([f * q for q in (1.59, 2.14, 2.65)], (.07, .05, .03), (1, .6, .4), .3, excitador(1.2, .4, s), s, 4), -6), (eq(forma(ruido(.06, f'par{s}', .4), .0003, .010), ('hp', 1200)), -8))
def platillo(v, s): d = v or .8; return eq(capas(d, (ruido(d, f'pl{s}', .8), 0), (modos((3170, 4480, 5930, 7610, 9120), (.3, .3, .25, .2, .15), (1, 1, .8, .7, .5), d, excitador(.3, .7, s), f'pl{s}', 12), -4)), ('hp', 3200)) * np.exp(-tt(d) / .20)
def aguja_disco(v, s): d = v or .8; return capas(d, (golpe_blando(160, s), -6), (chispas(d, 24, 1500, 6000, .0012, f'vin{s}', .8), 0), (aire(d, 3000, 2.0, .2 * np.ones(n_(d)), f'vin{s}', .5), -14)) * curva(d, (0, 1), (.7, .8), (1, 0))
def bota(v, s): f = v or 118; return capas(.26, (sub(f * 1.7, f, .015, .055, .26, .2), 0), (cuero(None, s), -9), (modos((f * 3.4, f * 5.1), (.05, .03), (1, .5), .15, excitador(1.3, .2, s), s), -10))
def malla(v, s): d = v or .4; return capas(d, (tela(d, s), 0), (aire(d, 4700, 1.2, _grano_azar(d, .007, s, .1, 1.6) * curva(d, (0, 0), (.12, 1), (1, 0)), f'mal{s}', 1), -2))
def aletea(v, s): n = int(v or 5); return _serie(lambda j: capas(.13, (tela(.11, s * 3 + j), 0), (golpe_blando(150, s + j), -10)), np.arange(n) * .105 * (1 + .04 * np.arange(n)), list(-1.2 * np.arange(n)), .14, .35)
def ondea(v, s): n = int(v or 4); return _serie(lambda j: tela(.24, s * 5 + j), np.arange(n) * .23, list(-1.5 * (np.arange(n) % 2)), .26, .4)
def granos(v, s): d = v or .6; r = azar('grn', s); n = int(38 * d / .6); return _serie(lambda j: madera(700 + 900 * r.random(), s * 40 + j), np.sort(d * r.random(n) ** .8), list(-4 - 10 * r.random(n)), .22, .4)
def aspersor(v, s): d = v or 1.4; t = tt(d); return aire(d, 5200, 1.2, (.25 + .75 * (np.mod(t * 7.5, 1) < .45)) * curva(d, (0, 0), (.08, 1), (.85, .9), (1, 0)), f'asp{s}', .9)
def multitud(v, s): return _real_en(_r('Aplausos/Cheer Big.mp3', .3 + .5 * (s % 2), v or 1.0, 1.0, ('hp', 250), ('lp', 5000)), (0, 0), (.3, 1), (.7, .8), (1, 0))
def rayos(v, s): d = 1.3; return capas(d, (modos((440, 659.26, 880, 1318.5, 1760), (.7, .6, .5, .35, .2), (1, .7, .6, .35, .2), d, None, f'ray{s}', 12) * curva(d, (0, 0), (.35, 1), (1, .2)), 0), (aire(d, 3400, 1.6, curva(d, (0, 0), (.35, 1), (1, 0)) ** 1.5, f'ray{s}', 1), -8))
def tierra(v, s): d = v or .5; return eq(ruido(d, f'tie{s}', .6), ('bp', 520, .7)) * _grano_azar(d, .018, s, .1, 2) * 3 * curva(d, (0, 0), (.15, 1), (.8, .8), (1, 0))


# ---------------------------------------------------------------------------------------------------------- qué hace cada objeto
FOLEY = {
 'gato': 'golpe_blando*150:0 golpe_blando*165:.05/-3 tela*.2:0/-9 maulla:.12/-6 plumas*.3:.4/-9', 'huella': 'golpe_blando*170:-.34/-8 golpe_blando*165:-.17/-6 golpe_blando*120:0 cuero:.0/-9 golpe_blando*100:.35/-1', 'croquetas': 'loza*900:0/-2 granos*.7:.05/-1 loza*980:.4/-10',
 'hueso': 'pasa*.3:-.28/-7 madera*420:0 madera*470:.09/-7 cuero:.12/-8', 'pecera': 'burbujas*1.2:-.2/-1 gota*520:0/-3 vidrio*.3:0/-18', 'collar': 'clic:0 metal*2100:.05/-6 metal*2300:.22/-10 metal*2150:.4/-13',
 'iglesia': 'piedra*95:-.2/-5 piedra*85:0/-2 golpe_blando*60:0/-5 campana*392:.3/-1', 'escritura': 'golpe_blando*95:-.02/-1 cuero:-.1/-7 papel*.3:.10/-4 rayos:.12/-8', 'oracion': 'tela*.3:-.16/-4 chocan:0/-9 golpe_blando*140:0/-6 respira*.9:.15/-8 rayos:.2/-14',
 'paloma': 'aletea*8:-.45/0 plumas*.4:.35/-6 hojas*.2:.4/-11', 'loto': 'gota*480:0/-3 brota*.5:.0/-6 onda*220:.02/-9 rayos:.2/-10', 'cielo_luz': 'viento*1.0:-.5/-5 rayos:-.1/0', 'guitarra': 'madera*190:-.05/-13 rasguea:0 rasguea*1.122:.55/-1 rasguea:1.1/-1',
 'microfono': 'servo*.2:-.22/-14 clic:0 golpe_blando*150:0/-4 onda*330:.10/-3', 'audifonos': 'clic:-.03/-4 cuero:0/-3 bajo:.1/-3 tic:.32/-8 bajo:.54/-4 tic:.76/-9', 'piano': 'piano*293.66:0 piano*440:.01/-3 piano*369.99:.4/-1 piano*440:.8/-1 piano*587.33:.81/-3', 'bocina': 'bajo:0 bajo:.42/-1 bajo:.84/-1 onda*160:0/-12',
 'tambor': 'parche_*165:0 parche_*210:.19/-2 parche_*150:.38/-1 platillo:.38/-7', 'vinilo': 'papel*.3:-.28/-4 cinta*.2:-.2/-13 aguja_disco*1.1:.18/0 golpe_blando*140:0/-7', 'nota_musical': 'nota*587.33:0/-1 nota*739.99:.1/-1 nota*880:.2/0 brillo:.25/-14',
 'periodico': 'pasa*.24:-.4/-6 pasa*.2:-.2/-4 papel*.2:0/-1 sello:.1/-1', 'urna': 'papel*.26:-.2/-2 madera*230:0/-2 golpe_blando*120:.02/-6 clic:.1/-5 sello*170:.3/-7', 'atril': 'madera*210:-.02/-3 dedo:.12/-7 onda*380:.3/-4 onda*430:.55/-6', 'en_vivo': 'palanca:-.04/-2 luz:0/-2 bip*988:.1/-5 bip*988:.55/-9 pasa*.3:.02/-10',
 'bandera': 'trinquete*6:-.4/-6 cadena*.2:-.3/-12 ondea*5:0/0', 'encuesta': 'crece*.45:-.45/-6 madera*420:0/-4 crece*.35:.27/-7 nota*784:.62/-1', 'balon': 'bota:0 bota:.62/-2 bota:1.24/-5 pasa*.3:.2/-14', 'porteria': 'bota*95:-.34/-1 pasa*.22:-.24/-7 malla*.5:0/0 golpe_blando*120:0/-3 multitud*1.1:.1/-9',
 'silbato': 'silba*.22:.0/-1 silba*.5:.8/0 respira*.2:-.12/-15', 'tarjeta_roja': 'pasa*.14:-.14/-6 corta:0/-3 sello*190:0/-2 silba*.2:.10/-9', 'camiseta': 'tela*.3:-.2/0 metal*1700:0/-7 plumas*.3:0/-4 sello*150:.10/-1', 'marcador': 'tecla:0/-4 trinquete*4:.08/-5 chapa*340:.30/-1 golpe_blando*130:.30/-5',
 'cancha': 'loza*1700:-.2/-7 loza*1850:-.08/-6 loza*1600:0/-3 tiza*.5:.12/-4 silba*.14:.68/-13 loza*2000:.68/-4', 'tractor': 'motor*1.7:-.5/-1 tierra*1.3:-.2/-4 chapa*150:0/-9', 'maiz': 'hojas*.35:-.22/-2 cruje*.3:0/0 cruje*.2:.2/-4 madera*380:.1/-8', 'vaca': 'mastica:0/-2 cencerro:.15/-3 cencerro*560:.55/-7 mastica:.75/-5',
 'gallina': 'pica:-.2/-2 aletea*3:.0/-8 tapon*360:.32/-3 loza*1250:.36/-6 pica:.65/-5', 'trigo': 'brota*.5:-.3/-4 hojas*.7:0/0 viento*1.2:.05/-8', 'riego': 'clic:-.1/-8 aspersor*1.5:0/0 gotas*.6:.4/-8 brota*.4:.6/-9', 'cosecha': 'golpe_blando*170:0 cruje*.12:0/-9 golpe_blando*150:.1/-2 golpe_blando*180:.2/-3 hojas*.3:.22/-6 madera*330:.02/-10',
 'casa': 'madera*300:-.28/-9 madera*255:-.14/-7 ladrillo:0 golpe_blando:0/-4 llave:.66/-5 cerradura:.78/-5', 'puerta': 'llave:-.30/-4 cerradura:0 bisagra*.42:.12/-9 golpe_blando*110:.5/-8 luz:.5/-9',
 'plano': 'papel:-.32/-4 lapiz*.24:-.22/-7 crece*.26:-.26/-9 madera:0 tic:.34/-6', 'edificio': 'crece*.42:-.42/-5 piedra*110:0 luz:.30/-8 tic:.38/-13 tic:.45/-14', 'cartel': 'pasa:-.18/-10 madera*220:0 cadena:.05/-9 bisagra*.3:.2/-14 sello:.62',
 'ubicacion': 'papel:-.30/-6 pasa*.2:-.14/-12 nota*392:0 madera:0/-3 onda*330:.02/-11 tic:.2/-9', 'habitacion': 'pasa*.2:-.14/-12 golpe_blando*85:0 tela*.4:.02/-5 plumas:.2/-7 luz:.32/-5', 'banera': 'chorro*.8:-.35/-6 espuma*.6:.0/-5 burbujas*.7:.25/-7',
 'firma': 'papel:-.24/-7 madera*240:0/-5 papel*.14:0/-6 lapiz*.55:.08/-3 papel*.12:.70/-12 sello:.86', 'plato': 'copa*1450:0/-9 loza*1200:0 siseo*.5:.08/-11 brillo:.12/-14', 'sarten': 'chapa*330:0 frie*1.1:.0/-6 frie*.4:.5/-4 madera*520:.5/-10', 'hamburguesa': 'golpe_blando*140:0 hojas*.2:.18/-6 cuero:.20/-6 golpe_blando*170:.42/-4 madera*400:.42/-10',
 'pizza': 'corta:-.12/-5 madera*300:0 tela*.45:.10/-9 siseo*.4:.16/-13', 'brindis': 'copa*1980:0 copa*2350:.006/-3 vidrio*.45:0/-13 gotas*.4:.10/-10', 'receta': 'papel:-.18/-3 lapiz*.14:0/-4 tic:.18/-7 lapiz*.12:.22/-9 tic:.38/-6 tic:.58/-5', 'cuchillo': 'rebana:0 rebana:.2/-1 rebana:.4/-2 rebana:.6/-1 rebana:.8/0',
 'cafe': 'loza*1650:-.12/-9 llena*.75:0/-1 gota:.78/-8 siseo*.5:.4/-15', 'olla': 'cerilla:-.34/-9 burbujas*1.1:0/-2 loza*820:.30/-7 loza*860:.42/-10 loza*800:.56/-9 siseo*.8:.2/-13', 'mesa': 'tela*.45:-.30/-5 loza*1350:0 metal*2100:.25/-13 metal*2350:.30/-15 cerilla:.40/-7', 'tienda': 'bisagra*.3:-.26/-14 tela*.4:-.10/-6 madera*210:0/-2 luz:.16/-6 campanilla*1760:.5/-6 campanilla*2093:.58/-9',
 'grafico': 'crece*.36:-.36/-7 madera*420:0 crece*.42:.40/-6 nota*784:.83 brillo:.83/-10', 'diana': 'resorte:-.26/-12 pasa*.2:-.16/-5 sello*150:0 madera*330:0/-3 resorte:.02/-9', 'cohete': 'cerilla:-.30/-10 ruge*1.3:0 vuela*1.1:.1/-6 chispa:0/-13', 'paquete': 'pasa*.18:-.14/-10 golpe_blando*110:0 madera*180:0/-5 cinta*.24:.22/-6 papel:.40/-7 tapon*330:.50/-4',
 'trato': 'pasa*.2:-.16/-13 chocan:0 tela*.3:.05/-9 nota*587:.15/-9', 'equipo': 'pasos*2:-.38/-9 golpe_blando*140:0/-3 tic:.12/-9 engrane:.10/-4 golpe_blando*160:.36/-5', 'embudo': 'pasa*.3:-.22/-9 rueda*.45:0/-3 trinquete*5:.12/-10 monedas:.45/-3 moneda:.70/-5', 'monedas': 'moneda:0 moneda:.07/-3 moneda:.14/-4 monedas:.28/-4 brillo:.62/-7', 'hucha': 'moneda:-.02/-1 loza*900:.03/-3 golpe_blando*150:.03/-8 moneda:.46/-2 loza*980:.51/-4',
 'billetes': 'billetes*.6:-.1/0 abre:0 pasa*.5:.2/-8 hojas*.4:.35/-9', 'tarjeta': 'pasa*.18:-.16/-11 cuero:0/-8 tecla:0/-4 bip*1318:.34/-5 bip*1760:.44/-4', 'caja_fuerte': 'trinquete*9:-.52/-7 engrane:-.1/-6 chapa*150:0/-2 bisagra*.4:.18/-13 golpe_blando*70:.5/-6 monedas:.62/-6', 'recibo': 'servo*.3:-.30/-10 maquina:-.22/-6 maquina:-.12/-7 papel:0/-1 corta:.38/-5', 'planta': 'golpe_blando*140:-.02/-6 brota*.45:0/-1 hojas*.3:.2/-7 moneda:.50/-4 brillo:.5/-12',
 'deuda': 'cadena*.3:-.30/-5 martillazo*900:0 cadena*.4:.05/-2 golpe_blando*62:.10/-3', 'billetera': 'cuero:0 cremallera*.22:-.24/-10 billetes*.4:.28/-4 pasa*.4:.35/-10 billetes*.3:.75/-6', 'brote': 'golpe_blando*130:-.05/-9 brota*.5:0 hojas*.3:.2/-6 ave:.5/-14', 'eco': 'engrane:-.32/-6 brota*.45:.05/-1 hojas*.4:.45/-5 ave:.6/-12', 'planeta': 'viento*1.2:-.35/-8 golpe_blando*70:0/-4 brota*.35:.2/-6 pasa*.5:.5/-8 ave:.65/-14',
 'gota': 'gota*620:0 splash:.05/-5 burbujas*.6:.2/-8 brillo:.3/-13', 'fabrica': 'chapa*130:0/-2 siseo*.5:.05/-8 motor*.7:-.35/-11 viento*.6:.35/-8 hojas*.4:.8/-5', 'turbina': 'vuela*.7:-.32/-5 vuela*.7:.16/-6 servo*.4:.0/-15 brillo:.30/-12', 'reciclar': 'pasa*.2:-.16/-11 chapa*380:0/-3 lata:.18/-3 papel*.2:.38/-4 trinquete*5:.62/-9 nota*784:.70/-6', 'arbol': 'golpe_blando*115:0/-3 cruje*.3:-.24/-7 brota*.6:-.1/-1 hojas*.6:.3/-4 madera*280:.36/-6 ave:.7/-13',
 'oceano': 'ola*1.5:-.6/-3 burbujas*.6:0/-6 splash:.0/-10 burbujas*.6:.55/-5 brillo:.55/-13', 'libro': 'golpe_blando*130:0 papel*.24:-.12/-2 papel:.15/-3 papel*.2:.27/-6 brillo:.40/-9', 'bombilla': 'palanca:-.16/-5 chispa:-.10/-12 luz:0 copa*2637:.02/-14', 'birrete': 'pasa*.35:-.05/-5 tela*.3:0/-3 confeti*.8:.2/-8 golpe_blando*160:.85/-3 tela*.2:.86/-9', 'pizarra': 'tiza*.2:0 tiza*.14:.17/-2 tiza*.2:.34/-1 tiza*.35:.6/-2',
 'examen': 'papel:-.18/-7 lapiz*.12:0/-2 lapiz*.12:.12/-3 lapiz*.28:.36/-1 nota*784:.42/-7', 'lupa': 'pasa*.3:-.24/-10 loza*2100:0/-7 tela*.3:.0/-13 onda*520:.2/-6', 'saber': 'papel*.24:-.12/-4 golpe_blando*110:0/-2 viento*.7:.05/-9 trinquete*6:.18/-14 brillo:.30/-6', 'puente': 'chapa*260:-.36/-8 chapa*290:-.24/-7 chapa*330:-.12/-6 piedra*105:0 cadena*.2:.02/-13 pasa*.6:.10/-9', 'red': 'papel*.2:-.14/-6 nota*587:0/-2 nota*784:.2/-3 nota*880:.4/-3 chispa:.4/-15',
 'gafete': 'tela*.24:-.18/-9 clic:0 madera*430:0/-5 cadena*.2:.04/-12 loza*1900:.16/-13', 'balanza': 'bisagra*.4:-.34/-13 metal*1318:0/-4 metal*988:.25/-9 metal*1318:.5/-3 madera*180:.5/-7', 'movil': 'golpe_blando*170:-.02/-9 dedo:0 bip*988:.17/-6 bip*1318:.34/-5 tapon*520:.51/-3', 'megafono': 'clic:-.14/-8 onda*440:0 onda*440:.12/-3 onda*440:.24/-6', 'iman': 'iman*.4:-.40/0 golpe_blando*140:0/-5 pasa*.2:.32/-12 chapa*520:.46/-5 chapa*560:.66/-6', 'post': 'dedo:0/-2 tapon*560:.10 trinquete*6:.2/-13 brillo:.32/-13',
 'video': 'clic:0 trinquete*4:.02/-13 crece*.6:.10/-13', 'calendario': 'papel*.14:-.06/-2 lapiz*.1:0/-4 lapiz*.1:.3/-4 lapiz*.12:.6/-3 madera*400:.6/-9', 'resena': 'nota*587:0 nota*659:.12/-1 nota*784:.24/-1 nota*880:.36/-1 campanilla*1175:.48/-2', 'campana': 'campana*784:0 campana*784:.12/-8 tapon*560:.12/-8', 'chip': 'clic:-.02/-2 bip*880:.02/-9 chispa:.1/-14 trinquete*7:.08/-15 carga*.3:.06/-15 bip*1318:.36/-6', 'robot': 'servo*.22:-.24/-5 bip*784:0/-3 bip*1175:.1/-3 servo*.3:.28/-6 palanca:.3/-7',
 'laptop': 'bisagra*.2:-.2/-18 madera*380:0/-3 clic:0/-7 teclea*.8:.15/-1 bip*988:.40/-13', 'nube': 'pasa*.5:-.25/-4 plumas*.4:0/-7 carga*.35:.0/-13 nota*784:.20/-7', 'escudo': 'metal*420:0 golpe_blando*75:0/-3 cerradura:.1/-6 chapa*600:.61/-6 chapa*540:.77/-7', 'chat': 'dedo:0/-3 tapon*480:0/-3 teclea*.6:.18/-6 tapon*620:.85/-1', 'enchufe': 'pasa*.18:-.18/-9 chapa*350:0 palanca:0/-3 chispa:.05/-3 eq_zumba:.08/-10', 'cerebro': 'chispa:0/-9 nota*440:0/-5 nota*659:.3/-5 nota*880:.6/-4 brillo:.6/-14',
 'corazon': 'bip*880:-.3/-14 bip*880:0/-9 latido:.78 latido:1.56', 'pastilla': 'clic:-.03/-8 tapon*430:0 confeti*.35:.10/-5 loza*2600:.14/-13 loza*2350:.21/-15', 'jeringa': 'loza*2300:-.12/-13 siseo*.4:0/-3 gota*900:.42/-8', 'diente': 'cepillo:-.05/-3 cepillo:.45/-4 copa*2637:1.05/-7 espuma*.4:.3/-8', 'termometro': 'loza*2200:0/-9 crece*.75:.05/-5 bip*1175:.80/-4 bip*1175:.92/-5', 'luna': 'viento*1.0:-.3/-10 cajita:0/-5 brillo:.15/-14', 'pulmones': 'respira*1.3:-.35/0 respira*1.0:.9/-6',
 'estetoscopio': 'golpe_blando*180:0/-9 chapa*700:0/-14 latido:.1 latido:.8/-1', 'auto': 'motor*.6:-.55/-6 frena*.3:-.12/-8 golpe_blando*80:0/-4 palanca:.22/-7 luz:.22/-10 bip*622:.7/-9', 'velocimetro': 'motor*1.3:-.3/-4 aguja*.5:0/-7 aguja*.4:.5/-6 golpe_blando*90:.95/-3', 'gasolina': 'clic:-.1/-6 chapa*300:0/-5 llena*.9:.05/-3 trinquete*8:.3/-10 clic:.98/-4', 'llanta': 'rueda*.5:-.45/-5 golpe_blando*80:0 trinquete*3:.25/-3 trinquete*3:.36/-3 trinquete*3:.47/-2 trinquete*3:.58/-1',
 'motor': 'palanca:-.32/-8 motor*1.4:-.2/0 chapa*170:0/-8 chapa*180:.18/-10 chapa*170:.36/-10', 'camino': 'motor*1.6:-.5/-5 vuela*1.5:-.3/-6 viento*1.2:0/-10', 'semaforo': 'palanca:0 luz:.02/-6 bip*784:.3/-8 motor*.4:.45/-14', 'lavado': 'chorro*.7:-.4/-4 espuma*.7:.1/-3 pincel*.3:.55/-7 copa*2350:1.1/-7', 'anillo': 'copa*2350:0/-2 metal*2600:.04/-6 brillo:.68/-4', 'ramo': 'hojas*.4:-.25/-3 tela*.3:0/-6 hojas*.25:.15/-7 hojas*.25:.3/-6 brillo:.42/-13',
 'pastel': 'plumas*.25:-.1/-9 golpe_blando*130:0/-1 loza*1100:.01/-11 golpe_blando*150:.24/-3 golpe_blando*170:.40/-4 cerilla:.55/-8', 'invitacion': 'sobre*.5:-.32/-2 papel*.2:.10/-3 brillo:.28/-12', 'arco': 'madera*240:0/-3 hojas*.4:.15/-3 hojas*.4:.38/-4 cajita:.45/-13', 'bola_disco': 'cadena*.18:-.15/-11 vuela*.8:.0/-9 brillo:.10/-5 brillo:.5/-7', 'globos': 'tapon*300:-.1/-9 plumas*.4:0/-4 cuero:.05/-9 confeti*.6:.15/-8', 'regalo': 'tela*.3:-.28/-5 tapon*340:0/-1 papel:.05/-4 brillo:.08/-4 confeti*.5:.2/-9',
 'labial': 'clic:-.24/-5 servo*.16:-.18/-18 tapon*420:0/-7 pincel*.45:.12/-1', 'crema': 'loza*1300:0/-5 tapon*260:.05/-8 gota*420:.3/-2 brillo:.5/-9', 'unas': 'loza*2500:-.1/-12 pincel*.16:.0/-2 pincel*.16:.24/-1 pincel*.16:.44/-2 pincel*.16:.64/-1 pincel*.2:.84/0', 'secador': 'palanca:-.12/-5 seca:0/-1', 'espejo': 'tic:-.12/-9 luz:0/-2 copa*1760:.4/-9 brillo:.4/-10', 'rimel': 'clic:-.2/-7 pincel*.24:0/-2 pincel*.24:.28/-3 brillo:.5/-9', 'perfume': 'copa*2093:0/-9 clic:.72/-6 spray*.3:.80/-1 brillo:1.0/-14', 'tijeras': 'corta:-.12/-5 corta:0 corta:.42/-1 corta:.84/-1 hojas*.2:.88/-12',
 'barra': 'chapa*180:0 golpe_blando*62:0/-3 chapa*200:.17/-2 metal*300:.17/-10 respira*.4:.30/-13 pasa*.3:.34/-9 golpe_blando*70:.62/-6', 'mancuerna': 'metal*520:0/-7 respira*.5:.05/-11 tela*.35:.2/-8 golpe_blando*75:.5/-2', 'corredor': 'pasos*6:-.2/0 respira*.7:.1/-12 vuela*.7:.2/-12', 'cronometro': 'clic:-.03/-2 cronometro*1.1:.05/-3', 'batido': 'tapon*320:0/-6 agita:.05/-1 agita:.5/-2 tapon*420:1.0/-3', 'bascula': 'golpe_blando*90:0 resorte:.02/-13 aguja*.6:.1/-6 nota*784:.70/-7', 'calorias': 'cerilla:-.15/-5 llama*.9:0/-1 fuego*.8:.2/-6 trinquete*8:.25/-13',
 'trofeo': 'pasa*.2:-.16/-9 metal*392:0 golpe_blando*90:0/-3 confeti*.8:.10/-6 aplauso*.8:.2/-13 brillo:.12/-8', 'avion': 'vuela*1.6:-.6/0 ruge*1.0:-.4/-10 bip*1175:.75/-13', 'maleta': 'golpe_blando*85:0 madera*240:0/-6 sello*190:.12/-4 sello*210:.28/-4 sello*200:.44/-4 sello*220:.60/-3', 'pasaporte': 'papel*.2:-.2/-3 sello:0 madera*200:0/-5 papel*.14:.2/-12', 'playa': 'ola*1.7:-.6/0 viento*1.0:0/-11 ave:.35/-13', 'montana': 'viento*1.3:-.5/-4 piedra*120:0/-1 tela*.5:.14/-3 tela*.3:.45/-8',
 'brujula': 'clic:-.08/-9 aguja*.45:0/-4 metal*2400:.4/-8 tic:.4/-3', 'camara': 'carga*.25:-.28/-14 bip*1865:-.1/-10 dispara:0 luz:.02/-14 servo*.3:.16/-9 papel*.3:.45/-5', 'hotel': 'crece*.3:-.3/-8 piedra*120:0/-1 tic:.12/-6 luz:.14/-8 campanilla*1568:.5/-3', 'mazo': 'mazazo:0 mazazo:.52/-1', 'paraguas': 'lluvia*1.5:-.5/-7 resorte:-.06/-12 tela*.25:-.04/0 golpe_blando*120:0/-3 gotas*.8:.10/-5', 'tribunal': 'piedra*85:-.24/-5 piedra*95:-.12/-4 piedra*78:0 golpe_blando*55:0/-3', 'expediente': 'golpe_blando*120:-.02/-4 papel:0/-1 papel*.2:.10/-3 papel*.2:.20/-4 sello:.60',
 'alto': 'sello*180:0 chapa*240:.01/-3 bip*392:.22/-5', 'sellado': 'pasa*.12:-.12/-11 sello:0 madera*170:0/-3 papel*.1:.12/-13', 'abrazo': 'tela*.4:-.18/-1 golpe_blando*110:0/-3 latido:.12/-3 brillo:.4/-14', 'album': 'papel*.16:0 papel*.16:.16/-1 papel*.18:.32/0 madera*330:.33/-9', 'bebe': 'bisagra*.5:-.4/-18 cajita:0/-1 plumas*.4:.1/-11 cajita:.95/-5', 'esperanza': 'lluvia*1.1:-.5/-3 viento*.6:.4/-9 brillo:.60/-4 ave:.75/-9 cajita:.8/-13', 'vela': 'cerilla:-.10/0 fuego*.9:.15/-10 tecla_piano*440:.15/-9',
 'perro': 'cola:0/-1 ladra:.30/-6 cola:.6/-3', 'familia': 'pasos*3:-.45/-8 tela*.3:0/-4 golpe_blando*110:0/-3 madera*230:.16/-4 luz:.5/-8', 'carta': 'papel*.2:-.2/-4 lapiz*.4:0/-2 lapiz*.3:.45/-3 papel*.2:.92/-3 tecla_piano*587:.92/-8', 'grua': 'servo*.45:-.4/-8 cadena*.25:-.15/-8 chapa*140:0/-1 chapa*170:.35/-2 martillazo:.57/-3 martillazo:.79/-3', 'ladrillos': 'ladrillo:0 ladrillo*230:.3/-1 ladrillo*195:.6/-1 ladrillo*220:.9/0 pincel*.2:.12/-12', 'martillo': 'martillazo*1400:0 martillazo*1520:.44/0 martillazo*1650:.88/1',
 'rodillo': 'rodillo*.33:0 rodillo*.33:.33/-1 rodillo*.33:.66/0 golpe_blando*140:.95/-6', 'metro': 'cinta_metro:0 chapa*500:.02/-9 clic:.68/-1', 'casco': 'pasa*.14:-.14/-11 tapon*230:0/-3 madera*340:0 madera*360:.12/-9', 'mezcladora': 'motor*1.0:-.5/-7 hormigon*1.0:-.3/-3 chapa*130:0/-8 hormigon*.6:.35/-1', 'herramientas': 'chapa*230:0 bisagra*.12:-.1/-14 metal*1500:.2/-5 metal*1850:.29/-6 metal*1300:.38/-5 cadena*.15:.05/-9'}


def abre(v, s): return capas(.4, (billetes(.35, s), 0), (tela(.25, s), -8))
def eq_zumba(v, s): d = .6; return eq(zumbido(d, 120, 40, .7, .8, s), ('hp', 160), ('lp', 3000)) * np.exp(-tt(d) / .2)
def seca(v, s): d = 1.4; return capas(d, (aire(d, 1900, 1.8, curva(d, (0, 0), (.08, 1), (.85, .9), (1, 0)), f'sec{s}', .9), 0), (eq(zumbido(d, 210, 16, .8, .4, s), ('lp', 2600)) * curva(d, (0, .2), (.12, 1), (.88, .9), (1, 0)), -10))
def agita(v, s): return _serie(lambda j: capas(.12, (eq(forma(ruido(.1, f'ag{s}{j}', .7), .01, .03), ('bp', 1500, .8)) * 2, 0), (gota(500 + 90 * (j % 3), s + j), -8), (madera(520, s + j), -10)), np.arange(4) * .11, (0, -2, 0, -2), .14, .5)
def cinta_metro(v, s): d = .62; return capas(d, (aire(d, 3600, .9, .35 + .65 * lin(d), f'cm{s}', .5) * _grano_azar(d, .0065, s, .15, 1.4), 0), (metal(1700, s) * np.exp(-tt(.9) / .3), -17))


ANTES = 0.62                                     # todo cabe: lo que más se adelanta a su golpe empieza 0,6 s antes


def partes(texto):
    for p in texto.split():
        cab, _, resto = p.partition(':')
        g, _, v = cab.partition('*')
        resto, _, lado = resto.partition('@')
        t, _, d = resto.partition('/')
        yield g, float(v) if v else None, float(t), float(d or 0), float(lado or 0)


def hacer(objeto, toma):
    """(audio, segundo del golpe): un objeto entero. Cada toma: otra semilla, ±2 % de tiempos y su sitio en el estéreo."""
    r, lista = azar('foley', objeto, toma), []
    for j, (g, v, t, d, lado) in enumerate(partes(FOLEY[objeto])):
        x = globals()[g](v, 3 * j + 7 * toma)
        x = retono(x, 2 ** (r.uniform(-.7, .7) / 12)) if toma else x
        t2 = ANTES + t * (1 + r.uniform(-.02, .02)) if t < 0 else ANTES + t
        lista.append((x, d + r.uniform(-.8, .8), max(0.0, t2), lado or (r.uniform(-.35, .35) if t else 0.0)))
    fin = max(t + est(x).shape[1] / SR for x, _d, t, _p in lista)
    return en_sala(capas(fin, *lista), .28, -21, .5, .005, .7, f'{objeto}{toma}', fin + .15), ANTES
