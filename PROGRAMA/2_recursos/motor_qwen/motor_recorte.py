# CineCaptions · By Cinema Productions
# 2_recursos/motor_qwen/motor_recorte.py — el recorte de CALIDAD de la persona: SAM 2.1 la sigue por el vídeo y el fondo limpio da el borde fino.
"""v6.14. Corre en el Python del motor (torch + transformers); lo lanza 1_codigo/recorte_sam.py, que lee el vídeo y escribe el ProRes.

El recorte de MODNet acierta la silueta pero no sabe qué hay detrás: el borde lleva un halo del color del fondo y a veces se le pega algo que toca a
la persona (un poste en la cadera, la pared entre los dedos). Aquí, en dos vueltas al tramo:

  1.ª  SAM 2.1 (Apache 2.0, 156 MB) recibe la caja de cada persona y la SIGUE con memoria entre fotogramas; con lo que no es ella se calcula el
       movimiento de la cámara y se junta el FONDO LIMPIO (la «placa»: lo que hay detrás, visto en otros momentos del tramo).
  2.ª  SAM otra vez, solo sobre la parte de arriba (cara, pelo y manos más grandes), y el borde: con la persona y el fondo conocidos, cuánto hay
       de cada uno en cada píxel del contorno (mechones, dedos, huecos entre los dedos) y su color sin el del fondo. Donde el fondo se parece a la
       persona (barandilla gris, manga gris) el color no decide: decide SAM.

Órdenes por stdin: una línea JSON y, si toca, el fotograma RGB en crudo detrás. Respuestas por stdout igual.
    {"op": "abre", "w", "h"}                                   → {"ok": true}
    {"op": "mira", "corte", "cuerpos": [[x0,y0,x1,y1]], "caras", "puntos", "forma"} + RGB   (1.ª vuelta; en fracciones; sin ellos = no se ha
                                                                                             mirado. «forma»: la silueta de MODNet, en pequeño)
    {"op": "fin_mira"}                                         → {"ok": true, "personas": n, "vram": GB, "cubre": [mediana, peor]}
    {"op": "saca"} + RGB   …   {"op": "fin_saca"}              (2.ª vuelta) → {"n": k} + RGBA por cada fotograma, con el color recto y limpio
    {"op": "salir"}
    --descargar: baja el modelo (descargas_ia: se retoma y se comprueba su huella)
"""
import json
import os
import sys
import threading
import time

os.environ.setdefault('USE_HUB_KERNELS', 'NO')           # (transformers 5: sin esto exige la librería kernels y el modelo no carga)
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
os.environ.setdefault('PYTORCH_ENABLE_MPS_FALLBACK', '1')

REPO = 'facebook/sam2.1-hiera-tiny'
SALTAR = ('*.pt', '*.pth')                               # (el mismo modelo en el formato antiguo: otros 156 MB para nada)
LADO_SAM, LADO_LOGIT = 1024, 256
MEMORIA = 24                                             # fotogramas de memoria que se guardan (SAM usa 7 y los punteros de 16)
MARGEN = 90                                              # px que la placa sobresale del cuadro (lo que la cámara se puede mover)
PASO_PLACA = 124                                         # una placa cada tantos fotogramas (la luz y el paralaje cambian)
ERROR_CAMARA = 5.0                                       # niveles: por encima, ese fotograma no cuadra con la referencia
PENDIENTES = 60                                          # fotogramas que esperan a que salga la primera persona
MAX_PERSONAS = 4
np = torch = F = None


def decir(tipo, texto=''):
    print(f'{tipo}|{texto}', file=sys.stderr, flush=True)


def _cargar_torch():
    global np, torch, F
    import numpy
    import torch as t
    import torch.nn.functional as f
    np, torch, F = numpy, t, f
    torch.set_grad_enabled(False)
    torch.set_num_threads(2)                             # (la CPU es del programa y de Resolve: aquí trabaja la tarjeta)


# ------------------------------------------------------------------ cuentas de imagen (tensores [1, c, alto, ancho])
def crece(m, r):
    while r > 0:
        q = min(r, 7)
        m = F.max_pool2d(m, 2 * q + 1, 1, q)
        r -= q
    return m


def mengua(m, r):
    return 1 - crece(1 - m, r)


def suave(a, b, x):
    u = ((x - a) / (b - a)).clamp(0, 1)
    return u * u * (3 - 2 * u)


def desenfoca(x, s):
    r = max(1, int(3 * s + .5))
    k = torch.exp(-torch.arange(-r, r + 1, device=x.device, dtype=x.dtype) ** 2 / (2 * s * s))
    k, c = k / k.sum(), x.shape[1]
    x = F.pad(x, (r, r, r, r), mode='replicate')
    x = F.conv2d(x, k.view(1, 1, 1, -1).expand(c, 1, 1, -1), groups=c)
    return F.conv2d(x, k.view(1, 1, -1, 1).expand(c, 1, -1, 1), groups=c)


def rellena(x, w):
    """x donde w > 0 y, fuera, lo más cercano extendido (pirámide hasta 1×1: sin zonas en negro)."""
    q = [(x * w, w)]
    while True:
        a, b = q[-1]
        n = [2 if d > 1 else 1 for d in a.shape[-2:]]
        if n == [1, 1]:
            break
        a = F.avg_pool2d(a, n, ceil_mode=True, count_include_pad=False)
        b = F.avg_pool2d(b, n, ceil_mode=True, count_include_pad=False)
        k = (b * 4).clamp(max=1) / b.clamp(min=1e-6)
        q.append((a * k, b * k))
    v = q[-1][0] / q[-1][1].clamp(min=1e-6)
    for a, b in reversed(q[:-1]):
        v = a + F.interpolate(v, a.shape[-2:], mode='bilinear', align_corners=False) * (1 - b)
    return v


