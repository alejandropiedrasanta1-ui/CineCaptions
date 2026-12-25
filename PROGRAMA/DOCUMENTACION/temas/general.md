# Visión general del programa

## nota — FLUJO

1) FLUJO
   Audio (Obtener por MCP) -> transcripción (Qwen3-ASR/Whisper) -> palabras con tiempo
   -> ortografía/IA marca ROLES por palabra -> grupos de 3 líneas (arriba/principal/abajo)
   -> manifiesto .json (bloques + estilos + sfx + emojis + composición)
   -> script de Resolve (CineCaptions.py / .lua) coloca clips de títulos y audios.

## nota — ARCHIVOS CLAVE

6) ARCHIVOS CLAVE
   Mapa de código: CLAUDE.md.  Guía de packs: 4_diseno/packs_nuevos/.  Old: 4_diseno/packs_anteriores/.

## documentacion — Cómo está ordenada la documentación (y cómo consultarla)

- `DOCUMENTACION/RESUMEN.md`: una página, qué hace el programa. Léela primero si no sabes nada.
- `DOCUMENTACION/mapa.json` + `temas/<grupo>.md`: un tema por sección (`## id — título`; las `## nota — …` son lógica histórica). `mapa(consulta)` busca; `mapa(id=…)` da el detalle.
- `CLAUDE.md` (raíz): reglas + el mapa compacto de temas (lo reescribe `mapa_codigo.py generar` desde `mapa.json`, entre las marcas MAPA).
- `DOCUMENTACION/LEEME.txt` (~34 KB): explicación humana por secciones 1-12; NO leer entero. `DOCUMENTACION/REGISTRO_DE_CAMBIOS.txt`: solo con `cambios(n)`; lo antiguo rota a `DOCUMENTACION/historial/`.
- `DOCUMENTACION/historial/`: auditorías y contexto viejos (solo con Grep).
- Al añadir un tema: sección en `temas/<grupo>.md` + entrada en `mapa.json` (id, grupo, claves, archivos, símbolos, resumen) y correr `mapa_codigo.py generar` (avisa de archivos/símbolos que ya no existen).
- Código: `donde(nombre)` dice archivo:líneas en una línea (sin código; con un id de tema, su .md y archivos); `simbolo(nombre)` devuelve solo esa función/clase (ast), 70 líneas por página (`desde=N` sigue, y nombra las funciones de dentro); `modulo(nombre)` qué hay en un archivo (`filtro="go"`: solo los nombres con esa palabra).
- Ahorro de tokens (v5.54): `mapa(consulta)` puntúa con idf (una palabra que sale en casi todos los temas pesa poco), premia encajar con TODAS las palabras y descarta lo que saca < 35 % del primero; cada tema sale en dos renglones (resumen a 160 car., 3 archivos y 4 símbolos con «+N»). `mapa(id=…)` enseña 8 archivos y 12 símbolos; el resto con `parte="archivos"`/`"simbolos"`/`"resumen"`; las partes se piden sueltas o por rango (`parte="2-4"`). El bloque de `CLAUDE.md` lleva solo los ids (el archivo lo da `donde`). Nada se pierde: `completo=True` da todo.
- Llamadas: `llamadas(nombre)` dice quién la usa, con la línea de cada llamada; con `sentido="sale"`, a qué llama ella; con `niveles=3`, la cadena entera (lo que se puede romper al cambiarla). `ruta(A, B)` da la cadena más corta de A a B. Es un grafo de `.py` (ast) y `.lua` (regex), sin dependencias; se rehace solo con los archivos que cambian (~5 s la primera vez, 0,2 s después). Cuenta como uso pasar la función sin llamarla (connect, hilos, tablas): sale como «(callback)». `obj.metodo()` sin saber qué es `obj` se une por el nombre solo si hay ≤3 candidatos (prefiere los módulos que importa el archivo) y sale con «?». No ve señales Qt por nombre, `getattr` ni lo que pasa entre procesos o de Python a Lua. La idea viene de Graphify: se copió en lugar de instalarlo porque el mapa por temas ya existía y así no hay dependencias ni avisos que gasten tokens. Se comparó con `codebase-memory-mcp`, con las mismas preguntas: encontró los mismos llamadores, sin línea y con más texto. Se desinstaló, porque pesaba 1 GB y metía avisos en cada búsqueda. El índice también entra en los `if`/`try`/`with` de nivel de módulo (`if _QT:` define clases en `posiciones_pro`, por ejemplo), así que `simbolo` y `modulo` las ven.

