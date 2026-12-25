# CineCaptions · By Cinema Productions
# 4_diseno/fondos_apariencia/placas.py — v6.14: carga una propuesta de ../propuestas_go (p01…p10.py) y le quita letras y texturas.
from pathlib import Path
import importlib.util, sys, os
G = str(Path(__file__).resolve().parents[1] / 'propuestas_go') + '/'
s = importlib.util.spec_from_file_location('estudio', G + 'estudio.py'); E = importlib.util.module_from_spec(s); sys.modules['estudio'] = E; s.loader.exec_module(E)
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtCore import Qt
def cargar(n, modo):
    s = importlib.util.spec_from_file_location('p' + n, G + f'p{n}.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    if 's' in modo:
        for a in ('pintar', 'pintar_antes'):
            if hasattr(m, a): delattr(m, a)
    if 'p' in modo and hasattr(m, 'puntos'): del m.puntos
    if hasattr(m, 'texturas'):
        t0 = m.texturas
        def tex():
            d = t0(); print(n, {k: (im.width(), im.height(), str(im.format()).split('_')[-1]) for k, im in d.items()})
            if 'b' in modo:
                for k in list(d):
                    q = QImage(d[k].size(), QImage.Format.Format_ARGB32_Premultiplied); q.fill(Qt.GlobalColor.transparent); d[k] = q
            return d
        m.texturas = tex
    return m
if __name__ == '__main__':
    app = QGuiApplication([]); ims = []
    for x in sys.argv[2:]:
        n, t, modo = x.split(':')
        try:
            m = cargar(n, modo); e = E.Estudio(m)
            for k in range(3): im = e.cuadro(float(t) - .05 + k * .025)
            ims.append(im.scaled(640, 360, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))
        except Exception as ex: print(n, 'FALLO', type(ex).__name__, str(ex)[:300])
    h = QImage(3 * 644, ((len(ims) + 2) // 3) * 364, QImage.Format.Format_RGB32); h.fill(0xff777777); p = QPainter(h)
    for i, im in enumerate(ims): p.drawImage((i % 3) * 644, (i // 3) * 364, im)
    p.end(); h.save(sys.argv[1], quality=88)
