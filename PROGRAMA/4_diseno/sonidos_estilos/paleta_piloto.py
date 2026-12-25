# CineCaptions · By Cinema Productions
# 4_diseno/sonidos_estilos/paleta_piloto.py — la paleta del piloto del Estilo 1 (v6.14): los sonidos que nombra montaje_pro.SONIDO. Sin su música.
#   $PY paleta_piloto.py <carpeta>  →  los WAV y su indice.json;  luego  $PY construir.py importar <carpeta>  →  27_PLANOS
# la paleta de cine del piloto del Estilo 1: todo en LA (la · si · re · mi: ni mayor ni menor), material neón + cosas de verdad que encajan
import os, sys, json, math; from pathlib import Path
AQUI = Path(next((a for a in sys.argv[1:] if not a.startswith('-')), '.')).resolve(); AQUI.mkdir(parents=True, exist_ok=True); PROY = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(PROY / '4_diseno/sonidos_estilos'), str(PROY / '1_codigo')]
import numpy as np; from dsp import *; import juegos as J, gestos as G; from juegos import K, HOJA, _mesa, _piedra, _marimba, _vidrio, _kalimba
import sonido_oido as O, sonido_skill as S
LA, SI, RE, MI = 110.0, 123.47, 146.83, 164.81
lin = lambda d, p=1.0: np.linspace(0, 1, n_(d)) ** p
def paneo(x, curva_pan): x = est(x); m = x.mean(0) * .75 + x[0] * .25; p = np.interp(np.linspace(0, 1, x.shape[1]), np.linspace(0, 1, len(curva_pan)), curva_pan); return np.vstack((m * np.sqrt((1 - p) / 2), m * np.sqrt((1 + p) / 2))) * 1.4 + x * .18
def tubo(f, dur, tau, k): return modos((f, f * 2.0, f * 2.76, f * 5.4), (tau, tau * .6, tau * .35, tau * .15), (1, .35, .3, .12), dur, excitador(1.6, .25, k), f'tubo{k}', 7)
# ------------------------------------------------------------------------------------------------ cama
def cama(dur, semilla=1, bucle=False):
    extra = 4.0 if bucle else 0.0; d = dur + extra; t = tt(d); r = azar('cama', semilla); y = np.zeros((2, t.size))
    for f, g in ((55, .30), (110, .55), (164.81, .34), (220, .26), (246.94, .15), (329.63, .13), (440, .10), (659.26, .055), (880, .032)):      # cada nota late a su ritmo: nunca está quieta
        for c in (0, 1):
            for des in (-1, 1): v = r.uniform(.045, .13); y[c] += g * .5 * np.sin(2 * np.pi * f * 2 ** (des * r.uniform(2, 6) / 1200) * t + r.uniform(0, 6.28)) * (.62 + .38 * np.sin(2 * np.pi * v * t + r.uniform(0, 6.28)))
    red = eq(zumbido(d, 110, 26, .9, .7, semilla), ('hp', 200), ('lp', 2600)) * (.6 + .4 * np.sin(2 * np.pi * .11 * t + 1))
    brisa = aire(d, 2600 + 1200 * np.sin(2 * np.pi * .07 * t), 1.6, .55 + .45 * np.sin(2 * np.pi * .09 * t + 2) ** 2, f'brisa{semilla}', 1)
    ch = chispas(d, 5 + 9 * np.maximum(0, np.sin(2 * np.pi * .13 * t)) ** 4, 3000, 9000, .0010, f'c{semilla}', 1)
    x = capas(d, (y, 0), (red, -21), (brisa, -25), (ch, -17)); x = en_sala(x, 2.2, -13, .45, .02, 1.6, semilla, d)
    if bucle:                                                      # costura invisible: el final se funde con el principio
        m = n_(extra); a, b = x[:, :-m], x[:, -m:]; w = np.sin(np.linspace(0, np.pi / 2, m)); a = a.copy(); a[:, :m] = a[:, :m] * w + b * np.cos(np.linspace(0, np.pi / 2, m)); return a
    return x
