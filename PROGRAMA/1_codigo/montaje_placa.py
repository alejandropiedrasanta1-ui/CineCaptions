# CineCaptions · By Cinema Productions
# 1_codigo/montaje_placa.py — el fondo REAL sin la persona, sacado del propio vídeo (para el montaje por planos).
"""placa(medios, carpeta) mira los cuadros ya sacados por montaje_medios y, si la cámara está quieta o se mueve poco, junta lo que se ve del fondo cuando ella no
lo tapa. Deja `placa.png` (alfa = ahí sí se ha visto) y, por cuadro, cómo se coloca y cuánto cambia la luz: medios['placa'] y medios['placa_m'].
La tarjeta (remotion/src/montaje/recorte_gpu.ts) lo usa para poner detrás de ella el fondo de verdad y para quitar de la máscara lo que es igual que el fondo
(los trozos que MODNet deja junto a las manos). Si no se puede, devuelve los mismos medios y todo sale como antes. Solo numpy y PIL: ni modelos ni tarjeta."""
import time
from concurrent.futures.thread import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import archivos_seguros

LADO = 540                      # px de ancho con los que se mide el movimiento
CASILLA = 96                    # px de cada trozo que se sigue
JUNTAR = 44                     # cuadros que hacen la placa
VERSION = 1


def _vent(n):
    h = np.hanning(n + 2)[1:-1]
    return np.outer(h, h)


def _onda(a, v):
    return np.fft.rfft2((a - a.mean()) * v)


def _corre(A, b, v):
    """(dx, dy, seguridad): cuánto hay que mover `b` para que caiga sobre `a` (A = _onda(a)), por correlación de fase con fracción de píxel."""
    R = A * np.conj(_onda(b, v))
    m = np.abs(R)
    q = m + 1e-3 * m.max() + 1e-9
    c = np.fft.irfft2(R / q, s=b.shape)
    tope = float((m / q).mean())                                             # (lo que daría consigo misma: así la seguridad va de 0 a 1 también en un fondo liso)
    y, x = np.unravel_index(int(c.argmax()), c.shape)
    h, w = c.shape

    def fina(m, p, q):
        d = m - 2 * p + q
        return 0.0 if abs(d) < 1e-12 else float(np.clip(0.5 * (m - q) / d, -0.5, 0.5))
    fy, fx = fina(c[y - 1, x], c[y, x], c[(y + 1) % h, x]), fina(c[y, x - 1], c[y, x], c[y, (x + 1) % w])
    return (x + fx + w / 2) % w - w / 2, (y + fy + h / 2) % h - h / 2, float(c[y, x]) / max(tope, 1e-9)


def _semejanza(P, Q, w):
    """[a, b, tx, ty] que lleva P a Q (giro, escala y sitio), sin hacer caso a los puntos que no van con los demás. → (parámetros, cuántos van bien)"""
    n = len(P)
    M = np.zeros((2 * n, 4))
    M[0::2] = np.stack([P[:, 0], -P[:, 1], np.ones(n), np.zeros(n)], 1)
    M[1::2] = np.stack([P[:, 1], P[:, 0], np.zeros(n), np.ones(n)], 1)
    y, k = Q.reshape(-1), np.asarray(w, float).copy()
    s = np.array([1.0, 0.0, *np.median(Q - P, 0)])
    for _ in range(12):
        r = np.linalg.norm((M @ s - y).reshape(-1, 2), axis=1)
        k = w / (1 + (r / 0.6) ** 2) ** 2
        c = np.repeat(np.sqrt(k), 2)[:, None]
        s = np.linalg.lstsq(np.vstack([M * c, np.diag([30.0, 30.0, 0.0, 0.0])]), np.concatenate([y * c[:, 0], [30.0, 0.0, 0.0, 0.0]]), rcond=None)[0]     # (sin pruebas, ni gira ni se acerca)
    return s, int((r < 1.0).sum())


