# CineCaptions · By Cinema Productions
# 4_diseno/fondos_apariencia/del_go.py — v6.14: un cuadro grande (1920x1200) de una animación de go_vivo sin su «GO»:  del_go.py cristal|helice salida.png
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '1_codigo'))
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainterPath
from PySide6.QtWidgets import QApplication

app = QApplication(['x'])
import go_vivo
from go_vivo import motor as M

clave, salida = sys.argv[1], sys.argv[2]
mod = go_vivo.modulo(clave)
if clave == 'cristal':                                   # (el letrero es la textura 0)
    texturas = mod.texturas

    def sin_letrero():
        d = texturas()
        vacio = QImage(d['uTex0'].size(), QImage.Format.Format_ARGB32_Premultiplied)
        vacio.fill(Qt.GlobalColor.transparent)
        d['uTex0'] = vacio
        return d
    mod.texturas = sin_letrero
else:                                                    # (el letrero se traza con motor.trazo)
    trazo = mod.M.trazo
    mod.M.trazo = lambda s, *a, **k: QPainterPath() if s == 'GO' else trazo(s, *a, **k)
motor, guion = M.Motor(mod, 1920, 1200), M.Guion(('Listo',))
if hasattr(mod, 'reiniciar'):
    mod.reiniciar()
for i in range(26):
    im = motor.cuadro(guion.estado(100.0 + i / 30.0))
im.save(salida)
motor.cerrar()
sys.stdout.flush()
os._exit(0)
