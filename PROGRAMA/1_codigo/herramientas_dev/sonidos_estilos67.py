# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/sonidos_estilos67.py — fabrica los sonidos propios de los Estilos 6 («revista de lujo»: papel, cuerdas finas, latón y marfil) y 7
# («cartel de cine»: golpes graves secos, metal, tinta y teclas), los de sus pilotos. Todo sintetizado aquí: sin muestras de nadie.
"""   $PY 1_codigo/herramientas_dev/sonidos_estilos67.py <carpeta>      → un WAV de 48 kHz y 24 bits por sonido e indice.json (estilo, golpe = segundo del cuadro, para qué)"""
import json
import pathlib
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def _t(d):
    return np.arange(int(d * SR)) / SR


def bajos(x, fc):
    """Paso bajo suave (dos polos), en el dominio de la frecuencia."""
    z = 2 ** int(np.ceil(np.log2(len(x) + 64)))
    h = 1 / (1 + (np.fft.rfftfreq(z, 1 / SR) / fc) ** 2)
    return np.fft.irfft(np.fft.rfft(x, z, axis=0) * h[:, None], z, axis=0)[:len(x)]


def altos(x, fc):
    return x - bajos(x, fc)


def ruido(d):
    return rng.normal(size=(int(d * SR), 2))


def dos(y):
    return np.stack([y, y], 1)


def sala(x, s=1.2, mezcla=.25, fc=3500):
    """Cola de sala hecha con ruido que se apaga."""
    n = int(s * SR)
    ir = bajos(ruido(s) * np.exp(-np.arange(n) / SR * 5.5 / s)[:, None], fc)
    ir /= np.sqrt((ir ** 2).sum(0))
    m = len(x) + n
    z = 2 ** int(np.ceil(np.log2(m)))
    y = np.fft.irfft(np.fft.rfft(x, z, axis=0) * np.fft.rfft(ir, z, axis=0), z, axis=0)[:m] * mezcla
    y[:len(x)] += x
    return y


def bombo(f0=95., f1=36., d=.9, clic=.5):
    """Un golpe grave: el tono cae de f0 a f1; `clic` = el ataque."""
    t = _t(d)
    y = np.tanh(np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / .035)) / SR) * 2.2) * np.exp(-t / (d * .28))
    return dos(y) + altos(ruido(d) * np.exp(-t / .006)[:, None], 1800) * clic


def metal(f, d=.35, cae=9.):
    t = _t(d)
    y = sum(np.sin(2 * np.pi * f * q * t + rng.random() * 6) * a * np.exp(-t * cae * (1 + q * .35)) for q, a in ((1, 1), (1.47, .7), (2.09, .6), (2.56, .45), (3.4, .35), (4.8, .2)))
    return dos(y * np.minimum(1, t / .0008))


def cuerda(f, d=1.6):
    t = _t(d)
    return dos(sum(np.sin(2 * np.pi * f * n * t) * n ** -1.2 * np.exp(-t * (2.2 + n * 1.1)) for n in range(1, 10)) * np.minimum(1, t / .002))


def aire(d, desde, hasta):
    e = np.sin(np.linspace(0, np.pi, int(d * SR))) ** 1.6
    return bajos(altos(ruido(d), desde), hasta) * e[:, None]


def junta(d, *partes):
    """Suma de (segundo, sonido, volumen en dB, lado −1…1)."""
    y = np.zeros((int(d * SR), 2))
    for t, x, db, pan in partes:
        i = int(t * SR)
        x = x[:len(y) - i] / max(1e-9, np.abs(x).max()) * 10 ** (db / 20)
        y[i:i + len(x)] += x * np.array([1 - max(0, pan), 1 + min(0, pan)])
    return y


def nota(s):
    return 440 * 2 ** (s / 12)


