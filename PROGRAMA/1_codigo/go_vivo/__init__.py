# CineCaptions · By Cinema Productions
# 1_codigo/go_vivo/__init__.py — v6.14: las diez animaciones grandes del GO (Ajustes › Apariencia). Las dibuja motor.py; las enseña go_vivo_ui.py.
ORDEN = ('plano', 'agujero', 'metal', 'enjambre', 'autopista', 'cristal', 'astrolabio', 'garganta', 'helice', 'fabrica')


def modulo(clave):
    """El módulo de esa animación (con imports escritos para que PyInstaller los meta en el .exe)."""
    if clave == 'plano':
        from go_vivo import plano as m
    elif clave == 'agujero':
        from go_vivo import agujero as m
    elif clave == 'metal':
        from go_vivo import metal as m
    elif clave == 'enjambre':
        from go_vivo import enjambre as m
    elif clave == 'autopista':
        from go_vivo import autopista as m
    elif clave == 'cristal':
        from go_vivo import cristal as m
    elif clave == 'astrolabio':
        from go_vivo import astrolabio as m
    elif clave == 'garganta':
        from go_vivo import garganta as m
    elif clave == 'helice':
        from go_vivo import helice as m
    elif clave == 'fabrica':
        from go_vivo import fabrica as m
    else:
        raise KeyError(clave)
    return m


SUPLENTE = {'clash.ttf': 'poppins-semibold.ttf'}      # Clash Display va en el programa pero su licencia no deja tenerla en un repositorio público: quien lo
#                                                       descarga de ahí no la trae (3_compilar/preparar_letras.py la baja) y todo sale en Poppins


def recurso(nombre):
    """Una letra, máscara o malla de 2_recursos/go_vivo. Una letra que no está, su suplente."""
    from sfx_rules import base_recursos
    ruta = base_recursos() / 'go_vivo' / nombre
    if nombre in SUPLENTE and not ruta.is_file():
        ruta = ruta.with_name(SUPLENTE[nombre])
    return ruta


def hay(nombre):
    """¿Está esa letra de verdad (y no su suplente)?"""
    return recurso(nombre).name == nombre
