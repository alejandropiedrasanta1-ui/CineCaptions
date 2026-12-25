"""1_codigo/ordenar_entrega.py — v6.14: cada video entregado, en su carpeta y siempre con el mismo orden.

    <Videos>/CineCaptions PRO/<nombre del video>/Propuesta A - <nombre corto>/     (y B y C: él escoge)
    <Videos>/CineCaptions PRO/Estilo <N> - <nombre corto>/                          (las muestras de los estilos)
        1 Video final · 2 Proyecto editable · 3 Capas · 4 Sonido

`entregar(...)` es la única función: guarda UNA propuesta (o estilo) con todo lo que se le dé, escribe su proyecto editable (paquete_editable.py)
y pone al día el LEEME.txt y la lámina de la carpeta de arriba. Con el video final a secas también vale: lo demás es para quien quiera retocar.
Nunca pisa ni borra lo del usuario: si un archivo ha cambiado desde que se entregó, lo nuevo va al lado como «… (2)».
"""
import hashlib
import math
import os
import re
import shutil
import threading
import time
import unicodedata
import wave
from pathlib import Path

import archivos_seguros as AS

RAIZ = 'CineCaptions PRO'
PARTES = ('1 Video final', '2 Proyecto editable', '3 Capas', '4 Sonido')
CARPETA_PISTA = {'V1': 'V1 Video original', 'V2': 'V2 Fondos', 'V3': 'V3 Palabras detras', 'V4': 'V4 Persona', 'V5': 'V5 Motions', 'V6': 'V6 Textos', 'V7': 'V7 Acabado'}
SUELTOS = {'A1': 'Voz', 'A3': 'Ambiente', 'A4': 'Musica'}         # un solo archivo; los efectos (A2), uno por sonido en «Efectos»
LETRAS = 'ABCDEFGHIJ'
CITAR = 'AL PUBLICAR EL VIDEO HAY QUE CITAR'                 # (las licencias como CC BY obligan: va en el LEEME de cada carpeta y en el de arriba)
RESERVADOS = {'con', 'prn', 'aux', 'nul', *(f'com{n}' for n in range(1, 10)), *(f'lpt{n}' for n in range(1, 10))}


def nombre_limpio(nombre, largo=60):
    """Sin acentos ni signos raros: el mismo nombre vale en Windows, en Mac y dentro de Premiere y DaVinci."""
    s = unicodedata.normalize('NFKD', str(nombre or '')).encode('ascii', 'ignore').decode('ascii')
    s = ' '.join(re.sub(r'[^A-Za-z0-9 \-_()]', ' ', s).split())[:largo].strip(' .-')
    return (s + ' video' if s.lower() in RESERVADOS else s) or 'Video'


