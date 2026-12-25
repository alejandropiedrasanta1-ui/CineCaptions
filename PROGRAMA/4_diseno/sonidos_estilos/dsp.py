# CineCaptions · By Cinema Productions
# 4_diseno/sonidos_estilos/dsp.py — las herramientas con las que se hacen los sonidos de los estilos y de los motions (solo numpy + PyAV).
"""Todo a 48 kHz, estéreo float (2, n). Piezas: cuerpos resonantes (suma de modos amortiguados con su excitador: un mazo blando o duro), ruido que
se mueve de banda (STFT), FM, sub con caída de tono, chispas (impulsos al azar resonados), saturación sobremuestreada, sala (convolución con una
respuesta generada: reflexiones tempranas + cola que pierde antes los agudos) y grabaciones reales recortadas. El azar es fijo por semilla."""
import math
from pathlib import Path

import numpy as np

SR = 48000
RAIZ = Path(__file__).resolve().parents[2]
REALES = RAIZ / '2_recursos' / 'sfx_library'
BIBLIO = RAIZ / '2_recursos' / 'biblioteca_sonido' / '01_SFX'


def azar(*semilla):
    import hashlib
    return np.random.default_rng(int(hashlib.sha1('|'.join(map(str, semilla)).encode()).hexdigest()[:12], 16))


def n_(s):
    return max(1, int(round(s * SR)))


def tt(dur):
    return np.arange(n_(dur)) / SR


def db(v):
    return 10 ** (v / 20.0)


def est(x):
    x = np.asarray(x, np.float64)
    return np.vstack((x, x)) if x.ndim == 1 else x


# ------------------------------------------------------------------------------------------------ filtros (biquads causales, en frecuencia)
def _biquad(tipo, f0, q, g, w):
    A, w0 = 10 ** (g / 40), 2 * math.pi * min(f0, SR * 0.49) / SR
    al, c = math.sin(w0) / (2 * q), math.cos(w0)
    if tipo == 'hp':
        b, a = ((1 + c) / 2, -(1 + c), (1 + c) / 2), (1 + al, -2 * c, 1 - al)
    elif tipo == 'lp':
        b, a = ((1 - c) / 2, 1 - c, (1 - c) / 2), (1 + al, -2 * c, 1 - al)
    elif tipo == 'bp':
        b, a = (al, 0.0, -al), (1 + al, -2 * c, 1 - al)
    elif tipo == 'pk':
        b, a = (1 + al * A, -2 * c, 1 - al * A), (1 + al / A, -2 * c, 1 - al / A)
    else:
        s, k = 2 * math.sqrt(A) * al, 1 if tipo == 'ls' else -1
        b = (A * ((A + 1) - k * (A - 1) * c + s), 2 * k * A * ((A - 1) - k * (A + 1) * c), A * ((A + 1) - k * (A - 1) * c - s))
        a = ((A + 1) + k * (A - 1) * c + s, -2 * k * ((A - 1) + k * (A + 1) * c), (A + 1) + k * (A - 1) * c - s)
    z = np.exp(-1j * w)
    return (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)


