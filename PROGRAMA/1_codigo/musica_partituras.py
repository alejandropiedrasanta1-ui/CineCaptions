# -*- coding: utf-8 -*-
# 1_codigo/musica_partituras.py — Qué toca la música propia en cada estilo (musica_propia la coloca en el tiempo y la mezcla).
#   ESTILOS[n]  pulso, acordes, escala y equilibrio (LUFS de cada grupo de instrumentos, cuánto va a la sala y qué se aparta con el bombo)
#   compas()    las notas de un compás según su fuerza (0 casi nada … 4 todo)   ·   golpe() la palabra grande   ·   subida() el aire de antes
#   canto()     la frase que canta en los huecos sin voz                        ·   final() el último acorde
# El carácter de cada uno sale de los videos de muestra: 1 sintetizador que late · 2 piano de fieltro · 3 clics y bajo corto · 4 contrabajo y láminas ·
# 5 cuerdas pellizcadas y arpa · 6 piano, cuerdas finas y latón · 7 arcos cortos y tambores · 8 cuerda de nailon · 9 fieltro y loza.
import math

import musica_instrumentos as I

BRILLO = (0.15, 0.30, 0.50, 0.74, 1.0)              # lo que se abre cada fuerza
MENOR, MAYOR = (0, 3, 5, 7, 10), (0, 2, 4, 7, 9)    # pentatónicas: ninguna nota choca con estos acordes

