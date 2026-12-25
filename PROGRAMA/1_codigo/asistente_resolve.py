# CineCaptions · By Cinema Productions
# 1_codigo/asistente_resolve.py — v6.13 (plan K6): el asistente de conexión con DaVinci Resolve, sin interfaz (la ventana: asistente_resolve_ui.py).
"""
    hechos() -> dict             lo que se sabe AHORA de Resolve (en un hilo: pregunta al MCP y a Windows; no abre ni toca nada)
    pasos(hechos) -> [Paso]      la lista para el usuario, en orden; el primero que falla es el que hay que arreglar (los de después, en espera)
    arreglar(accion) -> (ok, texto)     lo que hace el botón de un paso (en un hilo)

Studio y Free no se conectan igual: Studio contesta a su servidor MCP (o a la API externa, con «External scripting» en «Local»); Free solo por los
scripts de su menú y el Puente. Con la edición sin saber se enseña el camino de Free, que es el que necesita algo del usuario.
"""
import sys
from collections import namedtuple

from i18n import tr

Paso = namedtuple('Paso', 'clave estado titulo ayuda accion boton')           # estado: 'bien' | 'mal' | 'espera'


def hechos():
    d = {'instalado': None, 'abierto': False, 'edicion': 'desconocida', 'proyecto': None, 'timeline': None, 'conectado': False, 'modo': None, 'ocupado': False,
         'api_cerrada': False, 'scripts': None, 'scripts_viejos': False, 'mac_tienda': None, 'version': '', 'fallo': ''}
    try:
        import instalador_scripts as ins
        d['instalado'] = bool(ins.resolve_esta_instalado())
        d['abierto'] = bool(ins.resolve_esta_corriendo())
        d['instalado'] = d['instalado'] or d['abierto']
        if not d['abierto']:
            d['edicion'] = ins.edicion_de_resolve()
            return d
        import resolve_bridge
        import resolve_mcp
        e = resolve_mcp.estado(refrescar=True) if resolve_mcp.ruta_exe() is not None else {}
        d['ocupado'] = bool(e.get('ocupado')) or bool(resolve_bridge.resolve_colgado())
        d['version'] = str(e.get('version') or '')
        if e.get('conectado'):
            d.update(conectado=True, modo='mcp', proyecto=e.get('proyecto') or None, timeline=e.get('timeline') or None)
        elif resolve_bridge.puente_activo():
            d.update(conectado=True, modo='puente')
        elif resolve_bridge.disponible(pasivo=True):
            d.update(conectado=True, modo='studio')
        else:
            d['fallo'] = str(e.get('motivo') or '')
        d['edicion'] = 'studio' if 'Studio' in str(e.get('producto') or '') else ins.edicion_de_resolve(refrescar=True)
        d['api_cerrada'] = not d['conectado'] and bool(resolve_mcp.scripting_desactivado() or resolve_bridge.scripting_desactivado(pasivo=True))
        titulo = ins._titulo_de_resolve()                       # «DaVinci Resolve - <proyecto>»: así se sabe aunque la API no conteste
        if not d['proyecto'] and ' - ' in titulo:
            d['proyecto'] = titulo.split(' - ', 1)[1].strip() or None
        if d['edicion'] != 'studio':
            d['scripts'] = bool(ins.scripts_instalados())
            d['scripts_viejos'] = bool(ins.scripts_desactualizados())
            d['mac_tienda'] = ins.problema_mac_app_store()
    except Exception as e:
        d['fallo'] = d['fallo'] or f'{type(e).__name__}: {e}'
    return d