def eq(x, *bandas):
    """eq(x, ('hp', 120, .7), ('pk', 900, 1, -4), …): filtros causales (sin pre-eco en los ataques)."""
    x = est(x)
    n = x.shape[1]
    N = 1 << int(math.ceil(math.log2(n + 8192)))
    w = 2 * np.pi * np.arange(N // 2 + 1) / N
    H = np.ones(N // 2 + 1, complex)
    for b in bandas:
        H *= _biquad(b[0], b[1], b[2] if len(b) > 2 else 0.707, b[3] if len(b) > 3 else 0.0, w)
    return np.fft.irfft(np.fft.rfft(x, N, axis=1) * H, N, axis=1)[:, :n]


# ------------------------------------------------------------------------------------------------ materia
def excitador(ms, dureza=0.5, semilla=0):
    """El golpe que pone en marcha un cuerpo: medio seno (mazo) + ruido (dureza 0 = fieltro, 1 = metal)."""
    n = max(4, n_(ms / 1000))
    s = np.sin(np.pi * np.arange(n) / n) ** 1.5
    r = azar('exc', semilla).standard_normal(n) * np.hanning(n)
    y = (1 - dureza) * s + dureza * r
    return y / (np.abs(y).sum() + 1e-9)


def _apaga(n):
    """Los últimos 30 % de una capa bajan a cero: una resonancia cortada de golpe hace clic."""
    g, m = np.ones(n), max(8, int(n * 0.3))
    g[-m:] = np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    return g


def modos(fs, taus, amps, dur, exc=None, semilla=0, abre=0.0):
    """Suma de senos amortiguados. fs/taus/amps por modo; `abre`: separación estéreo de la afinación (centésimas de tono)."""
    t, r = tt(dur), azar('modos', semilla)
    y = np.zeros((2, t.size))
    for f, tau, a in zip(fs, taus, amps):
        if f >= SR * 0.45:
            continue
        for c in (0, 1):
            ff = f * 2 ** ((abre * (1 if c else -1) + r.uniform(-1, 1) * abre * 0.3) / 1200)
            y[c] += a * np.exp(-t / tau) * np.sin(2 * np.pi * ff * t + (r.uniform(0, 0.3) if c else 0))
    y = y * _apaga(t.size)
    if exc is not None:
        y = convolver(y, exc)[:, :t.size]
        y /= np.abs(y).max() + 1e-9
    return y


def convolver(x, h):
    x, h = est(x), est(h)
    n = x.shape[1] + h.shape[1] - 1
    N = 1 << int(math.ceil(math.log2(n)))
    return np.fft.irfft(np.fft.rfft(x, N, axis=1) * np.fft.rfft(h, N, axis=1), N, axis=1)[:, :n]


def sub(f0, f1, cae, tau, dur, arm=0.0):
    """Golpe grave: el tono cae de f0 a f1 (constante `cae` s) y se apaga con `tau`."""
    t = tt(dur)
    fase = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / cae)) / SR
    y = np.sin(fase) + arm * np.sin(2 * fase) + arm * 0.5 * np.sin(3 * fase)
    return est(y * np.exp(-t / tau) * np.minimum(1, t / 0.0015) * _apaga(t.size))


def ruido(dur, semilla=0, ancho=1.0):
    """Ruido blanco estéreo; ancho 0 = mono, 1 = los dos lados distintos."""
    r = azar('ruido', semilla)
    a, b = r.standard_normal(n_(dur)), r.standard_normal(n_(dur))
    m = math.sqrt(max(0.0, 1 - ancho * 0.5)), math.sqrt(ancho * 0.5)
    return np.vstack((m[0] * a + m[1] * b, m[0] * a - m[1] * b))


def curva(dur, *puntos):
    """Curva por puntos (fracción 0–1, valor) con paso suave (coseno)."""
    p = np.linspace(0, 1, n_(dur))
    xs, ys = [q[0] for q in puntos], [q[1] for q in puntos]
    k = np.clip(np.searchsorted(xs, p, 'right') - 1, 0, len(xs) - 2)
    xs, ys = np.array(xs, float), np.array(ys, float)
    u = np.clip((p - xs[k]) / np.maximum(xs[k + 1] - xs[k], 1e-9), 0, 1)
    u = (1 - np.cos(np.pi * u)) / 2
    return ys[k] + (ys[k + 1] - ys[k]) * u


