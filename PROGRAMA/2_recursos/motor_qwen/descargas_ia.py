# CineCaptions · By Cinema Productions
# 2_recursos/motor_qwen/descargas_ia.py — baja los modelos de IA RETOMANDO lo que ya hay (corre en el Python del motor).
"""v6.13. huggingface_hub 2.x guarda cada intento con un nombre único («<sha>.<al azar>.incomplete») y nunca retoma: una descarga cortada empieza
de cero y, si el programa se cierra a mitad, su trozo se queda en el disco para siempre (visto el 2026-12-24: 15,2 GB de los 16 de Gemma 4 E4B
que nadie iba a usar, y GO con la IA ligera desde hacía días).

    descargar_repo(repo, avisar)      los archivos grandes, aquí (se retoman); los pequeños y el resto, snapshot_download

Cada archivo grande se escribe en blobs/<sha256>.incomplete, se comprueba su huella y solo entonces pasa a snapshots/<versión>/, donde
huggingface_hub lo da por bajado. Un corte de red deja el trozo para el siguiente intento.
"""
import hashlib
import os
import sys
import time
import urllib.error
import urllib.request

GRANDE = 50_000_000          # desde aquí se retoma; lo de menos (config, tokenizador) lo baja huggingface_hub
QUIETO_S = 600               # un trozo escrito hace menos puede ser de otro programa que está bajando ahora mismo: no se toca
INTENTOS = 6                 # seguidos SIN avanzar nada; mientras avance, sigue
ESPERA_S = 30                # sin recibir ni un byte
BLOQUE = 1 << 20


class TrozoMalo(Exception):
    """Lo bajado no es el archivo (otra huella u otro tamaño): el trozo ya se borró."""


def certificados_de_windows():
    """v6.16 (informe #217: Qwen3-ASR no se bajaba nunca, «self-signed certificate in certificate chain»): que valide Windows, como el navegador. El
    programa deja SSL_CERT_FILE apuntando a certifi, y con esa variable httpx2 (huggingface_hub) no mira el almacén de Windows, donde está el
    certificado de los antivirus que analizan el HTTPS. truststore pregunta a Windows y, si no, a certifi. Es para todo el proceso."""
    if sys.platform != 'win32':
        return False
    try:
        import truststore
        truststore.inject_into_ssl()
        return True
    except Exception:
        return False                       # (como antes: solo certifi)


def _tamano(ruta):
    try:
        return os.path.getsize(ruta)
    except OSError:
        return 0


def _trozos(blobs, sha):
    """Los trozos «.incomplete» de ese archivo, del más grande al más pequeño."""
    try:
        nombres = os.listdir(blobs)
    except OSError:
        return []
    return sorted((os.path.join(blobs, n) for n in nombres if n.startswith(sha) and n.endswith('.incomplete')), key=_tamano, reverse=True)


def adoptar(blobs, sha, tamano, quieto_s=QUIETO_S):
    """Deja en blobs/<sha>.incomplete el trozo más grande que haya de ese archivo y borra los demás (solo los que nadie está escribiendo).
    → bytes que ya están."""
    destino = os.path.join(blobs, sha + '.incomplete')
    for ruta in _trozos(blobs, sha):
        if ruta == destino:
            continue
        try:
            if time.time() - os.path.getmtime(ruta) < quieto_s:
                continue
            if _tamano(destino) < _tamano(ruta) <= tamano:
                os.replace(ruta, destino)
            else:
                os.unlink(ruta)
        except OSError:
            pass                                   # (abierto por otro programa: suyo es)
    return _tamano(destino)


def _huella(ruta):
    h = hashlib.sha256()
    with open(ruta, 'rb') as f:
        for trozo in iter(lambda: f.read(BLOQUE * 8), b''):
            h.update(trozo)
    return h.hexdigest()


def _certificados(url):
    """certifi (el Python portátil de la Mac no trae los del sistema) y, en Windows, además los suyos: certificados_de_windows()."""
    if not url.startswith('https'):
        return None
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def bajar(url, parcial, destino, tamano, sha, cabeceras=None, espera=time.sleep):
    """Un archivo, siguiendo desde lo que haya en `parcial`. Lanza OSError si la red no deja (el trozo se queda) o TrozoMalo."""
    fallos = 0
    while _tamano(parcial) < tamano:
        hay = _tamano(parcial)
        try:
            pedido = urllib.request.Request(url, headers={'Range': f'bytes={hay}-'} if hay else {})
            for clave, valor in (cabeceras or {}).items():
                pedido.add_unredirected_header(clave, valor)     # (la clave de Hugging Face, si la hay, no viaja al almacén al que redirige)
            with urllib.request.urlopen(pedido, timeout=ESPERA_S, context=_certificados(url)) as r:
                sigue = r.status == 206            # 200: el servidor manda el archivo entero, desde el principio
                with open(parcial, 'ab' if sigue else 'wb') as f:
                    for trozo in iter(lambda: r.read(BLOQUE), b''):
                        f.write(trozo)
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code not in (408, 416, 429):
                raise                              # (401, 403, 404: esperar no lo arregla)
            motivo = e
        except OSError as e:                       # (URLError y los tiempos de espera también lo son)
            motivo = e
        except Exception as e:                     # http.client: la conexión se cortó a mitad
            motivo = OSError(f'{type(e).__name__}: {e}')
        else:
            motivo = OSError('la descarga se cortó')
        if _tamano(parcial) >= tamano:
            break
        fallos = 0 if _tamano(parcial) > hay else fallos + 1
        if fallos >= INTENTOS:
            raise motivo if isinstance(motivo, OSError) else OSError(str(motivo))
        espera(min(20, 2 ** fallos))
    if _tamano(parcial) != tamano or _huella(parcial) != sha:
        os.unlink(parcial)
        raise TrozoMalo(f'{os.path.basename(destino)}: lo descargado no coincide con el original')
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    os.replace(parcial, destino)


