# CineCaptions · By Cinema Productions
# 1_codigo/herramientas_dev/medir_tokens.py — mide dónde se van los tokens de Claude Code en este proyecto: conversación releída, pico de contexto por sesión y qué herramientas y archivos meten más texto
"""Mide donde se van los tokens de Claude Code en este proyecto (herramienta de desarrollo).

Lee las transcripciones locales (~/.claude/projects/<proyecto>/**/*.jsonl) y dice, en
menos de 40 lineas: cuanto se proceso, cuanto fue releer la conversacion (cache), el pico
de contexto de cada sesion, que herramientas y que archivos metieron mas texto, y si se
cumplen las metas del tema «ahorro-tokens».

Uso (desde PROGRAMA/):
    6_compilacion/venv315/Scripts/python.exe 1_codigo/herramientas_dev/medir_tokens.py
    ... medir_tokens.py --dias 1          solo lo de hoy
    ... medir_tokens.py --carpeta RUTA    otra carpeta de transcripciones

No escribe nada: solo lee e imprime.
"""
import argparse
import collections
import glob
import json
import os
import re
import sys
import time

META_PICO_MEDIANO = 150_000   # mediana del pico de contexto de las sesiones principales
META_PICO_MAXIMO = 300_000    # ninguna sesion principal por encima
META_TOPE = 250_000
META_PESO_FIJO = 75_000       # contexto de la primera peticion de una sesion (93k el 2026-12-21)