def aire(dur, fc, ancho, amp, semilla=0, estereo=0.7, caida=0.0):
    """Ruido que se mueve: `fc` (Hz), `ancho` (octavas) y `amp` son curvas de n_(dur) muestras. STFT de 1024 con salto 128."""
    N, H = 1024, 128
    n = n_(dur)
    x = ruido(dur + 2 * N / SR, semilla, estereo)
    ven = np.hanning(N + 1)[:N]
    f = np.maximum(np.fft.rfftfreq(N, 1 / SR), 20.0)
    lf = np.log2(f)
    y = np.zeros((2, x.shape[1] + N))
    fc, ancho, amp = (np.broadcast_to(np.asarray(v, float), (n,)) if np.ndim(v) else np.full(n, float(v)) for v in (fc, ancho, amp))
    for i in range(0, x.shape[1] - N, H):
        c = int(np.clip(i + N // 2 - N, 0, n - 1))
        g = np.exp(-0.5 * ((lf - math.log2(max(30.0, fc[c]))) / max(0.08, ancho[c] / 2)) ** 2)
        if caida:
            g = g * (f / max(30.0, fc[c])) ** (-caida)
        y[:, i:i + N] += np.fft.irfft(np.fft.rfft(x[:, i:i + N] * ven, axis=1) * g, N, axis=1) * ven
    y = y[:, N:N + n]
    return y / (np.sqrt((y ** 2).mean()) + 1e-12) * 0.2 * amp


def chispas(dur, densidad, f0, f1, tau, semilla=0, ancho=0.8, red=0.0):
    """Chisporroteo: impulsos al azar (`densidad` por segundo: número o curva), cada uno una resonancia muy corta entre f0 y f1.
    `red` > 0: solo saltan en las crestas de la corriente (Hz)."""
    n, r = n_(dur), azar('chispas', semilla)
    dens = np.broadcast_to(np.asarray(densidad, float), (n,)) if np.ndim(densidad) else np.full(n, float(densidad))
    if red:
        dens = dens * 3.0 * np.maximum(0, np.sin(2 * np.pi * red * np.arange(n) / SR)) ** 6
    donde = np.flatnonzero(r.random(n) < dens / SR)
    y = np.zeros((2, n + n_(0.03)))
    t = tt(0.03)
    for i in donde:
        f = f0 * (f1 / f0) ** r.random()
        g = (r.random() ** 2.2) * np.exp(-t / (tau * r.uniform(0.5, 1.6))) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28))
        p = 0.5 + 0.5 * ancho * r.uniform(-1, 1)
        y[0, i:i + t.size] += g * math.sqrt(1 - p)
        y[1, i:i + t.size] += g * math.sqrt(p)
    return y[:, :n]


def zumbido(dur, f, armonicos=40, caida=1.0, impar=0.0, semilla=0, vibra=0.0):
    """Zumbido de red/transformador: armónicos de f con fase al azar (impar > 0 refuerza los impares, como un tubo de gas)."""
    t, r = tt(dur), azar('zumbido', semilla)
    fase = 2 * np.pi * np.cumsum(np.broadcast_to(np.asarray(f, float), t.shape) if np.ndim(f) else np.full(t.size, float(f))) / SR
    fm = float(np.max(f)) if np.ndim(f) else float(f)
    y = np.zeros((2, t.size))
    for k in range(1, armonicos + 1):
        if k * fm > SR * 0.42:
            break
        a = k ** (-caida) * (1 + impar * (k % 2))
        for c in (0, 1):
            y[c] += a * np.sin(k * fase + r.uniform(0, 6.28))
    if vibra:
        y = y * (1 - vibra * 0.5 * (1 + np.sin(2 * np.pi * 7.3 * t + r.uniform(0, 6))))
    return y / (np.abs(y).max() + 1e-9)


