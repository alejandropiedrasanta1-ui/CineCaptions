# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/probar_instalador_ia.py — v6.14: el instalador (C#) y el programa (Python) deciden lo mismo sobre qué IA bajar.
"""python probar_instalador_ia.py <Desinstalar.exe recién compilado> [carpeta de trabajo]            (en un Mac: <…/Contents/MacOS/instalar>)
3_compilar/Instalador_ia.cs y 1_codigo/modelos_ia.py son gemelos: aquí se les pregunta por 200 equipos (tarjeta, memoria, disco y lo que ya tienen) y tienen que dar
los mismos niveles, los mismos GB y las mismas piezas. En el Mac, el gemelo es 7_mac/instalador/instalador_mac.swift. Sale 1 si no."""
import random
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import modelos_ia as M


def en_mac(exe):
    mal = 0
    casos = [(r, d, a) for r in (8, 16, 18, 24, 32, 36, 48, 64) for d in (12, 20, 30, 45, 500) for a in ('arm64', 'x86_64')]
    for ram, libre, arq in casos:
        dice = subprocess.run([str(exe), '--plan', str(ram), str(libre), arq], capture_output=True, text=True, timeout=30).stdout.strip()
        tarjeta = ram * (0.75 if ram >= 36 else 2 / 3)                         # (motor_voz._memoria_mac)
        py = ' '.join(f'{n}={gb:.2f}' for n, gb, _p in M.niveles(tarjeta if arq == 'arm64' else 0.0, ram, libre, (), 'mac' if arq == 'arm64' else 'mac_intel'))
        if dice != py:
            mal += 1
            print(f'DISTINTO con {ram} GB, {libre} libres, {arq}: Python {py} · Swift {dice}')
    print(f'{"FALLA" if mal else "OK   "} niveles de IA: {len(casos)} Macs · {mal} distintos')
    return 1 if mal else 0


def main():
    exe = Path(sys.argv[1]).resolve()
    if sys.platform == 'darwin':
        return en_mac(exe)
    carpeta = Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix='cc_plan_'))
    carpeta.mkdir(parents=True, exist_ok=True)
    azar = random.Random(614)
    piezas = [p for p in M.PESO if p != 'motor_mac']
    equipos = [(g, r, d, []) for g in (0, 3.4, 3.5, 7.4, 7.5, 9.4, 9.5, 14.9, 15, 19.9, 20, 24) for r in (8, 11.9, 12, 64) for d in (-1, 500)]
    while len(equipos) < 200:
        equipos.append((round(azar.choice((0, azar.uniform(2, 32))), 1), azar.choice((8, 16, 32, 64)), round(azar.uniform(5, 120), 1), azar.sample(piezas, azar.randint(0, 7))))
    f = carpeta / 'equipos.txt'
    f.write_text('\n'.join(f'{g} {r} {d} {",".join(ya) or "-"}' for g, r, d, ya in equipos), encoding='ascii')
    subprocess.run([str(exe), f'/plan={f}'], check=True, timeout=60)
    dice = (carpeta / 'equipos.txt.sale').read_text(encoding='utf-8-sig').splitlines()
    mal = 0
    for (g, r, d, ya), cs in zip(equipos, dice, strict=True):
        py = ' '.join(f'{n}={gb:.2f}:{"+".join(p)}' for n, gb, p in M.niveles(g, r, None if d < 0 else d, ya))
        if sorted(py.replace(':', '+').split()) and [set(x.replace(':', '+').split('+')) for x in py.split()] != [set(x.replace(':', '+').split('+')) for x in cs.split()]:
            mal += 1
            if mal <= 5:
                print(f'DISTINTO con {g} GB de tarjeta, {r} de memoria, {d} de disco y {ya}:\n   Python {py}\n   C#     {cs}')
    print(f'{len(equipos)} equipos · {mal} distintos')
    return 1 if mal else 0


if __name__ == '__main__':
    sys.exit(main())
