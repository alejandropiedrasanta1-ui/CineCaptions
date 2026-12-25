# CineCaptions · By Cinema Productions
# 1_codigo/ia_texto.py — IA de texto local (Qwen3): corrige, elige palabras clave y emojis virales, quita signos.
"""
ia_texto.py  (v5.1; v5.2 emojis, signos y servidor)
---------------------------------------------------
La IA de texto: corrige la transcripcion, elige las palabras clave y los
emojis con criterio de subtitulos VIRALES, con un modelo LOCAL (Qwen3
Instruct, en el motor de voz; sin coste por uso, sin internet despues de
instalarlo).

Se apoya en lo que ya funcionaba:
  * los tiempos de cada palabra NO se tocan (las correcciones son palabra
    por palabra en la misma posicion);
  * los grupos contexto / principal / complemento los arma
    sugerencias_ia._roles_por_bloque, con sus reglas: el modelo solo dice
    cuanto pesa cada palabra en su frase, mezclado con el puntaje de
    siempre. Asi una respuesta rara del modelo no puede romper el diseño;
  * v5.2: los emojis que propone el modelo se traducen al catalogo del
    programa (emojis.catalogo): uno que no tenga imagen no se pone; se
    respetan los elegidos a mano y nunca van dos palabras seguidas con emoji.

v5.2: el modelo queda CARGADO unos minutos (motor_texto.py --servidor): la
segunda pulsacion de «Asistencia» tarda segundos. Antes de transcribir
se libera (liberar()) para dejarle la GPU al motor de voz.

Si la IA no esta instalada (o falla), roles_inteligentes() usa el motor de
siempre (heuristico) y corregir no cambia nada: el un-clic funciona igual.
"""
import json
import os
import queue
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import motor_voz
import sugerencias_ia

PESO_IA = 0.7          # cuanto manda el modelo frente al puntaje de siempre
DENSIDAD_UN_CLIC = 0.9
INACTIVO_S = 180       # segundos que el modelo queda cargado sin trabajo
SIN_SENAL_S = 100      # v5.11: sin ninguna línea del modelo durante tanto = colgado (una pasada normal da una línea cada pocos segundos; antes 240 s: se veía «cargando» 4 min)
SIN_AVANCE_S = 420     # v5.71: con LATIDO (vivo) pero sin ninguna tanda terminada en tanto = colgado de verdad (antes 100 s mataban tandas lentas en CPU)
AVISO_LENTA_S = 35    # a partir de aquí se le dice al usuario que la IA tarda y cuánto falta para probar el modelo ligero
FALLOS_SEGUIDOS_MAX = 2
_FALLOS = {'n': 0, 'avisado': False}


def _reg():
    try:
        import registro
        return registro
    except Exception:
        return None


def abortar():
    """Mata la IA de texto SIN pedir el candado (quien lo tiene puede ser quien está colgado): el vigía lo usa; el pedido en curso falla y analizar()
    prueba con el modelo de respaldo / el motor de reglas."""
    s = _SRV.get('s')
    if s is not None and s.vivo():
        try:
            motor_voz.dar_prisa(s.p)           # (v6.14: matado con prioridad baja y el PC ocupado, tardaba en devolver la memoria)
            s.p.kill()
            return True
        except Exception:
            pass
    return False
# los signos que se quitan con «Asistencia» (pedido: «que quite . comillas
# todos los signos»): el estilo de los subtitulos virales va sin puntuacion
SIGNOS = '.,;:…"\'“”«»‘’()[]{}¡!¿?-–—'
VS16 = '️'


def script():
    return motor_voz._base_recursos() / 'motor_qwen' / 'motor_texto.py'


def disponible():
    # v6.12: y que alguna SIGA en el disco (listo.json solo dice que un día se instaló; ver motor_voz.falta_de_voz)
    info = motor_voz.info_instalado()
    return bool(info and info.get('modelo_texto') and motor_voz.modelos_texto_descargados())


def activa():
    """v5.71: instalada Y no desactivada en esta sesión por fallos seguidos (quien tiene respaldo lo usa sin pasar por un error)."""
    return _FALLOS['n'] < FALLOS_SEGUIDOS_MAX and disponible()


_CABE = {'t': -1e9, 'si': True}


def cabe_ahora():
    """v6.08 (informes de la 6.07, equipos sin NVIDIA y poca RAM: GO «atascado» 7 min en el paso de la PRO): la regla de GO
    (motor_voz.ia_texto_cabe) para los que llaman al modelo por su cuenta (la PRO: titulares, perfil, director de motions). Sin tarjeta o
    sin sitio en ella el modelo corre en el procesador (~2 s por palabra, minutos) y la PRO se quedaba ahí; ahora van las reglas. Se
    memoriza 60 s (llama a nvidia-smi: nunca desde el hilo de la interfaz) y se anota una vez por GO."""
    ahora = time.monotonic()
    if ahora - _CABE['t'] > 60:
        try:
            si, motivo = motor_voz.ia_texto_cabe()
        except Exception:
            si, motivo = True, ''
        _CABE.update(t=ahora, si=bool(si))
        if not si:
            r = _reg()
            if r:
                r.info(f'Edición PRO sin la IA de texto esta vez: {motivo}. Titulares y motions van por reglas.', 'GO · rendimiento')
    return _CABE['si']


# ---------------------------------------------------------------------------
# el servidor (un proceso con el modelo cargado)
# ---------------------------------------------------------------------------
class _Servidor:
    en_tarjeta = ocupa = True          # (v6.14: ver motor_voz._ServidorVoz)
    retiene = 0.0

    def __init__(self, modelo, espera=False, prisa=True):
        """v6.14: `prisa` = el usuario está esperando (prioridad normal). `espera` = que prepare los pesos en la RAM sin tocar la tarjeta (la está usando la voz) hasta a_la_tarjeta() o el primer pedido."""
        self.modelo = modelo
        self.en_tarjeta, self.ocupa, self.aparcada = not espera, not espera, threading.Event()         # (ver motor_voz._ServidorVoz)
        entorno = dict(os.environ)
        entorno['PYTHONIOENCODING'] = 'utf-8'
        entorno['PYTHONUNBUFFERED'] = '1'
        entorno['CINECAPTIONS_PADRE'] = str(os.getpid())     # v6.02: programa cerrado = IA cerrada (motor_texto.vigilar_padre)
        entorno.pop('PYTHONPATH', None)
        motor_voz._sin_dyld(entorno).pop('PYTHONHOME', None)        # (v5.86: en la Mac, sin las DYLD_* del programa empaquetado)
        motor_voz.esperar_puesta_al_dia()      # v5.72: no arrancar mientras pip pone al día sus librerías
        self.p = subprocess.Popen([str(motor_voz.python_motor()), '-s', '-u', str(script()), '--servidor',
                                   '--modelo', modelo, '--inactivo', str(INACTIVO_S)] + (['--espera'] if espera else []),
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env=entorno, creationflags=motor_voz.CON_PRISA if prisa else motor_voz.SERVIDOR, cwd=str(motor_voz.carpeta()))
        self.lineas = queue.Queue()
        self.errores = []
        threading.Thread(target=self._leer, daemon=True, name='ia-texto-out').start()
        threading.Thread(target=self._leer_err, daemon=True, name='ia-texto-err').start()

    def _leer(self):
        for linea in iter(self.p.stdout.readline, b''):
            texto = linea.decode('utf-8', 'replace').rstrip()
            if texto.startswith('APARCADA|'):              # (porque se lo pedimos o porque lleva un rato sin trabajo)
                self.en_tarjeta = self.ocupa = False
                self.retiene = motor_voz._retiene(texto)
                self.aparcada.set()
                continue
            if texto.startswith('OCUPADA|'):
                self.en_tarjeta = self.ocupa = True
                continue
            self.lineas.put(texto)
        self.lineas.put(None)

    def _leer_err(self):
        for linea in iter(self.p.stderr.readline, b''):
            self.errores.append(linea.decode('utf-8', 'replace').rstrip())
            del self.errores[:-40]

    def vivo(self):
        return self.p.poll() is None

    def _hacer_sitio(self):
        """v6.14: va a subir desde la RAM: si le falta lo poco que retiene la voz aparcada, la voz se cierra del todo (Gemma no cabía por décimas y entraba la ligera)."""
        voz = motor_voz._SRV_VOZ.get('s')
        if self.en_tarjeta or not motor_voz.retenido_gb(voz):
            return
        necesita = next((n for c, _r, _m, n, _u in motor_voz.MODELOS_TEXTO if c == self.modelo), 0.0)
        motor_voz._LIBRE['t'] = 0.0
        if (motor_voz.vram_libre_gb() or 0.0) + motor_voz.retenido_gb(self) < necesita:
            motor_voz.liberar(cerrar=True)

    def a_la_tarjeta(self):
        """v6.14: la voz ya terminó: que suba los pesos y se caliente (no espera a que acabe)."""
        self._hacer_sitio()
        self.en_tarjeta = True
        motor_voz.dar_prisa(self.p)
        self.p.stdin.write(b'tarjeta\n')
        self.p.stdin.flush()

    def pedir(self, entrada, salida, linea_cb, timeout=900, sin_senal=SIN_SENAL_S):
        """v5.11: `sin_senal` = segundos sin ninguna línea del modelo tras los que se da por colgado, se mata y se devuelve el fallo (antes esperaba
        hasta 15 min con el candado tomado)."""
        self._hacer_sitio()
        self.en_tarjeta = True
        motor_voz.dar_prisa(self.p)
        self.p.stdin.write((json.dumps({'entrada': entrada, 'salida': salida}) + '\n').encode('utf-8'))
        self.p.stdin.flush()
        inicio = ultima = avance = time.time()
        ultimo_aviso = 0.0
        while time.time() - inicio < timeout:
            try:
                linea = self.lineas.get(timeout=1.0)
            except queue.Empty:
                if not self.vivo():
                    break
                callada = time.time() - ultima
                quieta = time.time() - avance
                if callada > sin_senal or quieta > SIN_AVANCE_S:
                    self.cerrar()
                    return False, (f'la IA de texto se quedó sin responder {int(sin_senal)} s' if callada > sin_senal else
                                   f'la IA de texto no avanzó en {int(SIN_AVANCE_S)} s')
                if quieta > AVISO_LENTA_S and time.time() - ultimo_aviso > 10:
                    ultimo_aviso = time.time()
                    try:
                        linea_cb('ESTADO', 'La IA de texto va lenta en este equipo, sigue trabajando…' if callada < quieta else
                                 f'La IA de texto tarda más de lo normal… si no responde en {max(1, int(sin_senal - callada))} s pruebo con el modelo ligero.')
                    except Exception:
                        pass
                continue
            ultima = time.time()
            if linea is None:
                break
            tipo, _, resto = linea.partition('|')
            if tipo == 'LATIDO':                      # v5.71: el modelo sigue vivo calculando una tanda (no es avance, pero no está colgado)
                if ultima - avance > SIN_AVANCE_S:     # (latidos seguidos no pueden esconder un cuelgue: lo cazó simular_equipos.py)
                    self.cerrar()
                    return False, f'la IA de texto no avanzó en {int(SIN_AVANCE_S)} s'
                continue
            avance = ultima
            if tipo == 'LISTO':
                return True, resto
            if tipo == 'ERROR':
                return False, resto
            if tipo == 'FIN':
                break
            linea_cb(tipo, resto)
        if time.time() - inicio >= timeout and self.vivo():
            # v5.71: con LATIDO el corte normal de un modo lento es este tope; antes se informaba la última línea de stderr (p. ej. la barra
            # «Loading checkpoint shards: 100%») como si fuera el motivo
            self.cerrar()
            return False, f'la IA de texto no terminó en {int(timeout)} s'
        return False, motor_voz.motivo_de_errores(self.errores, 'la IA de texto se cerró')     # v5.85: sin las barras de carga como motivo

    def cerrar(self):
        try:
            if not self.ocupa:                     # v6.14: preparándose o aparcado en la RAM: no tiene nada que soltar y puede tardar en leer «salir» (GO esperaba 8 s)
                raise InterruptedError
            self.p.stdin.write(b'salir\n')
            self.p.stdin.flush()
            self.p.wait(timeout=8)
        except Exception:
            try:
                motor_voz.dar_prisa(self.p)    # (v6.14: como en motor_voz)
                self.p.kill()
                self.p.wait(timeout=1)
            except Exception:
                pass
        try:                                   # (v5.5.17: como motor_voz: sin «Exception ignored… Errno 22» al recoger la tubería)
            self.p.stdin.close()
        except Exception:
            pass