# ------------------------------------------------------------------------------------------------ forma, saturación, sala
def forma(x, ataque=0.001, tau=None, dur=None, sale=0.02):
    x = est(x).copy()
    n = min(x.shape[1], n_(dur)) if dur else x.shape[1]
    x = x[:, :n]
    t = np.arange(n) / SR
    g = np.minimum(1.0, t / max(ataque, 1e-5))
    if tau:
        g = g * np.exp(-np.maximum(0, t - ataque) / tau)
    m = min(n, n_(sale))
    g[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    return x * g


def saturar(x, empuje=6.0, sesgo=0.0):
    """tanh con 4× de sobremuestreo (sin aliasing); `empuje` en dB."""
    x = est(x)
    n = x.shape[1]
    X = np.fft.rfft(x, axis=1)
    Y = np.zeros((2, 2 * n + 1), complex)
    Y[:, :X.shape[1]] = X
    y = np.fft.irfft(Y, 4 * n, axis=1) * 4
    pk = np.abs(y).max() + 1e-9
    g = db(empuje)
    y = (np.tanh(g * y / pk + sesgo) - math.tanh(sesgo)) / math.tanh(g)
    Z = np.fft.rfft(y, axis=1)[:, :n // 2 + 1] / 4
    return np.fft.irfft(Z, n, axis=1) * pk


def respuesta(rt, brillo=0.5, dur=None, previo=0.008, tamano=1.0, semilla=0):
    """Respuesta de una sala generada: 9 reflexiones tempranas por lado + cola difusa (bandas de octava, los agudos se apagan antes)."""
    dur = dur or rt * 1.15 + previo
    n, r = n_(dur), azar('sala', semilla)
    t = np.arange(n) / SR
    y = np.zeros((2, n))
    base = r.standard_normal((2, n))
    X = np.fft.rfft(base, axis=1)
    f = np.fft.rfftfreq(n, 1 / SR)
    for fc in (125, 250, 500, 1000, 2000, 4000, 8000, 16000):
        g = np.exp(-0.5 * (np.log2(np.maximum(f, 20) / fc) / 0.5) ** 2)
        cae = rt * (1.15 if fc <= 250 else 1.0 if fc <= 1000 else (0.35 + 0.65 * brillo) ** (math.log2(fc / 1000) * 0.8))
        nivel = 1.0 if fc <= 2000 else (0.3 + 0.7 * brillo) ** math.log2(fc / 2000)
        y += nivel * np.fft.irfft(X * g, n, axis=1) * np.exp(-6.9 * t / cae)
    sube = np.clip((t - previo) / (0.012 * tamano), 0, 1) ** 0.7
    y *= sube * 0.02
    for c in (0, 1):
        for k in range(9):
            i = n_((0.003 + 0.0045 * tamano * (k + r.random())))
            if i < n:
                y[c, i] += r.choice((-1, 1)) * 0.30 * 0.80 ** k
    y = eq(y, ('hp', 170, 0.6), ('lp', 5000 + 9000 * brillo, 0.6))
    return y / (np.sqrt((y ** 2).sum(axis=1).mean()) + 1e-9)


def en_sala(x, rt, mezcla_db=-12.0, brillo=0.5, previo=0.008, tamano=1.0, semilla=0, dur=None):
    x = est(x)
    h = convolver(x, respuesta(rt, brillo, None, previo, tamano, semilla))
    n = n_(dur) if dur else x.shape[1] + n_(rt)
    y = np.zeros((2, n))
    a, b = min(n, x.shape[1]), min(n, h.shape[1])
    y[:, :a] += x[:, :a]
    y[:, :b] += h[:, :b] * db(mezcla_db)
    return y


def capas(dur, *lista):
    """Suma de capas: (audio, dB[, inicio s[, pan −1…1]]). Cada capa entra a su pico = 1 antes de sus dB."""
    y = np.zeros((2, n_(dur)))
    for c in lista:
        x, g = est(c[0]), db(c[1])
        i, pan = n_(c[2]) - (1 if c[2] == 0 else 0) if len(c) > 2 else 0, c[3] if len(c) > 3 else 0.0
        i = 0 if len(c) <= 2 or c[2] <= 0 else i
        x = x / (np.abs(x).max() + 1e-9) * g
        x = x * np.array([[math.cos((pan + 1) * math.pi / 4)], [math.sin((pan + 1) * math.pi / 4)]]) * math.sqrt(2)
        m = min(x.shape[1], y.shape[1] - i)
        if m > 0:
            y[:, i:i + m] += x[:, :m]
    return y


def alreves(x):
    return est(x)[:, ::-1].copy()


def retono(x, factor):
    """Cambia tono y largo juntos (cinta), sin perder agudos: sobremuestreo ×2 en frecuencia y lectura lineal."""
    x = est(x)
    n = x.shape[1]
    X = np.fft.rfft(x, axis=1)
    Y = np.zeros((2, 2 * n + 1), complex)
    Y[:, :X.shape[1]] = X
    y = np.fft.irfft(Y, 4 * n, axis=1) * 4
    m = max(8, int(n / factor))
    pos = np.minimum(np.arange(m) * 4.0 * factor, 4 * n - 1.001)
    i = pos.astype(int)
    u = pos - i
    return y[:, i] * (1 - u) + y[:, np.minimum(i + 1, 4 * n - 1)] * u


USADAS = []                                       # las grabaciones que ha usado la receta en curso (construir.py las anota: `origen`)


def real(ruta, ini=None, dur=None, factor=1.0, puerta=-46.0):
    """Una grabación real de la biblioteca: desde su ataque (o `ini`), `dur` s, sin su ruido de fondo (puerta) y con la salida suave."""
    import av
    USADAS.append(Path(ruta).name)
    trozos = []
    with av.open(str(ruta)) as c:
        rs = av.AudioResampler(format='fltp', layout='stereo', rate=SR)
        for fr in c.decode(audio=0):
            trozos += [g.to_ndarray() for g in rs.resample(fr) or []]
        trozos += [g.to_ndarray() for g in rs.resample(None) or []]
    x = np.concatenate(trozos, axis=1).astype(np.float64)
    x -= x.mean(axis=1, keepdims=True)
    m = np.abs(x).max(axis=0)
    if ini is None:
        ini = max(0.0, int(np.argmax(m > m.max() * 0.06)) / SR - 0.001)
    x = x[:, n_(ini) if ini > 0 else 0:]
    if dur:
        x = x[:, :n_(dur)]
    x = eq(x, ('hp', 45, 0.7))
    k = n_(0.006)
    env = np.convolve(np.abs(x).max(axis=0), np.ones(k) / k, 'same')
    g = np.clip(env / (env.max() * db(puerta) + 1e-12), 0, 1) ** 2
    x = x * np.convolve(g, np.ones(k) / k, 'same')
    if abs(factor - 1) > 1e-3:
        x = retono(x, factor)
    return forma(x, 0.0004, sale=min(0.03, x.shape[1] / SR * 0.4))


def sonoridad(x, ms=100):
    """Lo más fuerte que suena (LUFS de la mejor ventana de `ms`, con el peso K de sonido_oido): lo que se oye de un sonido corto."""
    import sys
    if str(RAIZ / '1_codigo') not in sys.path:
        sys.path.insert(0, str(RAIZ / '1_codigo'))
    import sonido_oido
    return sonido_oido.sonoridad_corta(np.asarray(x, np.float32), ms)


def para_movil(x, minimo=-6.5):
    """En el altavoz de un teléfono no hay graves por debajo de ~300 Hz: si ahí se perdería más de `minimo` dB de sonoridad, se bajan los graves
    (estante en 230 Hz, hasta −14 dB) hasta que el golpe se oiga también sin ellos."""
    y = est(x)
    for g in range(0, 15, 1):
        y = eq(x, ('ls', 230, 0.6, -g)) if g else est(x)
        if sonoridad(eq(y, ('hp', 320, .7), ('hp', 320, .7))) - sonoridad(y) >= minimo:
            break
    return y


def acabar(x, pico_db=-3.0, hp=32, sale=0.03, ataque=0.0006, dur=None, puerta=-60.0, movil=-6.5):
    """Lo último de cada sonido: sin DC ni subgraves, principio y final limpios (llega a cero de verdad), pico real a `pico_db`."""
    x = est(x)
    if dur:
        x = x[:, :n_(dur)]
    x = para_movil(eq(np.pad(x, ((0, 0), (0, n_(0.02)))), ('hp', hp, 0.7)), movil)
    m = np.abs(x).max(axis=0)
    vivo = np.flatnonzero(m > m.max() * db(puerta))   # (lo que queda por debajo no se oye: ni silencio delante ni cola de más)
    x = x[:, max(0, int(vivo[0]) - 8):min(x.shape[1], int(vivo[-1]) + n_(0.004))]
    x = forma(x, ataque, sale=min(sale, x.shape[1] / SR * 0.5))
    x = x - 0.0
    return (x / (pico_real(x) + 1e-9) * db(pico_db)).astype(np.float32)


def pico_real(x):
    n = x.shape[1]
    X = np.fft.rfft(x, axis=1)
    Y = np.zeros((2, 2 * n + 1), complex)
    Y[:, :X.shape[1]] = X
    return float(np.abs(np.fft.irfft(Y, 4 * n, axis=1) * 4).max())
