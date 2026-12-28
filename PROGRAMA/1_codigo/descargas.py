# CineCaptions · By Cinema Productions
# 1_codigo/descargas.py — descargas grandes que se reanudan y se verifican (SHA-256).
"""
descargas.py  (v5.4.8)
----------------------
Una descarga de cientos de MB que se corta a la mitad no debe empezar de cero ni dejar un archivo roto:

    descargar(url, destino, sha256=None, tam=None, progreso=None)
        baja a `destino + '.parcial'`, la REANUDA con `Range:` si ya había una parte (o si se cortó la conexión), reintenta con espera creciente (2, 4, 8, 16 s),
        comprueba el tamaño y el SHA-256 al terminar y solo entonces la renombra. Si no coincide, borra lo bajado y lanza ValueError (nunca deja un archivo malo).
    sha256_de(ruta)                         el hash de un archivo
    rueda_de_pypi(paquete)                  (url, sha256, nombre, tam) de la rueda de Windows de un paquete de PyPI (para librerías binarias, p. ej. cuBLAS)

Los certificados, de certificados.py (Windows + certifi: con antivirus que analizan el HTTPS, certifi solo no basta). Nunca guarda nada fuera de la carpeta de `destino`.
"""
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import certificados

AGENTE = 'CineCaptions'


def sha256_de(ruta, trozo=1 << 20):
    h = hashlib.sha256()
    with open(ruta, 'rb') as f:
        while True:
            b = f.read(trozo)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def descargar(url, destino, sha256=None, tam=None, progreso=None, reintentos=4, timeout=60, cancelar=None):
    """Descarga `url` en `destino` (reanudable y verificada). `cancelar`: función que devuelve True para parar (se lanza InterruptedError y el .parcial se conserva)."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.is_file() and (not tam or destino.stat().st_size == tam) and (not sha256 or sha256_de(destino).lower() == sha256.lower()):
        if progreso:
            progreso(1.0)
        return destino
    parcial = destino.with_name(destino.name + '.parcial')
    contexto = certificados.contexto()
    ultimo_error = None
    for intento in range(reintentos + 1):
        if cancelar and cancelar():
            raise InterruptedError('descarga cancelada')
        hecho = parcial.stat().st_size if parcial.is_file() else 0
        cabeceras = {'User-Agent': AGENTE}
        if hecho:
            cabeceras['Range'] = f'bytes={hecho}-'
        try:
            pedido = urllib.request.Request(url, headers=cabeceras)
            with urllib.request.urlopen(pedido, timeout=timeout, context=contexto) as r:
                codigo = getattr(r, 'status', 200)
                if hecho and codigo != 206:             # el servidor no sabe reanudar: se empieza de cero
                    hecho = 0
                total = tam or ((int(r.headers.get('Content-Length') or 0) + hecho) if r.headers.get('Content-Length') else 0)
                with open(parcial, 'ab' if hecho else 'wb') as f:
                    while True:
                        if cancelar and cancelar():
                            raise InterruptedError('descarga cancelada')
                        bloque = r.read(1 << 20)
                        if not bloque:
                            break
                        f.write(bloque)
                        hecho += len(bloque)
                        if progreso and total:
                            progreso(min(1.0, hecho / total))
                if total and hecho < total:               # el servidor cerró antes de tiempo (sin error): se reanuda desde lo ya bajado
                    raise ConnectionError(f'la conexión se cortó a los {hecho} de {total} bytes')
            ultimo_error = None
            break
        except InterruptedError:
            raise
        except urllib.error.HTTPError as e:
            if e.code == 416 and parcial.is_file():      # «rango no satisfecho»: el .parcial ya era el archivo entero
                ultimo_error = None
                break
            ultimo_error = e
        except Exception as e:                           # red caída, tiempo agotado…: se reintenta reanudando
            if certificados.es_de_certificado(e):        # v6.16: eso no se arregla esperando: se dice ya, y quién se pone en medio
                sitio = urllib.parse.urlsplit(url)
                raise ConnectionError(f'No se pudo descargar: {certificados.por_que_falla(sitio.hostname, sitio.port or 443) or e}') from e
            ultimo_error = e
        time.sleep(min(16, 2 ** (intento + 1)))
    if ultimo_error is not None:
        raise ConnectionError(f'No se pudo descargar tras {reintentos + 1} intentos: {ultimo_error}')
    if tam and parcial.stat().st_size != tam:
        tamano = parcial.stat().st_size
        parcial.unlink(missing_ok=True)
        raise ValueError(f'Tamaño incorrecto ({tamano} de {tam} bytes): se descartó la descarga')
    if sha256 and sha256_de(parcial).lower() != sha256.lower():
        parcial.unlink(missing_ok=True)
        raise ValueError('La firma SHA-256 no coincide: se descartó la descarga')
    parcial.replace(destino)
    return destino


def rueda_de_pypi(paquete, plataforma='win_amd64'):
    """(url, sha256, nombre_archivo, tamaño) de la rueda (.whl) de esa plataforma en la última versión del paquete de PyPI."""
    pedido = urllib.request.Request(f'https://pypi.org/pypi/{paquete}/json', headers={'User-Agent': AGENTE})
    with urllib.request.urlopen(pedido, timeout=30, context=certificados.contexto()) as r:
        datos = json.loads(r.read().decode('utf-8'))
    # v6.07 (en el Registro de cada arranque: «nvidia-cublas-cu12: no hay rueda para win_amd64. La voz sigue por la CPU»): la última versión
    # de nvidia-cublas-cu12 (12.9.3.13) ya no publica la de Windows y solo se miraba esa, así que Whisper no tenía GPU en los equipos que no
    # traen cuBLAS 12 con el motor Qwen (las RTX 50, con CUDA 13). Ahora, la versión más nueva que SÍ la tenga (12.9.2.10), sin las
    # retiradas ni las de prueba.
    def _clave(v):
        return [int(p) if p.isdigit() else -1 for p in str(v).split('.')]
    versiones = [(datos.get('info') or {}).get('version')] + sorted((datos.get('releases') or {}), key=_clave, reverse=True)
    for v in versiones:
        archivos = datos.get('urls', []) if v == (datos.get('info') or {}).get('version') else (datos.get('releases') or {}).get(v) or []
        if not v or any(x in str(v) for x in ('dev', 'rc', 'a', 'b')):
            continue
        for f in archivos:
            if (f.get('packagetype') == 'bdist_wheel' and not f.get('yanked') and str(f.get('filename', '')).endswith(f'{plataforma}.whl')):
                return f['url'], (f.get('digests') or {}).get('sha256'), f['filename'], int(f.get('size') or 0)
    raise LookupError(f'{paquete}: no hay rueda para {plataforma}')