# ------------------------------------------------------------------------------------------------ gancho y golpes
def riser(d, k):
    p = lin(d); f = 55 * 2 ** (2 * p ** 1.4); trem = .6 + .4 * np.sin(2 * np.pi * np.cumsum(5 + 19 * p ** 2) / SR)
    z = eq(zumbido(d, f, 60, .5, .8, k), ('hp', 120), ('pk', 2200, .9, 6), ('lp', 7500)) * p ** 1.8 * trem; a = aire(d, curva(d, (0, 350), (1, 7500)), 1.3, p ** 2.6, f'r{k}', 1); c = chispas(d, 2600 * p ** 2.2, 2600, 9500, .0009, f'r{k}')
    ac = alreves(en_sala(capas(2.2, *[(tubo(LA * q, 2.2, .9, 7 + j), -3 * j) for j, q in enumerate((1, 1.4983, 2, 3))]), 2.0, -2, .5, .01, 1.4, k, 2.8))[:, -n_(d):] * p ** 1.2
    return forma(capas(d, (z, -4), (a, -2), (c, -6), (ac, -4), (np.sin(2 * np.pi * np.cumsum(27.5 * 2 ** p) / SR) * p ** 2, -5)), .05, sale=.008)
def golpe(k):
    d = (2.0, 2.3, 1.7)[k]; m, z, pi = _piedra(f'pil{k}', 110 * (1, .75, 1)[k], .15, .9)
    cuerpo = saturar(capas(d, (sub((190, 160, 220)[k], (55, 41.2, 55)[k], .045, (.42, .55, .33)[k], d, .25), 0), (m, -3), (eq(forma(ruido(.35, f'g{k}', .9), .0004, .065), ('hp', 240), ('pk', 680, .9, 6), ('lp', 3000)), -2), (pi, -5)), 10)
    arco = eq(zumbido(1.1, 110, 60, .5, .9, k), ('hp', 300), ('lp', 6000)) * curva(1.1, (0, 1), (.12, .5), (1, 0)); cris = {0: tubo(220, 1.6, .7, 21), 1: capas(1.6, (tubo(164.81, 1.6, .9, 22), 0), (tubo(329.6, 1.6, .6, 23), -5)), 2: _vidrio(1.2, 46, 'pil', .3, 2200, 9000, .06)}[k]
    return en_sala(capas(d, (cuerpo, 0), (arco, (-14, -18, -13)[k]), (cris, (-13, -11, -9)[k]), (chispas(.5, curva(.5, (0, 1800), (1, 0)), 2600, 9000, .0009, f'g{k}'), -14)), (1.8, 2.3, 1.2)[k], -13, .38, .014, 1.6, k, d + .5)
def cruza(x, donde, hacia):
    # cruza de lado a lado MIENTRAS suena fuerte (el oído sigue la energía, no el reloj): del todo a un lado 0,12 antes del pico y al otro 0,12 después
    m = est(x).mean(0) if hacia else None
    if not hacia: return est(x)
    p = np.tanh((np.linspace(0, 1, len(m)) - donde) * 9) * .97 * hacia; return np.vstack((m * np.sqrt((1 - p) / 2), m * np.sqrt((1 + p) / 2))) * 1.4
def whoosh(dur, fc, donde, sem, pan, grave=-6, filo=1.9):
    hacia = 0 if pan[0] == pan[-1] else (1 if pan[-1] > 0 else -1)
    a = curva(dur, (0, 0), (donde, 1), (1, 0)) ** filo; red = .7 + .3 * np.maximum(0, np.sin(2 * np.pi * 110 * tt(dur))) ** 2
    x = capas(dur, (cruza(aire(dur, curva(dur, (0, fc[0]), (donde, fc[1]), (1, fc[2])), 1.4, a, sem, .7) * red, donde, hacia), 0), (aire(dur, curva(dur, (0, 70), (donde, 170), (1, 60)), .9, a, f'{sem}g', 0.0), grave), (cruza(chispas(dur, 700 * a, 3000, 9000, .0008, sem), donde, hacia), -13))
    return en_sala(x, .55, -19, .55, .008, 1, sem, dur + .28)