ESCALA = (-3, 2, 4, 5, 9, 12, 14, 16, 17, 21, 24)
# nombre: (estilo, segundo del golpe, para qué, cómo se hace)
SONIDOS = {
    '7 golpe fuerte': (7, 0., 'la palabra o el corte que manda', lambda: sala(bombo(120, 36, 1.2, .8), 1.6, .28, 1800)),
    '7 golpe seco': (7, 0., 'una palabra más, un tomo que cae', lambda: bombo(95, 36, .9, .5)),
    '7 tablero de acero': (7, 0., 'encaja algo grande', lambda: junta(2.4, (0, bombo(120, 34, 1.2, .8), 0, 0), (0, sala(metal(145, 1.2, 3.2), 1.2, .4, 2500), -12, 0))),
    '7 cadena': (7, 0., 'un peso que cuelga', lambda: junta(.6, *[(.022 * j, metal(1900 + rng.random() * 1700, .16, 20), -j * 1.1, rng.random() * .6 - .3) for j in range(7)])),
    '7 engranaje 1.7s': (7, .16, 'algo que gira a dientes', lambda: junta(1.8, *[(.158 * j, metal(820 + 40 * (j % 3), .10, 34), 0, 0) for j in range(11)])),
    '7 teclas que vuelan': (7, .44, 'muchas piezas que se juntan', lambda: junta(.7, *[(.44 * (i / 46) ** .8, altos(ruido(.03) * np.exp(-_t(.03) / .004)[:, None], 900 + 500 * (i % 3)), -4 * rng.random(), rng.random() * 1.2 - .6) for i in range(46)])),
    '7 aspira': (7, .5, 'el medio segundo antes del silencio', lambda: bajos(altos(ruido(.5), 300), 2600) * np.linspace(0, 1, int(.5 * SR))[:, None] ** 3),
    '6 tirantes que se tensan': (6, .57, 'líneas que se dibujan una a una', lambda: sala(junta(2.4, *[(i * .026, cuerda(nota(ESCALA[i * len(ESCALA) // 22] - (0 if i % 2 else 12))), i * .15 - 3, -.7 + 1.4 * i / 22) for i in range(22)]), 1.6, .5, 5000)),
    '6 movil de laton': (6, 0., 'algo que se mece y busca su sitio', lambda: sala(junta(2.8, *[(j * .31, metal(nota(q), 1.8, 2.6), -j * .5, -.4 + .27 * j) for j, q in enumerate((17, 21, 24, 29))]), 1.8, .5, 6000)),
    '6 tipos de marfil': (6, .76, 'piezas que encajan', lambda: sala(junta(1.2, *[(.76 * (i / 27) ** .85, altos(bombo(900 + rng.random() * 500, 500, .09, .4), 250), -4 * rng.random(), rng.random() - .5) for i in range(27)]), .5, .25, 3500)),
    '6 se posa': (6, 0., 'el objeto toca el papel', lambda: sala(bombo(80, 46, .9, .05), 1.8, .4, 1200)),
    '6 pluma': (6, .19, 'un titular que se escribe', lambda: altos(ruido(.38), 2500) * (np.sin(np.linspace(0, np.pi, int(.38 * SR))) ** 1.5 * (.6 + .4 * np.sin(np.linspace(0, 60, int(.38 * SR)))))[:, None]),
    '6 tira que se desliza': (6, .3, 'una foto que llega', lambda: aire(.6, 350, 2800)),
    '6 hoja que cae': (6, .72, 'algo ligero que baja', lambda: junta(1.0, (0, aire(.8, 900, 6500), 0, .2), (.72, bombo(170, 90, .18, .05), -3, 0))),
}


def guardar(ruta, x, pico=.89):
    x = x / max(1e-9, np.abs(x).max()) * pico
    n = min(len(x), int(.01 * SR))
    x[-n:] *= np.linspace(1, 0, n)[:, None]
    y = (np.clip(x, -1, 1) * 8388607).astype('<i4')
    with wave.open(str(ruta), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(y.reshape(-1, 1).view('u1').reshape(-1, 4)[:, :3].tobytes())


def main(carpeta):
    c = pathlib.Path(carpeta).resolve()
    if pathlib.Path(__file__).resolve().parent.parent.parent in c.parents:
        raise SystemExit('la salida, fuera del proyecto')
    c.mkdir(parents=True, exist_ok=True)
    ind = []
    for nombre, (estilo, golpe, para, hacer) in SONIDOS.items():
        x = hacer()
        guardar(c / f'{nombre}.wav', x)
        ind.append({'archivo': f'{nombre}.wav', 'estilo': estilo, 'golpe': golpe, 'dura': round(len(x) / SR, 2), 'para': para})
    (c / 'indice.json').write_text(json.dumps(ind, ensure_ascii=False, indent=1), encoding='utf-8')
    print(len(ind), 'sonidos en', c)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__))
