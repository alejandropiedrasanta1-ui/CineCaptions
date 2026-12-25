"""1_codigo/paquete_editable.py — v6.14: el PROYECTO ABIERTO de un estilo: de `capas.json` a una línea de tiempo ordenada para Premiere Pro y DaVinci Resolve.

`crear(carpeta)` lee `capas.json` (pistas, clips, movimiento, sonido, marcas y textos) y escribe en `2 Proyecto editable/`, siempre igual:
  · `Estilo N (Premiere).xml`    Final Cut Pro 7 XML (xmeml 5), como lo escribe Premiere
  · `Estilo N (DaVinci).drp`     el proyecto de DaVinci: lo hace `paquete_resolve.py` dentro del programa
  · `Subtitulos.srt` y `LEEME.txt` (cinco líneas)
  · `Otros formatos/`            el .drt y el XML para DaVinci: con más de CAPAS_XML clips de imagen, las pistas más llenas van juntas en un clip cada una
                                 (`3 Capas/Juntas/`), que si no lo cuelga (cada sonido en UNA pista estéreo:
                                 el de Premiere le sale en dos mono) y el de los textos como títulos
`comprobar(carpeta)` mira que no falte nada y que las capas, sumadas, den el vídeo final. No abre ningún programa ni toca los vídeos.

El formato: DTD 5 de Apple. Medido en DaVinci Resolve Studio 21.2.2 (2026-12-25): `center` va en fracciones del tamaño del clip desde el centro (y hacia
abajo) y `when` cuenta desde el principio del ARCHIVO; entran movimiento, opacidad, alfa, volumen, marcadores, pista apagada y candado. NO entran del XML el
nombre de las pistas, los colores ni las bandejas (los pone `paquete_resolve.py`), y un clip de sonido solo sale estéreo si NO lleva `<sourcetrack>`.
Premiere guarda el nombre en el atributo `MZ.TrackName` y el estéreo en dos pistas «explotadas» (según lo que exporta; aún sin abrir ahí).
"""
import json
import math
import re
import sys
from fractions import Fraction
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

import ordenar_entrega as OE

# clave de capas.json · nombre · bandeja · color (de los que existen con el MISMO nombre en Premiere y en DaVinci)
PISTAS_V = (('V1', 'Video original', 'Blue'), ('V2', 'Fondos', 'Teal'), ('V3', 'Palabras detras', 'Purple'), ('V4', 'Persona', 'Green'),
            ('V5', 'Motions', 'Violet'), ('V6', 'Textos', 'Yellow'), ('V7', 'Acabado', 'Brown'))
PISTAS_A = (('A1', 'Voz', 'Green'), ('A2', 'Efectos', 'Yellow'), ('A3', 'Ambiente', 'Teal'), ('A4', 'Musica', 'Violet'))
REFERENCIA = 'Video final (referencia)'                 # arriba del todo, apagada y con candado: se enciende para comparar
COLOR_REF = 'Tan'
BANDEJA = {'Palabras detras': 'Palabras', REFERENCIA: 'Video final'}
ORDEN_BANDEJAS = ('Video original', 'Fondos', 'Palabras', 'Persona', 'Motions', 'Textos', 'Acabado', 'Voz', 'Efectos', 'Ambiente', 'Musica', 'Video final')
FOTOS = {'.png', '.jpg', '.jpeg', '.tif', '.tiff', '.webp', '.bmp'}
MODOS = {'normal': 'normal', 'suma': 'add', 'pantalla': 'screen', 'multiplicar': 'multiply', 'superponer': 'overlay', 'luz suave': 'softlight',
         'luz fuerte': 'hardlight', 'oscurecer': 'darken', 'aclarar': 'lighten', 'diferencia': 'difference'}
EDITABLE, OTROS = '2 Proyecto editable', 'Otros formatos'
CAPAS_XML = 30                                          # con 21 clips de imagen el XML entra en DaVinci en 18 s; con 60 lo colgó (2026-12-25)
NIVEL_MAX = 3.98109                                     # +12 dB: el tope del volumen de un clip en el formato
SR = 48000


# ——— lo que dice capas.json ———
def leer(carpeta):
    """La ficha del estilo (en su carpeta o dentro de «2 Proyecto editable»)."""
    c = Path(carpeta)
    r = next((r for r in (c / 'capas.json', c / '2 Proyecto editable' / 'capas.json') if r.is_file()), c / 'capas.json')
    return completar(json.loads(r.read_text(encoding='utf-8-sig')), c)


def completar(datos, carpeta=None):
    datos = dict(datos)
    q = re.match(r'(Propuesta \w+|Estilo \d+)', Path(carpeta).resolve().name) if carpeta else None
    if q and not datos.get('base'):                     # los archivos se llaman como la carpeta: «Propuesta A»
        datos['base'] = q.group(1)
    for k, v in (('fps', 30), ('ancho', 1080), ('alto', 1920), ('video', []), ('audio', []), ('marcas', []), ('textos', [])):
        if not datos.get(k):
            datos[k] = v
    return datos


def cadencia(fps):
    """(base entera, ¿NTSC?): 29,97 es base 30 con NTSC."""
    base = max(1, round(float(fps)))
    return base, abs(float(fps) - base) > .005


def _fps(datos):
    base, ntsc = cadencia(datos['fps'])
    return Fraction(base * 1000, 1001) if ntsc else Fraction(base)


def cuadro(t, fps):
    return int(math.floor(float(t) * float(fps) + .5))


def url_de(ruta):
    """La ruta como la escribe Premiere: file://localhost/C%3a/Users/… (Windows) · file://localhost/Users/… (Mac) · con acentos y espacios escapados."""
    r = Path(ruta).resolve().as_posix()
    if r.startswith('//'):                              # carpeta de red: el servidor va donde «localhost»
        return 'file:' + quote(r, safe="/!$&'()*+,;=@")
    r = r.lstrip('/')
    return 'file://localhost/' + quote(r, safe="/!$'()*+,;=@").replace('%3A', '%3a')


def ruta_de(url):
    """La vuelta de `url_de` (para el lector de la comprobación)."""
    from urllib.parse import unquote
    r = unquote(url)
    for pre in ('file://localhost', 'file://', 'file:'):
        if r.startswith(pre):
            r = r[len(pre):]
            break
    return r[1:] if re.match(r'^/[A-Za-z]:', r) else r


def medir(ruta):
    """Lo que hay que saber de un archivo: tamaño, cuadros, canales… (PyAV; una foto o un sonido también)."""
    import av
    ruta = Path(ruta)
    m = {'foto': ruta.suffix.lower() in FOTOS, 'ancho': 0, 'alto': 0, 'fps': None, 'dur': 0.0, 'canales': 0, 'sr': 0, 'bits': 16, 'codec': '', 'pix': '', 'variable': False}
    if m['foto']:
        from PIL import Image
        with Image.open(ruta) as im:
            m['ancho'], m['alto'] = im.size
        return m
    with av.open(str(ruta)) as c:
        if c.duration:
            m['dur'] = c.duration / 1e6
        if c.streams.video:
            v = c.streams.video[0]
            m['ancho'], m['alto'] = v.codec_context.width, v.codec_context.height
            m['fps'] = float(v.average_rate or 0) or None
            m['codec'], m['pix'] = v.codec_context.name, v.codec_context.pix_fmt or ''
            m['variable'] = bool(v.base_rate and m['fps'] and abs(float(v.base_rate) - m['fps']) > .02 * m['fps'])
            if v.duration and v.time_base:
                m['dur'] = float(v.duration * v.time_base)
            elif v.frames and m['fps']:
                m['dur'] = v.frames / m['fps']
        if c.streams.audio:
            a = c.streams.audio[0]
            m['canales'], m['sr'] = a.codec_context.channels or 2, a.codec_context.sample_rate
            m['bits'] = {'s32': 24, 's32p': 24, 'flt': 24, 'fltp': 24}.get(a.codec_context.format.name if a.codec_context.format else '', 16)
            if not c.streams.video and a.duration and a.time_base:
                m['dur'] = float(a.duration * a.time_base)
    return m