_SRV = {'s': None}
_PREFERIDO = {'m': None}      # el modelo que SÍ funcionó tras fallar el grande: en esta sesión se va directo a él (no se vuelven a perder ~100 s cada vez)
_USADO = {'m': None}          # v6.13: a nombre de qué modelo va la última respuesta de _consulta (_firma)
_LOCK = threading.Lock()


_RETENIDA = [False]


def retener(si):
    """v6.14: con «Todo por ti» y sin Resolve de por medio (MP4, Premiere), la IA que ve se queda entre pensar la edición y repasarla: nadie más quiere la tarjeta y
    volver a cargarla son 16 GB. Lo quita todo_por_ti.terminar, pase lo que pase."""
    _RETENIDA[0] = bool(si)
    if not si:
        _QUIERE_VER[0] = False                               # (el GO terminó: el siguiente dirá si mira el video)


def liberar(forzar=False, cerrar=False):
    """Descarga el modelo (deja la GPU para el motor de voz o para Resolve). v6.14: si se puede, el proceso se queda aparcado en la RAM con la tarjeta libre
    (motor_voz.aparcar) y el siguiente GO no lo arranca de cero; sin trabajo se cierra solo a los INACTIVO_S. `cerrar=True` = cerrarlo del todo."""
    if _RETENIDA[0] and not forzar:
        return
    with _LOCK:
        s = _SRV['s']
        if s is None:
            return
        if not cerrar and motor_voz.aparcar(s):
            motor_voz._LIBRE['t'] = 0.0
            return
        _SRV['s'] = None
    s.cerrar()
    motor_voz._LIBRE['t'] = 0.0             # v6.13: la memoria libre está memorizada 5 s: lo que se mida ahora, ya sin este modelo


def _rango(modelo):
    """v5.46: la posición de una IA de texto en motor_voz.MODELOS_TEXTO (0 = la mejor); las desconocidas, al final."""
    claves = [m[0] for m in motor_voz.MODELOS_TEXTO]
    return claves.index(str(modelo)) if str(modelo) in claves else len(claves)


def _respaldos(modelo):
    """v5.46: si `modelo` falla, las de debajo que estén descargadas (Gemma 4 E4B → Qwen3-1.7B; v6.02: sin Qwen3.5-4B)."""
    hay = motor_voz.modelos_texto_descargados()
    return [m for m in hay if _rango(m) > _rango(modelo) and m != '4B']          # (v6.12: solo las que están: cargar ya no descarga)


_SIN_PRECARGA = [False]           # v5.56: este GO no correrá el modelo (Temas 1/3 sin la PRO): no cargarlo en segundo plano


def precarga_en_este_go(hace_falta):
    """v5.56: lo dice GO al empezar; si el modelo no hace falta, precargar() no lo carga (gastaría la GPU mientras Resolve coloca)."""
    _SIN_PRECARGA[0] = not hace_falta


def hace_falta():
    """v5.56: False si este GO no correrá el modelo (no se carga ni se le hace sitio descargando la voz; al final GO suelta las dos igual)."""
    return not _SIN_PRECARGA[0]


def _dentro(s):
    """¿Ese servidor tiene sus pesos en la tarjeta (o subiendo)?"""
    return getattr(s, 'en_tarjeta', True)


_QUIERE_VER = [False]              # v6.14: este GO va a mirar el video («Todo por ti»): la que hace falta es la que ve, aunque para lo demás bastara la ligera


def _la_que_toca():
    """La IA de texto para lo que viene: la que ve si este GO la necesita y cabe (con el sitio prestado de Resolve: ve()), o la de siempre."""
    if _QUIERE_VER[0] and _PREFERIDO['m'] in (None, 'gemma4') and 'gemma4' in motor_voz.modelos_texto_descargados():
        necesita = next(n for c, _r, _m, n, _u in motor_voz.MODELOS_TEXTO if c == 'gemma4')
        if (motor_voz.vram_libre_gb() or 0.0) + _nuestro() >= necesita:
            return 'gemma4'
    return motor_voz.modelo_texto(motor_voz.info_instalado() or {})


def _nuestro():
    """Los GB de tarjeta que ocupan ahora nuestros motores (se sueltan cuando hace falta)."""
    v, t = motor_voz._SRV_VOZ.get('s'), _SRV.get('s')
    gb = motor_voz.retenido_gb(v) + motor_voz.retenido_gb(t)
    if v is not None and v.vivo() and getattr(v, 'ocupa', True) and '@cpu' not in str(v.modelo or ''):
        gb += motor_voz.VOZ_PICO_GB.get(str(v.modelo or '1.7B'), 6.0)
    if t is not None and t.vivo() and getattr(t, 'ocupa', True):
        gb += next((usa for c, _r, _m, _n, usa in motor_voz.MODELOS_TEXTO if c == str(t.modelo)), 4.0)
    return gb


