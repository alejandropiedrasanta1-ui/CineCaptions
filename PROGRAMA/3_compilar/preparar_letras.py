# CineCaptions · By Cinema Productions
# 3_compilar/preparar_letras.py — v6.14: pone Clash Display en 2_recursos/go_vivo antes de compilar (no puede estar en el repositorio).
"""
Clash Display (Indian Type Foundry, ITF Free Font License 2.0) se puede llevar dentro del programa, también de pago, pero NO repartir como archivo en un
repositorio o servidor público, ni modificarla. Por eso 2_recursos/go_vivo/clash.ttf está en .gitignore: en el equipo del autor ya está y no se hace nada; en
las máquinas de GitHub se baja aquí de Fontshare, su sitio oficial, y se comprueba que es exactamente la nuestra (SHA-256).

    python preparar_letras.py [--destino carpeta]        sale con 1, y dice qué hacer, si no se pudo (así compila el Mac)
    python preparar_letras.py --instalador <x.resources> [--sin-clash]     además hace las letras de la ventana del instalador de Windows; sin Clash Display, en
                                                         Poppins Bold, y avisa. Ese archivo la lleva dentro: tampoco puede estar en el repositorio

Sin ella el programa abre igual, en Poppins SemiBold (go_vivo.SUPLENTE): así corren las verificaciones.
"""
import hashlib
import io
import os
import ssl
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOMBRE = 'clash.ttf'
SHA = 'c1c02f275e8863cfa4d3d45aed4803277aae8197dcca473969a573c1a84edd92'       # ClashDisplay-Variable.ttf, versión 1.001, 88 064 bytes
URL = 'https://api.fontshare.com/v2/fonts/download/clash-display'              # el botón «Download family» de fontshare.com/fonts/clash-display (un .zip)


class SinLetra(SystemExit):
    """No se pudo bajar (sin internet, Fontshare caído). Que haya OTRA letra con su nombre es distinto: eso para siempre."""


def _es_la_nuestra(datos):
    return hashlib.sha256(datos).hexdigest() == SHA


def _bajar():
    try:
        import certifi
        contexto = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        contexto = ssl.create_default_context()
    pedido = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(pedido, timeout=120, context=contexto) as r:
        return r.read()


def poner(destino):
    f = Path(destino) / NOMBRE
    if f.is_file():
        if _es_la_nuestra(f.read_bytes()):
            print(f'  {NOMBRE}: ya está')
            return
        raise SystemExit(f'{f} no es la Clash Display original (otra huella SHA-256): su licencia no deja modificarla. Bórralo y vuelve a correr esto.')
    motivo = ''
    for _vez in range(3):
        try:
            crudo = _bajar()
            if zipfile.is_zipfile(io.BytesIO(crudo)):
                with zipfile.ZipFile(io.BytesIO(crudo)) as z:
                    # (por su huella y no por su nombre: da igual cómo ordenen las carpetas del .zip)
                    datos = next((d for d in (z.read(n) for n in z.namelist() if n.lower().endswith('.ttf')) if _es_la_nuestra(d)), None)
                    motivo = '' if datos else 'el .zip de Fontshare trae otra versión de la letra (ninguna con nuestra huella): ' + ', '.join(z.namelist()[:12])
            else:
                datos = crudo if _es_la_nuestra(crudo) else None
                motivo = '' if datos else 'Fontshare no contestó con el .zip de la letra'
            if datos:
                Path(destino).mkdir(parents=True, exist_ok=True)
                f.write_bytes(datos)
                print(f'  {NOMBRE}: bajada de Fontshare y comprobada ({len(datos)} bytes)')
                return
            break
        except Exception as e:
            motivo = f'{type(e).__name__}: {e}'
    raise SinLetra(f'NO SE COMPILA: falta la letra Clash Display (2_recursos/go_vivo/{NOMBRE}) y no la pude bajar de {URL}\n  {motivo}\n'
                     '  Bájala a mano de fontshare.com/fonts/clash-display y deja ahí su ClashDisplay-Variable.ttf con el nombre clash.ttf, o cambia URL y SHA en 3_compilar/preparar_letras.py.')


def instalador(salida, con_clash=True):
    """Las tres letras de Instalador_ventana.cs como recursos de WPF (pack://application:,,,/clash.ttf). → si lleva Clash Display"""
    letras, rec = RAIZ / '2_recursos' / 'go_vivo', RAIZ / '2_recursos'
    if con_clash:
        try:
            poner(letras)
        except SinLetra as e:
            print(e)
    clash = letras / NOMBRE
    hay = con_clash and clash.is_file()
    piezas = {NOMBRE: clash if hay else rec / 'fonts' / 'Poppins-Bold.ttf', 'poppins-semibold.ttf': letras / 'poppins-semibold.ttf',
              'poppins-medium.ttf': RAIZ / '3_compilar' / 'instalador_piezas' / 'poppins-medium.ttf'}
    salida = Path(salida).resolve()
    salida.parent.mkdir(parents=True, exist_ok=True)
    f, nuevo = tempfile.mkstemp(suffix='.resources', dir=salida.parent)
    os.close(f)
    c = lambda x: "'" + str(x).replace("'", "''") + "'"
    orden = f"$ErrorActionPreference = 'Stop'; $w = [System.Resources.ResourceWriter]::new([string]{c(nuevo)});"
    for nombre, archivo in piezas.items():
        orden += f" $w.AddResource({c(nombre)}, [IO.Stream][IO.MemoryStream]::new([IO.File]::ReadAllBytes({c(archivo)})), $true);"
    try:                                                       # (sin PSModulePath: heredado de PowerShell 7, el de Windows no encuentra sus módulos)
        subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', orden + ' $w.Close()'], check=True, env={k: v for k, v in os.environ.items() if k.upper() != 'PSMODULEPATH'})
        if not salida.is_file() or salida.read_bytes() != Path(nuevo).read_bytes():
            os.replace(nuevo, salida)
    finally:
        Path(nuevo).unlink(missing_ok=True)
    print(f'  {salida.name}: ' + ('con Clash Display' if hay else 'AVISO: sin Clash Display, la ventana del instalador va en Poppins'))
    return hay


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--instalador' in a:
        instalador(a[a.index('--instalador') + 1], '--sin-clash' not in a)
        sys.exit()
    poner(a[a.index('--destino') + 1] if '--destino' in a else RAIZ / '2_recursos' / 'go_vivo')