def pasos(d):
    lista = []
    studio = d.get('edicion') == 'studio' or d.get('modo') in ('mcp', 'studio')

    def paso(clave, bien, titulo, ayuda='', accion=None, boton=''):
        falla = any(p.estado == 'mal' for p in lista)
        estado = 'bien' if bien else ('espera' if falla else 'mal')
        lista.append(Paso(clave, estado, titulo, '' if bien else ayuda, accion if estado == 'mal' else None, boton if estado == 'mal' else ''))
    con = bool(d.get('conectado'))
    paso('instalado', con or d.get('instalado') is not False, tr('DaVinci Resolve está instalado'),
         tr('No lo encuentro en este equipo. Instálalo desde la web de Blackmagic Design (la versión gratuita también sirve) y vuelve aquí.'))
    paso('abierto', con or d.get('abierto'), tr('Está abierto'), tr('Ábrelo y espera a que termine de cargar.'), 'abrir', tr('Abrir Resolve'))
    # con el MCP conectado y sin proyecto, falta el proyecto; por el Puente no se pregunta: solo corre con uno abierto
    paso('proyecto', bool(d.get('proyecto')) or d.get('modo') in ('puente', 'studio'), tr('Tiene un proyecto abierto'),
         tr('En la pantalla de proyectos de Resolve, haz doble clic en uno (o crea uno nuevo).'), 'frente', tr('Ver Resolve'))
    if studio:
        if d.get('ocupado') and not con:
            paso('ordenes', False, tr('Contesta a CineCaptions'),
                 tr('Resolve está ocupado: si está reproduciendo o renderizando, páralo o espera a que acabe. Esta ventana lo vuelve a mirar sola.'), 'frente', tr('Ver Resolve'))
        else:
            paso('ordenes', con, tr('Contesta a CineCaptions'),
                 tr('En Resolve: menú DaVinci Resolve › Preferencias › Sistema › General, pon «Scripting externo con» en «Local», guarda y reinicia Resolve.')
                 if d.get('api_cerrada') or not d.get('fallo') else
                 tr('Resolve no contestó ({m}). Cierra Resolve y vuelve a abrirlo; si sigue igual, reinicia el equipo.', m=str(d['fallo'])[:90]), 'reconectar', tr('Volver a probar'))
        return lista
    if d.get('mac_tienda') and not con:
        paso('scripts', False, tr('Los scripts de CineCaptions están en su menú'), str(d['mac_tienda']))
    else:
        paso('scripts', con or (d.get('scripts') and not d.get('scripts_viejos')), tr('Los scripts de CineCaptions están en su menú'),
             tr('Faltan o son de otra versión: los pongo yo. Después reinicia Resolve si estaba abierto.'), 'scripts', tr('Instalarlos'))
    paso('puente', con, tr('El Puente está en marcha'),
         tr('Lo pongo en marcha yo, o hazlo tú en Resolve: menú Área de trabajo › Scripts › CineCaptions_Puente.'), 'puente', tr('Ponerlo en marcha'))
    return lista


def listo(lista):
    return all(p.estado == 'bien' for p in lista)


def resumen(d, lista):
    """La línea de arriba: qué falta, o con qué proyecto está conectado."""
    if listo(lista):
        if d.get('proyecto'):
            return tr('Todo listo: conectado con el proyecto «{p}».', p=d['proyecto'])
        return tr('Todo listo: ya puedes pulsar GO.')
    return tr('Falta un paso para conectar.')


def arreglar(accion):
    try:
        if accion == 'abrir':
            import instalador_scripts as ins
            import resolve_mcp
            ok, texto = resolve_mcp.abrir_resolve()
            if ok:
                return True, ''
            exe = ins.resolve_ejecutable()                      # (sin MCP —Resolve anterior a la 21.1—: su propio ejecutable)
            if exe:
                import subprocess
                subprocess.Popen(['open', '-a', str(exe)] if sys.platform == 'darwin' else [str(exe)], close_fds=True)
                return True, ''
            return False, str(texto or '')
        if accion == 'frente':
            import resolve_bridge
            resolve_bridge.traer_resolve_al_frente()
            return True, ''
        if accion == 'reconectar':
            import resolve_mcp
            return bool(resolve_mcp.estado(refrescar=True).get('conectado')), ''
        if accion == 'scripts':
            import instalador_scripts as ins
            ins.instalar_scripts_en_resolve(forzar=True)
            return bool(ins.scripts_instalados()), ''
        if accion == 'puente':
            import resolve_bridge
            resolve_bridge._AUTO.update(intentos=0, t=0.0)      # (lo pide el usuario: no cuenta la espera de la vigilancia automática)
            return bool(resolve_bridge.asegurar_conexion().get('conectado')), ''
    except Exception as e:
        return False, f'{type(e).__name__}: {e}'
    return False, ''
