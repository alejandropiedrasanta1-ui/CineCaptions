# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/casos_planos.py — un plan FORZADO con los 15 tipos de plano y textos extremos (el planificador casi nunca pide algunos), para las
# láminas (laminas_montaje.py) y para la prueba en seco del grupo «Montaje» de simular_equipos.py (tema `montaje-planos`).
"""plan('largo') → un plan como los de montaje_pro.planear, con palabras larguísimas; hay también breve, aleman, ingles, ruso, japones y numeros; `sin=True`: sin nadie en el cuadro."""
import json
import pathlib
import subprocess
import sys
import tempfile

# clave larga, corta, media, otra corta · lo de antes · lo de después · nombre, apellidos, lugar
TEXTOS = {
    'largo': ('CONOCIMIENTOS', 'RESPONSABILIDAD', 'ORGANIZACIÓN', 'INFRAESTRUCTURA', 'para comprender todos los', 'de la administración pública', 'Maximiliano', 'Fernández de Córdoba', 'AGUASCALIENTES'),
    'breve': ('SÍ', 'YA', 'FE', 'NO', 'y', 'ya', 'Al', 'Li', 'QRO'),
    'aleman': ('GESCHWINDIGKEIT', 'ZEIT', 'VERANTWORTUNG', 'GELD', 'wir brauchen mehr', 'für unsere Zukunft', 'Jürgen', 'Müller-Lüdenscheidt', 'MÜNCHEN'),
    'ingles': ('BREAKTHROUGH', 'WHY', 'STRENGTHS', 'CASH', 'what if you had', 'for the rest of us', 'Sarah', 'Collins', 'AUSTIN'),
    'ruso': ('ОТВЕТСТВЕННОСТЬ', 'МЫ', 'ВРЕМЯ', 'ДЕНЬГИ', 'что если бы', 'для каждого из нас', 'Екатерина', 'Воскресенская', 'МОСКВА'),
    'japones': ('コミュニケーション', '愛', '時間', 'お金', 'もしあなたが', 'みんなのために', '田中', '太郎', '東京'),
    'numeros': ('2026', '100%', '3500', '24/7', 'en solo 8', 'por 1.250 al mes', 'Ana', 'Ruiz', 'LEÓN'),
}
CON_VISTA = ('limpio', 'vertigo', 'gancho', 'nombre', 'red', 'impacto', 'objeto', 'cifra', 'brote')
CIFRAS = {'largo': (1250000, '$', '', 0), 'breve': (7, '', '', 0), 'aleman': (80.5, '', ' Kilometer', 1), 'numeros': (99.9, '', '%', 1)}


def plan(cual='largo', estilo=2, sin=False, cabeza=0.11, objeto=None, vista=''):
    """`vista`: 'cerca', 'noche' o 'dia' en los planos con su vídeo de fondo (y el cierre, claro de noche y oscuro en lo demás). `objeto(ini)` → {'carpeta', 'total', 'fps', 'desde', 'prop'} de los planos «objeto»; sin él, uno que solo vale para la prueba en seco."""
    larga, corta, media, otra, pre, pie, nom, ape, lugar = TEXTOS[cual]
    out, x = [], 0.0
    objeto = objeto or (lambda ini: {'carpeta': 'o', 'total': 60, 'fps': 30, 'desde': ini, 'prop': 1})

    def T(texto, t):
        return {'texto': texto, 't': round(x + t, 3)}

    def pon(tipo, dura, **q):
        nonlocal x
        out.append({'tipo': tipo, 'ini': round(x, 3), 'fin': round(x + dura, 3), **({'sin_persona': True} if sin else {}), **({'vista': vista} if vista and tipo in CON_VISTA else {}), **q})
        x = round(x + dura, 3)

    def bloque(dura, t=0.1):
        return [{'filas': [T(pre, t), T(pie, t + 0.4)], 'fin': round(x + dura - 0.05, 3)}]
    v, antes, despues, dec = CIFRAS.get(cual, (80.5, '', ' %', 1))
    pon('gancho', 2.6, grande={'texto': corta, 'sale': round(x + 0.5, 3)}, linea=[T(q, 0.5 + 0.12 * i) for i, q in enumerate(pre.split())], clave=T(larga, 1.1), pie=T(pie, 1.7), remate=T(media.lower() + '?', 2.1))
    pon('nombre', 2.4, previo=[T(pre, 0.1)], nombre=[T(nom, 0.8), T(ape, 1.2)], lugar=T(lugar, 1.7))
    pon('limpio', 2.0, bloques=bloque(2.0), semilla=2, empuje=round(x + 1.2, 3))
    pon('estampa', 2.0, clave=T(larga, 0.6), luz='clara', bloques=bloque(2.0, 0.9))
    pon('estampa', 2.0, clave=T(corta, 0.6), luz='oscura', bloques=bloque(2.0, 0.9))
    pon('vertigo', 2.2, previo=[T(pre, 0.1)], clave=T(larga, 0.7), pie=T(pie, 1.4))
    pon('red', 2.2, previo=[], clave=T(corta, 0.5), pie=[T(pie, 1.2)], mano=[0, 560])
    pon('impacto', 1.2, clave=T(corta, 0.3))
    pon('cifra', 2.4, valor=v, antes=antes, despues=despues, miles='.', coma=',', decimales=dec, golpe=round(x + 1.0, 3), pie=T(pie, 1.4), bloques=[])
    pon('objeto', 2.2, golpe=round(x + 0.7, 3), sitio='lado', bloques=bloque(2.2), objeto=objeto(x))
    pon('objeto', 2.2, golpe=round(x + 0.7, 3), sitio='detras', clave=T(larga, 0.6), bloques=bloque(2.2), objeto=objeto(x))
    pon('brote', 2.4, previo=[T(pre, 0.1)], arco=[T(media, 0.7), dict(T(larga.lower(), 1.1), tipo='fina')], objeto=round(x + 0.12, 3), brota=round(x + 0.5, 3))
    pon('estudio', 2.8, previo=T(pre, 0.1), clave=T(larga, 0.6), pie=T(pie, 1.4), remate=T(otra.lower(), 2.0), caen=[round(x + q, 3) for q in (0.45, 0.9, 1.35, 1.8, 2.2)])
    pon('puente', 4.6, previo=[T(pre, 0.1)], clave=T(media, 0.9), pie=T(pie, 1.6), vuelo=round(x + 2.2, 3), tramos=[round(x + q, 3) for q in (0.9, 1.3, 2.4, 2.8, 3.2)], remate=round(x + 3.6, 3))
    pon('balanza', 2.9, previo=[], clave=T(larga, 0.3), izq=T(media, 1.0), der=T(otra, 1.6))
    pon('muro', 2.4, previo=[T(pre, 0.1)], clave=T(larga.capitalize(), 0.8), ordena=0.85, fichas=[{'titulo': q, 'dibujo': 'red'} for q in (larga, corta, media, otra, nom, lugar)])
    pon('cierre', 1.6, luz='clara' if vista == 'noche' else 'oscura', lineas=[T(nom, 0.05), T(ape, 0.13)], pie=T(pie, 0.25), **({'objeto': objeto(x)} if objeto else {}))
    dicho = ' '.join((larga, corta, media, otra)).lower().split() + (pre + ' ' + pie).split() + [nom, *ape.split(), lugar.capitalize()]
    return {'version': 2, 'estilo': estilo, 'fin': x, 'fps': 30, 'idioma': 'es', 'cabeza': cabeza, 'tramos': [{'t0': 0.0, 't1': x, 'src': 0.4}], 'planos': out,
            'palabras': [{'word': w, 'start': round(i * 0.3, 3), 'end': round(i * 0.3 + 0.25, 3)} for i, w in enumerate(dicho)]}