def rejilla(M, h, w, oh, ow, disp):
    """Para grid_sample: punto de salida (px) → M → px de una imagen de oh × ow."""
    y, x = torch.meshgrid(torch.arange(h, device=disp).float(), torch.arange(w, device=disp).float(), indexing='ij')
    M = torch.as_tensor(np.asarray(M, np.float32), device=disp)
    d = M[2, 0] * x + M[2, 1] * y + M[2, 2]
    X, Y = (M[0, 0] * x + M[0, 1] * y + M[0, 2]) / d, (M[1, 0] * x + M[1, 1] * y + M[1, 2]) / d
    return torch.stack([(2 * X + 1) / ow - 1, (2 * Y + 1) / oh - 1], -1)[None]


def muestra(im, g, borde='zeros'):
    modo = 'bilinear' if im.device.type == 'mps' else 'bicubic'      # (la tarjeta de Apple no tiene la bicúbica)
    return F.grid_sample(im, g, mode=modo, padding_mode=borde, align_corners=False)


def mueve(x, y=0.0):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])


# ------------------------------------------------------------------ SAM 2.1
class Sam:
    def __init__(self):
        from transformers import Sam2VideoModel
        self.disp = 'cuda' if torch.cuda.is_available() else 'mps' if getattr(torch.backends, 'mps', None) and torch.backends.mps.is_available() else 'cpu'
        self.modelo = Sam2VideoModel.from_pretrained(REPO, local_files_only=True).to(self.disp).eval()
        self.medio = self.disp != 'cpu' and (self.disp == 'mps' or torch.cuda.is_bf16_supported(including_emulation=False))
        libre = torch.cuda.mem_get_info()[0] / 2 ** 30 if self.disp == 'cuda' else 6.0
        self.lote = 8 if libre >= 6.5 else 4 if libre >= 4 else 2      # (medido: 4,4 GB de pico con 8 y 2,9 GB con 2)

    def precision(self):
        return torch.autocast(self.disp, torch.bfloat16, enabled=self.medio)

    def rasgos(self, x):
        """x: [n, 3, h, w] en 0..255 → los rasgos de cada fotograma, listos para la memoria de cada sesión."""
        t = F.interpolate(x / 255, (LADO_SAM, LADO_SAM), mode='bilinear', antialias=self.disp != 'mps', align_corners=False)
        t = (t - t.new_tensor([.485, .456, .406]).view(1, 3, 1, 1)) / t.new_tensor([.229, .224, .225]).view(1, 3, 1, 1)
        with self.precision():
            o = self.modelo.get_image_features(t, return_dict=True)
        pos = [p if p.shape[1] == len(x) else p[:, :1].expand(-1, len(x), -1) for p in o.fpn_position_encoding]
        return [{'vision_feats': [f[:, j:j + 1] for f in o.fpn_hidden_states], 'vision_pos_embeds': [p[:, j:j + 1] for p in pos]}
                for j in range(len(x))]


class Seguida:
    """Una persona seguida por SAM en una zona fija del cuadro."""

    def __init__(self, sam, zona, total=1 << 20):
        from transformers.models.sam2_video.modeling_sam2_video import Sam2VideoInferenceSession
        self.sam, self.zona = sam, zona
        x0, y0, x1, y1 = zona
        self.s = Sam2VideoInferenceSession(video=None, video_height=y1 - y0, video_width=x1 - x0, inference_device=sam.disp,
                                           inference_state_device=sam.disp, video_storage_device=sam.disp, dtype=torch.float32,
                                           max_vision_features_cache_size=4)
        self.s.processed_frames = _Muchos(total)         # (su num_frames reparte los punteros de memoria: con 1 divide por 0 y todo sale NaN)
        self.k = self.s.obj_id_to_idx(1)

    def pista(self, i, caja, puntos=()):
        x0, y0, x1, y1 = self.zona
        q = [(caja[0], caja[1]), (caja[2], caja[3])] + [(x, y) for x, y in puntos]
        q = [[(x - x0) * LADO_SAM / (x1 - x0), (y - y0) * LADO_SAM / (y1 - y0)] for x, y in q]
        e = [2, 3] + [1] * len(puntos)
        self.s.add_point_inputs(self.k, i, {'point_coords': torch.tensor(q, dtype=torch.float32)[None, None],
                                            'point_labels': torch.tensor(e, dtype=torch.int32)[None, None]})
        self.s.obj_with_new_inputs = [1]

    def mira(self, i, rasgos, atras=False):
        self.s.cache._vision_features = {i: rasgos}
        with self.sam.precision():
            o = self.sam.modelo(self.s, frame_idx=i, reverse=atras)
        d = self.s.output_dict_per_obj[self.k]['non_cond_frame_outputs']
        for j in [j for j in d if abs(j - i) > MEMORIA]:             # (si no, ~1,3 MB más de tarjeta por fotograma)
            del d[j]
        m = o.pred_masks[0, 0].float()
        return m if float(o.object_score_logits.ravel()[0]) > 0 else torch.full_like(m, -12.0)


class _Muchos(dict):
    """processed_frames de mentira: los fotogramas llegan de uno en uno (sus rasgos van en la caché)."""

    def __init__(self, n):
        super().__init__()
        self.n = n

    def __len__(self):
        return self.n