# acorde = (bajo, (voces…)). A, B y C son vueltas de 4 compases; 'dom' va antes del final y 'fin' es el último
ESTILOS = {
    1: {'bpm': 107, 'raiz': 9, 'modo': 'menor', 'escala': MENOR, 'canta': (69, 84), 'sala': (2.4, 4600, 0.022, 0.42), 'satura': 1.5, 'eco': (3, 0.42, 2600),
        'A': [(33, (57, 64, 69, 71)), (29, (57, 60, 64, 69)), (31, (59, 62, 64, 69)), (33, (57, 60, 64, 71))],
        'B': [(29, (57, 60, 64, 67)), (38, (57, 62, 64, 69)), (28, (59, 62, 64, 69)), (33, (57, 64, 69, 71))],
        'C': [(36, (55, 60, 64, 71)), (31, (59, 62, 67, 69)), (29, (57, 60, 64, 69)), (28, (59, 62, 64, 69))],
        'dom': (28, (59, 62, 64, 69)), 'fin': (33, (57, 64, 69, 71, 76)),
        'lufs': {'punta': -17.5, 'colchon': -23.0, 'grave': -22.5, 'bat': -20.5, 'caja': -25.0, 'plato': -33.0, 'canto': -21.0, 'aire': -29.0, 'golpe': -19.0},
        'envio': {'colchon': 0.30, 'punta': 0.35, 'caja': 0.7, 'canto': 0.6, 'plato': 0.4, 'bat': 0.05, 'golpe': 0.35, 'aire': 0.2}, 'bomba': (0.5, 'colchon', 'grave', 'punta')},
    2: {'bpm': 70, 'raiz': 9, 'modo': 'mayor', 'escala': MAYOR, 'canta': (69, 85), 'sala': (1.9, 4200, 0.018, 0.34), 'satura': 1.2,
        'A': [(45, (52, 57, 61, 64, 71)), (42, (49, 57, 61, 64, 69)), (38, (50, 57, 62, 66, 69)), (40, (52, 56, 62, 64, 71))],
        'B': [(38, (50, 57, 61, 66, 69)), (37, (52, 57, 61, 64, 73)), (42, (49, 57, 61, 64, 69)), (40, (52, 57, 59, 64, 71))],
        'C': [(35, (50, 54, 57, 62, 69)), (40, (52, 56, 59, 64, 71)), (45, (52, 57, 61, 64, 69)), (42, (49, 57, 61, 64, 69))],
        'dom': (40, (52, 56, 59, 62, 64)), 'fin': (33, (52, 57, 61, 64, 69)),
        'lufs': {'punta': -17.5, 'colchon': -26.0, 'grave': -22.0, 'arcos': -26.0, 'papel': -36.0, 'bat': -28.0, 'canto': -21.0, 'aire': -34.0, 'golpe': -20.0},
        'envio': {'colchon': 0.3, 'punta': 0.5, 'grave': 0.25, 'arcos': 0.5, 'papel': 0.3, 'canto': 0.7, 'golpe': 0.5, 'aire': 0.3}},
    3: {'bpm': 120, 'raiz': 9, 'modo': 'menor', 'escala': MENOR, 'canta': (72, 88), 'sala': (0.9, 6000, 0.010, 0.22), 'satura': 1.6, 'eco': (3, 0.38, 3200),
        'A': [(33, (69, 72, 76)), (29, (69, 72, 77)), (38, (65, 69, 74)), (28, (67, 71, 76))],
        'B': [(29, (65, 69, 72)), (31, (67, 71, 74)), (33, (69, 72, 76)), (33, (67, 72, 76))],
        'C': [(38, (65, 69, 72)), (31, (65, 71, 74)), (36, (64, 67, 72)), (28, (68, 71, 76))],
        'dom': (28, (68, 71, 74)), 'fin': (33, (57, 64, 69, 76)),
        'lufs': {'punta': -20.0, 'colchon': -26.0, 'grave': -20.0, 'bat': -20.0, 'caja': -24.5, 'plato': -33.0, 'clic': -29.0, 'canto': -21.5, 'aire': -30.0, 'golpe': -19.0},
        'envio': {'colchon': 0.3, 'punta': 0.35, 'caja': 0.35, 'clic': 0.4, 'canto': 0.4, 'golpe': 0.3, 'aire': 0.2}, 'bomba': (0.45, 'colchon', 'grave', 'punta')},
    4: {'bpm': 111, 'raiz': 4, 'modo': 'menor', 'escala': MENOR, 'canta': (71, 86), 'swing': 0.15, 'sala': (0.28, 6000, 0.004, 0.20), 'satura': 1.6,
        'A': [(40, (64, 67, 71, 74)), (45, (64, 67, 69, 72)), (36, (64, 67, 71, 76)), (38, (62, 64, 69, 74))],
        'B': [(40, (64, 67, 71, 74)), (43, (62, 67, 71, 74)), (45, (64, 67, 69, 72)), (36, (64, 67, 71, 76))],
        'C': [(36, (64, 67, 71, 76)), (43, (62, 67, 71, 74)), (38, (62, 64, 69, 74)), (40, (64, 67, 71, 74))],
        'dom': (38, (62, 64, 69, 74)), 'fin': (40, (64, 71, 76)),
        'lufs': {'grave': -19.0, 'punta': -19.0, 'bat': -20.5, 'colchon': -30.0, 'canto': -20.5, 'aire': -34.0, 'golpe': -19.0},
        'envio': {'punta': 1.0, 'bat': 0.5, 'canto': 1.0, 'golpe': 0.6, 'colchon': 0.4}},
    5: {'bpm': 100, 'pasos': 12, 'raiz': 7, 'modo': 'mayor', 'escala': MAYOR, 'canta': (71, 88), 'sala': (1.7, 5600, 0.018, 0.34), 'satura': 1.4,
        'A': [(43, (59, 62, 69)), (40, (59, 62, 67)), (48, (60, 64, 69)), (45, (60, 64, 67))],
        'B': [(38, (57, 62, 67)), (47, (59, 62, 67)), (48, (60, 64, 67)), (42, (57, 62, 66))],
        'C': [(40, (59, 64, 67)), (48, (60, 64, 67)), (43, (59, 62, 67)), (38, (57, 62, 64))],
        'dom': (38, (57, 62, 66)), 'fin': (43, (59, 62, 67, 71)),
        'lufs': {'grave': -18.5, 'punta': -20.0, 'arcos': -25.0, 'vidrio': -24.0, 'papel': -33.0, 'canto': -21.5, 'aire': -34.0, 'golpe': -19.0},
        'envio': {'grave': 0.5, 'punta': 0.55, 'arcos': 0.45, 'vidrio': 0.9, 'canto': 0.6, 'papel': 0.3, 'golpe': 0.5}},
    6: {'bpm': 72, 'raiz': 2, 'modo': 'mayor', 'escala': MAYOR, 'canta': (69, 86), 'sala': (2.4, 4800, 0.024, 0.38), 'satura': 1.2,
        'A': [(38, (50, 57, 61, 66)), (35, (47, 54, 59, 66)), (42, (54, 57, 61, 68)), (40, (52, 57, 64, 69))],
        'B': [(43, (55, 62, 66, 71)), (38, (50, 57, 61, 66)), (40, (52, 59, 64, 67)), (45, (52, 57, 61, 64))],
        'C': [(35, (47, 54, 59, 66)), (43, (55, 62, 66, 71)), (38, (50, 57, 62, 66)), (45, (52, 57, 62, 64))],
        'dom': (45, (52, 57, 61, 64)), 'fin': (38, (50, 57, 62, 66, 74)),
        'lufs': {'punta': -17.5, 'arcos': -24.0, 'grave': -24.0, 'metal': -25.0, 'papel': -35.0, 'canto': -22.0, 'aire': -34.0, 'golpe': -20.0},
        'envio': {'punta': 0.5, 'arcos': 0.55, 'grave': 0.2, 'metal': 0.6, 'papel': 0.3, 'canto': 0.7, 'golpe': 0.5}},
    7: {'bpm': 92, 'raiz': 2, 'modo': 'menor', 'escala': MENOR, 'canta': (69, 86), 'sala': (1.9, 3800, 0.026, 0.36), 'satura': 1.6,
        'A': [(38, (50, 57, 62, 65)), (34, (50, 53, 58, 65)), (41, (48, 57, 60, 65)), (36, (48, 55, 60, 64))],
        'B': [(43, (50, 55, 58, 62)), (38, (50, 57, 62, 65)), (34, (50, 53, 58, 62)), (33, (49, 52, 57, 64))],
        'C': [(34, (50, 53, 58, 62)), (36, (48, 55, 60, 64)), (38, (50, 57, 62, 65)), (38, (50, 57, 62, 69))],
        'dom': (33, (49, 52, 57, 61)), 'fin': (38, (50, 57, 62, 69)),
        'lufs': {'punta': -19.0, 'bat': -20.0, 'grave': -25.0, 'colchon': -26.0, 'teclas': -22.0, 'reloj': -33.0, 'canto': -21.5, 'aire': -29.0, 'golpe': -18.0},
        'envio': {'punta': 0.4, 'bat': 0.35, 'colchon': 0.3, 'teclas': 0.7, 'reloj': 0.3, 'canto': 0.7, 'golpe': 0.45, 'aire': 0.3}},
    8: {'bpm': 84, 'raiz': 2, 'modo': 'mayor', 'escala': MAYOR, 'canta': (69, 86), 'sala': (1.5, 4800, 0.016, 0.30), 'satura': 1.25,
        'A': [(38, (50, 57, 62, 66)), (35, (47, 54, 62, 66)), (43, (50, 55, 59, 62)), (45, (52, 57, 62, 64))],
        'B': [(43, (50, 55, 59, 62)), (42, (50, 57, 62, 66)), (40, (52, 55, 59, 62)), (45, (52, 57, 61, 64))],
        'C': [(35, (47, 54, 62, 66)), (43, (50, 55, 59, 62)), (38, (50, 57, 62, 66)), (45, (52, 57, 61, 64))],
        'dom': (45, (52, 57, 61, 64)), 'fin': (38, (50, 57, 62, 66, 74)),
        'lufs': {'punta': -17.5, 'colchon': -25.5, 'arcos': -26.0, 'vidrio': -25.0, 'bat': -27.0, 'papel': -33.0, 'canto': -21.0, 'aire': -34.0, 'golpe': -20.0},
        'envio': {'punta': 0.45, 'colchon': 0.3, 'arcos': 0.5, 'vidrio': 0.9, 'bat': 0.3, 'canto': 0.6, 'golpe': 0.5}},
    9: {'bpm': 68, 'raiz': 9, 'modo': 'mayor', 'escala': MAYOR, 'canta': (69, 88), 'sala': (2.2, 5200, 0.022, 0.40), 'satura': 1.15,
        'A': [(45, (57, 61, 64)), (42, (54, 57, 61)), (38, (54, 57, 62)), (40, (56, 59, 64))],
        'B': [(38, (54, 57, 62)), (37, (57, 61, 64)), (35, (54, 57, 62)), (40, (57, 59, 64))],
        'C': [(42, (54, 57, 61)), (38, (54, 57, 62)), (45, (57, 61, 64)), (40, (56, 59, 64))],
        'dom': (40, (56, 59, 62, 64)), 'fin': (45, (57, 61, 64, 69)),
        'lufs': {'punta': -17.5, 'colchon': -25.0, 'arcos': -26.0, 'vidrio': -26.5, 'papel': -36.0, 'canto': -21.0, 'aire': -34.0, 'golpe': -20.0},
        'envio': {'punta': 0.55, 'colchon': 0.35, 'arcos': 0.5, 'vidrio': 0.9, 'canto': 0.7, 'golpe': 0.55}},
}


