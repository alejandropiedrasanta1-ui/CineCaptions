# CineCaptions · By Cinema Productions
# herramientas_dev/grabar_motions_tema.py — graba los 15 «Motions del tema» que más se repiten para que viajen con el programa (motions_tema_grabados.py): en el
# PC del cliente se colocan sin abrir Chrome. Tope: 30 MB entre todos (los demás los guarda cada equipo al dibujarlos la primera vez).
# Solo los estilos cuyos colores no dependen del video (1, 3, 4, 7, 8 y 9); los demás se guardan solos al usarse.
#     python herramientas_dev/grabar_motions_tema.py [estilos=1,3,4,7,8,9] [objetos=viajan|todos|a,b,c] [carpeta]        (se puede cortar: sigue donde iba)
# Se regraba al subir motions_tema_grabados.DIBUJO (cuando cambia un dibujo de remotion/src/tema).
import hashlib
import json
import os
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import motions_tema as MT                                                       # noqa: E402
import motions_tema_grabados as GR                                              # noqa: E402

# los colores de fábrica de cada estilo (los que da motions_tema._piel_de con sus captions)
FABRICA = {1: ('Kinetic', '#C8FF1E', '#FF3FC0', '#FFFFFF', 0.8, 0.0), 3: ('VIRAL', '#FFFFFF', '#BFC4CC', '#FAFAFA', 0.0, 0.045), 4: ('Tema4', '#E0FB58', '#A1B53F', '#FFFFF8', 0.35, 0.0),
           7: ('Tema7', '#E2061F', '#A30416', '#FAFAFA', 0.0, 0.052), 8: ('Tema8', '#FFE2AD', '#B8A37C', '#FFE2AD', 0.2, 0.0), 9: ('Tema9', '#FFFFFF', '#D9DCE3', '#FFFFFF', 0.15, 0.0)}
OBJETOS = 'casa puerta monedas billetes equipo diana paquete corazon cerebro robot plato auto familia avion bombilla'.split()
TOPE_MB = 30
MAS_OBJETOS = '''casa puerta habitacion banera edificio plato sarten hamburguesa pizza brindis cafe cuchillo olla diana cohete paquete equipo embudo trato monedas hucha billetes caja_fuerte megafono
iman calendario resena robot nube escudo cerebro corazon diente estetoscopio pastilla auto llanta anillo ramo regalo crema barra mancuerna corredor avion maleta playa montana camara bombilla
birrete familia perro abrazo planeta arbol herramientas mazo'''.split()


def piel(n):
    pack, c1, c2, tinta, brillo, borde = FABRICA[n]
    return MT.vestir_piel(pack, {'c1': c1, 'c2': c2, 'tinta': tinta, 'brillo': brillo, 'borde': borde, 'letra': '', 'letra2': '', 'mayus': False})


def huella():
    """La de los dibujos, para saber con cuáles se grabó. (Lo que obliga a regrabar es DIBUJO: lo vigila un caso de simular_equipos.)"""
    h = hashlib.sha1()
    for f in sorted((AQUI.parent / 'remotion' / 'src' / 'tema').glob('*.tsx')):
        h.update(f.name.encode() + f.read_bytes().replace(b'\r\n', b'\n'))
    return h.hexdigest()[:16]


def main():
    import edicion_pro_remotion as RM
    RM.opciones_proceso = lambda: {'creationflags': 0x08000000} if sys.platform == 'win32' else {}      # (con prioridad normal: con el PC ocupado, la baja no avanza)
    if os.environ.get('BUNDLE'):
        RM.bundle = lambda: Path(os.environ['BUNDLE'])
    a = sys.argv[1:]
    estilos = [int(x) for x in (a[0] if a else '1,3,4,7,8,9').split(',')]
    objetos = OBJETOS if len(a) < 2 or a[1] == 'viajan' else MAS_OBJETOS if a[1] == 'todos' else a[1].split(',')
    malos = [o for o in objetos if not GR.sirve({'zona': [0, 0, 400, 400], 'forma': 'palabra', 'objeto': o, 'golpes': [0.4], '_dur': 2.5, 'piel': {}})]
    if malos:
        raise SystemExit(f'estos no se pueden grabar (llevan letra o son anchos): {malos}')
    carpeta = Path(a[2]) if len(a) > 2 else GR._del_programa()
    carpeta.mkdir(parents=True, exist_ok=True)
    faltan = [(o, piel(n), carpeta / f'{GR.clave(o, piel(n))}.webm') for n in estilos for o in objetos]
    faltan = [x for x in faltan if not x[2].is_file()]
    print(f'{len(estilos)} estilos × {len(objetos)} objetos: faltan {len(faltan)}', flush=True)
    t0, hechos = time.time(), 0
    for k in range(0, len(faltan), 6):
        tanda = faltan[k:k + 6]
        movs = [carpeta / f'{f.stem}.mov' for _o, _p, f in tanda]
        r = RM.renderizar([{'id': 'MotionTema', 'props': GR.props_canonicas(o, p), 'salida': str(m)} for (o, p, _f), m in zip(tanda, movs)])
        for (_o, _p, f), m in zip(tanda, movs):
            if r.get(str(m)):
                GR.comprimir(m, f)
                hechos += 1
            m.unlink(missing_ok=True)
        print(f'{hechos} de {len(faltan)} · {time.time() - t0:.0f} s', flush=True)
    todos = list(carpeta.glob('*.webm'))
    (carpeta / 'huella.json').write_text(json.dumps({'dibujo': GR.DIBUJO, 'huella': huella()}), encoding='utf-8')
    mb = sum(f.stat().st_size for f in todos) / 1e6
    print(f'{len(todos)} grabados · {mb:.1f} MB' + (f' · SE PASA del tope ({TOPE_MB} MB): quita objetos de OBJETOS' if mb > TOPE_MB else ''), flush=True)


if __name__ == '__main__':
    main()