class Libreta:
    """Lo que el programa dejó en una carpeta (`.entrega.json`): así se sabe qué archivos ha cambiado el usuario y no se le pisan."""
    ARCHIVO = '.entrega.json'
    MUESTRA = 1 << 20

    def __init__(self, carpeta):
        self.carpeta = Path(carpeta)
        datos = AS.leer_json(self.carpeta / self.ARCHIVO, {}) or {}
        self.archivos = dict(datos.get('archivos') or {})
        self.ficha = dict(datos.get('ficha') or {})

    @classmethod
    def huella(cls, ruta):
        """Tamaño + principio, medio y final: basta para saber si alguien lo cambió, sin leer un ProRes entero."""
        tam, h = Path(ruta).stat().st_size, hashlib.sha1()
        with open(ruta, 'rb') as f:
            for p in sorted({0, max(0, tam // 2 - cls.MUESTRA // 2), max(0, tam - cls.MUESTRA)}):
                f.seek(p)
                h.update(f.read(cls.MUESTRA))
        return f'{tam}:{h.hexdigest()}'

    def _clave(self, ruta):
        return Path(ruta).relative_to(self.carpeta).as_posix()

    def sitio(self, ruta, nueva):
        """Dónde se puede escribir: la ruta pedida si no existe, si es nuestra y sigue igual o si ya es lo mismo; si no, «… (2)», «… (3)»…"""
        ruta = Path(ruta)
        for n in range(1, 1000):
            cand = ruta if n == 1 else ruta.with_name(f'{ruta.stem} ({n}){ruta.suffix}')
            if not cand.exists():
                return cand
            try:
                tiene = self.huella(cand)
            except OSError:
                continue
            if tiene == nueva or tiene == self.archivos.get(self._clave(cand)):
                return cand
        return AS.nombre_libre(ruta)

    def _poner(self, tmp, ruta):
        nueva = self.huella(tmp)
        sitio = self.sitio(ruta, nueva)
        if sitio.exists() and self.huella(sitio) == nueva:
            tmp.unlink()
        else:
            sitio = AS.poner_aunque_este_abierto(tmp, sitio)
        self.archivos[self._clave(sitio)] = nueva
        return sitio

    def _temporal(self, ruta):
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        return ruta.with_name(f'{ruta.name}.{os.getpid()}.{threading.get_ident()}.tmp')

    def escribir(self, ruta, texto):
        return self.guardar_con(ruta, lambda t: t.write_bytes(texto if isinstance(texto, bytes) else texto.encode('utf-8')))

    def guardar_con(self, ruta, hacer):
        """`hacer(temporal)` lo escribe; al terminar bien, pasa a su sitio."""
        tmp = self._temporal(ruta)
        try:
            hacer(tmp)
            return self._poner(tmp, ruta)
        finally:
            tmp.unlink(missing_ok=True)

    def copiar(self, origen, ruta, mover=False):
        origen, ruta = Path(origen), Path(ruta)
        if ruta.exists() and os.path.samefile(origen, ruta):
            self.archivos[self._clave(ruta)] = self.huella(ruta)
            return ruta
        if mover:
            nueva = self.huella(origen)
            sitio = self.sitio(ruta, nueva)
            sitio.parent.mkdir(parents=True, exist_ok=True)
            try:
                sitio = AS.poner_aunque_este_abierto(origen, sitio)
                self.archivos[self._clave(sitio)] = nueva
                return sitio
            except OSError:
                pass                                     # (otro disco: se copia y luego se quita el de origen)
        sitio = self.guardar_con(ruta, lambda t: shutil.copyfile(origen, t))
        if mover:
            Path(origen).unlink(missing_ok=True)
        return sitio

    def poner_credito(self, dado=None, en_capas=None):
        """A quién hay que citar → el que vale. `dado`: None = no se dice nada, '' = quitarlo. Lo de capas.json solo cuenta si ha cambiado desde la última
        vez: si no, un crédito quitado volvería solo al rehacer el proyecto."""
        f = self.ficha
        if en_capas is not None:
            en_capas = str(en_capas).strip()
            if dado is None and en_capas != f.get('credito_capas'):
                dado = en_capas
            f['credito_capas'] = en_capas
        if dado is not None:
            f['credito'] = str(dado).strip()
        return f.get('credito') or ''

    def quitar(self, ruta):
        """Borra algo que dejó el programa, solo si sigue exactamente como lo dejó."""
        ruta = Path(ruta)
        if ruta.is_file() and self.archivos.get(self._clave(ruta)) == self.huella(ruta):
            ruta.unlink(missing_ok=True)

    def guardar(self):
        self.archivos = {k: v for k, v in self.archivos.items() if (self.carpeta / k).exists()}
        ruta = self.carpeta / self.ARCHIVO
        _visible(ruta, True)
        AS.escribir_json(ruta, {'archivos': self.archivos, 'ficha': self.ficha}, indent=1)
        _visible(ruta, False)


def _visible(ruta, si):
    """La libreta va oculta en Windows (en Mac ya lo está por el punto)."""
    if os.name == 'nt' and Path(ruta).exists():
        try:
            import ctypes
            ctypes.windll.kernel32.SetFileAttributesW(str(ruta), 0x80 if si else 0x02)
        except Exception:
            pass


# ——— las carpetas ———
def raiz(base=None):
    return Path(base) if base else AS.carpeta_videos() / RAIZ


def carpeta_de(nombre='', letra=None, estilo=None, corto='', base=None):
    """La carpeta de una propuesta o de un estilo. Si ya hay una con esa letra o ese número, esa (aunque el usuario le haya cambiado el resto del nombre)."""
    corto = nombre_limpio(corto, 40) if corto else ''
    if estilo is not None and letra is None:
        padre, pre = raiz(base), f'Estilo {int(estilo)}'
    else:
        letra = LETRAS[letra] if isinstance(letra, int) else str(letra or 'A').upper()[:1]
        padre, pre = raiz(base) / nombre_limpio(nombre), f'Propuesta {letra}'
    if padre.is_dir():
        ya = sorted(p for p in padre.iterdir() if p.is_dir() and (p.name == pre or p.name.startswith(pre + ' - ')))
        exacta = [p for p in ya if p.name == f'{pre} - {corto}']
        if exacta or ya:
            return (exacta or ya)[0]
    return padre / (f'{pre} - {corto}' if corto else pre)


def _numerado(n, nombre):
    return nombre if re.match(r'\d\d ', nombre) else f'{n:02d} {nombre}'


def entregar(nombre, video, *, letra=None, estilo=None, corto='', base=None, movil=None, miniatura=None, ficha=None, otros=(), mover=False, avisar=None, credito=None, notas=None):
    """Guarda un video terminado en su carpeta, con el orden de siempre. → {'carpeta', 'video', 'archivos', 'avisos'}

    nombre      el del video del usuario («Boda de Ana.mp4»): da nombre a la carpeta de arriba
    video       el MP4 final, ya grabado (lo único imprescindible)
    letra       'A', 'B' o 'C' (o 0, 1, 2): la propuesta · `estilo`: en vez de letra, la muestra de un estilo
    corto       el nombre corto de la propuesta («Cine y neon»)
    movil, miniatura   la copia ligera y la imagen (sin miniatura se saca del video)
    ficha       capas.json: {'fps', 'ancho', 'alto', 'dur', 'video': […], 'audio': […], 'marcas': […], 'textos': […]}; sus archivos, en cualquier sitio
    credito     a quién hay que citar al publicar (material con licencia): sale en todos los LEEME. None = como estaba; '' = se quita
    notas       avisos para quien lo retoque. None = las que había; una lista = esas y no otras
    otros       [(archivo, 'carpeta/nombre')…]: lo que haya que dejar además
    mover       True si los archivos son temporales del programa (se mueven en vez de copiarse; el video original del usuario NUNCA se mueve)
    """
    avisar = avisar or (lambda f, t='': None)
    carpeta = carpeta_de(nombre, letra, estilo, corto, base)
    base_nombre = re.sub(r' - .*$', '', carpeta.name)
    carpeta.mkdir(parents=True, exist_ok=True)
    lib, avisos, hechos = Libreta(carpeta), [], []

    def pasa(origen, destino, mueve=mover):
        r = lib.copiar(origen, carpeta / destino, mueve)
        hechos.append(r)
        return r
    avisar(.05, 'El video final')
    final = pasa(video, f'1 Video final/{base_nombre}{Path(video).suffix.lower()}')
    if movil:
        pasa(movil, f'1 Video final/{base_nombre} (para el movil){Path(movil).suffix.lower()}')
    try:
        if miniatura:
            pasa(miniatura, '1 Video final/Miniatura.jpg')
        elif not (carpeta / '1 Video final/Miniatura.jpg').exists():
            hechos.append(lib.guardar_con(carpeta / '1 Video final/Miniatura.jpg', lambda t: _miniatura(final, t)))
    except Exception as e:
        avisos.append(f'miniatura: {e}')
    for origen, destino in otros:
        pasa(origen, destino)
    lib.ficha.update(nombre=corto or lib.ficha.get('nombre') or '', letra=letra if letra is None or isinstance(letra, str) else LETRAS[letra], estilo=estilo, video=str(nombre))
    lib.poner_credito(credito, (ficha or {}).get('credito'))
    if notas is not None:
        lib.ficha['notas'] = [str(n) for n in notas]
    lib.guardar()
    if not ficha and (credito is not None or notas is not None) and (carpeta / 'capas.json').is_file():
        try:                                              # (solo cambia el crédito o las notas de algo ya entregado: su LEEME, al día)
            import paquete_editable as PE
            capas, d = carpeta / 'capas.json', AS.leer_json(carpeta / 'capas.json', {}) or {}
            if credito is not None and str(d.get('credito') or '') != lib.ficha['credito']:      # (que no se quede ahí el nombre equivocado)
                nuestro = lib.archivos.get('capas.json') == lib.huella(capas)
                AS.escribir_json(capas, dict(d, credito=lib.ficha['credito']), indent=1)
                if nuestro:
                    lib.archivos['capas.json'] = lib.huella(capas)
                lib.guardar()
            hechos.extend(PE.crear(carpeta)['archivos'])
        except Exception as e:
            avisos.append(f'proyecto editable: {type(e).__name__}: {e}')
    if ficha:
        try:
            _con_capas(carpeta, lib, ficha, base_nombre, corto, final, mover, avisar, avisos, hechos)
        except Exception as e:                            # el video ya está entregado: el proyecto editable no lo echa a perder
            avisos.append(f'proyecto editable: {type(e).__name__}: {e}')
    avisar(.97, 'El índice')
    indice(carpeta.parent)
    avisar(1.0, 'Listo')
    return {'carpeta': carpeta, 'video': final, 'archivos': hechos, 'avisos': avisos}


def _con_capas(carpeta, lib, ficha, base_nombre, corto, final, mover, avisar, avisos, hechos):
    import paquete_editable as PE
    ficha = dict(ficha, credito=lib.ficha.get('credito') or '', base=base_nombre, nombre=ficha.get('nombre') or corto, final=final.name)
    fps, gastados = float(PE._fps(PE.completar(ficha))), []
    yendo, total, puestos = {}, max(1, len(ficha.get('video') or []) + len(ficha.get('audio') or [])), 0
    for grupo in ('video', 'audio'):
        filas, cuenta = [], {}
        for c in ficha.get(grupo) or []:
            c = dict(c)
            org = Path(c['archivo'])
            org = org if org.is_absolute() else carpeta / org
            puestos += 1
            avisar(.1 + .8 * puestos / total, 'Las capas')
            if not org.is_file():
                avisos.append(f"falta {c['archivo']}")
                continue
            clave = c.get('pista', '')
            cuenta[clave] = cuenta.get(clave, 0) + 1
            nom = nombre_limpio(c.get('nombre') or org.stem)
            if clave == 'V1':                             # el video del usuario, entero: los clips son trozos suyos y así se pueden alargar
                rel = '3 Capas/V1 Video original/Video original'
            elif grupo == 'video':
                rel = f'3 Capas/{CARPETA_PISTA.get(clave, clave)}/{_numerado(cuenta[clave], nom)}'
            elif clave in SUELTOS:
                rel = f'4 Sonido/{SUELTOS[clave]}' + ('' if cuenta[clave] == 1 else f' {cuenta[clave]}')
            else:
                rel = f'4 Sonido/Efectos/{_numerado(cuenta[clave], nom)}'
            k = os.path.normcase(str(org.resolve()))
            if clave == 'A2' and not c.get('entrada'):    # cada efecto, en su instante exacto (el mismo sonido en dos sitios son dos archivos)
                hueco = silencios(org, c['ini'], fps)
                if hueco:
                    k += f"|{float(c['ini']):.4f}"
                    if k not in yendo:
                        yendo[k] = lib.guardar_con(carpeta / (rel + '.wav'), lambda t: cuadrar_sonido(org, t, hueco))
                        hechos.append(yendo[k])
                        if mover and carpeta not in org.parents:
                            gastados.append(org)
                    c['fin'] = round(min(hueco['fin'], math.ceil(float(c['fin']) * fps - .001) / fps), 6)
                    c['ini'] = round(hueco['ini'], 6)
            if k not in yendo:                            # el mismo archivo en varios clips se guarda una vez
                convierte = clave == 'V1' and PE.pegas(org, PE.medir(org))
                if convierte:                             # (webm, HEVC, 10 bits, ritmo variable…: en ProRes entra en los tres programas)
                    try:
                        yendo[k] = lib.guardar_con(carpeta / f'{rel}.mov', lambda t: PE.para_montar(org, t, ficha.get('fps') or 30))
                    except Exception as e:
                        avisos.append(f'el video original va tal cual ({e}): {convierte[0]}')
                if k not in yendo:
                    yendo[k] = org if carpeta in org.parents else lib.copiar(org, carpeta / (rel + org.suffix.lower()))
                    if mover and clave != 'V1' and carpeta not in org.parents:
                        gastados.append(org)              # (se quita al final: el mismo archivo puede salir en otro clip)
                hechos.append(yendo[k])
            c['archivo'] = yendo[k].relative_to(carpeta).as_posix()
            c['nombre'] = _numerado(cuenta[clave], nom) if grupo == 'video' or clave not in SUELTOS else SUELTOS[clave]
            filas.append(c)
        ficha[grupo] = filas
    for f in gastados:
        f.unlink(missing_ok=True)
    lib.escribir(carpeta / 'capas.json', _json(ficha))
    lib.guardar()
    r = PE.crear(carpeta, ficha)
    hechos.extend(r['archivos'])
    avisos.extend(r['avisos'])


def silencios(origen, ini, fps):
    """Un clip de sonido solo puede empezar en un cuadro entero: a 30 fps, un golpe se iría hasta 17 ms de su sitio. → cuánto silencio hay que poner delante
    (menos de un cuadro) para empezar en el cuadro anterior y sonar en su instante exacto, y detrás para no cortar la cola; None si ya cuadra o no es un WAV."""
    try:
        with wave.open(str(origen), 'rb') as e:
            n, sr = e.getnframes(), e.getframerate()
    except (OSError, EOFError, wave.Error):
        return None
    fps, ini = float(fps), float(ini)
    cuadro = math.floor(ini * fps + .001)
    delante = max(0, round((ini - cuadro / fps) * sr))
    cuadros = math.ceil((delante + n) / sr * fps - .001)
    detras = max(0, math.ceil(cuadros / fps * sr) - delante - n)
    if max(delante, detras) <= sr // 2000:
        return None
    return {'delante': delante, 'detras': detras, 'ini': cuadro / fps, 'fin': (cuadro + cuadros) / fps}


def cuadrar_sonido(origen, salida, hueco):
    """El mismo WAV con su silencio delante y detrás."""
    with wave.open(str(origen), 'rb') as e:
        canales, ancho, sr, datos = e.getnchannels(), e.getsampwidth(), e.getframerate(), e.readframes(e.getnframes())
    cero = (b'\x80' if ancho == 1 else b'\0') * (ancho * canales)
    with wave.open(str(salida), 'wb') as s:
        s.setnchannels(canales)
        s.setsampwidth(ancho)
        s.setframerate(sr)
        s.writeframes(cero * hueco['delante'] + datos + cero * hueco['detras'])


def _json(d):
    import json
    return json.dumps(d, ensure_ascii=False, indent=1)


def _miniatura(video, salida, t=None):
    """Un cuadro del video (a un tercio: ya se ve el gancho) a JPG."""
    import av
    with av.open(str(video)) as c:
        v = c.streams.video[0]
        t = (c.duration or 0) / 1e6 / 3 if t is None else t
        c.seek(int(t / v.time_base), stream=v)
        f = next(c.decode(v))
        f.to_image().save(salida, format='JPEG', quality=93)


def credito_de(carpeta):
    """A quién hay que citar, según la libreta de la carpeta o su capas.json."""
    c = Path(carpeta)
    f = Libreta(c).ficha
    return str(f['credito'] if 'credito' in f else (AS.leer_json(c / 'capas.json', {}) or {}).get('credito') or '').strip()


def finales(carpeta):
    """Los videos terminados de una carpeta, el bueno primero: ni las copias ligeras ni (si hay otro) los borradores."""
    d, base = Path(carpeta) / '1 Video final', re.sub(r' - .*$', '', Path(carpeta).name)
    r = [f for f in d.glob('*.mp4') if not re.search(r'movil|ligero', f.stem)] if d.is_dir() else []
    return sorted(r, key=lambda f: ('borrador' in f.stem, -(lambda q: int(q.group(1)) if q else 1)(re.search(r' \((\d+)\)$', f.stem)), f.stem != base, f.name))


# ——— el índice y la lámina de la carpeta de arriba ———
def indice(padre):
    """LEEME.txt de la carpeta de un video (sus propuestas) o de la raíz (los estilos y los videos); con propuestas, además la lámina."""
    padre = Path(padre)
    if not padre.is_dir():
        return None
    dentro = sorted((p for p in padre.iterdir() if p.is_dir() and not p.name.startswith('.')), key=lambda p: [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)', p.name)])
    props = [p for p in dentro if p.name.startswith('Propuesta ')]
    estilos = [p for p in dentro if p.name.startswith('Estilo ')]
    videos = [p for p in dentro if p not in props and p not in estilos and any(q.name.startswith('Propuesta ') for q in p.iterdir() if q.is_dir())]
    if not (props or estilos or videos):
        return None
    lib = Libreta(padre)
    t = [padre.name, '']

    def que_hay(p):
        fin = finales(p)
        ed = p / '2 Proyecto editable'
        r = []
        if fin:
            r.append(f'mira «1 Video final/{fin[0].name}»')
        pre, dav = (next(iter(sorted(ed.glob(q))), None) if ed.is_dir() else None for q in ('*(Premiere).xml', 'Otros formatos/*(DaVinci).xml'))
        dav = next(iter(sorted(ed.glob('*.drp'))), None) if ed.is_dir() and any(ed.glob('*.drp')) else dav
        if dav or pre:
            r.append('para retocar, en «2 Proyecto editable»: ' + ' o '.join(f'«{x.relative_to(ed).as_posix()}» ({n})' for x, n in ((dav, 'DaVinci'), (pre, 'Premiere')) if x))
        return '; '.join(r) or 'en preparación'
    if props:
        t += [f'{len(props)} propuestas terminadas: escoge la que más te guste.' if len(props) > 1 else 'Una propuesta terminada.', '']
    for p in props + estilos:
        t += [p.name, f'  {que_hay(p)}', '']
    if videos:
        t += ['TUS VIDEOS', ''] + [f'{p.name}\n  {sum(1 for q in p.iterdir() if q.is_dir() and q.name.startswith("Propuesta "))} propuestas dentro\n' for p in videos]
    t += ['DENTRO DE CADA UNA', '  1 Video final        listo para publicar (y una copia ligera para el móvil)', '  2 Proyecto editable  para abrirlo en DaVinci o Premiere (tiene su LEEME)',
          '  3 Capas              cada plano por separado, con transparencia', '  4 Sonido             la voz, cada efecto, el ambiente y la música, sueltos', '',
          'El video final no necesita ningún programa. Si cambias un archivo, no se pisa: lo nuevo se guarda al lado con (2).', '']
    citas = {}
    for p in props + estilos:
        citas.setdefault(credito_de(p), []).append(p.name.split(' - ')[0])
    if any(citas):
        t += [CITAR] + [c if len(citas) == 1 else f"{', '.join(q)}: {c}" for c, q in citas.items() if c] + ['']
    lib.escribir(padre / 'LEEME.txt', '\r\n'.join('\n'.join(t).split('\n')))
    if len(props) > 1:
        try:
            nombres = {2: 'Las dos propuestas', 3: 'Las tres propuestas'}
            nombre = nombres.get(len(props), 'Las propuestas')
            for otro in {*nombres.values(), 'Las propuestas'} - {nombre}:
                lib.quitar(padre / f'{otro}.jpg')         # (la de antes, si es nuestra y nadie la ha tocado)
            im = lamina(props)
            if im is not None:
                lib.guardar_con(padre / f'{nombre}.jpg', lambda r: im.save(r, format='JPEG', quality=92))
        except Exception:
            pass                                          # (sin lámina se entrega igual)
    lib.guardar()
    return padre / 'LEEME.txt'


def _fuente(tam, gruesa=True):
    from PIL import ImageFont
    aqui = Path(__file__).resolve().parent.parent / '2_recursos' / 'fonts'
    try:
        from sfx_rules import base_recursos
        aqui = Path(base_recursos()) / 'fonts'
    except Exception:
        pass
    for f in [*(sorted(aqui.glob('**/Poppins-Bold.ttf' if gruesa else '**/Poppins-Regular.ttf')) if aqui.is_dir() else []), 'arialbd.ttf' if gruesa else 'arial.ttf', '/System/Library/Fonts/Helvetica.ttc']:
        try:
            return ImageFont.truetype(str(f), tam)
        except OSError:
            continue
    return ImageFont.load_default(tam)


def lamina(props, alto=1200):
    """Las propuestas, una al lado de otra: la imagen de cada una con su letra. Sin nada más."""
    from PIL import Image, ImageDraw
    fotos = []
    for p in props:
        f = p / '1 Video final/Miniatura.jpg'
        if f.is_file():
            im = Image.open(f).convert('RGB')
            fotos.append((p, im.resize((max(1, round(im.width * alto / im.height)), alto), Image.LANCZOS)))
    if not fotos:
        return None
    m, pie = round(alto * .045), round(alto * .15)
    L = Image.new('RGB', (sum(im.width for _, im in fotos) + m * (len(fotos) + 1), alto + 2 * m + pie), '#0E0E10')
    d, x = ImageDraw.Draw(L), m
    for p, im in fotos:
        mas = Image.new('L', im.size, 0)
        ImageDraw.Draw(mas).rounded_rectangle((0, 0, im.width - 1, im.height - 1), round(alto * .022), fill=255)
        L.paste(im, (x, m), mas)
        q = re.match(r'Propuesta (\S+)(?: - (.*))?$', p.name)
        letra, corto = (q.group(1), q.group(2) or '') if q else ('', p.name)
        d.text((x, m + alto + pie * .56), letra, font=_fuente(round(pie * .82)), fill='#FFFFFF', anchor='lm')
        tam = round(pie * .30)
        while tam > 12 and d.textlength(corto, font=_fuente(tam, False)) > im.width - pie * .8:
            tam -= 1
        d.text((x + pie * .72, m + alto + pie * .60), corto, font=_fuente(tam, False), fill='#B9B9C2', anchor='lm')
        x += im.width + m
    return L
