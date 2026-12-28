# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/probar_instalador_carpeta.py — compila Instalador.cs con un programa de mentira y simula instalar, actualizar, mudar y desinstalar.
"""v6.13. La carpeta única (Instalador.cs › Ubicacion). Todo en carpetas y claves de prueba (CINECAPTIONS_PRUEBA_RAIZ): no toca lo instalado.
    python probar_instalador_carpeta.py <carpeta de trabajo> <carpeta en OTRO disco>      (las dos se vacían)
Con dos discos distintos se prueba la mudanza de verdad (robocopy + comprobación). Sale 1 si algo falla."""
import struct
import zipfile
import ctypes
from ctypes import wintypes
import os, subprocess, sys, shutil, json, winreg, pathlib, time
S = pathlib.Path(sys.argv[1]).resolve(); INS = str(S / 'Instalar.exe')
R = pathlib.Path(sys.argv[2]).resolve(); C1, C2 = S / 'elegida1' , S / 'elegida2'
RAIZ = pathlib.Path(__file__).resolve().parents[2]
FW = r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319'
FALSO = 'using System; using System.IO; using System.Reflection;\n[assembly: AssemblyFileVersion("6.13.0.0")]\nstatic class P { static int Main(string[] a) { if (Array.IndexOf(a, "--espera") >= 0) { System.Threading.Thread.Sleep(60000); return 0; } for (int i = 0; i + 2 < a.Length + 1; i++) if (a[i] == "--tarea" && a.Length > i + 2) { File.AppendAllText(a[i + 2], "OK|hecho " + a[i + 1] + "\\n"); return 0; } return 0; } }\n'


def compila():
    S.mkdir(parents=True, exist_ok=True)
    (S / 'falso.cs').write_text(FALSO, encoding='utf-8')
    (S / 'I.cs').write_text((RAIZ / '3_compilar/Instalador.cs').read_text(encoding='utf-8').replace('__VERSION_ENSAMBLADO__', '9.9.0.0').replace('__VERSION_APP__', '9.9'), encoding='utf-8')
    r, c = RAIZ / '2_recursos', RAIZ / '3_compilar'
    z = c / 'instalador_piezas'
    sys.path.insert(0, str(c))
    import preparar_letras
    preparar_letras.instalador(S / 'letras.resources', '--sin-clash' not in sys.argv)          # (letras.resources no está en Git)
    for orden in ([f'/out:{S / "CineCaptions.exe"}', str(S / 'falso.cs')],
                  [f'/out:{S / "Desinstalar.exe"}', '/nowarn:1685,1701,1702', f'/win32icon:{r / "logo_cinecaptions.ico"}', f'/win32manifest:{c / "app.manifest"}',
                   f'/resource:{z / "icono.png"},icono.png', f'/resource:{z / "retrato.jpg"},retrato.jpg', f'/resource:{S / "letras.resources"},Desinstalar.g.resources',
                   f'/reference:{FW}\\System.IO.Compression.dll', '/reference:System.Windows.Forms.dll', '/reference:System.Drawing.dll', f'/reference:{FW}\\System.Xaml.dll',
                   *(f'/reference:{FW}\\WPF\\{x}.dll' for x in ('PresentationCore', 'PresentationFramework', 'WindowsBase')), str(S / 'I.cs'), str(c / 'Instalador_ventana.cs'), str(c / 'Instalador_ia.cs')]):
        p = subprocess.run([FW + r'\csc.exe', '/nologo', '/target:winexe', '/codepage:65001', *orden], capture_output=True, text=True, errors='replace')
        if p.returncode:
            sys.exit(p.stdout[-1500:])
    z = S / 'p.zip'
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
        f.write(S / 'Desinstalar.exe', 'Desinstalar.exe')
        f.write(S / 'CineCaptions.exe', 'programa/CineCaptions.exe')
        f.writestr('programa/_internal/a/b/dato.txt', 'x' * 5000)
    b = (S / 'Desinstalar.exe').read_bytes()
    (S / 'Instalar.exe').write_bytes(b + z.read_bytes() + struct.pack('<q', len(b)) + b'CINECAP1')


compila()
KEY = r'Software\CineCaptionsPrueba'
def borra_reg(k):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, k, 0, winreg.KEY_ALL_ACCESS) as h:
            while True: borra_reg(k + '\\' + winreg.EnumKey(h, 0))
    except OSError: pass
    try: winreg.DeleteKey(winreg.HKEY_CURRENT_USER, k)
    except OSError: pass
def limpia(p):
    p = pathlib.Path(p)
    if os.path.isjunction(p): os.rmdir(p)
    elif p.exists():
        for x in p.iterdir():
            if os.path.isjunction(x): os.rmdir(x)
            elif x.is_dir(): limpia(x)
            else: os.chmod(x, 0o666); x.unlink()
        p.rmdir()