def _fuera(nombre, saltar):
    from fnmatch import fnmatch
    return any(fnmatch(nombre, p) for p in saltar)


def _con_calma(pide, avisar=lambda texto: None, espera=time.sleep):
    """v6.14 (visto en un Mac de GitHub): Hugging Face contesta 429 («Retry after 148 seconds») cuando muchos salen por la misma dirección —una oficina, un
    proveedor con CGNAT—. Se espera lo que pide y se vuelve a intentar, hasta cuatro veces; antes la descarga se daba por perdida."""
    for vez in range(5):
        try:
            return pide()
        except Exception as e:
            r = getattr(e, 'response', None)
            if vez == 4 or getattr(r, 'status_code', None) != 429:
                raise
            try:
                s = float(r.headers.get('Retry-After') or 0)
            except (TypeError, ValueError):
                s = 0.0
            s = min(320.0, max(20.0, s + 3.0) if s else 60.0 * (vez + 1))
            avisar(f'Hugging Face pide esperar {s:.0f} s; sigo solo')
            espera(s)


def _grandes(repo):
    """(versión, [(nombre, sha256, tamaño)]) de los archivos grandes de ese repo."""
    from huggingface_hub import HfApi
    info = HfApi().model_info(repo, files_metadata=True, timeout=ESPERA_S)
    return info.sha, [(s.rfilename, s.lfs.sha256, int(s.lfs.size)) for s in info.siblings or [] if s.lfs and int(s.lfs.size or 0) >= GRANDE]


def descargar_repo(repo, avisar=lambda texto: None, saltar=()):
    """El repo entero en la caché de Hugging Face. Lanza si no se pudo; lo bajado queda para la próxima. v6.14: `saltar`, patrones de archivos que no
    hacen falta (los mismos pesos en otro formato)."""
    certificados_de_windows()
    from huggingface_hub import constants, hf_hub_url, snapshot_download
    from huggingface_hub.utils import WeakFileLock, build_hf_headers
    base = os.path.join(constants.HF_HUB_CACHE, 'models--' + repo.replace('/', '--'))
    blobs = os.path.join(base, 'blobs')
    version, archivos = _con_calma(lambda: _grandes(repo), avisar)
    archivos = [x for x in archivos if not _fuera(x[0], saltar)]
    os.makedirs(blobs, exist_ok=True)
    # lo pequeño ANTES que los pesos: con los pesos primero, un corte entre medias dejaba config.json y los pesos pero no el tokenizador, y como el
    # modelo se da por entero con esos dos, ya no se completaba nunca (ni con «Reparar»)
    _con_calma(lambda: snapshot_download(repo_id=repo, revision=version, ignore_patterns=[n for n, _s, _t in archivos] + list(saltar)), avisar)
    for nombre, sha, tamano in archivos:
        destino = os.path.join(base, 'snapshots', version, *nombre.split('/'))
        if os.path.exists(destino) or os.path.exists(os.path.join(blobs, sha)):
            continue
        parcial = os.path.join(blobs, sha + '.incomplete')
        with WeakFileLock(os.path.join(blobs, sha + '.cinecaptions.lock')):      # el instalador y el programa no escriben el mismo trozo a la vez
            if os.path.exists(destino):
                continue
            hay = adoptar(blobs, sha, tamano)
            if hay:
                avisar(f'Sigo donde se quedó: {hay / 1e9:.1f} de {tamano / 1e9:.1f} GB')
            for vez in range(2):
                try:
                    bajar(hf_hub_url(repo, nombre, revision=version), parcial, destino, tamano, sha, build_hf_headers())
                    break
                except TrozoMalo:
                    if vez:
                        raise
                    avisar('El trozo que había estaba dañado: lo bajo de nuevo')
    return _con_calma(lambda: snapshot_download(repo_id=repo, ignore_patterns=list(saltar) or None), avisar)
