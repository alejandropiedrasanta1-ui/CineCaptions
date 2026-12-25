# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/hacer_vistas_go.py — las imágenes fijas de Ajustes › Apariencia (2_recursos/go_vivo/vistas/<clave>.jpg), sacadas de cada animación.
"""python hacer_vistas_go.py [clave …] [--grandes] [--hoja salida.png]
Corre cada animación de go_vivo con un GO de mentira (a paso fijo, sin abrir ninguna ventana) y guarda el cuadro de `MOMENTO` a 480 × 270 y, en vistas/grandes, su PRIMER
cuadro a 1920 × 1080: es lo que enseña Inicio hasta que el motor da ese mismo cuadro, así que tiene que ser exactamente ese. Con --hoja no
guarda nada en 2_recursos: monta varios momentos de cada una en una sola imagen, para elegir. Necesita tarjeta gráfica (en Windows, plataforma «windows»)."""
import os
import sys
from pathlib import Path

CODIGO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODIGO))
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

PASO = 1 / 30.0
CLIC, ACABA = 1.0, 6.4                     # cuándo se pulsa y cuándo termina el GO de mentira
MOMENTO = {}                                # clave → segundo del cuadro que se guarda (si no está: DE_SERIE)
DE_SERIE = 0.8                             # quieta, con su GO: sin palabras de ningún idioma, y es justo lo que Inicio enseña al arrancar el motor
FOTO = {}                                   # clave → fondo de 2_recursos/fondos_estilos (cada una, su cara)
HOJA = (0.8, 2.6, 3.8, 5.2, 8.0, 9.4)


def cuadros(clave, momentos, ancho=960, alto=540, con_foto=True):
    import go_vivo
    from go_vivo import motor as M
    mod = go_vivo.modulo(clave)
    motor = M.Motor(mod, ancho, alto)
    guion = M.Guion(('Listo',))
    if hasattr(mod, 'reiniciar'):
        mod.reiniciar()
    foto = QImage(str(CODIGO.parent / '2_recursos' / 'fondos_estilos' / f"fondo_{FOTO.get(clave, 1 + go_vivo.ORDEN.index(clave)):02d}.jpg"))
    if con_foto and not foto.isNull():
        motor.foto(foto)
        guion.hay_foto = True
    salen, t, paso, dado = {}, 0.0, 0, False
    while len(salen) < len(momentos):
        if paso == 0 and t >= CLIC:
            guion.empezar()
            paso = 1
        elif 1 <= paso <= 5 and t >= CLIC + 0.77 * paso:
            guion.paso(M.PASOS[paso])
            paso += 1
        if paso and not dado:
            guion.avance(min(0.99, (t - CLIC) / (ACABA - CLIC)))
            if t >= ACABA:
                guion.terminar(True)
                dado = True
        e = guion.estado(100.0 + t)
        toca = [m for m in momentos if m not in salen and t >= m]
        im = motor.cuadro(e)                                 # (todos: algunas animaciones se apoyan en su cuadro anterior)
        for m in toca:
            salen[m] = im.copy()
        t += PASO
    motor.cerrar()
    return [salen[m] for m in momentos]


OTRA_FORMA = ('plano', 'agujero')          # lo de los lados cambia de sitio con la forma de la ventana: además de la de 16:9, una de 16:10 (<clave>_160.jpg)


def primero(clave, ancho=1920):
    """El primer cuadro que da la animación en el programa (reloj a cero, sin foto ni clic)."""
    import go_vivo
    from go_vivo import motor as M
    mod = go_vivo.modulo(clave)
    motor = M.Motor(mod, ancho, 1080)
    im = motor.cuadro(M.Guion(('Listo',)).estado(0.0)).copy()
    motor.cerrar()
    return im


def guardar_grande(clave, im, tope=250_000):
    """JPG con el color entero (sin él, los bordes planos de Plano y Fábrica salen sucios), a la mejor calidad que quepa en `tope` bytes."""
    import io

    from PIL import Image
    im = im.convertToFormat(QImage.Format.Format_RGB888)
    foto = Image.frombytes('RGB', (im.width(), im.height()), bytes(im.constBits()), 'raw', 'RGB', im.bytesPerLine())
    for color, q in [(0, q) for q in range(95, 79, -3)] + [(2, q) for q in range(92, 50, -3)]:
        caja = io.BytesIO()
        foto.save(caja, 'JPEG', quality=q, subsampling=color, optimize=True, progressive=True)
        if caja.tell() <= tope:
            break
    import go_vivo
    destino = Path(str(go_vivo.recurso(f'vistas/grandes/{clave}.jpg')))
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(caja.getvalue())
    print(f'{clave}: grande, calidad {q}{"" if color else " con el color entero"}, {caja.tell() // 1000} KB')


def main():
    args = sys.argv[1:]
    hoja = args.pop(args.index('--hoja') + 1) if '--hoja' in args else None
    import go_vivo
    solo_grandes = '--grandes' in args
    claves = [a for a in args if not a.startswith('--')] or list(go_vivo.ORDEN)
    app = QApplication.instance() or QApplication(['vistas'])
    filas = []
    for clave in claves:
        try:
            if not hoja:
                guardar_grande(clave, primero(clave))
                if clave in OTRA_FORMA:
                    guardar_grande(clave + '_160', primero(clave, 1728))
                if solo_grandes:
                    continue
            ims = cuadros(clave, HOJA if hoja else (MOMENTO.get(clave, DE_SERIE),), con_foto=bool(hoja))
        except Exception as e:
            print(f'{clave}: {type(e).__name__}: {str(e)[:300]}')
            continue
        if hoja:
            filas.append(ims)
        else:
            destino = Path(str(go_vivo.recurso(f'vistas/{clave}.jpg')))
            destino.parent.mkdir(parents=True, exist_ok=True)
            ims[0].scaled(480, 270, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation).save(str(destino), 'JPG', 90)
        print(clave, 'ok', flush=True)
    if hoja and filas:
        w, h = 400, 225
        lam = QImage(w * len(HOJA), h * len(filas), QImage.Format.Format_RGB32)
        p = QPainter(lam)
        for j, ims in enumerate(filas):
            for i, im in enumerate(ims):
                p.drawImage(i * w, j * h, im.scaled(w - 4, h - 4, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))
        p.end()
        lam.save(hoja)
    app.quit()


if __name__ == '__main__':
    main()
    os._exit(0)