# ------------------------------------------------------------------------------------------------ cosas
def bombilla(k):
    d = 1.5; hilo = modos((2637 * (1, .89)[k], 4186, 6644), (.10, .06, .03), (1, .5, .3), .5, excitador(.5, .4, k), f'b{k}', 8); luz = tubo(220 * (1, 1.4983)[k], d, .75, 31 + k) * curva(d, (0, 0), (.10, 1), (1, .5))
    y = capas(d, (real(K / f'click_kenneyaudio_switch{(12, 30)[k]}.wav', dur=.07), -3), (hilo, -8, .05), (luz, -5, .05), (eq(zumbido(d, 110, 30, .8, .8, k), ('hp', 180), ('lp', 1800)) * curva(d, (0, 0), (.08, 1), (1, 0)), -13, .05), (sub(180, 110, .02, .08, .3), -7, .05))
    return en_sala(y, 1.1, -14, .5, .01, 1.1, k, 1.9)
def planta():
    d, y, r = 1.9, [], azar('planta')                              # fibras que se estiran, hojas que se abren y una nota que sube con el tallo
    for j in range(9): t0 = .10 + .16 * j + r.uniform(-.02, .02); y.append((eq(real(HOJA / f'PAPEL_PAGINA - Pagina {1 + j % 6}.wav', dur=.12, factor=r.uniform(.7, 1.0)), ('hp', 500), ('lp', 6000)), -13 + .8 * j, t0, r.uniform(-.5, .5)))
    for j, (f, t0) in enumerate(((220, .25), (246.94, .55), (293.66, .85), (329.63, 1.12), (440, 1.42))): le, de, ca = _kalimba(f, .9, .22 + .06 * j, 40 + j); y += [(le, (-10, -9, -8, -6, 0)[j], t0, (-.3, .2, -.1, .3, 0)[j]), (ca, -16, t0)]
    cr = aire(1.45, curva(1.45, (0, 260), (1, 900)), .5, curva(1.45, (0, 0), (.2, .8), (.9, 1), (1, 0)), 'crujido', .6) * np.interp(tt(1.45), np.arange(0, 1.47, .013), r.random(114)[:len(np.arange(0, 1.47, .013))] ** 3)
    return en_sala(capas(2.4, *y, (cr, -9), (_pasa_abre(), -5, 1.22)), 1.2, -14, .5, .01, 1.1, 5, 2.7)
def _pasa_abre(): return G._pasa(.42, (700, 2800, 1500), .48, 'abre', 1.3, 1, 1.8, False)
NOT = (220.0, 246.94, 293.66, 329.63, 440.0)
def tramo(k):
    f = NOT[k]; r = .10; hierro = modos((f, f * 1.502, f * 2.41, f * 3.87, f * 5.9), (.20, .12, .08, .05, .03), (1, .5, .45, .3, .18), .8, excitador(1.1, .55, k), f'tr{k}', 4)
    y = capas(.9, (G._pasa(.16, (500, 1500 + 200 * k, 1000), .62, f'tr{k}', 1.2, .8), -13), (_mesa(f'tr{k}', 120 + 12 * k), 0, r), (hierro, -4, r), (sub(150 + 10 * k, 62 + 6 * k, .02, .08, .3, .2), -3, r), (real(K / f'click_kenneyaudio_switch{(3, 8, 16, 22, 36)[k]}.wav', dur=.06), -7, r), (chispas(.12, 700, 3000, 9000, .0008, f'tr{k}'), -15, r))
    return en_sala(saturar(y, 3), .8, -16, .45, .009, 1.1, k, 1.2)