## ahorro-tokens — Gastar pocos tokens con Claude Code (medición, candados y reglas)

**Qué se midió (2026-12-21):** 21 transcripciones del día (1 sesión principal y 19 subagentes): 261 M de tokens en 736 peticiones; el 97,6 % fue conversación releída desde caché. La sesión principal hizo 429 peticiones con ~513k de contexto medio y un pico de 907k. El proyecto casi no se releyó: `Read` metió ~214k tokens en todo el día (casi todo volcados del scratchpad) y el script principal no se leyó entero ni una vez; `Bash` metió ~590k. A precios de API la relectura sería ~60 % del coste (la caché leída cuesta la décima parte).

**Por qué importa:** cada paso (cada llamada a una herramienta) vuelve a enviar la conversación entera. Una sesión de 900k cuesta 900k por paso aunque el paso sea leer 60 líneas. La regla principal es no dejar engordar la conversación, no «leer menos archivos».

**Medida del 2026-12-25 (5 días, 5 sesiones y 58 subagentes):** 4 443 M de tokens en 9 257 peticiones, el 97 % releído. Los subagentes fueron el 82 % del total, y 20 de ellos (más de 150 peticiones cada uno, pico de ~966k) el 73 %. Primera petición: 75-83k en las sesiones, 57k en los subagentes. Rehaciendo esas mismas peticiones con otro tope de contexto: a 400k, el 48 % de lo gastado; a 250k, el 34 %; a 200k, el 30 % (cálculo sobre las transcripciones: tras compactar quedan 38k más lo fijo, que es lo que se vio).

**Compactación automática (el 250.000 NO se aplicaba, comprobado el 2026-12-25):** en `~/.claude/settings.json` va por modelo (`modelSettings.<modelo>.autoCompactWindow`) y solo quedaba en `claude-opus-5-5`; `claude-opus-5-6` (el que se usa) y `claude-fable-5-2` estaban en 1000000, y 18 de las 19 compactaciones vistas (5 en sesiones, 14 en subagentes) saltaron a ~970k (la otra, a 497k). Cada modelo nuevo entra con 1M, así que el tope por modelo se vuelve a perder. Lo que no se pierde: `"autoCompactWindow": 250000` suelto en `.claude/settings.json` del PROYECTO, que manda sobre el del usuario, vale para cualquier modelo y también para los subagentes (documentación de Claude Code, «settings-reference»; mínimo 100000). Puesto el 2026-12-25 con permiso del usuario y comprobado con un arranque nuevo (`claude -p "/context" --model claude-opus-5-6` en la carpeta: 250k; antes 1M). Se lee al ABRIR la sesión: las ya abiertas siguen con el viejo. `medir_tokens.py` dice qué tope está valiendo y de dónde sale.

**Peso fijo antes y después (2026-12-25):** primera petición de un subagente, 57k de mediana → 41k; herramientas de conectores en la sesión principal, 23,6k → 15,8k. Se apagaron con `deny` seis conectores con cero usos en 9 257 peticiones (Hostinger con su id nuevo, Claude Docs, Artefactos, visualize, documentación de Claude y «DaVinci Resolve Studio», repetido de «DaVinci Resolve») y `skillListingBudgetFraction` bajó a 0.0015. Si un conector se vuelve a conectar cambia de id y su `deny` deja de valer. La primera petición de una sesión principal nueva de la app, sin medir.