# ------------------------------------------------------------------ la cámara y el fondo limpio
class Referencia:
    """Los fotogramas que se ven bien desde uno de referencia: la homografía de cada uno y sus placas (una cada PASO_PLACA)."""

    def __init__(self, i, piramide, h, w, disp):
        self.ini, self.n, self.pir, self.h, self.w, self.disp = i, 0, piramide, h, w, disp
        self.H, self.sumas, self.placas, self.cuenta = {}, {}, None, None

    def alinea(self, M, im):
        """M (px de la referencia → px del cuadro) ajustada a este cuadro (Gauss-Newton de lo grueso a lo fino, solo con el fondo)."""
        error = 99.0
        for (r, wr, e), (g, wg, _e) in zip(self.pir, im):
            h, w = r.shape[-2:]
            S = np.array([[e, 0, (e - 1) / 2], [0, e, (e - 1) / 2], [0, 0, 1.0]])
            U = np.array([[1 / w, 0, -.5], [0, 1 / h, -.5], [0, 0, 1.0]])
            p = F.pad(g, (1, 1, 1, 1), mode='replicate')
            gx, gy = (p[..., 1:-1, 2:] - p[..., 1:-1, :-2]) / 2, (p[..., 2:, 1:-1] - p[..., :-2, 1:-1]) / 2
            capas = torch.cat([g, gx, gy, wg], 1)
            yn, xn = torch.meshgrid(torch.arange(h, device=self.disp) / h - .5, torch.arange(w, device=self.disp) / w - .5, indexing='ij')
            K = np.linalg.inv(S) @ M @ S @ np.linalg.inv(U)
            K /= K[2, 2]
            for _ in range(8 if e == 8 else 5):
                k = torch.tensor(K, device=self.disp, dtype=torch.float32)
                d = k[2, 0] * xn + k[2, 1] * yn + k[2, 2]
                X, Y = (k[0, 0] * xn + k[0, 1] * yn + k[0, 2]) / d, (k[1, 0] * xn + k[1, 1] * yn + k[1, 2]) / d
                z = F.grid_sample(capas, torch.stack([(2 * X + 1) / w - 1, (2 * Y + 1) / h - 1], -1)[None], align_corners=False)[0]
                q = wr[0, 0] * (z[3] > .99)
                dif = z[0] - r[0, 0]
                dif = dif - (dif * q).sum() / q.sum().clamp(min=1)
                q = q / (1 + (dif / 6) ** 2)
                a, b = z[1] / d, z[2] / d
                J = torch.stack([a * xn, a * yn, a, b * xn, b * yn, b, -(a * X + b * Y) * xn, -(a * X + b * Y) * yn]).flatten(1)
                JQ = J * q.flatten()
                t = torch.cat([JQ @ J.T, (JQ @ dif.flatten())[:, None]], 1).cpu().numpy().astype(np.float64)
                s = np.linalg.solve(t[:, :8] + np.eye(8) * 1e-3, t[:, 8])
                K.ravel()[:8] -= s
                if np.abs(s[[2, 5]]).max() < .004:
                    break
            M = S @ K @ U @ np.linalg.inv(S)
            M /= M[2, 2]
            t = torch.stack([(dif.abs() * q).sum() / q.sum().clamp(min=1), (wr[0, 0] * (z[3] > .99)).mean()]).cpu().numpy()
            error = float(t[0]) if t[1] > .04 else 99.0              # (casi todo es la persona: no hay fondo con que medir)
        return M, error

    def cabe(self, M):
        """¿Las esquinas del cuadro caen dentro del lienzo de la placa?"""
        c = np.linalg.inv(M) @ np.array([[0, self.w, 0, self.w], [0, 0, self.h, self.h], [1, 1, 1, 1.0]])
        c = c[:2] / c[2] - np.array([[0, self.w, 0, self.w], [0, 0, self.h, self.h]])
        return np.abs(c).max() < MARGEN * .95

    def suma(self, i, x, fuera):
        ch, cw = self.h + 2 * MARGEN, self.w + 2 * MARGEN
        fuera[..., :3, :] = fuera[..., -3:, :] = 0
        fuera[..., :3] = fuera[..., -3:] = 0
        z = muestra(torch.cat([x, fuera], 1), rejilla(self.H[i] @ mueve(-MARGEN, -MARGEN), ch, cw, self.h, self.w, self.disp))
        p = (z[:, 3:] > .98).float()
        z = torch.cat([z[:, :3] * p, p], 1)
        j, f = self._tramo(i)
        for b, k in ((j, 1 - f), (j + 1, f)):
            if k > .01:
                if b not in self.sumas:
                    for v in [v for v in self.sumas if v < b - 1]:
                        self.sumas[v] = self.sumas[v].cpu()
                    self.sumas[b] = torch.zeros_like(z)
                self.sumas[b] += z * k

    def _tramo(self, i):
        t = max(0.0, (i - self.ini) / PASO_PLACA - .5)
        return int(t), t - int(t)

    def cierra(self):
        """Las placas hechas: lo visto en su tramo y, donde no, lo visto en los demás; lo que nadie vio, extendido."""
        self.pir = None
        if self.n < 6 or not self.sumas:
            self.sumas = {}
            return
        total = sum(v.to(self.disp) for v in self.sumas.values())
        c = total[:, 3:]
        g = rellena(total[:, :3] / c.clamp(min=1e-6), (c > .9).float())
        self.placas = {}
        for b, v in self.sumas.items():
            v = v.to(self.disp)
            d = (v[:, :3] / v[:, 3:].clamp(min=1e-6) - g) * (v[:, 3:] > .2)
            self.placas[b] = (g + rellena(d, (v[:, 3:] / 1.5).clamp(0, 1))).clamp(0, 255).half().cpu()
        self.cuenta = (c / 4).clamp(0, 1).cpu()
        self.sumas = {}

    def placa(self, i):
        """(el fondo de ese cuadro, dónde es fondo VISTO) o None."""
        if not self.placas or i not in self.H:
            return None
        j, f = self._tramo(i)
        v = sorted(self.placas)
        a, b = (min(v, key=lambda q: abs(q - t)) for t in (j, j + 1))
        p = self.placas[a].to(self.disp).float()
        if b != a:
            p = p * (1 - f) + self.placas[b].to(self.disp).float() * f
        g = rejilla(mueve(MARGEN, MARGEN) @ np.linalg.inv(self.H[i]), self.h, self.w, self.h + 2 * MARGEN, self.w + 2 * MARGEN, self.disp)
        return muestra(p, g, 'border').clamp(0, 255), F.grid_sample(self.cuenta.to(self.disp), g, align_corners=False).clamp(0, 1)


