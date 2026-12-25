# CineCaptions · By Cinema Productions
# 1_codigo/propuestas.py — v6.14: «Todo por ti» entrega TRES ediciones terminadas y el usuario se queda con la que más le guste.
"""
Pedido del dueño: «siempre entregas 3 propuestas, ya uno escoge, pero ya dejas 3». Quien las decide es todo_por_ti.proponer (un solo análisis para las tres);
quien graba, propuestas_obra.py en un proceso aparte, sin DaVinci ni Premiere. Aquí: la sesión, la cola, lo guardado y lo que necesita la pantalla.

PARA LA PANTALLA (nada de esto espera ni toca Qt: se puede llamar desde la interfaz)
    s = lanzar(video, palabras, duracion, idioma)      analiza, graba las muestras y luego los tres videos. Devuelve la Sesion al momento
    s = abierta(video) | ultima()                      la que ya hay de ese video (también de otro día: con sus muestras y sus videos)
    s.estado()   {'video', 'nombre', 'fase', 'texto', 'progreso', 'elegida', 'tanda', 'carpeta', 'en_pausa', 'propuestas': [{
                     'letra', 'nombre', 'numero', 'estilo', 'frase', 'motivos': [(clave, frase)], 'montaje', 'rumbo',
                     'muestra': {'estado', 'progreso', 'texto', 'portada', 'clip', 'error'},        portada y clip: rutas, en cuanto existen
                     'video':   {'estado', 'progreso', 'texto', 'ruta', 'carpeta', 'faltan', 'error'}}]}
                 fase: 'analizando' → 'muestras' → 'grabando' → 'listas' | 'cancelada' | 'error'
                 estado de una muestra o un video: 'espera' | 'grabando' | 'lista' | 'fallo' | 'cancelada' | 'editor' (la está poniendo GO, o la puso en Resolve con el timeline abierto: no hay archivo que
                 grabar) | 'no' (no se pide)
    s.al_cambiar = f        se llama (desde un HILO) con cada cambio: la pantalla lo pasa a su cola y lee estado()
    s.elegir('B')           esa va primero en la cola y es la que usa el GO; las otras quedan guardadas. Se puede cambiar de idea cuando se quiera
    s.otras()               otras tres distintas, sin volver a analizar (los videos ya grabados de la tanda de antes no se borran)
    s.pausar() · s.seguir() · s.cancelar()      cancelar deja lo que ya esté terminado
    s.citar('Vídeo de Ana López, CC BY')        a quién hay que citar al publicar ('' = a nadie). Cuando sea: vale también para lo ya entregado. Está en estado()['credito'],
                                                y se recuerda para ese video aunque se analice otra vez
    cuantas() · poner_cuantas(1 | 3)            la opción para equipos flojos: una sola. De fábrica, tres

CON GO (todo_por_ti.en_go → para_go): con las palabras recién oídas se deciden las tres; si hay pantalla (`PANTALLA`, una función que recibe la Sesion y devuelve True
si va a preguntar) GO espera a que se elija; sin ella sigue con la A. El GO hace la elegida con su camino de siempre (Resolve, Premiere o MP4) y la cola calla mientras
tanto; al acabar (al_acabar_go) la elegida pasa la primera por el mismo taller que las otras, para que en su carpeta estén las mismas piezas: con el MP4 de GO solo se sacan
sus capas (guardar_obra); si GO la puso en Resolve o Premiere, se graba entera. Un GO cancelado deja la cola en pausa: seguir() la despierta.

UNA grabación a la vez, con prioridad baja; las muestras, de dos en dos si el equipo puede. Todo lo que se sabe está en disco (~/DaVinciSubtitles/propuestas/
<firma>/tanda.json): si el programa se cierra a mitad, al_abrir() sigue por el video que tocaba, con lo ya animado en la caché (solo se repite grabar el MP4).
Las entregas, en Vídeos/CineCaptions PRO/<video>/Propuesta A - <nombre>/ (ordenar_entrega.py): nunca se borran ni se pisan.
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

CASA = Path.home() / 'DaVinciSubtitles' / 'propuestas'
VIDEOS = None                            # la carpeta de Vídeos (None = la del sistema); las pruebas la cambian
PREF = 'go_todo_cuantas'
PREF_CAPAS = 'go_todo_capas'             # False = solo el video, sin las capas ni el proyecto para retocar (ahorra disco y tiempo)
GUARDADAS = 6                            # tandas con sus muestras; de las más viejas se borra el trabajo, nunca los videos entregados
RAM_PARA_TRES_GB = 11.0                  # con 8 GB, una sola propuesta (salvo que pida tres)
SITIO_MB = 3000                          # RAM libre para empezar un video entero; si no la hay, la cola espera
SIN_SITIO_MB = 600                       # y si, grabando, baja de aquí varias veces seguidas, se corta y vuelve a la cola
ESPERA_SITIO_S = 20.0
_EQUIPO = {'ram': None}
LARGO_S = 5.8                            # lo que dura una muestra
PANTALLA = None
_CERROJO = threading.RLock()
_SESIONES = {}
_COLA = {'hilo': None, 'cedida': False, 'tarea': None}         # 'tarea': el _Encargo en marcha. Todo se lee y se cambia con _CERROJO puesto
VACIO = {'estado': 'espera', 'progreso': 0.0, 'texto': '', 'error': ''}


def _ram_gb():
    """La memoria del equipo (0 = no se sabe). Se mira una vez."""
    if _EQUIPO['ram'] is None:
        try:
            import telemetria_errores
            _EQUIPO['ram'] = float(telemetria_errores._ram_mb()[0] or 0) / 1024.0
        except Exception:
            _EQUIPO['ram'] = 0.0
    return _EQUIPO['ram']


def cuantas():
    """Lo que eligió el usuario; si no eligió, tres, y una sola en un equipo con poca memoria (cada video entero abre un navegador y varios videos a la vez)."""
    try:
        import ajustes_ui
        suyo = int(ajustes_ui.leer_prefs().get(PREF) or 0)
    except Exception:
        suyo = 0
    return suyo if suyo in (1, 3) else 1 if 0 < _ram_gb() < RAM_PARA_TRES_GB else 3


def _hay_sitio(ram_mb=SITIO_MB, comprometible_mb=SITIO_MB + 1000):
    """¿Cabe grabar sin ahogar el equipo? En Windows cuenta también la memoria comprometible: se acaba antes que la RAM, y entonces falla cualquier programa."""
    try:
        import vigilancia
        libre = vigilancia.memoria_libre_mb()
        if libre is not None and libre < ram_mb:
            return False
        if sys.platform == 'win32':
            import ctypes
            e = (ctypes.c_ulonglong * 8)()
            ctypes.cast(e, ctypes.POINTER(ctypes.c_ulong))[0] = 64
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(e) and e[4] / 1048576 < comprometible_mb:
                return False
    except Exception:
        pass
    return True


def poner_cuantas(n):
    import ajustes_ui
    ajustes_ui.guardar_prefs({PREF: 1 if int(n) == 1 else 3})


def _pref(clave, defecto):
    try:
        import ajustes_ui
        return ajustes_ui.leer_prefs().get(clave, defecto)
    except Exception:
        return defecto


def _registrar(que):
    try:
        import registro
        registro.excepcion(origen=f'Propuestas · {que}')
    except Exception:
        pass


def _contar(texto):
    try:
        import registro
        registro.info(texto, 'Todo por ti')
    except Exception:
        pass


def _carpeta(ruta):
    """La carpeta, creada. En Windows una recién borrada sigue «ahí» un momento si algún proceso aún la tenía abierta: se insiste."""
    for k in range(20):
        try:
            Path(ruta).mkdir(parents=True, exist_ok=True)
            return ruta
        except OSError:
            if k == 19:
                raise
            time.sleep(0.05)


def _vaciar_carpeta(ruta):
    """Fuera lo de dentro (lo que aún tenga abierto un taller que se cierra se queda: no estorba)."""
    for x in Path(ruta).glob('*') if Path(ruta).is_dir() else ():
        if x.is_dir():
            shutil.rmtree(x, ignore_errors=True)
        else:
            try:
                x.unlink()
            except OSError:
                pass


def _base():
    return None if VIDEOS is None else str(Path(VIDEOS) / 'CineCaptions PRO')


# ------------------------------------------------------------------------------------------------------------------------------ el mejor momento
def tramo(palabras, duracion, d, mirada=None, largo=LARGO_S):
    """(t0, t1) de la muestra: donde hay más motions que enseñar, empezando con una frase; donde no los lleva (algo triste), la frase con más peso. El mismo para las
    tres: así se comparan de verdad."""
    ps = [p for p in palabras or [] if str(p.get('word') or '').strip()]
    fin = min(float(duracion or 0) or 1e9, (float(ps[-1]['end']) + 0.8) if ps else largo)
    if fin <= largo + 0.5 or not ps:
        return 0.0, round(max(1.5, min(fin, largo + 0.5)), 3)
    golpes = []
    try:
        import motions_tema
        import todo_por_ti as TT
        golpes = [(float(p['golpe']), 1.0, float(p['fin'])) for p in motions_tema.planear(ps, d.get('idioma') or 'es', None, mirada, fin, 'espectaculo', d['tema'], TT.direccion(dict(d, mirada=mirada or {})), []) or []]
    except Exception:
        _registrar('buscar el mejor momento')
    golpes += [(float(t), 0.5, float(t) + 0.6) for t in (mirada or {}).get('destacar') or []]
    mejor, nota = 0.0, -1.0
    for i, p in enumerate(ps):
        a = max(0.0, float(p['start']) - 0.12)
        if a + largo > fin + 0.2:
            break
        aire = float(p['start']) - (float(ps[i - 1]['end']) if i else 0.0)
        empieza = i == 0 or str(ps[i - 1]['word']).rstrip()[-1:] in '.?!…:,'
        n = sum(peso * (1.0 if z <= a + largo + 0.4 else 0.6) for t, peso, z in golpes if a + 0.4 <= t <= a + largo - 1.3) + (0.45 if empieza else 0.0) + min(0.3, aire)
        if n > nota + 1e-6:
            mejor, nota = a, n
    return round(mejor, 3), round(min(fin, mejor + largo), 3)


# ------------------------------------------------------------------------------------------------------------------------------ la sesión
class Sesion:
    """Las propuestas de un video. Se crea con lanzar(), para_go() o abierta()."""

    def __init__(self, datos, casa):
        self.datos, self.casa = datos, Path(casa)
        self.al_cambiar = None
        self._eligio = threading.Event()
        self._go_espera = False
        self._obreros = []
        self._pluma, self._guardando, self._por_guardar = threading.Lock(), False, False

    # ---- lo que lee la pantalla
    def estado(self):
        with _CERROJO:
            t = self.datos
            hechas = [p['video'] for p in t['propuestas'] if p['video']['estado'] not in ('no',)]
            avance = [1.0 if v['estado'] in ('lista', 'editor') else v['progreso'] for v in hechas] if t['fase'] in ('grabando', 'listas') else [p['muestra']['progreso'] for p in t['propuestas']]
            return copy.deepcopy({'video': t['video'], 'nombre': t['nombre'], 'fase': t['fase'], 'texto': t.get('texto', ''), 'elegida': t.get('elegida') or '', 'tanda': t.get('vuelta', 0) + 1, 'credito': t.get('credito') or '',
                                  'carpeta': t.get('carpeta') or '', 'en_pausa': self._pausa().exists() or bool(t.get('parada')), 'progreso': round(sum(avance) / len(avance), 3) if avance else 0.0,
                                  'propuestas': [{**{k: p.get(k) for k in ('letra', 'nombre', 'numero', 'estilo', 'montaje', 'rumbo', 'muestra', 'video')}, 'frase': _frase(p),
                                                  'motivos': [tuple(m) for m in p.get('motivos') or []]} for p in t['propuestas']]})

    def decision(self, letra=None):
        """La decisión completa de esa letra (o de la elegida, o la A), con su mirada: lo que espera todo_por_ti.aplicar."""
        with _CERROJO:
            p = self._de(letra or self.datos.get('elegida') or self.datos['propuestas'][0]['letra'])
            d = {k: copy.deepcopy(v) for k, v in p.items() if k not in ('muestra', 'video')}
            return dict(d, mirada=self.datos.get('mirada') or {})

    # ---- lo que pide el usuario
    def elegir(self, letra):
        """Vale para el GO que espera y pone su video el primero. La que se estaba grabando sigue si ya va por más de la mitad."""
        with _CERROJO:
            p = self._de(letra)
            self.datos.update(elegida=p['letra'], usada=False)                # (el próximo GO de este video usa esta, sin volver a pensar)
            self._guardar()
            en = _COLA['tarea']
            if self._go_espera:                                               # (GO la va a hacer él: la cola calla YA, sin darle tiempo a cogerla)
                ceder()
            elif en is not None and en.s is self and en.p is not p and p['video']['estado'] == 'espera' and en.p['video']['progreso'] < 0.6:
                en.cortar()                                                   # (lo animado queda en la caché: cuando le toque, sigue desde ahí)
        self._eligio.set()
        self._avisar()
        _despertar()
        return self.decision(letra)

    def otras(self):
        """Tres nuevas con otros estilos, con el análisis que ya hay."""
        with _CERROJO:
            t = self.datos
            self._parar(borrar=True)
            t['vistas'] = list(dict.fromkeys((t.get('vistas') or []) + [p['numero'] for p in t['propuestas']]))
            if len(t['vistas']) > 6:
                t['vistas'] = [p['numero'] for p in t['propuestas']]
            t.update(vuelta=t.get('vuelta', 0) + 1, elegida='', fase='analizando', texto='Pensando otras tres…', propuestas=[], parada=False)
            self._eligio.clear()
        self._avisar()
        self._empezar()
        return self

    def citar(self, texto):
        texto = ' '.join(str(texto or '').split())[:300]
        with _CERROJO:
            if texto == (self.datos.get('credito') or ''):
                return
            self.datos['credito'] = texto                                     # (el taller la lee de la tanda al ENTREGAR: vale aunque ya se esté grabando)
            self._guardar()
            hechas = [dict(p) for p in self.datos['propuestas'] if p['video']['estado'] == 'lista' and p['video'].get('carpeta')]
        self._avisar()
        if texto and hechas:
            threading.Thread(target=self._citar_en, args=(hechas, texto), daemon=True, name='citar').start()

    def _citar_en(self, hechas, texto):
        """La cita, en los LEEME de lo que ya se entregó."""
        import archivos_seguros
        import ordenar_entrega
        for p in hechas:
            try:
                ficha = archivos_seguros.leer_json(Path(p['video']['carpeta']) / 'capas.json', None)
                ordenar_entrega.entregar(self.datos['nombre'], p['video']['ruta'], letra=p['letra'], corto=p['nombre'], base=_base(), ficha=ficha, credito=texto)
            except Exception:
                _registrar('poner la cita en lo ya entregado')

    def pausar(self):
        _carpeta(self.casa)
        self._pausa().write_text('1', encoding='utf-8')
        self._avisar()

    def seguir(self):
        self._pausa().unlink(missing_ok=True)
        with _CERROJO:
            self.datos['parada'] = False
            if self.datos['fase'] == 'cancelada':
                for p in self.datos['propuestas']:
                    for x in (p['muestra'], p['video']):
                        if x['estado'] in ('cancelada', 'fallo'):
                            x.update(VACIO)
                self.datos['fase'] = 'muestras' if any(p['muestra']['estado'] == 'espera' for p in self.datos['propuestas']) else 'grabando'
            self._guardar()
        self._avisar()
        self._empezar() if any(p['muestra']['estado'] == 'espera' for p in self.datos['propuestas']) else _despertar()

    def cancelar(self):
        """Corta lo que se esté grabando y no graba más. Lo terminado se queda."""
        with _CERROJO:
            self._parar()
            for p in self.datos['propuestas']:
                for x in (p['muestra'], p['video']):
                    if x['estado'] in ('espera', 'grabando'):
                        x.update(VACIO, estado='cancelada')
            self.datos.update(fase='cancelada', texto='')
            self._guardar()
        self._pausa().unlink(missing_ok=True)
        self._eligio.set()
        self._avisar()

    # ---- por dentro
    def _de(self, letra):
        return next(p for p in self.datos['propuestas'] if p['letra'] == letra)

    def _pausa(self):
        return self.casa / 'pausa'

    def _guardar(self):
        """Al disco en otro hilo (los cambios seguidos, de una vez): lo llaman la pantalla y quien tiene el cerrojo, y ninguno de los dos puede esperar al disco."""
        with _CERROJO:
            self._por_guardar = True
            if not self._guardando:
                self._guardando = True
                threading.Thread(target=self._escribir, name='guardar-propuestas').start()       # (no es «daemon»: al cerrar el programa, acaba de escribir)

    def _escribir(self):
        while True:
            with _CERROJO:
                if not self._por_guardar:
                    self._guardando = False
                    return
            self._guardar_ya()

    def _guardar_ya(self):
        """Escrito antes de volver: el taller lee esa tanda. Fuera del hilo de la pantalla y sin el cerrojo."""
        import archivos_seguros
        with self._pluma:
            with _CERROJO:
                self._por_guardar = False
                foto = copy.deepcopy(self.datos)
            try:
                _carpeta(self.casa)
                archivos_seguros.escribir_json(self.casa / 'tanda.json', foto)
            except OSError:
                _registrar('guardar las propuestas')

    def _avisar(self):
        f = self.al_cambiar
        if f is not None:
            try:
                f()
            except Exception:
                _registrar('avisar a la pantalla')

    def _parar(self, borrar=False):
        for o in self._obreros:
            _matar_aparte(o)
        self._obreros = []
        if _COLA['tarea'] is not None and _COLA['tarea'].s is self:
            _quitar_turno(_COLA['tarea'].p['video'])                          # (diga lo que diga al morir, su estado ya lo pone quien la para)
            _COLA['tarea'].cortar()
        self.datos['_corre'] = self.datos.get('_corre', 0) + 1                # (los hilos de la tanda de antes ven que ya no es la suya)
        if borrar:
            for f in self.casa.glob('muestra_*.mp4'):
                f.unlink(missing_ok=True)
            for f in self.casa.glob('portada_*.jpg'):
                f.unlink(missing_ok=True)

    def _dejar_muestras(self):
        with _CERROJO:
            self.datos['_corre'] = self.datos.get('_corre', 0) + 1
            for o in self._obreros:
                _matar_aparte(o)
            self._obreros = []
            for p in self.datos['propuestas']:
                if p['muestra']['estado'] == 'grabando':
                    p['muestra'].update(estado='espera', progreso=0.0, texto='')
        self._avisar()

    def _empezar(self):
        with _CERROJO:
            corre = self.datos['_corre'] = self.datos.get('_corre', 0) + 1
        threading.Thread(target=self._trabajar, args=(corre,), daemon=True, name='propuestas').start()

    def _sigue(self, corre):
        return self.datos.get('_corre') == corre and self.datos['fase'] != 'cancelada'

    def _contratar(self):
        """Los talleres de las muestras, ya mientras se analiza: tardan unos segundos en cargarse."""
        if not self._obreros:
            self._obreros = [_Obrero(self.casa / f'taller_{k}') for k in range(_a_la_vez(self.datos['cuantas']))]

    def _trabajar(self, corre):
        try:
            if not self.datos['propuestas']:
                self._contratar()
                self._analizar(corre)
            if self._sigue(corre):
                try:
                    self._muestras(corre)
                except Exception as e:                                        # (sin muestras se elige igual, y los videos enteros se graban)
                    _registrar('las muestras')
                    with _CERROJO:
                        for p in self.datos['propuestas'] if self._sigue(corre) else ():
                            if p['muestra']['estado'] in ('espera', 'grabando'):
                                p['muestra'].update(estado='fallo', error=f'{e}'[:200])
            if self._sigue(corre):
                with _CERROJO:
                    self.datos.update(fase='grabando', texto='')
                    self._guardar()
                self._avisar()
                _despertar()
        except Exception as e:
            _registrar('preparar las propuestas')
            with _CERROJO:
                if self._sigue(corre):
                    self.datos.update(fase='error', texto=f'{e}'[:200])
            self._eligio.set()
            self._avisar()

    def _analizar(self, corre):
        import todo_por_ti as TT
        t = self.datos

        def decir(x):
            t['texto'] = str(x)
            self._avisar()
        ds = TT.proponer(t['video'], t['palabras'], t['duracion'] or None, t['idioma'], decir, t['cuantas'], t.get('con_ia', True), t.get('mirada'), t.get('destino'), t.get('vistas') or (), t.get('vuelta', 0))
        with _CERROJO:
            if self._sigue(corre):
                self._poner(ds)

    def _poner(self, ds):
        """Las decisiones recién tomadas: cada una con su muestra y su video por hacer."""
        import mirada as MI
        import ordenar_entrega
        t = self.datos
        t['mirada'] = ds[0].get('mirada') or {}
        if not t.get('duracion'):
            import todo_por_ti as TT
            t['duracion'] = TT._medidas(t['video'])[2] or float((t['palabras'] or [{'end': 0}])[-1]['end'])
        t['tramo'] = list(tramo(t['palabras'], t['duracion'], dict(ds[0], idioma=t['idioma']), t['mirada']))
        se_ve, entero = bool(MI._fuentes(t['video'])), MI._con_imagen(t['video'])       # (el audio del timeline abierto: muestras sí; el video entero lo monta GO en Resolve)
        t['carpeta'] = str(ordenar_entrega.raiz(_base()) / ordenar_entrega.nombre_limpio(t['nombre']))
        if entero:                                                            # v6.15: en los videos de la carpeta las pausas no se quitan (solo en Resolve): no se promete
            for d in ds:
                _no_prometer(d, ('ritmo',))
        t['propuestas'] = [dict({k: v for k, v in d.items() if k != 'mirada'}, muestra=dict(VACIO, estado='espera' if se_ve else 'no', portada='', clip=''),
                                video=dict(VACIO, estado='espera' if entero else 'no', graba=entero, ruta='', carpeta='', faltan=[])) for d in ds]
        t.update(fase='muestras', texto='')
        self._guardar()
        self._avisar()

    def _muestras(self, corre):
        """De dos en dos si el equipo puede, la A por delante (se ve antes)."""
        import propuestas_obra as OBRA
        t = self.datos
        faltan = [p['letra'] for p in t['propuestas'] if p['muestra']['estado'] == 'espera']
        if not faltan:
            return
        self._guardar_ya()
        proxy = self.casa / f"corte_{t.get('vuelta', 0)}.mp4"
        if not proxy.is_file():
            OBRA.recortar(t['video'], *t['tramo'], proxy)
        self._contratar()
        turno = threading.Lock()

        def turnos(obrero):
            while self._sigue(corre):
                with turno:
                    if not faltan:
                        return
                    letra = faltan.pop(0)
                self._una_muestra(letra, proxy, corre, obrero)
        obreros = list(self._obreros)
        hilos = [threading.Thread(target=turnos, args=(o,), daemon=True, name=f'muestra-{k}') for k, o in enumerate(obreros)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        for o in obreros:
            o.despedir()
        self._obreros = []

    def _una_muestra(self, letra, proxy, corre, obrero):
        with _CERROJO:
            if not self._sigue(corre):
                return
            m = self._de(letra)['muestra']
            m.update(estado='grabando', progreso=0.0)
        self._avisar()
        r = obrero.hacer({'modo': 'muestra', 'tanda': str(self.casa / 'tanda.json'), 'letra': letra, 'proxy': str(proxy), 'tramo': self.datos['tramo'], 'salida': str(self.casa / f'muestra_{letra}.mp4'),
                          'portada': str(self.casa / f'portada_{letra}.jpg')}, lambda x: self._avance(m, x))
        with _CERROJO:
            if not self._sigue(corre):
                return
            if r.get('ok'):
                m.update(estado='lista', progreso=1.0, texto='', portada=r.get('portada') or '', clip=r.get('clip') or '', segundos=r.get('segundos'))
            else:
                m.update(estado='cancelada' if r.get('cancelado') else 'fallo', error=r.get('error') or '')
            self._guardar()
        self._avisar()

    def _avance(self, x, dicho):
        if 'p' in dicho:
            x.update(progreso=dicho['p'], texto=dicho.get('t') or x['texto'])
        x.update({k: dicho[k] for k in ('portada', 'ruta') if dicho.get(k)})
        self._avisar()

    # ---- con GO
    def esperar(self, app=None):
        """(hilo de GO) Hasta que el usuario elija o cancele. Devuelve la letra ('' si se canceló)."""
        vig = getattr(app, '_vig_nombre', None)
        with _CERROJO:
            self._go_espera = True
            if self._eligio.is_set():                                         # (eligió antes de que GO se pusiera a esperar)
                ceder()
        try:
            if vig:
                import vigilancia
                vigilancia.pausar(vig)                                        # (espera al usuario: no es un atasco)
            while not self._eligio.wait(0.25):
                if app is not None:
                    app._punto_control_go()
        except BaseException:                                                 # (GO cancelado mientras miraba: no se graba nada más hasta que lo pida)
            with _CERROJO:
                self.datos['parada'] = True
                self._parar()
                for p in self.datos['propuestas']:
                    for x in (p['muestra'], p['video']):
                        if x['estado'] == 'grabando':
                            x.update(VACIO)
                self._guardar()
            raise
        finally:
            self._go_espera = False
            if vig:
                vigilancia.reanudar(vig)
        return '' if self.datos['fase'] == 'cancelada' else self.datos.get('elegida') or self.datos['propuestas'][0]['letra']


def _frase(p):
    return next((f for c, f in p.get('motivos') or [] if str(c).startswith('rumbo_')), None) or next((f for _c, f in p.get('motivos') or []), '')


def _a_la_vez(n):
    try:
        import vigilancia
        libre = float(vigilancia.memoria_libre_mb() or 0)
    except Exception:
        libre = 0.0
    return max(1, min(n, 2 if (os.cpu_count() or 4) >= 8 and libre >= 5000 else 1))


# ------------------------------------------------------------------------------------------------------------------------------ abrir y retomar
def _credito_de(vieja, casa):
    """La cita que ya se escribió para ese video: no se pregunta dos veces."""
    try:
        import archivos_seguros
        return str((vieja.datos if vieja is not None else archivos_seguros.leer_json(Path(casa) / 'tanda.json', {}) or {}).get('credito') or '')
    except Exception:
        return ''


def _nueva(video, palabras, duracion, idioma, destino=None, con_ia=True, mirada=None):
    import mirada as MI
    firma = MI._firma(video) or 'audio'
    s = Sesion({'v': 1, 'video': str(video), 'nombre': Path(video).stem, 'firma': firma, 'palabras': [{k: p[k] for k in ('word', 'start', 'end') if k in p} for p in palabras or []],
                'duracion': float(duracion or 0.0), 'idioma': idioma or 'es', 'destino': destino, 'con_ia': con_ia, 'mirada': mirada, 'cuantas': cuantas(), 'cuando': time.time(), 'fase': 'analizando',
                'texto': '', 'elegida': '', 'vuelta': 0, 'vistas': [], 'propuestas': [], 'carpeta': '', 'parada': False, 'oidas': _oidas(palabras)}, CASA / firma)
    vieja = _SESIONES.get(firma)
    s.datos['credito'] = _credito_de(vieja, s.casa)
    if vieja is not None:
        with _CERROJO:
            vieja._parar(borrar=True)
    else:
        _vaciar_carpeta(s.casa)
    s._pausa().unlink(missing_ok=True)
    _SESIONES[firma] = s
    _limpiar()
    return s


def lanzar(video, palabras, duracion=None, idioma='es', al_cambiar=None, destino='mp4', con_ia=True):
    """Todo en segundo plano: el análisis, las muestras y, al acabar, los videos enteros en su carpeta."""
    s = _nueva(video, palabras, duracion, idioma, destino, con_ia)
    s.al_cambiar = al_cambiar
    s._empezar()
    return s


def _leer(casa):
    import archivos_seguros
    d = archivos_seguros.leer_json(Path(casa) / 'tanda.json', None)
    if not isinstance(d, dict) or not d.get('propuestas') or not Path(d.get('video') or '').is_file():
        return None
    s = _SESIONES.get(d['firma'])
    if s is None:
        for p in d['propuestas']:
            for x in (p['muestra'], p['video']):
                if x['estado'] == 'grabando':                                 # (el programa se cerró a mitad)
                    x.update(estado='espera', progreso=0.0, texto='')
        s = _SESIONES[d['firma']] = Sesion(d, casa)
    return s


def abierta(video):
    """Las propuestas guardadas de ese video, o None."""
    try:
        import mirada as MI
        firma = MI._firma(video)
        return _SESIONES.get(firma) or _leer(CASA / firma) if firma else None
    except Exception:
        _registrar('abrir las propuestas guardadas')
        return None


def _casas():
    return sorted((c for c in CASA.glob('*') if (c / 'tanda.json').is_file()), key=lambda c: -(c / 'tanda.json').stat().st_mtime) if CASA.is_dir() else []


def ultima():
    return next((s for s in map(_leer, _casas()) if s is not None), None)


def _limpiar():
    """Fuera el trabajo de las tandas más viejas (muestras y clips pequeños). Los videos entregados están en Vídeos: no se tocan."""
    for c in _casas()[GUARDADAS:]:
        s = _SESIONES.get(c.name)
        if s is None or s.datos['fase'] in ('listas', 'cancelada', 'error'):
            _SESIONES.pop(c.name, None)
            shutil.rmtree(c, ignore_errors=True)


def al_abrir():
    """El programa acaba de abrirse: si quedaron videos por grabar, sigue por donde iba (en un hilo; no espera)."""
    def mirar():
        try:
            n = 0
            for c in _casas()[:GUARDADAS]:
                s = _leer(c)
                if s is not None and s.datos['fase'] in ('grabando', 'muestras') and not s.datos.get('parada'):
                    n += sum(p['video']['estado'] == 'espera' for p in s.datos['propuestas'])
                    s.datos['fase'] = 'grabando'
            if n:
                _contar(f'Quedaban {n} videos de tus propuestas por grabar: sigo por donde iba, en segundo plano.')
                _despertar()
        except Exception:
            _registrar('retomar lo que quedó a medias')
    threading.Thread(target=mirar, daemon=True, name='propuestas-abrir').start()


# ------------------------------------------------------------------------------------------------------------------------------ la cola: un video a la vez
class _Encargo:
    """Un video entero que se está grabando. Es el DUEÑO de su estado mientras `p['video']['turno']` sea el suyo: si entretanto GO se lo queda, se cancela o cambia la tanda, lo que
    diga al acabar ya no cuenta."""
    cuantos = 0

    def __init__(self, s, p):
        _Encargo.cuantos += 1
        self.s, self.p, self.turno, self.obrero, self.cortado = s, p, _Encargo.cuantos, None, False
        p['video'].update(VACIO, estado='grabando', turno=self.turno, intentos=p['video'].get('intentos', 0))

    def mio(self):
        return self.p['video'].get('turno') == self.turno and any(self.p is x for x in self.s.datos['propuestas'])

    def cortar(self):
        self.cortado = True
        if self.obrero is not None:
            _matar_aparte(self.obrero)


def _matar_aparte(obrero):
    """Cortar un proceso y todo lo que lanzó puede tardar: nunca en el hilo de la pantalla ni con el cerrojo puesto."""
    threading.Thread(target=obrero.matar, daemon=True, name='parar-taller').start()


def _quitar_turno(v):
    """Ese video ya no es de la cola (lo hace GO, o nadie)."""
    v['turno'] = 0


def _siguiente():
    """(con el cerrojo) (sesión, propuesta) del próximo video entero: del video más reciente, primero la elegida y luego A, B, C. None si no toca nada."""
    if _COLA['cedida']:
        return None
    for s in sorted(_SESIONES.values(), key=lambda s: -s.datos['cuando']):
        t = s.datos
        if t['fase'] != 'grabando' or t.get('parada'):
            continue
        orden = sorted(t['propuestas'], key=lambda p: (p['letra'] != t.get('elegida'), p['letra']))
        p = next((p for p in orden if p['video']['estado'] == 'espera'), None)
        if p is not None:
            return s, p
        if not any(p['video']['estado'] == 'grabando' for p in orden):        # (la de GO aún se está guardando: todavía no están las tres)
            t['fase'] = 'listas'
            s._guardar()
            s._avisar()
    return None


def _despertar():
    with _CERROJO:
        if _COLA['hilo'] is not None and _COLA['hilo'].is_alive():
            return
        _COLA['hilo'] = threading.Thread(target=_vaciar, daemon=True, name='propuestas-cola')
        _COLA['hilo'].start()


def _vaciar():
    while True:
        cabe = _hay_sitio()
        with _CERROJO:
            toca = _siguiente()
            if toca is None:
                _COLA['tarea'] = _COLA['hilo'] = None
                return
            tarea = _COLA['tarea'] = _Encargo(*toca) if cabe else None
            if not cabe:
                toca[1]['video']['texto'] = 'Esperando a que haya memoria libre…'
        if not cabe:
            toca[0]._avisar()
            time.sleep(ESPERA_SITIO_S)
            continue
        r = {'ok': False, 'error': 'no se pudo lanzar la grabación'}
        try:
            r = _grabar(tarea)
        except Exception as e:
            _registrar('grabar un video entero')
            r['error'] = f'{type(e).__name__}: {e}'[:200]
        with _CERROJO:
            _COLA['tarea'] = None
            suyo = tarea.mio()
            if suyo:
                _anotar(tarea, r)
                tarea.s._guardar()
        if suyo:
            tarea.s._avisar()


def _grabar(e):
    s, v = e.s, e.p['video']
    s._guardar_ya()
    s._avisar()
    obrero = _Obrero(s.casa / 'taller_entero', suave=True)
    try:
        with _CERROJO:
            e.obrero = obrero
            if e.cortado:                                                     # (la cortaron mientras se abría el taller)
                _matar_aparte(obrero)
        return obrero.hacer({'modo': 'entera', 'tanda': str(s.casa / 'tanda.json'), 'letra': e.p['letra'], 'base': _base(), 'capas': _pref(PREF_CAPAS, True) is not False, **(v.get('de_go') or {})},
                            lambda x: s._avance(v, x) if e.mio() else None)
    finally:
        obrero.despedir()


def _anotar(e, r):
    """(con el cerrojo, y solo si aún es suyo) Cómo acabó."""
    p, v = e.p, e.p['video']
    _quitar_turno(v)
    if r.get('ok'):
        v.update(estado='lista', progreso=1.0, texto='', ruta=r['ruta'], carpeta=r['carpeta'], faltan=r.get('faltan') or [], segundos=r.get('segundos'), entregada=True)
        de_go = v.pop('de_go', None)
        if de_go:
            Path(de_go['obra']).unlink(missing_ok=True)
        _no_prometer(p, r.get('sin'))
        _contar(f"Propuesta {p['letra']} ({p['nombre']}) lista: {r['ruta']}" + (f". Sin esto: {'; '.join(r['faltan'])}" if r.get('faltan') else ''))
    elif v.get('de_go') and not e.cortado and not r.get('sin_memoria'):       # (las capas del video de GO no salieron: se graba entera, como las otras)
        v.pop('de_go')
        v.update(VACIO, intentos=0)
    elif e.cortado:                                                           # (la cortó elegir() o GO: vuelve a la cola)
        v.update(VACIO)
    elif r.get('sin_memoria') and v.get('cortes', 0) < 5:
        v.update(VACIO, cortes=v.get('cortes', 0) + 1)
        _contar(f"Propuesta {p['letra']}: la paré porque el equipo se quedaba sin memoria. Sigue cuando haya sitio.")
    elif r.get('muerto') and v.get('intentos', 0) < 2:                        # (se cayó sola: dos oportunidades más)
        v.update(VACIO, intentos=v.get('intentos', 0) + 1)
    else:
        v.update(estado='fallo', error=r.get('error') or '')


def _no_prometer(p, claves):
    """(con el cerrojo) Lo que al final no cupo en ese video no se le promete al usuario."""
    if claves:
        p['motivos'] = [m for m in p.get('motivos') or [] if m[0] not in claves]


def _orden(buzon):
    if getattr(sys, 'frozen', False):
        return [sys.executable, '--propuesta', str(buzon)]
    return [sys.executable, '-B', str(Path(__file__).resolve().with_name('propuestas_obra.py')), '--propuesta', str(buzon)]


class _Obrero:
    """Un taller (propuestas_obra) en su proceso, atado al programa. `suave`: con prioridad baja, para que el equipo siga siendo del usuario."""
    cuantos = 0

    def __init__(self, buzon, suave=False):
        import procesos_hijos
        self.suave = suave
        _Obrero.cuantos += 1                                                  # (cada uno, su buzón: el que se está cerrando no escribe en el del nuevo)
        self.buzon, self.n, self.leido = Path(f'{buzon}_{os.getpid()}_{_Obrero.cuantos}'), 0, 0
        for viejo in Path(buzon).parent.glob(f'{Path(buzon).name}_*'):
            shutil.rmtree(viejo, ignore_errors=True)
        _carpeta(self.buzon)
        flags = (0x08000000 | (0x00004000 if suave else 0)) if sys.platform == 'win32' else 0
        self.p = subprocess.Popen(_orden(self.buzon), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=flags,
                                  env=dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONIOENCODING='utf-8', **({'CC_REMOTION_PARALELO': '1'} if suave else {})))      # (en segundo plano, un solo Chrome; y Node y él heredan la prioridad baja)
        if suave and sys.platform != 'win32':
            try:
                os.setpriority(os.PRIO_PROCESS, self.p.pid, 10)
            except OSError:
                pass
        procesos_hijos.atar(self.p)
        procesos_hijos.proteger(self.p.pid)                                   # (cancelar un GO no corta lo que se graba aparte)

    def hacer(self, trabajo, al_decir):
        """Espera a que lo haga (en un hilo) y pasa cada novedad. -> lo de su 'fin'; {'muerto': True} si el proceso ya no está."""
        import archivos_seguros
        self.n += 1
        archivos_seguros.escribir_json(self.buzon / 'orden.json', dict(trabajo, n=self.n))
        mirar, apuros = time.time() + 5.0, 0
        while True:
            if self.suave and time.time() > mirar:
                mirar, apuros = time.time() + 5.0, 0 if _hay_sitio(SIN_SITIO_MB, SIN_SITIO_MB) else apuros + 1
                if apuros >= 3:
                    self.matar()
                    return {'ok': False, 'sin_memoria': True, 'error': 'el equipo se quedaba sin memoria'}
            vivo = self.p.poll() is None
            for dicho in self._novedades():
                if dicho.get('n') != self.n:
                    continue
                if 'fin' in dicho:
                    return dicho['fin']
                al_decir(dicho)
            if not vivo:
                return {'ok': False, 'muerto': True, 'error': f'la grabación se cortó (código {self.p.returncode})'}
            time.sleep(0.15)

    def _novedades(self):
        try:
            with open(self.buzon / 'avisos.jsonl', 'rb') as f:
                f.seek(self.leido)
                datos = f.read()
        except OSError:
            return []
        datos = datos[:datos.rfind(b'\n') + 1]                                # (una línea a medio escribir, a la próxima)
        self.leido += len(datos)
        out = []
        for linea in datos.splitlines():
            try:
                out.append(json.loads(linea.decode('utf-8')))
            except ValueError:
                pass
        return out

    def despedir(self):
        import archivos_seguros
        import procesos_hijos
        try:
            if self.p.poll() is None:
                archivos_seguros.escribir_json(self.buzon / 'orden.json', {'modo': 'adios'})
        except OSError:
            self.matar()
        procesos_hijos.desproteger(self.p.pid)

    def matar(self):
        try:
            import procesos_hijos
            procesos_hijos.desproteger(self.p.pid)
            procesos_hijos.matar(self.p)
        except Exception:
            _registrar('parar una grabación')


# ------------------------------------------------------------------------------------------------------------------------------ con GO
def para_go(app, video, palabras, idioma, decir, destino):
    """(hilo de GO) La decisión para ESTE GO, o None si el usuario solo quiere una (entonces decide todo_por_ti como siempre). Si ese video ya tiene propuestas y una elegida,
    esa, sin volver a pensar."""
    if cuantas() == 1:
        if 0 < _ram_gb() < RAM_PARA_TRES_GB:
            _contar(f'Este equipo tiene {_ram_gb():.0f} GB de memoria: «Todo por ti» hace una sola propuesta, la que mejor le va a tu video.')
        return None
    s = abierta(video)
    if s is not None and not (s.datos['propuestas'] and s.datos.get('oidas') == _oidas(palabras)):
        s = None
    if s is None:                                                             # (el mismo video, dicho lo mismo: las que ya hay, con sus videos hechos)
        import todo_por_ti as TT
        s = _nueva(video, palabras, None, idioma, destino)
        ds = TT.proponer(str(video), palabras, None, idioma, decir, s.datos['cuantas'], destino=destino)
        app._punto_control_go()
        s._poner(ds)
    pregunta = False
    if PANTALLA is not None and (not s.datos.get('elegida') or s.datos.get('usada')):        # (elegida a propósito después del último GO: no se vuelve a preguntar)
        try:
            s._eligio.clear()
            s._go_espera = True                                               # (desde ya: puede elegir nada más abrirse)
            pregunta = bool(PANTALLA(s))
        except Exception:
            _registrar('abrir la pantalla')
        if not pregunta:
            s._go_espera = False
    if pregunta:
        with _CERROJO:
            s.datos['parada'] = False
            if not s._eligio.is_set():
                _COLA['cedida'] = False                                       # (mientras mira: las muestras y, detrás, los videos enteros)
                s._empezar()
        if not s.esperar(app):
            raise SystemExit('GO cancelado.')
        s._dejar_muestras()                                                   # (ya eligió: el equipo, para GO)
    elif not s.datos.get('elegida'):
        s.datos['elegida'] = s.datos['propuestas'][0]['letra']
    with _CERROJO:                                                            # (de una vez: la cola calla y el video elegido pasa a ser de GO)
        ceder()
        d = s.decision()
        s.datos['usada'] = True
        v = s._de(d['letra'])['video']
        _quitar_turno(v)
        v.setdefault('graba', v['estado'] != 'no' and Path(s.datos['video']).suffix.lower() != '.wav')      # (una tanda guardada por la 6.14 no lo trae)
        v.pop('de_go', None)
        v.update(estado='editor' if destino != 'mp4' else 'grabando', texto='')
        s._guardar()
    app._propuestas_go = (s, d['letra'], destino)
    return d


def _oidas(palabras):
    """Para saber si es la misma transcripción (sin mirar la ortografía, que la IA corrige después)."""
    ps = palabras or []
    return [len(ps), round(float(ps[0]['start']), 1), round(float(ps[-1]['end']), 1)] if ps else [0, 0.0, 0.0]


def ceder():
    """GO empieza: la cola calla (lo que se esté grabando se corta; lo animado queda en la caché)."""
    with _CERROJO:
        _COLA['cedida'] = True
        if _COLA['tarea'] is not None:
            _COLA['tarea'].cortar()


def guardar_obra(app, video, cues, estilo, plan, pro, medidas, neon=False, emoji_arriba=True):
    """(hilo que graba el MP4 de GO, con el video ya hecho) Su edición tal como quedó, en la carpeta de la tanda: de ella salen las capas de la elegida, sin grabarla otra
    vez ni que se diferencien de lo que el usuario ya tiene. Sin «Todo por ti», nada. Si no se puede guardar, el taller la graba entera."""
    s, letra, _destino = getattr(app, '_propuestas_go', None) or (None, '', '')
    app._obra_go = None
    if s is None or getattr(app, '_recorte', None):
        return
    try:
        import pickle
        import propuestas_obra as OBRA
        d = s.decision(letra)
        efectos = getattr(app, '_efectos_plan', None)
        if hasattr(app, '_con_efectos_a_mano'):
            efectos = app._con_efectos_a_mano(efectos, str(video))
        datos = pickle.dumps({'cues': cues, 'estilo': estilo, 'plan': plan, 'pro': pro, 'medidas': medidas, 'neon': bool(neon), 'emoji_arriba': emoji_arriba, 'efectos': efectos,
                              'kitneon': getattr(app, '_kitneon', None), 'palabras': getattr(app, '_words_corregidas', None)})
        ruta = _carpeta(s.casa) / f'obra_{letra}.bin'
        ruta.write_bytes(datos)
        app._obra_go = {'obra': str(ruta), 'sin': OBRA.no_cumple({'pro': pro, 'd': d, 'neon': bool(neon)})}
    except Exception:
        _registrar('guardar la edición de GO')


def al_acabar_go(app, ok, cancelado=False, mp4=''):
    """GO terminó (todo_por_ti.terminar). A la cola: primero la elegida, para que su carpeta quede como las otras (video, capas, sonidos y proyecto), y luego las que falten."""
    s, letra, _destino = getattr(app, '_propuestas_go', None) or (None, '', '')
    obra, app._propuestas_go, app._obra_go = getattr(app, '_obra_go', None) or {}, None, None
    if s is None:
        with _CERROJO:
            _COLA['cedida'] = False
        _despertar()
        return
    corregidas = getattr(app, '_words_corregidas', None)
    hecho = str(mp4) if ok and mp4 and Path(mp4).is_file() else ''
    with _CERROJO:
        p = s._de(letra)
        v = p['video']
        if corregidas and not getattr(app, '_recorte', None) and all('start' in w and 'end' in w for w in corregidas):       # (la ortografía que arregló la IA, también en las que se graban ahora)
            s.datos['palabras'] = [{k: w[k] for k in ('word', 'start', 'end') if k in w} for w in corregidas]
        if ok:
            _no_prometer(p, obra.get('sin') or (['detras'] if (getattr(app, '_pro_plan', None) or {}).get('_detras_van') == 0 else []))
        if v.get('entregada') and Path(v.get('ruta') or '').is_file():        # (otro GO de una que ya estaba en su carpeta, entera)
            v.update(VACIO, estado='lista', progreso=1.0)
        elif v.get('graba', True):
            v.update(VACIO, intentos=0, cortes=0)
            if hecho and obra.get('obra'):
                v['de_go'] = {'obra': obra['obra'], 'mp4': hecho}
        elif not ok:
            v.update(VACIO, estado='no')
        s.datos['parada'] = bool(cancelado)
        s.datos['fase'] = 'grabando'
        _COLA['cedida'] = False
        s._guardar()
    s._avisar()
    if not cancelado:
        _despertar()