def remate():
    m, z, p = _piedra('remate', 110, .16, .9); ac = capas(2.4, *[(tubo(f, 2.4, 1.0 - .1 * j, 60 + j), -2 * j, .012 * j, (-.3, .25, -.1, .4)[j]) for j, f in enumerate((220, 329.63, 440, 659.26))])
    return en_sala(capas(2.4, (saturar(capas(1.4, (sub(170, 55, .04, .34, 1.4, .22), 0), (m, -2), (z, -4), (p, -6)), 8), 0), (ac, -7), (chispas(.7, curva(.7, (0, 1500), (1, 0)), 2600, 9500, .001, 'remate'), -14), (eq(zumbido(1.6, 110, 50, .6, .9, 3), ('hp', 300), ('lp', 5000)) * curva(1.6, (0, 0), (.06, 1), (1, 0)), -15)), 2.0, -12, .42, .014, 1.5, 9, 3.0)
def balanza():
    d, y, r = 1.9, [], azar('balanza')                             # cruje, sube y baja cada vez menos y se queda nivelada
    osc = np.exp(-tt(1.2) / .55) * np.sin(2 * np.pi * 1.7 * tt(1.2)); cr = np.sin(2 * np.pi * np.cumsum(392 * (1 + .16 * osc)) / SR) * np.abs(np.gradient(osc)) * SR / 12
    y.append((eq(cr * (.6 + .4 * np.interp(tt(1.2), np.arange(0, 1.21, .009), r.random(135)[:len(np.arange(0, 1.21, .009))])), ('hp', 250)), -14))
    for j, (t0, f, g, p) in enumerate(((.12, 1318.5, -6, -.7), (.42, 987.8, -8, .7), (.71, 1318.5, -12, -.6), (.98, 987.8, -16, .6))): y += [(modos((f, f * 2.32, f * 4.25, f * 6.6), (.42, .24, .12, .06), (1, .5, .3, .2), 1.0, excitador(1.0, .35, j), f'bal{j}', 5), g, t0, p), (_mesa(f'bal{j}', 230), g - 9, t0, p)]
    return en_sala(capas(2.3, *y, (tubo(220, 1.2, .5, 71), -8, 1.2), (tubo(329.63, 1.2, .5, 72), -10, 1.2), (_mesa('nivel', 150), -8, 1.2)), 1.2, -14, .5, .01, 1.1, 11, 2.6)
def red():
    d, y = 2.2, [(chispas(.9, curva(.9, (0, 60), (1, 2600)), 2600, 9500, .0009, 'red', 1), -5), (eq(zumbido(.9, curva(.9, (0, 55), (1, 220)), 50, .6, .8, 5), ('hp', 200), ('lp', 5000)) * lin(.9, 1.8), -9)]
    r = azar('red2')
    for j in range(13): t0 = .90 + 1.0 * (1 - (1 - j / 13) ** 1.6) * .9; f = (440, 493.88, 587.33, 659.26, 880, 987.77, 1174.66, 1318.5)[int(r.integers(0, 8))]; y.append((tubo(f, .6, .16, 80 + j), -9 - .5 * j, t0, float(np.clip((-1) ** j * (.15 + .07 * j), -.95, .95))))      # los nodos se encienden hacia fuera
    y += [(G._pasa(.6, (500, 3600, 1300), .28, 'redabre', 1.5, 1, 1.7), -5, .74), (sub(150, 55, .03, .18, .6, .2), -3, .90), (J._chasquido('red'), -9, .895)]
    return en_sala(capas(2.4, *y), 1.4, -14, .55, .01, 1.3, 13, 2.8)