**Candados del proyecto:** `.claude/settings.json` (la carpeta `.claude/` está en `.gitignore`: vive solo en el disco E:). (1) `permissions.deny` de lectura: `6_compilacion/`, `8_respaldo_pc/`, `__pycache__`, `*.drb`, `*.drt`; bloquea Read y Grep, no ejecutar `$PY`. (2) `permissions.deny` de los servidores MCP que aquí no se usan (Higgsfield ×2, Hostinger, HyperFrames, Tráiler automático, Windows-MCP): saca ~300 herramientas del contexto solo en este proyecto; para volver a usar uno, quitar su renglón `mcp__…`. (3) `bashOutputMaxChars` 8000: la salida de un comando que pase de ahí va a un archivo y llega solo un adelanto. (4) `skillListingBudgetFraction` (hoy 0.0015; con 0.004: la lista de skills bajó de ~10k a menos de 4,2k tokens).

**Gancho lectura_grande:** `.claude/hooks/lectura_grande.py`, `PreToolUse` sobre `Read`. Cuenta los caracteres que traería la lectura (desde `offset`, `limit` líneas) y, si pasan de 60 000 (~17k tokens), la bloquea con salida 2 y un mensaje que dice qué usar (`donde`/`simbolo`/`modulo`, Grep, u `offset`+`limit` ≤ 400 líneas). Deja pasar imágenes, PDF y cuadernos, y cualquier fallo propio (un candado roto no debe parar el trabajo). Tarda ~0,15 s por lectura y vale también para los subagentes.

**Gancho aviso_contexto:** `.claude/hooks/aviso_contexto.py`, `UserPromptSubmit`. Mira en la cola de la transcripción el contexto de la última petición y, la primera vez que pasa de 150k y de 220k, añade una línea para que Claude le diga al usuario que conviene sesión nueva. Por debajo no escribe nada. La marca de «ya avisé» va a la carpeta temporal del sistema, una por sesión.

**Reglas de trabajo:** están en `CLAUDE.md` («Gastar pocos tokens»): una tarea = una sesión; sesión nueva tras más de 1 h de pausa (la caché caduca y el contexto entero se paga otra vez); lo mecánico a subagentes con modelo barato y solo su parte del material (el 2026-12-21 `glosario.md` se leyó entero 12 veces, una por subagente); resúmenes de ≤ 40 líneas; los volcados se buscan con Grep.

**Medir:** `$PY 1_codigo/herramientas_dev/medir_tokens.py` (`--dias N`, por defecto 7; `--carpeta` para otra carpeta de transcripciones). Solo lee. Dice también el tope de compactación que vale para el modelo de la última respuesta y de qué archivo sale, y el pico de los subagentes. Metas: tope ≤ 250k, pico de contexto mediano < 150k, ninguna sesión > 300k, primera petición de una sesión < 75k (era 93k).

**Lo que no se pudo hacer por proyecto:** el plugin `design` (7 servicios sin autorizar) y `desktop-commander` (no conecta) se apagan desde la app. `disableClaudeAiConnectors` no vale en un archivo de proyecto dentro de la app de escritorio, y el interruptor de conectores de la app es de toda la cuenta; por eso se usaron reglas `deny`, que sí son solo de esta carpeta.

**Código (prioridad baja):** el script principal tiene 16 702 líneas y `SubtitleApp` 9 821. Hay 7 funciones de más de 300 líneas (`aplicar` de `edicion_pro.py`, 794 ≈ 16k tokens; `planificar` de `edicion_pro_planificador.py`, 420). `simbolo` ya pagina a 70 líneas, así que solo se parten cuando toque modificarlas; lo nuevo va en su propio módulo.

## acoplamientos — Si cambias X, cambia también Y (acoplamientos)

Antes de dar un cambio por terminado, repasa esta tabla (cada fila costó un fallo real).