def _rellena(rgb, peso):
    """Los huecos, con lo de alrededor (bajar y subir por mitades)."""
    from PIL import Image
    if min(rgb.shape[:2]) <= 2 or peso.min() > 0:
        return np.where(peso[..., None] > 0, rgb, (rgb * peso[..., None]).sum((0, 1)) / max(1e-6, peso.sum()))
    h, w = rgb.shape[:2]
    H, W = h + h % 2, w + w % 2
    p = np.pad(peso, ((0, H - h), (0, W - w)), mode='edge')
    c = np.pad(rgb, ((0, H - h), (0, W - w), (0, 0)), mode='edge') * p[..., None]
    p2, c2 = p.reshape(H // 2, 2, W // 2, 2).sum((1, 3)), c.reshape(H // 2, 2, W // 2, 2, 3).sum((1, 3))
    baja = _rellena(c2 / np.maximum(p2, 1e-6)[..., None], np.minimum(1.0, p2))
    sube = np.stack([np.asarray(Image.fromarray(baja[..., k].astype(np.float32)).resize((W, H), Image.BILINEAR)) for k in range(3)], -1)[:h, :w]
    return rgb * peso[..., None] + sube * (1 - peso[..., None])


def medir(leer, alfa, n, W, H):
    """El movimiento de cada cuadro respecto al del medio: matrices 2×3 (px de LADO de ancho) o None. → (matrices, cuadros a un tercio, máscaras a un tercio, medida).
    Va cuadro a cuadro: de cada uno solo se guarda su versión pequeña (un minuto de vídeo entero serían 7 GB)."""
    w, h = LADO, round(LADO * H / W)

    def abre(i):
        g, a = leer(i, (w, h)), alfa(i, (w, h))
        return g, a, g.astype(np.float32).mean(-1), a > 12
    chico = lambda g, t: np.where(t, g[~t].mean() if (~t).any() else 0, g)[::4, ::4]
    _g, _a, gref, tref = abre(n // 2)
    vg = np.outer(np.hanning(gref[::4, ::4].shape[0]), np.hanning(gref[::4, ::4].shape[1])).astype(np.float32)
    base, v = _onda(chico(gref, tref), vg), _vent(CASILLA).astype(np.float32)
    casillas = [(x, y) for y in range(8, h - CASILLA - 8, CASILLA * 2 // 3) for x in range(8, w - CASILLA - 8, CASILLA * 2 // 3)
                if tref[y:y + CASILLA, x:x + CASILLA].mean() < 0.02 and gref[y:y + CASILLA, x:x + CASILLA].std() > 5]
    casillas = sorted(casillas, key=lambda q: -float(gref[q[1]:q[1] + CASILLA, q[0]:q[0] + CASILLA].std()))[:24]      # (las de más detalle: con esas sobra)
    ondas = [_onda(gref[y:y + CASILLA, x:x + CASILLA], v) for x, y in casillas]
    Ms, G, A = [None] * n, [None] * n, [None] * n

    def uno(i):
        g, a, gris, tapa = abre(i)
        G[i], A[i] = g[1::3, 1::3].copy(), a[1::3, 1::3].copy()
        gx, gy, _ = _corre(base, chico(gris, tapa), vg)
        gx, gy = round(gx * 4), round(gy * 4)                                 # (a ojo, para que cada casilla mire donde toca)
        P, Q, k = [], [], []
        for (x, y), onda in zip(casillas, ondas):
            x2, y2 = x - gx, y - gy
            if x2 < 0 or y2 < 0 or x2 + CASILLA > w or y2 + CASILLA > h or tapa[y2:y2 + CASILLA, x2:x2 + CASILLA].mean() > 0.02:
                continue
            dx, dy, s = _corre(onda, gris[y2:y2 + CASILLA, x2:x2 + CASILLA], v)
            if s > 0.30 and abs(dx) < 20 and abs(dy) < 20:
                P.append((x2 + CASILLA / 2, y2 + CASILLA / 2))
                Q.append((x + CASILLA / 2 + dx, y + CASILLA / 2 + dy))
                k.append(s)
        if len(P) < 5:
            return
        s, bien = _semejanza(np.array(P), np.array(Q), np.array(k))
        if bien < max(4, 0.4 * len(P)) or abs(np.hypot(s[0], s[1]) - 1) > 0.12:
            return
        Ms[i] = np.array([[s[0], -s[1], s[2]], [s[1], s[0], s[3]]])
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(uno, range(n)))
    return Ms, G, A, (w, h)


def _lleva(im, M, tam, de, modo):
    """`im` colocada en la placa: M va del cuadro a la placa, en px de `de`."""
    from PIL import Image
    k = tam[0] / de[0]
    I = np.linalg.inv(np.vstack([M * [[1, 1, k], [1, 1, k]], [0, 0, 1]]))
    c = I @ np.array([[1, 0, 0.5], [0, 1, 0.5], [0, 0, 1]]) - np.array([[0, 0, 0.5], [0, 0, 0.5], [0, 0, 0]])
    return im.transform(tam, Image.AFFINE, tuple(c[:2].reshape(-1)), modo, fillcolor=0)


def _montar(leer_im, alfa_im, Ms, n, W, H, de):
    from PIL import Image, ImageFilter
    valen = [i for i in range(n) if Ms[i] is not None]
    usa = [valen[j] for j in np.unique(np.linspace(0, len(valen) - 1, min(JUNTAR, len(valen))).round().astype(int))]

    def uno(i):
        a = alfa_im(i).resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.MaxFilter(9)).resize((W, H), Image.BILINEAR)      # (con margen: el borde de ella no es fondo)
        dentro = _lleva(Image.new('L', (W, H), 255), Ms[i], (W, H), de, Image.NEAREST)
        t = np.asarray(_lleva(a, Ms[i], (W, H), de, Image.BILINEAR))
        return np.asarray(_lleva(leer_im(i), Ms[i], (W, H), de, Image.BICUBIC)), (t < 8) & (np.asarray(dentro) > 0)
    with ThreadPoolExecutor(6) as ex:
        X = list(ex.map(uno, usa))
    # la mediana, a media resolución; y a tamaño completo, la media de los que se le parecen (igual de limpia y mucho más rápida que ordenar 44 cuadros enteros)
    C2, V2 = np.stack([x[0][1::2, 1::2] for x in X], -1), np.stack([x[1][1::2, 1::2] for x in X], -1)

    def tira(y):
        c, v = C2[y:y + 64], V2[y:y + 64]
        c = np.where(v[:, :, None], c, 255).astype(np.uint8)
        c.sort(-1)
        m = np.maximum(1, v.sum(-1))
        a, b = (np.take_along_axis(c, np.broadcast_to(q[..., None, None], (*c.shape[:3], 1)), -1)[..., 0].astype(np.int16) for q in ((m - 1) // 2, m // 2))
        return (a + b) // 2
    with ThreadPoolExecutor(6) as ex:
        med = np.concatenate(list(ex.map(tira, range(0, C2.shape[0], 64))))
        med = np.asarray(Image.fromarray(med.astype(np.uint8)).resize((W, H), Image.BILINEAR), np.int16)

        def suma(y):
            m, t, k = med[y:y + 160], np.zeros((min(160, H - y), W, 3), np.float32), np.zeros((min(160, H - y), W), np.float32)
            for c, v in X:
                c = c[y:y + 160].astype(np.int16)
                w = (v[y:y + 160] & (np.abs(c - m).max(-1) < 26)).astype(np.float32)
                t += c * w[..., None]
                k += w
            return np.where(k[..., None] > 0, t / np.maximum(k, 1)[..., None], m), k
        r = list(ex.map(suma, range(0, H, 160)))
    sal, cuantos = np.concatenate([x[0] for x in r]), sum(x[1].astype(np.uint8) for x in X)
    visto = cuantos >= max(2, round(0.06 * len(usa)))
    return sal, visto


def placa(medios, carpeta, avisar=None):
    """→ medios, con 'placa' y 'placa_m' si se pudo. No lanza nunca."""
    try:
        return _placa(medios, Path(carpeta)) or medios
    except Exception:
        import registro
        registro.excepcion('el fondo sin la persona', 'montaje')
        return medios


def _placa(medios, dir_):
    from PIL import Image
    n, W, H = medios['total'], medios['ancho'], medios['alto']
    if not medios.get('persona_vista') or not medios.get('crudo') or n < 12 or medios.get('placa'):
        return None
    hecho = dir_ / 'placa.json'
    d = archivos_seguros.leer_json(hecho, {})
    marca = [VERSION, n, W, H, medios['tiempos'][0], medios['tiempos'][-1]]
    if d.get('marca') != marca:
        im = lambda i: Image.open(dir_ / 'cuadros' / f'{i:04d}.jpg').convert('RGB')
        al = lambda i: Image.open(dir_ / 'alfa' / f'{i:04d}.png').convert('L')

        def leer(i, tam):
            x = Image.open(dir_ / 'cuadros' / f'{i:04d}.jpg')
            x.draft('RGB', tam)
            return np.asarray(x.convert('RGB').resize(tam, Image.BILINEAR))
        t0 = time.time()
        Ms, G, A, de = medir(leer, lambda i, tam: np.asarray(al(i).resize(tam, Image.BILINEAR)), n, W, H)
        buenos = sum(m is not None for m in Ms)
        d = {'marca': marca, 'm': None, 'por': ''}
        if buenos < 0.7 * n:
            d['por'] = f'la cámara se mueve o no hay de dónde agarrarse ({buenos} de {n} cuadros)'
        else:
            rgb, visto = _montar(im, al, Ms, n, W, H, de)
            lleno = _rellena(rgb, visto.astype(np.float32))
            chica = Image.fromarray(np.clip(lleno + 0.5, 0, 255).astype(np.uint8))
            tercio = (G[0].shape[1], G[0].shape[0])
            v2 = np.asarray(Image.fromarray(visto.astype(np.uint8) * 255).resize(tercio, Image.BILINEAR)) > 250
            c2 = np.asarray(chica.resize(tercio, Image.BOX), np.float32)

            def fila(i):
                if Ms[i] is None:
                    return None, None
                x = np.asarray(_lleva(Image.fromarray(G[i]), Ms[i], tercio, de, Image.BILINEAR), np.float32)
                t = np.asarray(_lleva(Image.fromarray(255 - A[i]), Ms[i], tercio, de, Image.BILINEAR)) > 245
                q = t & v2
                if q.sum() < 250:
                    return None, None
                x, y = x[q], c2[q]
                luz = np.clip(np.median((x + 4) / (y + 4), 0), 0.75, 1.33)
                (a, b, tx), (c, e, ty), (w, h) = Ms[i][0], Ms[i][1], de       # de px a uv, con la v hacia arriba (así llegan las texturas)
                return [round(float(z), 6) for z in (a, -b * h / w, (tx + b * h) / w, -c * w / h, e, 1 - e - ty / h, *luz)], float(np.abs(x - y * luz).mean())
            with ThreadPoolExecutor(6) as ex:
                r = list(ex.map(fila, range(n)))
            filas, restos = [x[0] for x in r], [x[1] for x in r if x[1] is not None]
            d['resto'] = round(float(np.median(restos or [99])), 2)
            d['visto'] = round(float(visto.mean()), 3)
            if d['resto'] > 8.5:
                d['por'] = f"el fondo no se está quieto (cambia {d['resto']} de 255)"
            else:
                d['m'] = filas
                x = np.dstack([np.clip(lleno + 0.5, 0, 255).astype(np.uint8), visto.astype(np.uint8) * 255])
                Image.fromarray(x, 'RGBA').save(dir_ / 'placa.png', compress_level=2)
        d['segundos'] = round(time.time() - t0, 1)
        archivos_seguros.escribir_json(hecho, d)
    if not d.get('m'):
        import registro
        registro.info(f"Sin fondo limpio: {d.get('por')}.", 'montaje')
        return None
    return dict(medios, placa='placa.png', placa_m=d['m'])