def globo():
    d, y, r, t0, paso, j = 2.4, [], azar('globo'), .05, .20, 0     # las piezas del rompecabezas llegan girando alrededor, cada vez más deprisa, y la última cierra
    while t0 < 1.52:
        f = NOT[j % 5] * (2 if j % 3 == 2 else 1); y += [(_mesa(f'gl{j}', 210 + 14 * j), -9 + 5 * t0 / 1.5, t0, .85 * math.sin(1.9 * j)), (_marimba(f, .3, .05, 90 + j, .2)[0], -10 + 4 * t0 / 1.5, t0, .85 * math.sin(1.9 * j)), (real(K / f'click_kenneyaudio_switch{1 + (j * 7) % 38}.wav', dur=.03), -13, t0, .85 * math.sin(1.9 * j))]; t0, paso, j = t0 + paso, max(.055, paso * .88), j + 1
    gira = aire(1.6, curva(1.6, (0, 300), (.9, 1500), (1, 700)), 1.2, curva(1.6, (0, 0), (.85, 1), (1, 0)), 'gira', .6); gira = paneo(gira, [math.sin(2 * math.pi * 2.2 * q) * .8 for q in np.linspace(0, 1, 60)])
    fin = [(_mesa('cierra', 118), 0, 1.60), (sub(160, 55, .03, .2, .7, .2), -1, 1.60)] + [(tubo(q, 1.4, .7, 95 + i), -6 - 2 * i, 1.60 + .01 * i, (-.3, .3, 0)[i]) for i, q in enumerate((220, 329.63, 440))]
    return en_sala(capas(3.0, *y, (gira, -11), *fin), 1.4, -14, .5, .01, 1.2, 15, 3.4)
def cierre():
    d = 3.6; ac = capas(d, *[(tubo(f, d, 1.7 - .15 * j, 110 + j) * curva(d, (0, 1), (1, .4)), -2.5 * j, .03 * j, (0, -.35, .35, -.2, .3)[j]) for j, f in enumerate((110, 220, 329.63, 493.88, 659.26))])
    apaga = eq(zumbido(1.4, curva(1.4, (0, 110), (.55, 104), (1, 40)), 50, .7, .8, 7), ('hp', 160), ('lp', 3200)) * curva(1.4, (0, 0), (.45, .8), (1, 0))
    return en_sala(capas(d, (saturar(sub(130, 55, .05, .5, 1.6, .2), 5), -2), (ac, -1), (apaga, -14, 1.5), (real(K / 'click_kenneyaudio_switch7.wav', dur=.05), -12, 2.86), (aire(2.4, curva(2.4, (0, 2400), (1, 500)), 1.4, curva(2.4, (0, 0), (.1, 1), (1, 0)), 'cie', 1), -19)), 3.0, -10, .42, .02, 1.8, 17, 5.0)
def apertura():
    # una revelación SIN voz: el aire se abre a los lados, el grave sube y todo cae a casi nada antes de que se vuelva a hablar
    d, y = 3.0, []; a = curva(d, (0, 0), (.30, 1), (.55, .45), (1, 0)) ** 1.5
    ac = capas(d, *[(tubo(f, d, 1.2, 130 + j) * curva(d, (0, 0), (.28, 1), (1, .1)), -2.2 * j, 0, (-.9, .9, -.6, .6, 0)[j]) for j, f in enumerate((220, 246.94, 329.63, 493.88, 110))])
    return en_sala(capas(d, (aire(d, curva(d, (0, 500), (.30, 4200), (1, 900)), 1.6, a, 'ap', 1), -3), (ac, -4), (sub(82.4, 55, .3, .9, d, .2) * curva(d, (0, 0), (.26, 1), (1, 0)), -2), (chispas(d, 420 * a, 3500, 9500, .0009, 'ap', 1), -12)), 2.4, -11, .5, .02, 1.7, 19, 4.4)