def pegas(ruta, m, fps=None):
    """Por qué un archivo puede no abrirse en alguno (DaVinci gratis, DaVinci Studio o Premiere). [] = vale en los tres.
    Según la lista oficial de códecs: ProRes (422 y 4444 con alfa) se lee en el gratis de Windows y Mac; H.264 y H.265, solo los perfiles del sistema."""
    if m['foto'] or not m['ancho']:
        return ['las imágenes .webp no entran en Premiere'] if Path(ruta).suffix.lower() == '.webp' else []
    r, pix, cod = [], m['pix'], m['codec']
    if Path(ruta).suffix.lower() in ('.webm', '.mkv', '.avi', '.flv', '.ogv') or any(k in cod for k in ('vp8', 'vp9', 'av1', 'vp08', 'vp09')):
        r.append('Premiere no abre ese tipo de archivo')
    if ('264' in cod or '265' in cod or 'hevc' in cod) and ('10' in pix or '12' in pix or '422' in pix or '444' in pix):
        r.append('el DaVinci gratis puede no leer ese vídeo (10 bits o 4:2:2)')
    elif '265' in cod or 'hevc' in cod:
        r.append('el DaVinci gratis necesita el códec HEVC de Windows')
    if max(m['ancho'], m['alto']) > 3840 or min(m['ancho'], m['alto']) > 2160:
        r.append('es mayor que 4K UHD, el tope del DaVinci gratis')
    if (m['fps'] or 0) > 60.5:
        r.append('va a más de 60 cuadros por segundo, el tope del DaVinci gratis')
    if m['variable']:
        r.append('su ritmo de cuadros es variable: la voz se puede correr')
    return r


def para_montar(origen, salida, fps=30):
    """El mismo vídeo en ProRes 422 a ritmo fijo: entra en los tres programas y se mueve suelto. Con su sonido, a 48 kHz desde el segundo 0."""
    import av
    from av.audio.resampler import AudioResampler
    base, ntsc = cadencia(fps)
    ritmo = Fraction(base * 1000, 1001) if ntsc else Fraction(base)
    with av.open(str(origen)) as e, av.open(str(salida), 'w', format='mov') as s:
        v = e.streams.video[0]
        a = e.streams.audio[0] if e.streams.audio else None
        v.codec_context.thread_count = 4
        o = s.add_stream('prores_ks', rate=ritmo, options={'profile': '2', 'vendor': 'apl0'})
        o.width, o.height, o.pix_fmt = v.codec_context.width, v.codec_context.height, 'yuv422p10le'
        for k in ('color_primaries', 'color_trc', 'colorspace', 'color_range'):
            try:
                setattr(o.codec_context, k, getattr(v.codec_context, k))
            except (AttributeError, ValueError, TypeError):
                pass
        q = s.add_stream('pcm_s16le', rate=SR, layout='stereo') if a else None
        rem = AudioResampler(format='s16', layout='stereo', rate=SR) if a else None
        cero = float((v.start_time or 0) * v.time_base)
        n, ant, puestas = 0, None, 0

        def imagen(f, hasta):
            nonlocal n
            while n < hasta:                            # el cuadro que tocaba en cada instante (repite o salta, como lo haría el editor)
                g = f.reformat(format='yuv422p10le')
                g.pts, g.time_base = n, 1 / ritmo
                s.mux(o.encode(g))
                n += 1
        for paq in e.demux(*([v, a] if a else [v])):
            for f in paq.decode():
                if paq.stream.type == 'video':
                    if ant is not None:
                        imagen(ant, int(math.ceil((f.time - cero) * float(ritmo) - .5)))
                    ant = f
                else:
                    for r in rem.resample(f):
                        x = r.to_ndarray()
                        if not puestas and f.time is not None and f.time - cero > .0005:         # el sonido que empieza tarde: silencio delante
                            import numpy as np
                            falta = np.zeros((1, 2 * int(round((f.time - cero) * SR))), x.dtype)
                            h = av.AudioFrame.from_ndarray(falta, format='s16', layout='stereo')
                            h.sample_rate, h.pts, h.time_base = SR, 0, Fraction(1, SR)
                            s.mux(q.encode(h))
                            puestas += falta.shape[1] // 2
                        r.pts, r.time_base = puestas, Fraction(1, SR)
                        puestas += r.samples
                        s.mux(q.encode(r))
        if ant is not None:
            imagen(ant, n + 1)
        s.mux(o.encode(None))
        if q:
            s.mux(q.encode(None))
    return Path(salida)


# ——— el plan: clips en cuadros, por carriles ———
class Clip:
    __slots__ = ('nombre', 'ruta', 'med', 'ini', 'fin', 'ent', 'alfa', 'mov', 'db', 'modo', 'opaco', 'color', 'texto', 'num', 'activo')

    def __init__(self, **k):
        for s in self.__slots__:
            setattr(self, s, k.get(s, True if s == 'activo' else None))


def _mov_en_clip(mov, ini_s, dur_s):
    """Los segundos del movimiento cuentan desde el principio del CLIP; si alguien los puso en segundos del montaje, se nota y se pasan."""
    ts = [float(p.get('t', 0)) for p in mov]
    resta = ini_s if ts and ini_s > .05 and min(ts) >= ini_s - .05 and (max(ts) > dur_s + .05 or min(ts) < ini_s + .05) else 0.0
    return sorted(({'t': float(p.get('t', 0)) - resta, 'escala': float(p.get('escala', 100)), 'x': float(p.get('x', 0)), 'y': float(p.get('y', 0))} for p in mov), key=lambda p: p['t'])


