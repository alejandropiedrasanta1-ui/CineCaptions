# CineCaptions · By Cinema Productions
# 4_diseno/fondos_apariencia/placa1.py — v6.14: un cuadro grande (1920x1200) de una propuesta sin sus letras:  placa1.py salida.png NN segundo modo.
from pathlib import Path
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
import placas as Q; E = Q.E; from PySide6.QtGui import QGuiApplication, QImage; from PySide6.QtCore import Qt
import re
E.W, E.H = 1920, 1200
app = QGuiApplication([]); sal, n, t, modo = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
m = Q.cargar(n, '')
if 's' in modo and hasattr(m, 'pintar'): del m.pintar
if 'o' in modo: m.pintar_antes = lambda p, W, H, e: None
if 'P' in modo and hasattr(m, 'puntos'): del m.puntos
ks = [int(x) for x in re.findall(r'b(\d)', modo)]
if ks:
    t0 = m.texturas
    def tex():
        d = t0()
        for i, k in enumerate(list(d)):
            if i in ks: q = QImage(d[k].size(), QImage.Format.Format_ARGB32_Premultiplied); q.fill(Qt.GlobalColor.transparent); d[k] = q
        return d
    m.texturas = tex
if 'L' in modo:
    i = m.FRAG.index('float letras(vec2 p){'); j = m.FRAG.index('\n', m.FRAG.index('return min(O,G); }')); m.FRAG = m.FRAG[:i] + 'float letras(vec2 p){ return 1000.; }' + m.FRAG[j:]
if 'G' in modo: m.rotulo = lambda *a, **k: None
m.GRANO = 0.004
if 'V' in modo: m.VINETA = 0.0
e = E.Estudio(m)
for k in range(4): im = e.cuadro(t - .06 + k * .02)
im.save(sal); print(n, 'ok')
