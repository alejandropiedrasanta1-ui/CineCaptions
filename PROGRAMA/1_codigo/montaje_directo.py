# CineCaptions · By Cinema Productions
# 1_codigo/montaje_directo.py — los cuadros del montaje, de la tarjeta al vídeo sin pasar por fotos del navegador.
"""La página de «Montaje» entrega los píxeles de cada cuadro (o de cada capa) por la conexión local y aquí se codifican según llegan, cada vídeo en su hilo y en orden.
Antes: captura del navegador → JPEG o PNG → Node → disco o tubería → volver a abrir. Con las capas, un PNG de 6480 px de ancho por cuadro.
El vídeo final llega ya en YUV 4:2:0 (entrega.ts): una matriz de alto × 3/2 filas, lista para el H.264. Las capas, en RGBA.
Solo escucha en 127.0.0.1, con una clave de un solo uso en la dirección, y no guarda nada en disco que no sea el vídeo."""
import secrets
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

COLA = 10                       # cuadros que esperan por delante: si el codificador va lento, la página espera


class Cinta:
    """Un vídeo que se escribe con cuadros que llegan desordenados. `abre()` → (contenedor, pista, alfa); `mete(o, s, rgba, alfa, n)`."""

    def __init__(self, primero, cuantos, abre, mete):
        self.sig, self.fin, self.primero, self._abre, self._mete = primero, primero + cuantos, primero, abre, mete
        self.van, self.c, self.error, self.hilo = {}, threading.Condition(), None, None

    def da(self, n, rgba):
        with self.c:
            if n < self.sig or n >= self.fin or n in self.van:                # (repetido o de más: se descarta)
                return
            if self.hilo is None:
                self.hilo = threading.Thread(target=self._corre, daemon=True, name='montaje-cinta')
                self.hilo.start()
            while n - self.sig > COLA and self.error is None:
                self.c.wait(1.0)
            if self.error:
                raise self.error
            self.van[n] = rgba
            self.c.notify_all()

    def _corre(self):
        o = None
        try:
            o, s, alfa = self._abre()
            while self.sig < self.fin:
                with self.c:
                    while self.sig not in self.van:
                        if self.error:
                            raise self.error
                        self.c.wait(1.0)
                    x = self.van.pop(self.sig)
                self._mete(o, s, x, alfa, self.sig - self.primero)
                with self.c:
                    self.sig += 1
                    self.c.notify_all()
            for p in s.encode(None):
                o.mux(p)
            o.close()
        except BaseException as e:                                            # noqa: BLE001 (se cuenta en espera())
            with self.c:
                self.error = self.error or (e if isinstance(e, Exception) else RuntimeError(str(e)))
                self.c.notify_all()
            try:
                o and o.close()
            except Exception:
                pass

    def corta(self):
        with self.c:
            self.error = self.error or RuntimeError('cortado')
            self.c.notify_all()
        if self.hilo:
            self.hilo.join(10)

    def espera(self, segundos=120):
        if self.hilo:
            self.hilo.join(segundos)
        if self.error:
            raise self.error
        if self.sig < self.fin:
            raise RuntimeError(f'faltan cuadros: van {self.sig - self.primero} de {self.fin - self.primero}')


class Recibe:
    """El buzón: with Recibe(ancho, alto, {(trozo, capa): Cinta}) as r: … r.url es lo que se le da a la página."""

    def __init__(self, W, H, cintas):
        self.W, self.H, self.cintas = W, H, cintas

    def __enter__(self):
        clave, yo = secrets.token_urlsafe(18), self

        class Buzon(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *a):
                pass

            def _di(self, codigo, texto=''):
                b = texto.encode('utf-8', 'replace')
                self.send_response(codigo)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_POST(self):
                u = urllib.parse.urlsplit(self.path)
                q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
                largo = int(self.headers.get('Content-Length') or 0)
                try:
                    _, k, trozo = u.path.split('/')
                    cinta = yo.cintas[(int(trozo), int(q.get('c', 0)))]
                    yuv = q.get('f') == 'yuv'
                    if not secrets.compare_digest(k, clave) or largo != (yo.W * yo.H * 3 // 2 if yuv else yo.W * yo.H * 4):
                        raise KeyError
                except (KeyError, ValueError):
                    self.close_connection = True
                    return self._di(404)
                b, i = bytearray(largo), 0
                v = memoryview(b)
                while i < largo:
                    n = self.rfile.readinto(v[i:])
                    if not n:
                        self.close_connection = True
                        return None
                    i += n
                x = np.frombuffer(b, np.uint8).reshape((yo.H * 3 // 2, yo.W) if yuv else (yo.H, yo.W, 4))
                try:
                    cinta.da(int(q['n']), x[::-1] if q.get('v') == '1' else x)      # (v=1: leído de la tarjeta, que empieza por abajo)
                except Exception as e:
                    return self._di(500, str(e)[:200])
                return self._di(204)

        class Casa(ThreadingHTTPServer):
            daemon_threads = True

            def handle_error(self, *a):
                pass
        self.s = Casa(('127.0.0.1', 0), Buzon)
        self.url = f'http://127.0.0.1:{self.s.server_address[1]}/{clave}'
        threading.Thread(target=self.s.serve_forever, kwargs={'poll_interval': 0.2}, daemon=True, name='montaje-buzon').start()
        return self

    def __exit__(self, tipo, *a):
        self.s.shutdown()
        self.s.server_close()
        if tipo:
            [c.corta() for c in self.cintas.values()]