class Hoja:
    """Las notas de toda la pieza: (segundo, grupo, fuerza, lado, receta de la nota)."""

    def __init__(self, fin=1e9):
        self.notas, self.bombos, self.fin = [], [], fin

    def pon(self, grupo, t, g, p, que, *a, **k):
        if -0.0005 <= t < self.fin and g > 0:
            self.notas.append((max(0.0, t), grupo, float(g), float(p), (que, a, tuple(sorted(k.items())))))

    def bombo(self, grupo, t, g, *a, **k):
        """Un golpe de los que apartan al resto."""
        if -0.0005 <= t < self.fin:
            self.bombos.append((t, min(1.0, g)))
            self.pon(grupo, t, g, 0, *a, **k)


class Compas:
    """Un compás por tocar: dónde empieza, cuánto dura un paso, su acorde y su fuerza `v`."""

    def __init__(self, i, t, largo, pasos, swing, acorde, v, fr, semilla, primero=False, seg=None):
        self.i, self.t, self.L, self.pasos, self.swing = i, t, largo, pasos, swing
        self.b, self.ac = acorde
        self.v, self.f, self.fr, self.semilla, self.primero = v, BRILLO[v], fr, semilla, primero
        self.p = largo / pasos
        self.ini = max(0.0, t)                                   # (el primero puede venir empezado: el video no arranca en el 1)
        self.dura = (seg if seg is not None else t + largo) - self.ini

    def en(self, k):
        return self.t + k * self.p + (self.swing * self.p if k % 2 else 0.0)

    def mano(self, *x):
        return float(I.azar(self.semilla, 'mano', self.i, *x).uniform(0.88, 1.06))

    def pulso(self, k):
        """Como `en`, con los milésimos de una persona."""
        return max(0.0, self.en(k) + float(I.azar(self.semilla, 'dedo', self.i, k).normal(0, 0.004))) if self.en(k) >= 0 else self.en(k)


def _cama(h, c, grupo, que, ns, sobra=0.45, g=None, a=0.12, **k):
    """Lo que sostiene el acorde, enlazado con el siguiente."""
    if c.dura > 0.15:
        h.pon(grupo, c.ini, (0.35 + 0.65 * c.f) if g is None else g, 0, que, tuple(ns), round(c.dura + sobra, 3), a=0.9 if c.primero else a, r=sobra, **k)


ARPEGIO = (0, 2, 1, 3, 2, 4, 3, 1, 0, 2, 4, 3, 5, 4, 2, 1)


def _c1(h, c):
    """Sintetizador que late, colchón analógico y grave de sala; en lo más alto, bajo a corcheas y ritmo entero."""
    f, v = c.f, c.v
    _cama(h, c, 'colchon', 'colchon', c.ac, fc=(260 + 500 * f, 600 + 3200 * f ** 1.5), s=c.b % 5)
    if v < 4:
        h.pon('grave', c.ini, 0.35 if v < 2 else 0.55 + 0.35 * f, 0, 'bajo', c.b, round(c.dura, 3), fc=160 + 420 * f, aire=0.25 + 0.3 * f)
    else:
        for k in range(0, 16, 2):
            h.pon('grave', c.en(k), (1.0 if k % 8 == 0 else 0.8) * c.mano('g', k), 0, 'bajo', c.b + (12 if k in (6, 14) else 0), round(2.2 * c.p, 3), fc=520, aire=0.6, cae=0.22)
    esc = [*c.ac, *[x + 12 for x in c.ac]]
    for k in range(0, 16, 2 if v <= 1 else 1):
        if v == 0 and k % 4:
            continue
        h.pon('punta', c.en(k), 0.5 * (1, 0.5, 0.72, 0.55)[k % 4] * (0.55 + 0.45 * f) * c.mano(k), 0.45 * math.sin(k * 0.8), 'punteo',
              esc[ARPEGIO[k] % len(esc)] + (12 if v == 4 and k % 8 == 5 else 0), 0.32, fc=round(900 + 5600 * f * (0.7 + 0.3 * math.sin(k * 0.39))),
              cierra=round(0.10 + 0.06 * f, 3), s=k % 3, cae=round(0.11 + 0.05 * f, 3))
    for k in {2: (0,), 3: (0, 10), 4: (0, 8, 10)}.get(v, ()):
        h.bombo('bat', c.en(k), 0.85 if k == 0 else 0.7, 'bombo', (115, 45), 0.2, 0.18, k % 3)
    for k in {3: (8,), 4: (4, 12)}.get(v, ()):
        h.pon('caja', c.en(k), 0.42 * c.mano('c', k), 0, 'caja', k % 3)
    for k in range(0 if v >= 2 else 16, 16, 1 if v == 4 else 2):
        h.pon('plato', c.en(k), 0.075 * (1 if k % 4 == 2 else 0.5) * c.mano('p', k), 0.25 * (-1) ** k, 'hierro', k % 4, 0.05 if k % 4 == 2 else 0.022)