def planear(carpeta, datos=None):
    """→ {'video': [(nombre, color, [Clip])…], 'audio': […], 'avisos': […], 'dur': cuadros, …}. Lo que se pisa dentro de una pista baja a un carril «Efectos 2»."""
    carpeta = Path(carpeta)
    datos = completar(datos, carpeta) if datos else leer(carpeta)
    fps = _fps(datos)
    fin_s = float(datos.get('dur') or 0)
    ultimo = cuadro(fin_s, fps) if fin_s else 0         # (una capa que se pasa un par de cuadros del final se queda en el final)
    avisos, medidas = [], {}

    def med(rel):
        if rel not in medidas:
            r = carpeta / rel
            try:
                medidas[rel] = medir(r) if r.is_file() else None
            except Exception:                             # (un archivo roto: se dice y el resto del proyecto sale)
                medidas[rel] = None
        return medidas[rel]

    def clips(lista, clave, color, audio):
        sal = []
        for c in lista:
            if c.get('pista') != clave:
                continue
            m = med(c['archivo'])
            if m is None:
                avisos.append(f"falta el archivo o no se puede leer: {c['archivo']}")
                continue
            i, f = cuadro(c['ini'], fps), cuadro(c['fin'], fps)
            f = ultimo if ultimo and 0 < f - ultimo <= 3 else f
            e = 0 if m['foto'] else cuadro(c.get('entrada', 0), fps)
            tope = None if m['foto'] else int(math.floor(m['dur'] * float(fps) + .02))
            if tope is not None and e + f - i > tope:                       # el clip no puede pedir más de lo que hay en el archivo
                sobra = e + f - i - tope
                if sobra > (3 if audio else 1):
                    avisos.append(f"{c['archivo']}: dura {m['dur']:.2f} s y se pide hasta {(e + f - i) / float(fps):.2f} s")
                f -= sobra
            if f <= i:
                avisos.append(f"{c['archivo']}: sin duración ({c['ini']}–{c['fin']})")
                continue
            sal.append(Clip(nombre=c.get('nombre') or Path(c['archivo']).stem, ruta=carpeta / c['archivo'], med=m, ini=i, fin=f, ent=e,
                            alfa=bool(c.get('alfa')), mov=_mov_en_clip(c.get('mov') or [], float(c['ini']), float(c['fin']) - float(c['ini'])),
                            db=float(c.get('db', 0)), modo=MODOS.get(str(c.get('modo', 'normal')).lower(), 'normal'), opaco=float(c.get('opacidad', 100)),
                            color=c.get('color') or color, activo=c.get('activo', True) is not False))
        return sorted(sal, key=lambda c: (c.ini, c.fin))

    def carriles(cs):
        filas = []
        for c in cs:
            for fila in filas:
                if fila[-1].fin <= c.ini:
                    fila.append(c)
                    break
                if fila[-1].fin - c.ini == 1 and fila[-1].fin - fila[-1].ini > 1:     # un cuadro de más por el redondeo: se recorta el de antes
                    fila[-1].fin -= 1
                    fila.append(c)
                    break
            else:
                filas.append([c])
        return filas or [[]]

    video, audio, extra = [], [], []
    for clave, nombre, color in PISTAS_V:
        filas = carriles(clips(datos['video'], clave, color, False))
        video += [(nombre + (f' {n + 1}' if n else ''), color, f, clave, False) for n, f in enumerate(filas)]
    for clave, nombre, color in PISTAS_A:                                   # A1–A4 siempre en su sitio; los carriles de más, debajo
        filas = carriles(clips(datos['audio'], clave, color, True))
        audio.append((nombre, color, filas[0], clave, False))
        extra += [(f'{nombre} {n + 2}', color, f, clave, False) for n, f in enumerate(filas[1:])]
    audio += extra
    conocidas = {p[0] for p in PISTAS_V + PISTAS_A}
    avisos += [f"pista desconocida: {c.get('pista')}" for c in datos['video'] + datos['audio'] if c.get('pista') not in conocidas]
    dur = cuadro(datos.get('dur') or max([float(c['fin']) for c in datos['video'] + datos['audio']] or [0]), fps)
    dur = max([dur] + [c.fin for _, _, f, _, _ in video + audio for c in f])
    for rel, m in medidas.items():
        avisos += [f'{rel}: {q}' for q in (pegas(rel, m) if m else [])]
    final = video_final(carpeta, datos)
    if final:
        m = medir(final)
        n = min(dur, int(m['dur'] * float(fps) + .02))
        video.append((REFERENCIA, COLOR_REF, [Clip(nombre=final.stem, ruta=final, med=m, ini=0, fin=n, ent=0, alfa=False, mov=[], db=0, modo='normal', opaco=100, color=COLOR_REF)], 'REF', True))
    return {'video': video, 'audio': audio, 'avisos': avisos, 'dur': dur, 'fps': fps, 'datos': datos, 'marcas': _marcas(datos, video, fps)}


def video_final(carpeta, datos):
    d = Path(carpeta) / '1 Video final'
    pide = datos.get('final')
    cand = [d / pide] if pide else []
    cand += [d / f'{nombre_base(datos)}.mp4'] + OE.finales(carpeta)
    return next((p for p in cand if p.is_file()), None)


def nombre_base(datos):
    """«Estilo 1» o «Propuesta A»: el nombre de los archivos."""
    return OE.nombre_limpio(str(datos.get('base') or f"Estilo {datos.get('estilo', 1)}"))


def _marcas(datos, video, fps):
    """Un marcador por plano (los nombres «03 …» de los clips) más los que ponga capas.json; dos a menos de 3 cuadros son el mismo (manda el escrito)."""
    empieza = sorted({c.ini for _, _, cs, clave, _ in video if clave != 'REF' for c in cs})
    pegar = lambda t: min(empieza, key=lambda e: abs(e - t)) if empieza and min(abs(e - t) for e in empieza) <= 2 else t     # al corte, si está a un paso
    ms = [(pegar(cuadro(m['t'], fps)), str(m.get('nombre') or ''), str(m.get('nota') or '')) for m in datos['marcas']]
    vistos = set()
    for _, _, clips, clave, _ in video:
        for c in clips:
            if clave != 'REF' and re.match(r'\d\d ', c.nombre) and c.nombre[:2] not in vistos:
                vistos.add(c.nombre[:2])
                if all(abs(c.ini - m[0]) > 2 for m in ms):
                    ms.append((c.ini, c.nombre, ''))
    return sorted(ms)


# ——— el XML ———
def _e(t):
    return escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(t)))


def _num(v):
    s = f'{float(v):.6f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