def nuevo():
    espera(); time.sleep(.5)
    for x in (R, C1, C2): limpia(x)
    borra_reg(KEY); R.mkdir()
U = R / 'usuario'; L = U / 'AppData/Local'; DAT = U / 'DaVinciSubtitles'; MOT = L / 'CineCaptions'; HUB = U / '.cache/huggingface/hub'
def corre(*a, exe=INS):
    e = dict(os.environ, CINECAPTIONS_PRUEBA_RAIZ=str(R)); e.pop('HF_HOME', None); e.pop('HF_HUB_CACHE', None)
    r = subprocess.run([exe, '/silencioso', '/noabrir', '/sinmodelo', *a], env=e, timeout=170); return r.returncode
def procesos():
    """Los .exe en marcha, sin tasklist (pregunta a WMI: con el equipo cargado tardó 273 s, 2026-12-25)."""
    class Ficha(ctypes.Structure):
        _fields_ = [('n', wintypes.DWORD), ('uso', wintypes.DWORD), ('pid', wintypes.DWORD), ('h', ctypes.c_size_t), ('m', wintypes.DWORD), ('hilos', wintypes.DWORD),
                    ('padre', wintypes.DWORD), ('pri', wintypes.LONG), ('f', wintypes.DWORD), ('exe', wintypes.WCHAR * 260)]
    k, f, sal = ctypes.WinDLL('kernel32'), Ficha(), []
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    f.n, foto = ctypes.sizeof(f), wintypes.HANDLE(k.CreateToolhelp32Snapshot(2, 0))
    hay = k.Process32FirstW(foto, ctypes.byref(f))
    while hay:
        sal.append(f.exe.lower()); hay = k.Process32NextW(foto, ctypes.byref(f))
    k.CloseHandle(foto)
    return sal
def espera():
    for _ in range(120):
        if not any(x.startswith('cinecaptions_desinstalar') for x in procesos()): return
        time.sleep(.5)
def desinstala(*a):
    d = instalado(); c = corre('/desinstalar', *a, exe=str(d / 'Desinstalar.exe')); espera(); return c
def instalado():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY + r'\Software\Microsoft\Windows\CurrentVersion\Uninstall\CineCaptions') as k: return pathlib.Path(winreg.QueryValueEx(k, 'InstallLocation')[0])
def pon(p, t='x'): p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True); open('\\\\?\\' + str(p.resolve() if not str(p).startswith('\\\\') else p), 'w').write(t)
def clasica(dir=None):
    d = pathlib.Path(dir or L / 'Programs/CineCaptions'); d.mkdir(parents=True); shutil.copy(S / 'CineCaptions.exe', d / 'CineCaptions.exe'); shutil.copy(S / 'Desinstalar.exe', d)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY + r'\Software\Microsoft\Windows\CurrentVersion\Uninstall\CineCaptions') as k: winreg.SetValueEx(k, 'InstallLocation', 0, winreg.REG_SZ, str(d))
    pon(DAT / 'preferencias.json', '{"a": 1}'); pon(DAT / 'licencia/licencia.dat', 'LIC'); pon(DAT / 'ñandú/día 1.txt', 'tilde')
    pon(MOT / 'motor_qwen/python/python.exe', 'PY'); pon(MOT / ('motor_qwen/python/Lib/site-packages/' + 'carpeta_larga_de_verdad/' * 8 + 'modulo.py'), 'largo')
    pon(HUB / 'models--google--gemma-4-E4B-it/snapshots/v/model.safetensors', 'G' * 3000000); pon(HUB / 'models--otro--de-otro-programa/x', 'ajeno'); pon(U / '.local/share/argos-translate/packages/p', 'argos')
    return d
def enlace(p, a): return os.path.isjunction(p) and os.path.normcase(os.readlink(p).removeprefix('\\\\?\\')) == os.path.normcase(str(a))
fallos = []
def ok(c, t):
    if not c: fallos.append(t); print('   FALLA', t)
def dentro(b):
    ok((b / 'Programa/CineCaptions.exe').exists() and (b / 'cinecaptions_base.json').exists(), 'programa y marca'); ok(enlace(DAT, b / 'Datos') and enlace(MOT, b / 'Motores'), f'enlaces {os.path.isjunction(DAT)} {os.path.isjunction(MOT)}')
def lee(p):
    try: return open('\\\\?\\' + str(p)).read()
    except OSError as e: return repr(e)
def fuera():
    sal = []
    for d, ds, fs in os.walk(R):
        ds[:] = [x for x in ds if not os.path.isjunction(os.path.join(d, x))]; sal += [os.path.relpath(os.path.join(d, f), R) for f in fs]
    return sal