| Si cambias… | Cambia / revisa también… |
|---|---|
| `CineCaptions_Subtitulos.lua` (Free) | su gemelo `CineCaptions.py` (Studio) y al revés; el Lua NO tiene `io`: lo que necesite de disco lo escribe la app (sidecars, `emoji_comps`) |
| un pack `.drb` o una macro Luxe | `plantillas.REVISION_BIN['<Pack>']` +1 (v6.10: si no, `sincronizar_version.py` y el gancho de commit paran); solo macros Luxe reales (`MediaOut`, no `Saver`); Amro solo como principal; probar con `.drb`, nunca `InsertFusionTitleIntoTimeline` con nombres dudosos |
| una librería de `3_compilar/requirements.txt` | su versión fijada en `salud.LIBRERIAS` (el chequeo de cada arranque): si no, avisa «X con problemas» aunque esté bien (pasó con Pillow 13, v5.5.10, y con PyAV 19.1 en la 6.09). v6.10: `3_compilar/sincronizar_version.py` la pone sola (`sincronizar_salud`) y `--comprobar` avisa. Y `3_compilar/requirements.txt` es la fuente: el venv `6_compilacion/venv315` se instala de ahí |
| la versión | SOLO `1_codigo/version.py`; `3_compilar/sincronizar_version.py` la copia a los scripts; las novedades van en `ajustes_ui.NOTAS_VERSION`. Compilar/publicar solo si el usuario lo pide |
| el orden de colocación en Resolve | emojis ANTES que sonidos (`place_guion` / `place_guion_track`); al revés Resolve Free se cae (tema `emojis-posicion-free`) |
| `CineCaptions_ArmarVideo.lua` | las `pausa(…)` tras `CreateEmptyTimeline` y cada `SetSetting` NO se acortan: son la cura del cuelgue de Resolve (tema `resolve-colgado`) |
| `CineCaptions_Puente.lua` | su versión (se anuncia UNA vez en el log de Resolve), `resolve_bridge` (relevo de un Puente viejo) e `instalador_scripts` (copias del menú) |
| el nombre de un script de Resolve | `instalador_scripts.NOMBRES_VIEJOS` (para que el menú no quede duplicado) |
| algo que guarda el usuario (prefs, marcas, proyectos) | solo `archivos_seguros.escribir_json/mezclar_json`; nunca `write_text` |
| texto visible de la interfaz | envolverlo en `tr("…")` (catálogos en `2_recursos/locales`) |
| código de la app en `1_codigo/*.py` | cambia la huella del instalador: la siguiente `Actualizar_Windows.ps1` subirá la versión. Las herramientas de desarrollo van en `1_codigo/herramientas_dev/` (no entran en la huella). Edita esos archivos con Edit o Python `newline=''`, NUNCA con `sed -i` (quita los CRLF). v6.10: la huella de `Actualizar_Windows.ps1` ya cuenta CRLF y LF igual, pero el repositorio sigue en CRLF |
| una carpeta de la instalación única (`Ubicacion` en `Instalador.cs`) | `1_codigo/ubicacion.py` (los mismos nombres: Programa, Motores, Modelos, Datos, Videos, Temp y la marca) y pasar `herramientas_dev/probar_instalador_carpeta.py`. Una ruta nueva fuera de esas carpetas rompe el «que no salga nada» |
| un tema, un módulo o un símbolo | sección en `temas/<grupo>.md` + entrada en `mapa.json`; `python 1_codigo/mapa_codigo.py generar` reescribe el mapa de CLAUDE.md y AVISA de código sin tema, archivos o símbolos que ya no existen |
| cualquier mejora del programa | `python 3_compilar/documentar.py --nota "…"` (el porqué) y, si el usuario pide instalador: `Actualizar_Windows.ps1` y `Actualizar_Mac.ps1` |

Comprobar el mapa: `python 1_codigo/mapa_codigo.py sin_tema` (código que ningún tema nombra) y `… generar` (avisos). Publicar: `Publicar_Version.ps1`; su error «el manifiesto publicado dice X» justo después de subir es la caché de GitHub: verificar con `gh release view`.