class _Xml:
    def __init__(self, plan, davinci=False):
        self.p, self.davinci = plan, davinci
        base, ntsc = cadencia(plan['datos']['fps'])
        self.rate = f'<rate><timebase>{base}</timebase><ntsc>{"TRUE" if ntsc else "FALSE"}</ntsc></rate>'
        self.W, self.H = int(plan['datos']['ancho']), int(plan['datos']['alto'])
        self.fps = float(plan['fps'])
        self.archivos, self.definidos, self.maestros = {}, set(), {}

    # un archivo se describe entero la primera vez y luego se cita por su id
    def archivo(self, c):
        k = str(c.ruta)
        i = self.archivos.setdefault(k, f'file-{len(self.archivos) + 1}')
        if i in self.definidos:
            return f'<file id="{i}"/>'
        self.definidos.add(i)
        m = c.med
        n = 1 if m['foto'] else max(1, int(m['dur'] * self.fps + .02))
        t = f'<file id="{i}"><name>{_e(c.ruta.name)}</name><pathurl>{_e(url_de(c.ruta))}</pathurl>{self.rate}<duration>{n}</duration>'
        t += f'<timecode>{self.rate}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode><media>'
        if m['ancho']:
            t += f'<video><samplecharacteristics>{self.rate}<width>{m["ancho"]}</width><height>{m["alto"]}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></video>'
        if m['canales'] and not m['foto']:
            t += f'<audio><samplecharacteristics><depth>{m["bits"]}</depth><samplerate>{m["sr"]}</samplerate></samplecharacteristics><channelcount>{m["canales"]}</channelcount></audio>'
        return t + '</media></file>'

    def maestro(self, c):
        return self.maestros.setdefault(str(c.ruta), f'masterclip-{len(self.maestros) + 1}')

    def _largo(self, c):
        return (c.fin - c.ini) if c.med['foto'] else max(1, int(c.med['dur'] * self.fps + .02))

    _si = staticmethod(lambda v: 'TRUE' if v else 'FALSE')

    @staticmethod
    def _param(ident, nombre, valor, mini=None, maxi=None, claves=''):
        r = f'<valuemin>{mini}</valuemin><valuemax>{maxi}</valuemax>' if mini is not None else ''
        return f'<parameter authoringApp="PremierePro"><parameterid>{ident}</parameterid><name>{nombre}</name>{r}<value>{valor}</value>{claves}</parameter>'

    def movimiento(self, c):
        """Escala y posición con sus fotogramas clave (editables): `when` cuenta desde el principio del ARCHIVO, no del clip."""
        mov = c.mov or []
        if not mov or all(p['escala'] == 100 and p['x'] == 0 and p['y'] == 0 for p in mov):
            return ''
        W, H = c.med['ancho'] or self.W, c.med['alto'] or self.H
        punto = lambda p: f'<horiz>{_num(p["x"] / W)}</horiz><vert>{_num(p["y"] / H)}</vert>'
        filas = {}
        for p in mov:
            filas[c.ent + max(0, min(c.fin - c.ini, cuadro(p['t'], self.fps)))] = p
        fijo = len(filas) == 1
        esc = '' if fijo else ''.join(f'<keyframe><when>{k}</when><value>{_num(p["escala"])}</value></keyframe>' for k, p in filas.items())
        cen = '' if fijo else ''.join(f'<keyframe><when>{k}</when><value>{punto(p)}</value></keyframe>' for k, p in filas.items())
        p0 = mov[0]
        return ('<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype><mediatype>video</mediatype>'
                + self._param('scale', 'Scale', _num(p0['escala']), 0, 1000, esc) + self._param('rotation', 'Rotation', 0, -8640, 8640)
                + self._param('center', 'Center', punto(p0), claves=cen) + self._param('centerOffset', 'Anchor Point', '<horiz>0</horiz><vert>0</vert>')
                + '</effect></filter>')

    def opacidad(self, c):
        if c.opaco >= 100:
            return ''
        return ('<filter><effect><name>Opacity</name><effectid>opacity</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype><mediatype>video</mediatype>'
                + self._param('opacity', 'opacity', _num(c.opaco), 0, 100) + '</effect></filter>')

    def clip_video(self, c):
        foto = '<stillframe>TRUE</stillframe>' if c.med['foto'] else ''
        modo = f'<compositemode>{c.modo}</compositemode>' if c.modo != 'normal' else ''
        return (f'<clipitem id="clipitem-{c.num}"><masterclipid>{self.maestro(c)}</masterclipid><name>{_e(c.nombre)}</name><enabled>{self._si(c.activo)}</enabled><duration>{self._largo(c)}</duration>{self.rate}'
                f'<start>{c.ini}</start><end>{c.fin}</end><in>{c.ent}</in><out>{c.ent + c.fin - c.ini}</out>{foto}<alphatype>{"straight" if c.alfa else "none"}</alphatype>'
                f'<pixelaspectratio>square</pixelaspectratio><anamorphic>FALSE</anamorphic>{modo}{self.archivo(c)}{self.movimiento(c)}{self.opacidad(c)}'
                f'<labels><label2>{c.color}</label2></labels></clipitem>')

    def clip_texto(self, c):
        """Un título de los de toda la vida (el generador «Text» de Final Cut): en DaVinci entra como título y se escribe encima."""
        t = c.texto
        rgb = [int(str(t.get('color', '#FFFFFF')).lstrip('#')[k:k + 2], 16) for k in (0, 2, 4)]
        col = f'<alpha>255</alpha><red>{rgb[0]}</red><green>{rgb[1]}</green><blue>{rgb[2]}</blue>'
        par = lambda i, n, v, a=None, b=None: self._param(i, n, v, a, b).replace(' authoringApp="PremierePro"', '')
        n = c.fin - c.ini
        # (DaVinci no hace caso de «Origin»: el sitio va como posición del clip, que además se mueve con el ratón)
        sitio = self.movimiento(Clip(med={'ancho': self.W, 'alto': self.H}, ent=0, ini=c.ini, fin=c.fin, mov=[{'t': 0, 'escala': 100, 'x': float(t.get('x', 0)), 'y': float(t.get('y', self.H * .28))}]))
        return (f'<generatoritem id="clipitem-{c.num}"><name>{_e(c.nombre)}</name><enabled>TRUE</enabled><duration>{n}</duration>{self.rate}<start>{c.ini}</start><end>{c.fin}</end><in>0</in><out>{n}</out>'
                '<anamorphic>FALSE</anamorphic><alphatype>black</alphatype><effect><name>Text</name><effectid>Text</effectid><effectcategory>Text</effectcategory><effecttype>generator</effecttype><mediatype>video</mediatype>'
                + par('str', 'Text', _e(self._renglones(t['texto'], t.get('tam') or 64))) + par('fontname', 'Font', _e(t.get('fuente') or 'Arial')) + par('fontsize', 'Size', _num(t.get('tam') or 64), 0, 1000)
                + par('fontstyle', 'Style', 2 if t.get('negrita', True) else 1, 1, 4) + par('fontalign', 'Alignment', 2, 1, 3) + par('fontcolor', 'Font Color', col)
                + par('origin', 'Origin', '<horiz>0</horiz><vert>0</vert>') + f'</effect>{sitio}<labels><label2>{c.color}</label2></labels></generatoritem>')

    def _renglones(self, texto, tam):
        """La frase en renglones que caben en el ancho (el título no los parte solo)."""
        import textwrap
        ancho = max(8, int(self.W * .84 / (float(tam) * .54)))
        return '\n'.join(r for p in str(texto).split('\n') for r in textwrap.wrap(p, ancho) or [''])

    def clip_audio(self, c, canal, pista, indice, ids):
        """Un canal del sonido. El estéreo va en dos (izquierdo y derecho, enganchados), como lo escribe Premiere."""
        n = len(ids)
        enlace = ''.join(f'<link><linkclipref>clipitem-{i}</linkclipref><mediatype>audio</mediatype><trackindex>{pista + k}</trackindex><clipindex>{indice}</clipindex><groupindex>1</groupindex></link>' for k, i in enumerate(ids)) if n > 1 else ''
        nivel = ''
        if abs(c.db) > .01:
            nivel = ('<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid><effectcategory>audiolevels</effectcategory><effecttype>audiolevels</effecttype><mediatype>audio</mediatype>'
                     + self._param('level', 'Level', _num(min(NIVEL_MAX, 10 ** (c.db / 20))), 0, NIVEL_MAX) + '</effect></filter>')
        tipo = '' if self.davinci else f' premiereChannelType="{"stereo" if n > 1 else "mono"}"'
        canales = '' if self.davinci else f'<sourcetrack><mediatype>audio</mediatype><trackindex>{canal + 1}</trackindex></sourcetrack>'
        return (f'<clipitem id="clipitem-{ids[canal]}"{tipo}><masterclipid>{self.maestro(c)}</masterclipid><name>{_e(c.nombre)}</name><enabled>{self._si(c.activo)}</enabled>'
                f'<duration>{self._largo(c)}</duration>{self.rate}<start>{c.ini}</start><end>{c.fin}</end><in>{c.ent}</in><out>{c.ent + c.fin - c.ini}</out>{self.archivo(c)}'
                f'{canales}{nivel}{enlace}<labels><label2>{c.color}</label2></labels></clipitem>')

    def bandejas(self):
        """Una bandeja por pista, numeradas para que se queden en orden, con cada archivo una sola vez."""
        por, vistos = {n: [] for n in ORDEN_BANDEJAS}, set()
        for lista in (self.p['video'], self.p['audio']):
            for nombre, _, clips, clave, _ in lista:
                base = next((n for k, n, _ in PISTAS_V + PISTAS_A if k == clave), nombre)
                for c in clips:
                    if c.texto is None and str(c.ruta) not in vistos:
                        vistos.add(str(c.ruta))
                        por[BANDEJA.get(base, base)].append(c)
        t = ''
        for n, nombre in enumerate(ORDEN_BANDEJAS, 1):
            hijos = ''.join(self.clip_maestro(c) for c in por[nombre])
            if hijos:
                t += f'<bin><name>{n:02d} {nombre}</name><children>{hijos}</children></bin>'
        return t

    def clip_maestro(self, c):
        m, i = c.med, self.maestro(c)
        n = self._largo(c)
        com = f'<masterclipid>{i}</masterclipid><name>{_e(c.ruta.stem)}</name>{self.rate}'
        t = f'<clip id="{i}"><masterclipid>{i}</masterclipid><ismasterclip>TRUE</ismasterclip><duration>{n}</duration>{self.rate}<name>{_e(c.ruta.stem)}</name><media>'
        if m['ancho']:
            foto = '<stillframe>TRUE</stillframe>' if m['foto'] else ''
            t += f'<video><track><clipitem id="{i}-v">{com}{foto}<alphatype>{"straight" if c.alfa else "none"}</alphatype><pixelaspectratio>square</pixelaspectratio><anamorphic>FALSE</anamorphic>{self.archivo(c)}</clipitem></track></video>'
        if m['canales'] and not m['foto']:
            t += '<audio>' + ''.join(f'<track><clipitem id="{i}-a{k + 1}">{com}{self.archivo(c)}<sourcetrack><mediatype>audio</mediatype><trackindex>{k + 1}</trackindex></sourcetrack></clipitem></track>' for k in range(min(2, m['canales']))) + '</audio>'
        return t + f'</media><labels><label2>{c.color}</label2></labels></clip>'

    def pista(self, nombre, cuerpo, apagada=False, candado=False, extra='', salida=''):
        return (f'<track MZ.TrackName="{_e(nombre)}" MZ.TrackTargeted="0" TL.SQTrackExpanded="0" TL.SQTrackShy="0"{extra}>{cuerpo}<enabled>{"FALSE" if apagada else "TRUE"}</enabled>'
                f'<locked>{"TRUE" if candado else "FALSE"}</locked>{salida}</track>')

    def secuencia(self, nombre):
        n, vid, aud = 0, '', ''
        for tit, _, clips, _, ref in self.p['video']:
            t = ''
            for c in clips:
                n += 1
                c.num = n
                t += self.clip_texto(c) if c.texto is not None else self.clip_video(c)
            vid += self.pista(tit, t, apagada=ref, candado=ref)
        k = 1
        for tit, _, clips, _, _ in self.p['audio']:
            est = not self.davinci and (any(c.med['canales'] > 1 for c in clips) or not clips)
            filas = ['', ''] if est else ['']
            for j, c in enumerate(clips, 1):
                ids = list(range(n + 1, n + 1 + len(filas)))
                n += len(filas)
                for q in range(len(filas)):
                    filas[q] += self.clip_audio(c, min(q, max(0, c.med['canales'] - 1)), k, j, ids)
            for q, t in enumerate(filas):
                aud += self.pista(tit, t, extra='' if self.davinci else f' premiereTrackType="{"Stereo" if est else "Mono"}" currentExplodedTrackIndex="{q}" totalExplodedTrackCount="{len(filas)}"',
                                  salida=f'<outputchannelindex>{q + 1}</outputchannelindex>')
            k += len(filas)
        marcas = ''.join(f'<marker><comment>{_e(nota)}</comment><name>{_e(nom)}</name><in>{t}</in><out>-1</out></marker>' for t, nom, nota in self.p['marcas'])
        formato = (f'<format><samplecharacteristics>{self.rate}<codec><name>Apple ProRes 422</name><appspecificdata><appname>Final Cut Pro</appname><appmanufacturer>Apple Inc.</appmanufacturer><appversion>7.0</appversion>'
                   '<data><qtcodec><codecname>Apple ProRes 422</codecname><codectypename>Apple ProRes 422</codectypename><codectypecode>apcn</codectypecode><codecvendorcode>appl</codecvendorcode>'
                   '<spatialquality>1024</spatialquality><temporalquality>0</temporalquality><keyframerate>0</keyframerate><datarate>0</datarate></qtcodec></data></appspecificdata></codec>'
                   f'<width>{self.W}</width><height>{self.H}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance><colordepth>24</colordepth></samplecharacteristics></format>')
        explotada = ' explodedTracks="true"'
        salidas = '<outputs>' + ''.join(f'<group><index>{q}</index><numchannels>1</numchannels><downmix>0</downmix><channel><index>{q}</index></channel></group>' for q in (1, 2)) + '</outputs>'
        return (f'<sequence id="sequence-1"{"" if self.davinci else explotada}><duration>{self.p["dur"]}</duration>{self.rate}<name>{_e(nombre)}</name><media><video>{formato}{vid}</video>'
                f'<audio><numOutputChannels>2</numOutputChannels><format><samplecharacteristics><depth>16</depth><samplerate>{SR}</samplerate></samplecharacteristics></format>{salidas}{aud}</audio></media>'
                f'<timecode>{self.rate}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>{marcas}<labels><label2>Forest</label2></labels></sequence>')

    def todo(self, nombre):
        sec = self.secuencia(nombre)                    # (la secuencia va primero: ahí se describen los archivos y las bandejas los citan)
        return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n' + sangrar(f'<xmeml version="5"><project><name>{_e(nombre)}</name><children>{sec}{self.bandejas()}</children></project></xmeml>'))


