"""1_codigo/paquete_resolve.py — v6.14: el proyecto editable, montado DENTRO de DaVinci Resolve y guardado como .drp (doble clic) y .drt (línea de tiempo).

El XML se puede importar a mano; esto pone además lo que su lector de XML no trae: el nombre y el color de cada pista, las bandejas y los subtítulos en la
suya. Del XML solo se importa la base: el vídeo original con sus fotogramas clave (la API no sabe ponerlos), los sonidos, la referencia y los marcadores. Las
capas se colocan por la API, pista a pista y con pausas: con el XML entero, un estilo de 60 capas colgó DaVinci. Los sonidos no: por la API, cada tanda de 10
tardaba más que la anterior (de 13 a 86 s, medido con 78 sonidos), y 22 por el XML entraron en segundos.
    P = plano(carpeta); r = montar(resolve, P, 'Estilo 1 - Cine y neon'); guardar(carpeta, P)
`montar` trabaja SIEMPRE en un proyecto nuevo con el nombre que se le dé (o en el que se le pase, ya vacío); nunca abre, cambia ni borra otro. En el DaVinci
gratis no hay API desde fuera: ahí, el .drp ya hecho o el XML.

Medido en DaVinci Resolve Studio 21.2.2 (2026-12-25; en Free, sin medir):
  · AppendToTimeline: `endFrame` NO entra (con «duración − 1» falta el último cuadro). De 6 a 11 clips por llamada; borrar y poner 50 de golpe lo cerró.
  · Un .srt solo respeta `recordFrame` si es mayor que 0, va con `startFrame` y la pista de subtítulos YA existe; si no, cae al final y alarga la línea.
  · Una pista de sonido vacía llega mono del XML: se cambia por una estéreo (ahí irá la música del usuario).
"""
POR_LLAMADA = 12
SONIDOS_XML = 120                                       # con más, por la API (sin probar tantos de una vez)
PAUSA_S = 0.4                                           # entre pista y pista: que DaVinci dibuje y guarde


def plano(carpeta, trabajo=None):
    """Lo que `montar` necesita, en datos sueltos (dentro de DaVinci no se lee ningún archivo). `trabajo`: dónde dejar los XML de la base y lo exportado."""
    import tempfile
    from pathlib import Path
    import paquete_editable as PE
    carpeta = Path(carpeta).resolve()
    datos = PE.leer(carpeta)
    nombre = PE.nombre_base(datos)
    trabajo = Path(trabajo or tempfile.mkdtemp(prefix='cc_paquete_'))
    trabajo.mkdir(parents=True, exist_ok=True)
    plan = PE.planear(carpeta, datos)
    con = PE._con_textos(plan)
    num = {b: n for n, b in enumerate(PE.ORDEN_BANDEJAS, 1)}

    def bandeja(clave, nom):
        base = next((n for k, n, _ in PE.PISTAS_V + PE.PISTAS_A if k == clave), nom)
        b = PE.BANDEJA.get(base, base)
        return f'{num[b]:02d} {b}'

    def pistas(lista, base):
        """`base`: las claves que ya trae el XML; de las demás van los clips."""
        r = []
        for nom, color, clips, clave, ref in lista:
            titulos = any(c.texto is not None for c in clips)
            clips = [c for c in clips if c.texto is None]
            r.append({'nombre': nom, 'color': color, 'apagada': ref, 'candado': ref, 'bandeja': bandeja(clave, nom), 'titulos': titulos, 'n': len(clips), 'archivos': sorted({str(c.ruta) for c in clips}),
                      'via_xml': clave in base, 'pon': [{'ruta': str(c.ruta), 'ini': c.ini, 'dur': c.fin - c.ini, 'ent': c.ent, 'activo': c.activo, 'opacidad': c.opaco, 'db': c.db} for c in clips]})
        return r

    def linea(p, titulo, sufijo):
        quieto = lambda c: all((q['escala'], q['x'], q['y']) == (100, 0, 0) for q in c.mov or [])
        base = {'V1', 'REF'} | ({k for k, _, _ in PE.PISTAS_A} if sum(len(cs) for _, _, cs, _, _ in p['audio']) <= SONIDOS_XML else set()) | {clave for _, _, cs, clave, _ in p['video'] for c in cs if c.texto is not None or c.modo != 'normal' or not quieto(c)}
        solo = dict(p, video=[(a, b, cs if clave in base else [], clave, ref) for a, b, cs, clave, ref in p['video']], audio=[(a, b, cs if clave in base else [], clave, ref) for a, b, cs, clave, ref in p['audio']])
        xml = trabajo / f'{nombre}{sufijo} (base).xml'
        xml.write_text(PE._Xml(solo, True).todo(titulo), encoding='utf-8')
        return {'nombre': titulo, 'xml': str(xml), 'video': pistas(p['video'], base), 'audio': pistas(p['audio'], base)}
    srt = carpeta / PE.EDITABLE / 'Subtitulos.srt'
    return {'nombre': nombre, 'ancho': int(datos['ancho']), 'alto': int(datos['alto']), 'fps': round(float(plan['fps']), 3), 'dur': plan['dur'],
            'lineas': [linea(plan, nombre, '')] + ([linea(con, f'{nombre} (textos editables)', ' textos')] if con else []),
            'srt': str(srt) if srt.is_file() else None, 'srt_ini': PE.cuadro(max(.04, min([float(t['ini']) for t in datos['textos']] or [0])), plan['fps']),
            'drp': str(trabajo / f'{nombre}.drp'), 'drt': str(trabajo / f'{nombre}.drt')}


