# CineCaptions · By Cinema Productions
# 1_codigo/pack_compartir_ui.py — v6.13: los botones «Duplicar», «Exportar» e «Importar un estilo» de Proyecto › Estilos (el trabajo: pack_compartir.py).
"""
Las tres funciones reciben la PlantillasWindow del script principal. Escriben fuera del hilo de la interfaz y avisan como «Crea tu estilo»: en el
Registro y en la línea de estado, sin globos.
"""
from pathlib import Path

import pack_compartir
import qt_kit as ui
import registro
from i18n import tr

ORIGEN = 'estilos'


def _decir(ventana, texto, error=False):
    (registro.aviso if error else registro.info)(texto, ORIGEN)
    try:
        ventana.app.status_var.set(texto)
    except Exception:
        pass


def _mostrar(ventana, nombre):
    """El slider con el estilo nuevo en el centro (sin elegirlo)."""
    try:
        ventana._recargar(ventana.seleccion.get())
        ventana.carrusel.ir_a_valor(nombre)
    except Exception:
        registro.excepcion(origen='Estilos · slider')


def _en_hilo(ventana, trabajo, bien, mal):
    def fin(resultado, error):
        if not ui.vivo(ventana):
            return
        if error:
            _decir(ventana, mal(error), error=True)
        else:
            bien(resultado)
    ui.correr_en_hilo(ventana, trabajo, fin)


def duplicar(ventana, nombre):
    """Un estilo de «Crea tu estilo» abre esa página ya rellena (para cambiarle algo antes de guardarlo); uno importado se copia tal cual."""
    try:
        datos = pack_compartir.datos_para_copiar(nombre)
    except ValueError as e:
        _decir(ventana, str(e), error=True)
        return
    if datos:
        ventana._crear_estilo(datos)
        return

    def bien(nuevo):
        _mostrar(ventana, nuevo)
        _decir(ventana, tr('Estilo «{n}» duplicado como «{m}».', n=nombre, m=nuevo))
    _en_hilo(ventana, lambda: pack_compartir.duplicar(nombre), bien, lambda e: tr('No pude duplicar «{n}»: {e}', n=nombre, e=e))


def exportar(ventana, nombre):
    import plantillas
    ruta = ui.filedialog.asksaveasfilename(parent=ventana.window(), title=tr('Exportar el estilo'), initialdir=str(Path.home() / 'Desktop'),
                                           initialfile=plantillas.nombre_seguro(nombre) + pack_compartir.EXTENSION,
                                           filetypes=[(tr('Estilo de CineCaptions'), '*' + pack_compartir.EXTENSION)])
    if not ruta:
        return
    _en_hilo(ventana, lambda: pack_compartir.exportar(nombre, ruta),
             lambda destino: _decir(ventana, tr('Estilo «{n}» exportado en {ruta}.', n=nombre, ruta=destino)),
             lambda e: tr('No pude exportar «{n}»: {e}', n=nombre, e=e))


def importar(ventana, ruta=None):
    ruta = ruta or ui.filedialog.askopenfilename(parent=ventana.window(), title=tr('Importar un estilo'),
                                                 filetypes=[(tr('Estilo de CineCaptions'), '*' + pack_compartir.EXTENSION)])
    if not ruta:
        return

    def bien(resultado):
        nombre, avisos = resultado
        _mostrar(ventana, nombre)
        _decir(ventana, tr('Estilo «{n}» importado. Está en el slider: tócalo para usarlo.', n=nombre))
        for a in avisos:
            registro.aviso(f'{nombre}: {a}', ORIGEN)
    _en_hilo(ventana, lambda: pack_compartir.importar(ruta), bien, lambda e: tr('No pude importar el estilo: {e}', e=e))