def sangrar(t):
    """Una etiqueta por línea, para que se pueda leer y comparar (sin tocar los textos)."""
    from xml.dom import minidom
    s = minidom.parseString(t.encode('utf-8')).documentElement.toprettyxml(indent='\t')
    return re.sub(r'\n\s*\n', '\n', s)


def _con_textos(plan):
    """El mismo plan con la pista de textos escrita a mano: cada frase, un título."""
    datos, fps, nuevo = plan['datos'], plan['fps'], dict(plan)
    if not datos['textos']:
        return None
    clips = []
    for t in sorted(datos['textos'], key=lambda t: float(t['ini'])):
        i, f = cuadro(t['ini'], fps), cuadro(t['fin'], fps)
        if clips and clips[-1].fin > i:
            clips[-1].fin = i
        if f > i:
            clips.append(Clip(nombre=str(t['texto']).replace('\n', ' ')[:60], ini=i, fin=f, ent=0, texto=t, mov=[], db=0, color='Yellow'))
    nuevo['video'] = [(('Textos', col, clips, 'V6', False) if clave == 'V6' and not nom[-1].isdigit() else (nom, col, cs, clave, ref))
                      for nom, col, cs, clave, ref in plan['video'] if not (clave == 'V6' and nom[-1].isdigit())]
    return nuevo


JUNTAS = '3 Capas/Juntas'