def preparar(ojos=False, prisa=True):
    """v6.14: GO acaba de empezar (o se eligió un video: `prisa=False`) y la tarjeta es de la voz: la IA de texto arranca YA, pero en la RAM (importar torch y abrir los pesos era lo más largo de su
    espera y no necesita la tarjeta); precargar() la sube cuando la voz termina. `ojos` = este GO va a mirar el video. En un hilo (llama a nvidia-smi).
    True si quedó en marcha. Sin tarjeta NVIDIA o con poca RAM no hace nada: precargar() la carga después de la voz, como siempre."""
    _QUIERE_VER[0] = bool(ojos)
    try:
        if _SIN_PRECARGA[0] or not activa() or motor_voz.ES_MAC or not motor_voz.vram_total_gb() or (motor_voz.ram_libre_gb() or 0.0) < 6.0:
            return False
        quiero = _la_que_toca()
        if not _LOCK.acquire(blocking=False):
            return True
        try:
            s = _SRV['s']
            if s is None or not s.vivo():
                _SRV['s'] = _Servidor(quiero, espera=True, prisa=prisa)
            elif prisa:
                motor_voz.dar_prisa(s.p)
            return True
        finally:
            _LOCK.release()
    except Exception:
        return False


def precargar():
    """v5.3: arranca la IA de texto EN SEGUNDO PLANO (modelo + calentamiento) sin bloquear a nadie. Se llama al pulsar GO
    (mientras la voz trabaja) o al terminar la voz: cuando llegan las palabras, el modelo ya esta listo. True si quedo en
    marcha o ya estaba. v6.14: si esperaba en la RAM (preparar, o aparcada del GO anterior), sube a la tarjeta."""
    try:
        if not disponible() or _SIN_PRECARGA[0]:
            return False
        if not _LOCK.acquire(blocking=False):          # un pedido esta corriendo: el servidor ya existe
            return True
        try:
            s = _SRV['s']
            quiero = _la_que_toca()
            if s is not None and s.vivo() and _rango(quiero) != _rango(s.modelo) and (_rango(quiero) < _rango(s.modelo) or not _dentro(s)):
                s.cerrar()                         # v5.5.17: ahora cabe una mejor (p. ej. GO sin Resolve), o la que esperaba en la RAM ya no cabe
                s = None
            if s is None or not s.vivo():
                _SRV['s'] = _Servidor(quiero)
            elif not _dentro(s):
                s.a_la_tarjeta()
            return True
        finally:
            _LOCK.release()
    except Exception:
        _SRV['s'] = None
        return False


# v5.4.25: el resultado de la IA se guarda por huella (palabras + idioma + modo + modelo + motor): volver a pulsar GO sobre el mismo video (probar otro tema) no vuelve a correr el modelo
# (7 s con la GPU libre, hasta 2 min cuando hay otras cosas usándola) y deja el mismo resultado. Se guarda con archivos_seguros; se conservan las últimas 80.
_CACHE_MAX = 160          # (v6.14: «Todo por ti» guarda hasta 4 más por video: lo que mira, lo que oye, lo que decide y su repaso)


def _carpeta_cache():
    return Path.home() / 'DaVinciSubtitles' / 'ia_cache'