# ------------------------------------------------------------------ el trabajo
class Toma:
    """Los fotogramas entre dos cortes."""

    def __init__(self):
        self.n, self.personas, self.logits, self.caras, self.refs, self.ref_de = 0, [], [], {}, [], {}
        self.pendientes = []


class Recorte:
    def __init__(self, sam, w, h):
        self.sam, self.w, self.h, self.disp = sam, w, h, sam.disp
        self.tomas, self.cola, self.cubre = [], [], []
        self.y, self.x = torch.meshgrid(torch.arange(h, device=self.disp).float(), torch.arange(w, device=self.disp).float(), indexing='ij')
        if self.disp == 'cuda':
            torch.cuda.reset_peak_memory_stats()

    def _tarjeta(self, arr):
        return torch.from_numpy(arr).to(self.disp).permute(2, 0, 1)[None].float()

    # ---- 1.ª vuelta
    def mira(self, arr, corte, cuerpos, caras, puntos=None, forma=None):
        if corte or not self.tomas:
            self._vacia()
            self.tomas.append(Toma())
        t = self.tomas[-1]
        if caras:
            t.caras[t.n + len(self.cola)] = [[c[0] * self.w, c[1] * self.h, c[2] * self.w, c[3] * self.h] for c in caras]
        self.cola.append((arr, cuerpos, puntos, forma))
        if len(self.cola) >= self.sam.lote:
            self._vacia()

    def _vacia(self):
        if not self.cola:
            return
        t, cola, self.cola = self.tomas[-1], self.cola, []
        xs = torch.cat([self._tarjeta(c[0]) for c in cola])
        for j, r in enumerate(self.sam.rasgos(xs)):
            i, (arr, cuerpos, puntos, forma) = t.n, cola[j]
            habia = bool(t.personas)
            m = [p.mira(i, r) for p in t.personas]
            for caja, dentro in self._nuevas(cuerpos, m, puntos):
                p = Seguida(self.sam, (0, 0, self.w, self.h))
                p.pista(i, caja, dentro)
                m.append(p.mira(i, r))
                t.personas.append(p)
            t.logits.append(self._guarda(m))
            t.n += 1
            if forma and m:
                self._comprueba(torch.stack(m).amax(0) > 0, forma)
            if not t.personas:
                t.pendientes.append(arr)
                if len(t.pendientes) > PENDIENTES:
                    t.pendientes.pop(0)
                continue
            if not habia and t.pendientes:
                self._hacia_atras(t, i)
            self._camara(t, i, xs[j:j + 1])

    def _comprueba(self, m, forma):
        """Cuánto de la silueta de MODNet cubre SAM en este cuadro."""
        f = torch.from_numpy(np.unpackbits(np.frombuffer(bytes.fromhex(forma), np.uint8)).reshape(64, 64)).to(self.disp) > 0
        if int(f.sum()) > 40:
            self.cubre.append(float((F.adaptive_avg_pool2d(m[None, None].float(), 64)[0, 0] > .3)[f].float().mean()))

    def _nuevas(self, cuerpos, m, puntos=None):
        """Las personas detectadas que aún no sigue nadie (la caja, casi sin nada marcado dentro)."""
        if not cuerpos:
            return []
        cajas = [[max(0, c[0]) * self.w, max(0, c[1]) * self.h, min(1, c[2]) * self.w, min(1, c[3]) * self.h] for c in cuerpos]
        area = [(c[2] - c[0]) * (c[3] - c[1]) for c in cajas]
        orden = sorted(range(len(cajas)), key=lambda j: -area[j])
        u = torch.stack(m).amax(0) > 0 if m else None
        fuera, puestas = [], []
        for j in orden:
            c = cajas[j]
            if len(m) + len(fuera) >= MAX_PERSONAS or area[j] < max(.015 * self.w * self.h, .12 * area[orden[0]]):
                break
            if any(_encima(c, o) > .6 for o in puestas):
                continue
            if u is not None:
                ex, ey = LADO_LOGIT / self.w, LADO_LOGIT / self.h
                z = u[int(c[1] * ey):max(int(c[1] * ey) + 1, int(c[3] * ey)), int(c[0] * ex):max(int(c[0] * ex) + 1, int(c[2] * ex))]
                if float(z.float().mean()) > .2:
                    continue
            fuera.append((c, [(x * self.w, y * self.h) for x, y in puntos[j]] if puntos else []))
            puestas.append(c)
        return fuera

    @staticmethod
    def _guarda(m):
        return [(v.clamp(-12, 12) * 10).round().to(torch.int8).cpu().numpy() for v in m]

    def _hacia_atras(self, t, i):
        """La persona no se detectó hasta el fotograma i: SAM la sigue hacia atrás por los que esperaban."""
        n = len(t.pendientes)
        for a in range(n, 0, -self.sam.lote):
            de = max(0, a - self.sam.lote)
            xs = torch.cat([self._tarjeta(v) for v in t.pendientes[de:a]])
            r = self.sam.rasgos(xs)
            for j in range(a - 1, de - 1, -1):
                t.logits[i - n + j] = self._guarda([p.mira(i - n + j, r[j - de], True) for p in t.personas])
        for j, v in enumerate(t.pendientes):
            self._camara(t, i - n + j, self._tarjeta(v))
        t.pendientes = []

    def _sube(self, m, zona):
        """Los logits de una zona al tamaño del cuadro (lo de fuera, −12)."""
        x0, y0, x1, y1 = zona
        if not isinstance(m, torch.Tensor):
            m = torch.from_numpy(m).to(self.disp).float() / 10
        r = torch.full((1, 1, self.h, self.w), -12.0, device=self.disp)
        r[..., y0:y1, x0:x1] = F.interpolate(m[None, None], (y1 - y0, x1 - x0), mode='bicubic', align_corners=False).clamp(-12, 12)
        return r

    def _todas(self, t, i):
        v = t.logits[i]
        return self._sube(np.max(v, 0) if v else np.full((8, 8), -120, np.int8), (0, 0, self.w, self.h))

    def _camara(self, t, i, x):
        fuera = 1 - crece((self._todas(t, i) > -1.5).float(), 12)
        g = (x * x.new_tensor([.299, .587, .114]).view(1, 3, 1, 1)).sum(1, keepdim=True)
        w = mengua(fuera, 5)
        w[..., :4, :] = w[..., -4:, :] = 0
        w[..., :4] = w[..., -4:] = 0
        im = [(F.avg_pool2d(g, e), -F.max_pool2d(-w, e), e) for e in (8, 4, 2)]
        r = t.refs[-1] if t.refs else None
        if r is not None:
            M, error = r.alinea(r.H[i - 1] if i - 1 in r.H else np.eye(3), im)
            if error > ERROR_CAMARA or not np.isfinite(M).all() or not r.cabe(M):
                r.pir = None
                r = None
        if r is None:
            r, M = Referencia(i, im, self.h, self.w, self.disp), np.eye(3)
            t.refs.append(r)
        r.H[i] = M
        r.n += 1
        t.ref_de[i] = r
        if r.n % 2:
            r.suma(i, x, fuera)

    def fin_mira(self):
        self._vacia()
        for t in self.tomas:
            t.personas_n, t.personas, t.pendientes = len(t.personas), [], []
            for r in t.refs:
                r.cierra()
        return max([t.personas_n for t in self.tomas] or [0])

    # ---- 2.ª vuelta
    def empieza_saca(self):
        self.ti, self.i, self.cerca, self.hechos = 0, 0, {}, 0
        self._prepara()

    def _prepara(self):
        """La zona de arriba de la(s) persona(s) de esta toma, para que SAM las vea más grandes."""
        t = self.tomas[self.ti] if self.ti < len(self.tomas) else None
        self.fina, self.finas = None, None
        if t is None or not t.personas_n:
            return
        u = np.zeros((LADO_LOGIT, LADO_LOGIT), bool)
        for v in t.logits:
            if v:
                u |= np.max(v, 0) > 0
        ys, xs = np.nonzero(u)
        if not len(ys):
            return
        ex, ey = self.w / LADO_LOGIT, self.h / LADO_LOGIT
        x0, x1, y0, y1 = xs.min() * ex, (xs.max() + 1) * ex, ys.min() * ey, (ys.max() + 1) * ey
        mx, my = .08 * (x1 - x0) + 12, .05 * (y1 - y0) + 12
        x0, x1, y0, y1 = max(0, x0 - mx), min(self.w, x1 + mx), max(0, y0 - my), min(self.h, y1 + my)
        y1 = min(y1, y0 + max(1.05 * (x1 - x0), .3 * (y1 - y0)))
        z = tuple(int(v) for v in (x0, y0, x1, y1))
        if (z[2] - z[0]) * (z[3] - z[1]) < .72 * self.w * self.h and z[2] - z[0] > 64 and z[3] - z[1] > 64:
            self.fina, self.finas = z, [None] * t.personas_n

    def saca(self, arr):
        """Un fotograma → los RGBA que ya están listos (van un fotograma por detrás)."""
        salen = []
        self.cola.append(arr)
        t = self.tomas[self.ti]
        if len(self.cola) >= min(self.sam.lote, t.n - self.i):
            salen = self._saca_lote()
        return salen

    def _saca_lote(self):
        t, cola, self.cola, salen = self.tomas[self.ti], self.cola, [], []
        xs = torch.cat([self._tarjeta(a) for a in cola])
        rasgos = None
        if self.fina:
            x0, y0, x1, y1 = self.fina
            rasgos = self.sam.rasgos(xs[..., y0:y1, x0:x1])
        for j in range(len(cola)):
            i, x = self.i, xs[j:j + 1]
            self.cerca[i] = (x,) + (self._borde(t, i, x, self._logit(t, i, rasgos and rasgos[j])) if t.logits[i] else (None, None))
            if i:
                salen.append(self._mezcla(i - 1))
            self.cerca.pop(i - 2, None)
            self.i += 1
        if self.i >= t.n:
            salen.append(self._mezcla(self.i - 1))
            t.refs, t.ref_de, t.logits = [], {}, []
            self.cerca, self.i = {}, 0
            self.ti += 1
            self._prepara()
        return salen

    def _logit(self, t, i, rasgos):
        base = self._todas(t, i)
        if rasgos is None:
            return base
        x0, y0, x1, y1 = self.fina
        m = []
        for k in range(len(self.finas)):
            if self.finas[k] is None and k < len(t.logits[i]):
                pr = self._sube(t.logits[i][k], (0, 0, self.w, self.h))[..., y0:y1, x0:x1] > 0
                pistas = self._pistas(pr)
                if pistas:
                    self.finas[k] = Seguida(self.sam, self.fina)
                    self.finas[k].pista(i, *pistas)
            if self.finas[k] is not None:
                m.append(self.finas[k].mira(i, rasgos))
        if not m:
            return base
        f = self._sube(torch.stack(m).amax(0), self.fina)[..., y0:y1, x0:x1]
        b = base[..., y0:y1, x0:x1]
        fm, bm = f > 0, b > 0
        if float((fm & bm).sum()) < .85 * float((fm | bm).sum()):       # (la pasada fina se fue a otra cosa: manda la del cuerpo entero)
            return base
        h, w = f.shape[-2:]
        ky, kx = torch.ones(h, device=self.disp), torch.ones(w, device=self.disp)
        if y1 < self.h:
            ky = ((h - 1 - torch.arange(h, device=self.disp)) / (.1 * h)).clamp(0, 1)
        if y0 > 0:
            ky = torch.minimum(ky, (torch.arange(h, device=self.disp) / 16.).clamp(0, 1))
        if x0 > 0:
            kx = (torch.arange(w, device=self.disp) / 16.).clamp(0, 1)
        if x1 < self.w:
            kx = torch.minimum(kx, ((w - 1 - torch.arange(w, device=self.disp)) / 16.).clamp(0, 1))
        k = ky[:, None] * kx[None]
        r = base.clone()
        r[..., y0:y1, x0:x1] = b * (1 - k) + f * k
        return r

    def _pistas(self, m):
        """(caja, puntos bien repartidos y muy dentro) de una máscara de la zona fina; None si ahí casi no hay persona."""
        m = m.float()
        dentro = sum(mengua(m, r) * p for r, p in ((4, 4), (10, 6), (20, 10), (36, 16)))
        d = F.max_pool2d(dentro, 4)[0, 0].cpu().numpy()
        ys, xs = np.nonzero(d >= 10)
        if len(ys) < 12:
            return None
        c = m[0, 0].cpu().numpy() > 0
        fy, fx = np.nonzero(c.any(1))[0], np.nonzero(c.any(0))[0]
        q = [int(np.argmax(d[ys, xs]))]
        lejos = np.hypot(ys - ys[q[0]], xs - xs[q[0]])
        for _ in range(5):
            j = int(np.argmax(np.minimum(lejos, 100) * d[ys, xs]))
            q.append(j)
            lejos = np.minimum(lejos, np.hypot(ys - ys[j], xs - xs[j]))
        x0, y0 = self.fina[:2]
        return (x0 + fx[0], y0 + fy[0], x0 + fx[-1], y0 + fy[-1]), [(x0 + 4 * xs[j] + 2, y0 + 4 * ys[j] + 2) for j in dict.fromkeys(q)]

    def _pelo(self, t, i, m):
        """Dónde puede haber pelo suelto: alrededor de cada cabeza, hasta los hombros (0..1)."""
        z = torch.zeros((1, 1, self.h, self.w), device=self.disp)
        if t.caras:
            ks = sorted(t.caras)
            a, b = max([k for k in ks if k <= i] or [ks[0]]), min([k for k in ks if k >= i] or [ks[-1]])
            f = 0.0 if a == b else (i - a) / (b - a)
            cajas = []
            for c in t.caras[a]:
                o = min(t.caras[b], key=lambda o: abs(o[0] + o[2] - c[0] - c[2]) + abs(o[1] + o[3] - c[1] - c[3]))
                cerca = abs(o[0] + o[2] - c[0] - c[2]) < 2.5 * (c[2] - c[0])
                cajas.append([u * (1 - f) + v * f for u, v in zip(c, o)] if cerca else c)
        else:                                                      # (de espaldas: lo de arriba de la silueta)
            filas = torch.nonzero(m[0, 0].amax(1) > 0).flatten()
            if not len(filas):
                return z
            y0, y1 = int(filas[0]), int(filas[-1])
            col = torch.nonzero(m[0, 0, y0:y0 + max(2, (y1 - y0) // 10)].amax(0) > 0).flatten()
            a = .11 * (y1 - y0)
            cx = float(col.float().mean())
            cajas = [[cx - .4 * a, y0 + .3 * a, cx + .4 * a, y0 + 1.3 * a]]
        for x0, y0, x1, y1 in cajas:
            a, cx = y1 - y0, (x0 + x1) / 2
            z = torch.maximum(z, (suave(y1 + 1.15 * a, y1 + .75 * a, self.y) * suave(1.35 * a, 1.05 * a, (self.x - cx).abs())
                                  * suave(y0 - 1.2 * a, y0 - .8 * a, self.y))[None, None])
        return z

    @staticmethod
    def _parecido(x, b, persona, fondo):
        """0..1: el color del fondo que hay detrás también es un color de la persona (barandilla gris, manga gris): ahí no decide el color."""
        n = 16

        def celda(v):
            q = (v / 256 * n).long().clamp(0, n - 1)
            return q[0, 0] * n * n + q[0, 1] * n + q[0, 2]
        q = celda(F.avg_pool2d(x, 2)).flatten().cpu()

        def reparto(m):
            z = torch.zeros(n ** 3).index_add_(0, q, F.avg_pool2d(m, 2).flatten().cpu())
            return F.avg_pool3d(F.pad((z / z.sum().clamp(min=1)).view(1, 1, n, n, n), (1,) * 6, mode='replicate'), 3, 1).flatten()
        p, f = reparto(persona), reparto(fondo)
        a = suave(.12, .4, p / (p + .2 * f + 1e-5)).to(b.device)
        return desenfoca(a[celda(b)][None, None], 1.5)

    @staticmethod
    def _cantos(a, a_sam, b, zona, sam, unir, e):
        """En los cantos rectos y largos del fondo (la línea de una pared, el borde de un cartel) el color no vale: dejaba rayas junto a los dedos y
        borrones en el pelo. En su franja manda el borde suave de SAM, y lo que la cruza se une solo en `unir` (dentro de la silueta y pegado al
        pelo: en otro sitio rellenaría la esquina entre la manga y el cuerpo)."""
        lb = b.mean(1, keepdim=True)
        gy, gx = (lb.roll(2, -2) - lb.roll(-2, -2)).abs(), (lb.roll(2, -1) - lb.roll(-2, -1)).abs()
        impar = lambda v: max(3, int(round(v * e)) // 2 * 2 + 1)       # noqa: E731

        def hilo(v, k, vertical, abre):
            n, p = ((k, 1), (k // 2, 0)) if vertical else ((1, k), (0, k // 2))
            mas = lambda u: F.max_pool2d(u, n, 1, p)                   # noqa: E731
            menos = lambda u: 1 - mas(1 - u)                           # noqa: E731
            return mas(menos(v)) if abre else menos(mas(v))
        for vertical, g, otro in ((True, gy, gx), (False, gx, gy)):
            largo = hilo((g > 22).float() * (g > 1.6 * otro), impar(61), not vertical, True)     # (las letras de un cartel, no)
            franja = crece(largo, impar(5))
            w = desenfoca(franja, 1.) * zona
            t = torch.where(franja > .5, torch.where(sam > .5, torch.maximum(a, a_sam), torch.minimum(a, a_sam)), a)
            t = torch.where(unir > .5, hilo(t, impar(21), vertical, False), t)
            a = a * (1 - w) + t * w
        return a

    def _borde(self, t, i, x, logit):
        """(alfa, color recto y limpio) de un fotograma."""
        e = self.h * self.w / (1080 * 1920.)                           # (los radios están medidos a 1080 × 1920)
        e = max(.5, e ** .5)
        px = lambda v: max(1, int(round(v * e)))                       # noqa: E731
        m = (logit > 0).float()
        pelo = self._pelo(t, i, m)
        seguro = 1 - crece(m, px(22))
        r = t.ref_de.get(i)
        placa = r.placa(i) if r is not None else None
        if placa is None:                                              # (cámara que no se deja seguir: el fondo de al lado, extendido)
            b = rellena(x, seguro)
            visto = torch.zeros_like(m)
        else:
            b, visto = placa
            w = F.avg_pool2d(seguro, 4)
            d = F.avg_pool2d((x - b).clamp(-40, 40) * seguro, 4) / w.clamp(min=1e-3)
            d = desenfoca(rellena(d, (w > .9).float()), 2.)            # (la luz de ESTE fotograma)
            b = (b + F.interpolate(d, (self.h, self.w), mode='bilinear', align_corners=False)).clamp(0, 255)
        xs = desenfoca(x, .6)
        lb = b.mean(1, keepdim=True)
        canto = F.max_pool2d((lb - lb.roll(1, -1)).abs() + (lb - lb.roll(1, -2)).abs(), 3, 1, 1)
        parecido = self._parecido(x, b, mengua(m, px(7)), 1 - crece(m, px(10)))

        def mezcla(f0):
            fb = f0 - b
            den = (fb * fb).sum(1, keepdim=True)
            a = ((x_ := xs - b) * fb).sum(1, keepdim=True) / den.clamp(min=1)
            return a, den.sqrt(), ((x_ - a.clamp(0, 1) * fb) ** 2).sum(1, keepdim=True).sqrt()
        # los huecos que SAM tapa (entre los dedos, entre el brazo y el cuerpo): fondo YA visto, igual al de la placa y cerca del contorno
        ac, den, res = mezcla(rellena(x, mengua(m, px(7))))
        hueco = ((parecido < .3) & (ac < .4) & (den > 62) & (visto > .5) & (canto < 30)).float() * (1 - mengua(m, px(30)))
        m2 = m * (1 - crece(mengua(hueco, 2), 2))
        contorno = torch.maximum(crece(m, px(3)), crece(m, px(16)) * (pelo > .5))
        dentro = mengua(m2, px(3))
        dentro = torch.minimum(dentro, torch.where(pelo > .5, mengua(m2, px(8)), dentro))
        f0 = rellena(x, dentro)
        ac, den, res = mezcla(f0)
        fia = (suave(30, 75, den) * (1 - suave(40, 90, desenfoca(res, 1.))) * (1 - .55 * suave(18, 50, canto) * (1 - pelo))
               * (.35 + .65 * visto) * (1 - .9 * parecido))            # cuánto se fía uno del color
        a_sam = desenfoca(m2, 1.1 * e)
        lejos = 1 - crece(m2, 2)                                       # (fuera, el color cuenta si pasa del error de un canto del fondo mal
        duda = F.max_pool2d(canto, 5, 1, 2) / den.clamp(min=40) * lejos          # alineado: las letras de un cartel dejaban migas en el pelo)
        a_col = ((ac - .13 - .8 * duda) / .72).clamp(0, 1)
        a_col = torch.where(pelo > .5, a_col, a_col * (1 - .9 * suave(14, 34, canto) * lejos))
        a = torch.maximum((a_sam * (1 - fia) + a_col * fia) * desenfoca(contorno, 1.), dentro)
        # más allá del contorno el color solo AÑADE algo unido a la persona (dedos movidos, una etiqueta, mechones)
        if placa is not None:
            lejos = crece(m, px(26)) * (1 - contorno)
            dif = ((x - b) ** 2).sum(1, keepdim=True).sqrt()
            vale = crece(mengua(((a_col > .2) & (dif > 42) & (fia > .6) & (res < 32)).float(), 1), 1) * lejos
            s = contorno * (a > .35)
            for _ in range(px(6)):
                s = torch.maximum(s, crece(s, 4) * vale)
            a = torch.where(lejos * s > .5, a_col, a)
        a = torch.where(pelo > .5, a, .55 * a + .45 * desenfoca(a, .9))
        a = torch.maximum(self._cantos(a, a_sam, b, (1 - crece(dentro, 1)) * crece(m, px(26)), m2, torch.maximum(m2, pelo * crece(m, px(9))), e), dentro)
        # el color sin el del fondo
        f0 = rellena(x, mengua(m2, px(5)))
        af = torch.minimum(a, 1 - (1 - ac.clamp(0, 1)) * fia)
        c = f0 + (x + (1 - af) * (f0 - b) - f0).clamp(-85, 85).clamp(-(25 + 60 * a), 25 + 60 * a)
        fb = b - f0
        q = ((c - f0) * fb).sum(1, keepdim=True) / (fb * fb).sum(1, keepdim=True).clamp(min=1)
        k = torch.maximum(1 - mengua(m2, px(7)), suave(.15, .3, q) * visto * (1 - mengua(m, px(30)))) * suave(40, 90, den) * (1 - parecido)
        c = c - q.clamp(min=0) * fb * k                                # (fuera el reflejo del fondo en el borde)
        return a, torch.where((a > .985) & (k < .01), x, c).clamp(0, 255)

    def _mezcla(self, i):
        """El alfa de i con el de sus vecinos donde la imagen no se movió (sin temblor y sin estela) → RGBA uint8."""
        x, a, c = self.cerca[i]
        self.hechos += 1
        if a is None:
            return np.zeros((self.h, self.w, 4), np.uint8)
        n, p, g = a.clone(), torch.ones_like(a), desenfoca(x, 1.2)
        for v in (i - 1, i + 1):
            o = self.cerca.get(v)
            if o is not None and o[1] is not None:
                k = .8 * (1 - suave(5, 14, (desenfoca(o[0], 1.2) - g).abs().amax(1, keepdim=True)))
                n, p = n + o[1] * k, p + k
        a = n / p
        c = c * (a > .002)
        return (torch.cat([c, a * 255], 1)[0].permute(1, 2, 0) + .5).clamp(0, 255).byte().cpu().numpy()


def _encima(a, b):
    x, y = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0, x) * max(0, y) / max(1.0, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))


# ------------------------------------------------------------------ el servidor
_ACTIVO = {'t': time.time(), 'trabajando': False}


def _dormilon(segundos):
    """Sin encargos en ese tiempo, fuera: la tarjeta es de Resolve."""
    while True:
        time.sleep(2)
        if not _ACTIVO['trabajando'] and time.time() - _ACTIVO['t'] > segundos:
            os._exit(0)


def servidor(inactivo):
    entra, sale = sys.stdin.buffer, os.fdopen(os.dup(sys.stdout.fileno()), 'wb')
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())                  # (nadie más escribe en stdout: ahí van los fotogramas)
    _cargar_torch()
    sam = Sam()
    _ACTIVO['t'] = time.time()
    threading.Thread(target=_dormilon, args=(inactivo,), daemon=True).start()

    def responde(d, datos=None):
        sale.write((json.dumps(d) + '\n').encode())
        if datos is not None:
            sale.write(datos.data)
        sale.flush()
    responde({'lista': sam.disp, 'lote': sam.lote})
    r = None

    def fotograma():
        b = bytearray(r.w * r.h * 3)
        v, n = memoryview(b), 0
        while n < len(b):
            k = entra.readinto(v[n:])
            if not k:
                raise EOFError
            n += k
        return np.frombuffer(b, np.uint8).reshape(r.h, r.w, 3)
    for linea in iter(entra.readline, b''):
        _ACTIVO['trabajando'] = True
        try:
            o = json.loads(linea)
            op = o['op']
            if op == 'salir':
                break
            if op == 'abre':
                r = Recorte(sam, int(o['w']), int(o['h']))
                responde({'ok': True})
            elif op == 'mira':
                r.mira(fotograma(), o.get('corte'), o.get('cuerpos'), o.get('caras'), o.get('puntos'), o.get('forma'))
            elif op == 'fin_mira':
                n = r.fin_mira()
                r.empieza_saca()
                responde({'ok': True, 'personas': n, 'cubre': [float(np.median(r.cubre)), min(r.cubre)] if r.cubre else None,
                          'vram': round(torch.cuda.max_memory_allocated() / 2 ** 30, 2) if sam.disp == 'cuda' else 0})
            elif op == 'saca':
                for im in r.saca(fotograma()):
                    responde({'n': r.hechos}, np.ascontiguousarray(im))
            elif op == 'fin_saca':
                responde({'fin': r.hechos, 'vram': round(torch.cuda.max_memory_allocated() / 2 ** 30, 2) if sam.disp == 'cuda' else 0})
                r = None
                if sam.disp == 'cuda':
                    torch.cuda.empty_cache()
        except EOFError:
            break
        except Exception as e:                                         # (a mitad de un encargo ya no se sabe qué viene detrás: fuera)
            import traceback
            traceback.print_exc()
            responde({'error': f'{type(e).__name__}: {e}'[:300]})
            break
        finally:
            _ACTIVO.update(t=time.time(), trabajando=r is not None)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--servidor', action='store_true')
    ap.add_argument('--inactivo', type=int, default=45)
    ap.add_argument('--descargar', action='store_true')
    a = ap.parse_args()
    aqui = os.path.dirname(os.path.abspath(__file__))                  # (el Python embebido no pone la carpeta del script en sys.path)
    if aqui not in sys.path:
        sys.path.insert(0, aqui)
    from motor_texto import vigilar_padre
    vigilar_padre()                                                    # (programa cerrado = motor cerrado)
    if a.descargar:
        from descargas_ia import descargar_repo
        descargar_repo(REPO, lambda texto: print(f'ESTADO|{texto}', flush=True), saltar=SALTAR)
        print('LISTO|' + REPO, flush=True)
    elif a.servidor:
        servidor(a.inactivo)


if __name__ == '__main__':
    main()