def caso(n): print('==', n, flush=True)
T = time.time()
caso('A nueva, carpeta elegida en otro disco'); nuevo(); ok(corre(f'/base={C1}') == 0, 'código'); dentro(C1); ok(instalado() == C1 / 'Programa', instalado()); f = fuera(); ok(all(x.endswith('.lnk') for x in f), f'fuera: {f}'); print('   fuera de la carpeta:', f)
caso('B actualizar sin decir nada: misma carpeta, datos intactos'); pon(DAT / 'preferencias.json', 'MIAS'); ok(corre() == 0, 'código'); dentro(C1); ok(lee(C1 / 'Datos/preferencias.json') == 'MIAS', 'datos'); ok(not (L / 'Programs').exists(), 'otra copia en C:')
ok(corre('/dir=' + str(C1 / 'Programa')) == 0, 'código'); dentro(C1); ok(not (C1 / 'Programa/Programa').exists() and lee(C1 / 'Datos/preferencias.json') == 'MIAS', 'con /dir= (así actualiza el programa)')
caso('C mover a otra carpeta'); ok(corre(f'/base={C2}') == 0, 'código'); dentro(C2); ok(lee(DAT / 'preferencias.json') == 'MIAS', 'datos'); ok(not C1.exists(), f'queda la anterior: {[x.name for x in C1.iterdir()] if C1.exists() else ""}')
caso('D desinstalar conservando los datos'); ok(desinstala() == 0, 'código'); ok(lee(C2 / 'Datos/preferencias.json') == 'MIAS' and lee(DAT / 'preferencias.json') == 'MIAS', 'perdió los datos'); ok(not (C2 / 'Programa').exists() and not (C2 / 'Motores').exists() and not MOT.exists(), 'quedó programa o motores')
caso('E de antes: actualizar no mueve nada'); nuevo(); d = clasica(); ok(corre() == 0, 'código'); ok(instalado() == d and not os.path.isjunction(DAT) and lee(DAT / 'licencia/licencia.dat') == 'LIC', 'movió algo'); ok((d / 'version.txt').exists(), 'no actualizó')
caso('F de antes en otro disco: se actualiza ahí'); nuevo(); d = clasica(C1 / 'MiCarpeta'); ok(corre() == 0, 'código'); ok(instalado() == d and (d / 'version.txt').exists() and not (L / 'Programs').exists(), 'otra copia en C:')
caso('G de antes, y ahora elige carpeta en otro disco: se muda todo'); nuevo(); d = clasica(); ok(corre(f'/base={C1}') == 0, 'código'); dentro(C1); ok(lee(C1 / 'Datos/licencia/licencia.dat') == 'LIC' and lee(C1 / 'Datos/ñandú/día 1.txt') == 'tilde', 'datos'); ok(lee(C1 / ('Motores/motor_qwen/python/Lib/site-packages/' + 'carpeta_larga_de_verdad/' * 8 + 'modulo.py').replace('/', '\\')) == 'largo', 'ruta larga')
g = C1 / 'Modelos/models--google--gemma-4-E4B-it'; ok(len(lee(g / 'snapshots/v/model.safetensors')) == 3000000 and enlace(HUB / g.name, g), 'modelo'); ok(lee(HUB / 'models--otro--de-otro-programa/x') == 'ajeno', 'tocó lo de otro programa'); ok(lee(C1 / 'Modelos/traduccion/datos/argos-translate/packages/p') == 'argos', 'traducción'); ok(not d.exists(), 'quedó el programa viejo'); f = [x for x in fuera() if not x.endswith('.lnk') and 'otro-programa' not in x]; ok(not f, f'fuera: {f}')
caso('H desinstalar todo'); ok(desinstala('/todo') == 0, 'código'); time.sleep(1); ok(not C1.exists(), f'queda {[str(x) for x in C1.rglob("*")][:5] if C1.exists() else ""}'); ok(not os.path.lexists(DAT) and not os.path.lexists(MOT) and not os.path.lexists(HUB / g.name), 'quedan enlaces'); ok(lee(HUB / 'models--otro--de-otro-programa/x') == 'ajeno', 'borró lo de otro')
caso('I un motor en uso: no se pierde y se avisa'); nuevo(); clasica(); h = open(MOT / 'motor_qwen/python/python.exe', 'rb'); c = corre(f'/base={C1}'); h.close(); ok(lee(MOT / 'motor_qwen/python/python.exe') == 'PY' and lee(str(MOT / 'motor_qwen/python/Lib/site-packages') + '\\' + 'carpeta_larga_de_verdad\\' * 8 + 'modulo.py') == 'largo', 'motor a medias'); ok(not (C1 / 'Motores/motor_qwen').exists(), 'dejó una copia'); ok(not (L / 'CineCaptions.mudando').exists(), 'dejó lo apartado'); ok(lee(DAT / 'licencia/licencia.dat') == 'LIC', 'datos'); print('   código', c, 'motores enlazados', os.path.isjunction(MOT)); ok(corre(f'/base={C1}') == 0, 'segunda pasada'); dentro(C1); ok(lee(C1 / 'Motores/motor_qwen/python/python.exe') == 'PY', 'motor tras la segunda')
caso('K se cortó a mitad de la mudanza'); nuevo(); clasica(); os.rename(DAT, str(DAT) + '.mudando'); ok(corre(f'/base={C1}') == 0, 'código'); dentro(C1); ok(lee(C1 / 'Datos/licencia/licencia.dat') == 'LIC', 'datos')
caso('J disco que no existe'); nuevo(); ok(corre(r'/base=Q:\CineCaptions') == 1, 'no falla'); ok(not fuera() or all('temp' in x or 'instalador' in x for x in fuera()), f'deja cosas {fuera()}')
# v6.16: lo que el instalador de Tráiler automático ya comprobaba
def avisos(pid):
    """El texto de los avisos (MessageBox) abiertos por ese proceso; los cierra."""
    u, sal = ctypes.WinDLL('user32'), []
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def texto(h):
        b = ctypes.create_unicode_buffer(600); u.GetWindowTextW(h, b, 600); return b.value
    def hija(h, _): sal.append(texto(h)); return True
    def ventana(h, _):
        q, c = wintypes.DWORD(), ctypes.create_unicode_buffer(40); u.GetWindowThreadProcessId(h, ctypes.byref(q)); u.GetClassNameW(h, c, 40)
        if q.value == pid and c.value == '#32770': u.EnumChildWindows(h, PROC(hija), 0); u.PostMessageW(h, 0x10, 0, 0)
        return True
    u.EnumWindows(PROC(ventana), 0); return ' '.join(sal)
