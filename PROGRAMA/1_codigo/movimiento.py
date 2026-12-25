# CineCaptions · By Cinema Productions
# 1_codigo/movimiento.py — el mismo movimiento en todo el programa: cuánto dura cada cosa y con qué curva.
"""
movimiento.py  (v6.13)
----------------------
Antes cada ventana elegía sus milisegundos (130, 150, 170, 220, 260, 380, 520, 620…) y su rebote. Ahora, una sola regla:

    ENCIMA 130 ms   el ratón entra o sale de algo
    CAMBIA 180 ms   un interruptor, una pestaña, un desplegable, un número
    ENTRA  240 ms   una página, un panel o un diálogo que aparece (frenando)
    SALE   140 ms   lo mismo al irse: más corto, ya no se mira
    CAE    420 ms   lo que «cae» y encaja (fichas, bloques, palomitas): lo único que rebota

    curva()                 OutCubic: la de todo lo que entra o cambia        curva(cae=True)   OutBack corto: solo para lo que cae
    sale(x) · bota(x) · caida(x) · aplasta(x)                                 las mismas curvas como funciones 0..1 para lo que se pinta a mano
    quieto()                «Reducir animaciones»
"""
import math

ENCIMA, CAMBIA, ENTRA, SALE, CAE = 130, 180, 240, 140, 420
ESCALON = 32                             # entre una tarjeta y la siguiente, cuando entran en fila


def curva(cae=False):
    from PySide6.QtCore import QEasingCurve
    c = QEasingCurve(QEasingCurve.Type.OutBack if cae else QEasingCurve.Type.OutCubic)
    if cae:
        c.setOvershoot(1.3)
    return c


def quieto():
    try:
        import efectos_ui
        return bool(efectos_ui.reducir_animaciones())
    except Exception:
        return False


def lim(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


def sale(x):
    """Entra frenando (OutCubic)."""
    x = 1.0 - lim(x)
    return 1.0 - x * x * x


def suave(x):
    x = lim(x)
    return x * x * (3.0 - 2.0 * x)


def bota(x):
    """Llega, se pasa un poco y vuelve."""
    x = lim(x)
    return 1.0 if x >= 1 else 1.0 - math.exp(-6.5 * x) * math.cos(9.5 * x)


def caida(x):
    """La altura (1 → 0) de algo que cae, toca el suelo en 0,46 y bota dos veces."""
    x = lim(x)
    if x < 0.46:
        return 1.0 - (x / 0.46) ** 2
    for ini, dura, alto in ((0.46, 0.30, 0.17), (0.76, 0.17, 0.045)):
        if x < ini + dura:
            u = (x - ini) / dura
            return alto * 4.0 * u * (1.0 - u)
    return 0.0


def aplasta(x):
    """Cuánto se aplasta (0..1) en cada golpe de `caida`."""
    return max(lim(1.0 - abs(x - c) / 0.07) * f for c, f in ((0.48, 1.0), (0.77, 0.4)))