def _juntar(clips, salida, fps, dur):
    """Los clips de una pista (ProRes con transparencia, a tamaño completo) en uno solo de `dur` cuadros, SIN recomprimir: sus cuadros tal cual y, entre medias, uno transparente."""
    import av
    import render_sin_resolve as RSR
    import numpy as np
    huecos, forma = [], None
    with av.open(str(salida), 'w', format='mov') as s:
        o = None

        def poner(datos, k):
            p = av.Packet(datos)
            p.stream, p.time_base, p.pts, p.dts, p.duration, p.is_keyframe = o, o.time_base, k * paso, k * paso, paso, True
            s.mux(p)
        k = 0
        for c in sorted(clips, key=lambda c: c.ini):
            with av.open(str(c.ruta)) as e:
                v = e.streams.video[0]
                esta = (v.codec_context.name, v.codec_context.codec_tag, v.codec_context.width, v.codec_context.height, v.codec_context.pix_fmt)
                if forma is None:
                    if esta[0] != 'prores' or v.codec_context.pix_fmt not in ('yuva444p10le', 'yuva444p12le'):
                        raise ValueError(f'{Path(c.ruta).name}: no es ProRes con transparencia')
                    forma = esta
                    o = s.add_stream_from_template(v)
                    o.time_base = v.time_base
                    paso = int(round(1 / (v.average_rate * v.time_base)))
                    with av.open(str(salida) + '.hueco.mov', 'w', format='mov') as h:      # (un cuadro transparente, hecho una vez)
                        vs, _n, pix = RSR._abrir_codificador_alfa(h, v.average_rate, v.codec_context.width, v.codec_context.height)
                        nada = np.zeros((v.codec_context.height, v.codec_context.width, 4), np.uint8)
                        huecos = [bytes(p) for p in vs.encode(RSR._cuadro_yuva10(RSR.planos_yuva10(nada), v.codec_context.width, v.codec_context.height)) + vs.encode(None)]
                elif esta != forma:
                    raise ValueError(f'{Path(c.ruta).name}: no es como los demás de su pista')
                suyos = [bytes(p) for p in e.demux(v) if p.dts is not None][c.ent:c.ent + c.fin - c.ini]
            if c.ini < k:
                raise ValueError('dos clips a la vez en la misma pista')
            for k in range(k, c.ini):
                poner(huecos[0], k)
            for j, datos in enumerate(suyos):
                poner(datos, c.ini + j)
            k = c.ini + len(suyos)
        for k in range(k, dur):
            poner(huecos[0], k)
    Path(str(salida) + '.hueco.mov').unlink(missing_ok=True)


def _con_juntas(plan, carpeta, lib):
    """El plan para el XML de DaVinci cuando hay demasiados clips: las pistas más llenas (los textos, antes que nada), cada una en un clip; sus piezas siguen sueltas en 3 Capas. None si
    ni así cabe. → (plan, archivos nuevos)"""
    nuevo, hechos = dict(plan, video=list(plan['video'])), []
    cuantos = lambda: sum(len(cs) for _, _, cs, clave, _ in nuevo['video'] if clave != 'REF')
    orden = sorted((i for i, (_, _, cs, clave, _) in enumerate(plan['video']) if clave not in ('REF', 'V1') and len(cs) > 1), key=lambda i: (plan['video'][i][3] != 'V6', -len(plan['video'][i][2])))
    for i in orden:
        if cuantos() <= CAPAS_XML:
            break
        nom, color, cs, clave, ref = plan['video'][i]
        if any(c.mov and any((p['escala'], p['x'], p['y']) != (100, 0, 0) for p in c.mov) or c.modo != 'normal' or c.opaco < 100 or not c.activo for c in cs):
            continue                                        # (lo que lleva su propio sitio o su mezcla se queda suelto)
        try:
            r = lib.guardar_con(carpeta / JUNTAS / f'{nom}.mov', lambda t: _juntar(cs, t, plan['fps'], plan['dur']))
        except Exception as e:
            plan['avisos'].append(f'la pista {nom} no se pudo juntar: {e}')
            continue
        hechos.append(r)
        nuevo['video'][i] = (nom, color, [Clip(nombre=f'{nom} (todos)', ruta=Path(r), med=medir(r), ini=0, fin=plan['dur'], ent=0, alfa=True, mov=[], db=0, modo='normal', opaco=100, color=color, activo=True)], clave, ref)
    return (nuevo, hechos) if cuantos() <= CAPAS_XML else (None, hechos)


def srt(textos):
    def s(t):
        ms = int(round(float(t) * 1000))
        return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
    filas = sorted(textos, key=lambda t: float(t['ini']))
    t = []
    for n, a in enumerate(filas, 1):
        fin = float(a['fin'])
        if n < len(filas):
            fin = min(fin, float(filas[n]['ini']))
        ini = max(.04, float(a['ini']))                  # (el que empieza en 0: DaVinci no lo sabe colocar)
        t.append(f"{n}\n{s(ini)} --> {s(max(fin, ini + .04))}\n{str(a['texto']).strip()}\n")
    return '\n'.join(t)


def crear(carpeta, datos=None, notas=None, credito=None):
    """El proyecto editable de una carpeta de estilo (o de propuesta). → {'archivos': […], 'avisos': […]}. Lo que el usuario haya cambiado no se pisa."""
    carpeta = Path(carpeta)
    plan = planear(carpeta, datos)
    datos = plan['datos']
    nombre, d = nombre_base(datos), carpeta / EDITABLE
    lib = OE.Libreta(carpeta)
    credito, notas = _avisos_leeme(plan, lib, notas, credito)
    hechos = [lib.escribir(d / f'{nombre} (Premiere).xml', _Xml(plan).todo(nombre))]
    suyos = [d / OTROS / f'{nombre} (DaVinci).xml', d / OTROS / f'{nombre} (DaVinci, textos editables).xml']
    con = _con_textos(plan)
    entero, juntas, hay_drp = plan, [], (d / f'{nombre} (DaVinci).drp').is_file()
    if sum(len(cs) for _, _, cs, clave, _ in plan['video'] if clave != 'REF') > CAPAS_XML:
        entero, juntas = (None, []) if hay_drp else _con_juntas(plan, carpeta, lib)      # (con su .drp ya hecho, no hace falta)
        hechos += juntas
    if entero is not None:
        hechos.append(lib.escribir(suyos[0], _Xml(entero, True).todo(nombre)))
        if juntas:
            lib.quitar(suyos[1])
        elif con:
            hechos.append(lib.escribir(suyos[1], _Xml(con, True).todo(f'{nombre} (textos editables)')))
    else:
        for f in suyos:                                 # (demasiadas capas: que nadie abra uno que puede colgar DaVinci)
            lib.quitar(f)
    if con:
        hechos.append(lib.escribir(d / 'Subtitulos.srt', '\ufeff' + srt(datos['textos'])))
    if juntas:
        notas = [*notas, 'En DaVinci, cada pista con muchas piezas entra como un solo clip (con más de 30 se cuelga). Para tocar una: corta ahí el clip y pon encima la suelta, de «3 Capas».']
    hechos.append(lib.escribir(d / 'LEEME.txt', leeme(nombre, d, notas, credito)))
    lib.guardar()
    return {'archivos': hechos, 'avisos': plan['avisos'], 'plan': plan}


entregar = crear                                        # (como lo llama el taller de las propuestas)