def carpeta_del_proyecto():
    raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    return os.path.join(os.path.expanduser("~"), ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", raiz))


MODELOS = {}  # transcripcion -> (hora, modelo) de su ultima respuesta


def leer_sesion(ruta, herr, arch):
    """Devuelve (usos por peticion en orden, fecha) y suma en herr/arch lo que metio cada herramienta."""
    usos = {}
    llamadas = {}
    fecha = ""
    MODELOS.pop(ruta, None)
    try:
        fh = open(ruta, encoding="utf-8", errors="replace")
    except OSError:
        return usos, fecha
    with fh:
        for linea in fh:
            try:
                d = json.loads(linea)
            except Exception:
                continue
            if not isinstance(d, dict):
                continue
            if not fecha and d.get("timestamp"):
                fecha = str(d["timestamp"])[:10]
            m = d.get("message")
            if not isinstance(m, dict):
                continue
            cont = m.get("content")
            if d.get("type") == "assistant":
                if isinstance(m.get("usage"), dict):
                    usos[m.get("id") or d.get("uuid")] = m["usage"]
                    if str(m.get("model") or "").startswith("claude"):
                        MODELOS[ruta] = (str(d.get("timestamp") or ""), m["model"])
                for c in cont if isinstance(cont, list) else ():
                    if isinstance(c, dict) and c.get("type") == "tool_use":
                        llamadas[c.get("id")] = (c.get("name") or "?", c.get("input") or {})
            elif d.get("type") == "user" and isinstance(cont, list):
                for c in cont:
                    if not (isinstance(c, dict) and c.get("type") == "tool_result"):
                        continue
                    nombre, entrada = llamadas.get(c.get("tool_use_id"), ("?", {}))
                    rc = c.get("content")
                    if isinstance(rc, list):
                        n = sum(len(x.get("text") or "") for x in rc if isinstance(x, dict))
                    else:
                        n = len(str(rc or ""))
                    if nombre.startswith("mcp__"):
                        trozos = nombre.split("__")
                        nombre = trozos[1][:12] + ":" + trozos[-1]
                    herr[nombre][0] += 1
                    herr[nombre][1] += n
                    if nombre == "Read" and isinstance(entrada, dict):
                        p = os.path.basename(str(entrada.get("file_path", "")))
                        arch[p][0] += 1
                        arch[p][1] += n
                        if "limit" not in entrada:
                            arch[p][2] += 1
    return usos, fecha


def contexto(u):
    return sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def tope_vigente(modelo):
    """Tope de compactacion que vale para ese modelo y de donde sale. Manda el proyecto sobre el usuario; en un mismo archivo, el del modelo sobre el general."""
    raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    for nombre, ruta in (("proyecto", os.path.join(raiz, ".claude", "settings.local.json")), ("proyecto", os.path.join(raiz, ".claude", "settings.json")),
                         ("usuario", os.path.join(os.path.expanduser("~"), ".claude", "settings.json"))):
        try:
            with open(ruta, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            continue
        v = ((d.get("modelSettings") or {}).get(modelo) or {}).get("autoCompactWindow") or d.get("autoCompactWindow")
        if isinstance(v, (int, float)):
            return int(v), nombre
    return 0, "sin poner"


def k(n):
    return "%dk" % (n // 1000)


def M(n):
    return "%.1fM" % (n / 1e6)


def main():
    ap = argparse.ArgumentParser(description="Donde se van los tokens de Claude Code en este proyecto.")
    ap.add_argument("--dias", type=float, default=7, help="solo transcripciones tocadas en los ultimos N dias (0 = todas)")
    ap.add_argument("--carpeta", default="", help="carpeta de transcripciones (por defecto, la de este proyecto)")
    a = ap.parse_args()
    base = a.carpeta or carpeta_del_proyecto()
    if not os.path.isdir(base):
        print("No existe la carpeta de transcripciones:", base)
        return 1
    limite = time.time() - a.dias * 86400 if a.dias else 0
    rutas = [r for r in glob.glob(os.path.join(base, "**", "*.jsonl"), recursive=True) if os.path.getmtime(r) >= limite]

    herr = collections.defaultdict(lambda: [0, 0])
    arch = collections.defaultdict(lambda: [0, 0, 0])
    tot = collections.Counter()
    principales, subagentes = [], []
    for ruta in rutas:
        usos, fecha = leer_sesion(ruta, herr, arch)
        if not usos:
            continue
        lista = list(usos.values())
        fila = {
            "fecha": fecha,
            "pet": len(lista),
            "pico": max(contexto(u) for u in lista),
            "primero": contexto(lista[0]),
            "total": sum(contexto(u) + int(u.get("output_tokens") or 0) for u in lista),
        }
        es_sub = "subagents" in ruta.replace("\\", "/").split("/") or os.path.basename(ruta).startswith("agent-")
        (subagentes if es_sub else principales).append(fila)
        for u in lista:
            tot["releido"] += int(u.get("cache_read_input_tokens") or 0)
            tot["nuevo"] += int(u.get("cache_creation_input_tokens") or 0) + int(u.get("input_tokens") or 0)
            tot["salida"] += int(u.get("output_tokens") or 0)
            tot["pet"] += 1

    todo = tot["releido"] + tot["nuevo"] + tot["salida"]
    if not todo:
        print("Sin transcripciones con uso en", base)
        return 0
    print("Ultimos %s dias: %d sesiones y %d subagentes, %d peticiones, %s tokens procesados" % (
        ("%g" % a.dias) if a.dias else "todos los", len(principales), len(subagentes), tot["pet"], M(todo)))
    print("  conversacion releida (cache) %s = %.1f %% | texto nuevo %s | salida %s" % (
        M(tot["releido"]), 100.0 * tot["releido"] / todo, M(tot["nuevo"]), M(tot["salida"])))
    print("  de ese total, subagentes: %s" % M(sum(s["total"] for s in subagentes)))

    def meta(nombre, valor, tope):
        print("  %-46s %7s  (meta < %s)  %s" % (nombre, k(valor), k(tope), "OK" if valor < tope else "FALTA"))

    if principales:
        picos = sorted(s["pico"] for s in principales)
        primeros = sorted(s["primero"] for s in principales)
        print("Metas (sesiones principales)")
        meta("pico de contexto, mediana", picos[len(picos) // 2], META_PICO_MEDIANO)
        meta("pico de contexto, la peor sesion", picos[-1], META_PICO_MAXIMO)
        meta("peso fijo (primera peticion), mediana", primeros[len(primeros) // 2], META_PESO_FIJO)
        modelo = max(MODELOS.values(), default=("", ""))[1]
        tope, de = tope_vigente(modelo)
        print("  %-46s %7s  (meta <= %s)  %s" % ("tope de compactacion, " + modelo + " (" + de + ")", k(tope) if tope else "?", k(META_TOPE),
                                                "OK" if 0 < tope <= META_TOPE else "FALTA: el gasto se triplica"))
        if subagentes:
            picos = sorted(s["pico"] for s in subagentes)
            print("Subagentes (cada uno es otra conversacion que tambien engorda)")
            meta("pico de contexto, mediana", picos[len(picos) // 2], META_PICO_MEDIANO)
            meta("pico de contexto, el peor", picos[-1], META_PICO_MAXIMO)
            print("  con mas de 150 peticiones: %d de %d" % (sum(s["pet"] > 150 for s in subagentes), len(subagentes)))
        print("Sesiones mas caras")
        for s in sorted(principales, key=lambda s: -s["total"])[:5]:
            print("  %s  %7s  %4d peticiones  pico %5s" % (s["fecha"], M(s["total"]), s["pet"], k(s["pico"])))
    print("Herramientas que mas texto metieron (~tokens)")
    for nombre, (n, car) in sorted(herr.items(), key=lambda x: -x[1][1])[:7]:
        print("  %-30s %5d usos  ~%s" % (nombre[:30], n, k(int(car / 3.5))))
    print("Archivos mas leidos con Read (~tokens | lecturas | sin limit)")
    for nombre, (n, car, sin) in sorted(arch.items(), key=lambda x: -x[1][1])[:7]:
        print("  %-40s ~%5s  %3d  %3d" % (nombre[:40], k(int(car / 3.5)), n, sin))
    return 0


if __name__ == "__main__":
    sys.exit(main())