def pulso(bpm=120, compases=4):
    # latido de la casa (un sub y un tic de contacto): da estructura sin ser música
    b = 60 / bpm; d = b * 4 * compases; y = []
    for k in range(4 * compases): y.append((sub(92, 55, .028, .13, b, .18), 0 if k % 4 == 0 else -4, k * b))
    for k in range(8 * compases):
        if k % 2: y.append((eq(real(K / f'click_kenneyaudio_switch{(9, 14, 21, 27)[k // 2 % 4]}.wav', dur=.03), ('hp', 2500)), -17 - 3 * (k % 4 == 1), k * b / 2, .7 * (-1) ** (k // 2)))
    x = capas(d + .6, *y); x[:, :n_(.6)] += x[:, n_(d):n_(d) + n_(.6)]; return x[:, :n_(d)]
VOZ = -11.7                                                        # la voz de orden/video.webm (mediana, LUFS): con estos archivos a 0 dB, cada uno ya va a su nivel bajo ella
P = [  # nombre, audio, segundo del golpe (None = medir el pico), dB de oído frente a la voz, para qué
 ('riser_gancho_largo_1.9s', lambda: riser(1.9, 1), 1.9, -11, 'sube hasta el gancho: su ÚLTIMO cuadro es el corte; deja 60-80 ms de silencio y pon ahí el golpe grave'),
 ('riser_gancho_corto_1.1s', lambda: riser(1.1, 2), 1.1, -11, 'lo mismo, corto'),
 ('golpe_grave_A_neon', lambda: golpe(0), 0.0, -4.5, 'el gancho: sub en la, piedra y arco de neón'), ('golpe_grave_B_hondo', lambda: golpe(1), 0.0, -5, 'una idea importante o entrada de «detrás de la persona»: más hondo y largo, con quinta'),
 ('golpe_grave_C_cristal', lambda: golpe(2), 0.0, -4.5, 'corte brusco o giro: seco, con vidrio'),
 ('whoosh_izquierda', lambda: whoosh(.62, (260, 2400, 700), .55, 'w1', [.95, .6, -.6, -.95]), .341, -12, 'el plano se va a la IZQUIERDA (pasa de derecha a izquierda)'), ('whoosh_derecha', lambda: whoosh(.62, (260, 2400, 700), .55, 'w2', [-.95, -.6, .6, .95]), .341, -12, 'el plano se va a la DERECHA'),
 ('whoosh_dentro', lambda: whoosh(.70, (160, 3400, 2600), .80, 'w3', [0, 0, 0, 0], -4, 2.6), .56, -11, 'zoom hacia DENTRO: crece y se corta al llegar'), ('whoosh_fuera', lambda: whoosh(.78, (3000, 1900, 220), .20, 'w4', [0, 0, 0, 0], -4, 1.5), .156, -12, 'zoom hacia FUERA: sale fuerte y se aleja'),
 ('whoosh_izquierda_latigo', lambda: whoosh(.34, (500, 5200, 1500), .62, 'w5', [.95, .5, -.8, -.95], -9, 2.8), .211, -11, 'látigo a la IZQUIERDA (cambio de plano en 4-6 cuadros)'), ('whoosh_derecha_latigo', lambda: whoosh(.34, (500, 5600, 1500), .62, 'w6', [-.95, -.5, .8, .95], -9, 2.8), .211, -11, 'látigo a la DERECHA'),
 ('neon_enciende_A', lambda: J.n1_acento(0), 0.0, -8, 'un rótulo o tubo de neón se enciende (parpadea dos veces y se queda)'), ('neon_enciende_B', lambda: J.n1_acento(1), 0.0, -8, 'otra toma, para el segundo rótulo'),
 ('bombilla_enciende_A', lambda: bombilla(0), .05, -9, 'la bombilla / la idea: interruptor, filamento y nota de luz'), ('bombilla_enciende_B', lambda: bombilla(1), .05, -9, 'otra toma, una quinta más arriba'),
 ('planta_crece', planta, 1.42, -10, 'la planta sube (0 a 1,3 s) y abre su hoja grande EN el golpe'),
 *[(f'puente_tramo_{k + 1}', (lambda k: lambda: tramo(k))(k), .10, -9.5 + .5 * k, f'encaja el tramo {k + 1} de 5 (nota {("la", "si", "re", "mi", "la agudo")[k]}): el choque es el golpe') for k in range(5)],
 ('puente_remate', remate, 0.0, -5, 'el puente queda completo: cerrojo hondo y acorde (0,25-0,5 s después del tramo 5)'), ('balanza_se_nivela', balanza, 1.20, -10, 'los platos se mueven (0,12 · 0,42 · 0,71 · 0,98 s) y quedan nivelados EN el golpe'),
 ('red_chispea_y_abre', red, .90, -9, 'chispea (0-0,9 s), se abre EN el golpe y los nodos se encienden hacia fuera hasta 1,8 s'), ('globo_se_arma', globo, 1.60, -9, 'las piezas llegan girando alrededor cada vez más deprisa; la última cierra EN el golpe'),
 ('apertura_sin_voz', apertura, .84, -4, 'revelación en silencio (2,5-3 s sin hablar): se abre a los lados, llega arriba EN el golpe y cae a casi nada antes de la siguiente frase'),
 ('cierre_con_cola', cierre, 0.0, -7, 'último plano: golpe blando y acorde que se apaga; el neón se corta a los 2,9 s y la sala sigue hasta ~5 s')]
def main():
    idx = []; hechos = {i['archivo']: i for i in json.loads((AQUI / 'indice.json').read_text(encoding='utf-8'))['sonidos']} if '--faltan' in sys.argv and (AQUI / 'indice.json').is_file() else {}
    for nom, f, g, nivel, para in P:
        if f'{nom}.wav' in hechos and not nom.startswith(('whoosh_', 'planta', 'cierre', 'apertura')): idx.append(hechos[f'{nom}.wav']); continue
        crudo = f(); x = crudo - crudo.mean(axis=1, keepdims=True); x = eq(x, ('hp', 28, .7), ('pk', 1300, .45, -2.5))                   # hueco suave donde vive la voz
        x = para_movil(x, -9.0); fin = np.flatnonzero(np.abs(x).max(0) > np.abs(x).max() * db(-62))[-1] + 200; x = x[:, :min(x.shape[1], fin)]; x = forma(x, .0008, sale=.012 if 'riser' in nom else .06)
        son = O.sonoridad_corta(x.astype(np.float32)); x = x * db(VOZ + nivel - son); pk = pico_real(x); x = x * min(1.0, .84 / pk)
        if nom.startswith(('whoosh_', 'apertura')): k_ = n_(.03); e_ = np.convolve(np.abs(x).max(0), np.ones(k_) / k_, 'same'); g = round(int(np.argmax(e_)) / SR, 3)
        if g == 0.0: m = np.abs(x).max(0); g = round(int(np.argmax(m > m.max() * .1)) / SR, 3)
        S._escribir_wav(AQUI / f'{nom}.wav', x.astype(np.float32)); idx.append({'archivo': f'{nom}.wav', 'dur': round(x.shape[1] / SR, 2), 'golpe': round(g, 3), 'oido_db': round(O.sonoridad_corta(x.astype(np.float32)) - VOZ, 1), 'para': para}); print(idx[-1]['archivo'], idx[-1]['dur'], idx[-1]['golpe'], idx[-1]['oido_db'], round(20 * math.log10(pk * min(1, .84 / pk)), 1), flush=True)
    (AQUI / 'indice.json').write_text(json.dumps({'tono': 'la (la · si · re · mi)', 'sr': SR, 'voz_lufs': VOZ, 'sonidos': idx}, ensure_ascii=False, indent=1), encoding='utf-8')
    (AQUI / 'INDICE.txt').write_text('Paleta del piloto (Estilo 1) · 48 kHz estéreo · todo en LA · a 0 dB ya van a su nivel bajo la voz de orden/video.webm\nCoLOCAR: inicio = segundo del cuadro − golpe\n\n'.replace('CoL', 'COL') + '\n'.join(f"{i['archivo']:34} {i['dur']:5.2f} s  golpe {i['golpe'] if i['golpe'] is not None else '—':>5}  {i['para']}" for i in idx) + '\n', encoding='utf-8')
if __name__ == '__main__': main()