def _avisos_leeme(plan, lib, notas=None, credito=None):
    """→ (crédito, notas). Lo que venga en capas.json, lo que se pase aquí y lo que ya se dijo otra vez (queda en la libreta: rehacer el proyecto no lo pierde),
    más los planos que van enteros en Motions, que se ven solos: son los clips de V5 sin transparencia."""
    datos = plan['datos']
    credito = lib.poner_credito(credito, datos.get('credito'))
    if notas is not None:
        lib.ficha['notas'] = [str(n).strip() for n in notas if str(n).strip()]
    todas = []
    for n in [*(datos.get('notas') or []), *(lib.ficha.get('notas') or [])]:
        n = str(n).strip()
        if n and n not in todas and not (credito and re.search(r'\bcitar\b', n)):       # (con el crédito entero, el «hay que citar» a secas sobra)
            todas.append(n)
    enteros = [c.nombre for _, _, cs, clave, _ in plan['video'] if clave == 'V5' for c in cs if not c.alfa and not c.med['foto']]
    if enteros and not any(re.search(r'\benter[oa]s?\b', n, re.I) and re.search(r'\bV5\b|\bMotions\b', n) for n in todas):
        planos = {c.nombre[:2] for _, _, cs, clave, _ in plan['video'] if clave != 'REF' for c in cs}
        que = 'Todos los planos van enteros' if {n[:2] for n in enteros} >= planos else 'Van enteros'
        todas.insert(0, f'{que} en V5 Motions (separarlos rompería la luz)' + ('.' if que[0] == 'T' else ': ' + ', '.join(re.sub(r' \(3D entero\)$', '', n) for n in enteros) + '.'))
    return credito, todas


def leeme(nombre, d, notas=(), credito=''):
    """Cinco líneas (qué abrir con cada programa y cómo cambiar algo); debajo, las notas del estilo y el crédito que haya que citar."""
    otro = d / OTROS / f'{nombre} (DaVinci).xml'
    if (d / f'{nombre} (DaVinci).drp').is_file():
        dav = f'doble clic en «{nombre} (DaVinci).drp» (DaVinci 21.2 o más nuevo).'
    elif otro.is_file():
        dav = f'Archivo > Importar > Línea de tiempo > «{OTROS}/{otro.name}».'
    else:
        dav = 'lleva demasiadas piezas para entrar de una vez. Arrastra a la línea de tiempo el video original y, encima, lo que quieras cambiar (3 Capas y 4 Sonido).'
    t = [f'DaVinci Resolve: {dav}', f'Premiere Pro: Archivo > Importar > «{nombre} (Premiere).xml».',
         'Cambiar algo: cada plano y cada sonido es un clip con su nombre, en su pista. Bórralo, apágalo o pon el tuyo encima.',
         'Cambiar un texto: apaga su clip en la pista Textos y arrastra «Subtitulos.srt» a la línea de tiempo; ahí se escribe encima.',
         'Si dice que falta un archivo: elige la carpeta de arriba (3 Capas y 4 Sonido) y encuentra el resto.']
    return '\r\n'.join([*t, *([''] + [f'- {n}' for n in notas] if notas else []), *(['', OE.CITAR, credito] if credito else []), ''])


# ——— la comprobación ———
def leer_xml(ruta):
    """Un lector propio del XML: reconstruye la línea de tiempo (para comprobar que lo escrito dice lo que tiene que decir)."""
    import xml.etree.ElementTree as ET
    raiz = ET.parse(ruta).getroot()
    archivos = {f.get('id'): f for f in raiz.iter('file') if f.find('pathurl') is not None}
    sec = next(raiz.iter('sequence'))
    num = lambda n, k, d=0: float(n.findtext(k)) if n.findtext(k) not in (None, '') else d

    def item(c):
        f = c.find('file')
        f = archivos.get(f.get('id')) if f is not None else None
        r = {'nombre': c.findtext('name'), 'ini': int(num(c, 'start')), 'fin': int(num(c, 'end')), 'ent': int(num(c, 'in')), 'sal': int(num(c, 'out')), 'alfa': c.findtext('alphatype'),
             'ruta': ruta_de(f.findtext('pathurl')) if f is not None else None, 'largo': int(num(f, 'duration')) if f is not None else None, 'foto': c.findtext('stillframe') == 'TRUE', 'activo': c.findtext('enabled') != 'FALSE',
             'color': c.findtext('labels/label2'), 'modo': c.findtext('compositemode') or 'normal', 'escala': [], 'centro': [], 'db': 0.0, 'opacidad': 100.0, 'canal': int(num(c, 'sourcetrack/trackindex'))}
        for p in c.iter('parameter'):
            k = p.findtext('parameterid')
            if k in ('scale', 'center'):
                leido = (lambda n: float(n.text)) if k == 'scale' else (lambda n: (float(n.findtext('horiz')), float(n.findtext('vert'))))
                r['escala' if k == 'scale' else 'centro'] = [(int(q.findtext('when')), leido(q.find('value'))) for q in p.findall('keyframe')] or [(0, leido(p.find('value')))]
            elif k == 'level':
                r['db'] = 20 * math.log10(max(1e-6, float(p.findtext('value'))))
            elif k == 'opacity':
                r['opacidad'] = float(p.findtext('value'))
        return r

    def pistas(tipo):
        return [{'nombre': t.get('MZ.TrackName'), 'apagada': t.findtext('enabled') == 'FALSE', 'candado': t.findtext('locked') == 'TRUE', 'clips': [item(c) for c in t if c.tag in ('clipitem', 'generatoritem')]}
                for t in sec.find('media').find(tipo).findall('track')]
    return {'nombre': sec.findtext('name'), 'dur': int(sec.findtext('duration')), 'fps': int(sec.findtext('rate/timebase')) * (1000 / 1001 if sec.findtext('rate/ntsc') == 'TRUE' else 1),
            'ancho': int(sec.findtext('media/video/format/samplecharacteristics/width')), 'alto': int(sec.findtext('media/video/format/samplecharacteristics/height')),
            'video': pistas('video'), 'audio': pistas('audio'), 'marcas': [(int(m.findtext('in')), m.findtext('name')) for m in sec.findall('marker')],
            'bandejas': [(b.findtext('name'), len(b.find('children'))) for b in raiz.iter('bin')]}


class _Lector:
    """Cuadros sueltos de un archivo, en RGBA y a la mitad (para comparar sobra, y con el equipo cargado la memoria no)."""
    REDUCE = 2

    def __init__(self):
        self.fotos = {}

    def _chico(self, a):
        import numpy as np
        k = self.REDUCE
        h, w = a.shape[0] // k * k, a.shape[1] // k * k
        a = a[:h, :w]
        if a.shape[2] == 4:                              # el color se promedia con su alfa: lo transparente no tiñe el borde
            alfa = a[..., 3:].astype(np.uint32)
            suma = sum(alfa[i::k, j::k] for i in range(k) for j in range(k))
            col = sum(a[i::k, j::k, :3] * alfa[i::k, j::k] for i in range(k) for j in range(k)) / np.maximum(suma, 1)
            return np.concatenate([col, suma / (k * k)], -1).astype(np.float32)
        return (sum(a[i::k, j::k].astype(np.uint16) for i in range(k) for j in range(k)) / np.float32(k * k)).astype(np.float32)

    def en(self, ruta, t, foto):
        import numpy as np
        if foto:
            if ruta not in self.fotos:
                from PIL import Image
                self.fotos[ruta] = self._chico(np.asarray(Image.open(ruta).convert('RGBA')))
            return self.fotos[ruta]
        import av
        with av.open(str(ruta)) as c:
            v = c.streams.video[0]
            v.codec_context.thread_count = 4
            medio = .5 / float(v.average_rate or 30)
            c.seek(max(0, int((t - .001) / v.time_base)) + (v.start_time or 0), stream=v)
            cero = float((v.start_time or 0) * v.time_base)
            ult = None
            for f in c.decode(v):
                ult = f
                if f.time - cero + medio > t:
                    break
            if ult is None:
                return None
            alfa = 'a' in (ult.format.name if not ult.format.name.startswith(('gray', 'pal')) else '')
            return self._chico(ult.to_ndarray(format='rgba' if alfa else 'rgb24', src_colorspace='ITU709', dst_colorspace='ITU709'))


