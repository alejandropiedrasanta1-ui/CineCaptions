# CineCaptions · By Cinema Productions
# 2_recursos/motor_qwen/pasos_grabados.py — escribir la respuesta con UN paso grabado en la tarjeta (CUDA Graphs) en vez de miles de llamadas sueltas.
"""
Cada palabra que escribe la IA son unas 3500 operaciones pequeñas (Gemma 4 E4B: 42 capas) que el procesador manda de una en una a la tarjeta; con el PC ocupado
esperaba más el procesador que la GPU (medido el 2026-12-25). Aquí el primer paso se GRABA (torch.cuda.graph,
https://docs.pytorch.org/docs/2.15/notes/cuda.html#cuda-graphs) y los demás se repiten con una sola llamada, de MIRAR_CADA en MIRAR_CADA. Las mismas
operaciones, los mismos números y la misma respuesta (la palabra más probable, sin azar) que generate().

`generar(modelo, entradas, tope, extra)` → [[tokens de cada fila]]. Pide lo que exige la grabación: tamaños fijos (caché estática de transformers y máscaras
del tamaño final) y nada de ida y vuelta al procesador dentro del paso. `sirve(modelo)` dice si se puede (solo NVIDIA); si algo falla, quien llama usa
generate() como siempre: ver motor_texto.responder.

La tabla por capas de Gemma (5,25 GB) vive en la RAM y cada palabra nueva obligaba a ir y volver. `Cerca` guarda en la tarjeta SOLO las filas que se usan (las
de la pregunta, las más corrientes y las que van saliendo; los mismos números, no una aproximación). Si sale una palabra que no está, los pasos dados después
no valen: se retrocede hasta ella, se trae su fila y se sigue.
"""
import torch

MIRAR_CADA = 8                            # pasos seguidos antes de mirar qué ha escrito
CERCA_FILAS, CORRIENTES = 12288, 6000     # filas de la tabla de Gemma en la tarjeta (258 MB) y cuántas se ponen de entrada (su vocabulario va de más a menos usadas)
_POZO = {'v': None}                       # la memoria de las grabaciones se reutiliza de una respuesta a otra
_APAGADO = {'v': False}
CUENTA = {'pasos': 0, 'vueltas': 0}       # (para medir: pasos dados y veces que hubo que retroceder a por una fila)


def apagar():
    """Un paso que no se dejó grabar: en este proceso ya no se intenta más."""
    _APAGADO['v'] = True


def soltar():
    """Al dejar libre la tarjeta: también la memoria que se guardaba para las grabaciones."""
    _POZO['v'] = None


def sirve(modelo):
    try:
        return not _APAGADO['v'] and str(modelo.device).startswith('cuda') and hasattr(torch.cuda, 'graph')
    except Exception:
        return False