def casos():
    """Los planes para montaje_seco.mjs: cada texto con la cara lejos y muy cerca, uno por vista y uno sin nadie en el cuadro."""
    out = []
    for cual in TEXTOS:
        for cab in (0.11, 0.35):
            pl = plan(cual, cabeza=cab)
            out.append({'nombre': f'forzado-{cual}-{cab}', 'plan': pl, 'medios': {'ancho': 1080, 'alto': 1920, 'fps': 30, 'total': 100, 'tramos': pl['tramos'], 'punto': {'x': 540, 'y': 300} if cab > 0.2 else {'x': 640, 'y': 490}}})
    for vista in ('cerca', 'noche', 'dia'):
        pl = plan('ingles', vista=vista)
        out.append({'nombre': f'forzado-{vista}', 'plan': pl, 'medios': {'ancho': 1080, 'alto': 1920, 'fps': 30, 'total': 100, 'tramos': pl['tramos'], 'punto': {'x': 640, 'y': 490}}})
    pl = plan('largo', sin=True)
    out.append({'nombre': 'forzado-sin-nadie', 'plan': pl, 'medios': {'ancho': 1080, 'alto': 1920, 'fps': 30, 'total': 100, 'tramos': pl['tramos'], 'punto': {'x': 640, 'y': 490}}})
    return out


_P = next((m for m in (sys.modules.get('__main__'), sys.modules.get('simular_equipos')) if hasattr(m, 'CASOS')), None)
if _P:
    @_P.caso('Montaje')
    def los_quince_planos_propios_de_los_ocho_estilos_aguantan_cualquier_texto():
        import edicion_pro_remotion as RM
        aqui = pathlib.Path(__file__).resolve().parent
        if not (aqui.parent / 'remotion' / 'node_modules' / 'esbuild').exists():
            return 'sin las librerías de desarrollo: no se prueba'
        with tempfile.TemporaryDirectory(prefix='cc_seco_') as d:
            f = pathlib.Path(d) / 'planes.json'
            f.write_text(json.dumps(casos()), encoding='utf-8')
            r = subprocess.run([RM._node(), str(aqui / 'montaje_seco.mjs'), str(f), '2,3,4,5,6,7,8,9'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0) if sys.platform == 'win32' else 0)
        try:
            j = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            _P.esperar(False, f'no contestó: {(r.stdout + r.stderr)[-400:]}')
        _P.esperar(not j['fallos'], f"fallos: {j['fallos'][:3]}")
        # (en estos planos no sale nadie: ahí no hay cara que tapar)
        malos = {k: v for k, v in j['texto'].items() if v[0] > 0.004 * j['letras'] and k not in {f'{x} sobre la cara' for x in ('cierre', 'muro', 'puente', 'balanza', 'brote')}}
        _P.esperar(not malos, f'texto fuera de sitio: {malos}')
        return f"{len(TEXTOS)} textos × 15 planos × 8 estilos · {j['momentos']} momentos"