def _clave_cache(textos, idioma, modo, modelo):
    import hashlib
    try:
        motor = hashlib.sha1(script().read_bytes()).hexdigest()[:12]
    except Exception:
        motor = 'sin-motor'
    base = json.dumps({'v': 1, 'palabras': textos, 'idioma': idioma, 'modo': modo or '', 'modelo': modelo, 'motor': motor}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(base.encode('utf-8')).hexdigest()


def _resultado_de_datos(datos):
    return {'correcciones': {int(k): v for k, v in (datos.get('correcciones') or {}).items()},
            'pesos': {int(k): float(v) for k, v in (datos.get('pesos') or {}).items()},
            'emojis': {int(k): str(v) for k, v in (datos.get('emojis') or {}).items()},
            'modelo': datos.get('modelo'), 'segundos': datos.get('segundos')}


def _leer_cache(clave):
    try:
        import archivos_seguros
        datos = archivos_seguros.leer_json(_carpeta_cache() / (clave + '.json'), None)
        if isinstance(datos, dict) and 'correcciones' in datos and 'pesos' in datos:
            return _resultado_de_datos(datos)
    except Exception:
        pass
    return None


def _guardar_cache(clave, datos):
    try:
        import archivos_seguros
        carpeta = _carpeta_cache()
        archivos_seguros.escribir_json(carpeta / (clave + '.json'), {k: datos.get(k) for k in ('correcciones', 'pesos', 'emojis', 'modelo', 'segundos')})
        viejos = sorted(carpeta.glob('*.json'), key=lambda f: f.stat().st_mtime, reverse=True)[_CACHE_MAX:]
        for f in viejos:
            try:
                f.unlink()
            except OSError:
                pass
    except Exception:
        pass


def _otro_modelo(modelo):
    """v6.12: el modelo que de verdad contestó si fue uno PEOR que `modelo`, o None. v6.13: lo dice el servidor que atendió (_USADO), no solo
    _PREFERIDO: con la ligera ya cargada y sitio de pronto para Gemma, lo de la ligera se guardaba como si fuera de Gemma."""
    usado = _USADO['m']
    return usado if usado and usado != modelo else None


def _firma(pedido, servidor):
    """v6.13: el modelo a nombre del que se guarda una respuesta: el del servidor que contestó si es peor que el pedido (uno mejor vale por él)."""
    usado = getattr(servidor, 'modelo', None) or pedido
    return usado if _rango(usado) > _rango(pedido) else pedido


def _guardar_modo(archivo, datos):
    """v6.12: la caché de escenas, perfil y motions (con archivos_seguros; el tope de _CACHE_MAX vale para todas juntas)."""
    try:
        import archivos_seguros
        archivos_seguros.escribir_json(archivo, datos)
    except Exception:
        pass


def _sin_traducciones(textos, resultado, idioma):
    """v5.4.51: la IA a veces «corrige» TRADUCIENDO (en un vídeo en inglés, «effects» -> «efectos»). Con el diccionario del idioma: si la palabra
    original existe en ese idioma y la «corrección» no, no es una corrección y se descarta."""
    if str(idioma or '')[:2] != 'en':                                # (los diccionarios con tildes no las traen todas: «como» -> «cómo» se perdería;
        return resultado                                               #  ahí manda la barrera de letras del motor, motor_texto.traduce)
    try:
        import ortografia
        corrector = ortografia._corrector(idioma)
    except Exception:
        corrector = None
    if corrector is None or not resultado.get('correcciones'):
        return resultado
    limpia = lambda t: ''.join(c for c in str(t).lower() if c.isalpha() or c in "'")      # noqa: E731
    buenas = {}
    for i, nueva in resultado['correcciones'].items():
        vieja = textos[i] if 0 <= i < len(textos) else ''
        v, n = limpia(vieja), limpia(nueva)
        if v and n and v != n and corrector.known([v]) and not corrector.known([n]):
            continue
        buenas[i] = nueva
    return dict(resultado, correcciones=buenas)


def en_cache(palabras, idioma='es', modo=None):
    """v5.56: ¿analizar() reutilizaría su resultado guardado? (la ETA de GO no cuenta entonces el tiempo del modelo). Nunca lanza."""
    try:
        textos = [str(p.get('word', '')).strip() for p in palabras]
        return _leer_cache(_clave_cache(textos, idioma, modo, _PREFERIDO['m'] or motor_voz.modelo_texto())) is not None
    except Exception:
        return False


def analizar(palabras, idioma='es', progreso=None, estado=None, modo=None):
    """Corre el modelo. Devuelve {'correcciones': {i: palabra}, 'pesos': {i: 0..1},
    'emojis': {i: glifo}}. Lanza RuntimeError si no se pudo."""
    textos = [str(p.get('word', '')).strip() for p in palabras]
    clave = None
    try:
        clave = _clave_cache(textos, idioma, modo, _PREFERIDO['m'] or motor_voz.modelo_texto())
        guardado = _leer_cache(clave)
        if guardado is not None:
            r0 = _reg()
            if r0:
                r0.info('Resultado de la IA reutilizado (mismas palabras, mismo idioma): no se vuelve a correr el modelo.', 'IA de texto')
            return _sin_traducciones(textos, guardado, idioma)
    except Exception:
        clave = None
    fd, entrada = tempfile.mkstemp(prefix='cinecaptions_texto_', suffix='.json')
    os.close(fd)
    salida = entrada[:-5] + '.out.json'
    Path(entrada).write_text(json.dumps({'idioma': idioma, 'palabras': textos, 'modo': modo or ''}, ensure_ascii=False), encoding='utf-8')

    def linea(tipo, texto):
        if tipo == 'PROGRESO' and progreso:
            try:
                progreso(float(texto))
            except ValueError:
                pass
        elif tipo == 'ESTADO' and estado:
            estado(texto)

    try:
        info = motor_voz.info_instalado() or {}
        modelo = motor_voz.modelo_texto(info)
        r = _reg()
        if _FALLOS['n'] >= FALLOS_SEGUIDOS_MAX:
            # v5.11: dos fallos seguidos = no se vuelve a perder tiempo con la IA de texto en esta sesión (motor de reglas); reiniciar la reactiva
            if not _FALLOS['avisado']:
                _FALLOS['avisado'] = True
                if r:
                    # v5.71: aviso, no error: los subtítulos salen igual (motor de reglas / diccionario)
                    r.aviso('La IA de texto falló %d veces seguidas: sigo con el motor de reglas (sin corrección por IA) hasta reiniciar el programa. '
                            'Si el motor está dañado, CineCaptions lo repara solo.' % _FALLOS['n'], 'IA de texto')
            raise RuntimeError('la IA de texto está desactivada en esta sesión tras fallar varias veces')
        # v5.11: si el modelo grande falla, se cambia SOLO al ligero (1.7B) antes de rendirse; cada intento queda en el Registro
        modelos = [modelo] + _respaldos(modelo)              # (v5.46: Gemma 4 E4B → Qwen3-1.7B)
        if _PREFERIDO['m'] and _PREFERIDO['m'] != modelo:
            modelos = [_PREFERIDO['m']]
        ok, texto = False, ''
        for k, m in enumerate(modelos):
            with _LOCK:
                s = _SRV['s']
                if s is not None and s.vivo() and not _dentro(s) and _rango(s.modelo) < _rango(m):
                    s.cerrar()                             # v6.14: la que esperaba en la RAM ya no cabe en la tarjeta: la que sí
                if s is None or not s.vivo() or (k and getattr(s, 'modelo', None) != m):
                    if estado:
                        estado('Cargando la IA de texto (la primera vez tarda unos segundos)…' if not k else 'La IA de texto falló; pruebo con la de respaldo…')
                    s = _Servidor(m)
                    _SRV['s'] = s
                try:
                    # v5.71: el tope total crece con el largo (en CPU van ~1,8 s por palabra; 900 s fijos cortaban un video largo vivo)
                    ok, texto = s.pedir(entrada, salida, linea, timeout=max(900, 3 * len(textos)))
                except Exception as e:                 # p. ej. el proceso murió antes de aceptar el pedido (tubería rota)
                    ok, texto = False, f'{type(e).__name__}: {e}'
                if not ok:
                    # un servidor muerto o colgado no se reutiliza
                    s.cerrar()
                    _SRV['s'] = None
            if ok:
                if k and r:
                    r.ok(f'La IA de texto funcionó con el modelo {m}.', 'IA de texto')
                if k:
                    _PREFERIDO['m'] = m
                break
            if r:
                r.aviso(f'La IA de texto ({m}) falló: {str(texto)[:200]}', 'IA de texto')
        if not ok:
            _FALLOS['n'] += 1
            raise RuntimeError(texto)
        if _FALLOS['n'] and r:
            r.ok('La IA de texto volvió a funcionar.', 'IA de texto')
        _FALLOS['n'], _FALLOS['avisado'] = 0, False
        datos = json.loads(Path(salida).read_text(encoding='utf-8'))
        if clave:
            # v6.12: con la huella del modelo que DE VERDAD respondió: lo del ligero (cuando el grande falló) se guardaba como si fuera del grande y
            # ese video ya no volvía a pasar por el bueno
            _guardar_cache(_clave_cache(textos, idioma, modo, _firma(m, s)), datos)
        return _sin_traducciones(textos, _resultado_de_datos(datos), idioma)
    finally:
        for f in (entrada, salida):
            try:
                os.unlink(f)
            except OSError:
                pass


def _consulta(datos, nombre, cargando, estado=None, timeout=600, ojos=False):
    """v6.12: un pedido a la IA de texto en uno de sus modos (escenas, revisar, perfil, motions): → (respuesta, '') o (None, motivo). Lo que cada uno
    repetía por su lado y, sobre todo, lo que solo hacía analizar(): si el modelo grande falla (memoria, archivo dañado) prueba con el ligero antes de
    rendirse, y si fallan todos cuenta como fallo (dos seguidos = reglas en lo que queda de sesión, en vez de esperar 100 s en cada paso de la PRO).
    v6.14: `ojos` = solo lo sabe hacer el modelo que ve y oye (Gemma): no se prueba con el ligero, y si dice que no pudo pero sigue vivo no se cierra ni
    cuenta como fallo (lo demás del video aún lo necesita: volver a cargar 16 GB para corregir el texto costaría más que lo que se pierde)."""
    fd, entrada = tempfile.mkstemp(prefix=f'cinecaptions_{nombre}_', suffix='.json')
    os.close(fd)
    salida = entrada[:-5] + '.out.json'
    motivo = ''
    try:
        Path(entrada).write_text(json.dumps(datos, ensure_ascii=False), encoding='utf-8')
        modelo = 'gemma4' if ojos else _PREFERIDO['m'] or motor_voz.modelo_texto()
        for k, m in enumerate([modelo] + ([] if ojos else _respaldos(modelo))):
            with _LOCK:
                s = _SRV['s']
                if ojos and s is not None and s.vivo() and s.modelo != 'gemma4':
                    s.cerrar()                             # (la ligera, precargada: no ve; la que ve corrige el texto igual o mejor)
                    s = None
                if s is not None and s.vivo() and not _dentro(s) and _rango(s.modelo) < _rango(m):
                    s.cerrar()                             # (v6.14: como en analizar)
                if s is None or not s.vivo():
                    if estado:
                        estado(cargando if not k else 'La IA de texto falló; pruebo con la de respaldo…')
                    s = _SRV['s'] = _Servidor(m)
                try:
                    ok, motivo = s.pedir(entrada, salida, lambda tipo, t: estado(t) if (estado and tipo == 'ESTADO') else None, timeout=timeout)
                except Exception as e:
                    ok, motivo = False, f'{type(e).__name__}: {e}'
                if not ok:
                    if ojos and s.vivo():
                        return None, str(motivo)[:200]
                    s.cerrar()
                    _SRV['s'] = None
            if ok:
                if k:
                    _PREFERIDO['m'] = m
                _USADO['m'] = _firma(modelo, s)
                _FALLOS['n'], _FALLOS['avisado'] = 0, False
                return json.loads(Path(salida).read_text(encoding='utf-8')), ''
        _FALLOS['n'] += 1
    except Exception as e:
        motivo = f'{type(e).__name__}: {e}'
    finally:
        for f in (entrada, salida):
            try:
                os.unlink(f)
            except OSError:
                pass
    return None, str(motivo)[:200]


_PRESTADA = [False]                # la IA que ve está cargada en el sitio que luego querrá Resolve (devolver)


def _cargada():
    s = _SRV['s']
    return s.modelo if s is not None and s.vivo() and _dentro(s) else None          # (v6.14: aparcada en la RAM no cuenta: para subir tiene que caber)


def ve():
    """v6.14: ¿puede contestar ahora la IA que VE y OYE (Gemma 4 E4B)? Sí si ya está cargada o si cabe. A GO, que abre Resolve, se le reservan 7 GB y con ellos
    no cabría nunca en una tarjeta de 16: para mirar (medio minuto, mientras Resolve aún no coloca nada) se usa también esa reserva y luego se devuelve."""
    if not activa() or _PREFERIDO['m'] not in (None, 'gemma4') or 'gemma4' not in motor_voz.modelos_texto_descargados():
        return False
    if _cargada() == 'gemma4':
        return True
    if not motor_voz.vram_total_gb():
        return False
    if motor_voz.modelo_texto() == 'gemma4':
        return cabe_ahora()
    necesita = next(n for c, _r, _m, n, _u in motor_voz.MODELOS_TEXTO if c == 'gemma4')
    libre = (motor_voz.vram_libre_gb() or 0.0) + (4.0 if _cargada() else 0.0)
    _PRESTADA[0] = not motor_voz.ES_MAC and libre >= necesita
    return _PRESTADA[0]


def devolver(minimo_gb=3.0):
    """Suelta la IA que ve si estaba de prestado y a Resolve le queda poco sitio (con sitio de sobra se queda: corrige el texto y elige los motions)."""
    if _PRESTADA[0]:
        _PRESTADA[0] = False
        motor_voz._LIBRE['t'] = 0.0
        if (motor_voz.vram_libre_gb() or 0.0) < minimo_gb:
            liberar()


def preguntar(modo, datos, huella, campo, cargando='', estado=None, timeout=300, ojos=False, idioma='es', decir=''):
    """v6.14: un pedido a la IA en uno de sus modos nuevos (mirar, escuchar, repaso, director), con caché por huella como los demás: la respuesta entera
    (un dict que trae `campo`) o None si no hay IA, no ve (`ojos`) o falla. `huella` = lo que hace distinta a esta pregunta (textos, la firma de las
    imágenes…); `datos`, lo que se le manda (o una función que lo prepara: con la respuesta ya guardada no hace falta). Llama a nvidia-smi: nunca desde el hilo de la interfaz."""
    if _FALLOS['n'] >= FALLOS_SEGUIDOS_MAX or not disponible():
        return None
    modelo = _PREFERIDO['m'] or motor_voz.modelo_texto()

    def archivo(m):
        return _carpeta_cache() / (f'{modo}_' + _clave_cache([str(x) for x in huella], idioma, modo, m) + '.json')
    if ojos:
        modelo = 'gemma4'                                  # (lo que ya miró otro día vale aunque hoy no quepa)
    try:
        import archivos_seguros
        guardado = archivos_seguros.leer_json(archivo(modelo), None)
        if isinstance(guardado, dict) and campo in guardado:
            return guardado
    except Exception:
        pass
    if not (ve() if ojos else _cargada() or cabe_ahora()):
        return None
    r = _reg()
    respuesta, motivo = _consulta(dict(datos() if callable(datos) else datos, modo=modo, idioma=idioma), modo, cargando, estado, timeout, ojos=ojos)
    if respuesta is None:
        if r:
            r.aviso(f'La IA no pudo {decir or modo}: {motivo}; sigo con lo que se puede medir.', 'IA de texto')
        return None
    if campo not in respuesta:                             # (contestó un modelo sin ojos)
        return None
    _guardar_modo(archivo(_otro_modelo(modelo) or modelo), respuesta)
    if r and decir:
        r.info(f"IA local: terminó de {decir} en {respuesta.get('segundos')} s ({respuesta.get('modelo')}).", 'IA de texto')
    return respuesta


def escenas(bloques, idioma='es', estado=None):
    """v5.4.51, el director de escenas del Tema 5: la IA local lee las frases de los captions (una cadena por bloque) y propone qué ilustrar
    [{'b': índice del bloque, 'tipo', 'datos', 'anclas'}] (motor_texto, modo 'escenas'). [] si no hay IA o falla (el Tema 5 sigue con sus reglas).
    Con caché por huella, como analizar()."""
    if not bloques or not disponible() or _FALLOS['n'] >= FALLOS_SEGUIDOS_MAX:
        return []
    textos = [str(b) for b in bloques]
    modelo = _PREFERIDO['m'] or motor_voz.modelo_texto()
    clave = _clave_cache(textos, idioma, 'escenas', modelo)
    archivo = _carpeta_cache() / ('escenas_' + clave + '.json')
    try:
        import archivos_seguros
        datos = archivos_seguros.leer_json(archivo, None)
        if isinstance(datos, dict) and isinstance(datos.get('escenas'), list):
            return datos['escenas']
    except Exception:
        pass
    datos, motivo = _consulta({'modo': 'escenas', 'idioma': idioma, 'bloques': textos}, 'escenas', 'Cargando la IA de texto para dirigir las escenas…', estado)
    r = _reg()
    if datos is None:
        if r:
            r.aviso(f'El director de escenas (IA) falló: {motivo}; sigo con las reglas.', 'IA de texto')
        return []
    if _otro_modelo(modelo):                               # v6.12: contestó el ligero: con SU clave (si no, ese video no volvía al grande)
        archivo = _carpeta_cache() / ('escenas_' + _clave_cache(textos, idioma, 'escenas', _otro_modelo(modelo)) + '.json')
    _guardar_modo(archivo, {'escenas': datos.get('escenas') or [], 'segundos': datos.get('segundos')})
    if r:
        r.info(f"Director de escenas (IA): {len(datos.get('escenas') or [])} propuestas en {datos.get('segundos')} s.", 'IA de texto')
    return datos.get('escenas') or []


CATEGORIAS = ('boda', 'xv', 'fotografia', 'inmobiliaria', 'restaurante', 'cocina', 'negocios', 'finanzas', 'marketing', 'fitness', 'salud', 'belleza',
              'moda', 'viajes', 'tecnologia', 'educacion', 'motivacion', 'humor', 'familia', 'deporte', 'musica', 'otro')
TONOS = ('elegante', 'energico', 'divertido', 'calmado', 'serio', 'inspirador', 'tecnico')


def revisar(items, idioma='es', estado=None):
    """v5.5.8, el VIGILANTE de la Edición PRO (vigilante_pro.revisar_ia): items [{'i', 'dicho', 'muestra'}] → [(i, motivo)] de los gráficos cuyo
    texto no encaja con lo que se dice (motor_texto, modo 'revisar'). [] si no hay IA o falla: el vigilante sigue con sus reglas.
    v6.13: con caché por huella, como los otros modos: al repetir GO sobre el mismo video era lo único que aún cargaba el modelo entero."""
    if not items or not disponible() or _FALLOS['n'] >= FALLOS_SEGUIDOS_MAX:
        return []
    textos = [json.dumps(it, ensure_ascii=False, sort_keys=True) for it in items]
    modelo = _PREFERIDO['m'] or motor_voz.modelo_texto()

    def archivo(m):
        return _carpeta_cache() / ('revisar_' + _clave_cache(textos, idioma, 'revisar', m) + '.json')
    try:
        import archivos_seguros
        guardado = archivos_seguros.leer_json(archivo(modelo), None)
        if isinstance(guardado, dict) and isinstance(guardado.get('malos'), list):
            return [(int(i), str(m)) for i, m in guardado['malos']]
    except Exception:
        pass
    datos, motivo = _consulta({'modo': 'revisar', 'idioma': idioma, 'items': items}, 'revisar', 'Cargando la IA de texto para revisar los gráficos…', estado, 300)
    r = _reg()
    if datos is None:
        if r:
            r.aviso(f'La IA no pudo revisar los gráficos: {motivo}; el vigilante sigue con sus reglas.', 'IA de texto')
        return []
    malos = [(int(x['i']), str(x.get('motivo') or '')) for x in datos.get('malos') or [] if isinstance(x, dict) and 'i' in x]
    _guardar_modo(archivo(_otro_modelo(modelo) or modelo), {'malos': malos, 'segundos': datos.get('segundos')})
    if r:
        r.info(f"Vigilante (IA): revisó {len(items)} gráficos en {datos.get('segundos')} s; {len(malos)} no encajan con lo que se dice.", 'IA de texto')
    return malos


def perfil(palabras_texto, idioma='es', estado=None):
    """v5.5.2: de qué va el video, para la edición: {'categoria', 'subtema', 'tono', 'iconos', 'publico'} (motor_texto, modo 'perfil'), o {} si no hay IA.
    Con caché por huella del texto. La categoría y el tono son de CATEGORIAS / TONOS; los iconos, de los animados que existen."""
    texto = ' '.join(str(w) for w in palabras_texto or []).strip()
    if len(texto.split()) < 8 or not disponible() or _FALLOS['n'] >= FALLOS_SEGUIDOS_MAX:
        return {}
    import edicion_pro_kit7 as K7
    iconos = K7.iconos_disponibles()
    modelo = _PREFERIDO['m'] or motor_voz.modelo_texto()
    clave = _clave_cache([texto[:6000]], idioma, 'perfil2', modelo)     # v5.5.8: + 'fotos'
    archivo = _carpeta_cache() / ('perfil_' + clave + '.json')
    try:
        import archivos_seguros
        datos = archivos_seguros.leer_json(archivo, None)
        if isinstance(datos, dict) and isinstance(datos.get('perfil'), dict):
            return datos['perfil']
    except Exception:
        pass
    datos, motivo = _consulta({'modo': 'perfil', 'idioma': idioma, 'texto': texto[:6000], 'categorias': list(CATEGORIAS), 'tonos': list(TONOS),
                               'iconos': iconos}, 'perfil', 'Cargando la IA de texto para entender el video…', estado, 300)
    r = _reg()
    if datos is None:
        if r:
            r.aviso(f'La IA no pudo entender de qué va el video: {motivo}; sigo sin su perfil.', 'IA de texto')
        return {}
    p = datos.get('perfil') or {}
    if _otro_modelo(modelo):                               # v6.12: contestó el ligero: con SU clave (si no, ese video no volvía al grande)
        archivo = _carpeta_cache() / ('perfil_' + _clave_cache([texto[:6000]], idioma, 'perfil2', _otro_modelo(modelo)) + '.json')
    _guardar_modo(archivo, {'perfil': p, 'segundos': datos.get('segundos')})
    if r and p:
        r.info(f"La IA entiende el video: {p.get('categoria') or '—'} · {p.get('subtema') or '—'} · tono {p.get('tono') or '—'} "
               f"({datos.get('segundos')} s).", 'IA de texto')
    return p


def motions(bloques, idioma='es', estado=None, genero='general', contexto='', solo=None, denso=False, extra=None):
    """v5.5.2, el director de motions del kit de la skill: la IA local lee las frases y elige del MENÚ (edicion_pro_kit7.MOTIONS) qué motion poner,
    dónde y con qué textos e iconos → [{'b', 'motion', 'datos', 'ancla'}] (motor_texto, modo 'motions'). [] si no hay IA o falla (siguen las reglas).
    edicion_pro_kit7.desde_ia lo valida. Con caché por huella (frases + menú), como escenas().
    v5.5.8: `denso` = un motion en CADA frase («Motions completo»: un video de solo motions); `extra` = más entradas para su menú."""
    if not bloques or not disponible() or _FALLOS['n'] >= FALLOS_SEGUIDOS_MAX:
        return []
    import edicion_pro_kit7 as K7
    textos = [str(b) for b in bloques]
    menu = K7.menu_para_ia(genero, solo)                                # el kit + las escenas + las plantillas de este tipo de video (v5.5.3: `solo` = esas familias)
    if extra:
        menu.update({str(k): list(v) for k, v in extra.items()})
    if not menu:
        return []                                                        # v6.13: sin nada que elegir (solo la «Píldora», p. ej.) el modelo corría entero para nada
    iconos = K7.iconos_disponibles()
    modelo = _PREFERIDO['m'] or motor_voz.modelo_texto()
    clave = _clave_cache(textos + [json.dumps(menu, ensure_ascii=False, sort_keys=True), str(contexto or '')], idioma, 'motions_denso' if denso else 'motions', modelo)
    archivo = _carpeta_cache() / ('motions_' + clave + '.json')
    try:
        import archivos_seguros
        datos = archivos_seguros.leer_json(archivo, None)
        if isinstance(datos, dict) and isinstance(datos.get('motions'), list):
            return datos['motions']
    except Exception:
        pass
    datos, motivo = _consulta({'modo': 'motions', 'idioma': idioma, 'bloques': textos, 'menu': menu, 'iconos': iconos, 'contexto': str(contexto or ''),
                               'denso': bool(denso)}, 'motions', 'Cargando la IA de texto para elegir los motions…', estado)
    r = _reg()
    if datos is None:
        if r:
            r.aviso(f'El director de motions (IA) falló: {motivo}; sigo con las reglas.', 'IA de texto')
        return []
    if _otro_modelo(modelo):                               # v6.12: contestó el ligero: con SU clave (si no, ese video no volvía al grande)
        archivo = _carpeta_cache() / ('motions_' + _clave_cache(textos + [json.dumps(menu, ensure_ascii=False, sort_keys=True), str(contexto or '')], idioma,
                                                               'motions_denso' if denso else 'motions', _otro_modelo(modelo)) + '.json')
    _guardar_modo(archivo, {'motions': datos.get('motions') or [], 'segundos': datos.get('segundos')})
    if r:
        r.info(f"Director de motions (IA): {len(datos.get('motions') or [])} propuestas en {datos.get('segundos')} s.", 'IA de texto')
    return datos.get('motions') or []


def filtrar_correcciones(palabras, correcciones, idioma='es'):
    """v5.5.17: solo las correcciones de la IA que ARREGLAN algo. Medido con PRUEBA ESPAÑOL (banco_voz.py): la IA de texto subía el WER de
    3,3 % a 4,9 % cambiando palabras BIEN escritas («Quetzaltenango» → «Quetzalánago», «otros» → «otras», «disfrutaremos» → «disfrutamos»,
    «envíácelo» → «envíalo», «del» → «de»). Reglas:
      · solo tildes o mayúsculas: sí, salvo que la nueva no exista («como» → «cómo», «despues» → «después»);
      · una palabra que el diccionario CONOCE no se cambia por otra (eso es reescribir, no corregir);
      · un nombre propio a mitad de frase no se toca, salvo para ponerlo como en el vocabulario del usuario;
      · una dudosa sí, por una palabra que existe, que SUENA casi igual y no pierde sílabas («bentas» → «ventas», «ablando» → «hablando»)."""
    if not correcciones:
        return {}
    import difflib
    import re
    try:
        import ortografia
        import vocabulario
        vocab = {vocabulario.plano(t): t for t in vocabulario.terminos()}
        clave = vocabulario.clave_fonetica if str(idioma or '')[:2] == 'es' else vocabulario.plano
    except Exception:
        return dict(correcciones)

    def conocida(t):
        t = ortografia.limpiar(t)
        if not t:
            return False
        try:
            return 0 not in ortografia.revisar([{'word': t}], idioma)
        except Exception:
            return True

    buenas = {}
    for i, nueva in correcciones.items():
        if not (0 <= int(i) < len(palabras)):
            continue
        vieja = str(palabras[i].get('word', ''))
        v, n = ortografia.limpiar(vieja), ortografia.limpiar(str(nueva))
        if not n or v == n:
            continue
        en_vocab = vocabulario.plano(n) in vocab
        if vocabulario.plano(v) == vocabulario.plano(n):                       # solo tildes / mayúsculas
            if en_vocab or conocida(n):
                buenas[i] = nueva
            continue
        antes = str(palabras[i - 1].get('word', '')).strip() if i else ''
        propio = v[:1].isupper() and bool(antes) and not re.search(r'[.!?…]$', antes)
        if propio and not en_vocab:
            continue
        if conocida(v) and not en_vocab and clave(v) != clave(n):
            continue                                                          # (entre dos que existen, solo homófonos: «ablando» → «hablando»)
        if not (en_vocab or conocida(n)):
            continue
        kv, kn = clave(v), clave(n)
        if len(kn) < len(kv) - 1 or difflib.SequenceMatcher(None, kv, kn).ratio() < 0.75:
            continue
        buenas[i] = nueva
    return buenas


def aplicar_correcciones(palabras, correcciones):
    """Copia de las palabras con las correcciones puestas (mismos tiempos)."""
    nuevas = [dict(p) for p in palabras]
    for i, texto in (correcciones or {}).items():
        if 0 <= i < len(nuevas) and texto.strip():
            nuevas[i]['word'] = texto.strip()
    return nuevas


# ---------------------------------------------------------------------------
# v5.2: signos y emojis
# ---------------------------------------------------------------------------
def marcar_fin_de_frase(palabras):
    """Deja w['fin_frase'] en cada palabra ANTES de quitar los signos (los
    cortes de bloque la respetan: sin puntos no se pierden las frases)."""
    import dynamic_subtitles as dyn
    total = len(palabras)
    for i, w in enumerate(palabras):
        if 'fin_frase' in w:
            continue
        siguiente = palabras[i + 1] if i + 1 < total else None
        w['fin_frase'] = bool(siguiente is not None and dyn.hay_corte_de_frase(w, siguiente))
    return palabras


def sin_signos(palabras, signos=SIGNOS):
    """Quita los signos del principio y del final de cada palabra (y las
    comillas de dentro). Una palabra que quedaria vacia se deja como estaba.
    Devuelve cuantas cambiaron."""
    marcar_fin_de_frase(palabras)
    cambios = 0
    for w in palabras:
        for clave in ('word', 'orig'):
            if clave not in w:
                continue
            original = str(w[clave])
            if clave == 'word':                            # v6.13: que era pregunta o exclamación se recuerda: el reparto por emoción (emociones) lo necesita
                if any(c in original for c in '¿?？؟'):
                    w['signo'] = '?'
                elif any(c in original for c in '¡!！'):
                    w['signo'] = '!'
            limpia = original.strip().strip(signos)
            for c in '"“”«»':
                limpia = limpia.replace(c, '')
            if limpia and limpia != original:
                w[clave] = limpia
                if clave == 'word':
                    cambios += 1
    return cambios


def _por_glifo():
    """{glifo sin VS16: id} del catalogo (solo emojis con imagen posible)."""
    try:
        import emojis
        return {str(e.get('glifo') or '').replace(VS16, ''): e['id'] for e in emojis.catalogo() if e.get('glifo')}
    except Exception:
        return {}


_DEMOSTRATIVOS = {'este', 'esta', 'esto', 'estos', 'estas', 'ese', 'esa', 'eso', 'esos', 'esas', 'aquel', 'aquella',
                  'aquello', 'mi', 'mis', 'tu', 'tus', 'su', 'sus', 'yo', 'el', 'ella', 'ellos', 'nos', 'les',
                  'this', 'that', 'these', 'those', 'it', 'my', 'your', 'his', 'her', 'its', 'our', 'their',
                  'isso', 'esse', 'essa', 'isto', 'meu', 'seu', 'sua', 'ce', 'cette', 'ces', 'mon', 'ton', 'son'}


def _sin_carga(texto):
    limpio = str(texto or '').strip(SIGNOS)
    if len(limpio) < 3 or limpio.lower() in _DEMOSTRATIVOS:
        return True
    try:
        import dynamic_subtitles as dyn
        return dyn.es_conector(limpio)
    except Exception:
        return False


def emojis_de_ia(palabras, propuestos, idioma='es', roles=None):
    """{indice: id_del_catalogo} a partir de los glifos que propuso la IA: solo los que existen en el catalogo, nunca dos palabras seguidas,
    nunca el mismo emoji a menos de 8 palabras, y nunca encima de uno puesto a mano (w['emoji'] sin w['emoji_ia']).
    v5.5.7 (el usuario vio 💰 en «100 % gratuita», 💼 en «historias», 💬 en «premios»): el diccionario curado (emojis_conceptos) MANDA sobre la
    IA; un emoji de la IA solo se acepta si va con SU palabra (el diccionario o las claves del catálogo lo confirman). Antes se MOVÍA a la palabra
    destacada más cercana aunque no tuviera nada que ver; ahora solo si también va con ella. Las palabras destacadas que el diccionario conoce y
    la IA dejó sin emoji reciben el suyo (separadas, como mucho uno cada ~6 palabras)."""
    import emojis_conceptos as EC
    try:
        import emojis
    except Exception:
        emojis = None
    por_glifo = _por_glifo()
    frase, n_frase = [], 0                             # v5.4.25: a qué frase pertenece cada palabra (el emoji de «miedo» caía en «guitarra», la última palabra de la frase ANTERIOR)
    for w in palabras:
        frase.append(n_frase)
        if w.get('fin_frase'):
            n_frase += 1

    def sugeridos(w):
        try:
            return emojis.sugerir(w, idioma, limite=12) if emojis else []
        except Exception:
            return []

    candidatos = []                                    # (indice, id, de_la_ia)
    for i in sorted(propuestos or {}):
        if not 0 <= i < len(palabras):
            continue
        palabra = palabras[i].get('word', '')
        eid = por_glifo.get(str(propuestos[i]).replace(VS16, '').strip())
        curado = EC.concepto(palabra)
        if curado is not None:
            candidatos.append((i, curado, True))       # el diccionario manda (aunque la IA propusiera otro)
            continue
        if eid is not None and not _sin_carga(palabra) and EC.coherente(palabra, eid, sugeridos(palabra)):
            candidatos.append((i, eid, True))
            continue
        if eid is None or roles is None:
            continue
        cerca = [k for k in range(max(0, i - 4), min(len(palabras), i + 5))
                 if roles[k] == 'main' and frase[k] == frase[i] and EC.coherente(palabras[k].get('word', ''), eid, sugeridos(palabras[k].get('word', '')))]
        if cerca:
            candidatos.append((min(cerca, key=lambda k: abs(k - i)), eid, True))
    if roles is not None:
        con = {c[0] for c in candidatos}
        for i, w in enumerate(palabras):
            if roles[i] == 'main' and i not in con:
                curado = EC.concepto(w.get('word', ''))
                if curado is not None:
                    candidatos.append((i, curado, False))
    elegidos = {}
    ultimo_por_id = {}
    for i, eid, de_la_ia in sorted(candidatos):
        w = palabras[i]
        if w.get('emoji') and not w.get('emoji_ia'):
            continue
        if _negada(palabras, i):                           # v6.13: «para nada es amor» no lleva un corazón (la v6.12 lo arregló solo sin IA)
            continue
        if i in elegidos or (i - 1) in elegidos or (i + 1) in elegidos:
            continue
        if eid in ultimo_por_id and i - ultimo_por_id[eid] < 8:
            continue
        if not de_la_ia and any(abs(i - k) < 6 for k in elegidos):
            continue
        if emojis is not None and emojis.por_id(eid) is None:
            continue
        elegidos[i] = eid
        ultimo_por_id[eid] = i
    return elegidos


def poner_emojis(palabras, elegidos):
    """Pone los emojis de la IA (marcados como tales: otra pasada los puede
    cambiar, a los del usuario no los toca). Devuelve cuantos puso."""
    for w in palabras:
        if w.get('emoji_ia'):
            w.pop('emoji', None)
            w.pop('emoji_ia', None)
    n = 0
    for i, eid in elegidos.items():
        if 0 <= i < len(palabras) and not palabras[i].get('emoji'):
            palabras[i]['emoji'] = eid
            palabras[i]['emoji_ia'] = True
            n += 1
    return n


def _roles_por_ia(palabras, pesos, base, densidad, variante, tamanos, peso_conector):
    """v5.2 (pedido: «que la IA que selecciona el texto sea mas inteligente»):
    con la IA, el CENTRO de cada grupo es la palabra que ella eligio en esa
    oracion (la regla de siempre preferia el verbo: «GASTAR» antes que
    «ventas»). El grupo alrededor lo sigue armando dyn.grupo_alrededor, con
    las mismas reglas de diseño. {indice: rol}."""
    import dynamic_subtitles as dyn
    n_ctx, n_main, n_cmp = dyn.normalizar_tamanos(tamanos)
    oraciones = dyn.segmentar_oraciones(palabras)
    roles = {i: 'base' for i in range(len(palabras))}

    def vale(i):
        return not _sin_carga(palabras[i].get('word', ''))

    candidatas = []
    for k, (desde, hasta) in enumerate(oraciones):
        orden = sorted((i for i in range(desde, hasta) if vale(i) and (pesos.get(i, 0) > 0 or base.get(i, 0) > 0)),
                       key=lambda i: (-pesos.get(i, 0.0), -base.get(i, 0.0)))
        if orden:
            candidatas.append((k, orden))
    # primero las oraciones donde la IA vio algo fuerte
    candidatas.sort(key=lambda c: -(pesos.get(c[1][0], 0.0) * 2 + base.get(c[1][0], 0.0)))
    cupo = max(1, int(len(candidatas) * max(0.1, min(1.0, densidad)) + 0.9999)) if candidatas else 0
    hechas = 0
    for k, orden in candidatas:
        if hechas >= cupo:
            break
        desde, hasta = oraciones[k]
        opciones = orden[variante % len(orden):] + orden[:variante % len(orden)]
        for centro in opciones:
            grupo = dyn.grupo_alrededor(palabras, centro, desde, hasta, n_ctx, n_main, n_cmp,
                                        peso_conector=peso_conector)
            if len(set(grupo.values())) < 2:
                continue
            mains = [j for j, r in grupo.items() if r == 'main']
            if not mains or roles.get(min(mains) - 1) == 'main' or roles.get(max(mains) + 1) == 'main':
                continue
            roles.update(grupo)
            hechas += 1
            break
    return roles


ARCHIVO_ORTO = Path.home() / 'DaVinciSubtitles' / 'orto_cache.json'
_ORTO = {'datos': None}
TOPE_ORTO = 4000          # trozos guardados (el mas viejo sale primero)


def _orto_cargar():
    if _ORTO['datos'] is None:
        try:
            _ORTO['datos'] = json.loads(ARCHIVO_ORTO.read_text(encoding='utf-8'))
        except Exception:
            _ORTO['datos'] = {}
    return _ORTO['datos']


def _orto_guardar():
    try:
        datos = _ORTO['datos'] or {}
        if len(datos) > TOPE_ORTO:
            for k in list(datos)[:len(datos) - TOPE_ORTO]:
                datos.pop(k, None)
        import archivos_seguros
        archivos_seguros.escribir_json(ARCHIVO_ORTO, datos)
    except Exception:
        pass


def _trozos_para_orto(palabras, minimo=40):
    """[(desde, hasta)] con cortes en pausas o signos, de unas 40 palabras: cada trozo se corrige (y se guarda) por separado."""
    import dynamic_subtitles as dyn
    trozos, ini = [], 0
    for desde, hasta in dyn.segmentar_oraciones(palabras):
        if hasta - ini >= minimo:
            trozos.append((ini, hasta))
            ini = hasta
    if ini < len(palabras):
        trozos.append((ini, len(palabras)))
    return trozos


def correcciones_ortografia(palabras, idioma='es', al_avanzar=None):
    """v5.5: {indice: palabra corregida} de TODO el guion, pero solo se le pregunta a la IA por los trozos que no se habian
    corregido antes (la respuesta de cada trozo se guarda por su texto): reabrir un video o retocar unas palabras ya no
    vuelve a pasar todo por el modelo."""
    import hashlib
    datos = _orto_cargar()
    cambios, nuevos = {}, 0
    trozos = _trozos_para_orto(palabras)
    for k, (desde, hasta) in enumerate(trozos):
        sub = [dict(w) for w in palabras[desde:hasta]]
        clave = hashlib.sha1((idioma + '|6.12|' + ''.join(str(w.get('word', '')) for w in sub)).encode('utf-8')).hexdigest()[:24]
        if clave in datos:
            local = {int(i): t for i, t in datos[clave].items()}
        else:
            r = analizar(sub, idioma, modo='ortografia')
            # v6.12: con el mismo filtro que GO (filtrar_correcciones): el corrector de Creativo aceptaba lo que GO ya descartaba («otros» → «otras»,
            # nombres propios reescritos, «del» → «de»)
            local = {int(i): t for i, t in filtrar_correcciones(sub, r.get('correcciones') or {}, idioma).items()}
            datos[clave] = {str(i): t for i, t in local.items()}
            nuevos += 1
        for i, t in local.items():
            cambios[desde + i] = t
        if al_avanzar:
            try:
                al_avanzar(k + 1, len(trozos))
            except Exception:
                pass
    if nuevos:
        _orto_guardar()
    return cambios


def roles_inteligentes(palabras, idioma='es', pesos=None, tamanos=None, peso_conector=None,
                       densidad=DENSIDAD_UN_CLIC, variante=0):
    """Lista de roles ('context'/'main'/'complement'/None) para todo el guion.
    'variante' (0..3) da otras versiones, como el boton de sugerir de siempre."""
    variante = int(variante) % sugerencias_ia.VARIANTES
    densidad = max(0.1, min(1.0, densidad + sugerencias_ia._AJUSTE_DENSIDAD.get(variante, 0.0)))
    base = sugerencias_ia._scores_heuristico(palabras, idioma)
    try:        # v5.4: «Arriba N · Principal N · Abajo N» es una REGLA: grupos de exactamente esas palabras, con la principal importante
        import dynamic_subtitles as dyn
        n_ctx, n_main, n_cmp = dyn.normalizar_tamanos(tamanos)
        tope = max([v for v in base.values()] + [1e-6])
        importancia = []
        for i, w in enumerate(palabras):
            if _sin_carga(w.get('word', '')):
                importancia.append(-1.0)
            else:
                # v6.13: 1,4 (era 0,9): con menos, la elección de la IA perdía siempre contra «está» o «preparar» si caía cerca del final de la
                # frase. Medido en 7 textos: manda en el 73 % de los grupos (67 %), con los mismos grupos y los mismos tamaños
                importancia.append(0.05 + (1.4 * pesos.get(i, 0.0) if pesos else 0.0) + 0.55 * min(1.0, base.get(i, 0.0) / tope))
        # las variantes (0..3) desplazan un poco el reparto para dar otras versiones igual de validas
        if variante:
            for i in range(len(importancia)):
                if importancia[i] > 0:
                    importancia[i] += 0.12 * (((i * 2654435761 + variante * 40503) >> 7) % 100) / 100.0
        try:
            import ajustes_ui
            por_pausas = bool(ajustes_ui.leer_prefs().get('armar_por_pausas', True))
        except Exception:
            por_pausas = True
        grupos = dyn.grupos_estrictos(palabras, importancia, n_ctx, n_main, n_cmp, por_pausas=por_pausas)
        if any(r == 'main' for r in grupos.values()):
            return [grupos.get(i) for i in range(len(palabras))]
    except Exception as e:
        print('grupos estrictos:', e)
    if pesos:
        try:
            roles = _roles_por_ia(palabras, pesos, base, densidad, variante, tamanos, peso_conector)
            if any(r == 'main' for r in roles.values()):
                return [None if roles.get(i, 'base') == 'base' else roles[i] for i in range(len(palabras))]
        except Exception as e:
            print('roles por IA:', e)
    if pesos:
        scores = {}
        for i in range(len(palabras)):
            h = base.get(i, 0.0)
            ia = pesos.get(i, 0.0)
            # la IA sube lo que importa; el heuristico desempata el resto
            scores[i] = PESO_IA * ia + (1 - PESO_IA) * h if h > 0 else 0.0
    else:
        scores = base
    roles = sugerencias_ia._roles_por_bloque(palabras, scores, densidad, variante, tamanos, peso_conector)
    return [None if roles.get(i, 'base') == 'base' else roles[i] for i in range(len(palabras))]


_NEGACIONES = {'no', 'nunca', 'jamas', 'jamás', 'nada', 'sin', 'tampoco', 'ni', 'not', 'never', 'without', "don't", "isn't", "doesn't", 'não', 'nao', 'sem',
               'pas', 'jamais', 'sans', 'non', 'mai', 'senza', 'nicht', 'kein', 'keine', 'ohne', 'nie'}


def _negada(palabras, i):
    """v6.12: ¿se niega esa palabra en su frase («para nada es gratis», «no es amor»)? Su emoji diría lo contrario de lo que se dice."""
    for j in range(i - 1, max(-1, i - 4), -1):
        w = palabras[j]
        if w.get('fin_frase') or str(w.get('word', '')).rstrip('"»”)').endswith(('.', '!', '?', '…', ',', ';', ':')):
            return False
        if str(w.get('word', '')).strip(SIGNOS).lower() in _NEGACIONES:
            return True
    return False


def _es_del_catalogo(palabra, eid, idioma):
    """v6.12: ¿el emoji se llama como la palabra? En español e inglés, por un trozo ENTERO de su nombre (antes bastaban 4 letras dentro del nombre en
    inglés: «parte» → part_alternation_mark 〽️, «línea» → dotted_line_face, y en francés, italiano o alemán no pasaba ninguno); en cualquier idioma,
    porque la palabra es una de sus claves tal cual."""
    import emojis_conceptos as EC
    nucleo = EC.plegar(palabra)
    try:
        import emojis
        if str(idioma or '')[:2] in ('fr', 'it', 'ca'):
            nucleo = emojis._ELISION.sub('', nucleo)
    except Exception:
        pass
    if len(nucleo) < 3 or nucleo in _POCO_CLARAS:
        return False
    if len(nucleo) > 3 and nucleo in str(eid).split('_'):
        return True
    try:
        claves = emojis.por_id(eid) or {}
        propias = claves.get('claves') or claves.get('keywords') or {}
        if isinstance(propias, dict):
            propias = propias.get(str(idioma or 'es')[:2]) or []
        return any(EC.plegar(c) == nucleo for c in propias)
    except Exception:
        return False


_POCO_CLARAS = {'parte', 'linea', 'medio', 'point', 'punto', 'line', 'part', 'mark', 'button', 'hand', 'face', 'sign', 'banda', 'claro', 'partido', 'large',
                'small', 'medium', 'right', 'left', 'open', 'dans', 'sono', 'with', 'down', 'over', 'back'}


def emojis_sin_ia(palabras, roles, idioma='es', cada=10):
    """Sin la IA: emojis por las claves del catalogo en las principales, con
    la misma densidad viral (uno cada ~10 palabras, nunca seguidos)."""
    propuestos = {}
    try:
        import emojis
    except Exception:
        return {}
    ultimo = -cada
    for i, w in enumerate(palabras):
        if roles[i] != 'main' or i - ultimo < cada:
            continue
        import emojis_conceptos as EC                  # v5.5.7: primero el diccionario curado; el catálogo solo si su sugerencia es la palabra misma
        eid = EC.concepto(w.get('word', ''))
        if eid is None:
            ids = emojis.sugerir(w.get('word', ''), idioma, limite=1)
            if ids and _es_del_catalogo(w.get('word', ''), ids[0], idioma):
                eid = ids[0]
        if eid and emojis.por_id(eid) is not None and not _negada(palabras, i):
            propuestos[i] = eid
            ultimo = i
    return propuestos


def marcar_todo(palabras, idioma='es', progreso=None, estado=None, tamanos=None, peso_conector=None,
                con_emojis=True, quitar_signos=True, con_modelo=True):
    """Lo que hace el un-clic: corregir + elegir + emojis + sin signos.
    Devuelve (palabras_corregidas, roles, resumen) — sin IA instalada, el
    motor de siempre (y los emojis por las claves del catalogo).
    v5.56: con_modelo=False = el modelo solo si su resultado ya está guardado (GO de solo captions con un tema que no usa los roles de la IA)."""
    resumen = {'ia': False, 'cambios': 0, 'modelo': None, 'emojis': 0, 'signos': 0}
    pesos, propuestos = None, None
    palabras = [dict(p) for p in palabras]
    marcar_fin_de_frase(palabras)
    if disponible() and (con_modelo or en_cache(palabras, idioma)):
        try:
            r = analizar(palabras, idioma, progreso=progreso, estado=estado)
            buenas = filtrar_correcciones(palabras, r['correcciones'], idioma)      # v5.5.17: nada de «corregir» lo que estaba bien
            palabras = aplicar_correcciones(palabras, buenas)
            pesos = r['pesos']
            propuestos = r.get('emojis') or {}
            resumen.update(ia=True, cambios=len(buenas), descartadas=len(r['correcciones']) - len(buenas), modelo=r.get('modelo'))
        except Exception as e:
            resumen['error'] = str(e)[:200]
            r = _reg()
            if r:
                r.aviso(f'La IA de texto no pudo: {str(e)[:200]}. Sigo con el motor de reglas (sin corrección por IA).', 'IA de texto')
    try:        # v5.5.7: como «Asistencia» en Creativo: lo que la IA dejó y suena igual que otra palabra; sin IA, el diccionario (antes GO no corregía nada)
        import ortografia
        extra = ortografia.corregir_fonetico(palabras, idioma)
        if extra:
            palabras = aplicar_correcciones(palabras, extra)
            resumen['cambios'] = int(resumen.get('cambios') or 0) + len(extra)
    except Exception:
        pass
    # los roles se eligen CON la puntuacion (las reglas de siempre miran los
    # finales de frase); despues se quitan los signos: los indices no cambian
    roles = roles_inteligentes(palabras, idioma, pesos, tamanos, peso_conector)
    if quitar_signos:
        resumen['signos'] = sin_signos(palabras)
    if con_emojis:
        if propuestos is not None:
            elegidos = emojis_de_ia(palabras, propuestos, idioma, roles)
        else:
            elegidos = emojis_sin_ia(palabras, roles, idioma)
        resumen['emojis'] = poner_emojis(palabras, elegidos)
    resumen['grupos'] = sum(1 for r in roles if r == 'main')
    # v6.02: la importancia de cada palabra (mismos índices: corregir no los cambia) para la Edición PRO. Sin esto la PRO volvía a correr el
    # modelo con las palabras YA corregidas (otra huella en la caché): 3 min 10 s en un GO real, con Resolve abriéndose a la vez en la GPU
    resumen['pesos'] = dict(pesos) if pesos else None
    resumen['n_palabras'] = len(palabras)
    return palabras, roles, resumen
