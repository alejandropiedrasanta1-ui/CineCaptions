# CineCaptions · By Cinema Productions
# 1_codigo/pieles/__init__.py — v6.14: la piel (las piezas de la interfaz) de cada apariencia. Ver base.py.
from functools import lru_cache


@lru_cache(maxsize=None)
def piel(clave=None):
    """La Piel de esa apariencia (o de la que está en uso). Las clásicas devuelven None: siguen dibujándose como siempre."""
    import apariencias
    a = apariencias.TODAS[clave] if clave else apariencias.actual()
    if a.clasica:
        return None
    from pieles.base import Piel, sin_migajas, una_superficie
    from pieles.vida import con_vida
    try:
        return sin_migajas(con_vida(una_superficie(_la_de(a))))
    except ImportError:                                    # (aún sin dibujar: la de base, teñida)
        return sin_migajas(con_vida(una_superficie(Piel(a))))


def _la_de(a):
    c = a.clave
    # (imports escritos, para que PyInstaller los vea)
    if c == 'plano':
        from pieles.plano import PielPlano as P
    elif c == 'agujero':
        from pieles.agujero import PielAgujero as P
    elif c == 'metal':
        from pieles.metal import PielMetal as P
    elif c == 'enjambre':
        from pieles.enjambre import PielEnjambre as P
    elif c == 'autopista':
        from pieles.autopista import PielAutopista as P
    elif c == 'cristal':
        from pieles.cristal import PielCristal as P
    elif c == 'astrolabio_vivo':
        from pieles.astrolabio import PielAstrolabio as P
    elif c == 'garganta':
        from pieles.garganta import PielGarganta as P
    elif c == 'helice':
        from pieles.helice import PielHelice as P
    elif c == 'fabrica':
        from pieles.fabrica import PielFabrica as P
    else:
        from pieles.base import Piel as P
    return P(a)
