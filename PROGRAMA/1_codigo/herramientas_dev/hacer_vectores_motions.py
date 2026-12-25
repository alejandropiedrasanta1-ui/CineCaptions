# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/hacer_vectores_motions.py — v6.14: los vectores del catálogo de motions que viajan con el programa (semantica.catalogo).
"""Uso (con el modelo de semantica.py ya en este equipo): python hacer_vectores_motions.py    → 2_recursos/edicion_pro/motions_vectores.npz
Hace falta tras añadir o cambiar objetos en motions_tema_lexico; si se olvida, el programa calcula los que falten al vuelo."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

if __name__ == '__main__':
    import motions_tema_lexico as LX
    import motor_compat
    import semantica
    if not semantica.disponible():
        raise SystemExit(f'Falta el modelo en {semantica.CARPETA}')
    destino = Path(__file__).resolve().parents[2] / '2_recursos' / 'edicion_pro' / 'motions_vectores.npz'
    datos = semantica.calcular(LX.OBJETOS)
    semantica.guardar(destino, datos)
    motor_compat.cerrar()
    print(f'{len(datos)} objetos · {destino.stat().st_size / 1024:.0f} KB')