def componer(lt, n, lector, sin=('REF',)):
    """El cuadro n de la línea de tiempo leída, sumando sus pistas de abajo arriba (alfa recto). RGB float 0–255."""
    import numpy as np
    from PIL import Image
    W, H = lt['ancho'] // lector.REDUCE, lt['alto'] // lector.REDUCE
    base = np.zeros((H, W, 3), np.float32)
    for p in lt['video']:
        if p['apagada']:
            continue
        for c in p['clips']:
            if not (c['ini'] <= n < c['fin']) or c['ruta'] is None or not c['activo']:
                continue
            k = c['ent'] + n - c['ini']
            q = lector.en(c['ruta'], k / lt['fps'], c['foto'])
            if q is None:
                continue

            def val(claves, defecto):
                if not claves:
                    return defecto
                ks = [a for a, _ in claves]
                vs = np.array([b for _, b in claves], np.float64).reshape(len(claves), -1)
                r = [float(np.interp(k, ks, vs[:, j])) for j in range(vs.shape[1])]
                return r[0] if len(r) == 1 else r
            esc, (cx, cy) = val(c['escala'], 100.0) / 100, val(c['centro'], (0.0, 0.0))
            alfa = q[..., 3:4] / 255 if q.shape[2] == 4 and c['alfa'] != 'none' else np.ones(q.shape[:2] + (1,), np.float32)
            col = q[..., :3]
            h, w = col.shape[:2]
            if (w, h) != (W, H) or abs(esc - 1) > 1e-6 or abs(cx) > 1e-7 or abs(cy) > 1e-7:
                izq, arr = W / 2 + cx * w - w * esc / 2, H / 2 + cy * h - h * esc / 2
                af = (1 / esc, 0, -izq / esc, 0, 1 / esc, -arr / esc)
                mete = lambda m: np.stack([np.asarray(Image.fromarray(m[..., j]).transform((W, H), Image.AFFINE, af, Image.BICUBIC), np.float32) for j in range(m.shape[2])], -1)
                col, alfa = np.clip(mete(col * alfa), 0, 255), np.clip(mete(alfa), 0, 1)
                col = np.where(alfa > 1e-4, col / np.maximum(alfa, 1e-4), 0)
            alfa = alfa * (c['opacidad'] / 100)
            m = c['modo']
            if m != 'normal':
                a, b = base / 255, col / 255
                col = 255 * {'add': lambda: np.minimum(1, a + b), 'screen': lambda: 1 - (1 - a) * (1 - b), 'multiply': lambda: a * b, 'lighten': lambda: np.maximum(a, b), 'darken': lambda: np.minimum(a, b),
                             'difference': lambda: abs(a - b), 'overlay': lambda: np.where(a < .5, 2 * a * b, 1 - 2 * (1 - a) * (1 - b)), 'hardlight': lambda: np.where(b < .5, 2 * a * b, 1 - 2 * (1 - a) * (1 - b)),
                             'softlight': lambda: (1 - 2 * b) * a * a + 2 * b * a}[m]()
            base = base * (1 - alfa) + col * alfa
    return base


def comprobar(carpeta, cuadros=6, guardar=None):
    """Repasa el XML ya escrito: archivos, duraciones, huecos, sonido y que las capas sumadas den el vídeo final. → {'bien': bool, 'fallos': […], 'avisos': […], 'cuadros': […]}"""
    import numpy as np
    carpeta = Path(carpeta)
    datos = leer(carpeta)
    lt = leer_xml(carpeta / EDITABLE / f'{nombre_base(datos)} (Premiere).xml')
    fallos, avisos, res = [], [], []
    for tipo in ('video', 'audio'):
        for p in lt[tipo]:
            ant = 0
            for c in p['clips']:
                if c['ruta'] and not Path(c['ruta']).is_file():
                    fallos.append(f"{p['nombre']}: falta {c['ruta']}")
                if c['ini'] < ant:
                    fallos.append(f"{p['nombre']}: «{c['nombre']}» pisa al anterior")
                if c['fin'] - c['ini'] != c['sal'] - c['ent']:
                    fallos.append(f"{p['nombre']}: «{c['nombre']}» no dura lo que ocupa")
                if c['largo'] and not c['foto'] and c['sal'] > c['largo']:
                    fallos.append(f"{p['nombre']}: «{c['nombre']}» pide más de lo que dura el archivo")
                ant = c['fin']
    # huecos: cuadros en los que ninguna pista encendida tiene imagen
    llenos = np.zeros(lt['dur'], bool)
    for p in lt['video']:
        if not p['apagada']:
            for c in p['clips']:
                llenos[c['ini']:c['fin']] = True
    if not llenos.all():
        q = np.flatnonzero(~llenos)
        fallos.append(f'hueco sin imagen: {len(q)} cuadros, desde {q[0] / lt["fps"]:.2f} s')
    final = video_final(carpeta, datos)
    if final and cuadros:
        lec, fin = _Lector(), medir(final)
        tope = min(lt['dur'], int(fin['dur'] * lt['fps']))
        for n in [int(tope * (k + .5) / cuadros) for k in range(cuadros)]:
            a, b = componer(lt, n, lec), lec.en(final, n / lt['fps'], False)
            if a.shape != b[..., :3].shape:
                from PIL import Image
                b = np.asarray(Image.fromarray(b[..., :3].astype(np.uint8)).resize((a.shape[1], a.shape[0]), Image.BICUBIC), np.float32)
            b = b[..., :3]
            h, w = a.shape[0] // 4 * 4, a.shape[1] // 4 * 4
            bloque = lambda q: q[:h, :w].reshape(h // 4, 4, w // 4, 4, 3).mean((1, 3))
            res.append((round(n / lt['fps'], 2), round(float(np.abs(a - b).mean()), 2), round(float(np.abs(bloque(a) - bloque(b)).mean()), 2)))
            if guardar:
                from PIL import Image
                Path(guardar).mkdir(parents=True, exist_ok=True)
                Image.fromarray(np.clip(np.concatenate([a, b], 1), 0, 255).astype(np.uint8)).resize((a.shape[1], a.shape[0] // 2)).save(Path(guardar) / f'{n:05d}.jpg', quality=88)
        malos = [r for r in res if r[1] >= 3 or r[2] >= 2]     # (el grano, que no va en las capas, se va al promediar)
        if malos:
            (avisos if datos.get('provisional') else fallos).append('las capas no dan el vídeo final en: ' + ', '.join(f'{t} s (diferencia {d})' for t, d, _ in malos))
    return {'bien': not fallos, 'fallos': fallos, 'avisos': avisos, 'cuadros': res, 'linea': lt}


if __name__ == '__main__':
    r = crear(sys.argv[1])
    print('\n'.join(str(a) for a in r['archivos']), *r['avisos'], sep='\n')
    q = comprobar(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
    print('BIEN' if q['bien'] else 'FALLOS', q['fallos'], q['avisos'], q['cuadros'])
