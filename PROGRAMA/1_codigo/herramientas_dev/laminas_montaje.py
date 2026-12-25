# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/laminas_montaje.py — LÁMINAS del montaje por planos: cuadros sueltos de un plan, con su tipo escrito, en un solo JPG. Usa el camino de
# verdad (montaje_obra) pero con el código de remotion/src empaquetado al momento, sin tocar el paquete del programa. Todo a la carpeta que se diga.
"""   $PY 1_codigo/herramientas_dev/laminas_montaje.py --medios <trabajo de montaje_medios> --salida <carpeta> [--estilos 2,3] [--caso forzado:largo | casa-A] [--solo nombre,cifra] [--k .45,.8]
--medios: la carpeta con medios.json, alfa/ y cuadros/ que deja montaje_medios.preparar.  --paquete: uno ya hecho (si no, se empaqueta en <salida>/paquete).
--caso: `forzado:<texto>` (casos_planos.TEXTOS; `forzado:largo:sin` = sin nadie; `:cerca`, `:noche` o `:dia` = esa vista) o `<texto>-<A|B|C>` (casos_montaje.TEXTOS)."""
import argparse
import json
import math
import pathlib
import subprocess
import sys
import time

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent)]

EMPAQUETA = '''import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';
const [, , rm, sale] = process.argv, { bundle } = await import(pathToFileURL(createRequire(rm + '/package.json').resolve('@remotion/bundler')).href);
await bundle({ entryPoint: rm + '/src/index.ts', publicDir: rm + '/public', outDir: sale, enableCaching: false, webpackOverride: c => ({ ...c, devtool: 'source-map' }) }); console.log('hecho');'''


def empaquetar(sale):
    import edicion_pro_remotion as RM
    rm, g = AQUI.parent / 'remotion', pathlib.Path(sale).parent / 'empaqueta.mjs'
    g.parent.mkdir(parents=True, exist_ok=True)
    g.write_text(EMPAQUETA, encoding='utf-8')
    r = subprocess.run([RM._node(), str(g), rm.as_posix(), pathlib.Path(sale).as_posix()], cwd=str(rm), capture_output=True, text=True, encoding='utf-8', errors='replace')
    if 'hecho' not in r.stdout:
        raise SystemExit('no se pudo empaquetar: ' + (r.stderr or r.stdout)[-800:])
    return pathlib.Path(sale)


def plan_de(caso, estilo):
    import casos_planos as CP
    if caso.startswith('forzado'):
        q = caso.split(':')
        pl = CP.plan(q[1] if len(q) > 1 else 'largo', estilo, sin='sin' in q[2:], vista=next((x for x in q[2:] if x in ('cerca', 'noche', 'dia')), ''))
        reales = [p for t in ('comida-B', 'casa-B') for p in plan_de(t, estilo)['planos'] if p['tipo'] == 'objeto']
        for i, p in enumerate(p for p in pl['planos'] if p['tipo'] == 'objeto'):       # objetos de verdad de la biblioteca, como los pide el planificador
            p.pop('objeto')
            p.update({k: reales[i % len(reales)][k] for k in ('objeto_id', 'dibujo')})
        return pl
    import simular_equipos  # noqa: F401 (casos_montaje se apunta en él)
    import casos_montaje as CM
    import montaje_pro as MP
    n, letra = caso.rsplit('-', 1)
    idi, t = CM.TEXTOS[n]
    ps, d = CM._voz(t)
    return MP.planear(ps, d, next(k for k, v in MP.NUMERO.items() if v == estilo), idi, propuesta=letra, vertical=True)


def main():
    from PIL import Image, ImageDraw
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--medios', required=True)
    a.add_argument('--salida', required=True)
    a.add_argument('--estilos', default='2')
    a.add_argument('--caso', default='forzado:largo')
    a.add_argument('--solo', default='')
    a.add_argument('--k', default='.45,.8')
    a.add_argument('--paquete', default='')
    a.add_argument('--cal', default='vista')
    a.add_argument('--ancho', type=int, default=220)
    a.add_argument('--columnas', type=int, default=8)
    o = a.parse_args()
    import edicion_pro_remotion as RM
    import montaje_obra as OB
    sal = pathlib.Path(o.salida).resolve()
    if AQUI.parent.parent in sal.parents:
        raise SystemExit('la salida, fuera del proyecto')
    paquete = pathlib.Path(o.paquete) if o.paquete else empaquetar(sal / 'paquete')
    RM.bundle = lambda: paquete
    crudo = json.loads((pathlib.Path(o.medios) / 'medios.json').read_text(encoding='utf-8'))
    medios, ks, solo = crudo.get('medios', crudo), [float(x) for x in o.k.split(',')], [x for x in o.solo.split(',') if x]
    util = max(0.5, medios['total'] / medios['fps'] - 0.8)
    for estilo in map(int, o.estilos.split(',')):
        pl, marca = plan_de(o.caso, estilo), time.strftime('%H%M%S')
        pl['tramos'] = [{'t0': round(i * util, 3), 't1': round((i + 1) * util, 3), 'src': 0.4} for i in range(math.ceil(pl['fin'] / util) + 1)]      # (el vídeo de prueba, en bucle)
        if solo:
            pl['planos'] = [p for p in pl['planos'] if p['tipo'] in solo]
        if ':sin' in o.caso:
            medios['cabeza'] = []
        OB.dibujar_objetos(pl, o.medios)
        ts = [(p, round(p['ini'] + (p['fin'] - p['ini']) * k, 3)) for p in pl['planos'] for k in ks]
        f = OB.muestras(pl, medios, o.medios, [t for _, t in ts], sal / f'e{estilo}_{marca}', cal=o.cal)
        w = o.ancho
        h = round(w * medios['alto'] / medios['ancho'])
        hoja = Image.new('RGB', (o.columnas * (w + 4), math.ceil(len(f) / o.columnas) * (h + 4)))
        for i, (g, (p, t)) in enumerate(zip(f, ts)):
            im = Image.open(g).convert('RGB').resize((w, h), Image.LANCZOS)
            ImageDraw.Draw(im).text((5, 4), f"{p['tipo']} {t:.2f}", fill='yellow', stroke_width=2, stroke_fill='black')
            hoja.paste(im, (i % o.columnas * (w + 4), i // o.columnas * (h + 4)))
        ruta = sal / f"e{estilo}_{o.caso.replace(':', '_')}.jpg"
        hoja.save(ruta, quality=90)
        print(ruta, f'{len(f)} de {len(ts)} cuadros')


if __name__ == '__main__':
    main()