def guardar(carpeta, P):
    """Lo exportado, a su sitio (sin pisar lo que el usuario haya cambiado), y el LEEME al día. → [rutas]"""
    from pathlib import Path
    import ordenar_entrega as OE
    import paquete_editable as PE
    d, lib, r = Path(carpeta) / PE.EDITABLE, OE.Libreta(carpeta), []
    for ext, sitio in (('drp', d), ('drt', d / PE.OTROS)):
        if Path(P[ext]).is_file():
            r.append(lib.copiar(P[ext], sitio / f"{P['nombre']} (DaVinci).{ext}"))
    lib.guardar()
    PE.crear(carpeta)
    return r


def montar(resolve, P, proyecto, pr=None, exportar=True, avisar=None):
    """Crea el proyecto y monta sus líneas de tiempo. → {'bien', 'dice': […], …}. Solo llama a la API (vale también pegado en la consola)."""
    import time
    avisar = avisar or (lambda f, t='': None)
    dice = []
    pm = resolve.GetProjectManager()
    pr = pr or pm.CreateProject(proyecto)
    if not pr:
        return {'bien': False, 'dice': [f'ya hay un proyecto «{proyecto}» o no se pudo crear']}
    for k, v in (('timelineResolutionWidth', P['ancho']), ('timelineResolutionHeight', P['alto']), ('timelineFrameRate', P['fps']), ('timelinePlaybackFrameRate', P['fps'])):
        pr.SetSetting(k, str(int(v) if float(v) == int(v) else v))
    mp = pr.GetMediaPool()
    raiz = mp.GetRootFolder()
    llana = lambda r: (r or '').replace('\\', '/').lower()
    medios, cajas = {}, {}

    def caja(nombre):
        if nombre not in cajas:
            cajas[nombre] = next((f for f in raiz.GetSubFolderList() if f.GetName() == nombre), None) or mp.AddSubFolder(raiz, nombre)
        return cajas[nombre]

    def traer(pista):
        """Los archivos de una pista, a su bandeja (una sola vez)."""
        faltan = [r for r in pista['archivos'] if llana(r) not in medios]
        if faltan:
            f = caja(pista['bandeja'])
            mp.SetCurrentFolder(f)
            mp.ImportMedia(faltan)
            for c in f.GetClipList():
                medios[llana(c.GetClipProperty('File Path'))] = c

    def importar(L, primera):
        """La base. La segunda línea usa los archivos que ya están en las bandejas (si DaVinci no los casa todos, se importa como la primera)."""
        completa = lambda t: all(len([c for c in t.GetItemListInTrack(k, i) or [] if p.get('titulos') or c.GetMediaPoolItem()]) == p['n'] for k in ('video', 'audio') for i, p in enumerate(L[k], 1) if p['via_xml'] and p['n'] and i <= t.GetTrackCount(k))
        mp.SetCurrentFolder(raiz)
        if not primera:
            tl = mp.ImportTimelineFromFile(L['xml'], {'timelineName': L['nombre'], 'importSourceClips': False, 'sourceClipsFolders': list(cajas.values())})
            if tl and completa(tl):
                return tl
            if tl:
                mp.DeleteTimelines([tl])
        tl = mp.ImportTimelineFromFile(L['xml'], {'timelineName': L['nombre'], 'importSourceClips': True})
        if tl and not completa(tl):
            dice.append(f"{L['nombre']}: a la base le faltan clips")
        return tl

    def una(L, parte, primera):
        tl = importar(L, primera)
        if not tl:
            dice.append(f"no se importó {L['nombre']}")
            return None
        van, de = {}, {llana(a): p['bandeja'] for p in L['video'] + L['audio'] for a in p['archivos']}
        for c in raiz.GetClipList():                     # lo que ha traído la base, a su bandeja (de una vez por bandeja: de uno en uno eran 100 s con 38 archivos)
            r = llana(c.GetClipProperty('File Path'))
            if r in de:
                van.setdefault(de[r], []).append(c)
                medios[r] = c
        for b in sorted(van):
            mp.MoveClips(van[b], caja(b))
        pr.SetCurrentTimeline(tl)
        for i in range(1, len(L['audio']) + 1):
            if i > tl.GetTrackCount('audio'):
                tl.AddTrack('audio', 'stereo')
            elif tl.GetTrackSubType('audio', i) != 'stereo' and tl.AddTrack('audio', {'audioType': 'stereo', 'index': i}):
                tl.DeleteTrack('audio', i + 1)
        pm.SaveProject()
        todas = [('video', i, p) for i, p in enumerate(L['video'], 1)] + [('audio', i, p) for i, p in enumerate(L['audio'], 1)]
        for k, (tipo, i, p) in enumerate(todas):
            avisar(parte[0] + parte[1] * k / len(todas), p['nombre'])
            tl.SetTrackLock(tipo, i, False)
            tl.SetTrackName(tipo, i, p['nombre'])
            for a in range(0, 0 if p['via_xml'] else len(p['pon']), POR_LLAMADA):
                traer(p)
                pide = p['pon'][a:a + POR_LLAMADA]
                van = [q for q in pide if llana(q['ruta']) in medios]
                r = mp.AppendToTimeline([{'mediaPoolItem': medios[llana(q['ruta'])], 'startFrame': q['ent'], 'endFrame': q['ent'] + q['dur'], 'recordFrame': tl.GetStartFrame() + q['ini'],
                                          'trackIndex': i, 'mediaType': 1 if tipo == 'video' else 2} for q in van]) if van else []
                if len(r or []) != len(pide):
                    dice.append(f"{p['nombre']}: entraron {len(r or [])} de {len(pide)}")
            por = {q['ini']: q for q in p['pon']}
            for c in tl.GetItemListInTrack(tipo, i) or []:
                c.SetClipColor(p['color'])
                q = por.get(c.GetStart() - tl.GetStartFrame())
                if not q:
                    continue
                if not q['activo']:
                    c.SetClipEnabled(False)
                if tipo == 'audio' and not p['via_xml'] and abs(q['db']) > .01:
                    c.SetProperty('AudioVolume', q['db'])
                if tipo == 'video' and not p['via_xml'] and q['opacidad'] < 100:
                    c.SetProperty('Opacity', q['opacidad'])
                if c.GetEnd() - c.GetStart() != q['dur']:
                    dice.append(f"{p['nombre']}: «{c.GetName()}» dura {c.GetEnd() - c.GetStart()} y no {q['dur']}")
            tl.SetTrackEnable(tipo, i, not p['apagada'])
            tl.SetTrackLock(tipo, i, bool(p['candado']))
            if p['pon'] and not p['via_xml']:
                pm.SaveProject()
                time.sleep(PAUSA_S)
        return tl
    lineas = [una(L, (.9 * k / len(P['lineas']), .9 / len(P['lineas'])), k == 0) for k, L in enumerate(P['lineas'])]
    tl = lineas[0]
    if not tl:
        return {'bien': False, 'dice': dice}
    pr.SetCurrentTimeline(tl)
    if P['srt']:
        largo = tl.GetEndFrame()
        mp.SetCurrentFolder(raiz)
        tl.AddTrack('subtitle')
        s = mp.ImportMedia([P['srt']])
        if s:
            mp.AppendToTimeline([{'mediaPoolItem': s[0], 'startFrame': 0, 'endFrame': max(1, P['dur'] - P['srt_ini']), 'recordFrame': tl.GetStartFrame() + P['srt_ini']}])
        ini = [x.GetStart() - tl.GetStartFrame() for x in tl.GetItemListInTrack('subtitle', 1) or []]
        if ini and ini[0] <= P['srt_ini'] + 1 and tl.GetEndFrame() == largo:
            tl.SetTrackName('subtitle', 1, 'Subtitulos')
            tl.SetTrackEnable('subtitle', 1, False)     # (los textos del estilo ya se ven: estos son para quien los quiera)
        else:                                           # cayeron al final: mejor sin ellos que una línea el doble de larga
            while tl.GetTrackCount('subtitle'):
                tl.DeleteTrack('subtitle', 1)
            dice.append('los subtítulos quedan en su archivo: no entraron en su sitio')
    mp.SetCurrentFolder(raiz)
    faltan = [c.GetName() for t in ('video', 'audio') for i in range(1, tl.GetTrackCount(t) + 1) for c in (tl.GetItemListInTrack(t, i) or []) if not c.GetMediaPoolItem()]
    if faltan:
        dice.append(f'sin medio: {faltan[:6]}')
    pm.SaveProject()
    r = {'bien': not dice, 'dice': dice, 'fin': tl.GetEndFrame() - tl.GetStartFrame(), 'marcas': len(tl.GetMarkers() or {}), 'textos': len(lineas) > 1 and bool(lineas[1]),
         'pistas': {t: [(tl.GetTrackName(t, i), len(tl.GetItemListInTrack(t, i) or []), tl.GetTrackSubType(t, i) if t == 'audio' else '') for i in range(1, tl.GetTrackCount(t) + 1)] for t in ('video', 'audio', 'subtitle')},
         'bandejas': [(f.GetName(), len(f.GetClipList())) for f in raiz.GetSubFolderList()]}
    if exportar and not faltan:
        avisar(.95, 'Guardar el proyecto')
        r.update(exportar_proyecto(resolve, P, pr, tl))
    return r


def exportar_proyecto(resolve, P, pr, tl):
    """El .drt y el .drp. El .drp guarda dentro el nombre del proyecto: es el que verá quien lo abra."""
    return {'drt': bool(tl.Export(P['drt'], resolve.EXPORT_DRT, resolve.EXPORT_NONE)), 'drp': bool(resolve.GetProjectManager().ExportProject(pr.GetName(), P['drp'], False))}