def lanza(*a, **mas):
    e = dict(os.environ, CINECAPTIONS_PRUEBA_RAIZ=str(R), **mas); e.pop('HF_HOME', None); e.pop('HF_HUB_CACHE', None); return subprocess.Popen([INS, *a], env=e)
Q = ('/silencioso', '/noabrir', '/sinmodelo')
caso('L dos instaladores a la vez: el segundo no toca nada'); nuevo(); dos = [lanza(*Q, f'/base={C1}') for _ in range(2)]; cods = sorted(x.wait(170) for x in dos); ok(cods == [0, 4], f'códigos {cods}'); dentro(C1); ok(corre(f'/base={C1}') == 0, 'después no deja')
caso('M carpetas que no valen: OneDrive, un enlace, una ruta muy larga'); nuevo(); N1, N2 = R / 'nube', R / 'otra'; N1.mkdir(); N2.mkdir()      # (rutas cortas: el límite son 90 letras)
ok(lanza(*Q, f'/base={N1 / "Mis cosas"}', OneDrive=str(N1)).wait(170) == 1 and not any(N1.iterdir()), 'OneDrive')
subprocess.run(['cmd', '/c', 'mklink', '/J', str(N1 / 'enlace'), str(N2)], capture_output=True); ok(corre(f'/base={N1 / "enlace"}') == 1 and not any(N2.iterdir()), 'enlace'); os.rmdir(N1 / 'enlace')
ok(corre(f'/base={N1 / ("larga" * 20)}') == 1 and not any(N1.iterdir()), 'ruta larga'); ok(corre(f'/base={N1 / "Mis cosas"}') == 0, 'la misma, sin OneDrive, sí vale')
ok(lanza(*Q, OneDrive=str(N1)).wait(170) == 0, 'lo ya instalado en OneDrive tiene que poder actualizarse'); dentro(N1 / 'Mis cosas')
caso('N doble clic con un GO en marcha: avisa y no lo corta'); nuevo(); corre(f'/base={C1}'); pon(DAT / 'go_en_curso.json', '{}')
prog = subprocess.Popen([str(C1 / 'Programa/CineCaptions.exe'), '--espera']); time.sleep(1); v = lanza('/noabrir', '/sinmodelo'); t = ''
for _ in range(60):
    t += avisos(v.pid)
    if v.poll() is not None: break
    time.sleep(.25)
ok(v.poll() == 4 and 'haciendo un video' in t, f'{v.poll()} {t!r}'); ok(prog.poll() is None, 'cerró el programa')
if v.poll() is None: v.kill()
ok(corre('/dir=' + str(C1 / 'Programa')) == 0 and prog.poll() is not None, 'la actualización que lanza el programa sí sigue')
nuevo(); limpia(R); print(f'\n{len(fallos)} fallos · {time.time() - T:.0f} s')
sys.exit(1 if fallos else 0)