def _c2(h, c):
    """Piano de fieltro que camina despacio sobre un colchón de papel."""
    f, v, ac = c.f, c.v, c.ac
    _cama(h, c, 'colchon', 'colchon', ac[:4], sobra=0.9, a=0.5, forma='dulce', fc=(300 + 300 * f, 700 + 900 * f), s=c.b % 5)
    h.pon('grave', c.pulso(0), 0.55 + 0.35 * f, 0, 'fieltro', c.b, 4.0, s=0)
    if v >= 3:
        h.pon('grave', c.pulso(8), 0.4, 0, 'fieltro', c.b + 12 if c.b < 40 else c.b, 3.0, s=1)
    sube = (ac[2], ac[4], ac[3], ac[2] + 12, ac[4], ac[3] + 12)
    pasos = {0: (8,), 1: (4, 8, 12), 2: (2, 4, 6, 8, 10, 12), 3: (2, 4, 6, 8, 10, 12, 14), 4: (0, 2, 4, 6, 7, 8, 10, 12, 14)}[v]
    for j, k in enumerate(pasos):
        m = sube[(j + (c.fr % 2) * (v >= 2)) % 6]
        h.pon('punta', c.pulso(k), (0.34 + 0.22 * f) * c.mano(k) * (1.15 if k % 8 == 0 else 1.0), (-0.28, 0.28)[j % 2], 'fieltro', m, 3.0, s=j % 3)
        if v == 4 and k % 8 == 0:
            h.pon('punta', c.pulso(k), 0.36, 0.1, 'fieltro', m + 12, 3.0, s=2)
    if v >= 3:
        _cama(h, c, 'arcos', 'cuerdas', ac[1:4], sobra=0.9, a=0.6, g=0.5 + 0.5 * (v == 4), fc=(480, 1000 + 500 * (v == 4)), s=c.b % 5)
        for k in (4, 12):
            h.pon('papel', c.en(k) - 0.03, 0.06 * c.mano('c', k), 0.3 * (-1) ** (k // 4), 'cepillo', k % 5, 0.16)
        for k in (0, 10) if v == 4 else (0,):
            h.pon('bat', c.en(k), 0.7 if k == 0 else 0.45, 0, 'bombo', (78, 43), 0.2, 0.03, 0)


def _c3(h, c):
    """Ritmo de clics de ratón, bajo corto y acordes a contratiempo."""
    f, v = c.f, c.v
    _cama(h, c, 'colchon', 'colchon', c.ac, fc=(240 + 260 * f, 500 + 1200 * f), s=c.b % 5, g=0.5 + 0.4 * f)
    for a in (0, 8):
        for k, q in ((0, 0), (2, 12), (3, 0), (5, 7), (7, 0)):
            if v >= 3 or v == 2 and k in (0, 3, 7) or v <= 1 and k == 0:
                h.pon('grave', c.en(a + k), (0.9 if k == 0 else 0.62) * (0.5 + 0.5 * f) * c.mano('g', a + k), 0, 'bajo', c.b + q, 0.26 if v >= 2 else 0.5,
                      fc=380 + 500 * f, aire=0.5, cae=0.15 if v >= 2 else 0.4)
    for k in {2: (0, 8), 3: (0, 4, 8, 12), 4: (0, 4, 8, 12)}.get(v, ()):
        h.bombo('bat', c.en(k), 0.9 if k % 8 == 0 else 0.8, 'bombo', (118, 47), 0.16, 0.28, k % 3)
    if v >= 2:
        for k in (4, 12):
            h.pon('caja', c.en(k), (0.3 if v == 2 else 0.55) * c.mano('c', k), 0.05, 'palma' if v >= 3 else 'chasca', k % 3)
    if v >= 2:
        for k in range(16):
            if v == 4 or k % 4 == 2 or v == 3 and k % 2 == 0:
                h.pon('plato', c.en(k), 0.075 * (0.4, 0.25, 1.0, 0.35)[k % 4] * c.mano('p', k), (-0.3, 0.3)[k % 2], 'hierro', k % 4, 0.05 if k % 4 == 2 else 0.018)
    for k in ((3, 6, 11, 14), (3, 7, 10, 13))[c.i % 2] if v >= 1 else (6,):
        h.pon('clic', c.en(k), 0.30 * c.mano('r', k), (-0.5, 0.5)[k % 2], 'cuerpo', (2600, 1900, 3200)[k % 3], I.RATON, 0.12, s=k % 3)
    for k in {0: (), 1: (2,), 2: (2, 10), 3: (2, 6, 10), 4: (2, 6, 10, 14)}[v]:
        for j, m in enumerate(c.ac):
            h.pon('punta', c.en(k) + 0.003 * j, 0.42 * (0.6 + 0.4 * f) * (1 if k % 8 == 2 else 0.7), (j - 1) * 0.4, 'punteo', m, 0.36, fc=round(900 + 3400 * f), cierra=0.09, s=j, cae=0.12)


OSTINATO = (0, None, None, 2, None, None, 1, None, 3, None, None, 2, None, 1, None, None)
PASEO = ((0, 0), (3, 0), (6, 12), (10, 0), (14, 7))


def _c4(h, c):
    """Contrabajo, láminas de madera y chasquidos: seco, con mucho hueco."""
    v, ac = c.v, c.ac
    if v <= 1 and c.dura > 0.15:
        _cama(h, c, 'colchon', 'colchon', ac[:3], forma='dulce', fc=(300, 700), a=0.4, g=0.8, s=1)
    for k in range(16):
        t, m = c.en(k), c.mano(k)
        for x, o in PASEO:
            if k == x and (v >= 3 or v == 2 and x != 14 or x in (0, 10) and v == 1 or x == 0):
                h.pon('grave', t, (0.95 if x == 0 else 0.72) * m, 0, 'contrabajo', c.b + o, 0.55 if x != 14 else 0.25, s=k % 4, cae=0.30 if v > 1 else 0.45)
        if OSTINATO[k] is not None and (v >= 2 or k in (0, 6)):
            h.pon('punta', t, (0.42 if v > 1 else 0.30) * m, (-0.35, 0.3)[k % 4 > 1], 'lamina', ac[OSTINATO[k]] + (12 if v == 4 and k == 8 else 0), 0.45, 0.12, 0.3, k % 4)
        if v >= 3 and k in (5, 15):
            h.pon('punta', t, 0.3 * m, 0.5, 'lamina', ac[(k // 3) % 4] - 12, 0.4, 0.10, 0.4, k % 4)
        if v >= 1 and (k == 12 or k == 4 and v >= 2):
            h.pon('bat', t, 0.33 * m, 0.15, 'chasca', k % 5)
        if v >= 2 and k == 0 or v >= 3 and k in (7, 10):
            h.pon('bat', t, (0.75 if k != 7 else 0.45) * m, 0, 'bombo', (135, 58), 0.075, 0.35, k % 3)
        if v >= 2 and k in (3, 10) or v == 4 and k in (6, 13, 15):
            h.pon('bat', t, 0.17 * m, (-0.35, 0.35)[k % 2], 'aro', k % 4)
        if v == 4 and k % 2 == 0:
            h.pon('bat', t, 0.05 * m, 0.25, 'hierro', k % 4, 0.012, 9000)


MOTIVO5 = (74, None, 76, 79, None, 78, None, None, 76, 74, None, 71)


def _cerca(m, ac, lo=60, hi=88):
    """La nota del acorde más cercana a m (en cualquier octava)."""
    return min((x for a in ac for x in range(a % 12, 128, 12) if lo <= x <= hi), key=lambda x: (abs(x - m), x))


def _c5(h, c):
    """Seis por ocho: cuerdas pellizcadas, arpa, celesta y roce de papel."""
    f, v, b, ac = c.f, c.v, c.b, c.ac
    _cama(h, c, 'arcos', 'cuerdas', (b - 12 if b >= 45 else b, *ac), sobra=0.5, a=0.16, g=0.25 + 0.75 * f, fc=(420 + 300 * f, 700 + 1500 * f), s=b % 5)
    for k in range(12):
        t, m, q = c.en(k), c.mano(k), k % 6
        if q in (0, 3) and (v >= 1 or q == 0):
            h.pon('grave', t, (0.85 if q == 0 else 0.55) * (0.55 + 0.45 * f) * m, -0.1, 'pizzicato', b if q == 0 else b + 7 if b < 45 else b - 5, k % 3)
        elif q in (2, 5) and v >= 1:
            for j, x in enumerate(ac[1:3]):
                h.pon('grave', t + 0.004 * j, 0.25 * (0.45 + 0.55 * f) * m, 0.25, 'pizzicato', x + (12 if v == 4 else 0), (k + j) % 3)
        if v >= 2 or v == 1 and q in (0, 2, 4):
            h.pon('punta', t, (0.20 + 0.16 * f) * m, 0.35 * math.sin(k * 1.1), 'arpa', (b + 12, ac[0], ac[1], ac[2], ac[1] + 12, ac[2])[q], 1.4, s=0)
        if v >= 2:
            h.pon('papel', t - 0.03, 0.055 * (1.5 if q in (0, 3) else 0.8) * (0.5 + 0.6 * f) * m, (-0.4, 0.4)[k % 2], 'cepillo', k % 5, 0.13 if q in (0, 3) else 0.08)
        if MOTIVO5[k] and v >= 2 and c.fr in (0, 2):
            h.pon('vidrio', t, 0.17 * (0.6 + 0.5 * f) * m, 0.3 * math.cos(k), 'celesta', _cerca(MOTIVO5[k], ac, 67), 1.3, 0.5)


def _c6(h, c):
    """Piano que se posa, cuerdas finas, latón y papel: nada golpea."""
    f, v, b, ac = c.f, c.v, c.b, c.ac
    for j, m in enumerate((b, *ac)):
        if c.t >= -0.02:
            h.pon('punta', c.t + 0.06 * j, (0.62 - 0.05 * j) * (0.7 + 0.3 * f) * c.mano('a', j), -0.3 + 0.15 * j, 'fieltro', m, 4.4, s=0)
    alto = [m + 12 for m in ac[-3:]]
    for j, k in enumerate({0: (), 1: (10,), 2: (6, 10), 3: (6, 8, 10, 14), 4: (4, 6, 8, 10, 12, 14)}[v]):
        h.pon('punta', c.pulso(k), (0.26 + 0.12 * f) * c.mano(k), (0.3, -0.2)[j % 2], 'fieltro', alto[(j + c.fr) % 3], 3.4, s=1 + j % 2)
    if v >= 1:
        _cama(h, c, 'arcos', 'cuerdas', (ac[-1], ac[-2] + 12), sobra=0.9, a=0.55, g=0.35 + 0.55 * f, fc=(700 + 400 * f, 1300 + 1300 * f), s=b % 5)
    if v >= 2:
        h.pon('grave', c.en(0), 0.8 * c.mano('g'), 0, 'contrabajo', b, 1.0, s=0, cae=0.5)
        if v >= 3:
            h.pon('grave', c.en(10), 0.5, 0, 'contrabajo', b + 7 if b < 40 else b - 5, 0.7, s=1, cae=0.4)
            for k in (4, 12):
                h.pon('papel', c.en(k) - 0.04, 0.06 * c.mano('c', k), 0.25 * (-1) ** (k // 4), 'cepillo', k % 5, 0.18)
    if v == 4:
        _cama(h, c, 'metal', 'laton', (b + 12, ac[1], ac[2]), sobra=0.7, a=0.25, g=0.8, fc=900, s=b % 3)


PULSO7 = (2, 2, 3, 2, 1, 2, 3, 2)


def _c7(h, c):
    """Arcos cortos que no paran, tambores grandes, un reloj y teclas graves."""
    f, v, b, ac = c.f, c.v, c.b, c.ac
    h.pon('grave', c.ini, 0.6 + 0.4 * f, 0, 'fondo', (b - 12 if b >= 36 else b, b - 5 if b >= 36 else b + 7), round(c.dura + 0.35, 3), s=c.i % 3)
    _cama(h, c, 'colchon', 'cuerdas', (b + 12 if b < 40 else b, *ac[:2]), sobra=0.6, a=0.4, g=0.45 + 0.55 * f, fc=(260 + 200 * f, 500 + 900 * f), s=b % 5)
    if v >= 1:
        for k in range(0, 16, 1 if v == 4 else 2):
            q = k // 2 if k % 2 == 0 else None
            fuerte = k in (0, 6, 12) if v < 4 else k in (0, 3, 6, 10, 12)
            m = ac[PULSO7[q]] if q is not None else ac[2]
            h.pon('punta', c.en(k), (0.75 if fuerte else 0.42) * (0.45 + 0.55 * f) * c.mano(k), 0.15 * (-1) ** (k // 2), 'arcos_cortos', (m,) if v < 3 else (m, m - 12), 0.2,
                  fc=round(700 + 2300 * f * (1.0 if fuerte else 0.6)), s=k % 3)
    if v in (1, 2):
        for k in range(0, 16, 4):
            h.pon('reloj', c.en(k), 0.10 * (1 if k % 8 == 0 else 0.7), (-0.2, 0.2)[(k // 4) % 2], 'cuerpo', (2300, 1750)[(k // 4) % 2], I.RATON, 0.12, s=1)
    if v >= 2:
        h.pon('teclas', c.pulso(0), 0.6 + 0.2 * f, 0, 'fieltro', b if b >= 36 else b + 12, 3.6, s=0)
        h.pon('teclas', c.pulso(0) + 0.01, 0.35, 0.1, 'fieltro', (b if b >= 36 else b + 12) + 12, 3.6, s=1)
    for k, g in {2: ((0, 0.55),), 3: ((0, 0.9), (6, 0.45), (10, 0.6)), 4: ((0, 1.0), (3, 0.5), (6, 0.6), (10, 0.8), (12, 0.45), (14, 0.5))}.get(v, ()):
        h.bombo('bat', c.en(k), g * c.mano('t', k), 'tambor', k % 3)
    if v == 4:
        for k in (4, 12):
            h.pon('bat', c.en(k), 0.10, 0.2, 'cuerpo', 830, I.METAL, 0.7, s=k % 2)


def _c8(h, c):
    """Cuerda de nailon punteada sobre un pedal cálido, con vidrio y nogal."""
    f, v, b, ac = c.f, c.v, c.b, c.ac
    _cama(h, c, 'colchon', 'colchon', (b + 12 if b < 40 else b, *ac[1:]), sobra=0.9, a=0.6, forma='dulce', fc=(280 + 200 * f, 650 + 700 * f), s=b % 5)
    dedos = ((0, b), (2, ac[1]), (4, ac[2]), (6, ac[3]), (8, ac[0]), (10, ac[2]), (12, ac[3] if c.fr % 2 else ac[1] + 12), (14, ac[2]))
    for k, m in dedos:
        if v >= 2 or v == 1 and k in (0, 4, 6, 10) or k in (0, 6):
            h.pon('punta', c.pulso(k), (0.95 if k == 0 else 0.7 if k == 8 else 0.55) * (0.62 + 0.38 * f) * c.mano(k), 0 if m < 50 else 0.3 * math.sin(k), 'cuerda', m, 2.4,
                  s=k % 3, brillo=0.5 if v < 3 else 0.72)
    if v >= 3:
        for k, m in ((3, ac[3] + 12), (7, ac[2] + 12), (11, ac[1] + 12)) if v == 4 else ((7, ac[2] + 12),):
            h.pon('punta', c.pulso(k), 0.34 * c.mano('a', k), 0.35, 'cuerda', m, 1.8, s=1, brillo=0.75)
        for k in (4, 12):
            h.pon('bat', c.en(k), 0.32 * c.mano('m', k), 0.1, 'cuerpo', 165, I.MADERA, 0.4, s=k % 2)
        for k in range(0, 16, 2):
            h.pon('papel', c.en(k) - 0.02, 0.05 * (1.3 if k % 8 == 4 else 0.7) * c.mano('p', k), (-0.3, 0.3)[(k // 2) % 2], 'cepillo', k % 5, 0.09)
        h.bombo('bat', c.en(0), 0.55, 'bombo', (82, 44), 0.18, 0.03, 0)
    if v >= 2 and c.fr % 2 == 0:
        for k, m in ((6, 78), (11, 74)):
            h.pon('vidrio', c.pulso(k), 0.18 * c.mano('v', k), -0.35 + 0.06 * k, 'celesta', _cerca(m, ac, 72), 1.8, 0.8)
    if v == 4:
        _cama(h, c, 'arcos', 'cuerdas', ac[1:], sobra=0.8, a=0.5, g=0.9, fc=(600, 1700), s=b % 5)


CANTO9 = ((0, 0), (4, 2), (6, 1), (10, 3), (12, 2), (14, 1))


def _c9(h, c):
    """Piano de fieltro con mucho aire y alguna pieza de loza."""
    f, v, b, ac = c.f, c.v, c.b, c.ac
    _cama(h, c, 'colchon', 'colchon', (b + 12, *ac), sobra=1.0, a=0.6, forma='dulce', fc=(320 + 240 * f, 800 + 900 * f), s=b % 5)
    h.pon('punta', c.pulso(0), 0.62 + 0.2 * f, -0.1, 'fieltro', b, 4.4, s=0)
    voces = (ac[0] + 12, ac[1] + 12, ac[2] + 12, ac[0] + 24)
    for j, (k, q) in enumerate(CANTO9):
        if (v >= 3 or v == 2 and k in (4, 6, 10, 12) or v == 1 and k in (4, 10) or k == 6) and not (k == 0 and v < 4):
            h.pon('punta', c.pulso(k), (0.36 + 0.16 * f) * c.mano(k), 0.25 * (-1) ** j, 'fieltro', voces[(q + c.fr) % 4], 3.6, s=j % 3)
    if v >= 3:
        for j, m in enumerate(ac):
            h.pon('punta', c.pulso(8) + 0.012 * j, 0.24, -0.15, 'fieltro', m, 3.0, s=1)
        _cama(h, c, 'arcos', 'cuerdas', (ac[1], ac[2], ac[0] + 12), sobra=1.0, a=0.7, g=0.5 + 0.5 * (v == 4), fc=(520, 1100 + 700 * (v == 4)), s=b % 5)
    if v >= 2:
        for k, m in ((8, 88),) if v < 4 else ((8, 88), (14, 93)):
            h.pon('vidrio', c.en(k), 0.16 * c.mano('l', k), 0.4 * (-1) ** c.fr, 'cuerpo', round(I.hz(_cerca(m, ac, 79, 96)), 2), I.LOZA, 1.0, 0.25, s=k % 2)
        if v >= 3:
            for k in (4, 12):
                h.pon('papel', c.en(k) - 0.05, 0.06 * c.mano('c', k), 0.3 * (-1) ** (k // 4), 'cepillo', k % 5, 0.2)


_COMPASES = {1: _c1, 2: _c2, 3: _c3, 4: _c4, 5: _c5, 6: _c6, 7: _c7, 8: _c8, 9: _c9}


def compas(h, n, c):
    _COMPASES[n](h, c)


# ------------------------------------------------------------------------------------------------ la palabra grande
def _rasga(h, t, ns, que, g=0.5, paso=0.014, d=2.4, **k):
    for j, m in enumerate(ns):
        h.pon('golpe', t + paso * j, g * (1 - 0.03 * j), -0.4 + 0.8 * j / max(1, len(ns) - 1), que, m, d, **k)


def golpe(h, n, t, acorde):
    """El instante de la palabra que manda: todo cae a la vez."""
    b, ac = acorde
    bajo8 = b - 12 if b >= 40 else b
    if n == 1:
        h.bombo('golpe', t, 1.0, 'bombo', (95, 38), 0.42, 0.12, 0)
        h.pon('golpe', t, 0.10, 0, 'platillo', 0)
        h.pon('golpe', t, 0.45, 0, 'punteo', ac[-1] + 12, 0.9, fc=5200, cierra=0.25, s=5, cae=0.4)
    elif n == 2:
        _rasga(h, t, (bajo8, b, *ac), 'fieltro', 0.55, 0.012, 4.2)
        h.bombo('golpe', t, 0.5, 'bombo', (82, 41), 0.3, 0.02, 0)
    elif n == 3:
        h.bombo('golpe', t, 1.0, 'bombo', (118, 44), 0.24, 0.3, 0)
        h.pon('golpe', t, 0.5, 0, 'palma', 0)
        h.pon('golpe', t, 0.06, 0, 'platillo', 1)
        _rasga(h, t, (b + 12, *ac), 'punteo', 0.34, 0.0, 0.9, fc=4200, cierra=0.2, cae=0.35)
    elif n == 4:
        h.pon('golpe', t, 1.1, 0, 'contrabajo', bajo8, 1.1, s=3, cae=0.6)
        h.bombo('golpe', t, 0.95, 'bombo', (130, 48), 0.13, 0.4, 2)
        _rasga(h, t, ac[:3], 'lamina', 0.42, 0.004, 0.6, cae=0.2, dureza=0.4)
    elif n == 5:
        h.pon('golpe', t, 1.0, 0, 'pizzicato', b if b >= 43 else b + 12, 3)
        _rasga(h, t, (b, *ac, *[x + 12 for x in ac], ac[0] + 24), 'arpa', 0.42, 0.014, 2.2)
        h.pon('golpe', t, 0.4, 0, 'fondo', (b if b < 45 else b - 12,), 1.0)
    elif n == 6:
        _rasga(h, t, (bajo8, b, *ac, ac[-1] + 12), 'fieltro', 0.52, 0.03, 4.4)
        h.pon('golpe', t, 0.42, 0, 'laton', (b + 12, *ac[1:3]), 2.4, fc=1500, a=0.12, r=1.2)
    elif n == 7:
        h.bombo('golpe', t, 1.15, 'tambor', 4, 1.3)
        h.pon('golpe', t, 0.10, 0, 'cuerpo', 310, I.METAL, 1.6, s=2)
        h.pon('golpe', t, 0.40, 0, 'arcos_cortos', (b if b >= 38 else b + 12, *ac[1:]), 0.6, fc=3000, s=1)
        h.pon('golpe', t, 0.05, 0, 'platillo', 2)
    elif n == 8:
        _rasga(h, t, (b, *ac, ac[1] + 12, ac[2] + 12), 'cuerda', 0.6, 0.018, 3.0, brillo=0.7)
        h.bombo('golpe', t, 0.45, 'bombo', (80, 41), 0.25, 0.03, 0)
        h.pon('golpe', t, 0.14, 0.2, 'cuerpo', round(I.hz(ac[-1] + 24), 2), I.METAL, 1.8, 0.1, s=1)
    else:
        _rasga(h, t, (bajo8, b, *ac, ac[0] + 12), 'fieltro', 0.55, 0.02, 4.4)
        for j, m in enumerate((ac[1] + 24, ac[2] + 24)):
            h.pon('golpe', t + 0.06 * j, 0.16, 0.4 - 0.8 * j, 'cuerpo', round(I.hz(m), 2), I.LOZA, 1.0, 0.3, s=j)


def subida(h, n, t, dura, acorde, paso):
    """Lo que crece antes de la palabra grande y se corta justo antes."""
    b, ac = acorde
    d = round(min(dura, {1: 1.45, 3: 1.2, 7: 1.8}.get(n, 1.6)), 2)
    if d < 0.35:
        return
    if n in (1, 3, 7):
        h.pon('aire', t - d, 1.0, 0, 'sube', d, 0)
        if n == 3:
            for k in range(1, 9):
                h.pon('caja', t - k * paso, 0.34 * (1 - k * 0.09), 0, 'caja', k % 3)
        if n == 7:
            for k, g in ((2, 0.8), (4, 0.55), (6, 0.4)):
                h.pon('bat', t - k * paso, g, 0, 'tambor', k % 3)
    elif n == 4:
        for k, m in ((4, 0), (3, 2), (2, 3), (1, 4)):
            h.pon('grave', t - 2 * k * paso, 0.6 + 0.08 * (4 - k), 0, 'contrabajo', b + m, 0.3, s=k, cae=0.18)
    elif n == 5:
        e = [x for o in (0, 12, 24) for x in (ac[0] - 12 + o, ac[1] - 12 + o, ac[2] - 12 + o)]
        for j, m in enumerate(e):
            h.pon('punta', t - d + d * 0.86 * j / len(e), 0.24 + 0.02 * j, -0.6 + 1.2 * j / len(e), 'arpa', m, 1.6)
    else:
        h.pon('aire', t - d, 0.8, 0, 'sube', d, 1, (200, 3200))
        h.pon('arcos', t - d, 0.9, 0, 'cuerdas', (ac[-2], ac[-1]), d, fc=(600, 2200), a=d * 0.8, r=0.08, s=3)


# ------------------------------------------------------------------------------------------------ lo que canta en los huecos
RITMOS = ((0, 3, 6, 8), (0, 2, 4, 7), (0, 4, 6, 8, 11), (0, 3, 4, 6), (0, 2, 3, 6, 8))          # en corcheas desde que empieza el hueco
DIBUJOS = ((0, 1, 2, 1, 0), (2, 1, 0, 1, 2), (0, 2, 1, 3, 2), (1, 0, 2, 3, 1), (3, 2, 1, 0, 1))


def canto(h, n, a, b, rejilla, acorde_en, tr, semilla):
    """Una frase corta entre a y b (nadie habla). `rejilla(t)` = la corchea ≥ t y lo que dura; `acorde_en(t)` = el acorde que suena."""
    E = ESTILOS[n]
    t0, corchea = rejilla(a)
    r = I.azar(semilla, 'canto', round(a, 2))
    ritmo, dibujo = RITMOS[int(r.integers(len(RITMOS)))], DIBUJOS[int(r.integers(len(DIBUJOS)))]
    ts = [t0 + k * corchea for k in ritmo if t0 + k * corchea < b - 0.3]
    if len(ts) < 2:
        return 0
    lo, hi = E['canta']
    escala = [m for m in range(lo, hi + 1) if (m - E['raiz'] - tr) % 12 in E['escala']]
    base = int(r.integers(1, max(2, len(escala) - 4)))
    ms = []
    for j, t in enumerate(ts):
        m = escala[min(len(escala) - 1, base + dibujo[j % len(dibujo)])]
        ms.append(_cerca(m, acorde_en(t)[1], lo, hi) if j in (0, len(ts) - 1) or j % 2 == 0 else m)
    fin = b + 0.25
    if n == 1:
        h.pon('canto', ts[0], 0.5, 0, 'solo', tuple(ms), tuple(round(t - ts[0], 3) for t in ts), round(fin - ts[0], 3), 1900)
        return len(ts)
    for j, (t, m) in enumerate(zip(ts, ms)):
        g, p = (0.6 if j in (0, len(ts) - 1) else 0.5), 0.2 * (-1) ** j
        if n in (2, 7, 9):
            h.pon('canto', t, g, p, 'fieltro', m, 3.2, s=j % 3)
            if n == 9 and j == len(ts) - 1:
                h.pon('canto', t, 0.18, -p, 'cuerpo', round(I.hz(m + 12), 2), I.LOZA, 1.0, 0.25, s=1)
        elif n == 3:
            h.pon('canto', t, g, p, 'punteo', m, 0.4, fc=3600, cierra=0.12, s=j % 3, cae=0.16)
        elif n == 4:
            h.pon('canto', t, g, p, 'lamina', m, 0.6, 0.2, 0.25, j % 3)
        elif n == 5:
            h.pon('canto', t, g * 0.8, p, 'celesta', m, 1.6, 0.6)
        elif n == 6:
            sigue = ts[j + 1] if j + 1 < len(ts) else fin
            h.pon('canto', t, g, p, 'cuerdas', (m,), round(sigue - t + 0.22, 3), fc=(1100, 2300), a=0.08, r=0.2, s=j % 3, vib=0.006)
        else:
            h.pon('canto', t, g, p, 'cuerda', m, 2.2, s=j % 3, brillo=0.7)
    return len(ts)


# ------------------------------------------------------------------------------------------------ el final
def final(h, n, t, resto, acorde):
    """El último acorde, que se queda sonando `resto` segundos."""
    b, ac = acorde
    d = round(max(0.8, resto), 2)
    if n == 1:
        _cama_final(h, 'colchon', 'colchon', ac, t, d, fc=(900, 3000), s=2)
        h.pon('grave', t, 0.9, 0, 'bajo', b, d, fc=520, aire=0.5)
        h.bombo('golpe', t, 0.8, 'bombo', (105, 41), 0.34, 0.2, 0)
        h.pon('golpe', t, 0.5, 0, 'punteo', ac[-1] + 5, 0.9, fc=5200, cierra=0.25, s=5, cae=0.4)
    elif n == 3:
        _cama_final(h, 'colchon', 'colchon', ac, t, min(d, 2.2), fc=(700, 1800), s=2)
        _rasga(h, t, (b + 12, *ac), 'punteo', 0.36, 0.0, 1.2, fc=4200, cierra=0.25, cae=0.45)
        h.bombo('golpe', t, 0.95, 'bombo', (118, 44), 0.24, 0.3, 0)
        for j, k in enumerate((0, 0.09)):
            h.pon('clic', t + 0.30 + k, 0.4, 0.2, 'cuerpo', (2600, 1900)[j], I.RATON, 0.12, s=j)
    elif n == 4:
        h.pon('grave', t, 1.0, 0, 'contrabajo', b, min(d, 1.6), s=4, cae=0.6)
        h.pon('grave', t, 0.6, 0, 'contrabajo', b + 12, min(d, 1.4), s=5, cae=0.5)
        _rasga(h, t, ac, 'lamina', 0.42, 0.005, min(d, 1.2), cae=0.3, dureza=0.3)
        h.pon('bat', t, 0.3, 0.1, 'chasca', 7)
    elif n == 5:
        _cama_final(h, 'arcos', 'cuerdas', (b, *ac), t, d, fc=(600, 1500), s=2)
        _rasga(h, t, (b, b + 7, *ac, ac[0] + 12), 'arpa', 0.45, 0.022, min(d, 2.4))
        h.pon('golpe', t, 0.8, 0, 'pizzicato', b, 1)
        h.pon('vidrio', t + 0.32, 0.3, 0.1, 'celesta', ac[-1] + 12, min(d, 1.6), 0.6)
    elif n == 7:
        _cama_final(h, 'colchon', 'cuerdas', (b, *ac), t, d, fc=(500, 1300), s=2)
        h.bombo('golpe', t, 1.1, 'tambor', 4, 1.3)
        _rasga(h, t, (b, b + 12, ac[-1]), 'fieltro', 0.5, 0.01, max(1.0, d))
        h.pon('golpe', t, 0.08, 0, 'cuerpo', 310, I.METAL, 1.6, s=2)
    elif n == 8:
        _cama_final(h, 'colchon', 'colchon', (b + 12, *ac), t, d, forma='dulce', fc=(400, 1100), s=2)
        _rasga(h, t, (b, *ac), 'cuerda', 0.62, 0.03, max(1.0, d), brillo=0.6)
    else:                                                           # 2, 6 y 9: el piano se posa y se deja sonar
        if n == 6:
            _cama_final(h, 'arcos', 'cuerdas', (ac[-2], ac[-1]), t, d, fc=(700, 1700), s=2)
        else:
            _cama_final(h, 'colchon', 'colchon', (b + 12, *ac[:3]), t, d, forma='dulce', fc=(400, 1100), s=2)
        _rasga(h, t, (b, *ac), 'fieltro', 0.55, 0.05, max(1.2, d))
        if n == 9:
            h.pon('golpe', t + 0.34, 0.16, 0.2, 'cuerpo', round(I.hz(ac[-1] + 12), 2), I.LOZA, 1.0, 0.25, s=1)


def _cama_final(h, grupo, que, ns, t, d, fc, **k):
    h.pon(grupo, t, 0.8, 0, que, tuple(ns), d, fc=fc, a=0.05, r=round(d * 0.75, 2), **k)
