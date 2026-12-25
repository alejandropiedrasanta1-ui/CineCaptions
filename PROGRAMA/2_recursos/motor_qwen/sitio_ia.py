# CineCaptions · By Cinema Productions
# 2_recursos/motor_qwen/sitio_ia.py — dónde están los pesos de una IA (la RAM o la tarjeta), su prioridad y cuántos hilos usa.
"""
`abrir(carpeta, dtype)` monta un modelo con sus pesos abiertos en SOLO LECTURA sobre el archivo: no son memoria del programa, el sistema los suelta si le hace
falta. (from_pretrained en Windows los LEE a memoria propia: 16 GB con Gemma, medido el 2026-12-25; aparcar eso dejaría al usuario sin RAM.) `Sitio(partes, tarjeta)`
recuerda dónde están. `subir()` los copia a la tarjeta en un par de segundos y `bajar()` la deja libre al momento, sin copiar nada de vuelta. Así la IA de texto se prepara
mientras la voz usa la tarjeta y, entre un GO y el siguiente, espera aparcada en vez de arrancar de cero.

`con_prisa(dispositivo)`: en la tarjeta quien trabaja es la GPU y el procesador solo le da órdenes, desde UN hilo: con prioridad baja y el PC ocupado ese hilo se
quedaba sin turno (medido el 2026-12-25 con el PC al 100 %: ~1000 ms por paso con prioridad baja, ~220 con normal). Prioridad normal y pocos hilos: no le
quita el sitio a la interfaz. En el procesador (sin tarjeta) sí usa todos los núcleos: ahí sigue con prioridad baja, como siempre.
"""
import os
import sys


def _pesos(carpeta):
    """{nombre: tensor} de los .safetensors de `carpeta`, sin leerlos: cada tensor mira a su trozo del archivo (formato: 8 bytes con el largo de la cabecera, la
    cabecera en JSON y los datos; https://huggingface.co/docs/safetensors)."""
    import json
    import mmap
    import struct
    import warnings

    import torch
    tipos = {'BF16': torch.bfloat16, 'F16': torch.float16, 'F32': torch.float32, 'F64': torch.float64, 'I64': torch.int64, 'I32': torch.int32, 'I16': torch.int16,
             'I8': torch.int8, 'U8': torch.uint8, 'BOOL': torch.bool}
    todos = {}
    for n in sorted(os.listdir(carpeta)):
        if not n.endswith('.safetensors'):
            continue
        with open(os.path.join(carpeta, n), 'rb') as f:
            largo = struct.unpack('<Q', f.read(8))[0]
            cabecera = json.loads(f.read(largo))
            datos = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')                # («el búfer no se puede escribir»: es justo lo que se quiere)
            for nombre, d in cabecera.items():
                if nombre == '__metadata__':
                    continue
                a, b = d['data_offsets']
                tipo = tipos[d['dtype']]
                todos[nombre] = (torch.frombuffer(datos, dtype=tipo, count=(b - a) // torch.empty(0, dtype=tipo).element_size(), offset=8 + largo + a) if b > a else
                                 torch.empty(0, dtype=tipo)).reshape(d['shape'])
    return todos


def abrir(carpeta, dtype):
    """El modelo de `carpeta` con los pesos abiertos sobre su archivo, en la RAM y listo para Sitio, o None si no se puede (otro tipo de número, un formato raro…):
    entonces quien llama lo carga como siempre."""
    try:
        import transformers
        config = transformers.AutoConfig.from_pretrained(carpeta)
        clase = getattr(transformers, config.architectures[0])
        pesos = _pesos(carpeta)
        if not pesos or any(t.is_floating_point() and t.dtype != dtype for t in pesos.values()):
            return None                                    # (habría que convertirlos: serían memoria propia)
        modelo = clase.from_pretrained(None, config=config, state_dict=pesos, dtype=dtype, device_map='cpu')
        if modelo.can_generate():
            modelo.generation_config = transformers.GenerationConfig.from_pretrained(carpeta)
        return modelo.eval()
    except Exception:
        return None


class Sitio:
    def __init__(self, partes, tarjeta='cuda:0', al_bajar=None):
        self.tarjeta, self.casa, self.dentro, self.al_bajar = tarjeta, [], False, al_bajar
        vistos = set()
        for parte in partes:
            for t in list(parte.parameters()) + list(parte.buffers()):
                if id(t) not in vistos:                    # (los pesos compartidos, una sola vez)
                    vistos.add(id(t))
                    self.casa.append((t, t.data))

    def subir(self):
        if self.dentro:
            return
        import torch
        from concurrent.futures.thread import ThreadPoolExecutor

        def uno(par):
            with torch.no_grad():
                return par[0], par[1].to(self.tarjeta)
        try:
            with ThreadPoolExecutor(4) as p:               # (4 lecturas a la vez, como transformers: si el archivo aún no está en la memoria del sistema, el disco rinde más)
                for t, dato in p.map(uno, self.casa):
                    t.data = dato
            self.dentro = True
            devolver_ram()
        except BaseException:
            self.dentro = True
            self.bajar()
            raise

    def bajar(self):
        if not self.dentro:
            return
        import gc

        import torch
        for t, dato in self.casa:
            t.data = dato
        pg = sys.modules.get('pasos_grabados')
        if pg is not None:
            pg.soltar()
        if self.al_bajar:
            self.al_bajar()                                # (lo que cada modelo tenga de más en la tarjeta)
        self.dentro = False
        gc.collect()
        torch.cuda.empty_cache()

    def retiene(self):
        """Los GB de tarjeta que este proceso se queda aun aparcado: lo que torch no pudo devolver y lo que cuesta estar conectado a la tarjeta (~0,45)."""
        import torch
        return 0.45 + torch.cuda.memory_reserved() / 1024 ** 3 if torch.cuda.is_initialized() else 0.0

    def __enter__(self):
        self.subir()
        return self

    def __exit__(self, *_):
        self.bajar()


def devolver_ram():
    """Los pesos ya están en la tarjeta: las páginas del archivo que se leyeron para subirlos dejan de contar como memoria de este proceso (hasta 9 GB con Gemma) y
    vuelven al sistema, que las conserva mientras no le hagan falta (SetProcessWorkingSetSize con -1, -1). Nunca lanza."""
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        k = ctypes.WinDLL('kernel32')
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetProcessWorkingSetSize.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t]
        k.SetProcessWorkingSetSize(k.GetCurrentProcess(), ctypes.c_size_t(-1), ctypes.c_size_t(-1))
    except Exception:
        pass


_HILOS = {'todos': 0}


def con_prisa(dispositivo):
    """La prioridad y los hilos de ESTE proceso según dónde calcula (ver la cabecera). Nunca lanza."""
    en_tarjeta = str(dispositivo).startswith('cuda')
    if not en_tarjeta and str(dispositivo) != 'cpu':
        return                                             # (en una Mac, todo como estaba)
    try:
        import torch
        _HILOS['todos'] = _HILOS['todos'] or torch.get_num_threads()
        torch.set_num_threads(max(1, min(4, (os.cpu_count() or 4) // 3)) if en_tarjeta else _HILOS['todos'])
    except Exception:
        pass
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        k = ctypes.WinDLL('kernel32')
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x20 if en_tarjeta else 0x4000)       # NORMAL · BELOW_NORMAL
    except Exception:
        pass