class Cerca:
    """Las filas de una tabla de la RAM que hacen falta en la tarjeta. `filas_de(ids)` = esas filas, tal como las daría la tabla, en la RAM."""

    def __init__(self, filas_de, vocabulario, ancho, dtype, dev, cuantas=CERCA_FILAS, corrientes=CORRIENTES):
        self.filas_de, self.cuantas, self.dev, self.puestas, self.dentro = filas_de, cuantas, dev, 0, {}
        self.tabla = torch.zeros((cuantas, ancho), dtype=dtype, device=dev)
        self.donde = torch.zeros((vocabulario,), dtype=torch.long, device=dev)      # (0 = la fila 0: solo se usa si está `dentro`)
        self.poner(range(min(corrientes, cuantas // 2, vocabulario)))

    def poner(self, ids):
        nuevos = [i for i in dict.fromkeys(int(i) for i in ids) if i not in self.dentro]
        if not nuevos:
            return
        if self.puestas + len(nuevos) > self.cuantas:      # (llena: se vacía; vuelve a llenarse con lo que se use)
            self.dentro.clear()
            self.puestas = 0
            nuevos = nuevos[-self.cuantas:]
        sitio = range(self.puestas, self.puestas + len(nuevos))
        self.tabla[sitio.start:sitio.stop] = self.filas_de(nuevos).to(self.dev)
        self.donde[torch.tensor(nuevos, device=self.dev)] = torch.arange(sitio.start, sitio.stop, device=self.dev)
        self.dentro.update(zip(nuevos, sitio))
        self.puestas = sitio.stop

    def asegurar(self, ids):
        """Como poner(), y además TODAS quedan dentro (si no cabían y se vació, las que ya estaban también se habían ido)."""
        self.poner(ids)
        if any(i not in self.dentro for i in ids):
            self.poner(ids)


def _cache(modelo, largo):
    """La caché estática del modelo, con TODAS sus capas del largo entero: las de ventana deslizante mueven sus datos en cada paso; aquí la ventana la pone la
    máscara, que es lo mismo (cada palabra ve las `sliding_window` anteriores)."""
    from transformers import StaticCache
    from transformers.cache_utils import StaticLayer
    c = StaticCache(config=modelo.config, max_cache_len=largo)
    c.layers = [StaticLayer(max_cache_len=largo) for _ in c.layers]
    return c


@torch.inference_mode()
def generar(modelo, entradas, tope, extra=None, topes=None):
    """`entradas`: input_ids y attention_mask (rellenas por la izquierda). `extra`: imágenes o sonido, solo para leer la pregunta. `topes`: el máximo de cada fila."""
    dev = modelo.device
    ids, visto = entradas['input_ids'].to(dev), entradas['attention_mask'].to(dev)
    filas, largo = ids.shape
    topes = [min(int(t), tope) for t in (topes or [tope] * filas)]
    fines = getattr(modelo.generation_config, 'eos_token_id', None)
    fines = set(fines) if isinstance(fines, (list, tuple, set)) else {int(fines)} if fines is not None else set()
    total = (largo + max(topes) + MIRAR_CADA + 63) // 64 * 64
    cache = _cache(modelo, total)
    donde = (visto.long().cumsum(-1) - 1).clamp(min=0)
    leido = modelo(input_ids=ids, attention_mask=visto, position_ids=donde, cache=cache, use_cache=True, logits_to_keep=1, **(extra or {}))
    ficha = leido.logits[:, -1].float().argmax(-1, keepdim=True)
    del leido
    salidas, vivas = [[] for _ in range(filas)], set(range(filas))

    def apuntar(columna):
        for f, t in enumerate(columna):
            if f in vivas:
                if t in fines:
                    vivas.discard(f)
                else:
                    salidas[f].append(t)
                    if len(salidas[f]) >= topes[f]:
                        vivas.discard(f)
    primera = ficha[:, 0].tolist()
    apuntar(primera)
    if not vivas:
        return salidas
    lm = getattr(modelo.model, 'language_model', None)
    aparte = getattr(lm, 'embed_tokens_per_layer', None) if lm is not None else None
    cerca = None
    if hasattr(aparte, 'cerca'):                           # (la tabla de Gemma que vive en la RAM: motor_texto.EnRam)
        cerca = aparte.cerca()
        cerca.poner(torch.unique(ids).tolist()[:cerca.cuantas // 2])
        cerca.asegurar(primera)
    config = modelo.config.get_text_config(decoder=True)
    ventana = getattr(config, 'sliding_window', None) if 'sliding_attention' in (getattr(config, 'layer_types', None) or []) else None
    tapa = getattr(config, 'final_logit_softcapping', None)
    # --- lo que cambia en cada paso, siempre en el mismo sitio de la tarjeta
    ve = torch.zeros((filas, 1, 1, total), dtype=torch.bool, device=dev)
    ve[:, 0, 0, :largo] = visto.bool()
    cual = torch.arange(total, device=dev)
    paso_n = torch.tensor([largo], device=dev)
    pos = donde[:, -1:] + 1
    hechas = torch.zeros((filas, MIRAR_CADA), dtype=torch.long, device=dev)
    col = torch.zeros((1,), dtype=torch.long, device=dev)

    def paso():
        ve.index_fill_(3, paso_n, True)
        mascaras = {'full_attention': ve}
        if ventana:
            mascaras['sliding_attention'] = ve & (cual > (paso_n - ventana))
        if cerca is not None:
            capas = cerca.tabla[cerca.donde[ficha[:, 0]]].view(filas, 1, config.num_hidden_layers, config.hidden_size_per_layer_input)
            h = lm(inputs_embeds=lm.embed_tokens(ficha), per_layer_inputs=capas, attention_mask=mascaras, position_ids=pos, cache=cache, use_cache=True).last_hidden_state
            logits = modelo.lm_head(h[:, -1])
            if tapa is not None:
                logits = torch.tanh(logits / tapa) * tapa
        else:
            logits = modelo(input_ids=ficha, attention_mask=mascaras, position_ids=pos, cache=cache, use_cache=True, logits_to_keep=1).logits[:, -1]
        ficha.copy_(logits.float().argmax(-1, keepdim=True))
        hechas.index_copy_(1, col, ficha)
        col.add_(1)
        pos.add_(1)
        paso_n.add_(1)
    if _POZO['v'] is None:
        _POZO['v'] = torch.cuda.graph_pool_handle()
    grafo = torch.cuda.CUDAGraph()
    with torch.cuda.graph(grafo, pool=_POZO['v']):
        paso()
    while vivas:
        k = max(1, min(MIRAR_CADA, max(topes[f] - len(salidas[f]) for f in vivas)))
        col.zero_()
        for _ in range(k):
            grafo.replay()
        CUENTA['pasos'] += k
        tabla = hechas[:, :k].tolist()
        for j in range(k):
            columna = [fila[j] for fila in tabla]
            apuntar(columna)
            if not vivas:
                break
            if cerca is not None:
                if any(columna[f] not in cerca.dentro for f in vivas):
                    # la palabra j no tenía su fila en la tarjeta: lo escrito DESPUÉS no vale. Atrás hasta ella (la caché se vuelve a escribir encima)
                    CUENTA['vueltas'] += 1
                    cerca.asegurar([columna[f] for f in vivas])
                    sobran = k - 1 - j
                    if sobran:
                        for capa in cache.layers:
                            capa.cumulative_length.sub_(sobran)
                        pos.sub_(sobran)
                        paso_n.sub_(sobran)
                        ve[..., int(paso_n.item()):] = False
                    ficha.copy_(torch.tensor(columna, device=dev).view(-1, 1))
                    break
    del grafo
    return salidas
