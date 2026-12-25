# CineCaptions · By Cinema Productions
# 4_diseno/banner/crear_piezas_instalador.py — dibuja 3_compilar/instalador_piezas (el retrato, el logo y las letras de la ventana del instalador).
"""v6.13. Lo que lleva dentro Instalador_ventana.cs:
    retrato.jpg ........ el video que sale de la carpeta al terminar (uno de los fondos del programa, 2_recursos/fondos_estilos)
    icono.png .......... el logo a 256 px
    letras.resources ... Clash Display (Fontshare, gratuita) y Poppins (OFL), como recursos de WPF: pack://application:,,,/clash.ttf
    python crear_piezas_instalador.py [carpeta con ClashDisplay-Variable.ttf, Poppins-SemiBold.ttf y Poppins-Medium.ttf]     (sin carpeta, solo las imágenes)
El recurso de las letras se compila como «Desinstalar.g.resources»: WPF lo busca por el nombre del ensamblado (Desinstalar.exe)."""
import subprocess
import sys
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent.parent
PIEZAS = RAIZ / '3_compilar' / 'instalador_piezas'
LETRAS = (('clash.ttf', 'ClashDisplay-Variable.ttf'), ('poppins-semibold.ttf', 'Poppins-SemiBold.ttf'), ('poppins-medium.ttf', 'Poppins-Medium.ttf'))


def imagenes():
    foto = Image.open(RAIZ / '2_recursos' / 'fondos_estilos' / 'fondo_07.jpg').convert('RGB')
    ancho = 500
    alto = round(ancho * 380 / 246)
    x, y = 38, 110
    foto.crop((x, y, x + ancho, y + alto)).resize((738, 1140), Image.LANCZOS).save(PIEZAS / 'retrato.jpg', quality=88, optimize=True)
    Image.open(RAIZ / '2_recursos' / 'logo_cinecaptions.png').convert('RGBA').resize((256, 256), Image.LANCZOS).save(PIEZAS / 'icono.png', optimize=True)


def letras(carpeta):
    orden = f"$w = New-Object System.Resources.ResourceWriter('{PIEZAS / 'letras.resources'}');"
    for nombre, archivo in LETRAS:
        orden += f" $w.AddResource('{nombre}', [IO.Stream](New-Object IO.MemoryStream(,[IO.File]::ReadAllBytes('{Path(carpeta).resolve() / archivo}'))), $true);"
    subprocess.run(['powershell', '-NoProfile', '-Command', orden + ' $w.Close()'], check=True)


if __name__ == '__main__':
    PIEZAS.mkdir(exist_ok=True)
    imagenes()
    if len(sys.argv) > 1:
        letras(sys.argv[1])
    print(*(f'{p.name} {p.stat().st_size // 1024} KB' for p in sorted(PIEZAS.iterdir())), sep=' · ')
