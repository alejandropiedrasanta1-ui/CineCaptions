# Sonido y emojis (SFX Lab, reglas, emojis)

## sfx-lab — Sonido / SFX Lab

**Qué:** Sonido / SFX Lab

**Dónde:** `sfx_studio.py`, `sfx_rules.py`, `sfx_editor.py`, `sfx_audio.py`

**Biblioteca en popup (5.5.10, pedido del usuario):** la barra de la biblioteca (buscador, chips de categorías/sonidos, «Atajo global (Enviar)», «+ Mi carpeta») ya NO va en la página: `SfxStudio._riel` se crea hijo del Lab y oculto, y `_acomodar` solo coloca `_centro` y `_der`. Cada sonido de las reglas (y la principal) tiene un solo botón «Buscar archivo…» (`_buscar_sonido(seccion, indice)`) en vez de «Usar el elegido» + «Archivo…»; abre `abrir_biblioteca(subtitulo, al_usar)` → `_DialogoBiblioteca` (modal), que toma prestado el riel dentro de un `Desplazable`. Tocar un chip llama a `_cargar_sonido`, que avisa al popup por `_al_cargar_dialogo`; «Usar este sonido» o «Desde mi computadora…» llaman a `al_usar(Path)` y cierran. Al terminar (`finished`, o `hideEvent` no espontáneo) `_devolver` para el sonido y re-cuelga el riel oculto del Lab: si no, `WA_DeleteOnClose` lo borraría con el diálogo. La pestaña Emojis usa el mismo popup (`PanelEmojis(oir, buscar, aviso)`; «Buscar archivo…» → `_buscar_archivo`). Prueba: harness con prefs en memoria, `lab._buscar_sonido('inicio', 1)` + `lab._cargar_sonido(ruta)` + `dlg._usar_este()`, parcheando `sfx_rules.guardar_modo`.

**De quién es una pista «SFX» (v6.12):** `_pista_audio_reutilizable` (.py) / `pista_audio_reutilizable` (.lua) daban por nuestra cualquier pista «SFX» con clips cortos y la vaciaban: se borraban los efectos puestos a mano. Ahora cada clip tiene que salir de un archivo nuestro (`_audio_es_nuestro` / `NOMBRES.audio_es_nuestro`: DaVinciSubtitles, la carpeta del programa, la biblioteca elegida o los sonidos de esta corrida); ante la duda, es del usuario y se crea otra pista. El .lua limpia además TODAS las «SFX n» viejas al empezar, como el .py. Caso: `los_audios_del_usuario_en_una_pista_sfx_no_se_borran`.

## ducking-energia — Estilo desde imagen, ducking y curva de energía

**Qué:** Estilo desde una imagen / ducking / curva de energía

**Dónde:** `estilo_desde_imagen.py`, `ducking.py`, `energia.py`

## sonido-palabra — Sonido por palabra (simple/avanzado)

**Qué:** Sonido por palabra (simple/avanzado)

**Dónde:** `sfx_rules.py` · `asignar_eventos_por_palabra`, `_eventos_avanzados`, `REGLAS_PREDEFINIDAS`

**Mis palabras (v6.13, plan S9):** `sfx_mis_reglas.py` (sin interfaz) y `sfx_mis_reglas_ui.py` (botón «Mis palabras…» en Sonido): palabra, frase, comodín `vend*` o patrón `/…/` → un tipo de sonido, por idioma y con prioridad (siempre / normal / solo si ahí no suena nada). Se guardan en `~/DaVinciSubtitles/sfx_mis_reglas.json` y `sonido_skill` las pide por `eventos()`; sustituyen al modo «Avanzado» de `sfx_rules`, que ya no existe.

## sonido-emojis — Sonido de cada emoji

**Qué:** Sonido de cada emoji (fuego → fuego, beso → beso…)

**Dónde:** `emojis_sfx.py` · `familia_de`, `sonido_de`, `asignar`, `agregar_eventos`; audios `2_recursos/sfx_emoji/` (67 son grabaciones CC0/dominio público de `generador_sfx_emoji/reales/` + `FUENTES.json`, el resto sintetizado; `generar_sfx_emoji.py` los junta y escribe `LICENCIAS.txt`); el usuario puede sustituir una familia en `~/DaVinciSubtitles/sfx_emoji/` o cambiar el sonido emoji por emoji en SFX Lab > Reglas > **Emojis** (`emojis_sfx_ui.py` · `PanelEmojis`; pref `sfx_emoji_sonidos`)

## nota — SONIDO — UN SONIDO POR PALABRA

3) SONIDO — UN SONIDO POR PALABRA (modo Simple y Avanzado)
   Cada palabra hablada es un EVENTO {t, archivo}. sfx_rules.asignar_eventos_por_palabra:
     Simple   : sonido al inicio de CADA palabra, alternando 2 archivos; 1.ª palabra = riser
                (intro), última = boom (final).
     Avanzado : las reglas se evalúan PALABRA por palabra con su entorno (pausa antes/después,
                mayúsculas, cifra, ?, !, primera/última, rol main, bloque largo, cada N).
                Gana la PRIMERA regla que se cumple. TODAS vienen apagadas. Después se aplican
                los filtros: separación mínima, omitir inicio/final, no repetir categoría,
                máx. por minuto, probabilidad.
   El archivo de cada evento se recorta a 1,2 s (fade 120 ms) y lleva su volumen: Resolve no
   deja cambiar el volumen por script, así que va dentro de un WAV (~/DaVinciSubtitles/sfx_volumen).
   Cambios manuales (clic en el punto de la palabra) pisan todo ('' = sin sonido).
   COLOCACIÓN en Resolve: el sonido arranca en el MISMO fotograma en que entra la palabra.
   Si pisa a otro, se mueve a la pista siguiente (SFX, SFX 2, SFX 3... hasta 8): nunca se
   encima en una misma pista y no se desplaza el momento de entrada.
   Duración de audio: en Resolve 21 el clip de audio no da «Frames»; se usa «Duration».

## nota — ICONOS / EMOJIS

4) ICONOS / EMOJIS
   Una palabra con emoji -> clip del emoji (arriba o abajo según «Icono o imagen») en el instante de su bloque.
   Si el emoji tiene versión animada (Noto, Google) viaja como SECUENCIA de PNG (~/DaVinciSubtitles/emojis_secuencia,
   256 px, 30 fps, máx. 3 s; manifiesto: emojis_secuencias) y se importa como un clip que se mueve (en bucle si el bloque
   dura más). Cada clip lleva una comp de Fusion: ENTRADA con rebote (8 fotogramas) y SALIDA (6) para que no aparezca de golpe.

## nota — AUDITORÍA — FALLAS ENCONTRADAS Y ESTADO

5) AUDITORÍA — FALLAS ENCONTRADAS Y ESTADO
   [ARREGLADO] Modo Avanzado decidía por BLOQUE aunque el sonido es por palabra: ahora por palabra.
   [ARREGLADO] «Último bloque» venía ENCENDIDO por defecto y sonaba aunque el usuario no
               lo pidiera: ahora todas las reglas vienen apagadas; sin categoría por defecto
               no suena nada hasta que se enciende algo.
   [ARREGLADO] «Palabra suelta» sonaba en todas (cada palabra es "un bloque de 1"): ahora mira el bloque real.
   [ARREGLADO] El rol de la palabra se saca por POSICIÓN en el bloque, no por texto (palabras repetidas).
   [ARREGLADO] La vista previa de los packs nuevos dibuja las dos palabras con sus dos pesos (lee <pack>.variantes.json).
   [PENDIENTE] Packs de usuario creados desde .drt solo conservan el Text+ (no la comp animada).
   [IDEAS] palabras clave por pack (lista que dispara sonido + icono + animación),
           curva de energía (más sonidos en tramos rápidos), «ducking» de la música.

## nota — v5.5 — IDEAS NUEVAS

7) v5.5 — IDEAS NUEVAS
   Estilo desde una imagen (estilo_desde_imagen.py): de un fotograma saca acento, base, grosor de letra y arriba/abajo, y arma
     un pack de 3 variantes en tu carpeta de packs con el generador de packs Viral.
   Curva de energía (energia.py): palabras/segundo alrededor de cada palabra -> 0..1; en tramos calmados no suenan todas
     (siempre la principal, la primera y la última). Interruptor en Sonido (preferencia sfx_curva_energia).
   Música con ducking (ducking.py): copia de la música con -14 dB mientras hay voz (ataque 100 ms, relajación 550 ms),
     calculada de las palabras de la última transcripción; se pone en la pista MUSICA de Resolve.
   Ortografía incremental (ia_texto.correcciones_ortografia): se guarda la respuesta por trozo de ~40 palabras
     (~/DaVinciSubtitles/orto_cache.json); solo se corrige lo nuevo.

## nota — v5.7 · Sonidos de emojis

v5.7 · Sonidos de emojis: 1_codigo/emojis_sfx.py asigna a cada emoji (por palabras de su id: fire → fuego, kiss → beso, money → dinero…, y por grupo con variantes)
una de ~100 «familias»; los audios viven en 2_recursos/sfx_emoji/<familia>.wav (los fabrica 2_recursos/generador_sfx_emoji/generar_sfx_emoji.py por síntesis, sin
derechos; --hoja saca los espectrogramas para revisarlos). Un .wav/.mp3 con el mismo nombre en ~/DaVinciSubtitles/sfx_emoji/ manda sobre el del programa.
SubtitleApp._sfx_de_emojis suma un evento 'sfx_eventos' (categoría «Emojis») al bloque que lleva el emoji, en el instante en que sale su línea; los scripts de Resolve ya
colocan esos eventos (pistas SFX, SFX 2…). Interruptor: SFX Lab > «Sonidos de emojis» (pref sfx_emojis). Solo con los efectos activos.
Fix de animación: dynamic_subtitles.proteger_animaciones marca 'salto_anim' (s) en las LÍNEAS que se ven menos de ANIM_ENTRADA_S + MIN_VISIBLE_S (0,75 s); CineCaptions.py
y CineCaptions_Subtitulos.lua (gemelos) arrancan el comp esos segundos adelantado (solo con pack/plantillas). Las líneas con tiempo reproducen su entrada entera (regla v1.0.68).

## nota — v5.7 · Grabaciones reales de los emojis

v5.7 · Grabaciones reales de los emojis: 2_recursos/generador_sfx_emoji/reales/ guarda las grabaciones CC0 / dominio público elegidas (OpenGameArt, Kenney, Wikimedia Commons;
FUENTES.json dice de dónde sale cada una) y generar_sfx_emoji.py las usa en vez de la síntesis cuando existen (el resto sigue sintetizado). sfx_emoji/LICENCIAS.txt se genera solo.
Colores en la línea de tiempo (CineCaptions.py y CineCaptions_Subtitulos.lua): texto y sonidos = Orange, emojis (imagen) y su sonido = Yellow, sonido de introducción/final = Purple
(TimelineItem.SetClipColor; nunca falla: es solo para identificar).

## nota — v5.8 · Sonido emoji por emoji

v5.8 · Sonido emoji por emoji: SFX Lab > Reglas automáticas > pestaña «Emojis» (tercera opción junto a Simple y Avanzado; solo cambia la vista, no el modo de las reglas).
emojis_sfx_ui.PanelEmojis: rejilla de los ~1 400 emojis (un solo widget que pinta lo visible) + el sonido del elegido; se puede poner otra familia, el sonido elegido en la
biblioteca, un archivo propio, «sin sonido» o volver al original. Se guarda en la pref sfx_emoji_sonidos {id: familia | ruta | ''}; emojis_sfx.sonido_de decide qué suena
(un archivo propio que ya no existe cae al original) y agregar_eventos lo usa al generar (GO, Generar del editor y regeneraciones).

## sonido-extra — Sonido extra de GO (v5.4.8)

**Qué:** (tarjeta «Sonido extra» de Efectos › Más efectos) **Música de fondo automática** (`musica_go`: archivo o carpeta, volumen, alinear al pulso): `musica_go.elegir` (de una carpeta, una de 85-130 BPM, la misma para el mismo video), `bpm.detectar` (autocorrelación de la novedad espectral con los graves reforzados; ±0,3 BPM y fase al ~0,05 s en pruebas) y `musica_go.preparar` hornea un WAV 48 kHz: bucle con cruce, nivel de fondo (−23 dB RMS con puerta), `ducking.curva_fina` (baja más cuanto más rápido se habla, sube deprisa en pausas largas, casi muda en el hueco del gancho) y fundidos. **Gancho** (`sonidos_extra`, `fx_sonido_gancho`): `palabra_del_gancho` (mejor frase por `puntuar_frase` entre 2,6 y 14 s), riser (últimos 1,6 s con contenido de la categoría Riser) que acaba 0,2 s antes de la palabra, hueco de 0,2 s en la música y golpe (Hit) en la palabra; el pulso de la música se desplaza (`bpm.desplazamiento_para`) para que un golpe de pulso caiga en la palabra. **Cortes** (`fx_sonido_cortes`): Whoosh/Glitch/Power Up según la transición (`SONIDO_CORTE`), 0,10 s antes del corte, y un Click en cada corte seco del «quitar pausas». Con música y «alinear», las entradas de iconos, números, pegatinas y énfasis se acercan al golpe de pulso a menos de 0,15 s. **Normalizar** (`sfx_normalizar`, `sfx_objetivo_db` −20): `sfx_rules.ganancia_de_normalizado_db` mide cada sonido una vez (RMS con puerta, pico ≤ −1 dBFS, ±9/−12 dB; `sfx_niveles.json`) y `con_volumen` lo aplica antes del volumen del usuario. **Emojis por contexto** (`sfx_emoji_contexto`): `sentimiento.valencia` (listas es/en/pt/fr/de/it con negaciones) cambia un sonido GENÉRICO (pop, tick, ding, swish) por `acierto` o `error`; los sonidos propios de cada emoji y los que eligió el usuario no cambian.

**Colocación:** `colocar_efectos._poner_audio` reparte los sonidos en pistas `FX-SONIDO`, `FX-SONIDO 2`… sin pisarse y la música en `FX-MUSICA`; sin efectos visuales el plan lleva `solo_audio` (las pistas visuales no se tocan). El audio extra se planifica en `_planificar_efectos` aunque «Visuales» esté apagado.

**Pendiente (Lote D):** limpieza de voz (S7), reglas por palabra con listas por idioma, prioridad y regex (S9), duplicados al importar sonidos (S13) y su tarjeta en la página Sonido.


## sonido-estilo — Sonido por estilo (v5.4.13, sin compilar)

**Qué:** el sonido deja de ser «un toque por palabra a todo». `sfx_rules.cargar_modo()` ahora trae `donde` = `todas` | `principal` | `ninguna` (SFX Lab › Simple: selector «Sonido por palabra»; la introducción y el final siguen) y el modo simple alterna **3** sonidos (`CUANTOS_SIMPLES['inicio'] = 3`: TAP_POP, typewriter e Iphone Taping). Con `principal`, el sonido cae en la palabra principal de cada bloque: `CineCaptions (script principal).py › _instantes_main(bloques, cues)` saca [(instante, clip del efecto)] y `sfx_rules._instantes_principales` los casa con las palabras habladas (≤ 0,35 s); el sonido PROPIO de cada efecto sale de `recomendaciones.SONIDO_POR_CLAVE` (v shatter → Slices, v select → Click, v drag → Whoosh, k hero → Hit; la principal sin efecto usa los 3 toques).

**Pico en la palabra:** muchos sonidos de la biblioteca tienen su pico tarde (Whoosh 1: 0,9 s; Slices 3: 0,9 s; Hit 4: 0,5 s) y se colocaban con el PRINCIPIO del archivo en la palabra → el golpe llegaba tarde. `sfx_rules.adelanto_natural` mide el pico (ventana de 10 ms) y `con_volumen(..., alinear=True)` deja un WAV que empieza `adelanto` s antes (máx. 0,40 s; el nombre acaba en `_a<ms>.wav`); `adelanto_de` lo lee y el evento se pone ese tiempo antes (`t_dueno` = la hora de la palabra, para elegir bloque). No se alinean: lo que el usuario eligió a mano, el riser de introducción y el boom del final. Los recortes de fábrica (`RECORTES_DE_FABRICA`: TAP_POP, typewriter) ya no dependen de que el usuario los haya hecho en su instalación.

**Riser:** `efectos_visuales.preparar_riser(ruta, antes_s=2.0)` = los últimos 2 s que ACABAN en el pico del archivo (el Viral Hooks Riser sube y se corta en el golpe), normalizado a −5 dBFS de pico (el original está a −17 dBFS). El destello de la intro cae EN ese pico y el zoom de intro también (`fusion_v1.texto_comp(zoom_intro=…)`). El gancho (`sonidos_extra.sonidos_del_gancho`) pone el pico del riser EN la palabra clave, y espera a que acabe el de la intro. Si Efectos ya pone riser en la intro, el modo simple no pone otro. **Transiciones:** `fx_sonido_corte` (auto | shutter | whoosh | …); «destello» → categoría Shutter (Shuter 11 y 13: el clic cae en el corte, `_clic_de`).

**Recomendación por estilo:** `recomendaciones.py` (VIRAL/Kinetic → solo principal; Referencia → cada palabra) se aplica al ELEGIR el estilo (`_poner_go_pack` y `_sincronizar_go_pack` → `_aplicar_recomendacion`, aviso con ui_toast; pref `recomendar_estilo` = False la apaga). Escribe `fx_*` y `donde`; no toca quitar pausas, música, B-roll, cierre, overlays ni intensidad.

**Emojis y toques:** el sonido del emoji sustituye al toque de la palabra que cae a ≤ 0,15 s (`emojis_sfx._quitar_toque_de_palabra`).

**Probar:** `python 1_codigo/probar_estilos_app.py <palabras.json> --pack VIRAL|Kinetic|Referencia [--donde principal] [--detalle]` (sin pantalla y sin Resolve): cuántos sonidos por minuto, qué archivos, emojis, estilos usados. Con el modo por defecto había ~111 sonidos/min (94 % de las palabras); «solo principal» deja ~24/min.

## emojis-estilos — Estilos de emoji (v5.4.13, sin compilar)

**Qué:** pref `emoji_estilo` = `animado` (por defecto: los Noto Animated cuando existen y, si no, 3D), `fluent3d` (3D fijo, Microsoft, MIT), `noto` (Google, CC BY 4.0) o `sistema` (la fuente del equipo, planos). `emojis.estilo()` lo guarda en memoria, `emojis_sets.py` baja cada PNG (256 px) la primera vez que se usa a `~/DaVinciSubtitles/emojis_sets/<set>/<id>.png`: Fluent desde jsDelivr/GitHub (`2_recursos/emojis/fluent_mapa.json` = id → ruta; 1 354 de 1 390 tienen 3D; se regenera con `2_recursos/emojis/construir_mapa_fluent.py`, una petición a la API de GitHub) y Noto desde fonts.gstatic.com. Sin internet o sin versión, sale el Fluent que trae el programa o el del sistema. El selector (EmojiPickerWindow) tiene el selector «Animado · 3D · Google · Sistema» y «⬇ Bajar todos» (~40 MB, con progreso y «Parar»). `copia_para_resolve` baja el emoji AL MOMENTO si falta (GO corre en su hilo). Las secuencias animadas sólo viajan con el estilo `animado` (`emojis.animados_activo()`).

**Por qué no LottieFiles:** bajar de allí exige una cuenta y su licencia no permite redistribuir las animaciones dentro de otra aplicación; Microsoft Teams Animated (Tarikul-Islam-Anik) es «all rights reserved». Con licencias abiertas hay Fluent 3D (MIT) y Noto (animado y fijo, CC BY 4.0). Un Lottie/GIF/WebP propio sigue entrando como «Mi PNG…» / archivos en `~/DaVinciSubtitles/emojis`.

**v5.4.29 — pantalla Sonido más simple (pedido del usuario):** `sfx_studio._pintar_reglas` solo ofrece «Simple» y «Emojis» (fuera el modo Avanzado, la curva de energía, el interruptor «Sonidos de emojis» y el botón «Música con ducking…»). `sfx_rules.cargar_modo()` devuelve SIEMPRE `modo='simple'` (un `avanzado` viejo se ignora), `curva_energia_activa()` devuelve False, y trae `principal` (el efecto sonoro elegido para la palabra principal, 1 ruta; vacío = automático: `categoria_por_clave`, el sonido propio de cada efecto del estilo) y `activas` = {palabra, principal, intro, final} (`TARJETAS_SONIDO`). `_aplicar_modo` convierte los interruptores en `simple_donde='ninguna'` (palabra o principal apagadas), `simple_intro`/`simple_final` en False y pone `simple_principal`; `asignar_eventos_por_palabra` usa el efecto elegido en «principal» antes que `categoria_por_clave`. UI: con «Solo la principal» la tarjeta de las palabras pasa a «Sonido del texto principal» (`_cuerpo_principal`: «Automático» o el archivo elegido, ▶, Editar, «Buscar archivo…» (desde 5.5.10; antes «Usar el elegido» + «Archivo…»), Volver a automático) junto a Introducción y Final; con «Ninguna» solo quedan Introducción y Final. Cada tarjeta lleva un interruptor (`_cambiar_tarjeta`) que atenúa y bloquea su cuerpo. Prueba sin tocar tus archivos: `sfx_rules.CARPETA_USUARIO/ARCHIVO_MODO` a una carpeta temporal. Inicio: se quitó el chip «Idioma»; GO pone el idioma en «Detectar automáticamente» al empezar.

## emojis-posicion-free — Emojis en Resolve Free: posición, animación y orden

- **Pan/Tilt de un PNG con `Scaling=Fit`** (medido en Resolve Free 21.1, timeline 1080×1920): `Pan` se aplica ×1, `Tilt` solo ×`min(ancho,alto)/alto` (0,5625 en vertical) y NO depende del zoom. `colocar_emojis` (`.lua` y gemelo `.py`) lo compensa: Pan ×`ancho/min`, Tilt ×`alto/min`. En horizontal es hipótesis sin comprobar. El texto (Fusion) no tiene este factor.
- **Animación**: Free no tiene `io`; `emojis.comps_animacion` escribe las comps en `~/DaVinciSubtitles/emoji_comps/` y el manifiesto lleva `emoji_comps={carpeta, ids}`; `animar_emoji(…, comps)` importa la de largo más cercano (±3).
- **Orden**: en `place_guion` los emojis se colocan ANTES que los sonidos por palabra; al revés Resolve Free se cae («El puente no respondió en 90 s»).
- **Tema 4**: emoji ARRIBA del texto (`plantillas.EMOJI_ARRIBA`; `bloque_imagen` da `donde='arriba'`). Antes de tocar posiciones, medir con render real (`herramientas_dev/probar_emojis_temas.py`; diagnóstico `Vista.lua` `inspeccionar`/`ajustar_clip`).

## biblioteca-sonidos — Biblioteca de sonidos ampliada y sonido por tema (v5.5.3)

**Qué:** 323 sonidos más en `2_recursos/sfx_library` (de ~260 a ~585; 145 MB) elegidos de la biblioteca del autor (`E:\VFX-EDICION VIDEOS\DAVINCI RESOLVE\EFECTOS SONIDO`, `RECURSOS PREMIUN\BODAS & XV RECURSOS\SONIDOS` y el pack Check Marks de `PANTALLA DE VIDEO\ICONOS DE SI Y NO`) + 3 sintetizados (Pin drop y Deep pop en Pop, Closing tape en Papel), y 11 reglas «por tema» del modo Avanzado.

**Dónde:** `herramientas_dev/importar_sonidos.py` (`CATEGORIAS`: carpetas origen + patrón + cuántos + largo máximo; quita el silencio inicial para que el golpe caiga en la palabra, recorta con fundido, ≤3 s en WAV 16 bit y el resto en MP3 256k, no pisa lo que ya hay) → `DOCUMENTACION/sfx_origen.json` (de dónde salió cada audio). Categorías nuevas: Aplausos, Gritos y ovación, Pirotecnia, Dinero, Correcto, Error, Tiempo, Cámara, Latidos, Papel, Selección, Memes, Teclado y texto, Naturaleza, Ambientes, Fiesta, Cinemático, Transiciones, Idea, Explosiones, Pop, Intro y logos; ampliadas con prefijo «Pro »: Whoosh, Riser, Hit, Click, Glitch. `sfx_rules.REGLAS_PREDEFINIDAS` empieza por las `tema_*` (`texto_contiene` en español e inglés → Dinero, Tiempo, Aplausos, Correcto, Error, Cámara, Latidos, Idea, Explosiones, Fiesta, Pirotecnia): ENCENDIDAS y antes que las genéricas (lo concreto gana). Textos traducidos en `2_recursos/locales`.

**Licencias:** parte viene de packs comerciales (Artlist, Film Score/Multiply, Netflix Sounds, Envato Check Marks); el autor decidió incluirlos y responde por sus licencias (2026-10-13). Quedaron fuera TOP (música por tonalidades, 27 GB) y CANCIONES.

**Repetidos al importar (v6.13, plan S13):** `sonidos_duplicados.py` reconoce el mismo sonido aunque cambie de nombre, formato o volumen, para no llenar la biblioteca de copias.

## emojis-coherentes — Cada emoji con SU palabra (v5.5.7)
**Qué:** el usuario vio emojis que no casaban: 💰 en «la entrada es 100 % gratuita», 💼 en «historias», 💬 en «un torneo con premios», 💡 en «emprendimientos de comida».
**Causas:**
- `ia_texto.emojis_de_ia` MOVÍA el emoji de una palabra a la destacada más cercana de su frase (el 💼 de «empresa» acababa en «historias»).
- Las claves CLDR del catálogo dan cosas raras: «festival» → pastel de luna, «comida» → taco, «haciendo» → cuernos con la mano.

**Ahora:**
- `emojis_conceptos.py` es un diccionario curado (es/en/pt, ~35 conceptos: gratis 🆓, premios/torneo 🏆, comida 🍽, festival 🎉, música/banda 🎵, empresa 💼, historias 📖, beca/maestría 🎓, fecha/sábado/octubre 🗓, guarda 🔖, envía 🔗, amigos 🫂…). Manda sobre la IA.
- Un emoji de la IA solo se acepta si `coherente(palabra, id, sugeridos)` lo confirma. Solo se mueve a otra palabra si también va con ella.
- Las palabras destacadas que el diccionario conoce reciben el suyo (como mucho uno cada ~6 palabras).
- `emojis_sin_ia` usa el diccionario y el catálogo solo si su sugerencia es la palabra misma.
- En el video de prueba: de 22 propuestos por la IA quedaron 12, todos con sentido.

**Con la Edición PRO (Temas 1–4):** donde la PRO enseña algo (acompañante, órbita, cifra, escena, tarjeta…) el emoji de GO se apaga (`edicion_pro.aplicar` → `sin_emoji`). Antes solo pasaba junto a un icono 3D. Gemelos: `colocar_pro._apagar_emojis` y `CineCaptions_EdicionPro.lua` `apagar_emojis`.

**También con la IA, nada que contradiga la frase (v6.13):** `emojis_de_ia` usa `_negada` como ya hacía `emojis_sin_ia`: «Para nada es amor» llevaba un corazón y «No necesitas dinero» una bolsa de dinero en los equipos con la IA instalada. También el emoji grande de la PRO (`edicion_pro._emojis_pro`). En `emojis_conceptos`, `OTRA_COSA`: palabras que solo EMPIEZAN como otra («preciosa» y «plátano» llevaban una bolsa de dinero, «placer» un pin de mapa); fuera «bolsa», «date» y «cuento», que en español significan otra cosa.

## sonido-pro — Sonido › Edición PRO: los sonidos de sus gráficos, con mando (v5.5.7)

Tercera pestaña de «Reglas automáticas» (`sfx_studio._pintar_reglas_pro`; la página abre en ella si la PRO está activa): interruptor
`pro_sonidos`, volumen `pro_sonidos_nivel` (suave −5 dB · normal · fuerte +3 dB, `edicion_pro.NIVEL_SONIDOS_DB`) y las tres familias
`pro_sonidos_familias` = movimiento (whoosh) · apariciones (toques/pop) · riser + golpe, cada una con «Oír un ejemplo» (uno distinto por clic, de
`edicion_pro_sonido._archivos`). `edicion_pro.aplicar` salta los sonidos de una familia apagada (`FAMILIA_DE_PISTA` por la pista PRO-*) y suma el
nivel antes de hornear la ganancia en el archivo. Dice el tema actual y que los sonidos de «Simple» siguen con los captions (la PRO no los pisa).

**Un motion, un sonido (v6.13):** `director_sonido.redisenar_pro` miraba lo que ya suena en `sound_events`, que solo escribe el director antiguo; con la biblioteca (lo de fábrica) estaba vacío y cada motion sonaba dos veces, además de caer sobre los acentos de los captions. Ahora lee `estado['sonido_skill']['filas']` (0,45 s de margen y el tope de `sonido_skill.max10`: con el fijo, los captions solos ya lo llenaban y se callaban sonidos legítimos).

## nota — v5.5.7 · el emoji se separaba del caption al moverlo la regla de la cara

`colocar_pro._subir_captions` (y `subir_captions` del .lua) movía TODOS los clips del bloque con el mismo Tilt; el Tilt de un PNG «Fit» (los
emojis) solo se aplica ×min/alto (0,5625 en vertical), así que el emoji recorría ~56 %: con subidas de 500–760 px (medidas en un plan real)
quedaba 250–330 px lejos del texto, o encima al bajar. Ahora en las pistas EMOJI el desplazamiento va ×alto/min, y `_emojis_sin_cara` lee y escribe
la posición del emoji con ese mismo factor (Pan ×ancho/min, Tilt ×alto/min, como `colocar_emojis`).

## ai-sound-director — AI Sound Director (v5.34–5.35, fases 0–6: análisis, voz, AI SFX, música y ambiente, mezcla/QC/Sound Score y la página SONIDO)

**Qué:** el sound designer de GO, ENCIMA de los motores de siempre (`sfx_rules`, `sonidos_extra`, `edicion_pro_sonido`, `rectificador`, `musica_go`,
`ducking`, que quedan como motores internos). Interruptor `ai_sound_director` (pref, **apagado por defecto**; `CINECAPTIONS_AI_SOUND=1/0` lo fuerza en
las pruebas). **Apagado = GO exactamente como antes** (`al_colocar` devuelve el MISMO plan; probado contra el código de HEAD). Solo toca AUDIO: lee
captions, motions, cortes y planes para entenderlos, nunca los cambia. Cualquier excepción → `[AI SOUND] fallback: motor original` y GO sigue.
Plan completo y fases 3–8 (SFX y síntesis, música + ambiente, mezcla/QC/Sound Score, la NUEVA página Sonido = AI Sound Director, incremental,
regresión): `plan_ai_sound_director.md` (notas de la sesión).

**Flujo en GO:** tras `_planificar_pro`, `_director_sonido_arrancar` hace una FOTO en datos simples (`director_sonido.contexto`: palabras, tema,
recorte de pausas, bloques, planes de Efectos y PRO) y arranca `director_sonido.preparar(ctx, res=…)` en un hilo (`ai-sound-director`), que rellena
`res` según avanza: análisis → SONIDOS (fase 3, rápidos) → voz. En `_rectificar_planes`, `_director_sonido_al_colocar` lo recoge (espera ≤ 300 s; si
la voz no acabó, la original se queda pero los sonidos sí van) y `al_colocar(plan, res, video, plan_pro=…)` arma el plan de Efectos (abajo), o
—director apagado tras haberlo usado (`general.json: voz_ai_puesta` / `ai_puesto`)— un plan `solo_ai` que solo limpia. `_colocar_efectos` acepta ese plan.

**Fase 1 — análisis (no cambia nada audible):** `director_sonido_medir` (PyAV en streaming: `trozos`, `Grafo` de ffmpeg, `Sonometro` = ebur128 LUFS/LRA/
true peak, `Analizador` con marcos de 20 ms y finos de 171 ms, `EscritorWav` 24 bits) · `director_sonido_voz.analizar/diagnostico` (fondo medido en
silencios o, si casi no hay, en los HUECOS entre palabras; hum 50/60 Hz + armónicos, hiss, rumble y viento con marcos finos —en 20 ms los graves se
cuelan de la ventana—, resonancias sin la F0 de la voz, plosivas, sibilancia = eses p95 contra las vocales p90, aspereza/barro/aire contra el LTASS,
nivel desigual, clipping en muestras nativas, inteligibilidad 1–4 kHz, `noise_score`) · `director_sonido_musica` (música ya MEZCLADA: fondo cerca de la
voz, tonal, graves que no bajan sin voz y pulso en la envolvente de graves; estados NO_MUSIC_REQUIRED / KEEP_EXISTING / ADJUST_EXISTING / ADD_NEW /
REPLACE_ONLY_IF_ALLOWED sugeridos; Epidemic solo si existe `EPIDEMIC_API_KEY`, nunca leída para guardarla) · `director_sonido_ambiente` (por escena
entre los cortes que ya busca GO: metadata del proyecto → palabras → género PRO → audio del fondo; nunca añade sin coherencia) ·
`director_sonido_identidad` (perfil por tema DERIVADO de su configuración real + paleta del proyecto, cada rasgo con su porqué; las transiciones e
intro salen del plan de Efectos real: desde la 5.21 Efectos no aplica las de `recomendaciones`) · `director_sonido_eventos` (captions, motions con su
metadata real, narrativa HOOK…CTA) · `director_sonido_estado` (`sound_design_project` por huella del video, con `archivos_seguros`).

**Fuentes de audio (decisión del usuario):** la biblioteca local (`2_recursos/sfx_library`, la música vieja) NO alimenta los diseños nuevos:
`legacy_local_assets` = DISABLED_FOR_NEW_DESIGN (se conserva por los proyectos antiguos). Prioridad: procedural a la medida → Epidemic autorizado →
caché profesional aprobada (con metadata) → biblioteca curada → legacy solo tras el Quality Gate → silencio. Hoy (fases 0–2) solo afecta a la
música sugerida: sin proveedor autorizado, NO_MUSIC_REQUIRED con el aviso (`director_sonido_musica.LEGACY_LOCAL`, `proveedores`, `sugerir`).

**Fase 2 — voz:** `director_sonido_voz.restaurar` elige el backend (VoiceRestorationBackend: nivel 0 nada · 1 PyAV + `director_sonido_nr` · 2 RNNoise
solo con modelo validado en `RNNOISE_MODELOS` (hoy ninguno) · 3 externo registrado con `registrar_backend` (hoy ninguno)), prueba la cadena en
extractos (≤ 6 × 10 s; un video corto entero) con fuerza 1 → 0,6 → 0,3 y las GUARDAS antes/después con los MISMOS marcos (ruido musical = picos
espectrales sueltos que aparecen y desaparecen en el fondo, `UMBRAL_EFIMEROS` 3/marco: reducción del director +0,0–0,1, agresiva +4…+12; huecos
espectrales solo en bandas donde manda la voz; pérdida de agudos; inteligibilidad; envolvente de la voz r ≥ 0,9; sobrecompresión). Si DESPUÉS es
peor → menos proceso; si sigue peor → la original. Pasada A (mide), pasada B (copia con ganancia + limitador −2 dBFS; true peak ≤ −1 dBTP, si no se
recorta), comprobación final y misma duración exacta. Nivel = el del original dentro de −18…−12 LUFS (los SFX de siempre se nivelan con la voz
original). Audio con música mezclada: paso alto solo subsónico (35 Hz), sin reducción de ruido ni compresor; si no queda nada que se oiga → nivel 0.
El ambiente que se CONSERVA (calle, gente, naturaleza) limita la reducción a 6 dB; REDUCE, a 10. Copia: `~/DaVinciSubtitles/sound_director/<huella>/
AI_VOICE_<clave>.wav` (caché por huella + recorte + versión). Solo en timelines que armó GO con el video soltado (`_go_tl_listo`); con el audio del
timeline (la mezcla de sus pistas) la voz original se queda.

**`afftdn` NO sirve aquí:** en PyAV baja < 1 dB el ruido rosa a −38 dBFS (ni con perfil `bn` ni muestreando con `sn`/`asendcmd`). La reducción va en
`director_sonido_nr.ReductorEspectral` (numpy: STFT 1024/512 raíz de Hann, ruido por MÍNIMOS ~1,5 s ×2,5 —calibrado con ruido rosa—, Wiener con SNR a
priori «decision-directed», suavizado en frecuencia y caída lenta, TOPE de reducción 6–15 dB). Reconstrucción perfecta (error 0) y sin desfase.

**Resolve (gemelos `colocar_efectos.py` ↔ `CineCaptions_Efectos.lua`):** `_poner_voz_ai` / `poner_voz_ai`: pista «AI VOICE» (mono/stereo como el
original) con UN clip; A1 se apaga (`SetTrackEnable`) SOLO después de comprobar que el clip quedó entero y en su sitio; si algo falla (no entra, no
cuadra con A1, A1 no se deja apagar, hay otras pistas de audio del usuario con clips) la copia se quita y A1 queda encendida. Sin evento: AI VOICE fuera y
A1 vuelve. Pistas `AI MUSIC / AI AMBIENCE / AI SFX MOTION / AI SFX UI / AI SFX IMPACTS / AI SFX TONAL / AI SFX TEXTURE` por NOMBRE (eventos con
`pista`; vacías se quitan). `solo_ai` = solo lo del director. Re-aplicar no apila. `resolve_mcp._ASEGURAR_AUDIO` (final de GO en Studio) ya no
reactiva A1 si AI VOICE tiene su clip (sonarían las dos voces). La pequeña diferencia de fase (≤ 0,2 ms) es la del paso alto IIR, no un retraso.

**Epidemic Sound (`director_sonido_epidemic.py`, solo backend):** clave SOLO de `EPIDEMIC_API_KEY` (o del `.env` de la raíz en desarrollo; Git
ignora `.env`/`.env.*`, la plantilla es `.env.example`); al leerla —también al arrancar la app (`main`)— sale del entorno del proceso para que Resolve,
la IA local y node no la hereden; nunca se imprime, se anota, se guarda ni va a la interfaz (`_sin_clave` limpia cualquier eco del servidor).
API v0 (spec 0.1.17, base `https://api.epidemicsound.com`, `Authorization: Bearer`, `x-partner-user-id` = hash anónimo del equipo):
`/v0/collections`, `/v0/sound-effects/search` (term obligatorio), `/v0/sound-effects/{id}/preview` y `/download`, `/v0/tracks/search`,
`/v0/tracks/{id}/stream` (HLS) y `/download` (mp3 normal 128 kbps 24 h / high 320 kbps 1 h), `/v0/usage` (informar exportaciones de música: fase 4).
Plan gratuito: catálogo completo pero 50 descargas y 100 streams DE POR VIDA y sin licencia comercial. Errores: 401 no se reintenta, 403 = fuera del
plan (la función queda no disponible en la sesión), 406 del CDN ≥ 2 s, 429/502/503 con `Retry-After`, 500 una vez. `acceso()` = prueba segura del
nivel real (sin preview ni descarga salvo que se pidan). `materializar()` = UNA descarga del asset elegido a `sound_director/cache/epidemic/{music,
sfx,ambience}/` + `indice.json` (provider, asset_id, title, category, query, download_quality, local_path, file_hash, project_usage, date_downloaded);
copia válida → sin volver a llamar a la API (sirve sin conexión); duplicados por asset_id + file_hash; lo procesado va a `processed/` (el original
no se toca) y Resolve usa siempre el archivo LOCAL. Pruebas: `herramientas_dev/probar_epidemic.py` (servidor falso, 31) y `--real [--preview]
[--descarga]` contra la cuenta. Si la API falla: procedural, caché o silencio; nunca los legacy.

**Fase 3 — AI SFX (en GO; el director es el ÚNICO dueño del sound design):**
- `director_sonido_diseno.disenar(analisis, ctx)` lee la metadata REAL y decide evento a evento (casi todo LEAVE_SILENT). **Captions**: el instante que
  manda según el estilo (Kinetic: el héroe «pop» 10 f easeOutBack —el golpe cae en p≈0,37, cuando llega a su tamaño— + anillo que se dibuja + cinta que
  gira, `ANIM_KINETIC`; VIRAL: el clip de la palabra clave —shatter = golpe brillante, drag = whoosh corto, select = tic, negrita = pop—; «guion»
  (Temas 2, 4, 5, 6): la palabra clave con su zoom). CAPTION_SOUND_SCORE 0–1 (papel narrativo, importancia, tamaño/zoom/clip, cifra, anillo, distancia
  al último acento; nunca dos a < 2 s salvo una cifra; nada encima de la intro de Efectos) contra el umbral de la paleta (0,55 + 0,3·(0,4 − densidad)).
  El ACENTO de cada tema sale de su carácter (`caracter`): impacto ≥ 0,6 → golpe diseñado · PRO sobria / interfaz → tic · PRO editorial → trazo de pluma ·
  medio → pop (hoy: T1 golpe, T2 tic —su toque por palabra—, T3 por clip, T4 tic, T5 tic, T6 trazo). **Motions**: el MISMO «cuándo» que la PRO
  (`edicion_pro_sonido.momentos`, separado de `disenar` sin cambiar lo que hace: probado igual que HEAD) + eventos visuales de Efectos (corte, énfasis,
  B-roll, icono, pegatina, número); lo que ENTRA pesa más que lo que sale; un motion no suena a < 0,15 s de un acento de caption. **Encima**: riser en
  el gancho (una vez, no con intro de Efectos ni en temas sobrios), risers de la PRO como mucho uno cada 20 s y nunca a < 2,5 s de un golpe, MOTIVO
  tonal (la misma nota) en los datos y en el cierre (CTA), whoosh en cortes secos SOLO en temas enérgicos (transitorios ≥ 0,6: un corte seco en un tema
  sobrio no tiene movimiento que suene). **Densidad**: 2 + 4·densidad sonidos por ventana de 10 s compitiendo por importancia (solo gancho y cierre
  fijos); si un caption pierde su acento, se va entero (anillo, cinta, nota). Cada «Hit» de Simple → REPLACE / REMOVE con su porqué.
- `director_sonido_sfx.fabricar` (modo **híbrido**, el que eligió el usuario en la demo): el mejor archivo de la biblioteca curada que pasa el Quality
  Gate + ajuste semántico y una capa procedural a la medida (sub y clic bajo el golpe, aire bajo el whoosh); si nada pasa, procedural
  (`director_sonido_sintesis`); nunca la `sfx_library` legacy. Alineado al ANCLA (el pico en el fotograma que manda; el riser acaba 30 ms antes), nivel
  RELATIVO a la voz dentro del archivo (golpe −9 dB, whoosh −15, tic −22…; −2 dB más si cae sobre una palabra; la voz prevista = la medida + la
  ganancia de la fase 2; si queda > 1 dB distinta, se rehacen), pico ≤ −1 dBFS, microvariación (tono ±3 %, ±0,7 dB) cuando un archivo se repite (el
  motivo, no: es identidad), WAV 48 kHz/24 bits con nombre por contenido en `sound_director/<huella>/sfx/`. Quality Gate con caché en disco
  (`sound_director/cache/quality_gate.json`). PRUEBA ESPAÑOL (62 s): 16–25 sonidos según el tema en ~1 s (hoy GO pone ~75: 32 «Hit» + 43 de la PRO).
- `al_colocar`: en una COPIA del plan de Efectos, los sonidos de Efectos reciben `decidir_efectos` (los «extra» de la biblioteca de siempre → REPLACE;
  intro / outro / de un efecto visual → KEEP: van con su animación), los del director van con `pista` AI SFX …, `apagar_sfx` = pistas «SFX…» de Simple
  y la PRO queda marcada (`_ai_sound`) → `sonidos_pro` (final de `edicion_pro.aplicar`, tras el rectificador) quita los de los gráficos y deja los de
  «Motions completo» (`origen: motions`, solo marcados con el director al mando). La música sigue igual hasta la fase 4. Lo visual, idéntico.
- Resolve (gemelos): `_apagar_sfx` / `apagar_sfx` APAGAN (no borran: `SetClipEnabled(False)`) los clips de las pistas «SFX…» SOLO si los sonidos del
  director quedaron puestos (o su diseño era silencio a propósito); un GO con el director apagado los vuelve a poner.
- `herramientas_dev/demo_director_sonido.py` renderiza (render de «GO sin Resolve») el Tema 1 en A actual / B procedural / C biblioteca del autor /
  D híbrido / **E fase 3 tal cual la pone GO**, con LEEME de decisiones.
`director_sonido_fuentes` = Quality Gate técnico (clipping, ruido, muestreo, equilibrio, graves, transitorio, fase, bitrate, cresta) **+ ajuste
semántico por el nombre** (palabras ENTERAS; núcleo obligatorio por tipo; objetos concretos —plástico, acero, bate, mesa…— y tonos oscuros en un
video luminoso penalizan; nunca memes/fart/voces/música) + duration/spectral/energy fit + anti-repetición por familia. Lección: sin la parte
semántica la «calidad» técnica aprobaba «…Farts…» como golpe.

**Fase 4 — música y ambiente (`director_sonido_capas`):** `musica`: «Sin música» (control) → NO_MUSIC_REQUIRED · el video ya la trae → KEEP_EXISTING
(no se separa ni se pone otra encima) · hace falta y hay proveedor AUTORIZADO → ADD_NEW: consulta según energía/tono/paleta, VARIAS candidatas con
`music_fit` (BPM contra la energía, duración, mood; fuera solo-preview, explícitas y con voces), UNA descarga (`materializar`), copia procesada en
streaming: bucle con fundido cruzado, fundidos, hueco de EQ 2,5 kHz/350 Hz, nivel bajo la voz medido TRAS el EQ (Media −15 dB) y ducking por frases
(−6 dB al hablar, ataque 0,12 s, suelta 0,45 s) → pista «AI MUSIC» · sin proveedor → NO_MUSIC_REQUIRED + aviso. `ambiente`: lo del original ya lo
trató la voz; lo que se AÑADE (ADD_SUBTLE_AMBIENCE, o el control «Sutil/Inmersivo» con entorno claro) solo de grabaciones autorizadas: escenas seguidas
= un tramo, paso alto 120 Hz, −6 dB a 2,2 kHz, ~−28 dB bajo la voz y −4 dB al hablar → «AI AMBIENCE»; sin proveedor → LEAVE_SILENT. La música de
Efectos (si la hubiera) sale cuando el director pone la suya.

**Fase 5 — mezcla, QC y Sound Score (`director_sonido_mezcla`, `director_sonido.mezclar`):** tras la voz, la mezcla COMPLETA offline (la voz que va a
sonar —AI VOICE o el audio del timeline con Quitar pausas— + cada WAV en su sitio, a 0 dB como Resolve) medida en streaming (`Tira` = WAV por acceso
directo): LUFS/LRA/true peak, recortes, cada evento contra la voz mientras habla (umbral −40 dB bajo SU pico, invariante a su ganancia) y la música
contra la voz. Autocorrección: primero baja SOLO lo que queda a menos de 8 dB de la voz (hasta 2 vueltas), vuelve a medir y solo entonces, si los del
director empujan el true peak por encima de −1 dBTP, baja su bus (nunca la voz). Las bajadas quedan en `estado['mezcla_ajustes']` (como un fader: los
retoques de la página las conservan; cada GO empieza de cero). En los golpes el ancla se fija sobre el pico del sonido FINAL (archivo + capas).
SOUND SCORE = 25 voz + 15 ruido + 15 sincronía + 10 música + 10 consistencia + 15 protección de la voz + 10 mezcla, cada parte de su medida
(`FORMULA`). PRUEBA ESPAÑOL (Tema 1): 89/100, −14,1 LUFS, −3,7 dBTP, sincronía 3 ms.

**Fase 6 — la página SONIDO = AI Sound Director (`director_sonido_ui.PaginaDirector`, motor `director_sonido_sesion`):** `SubtitleApp._asegurar_sfx`
arma esta página (el SFX Lab de antes solo si la nueva no se pudiera construir: red técnica, no una página a elegir). Cabecera (interruptor, Tema, AI
Sonic Style, video, Sound Score en un anillo: un clic da el desglose), estado con ✓ (voz, ruido —«es música, no ruido» si la trae—, música, ambiente,
sonido de motions, mezcla, master), acciones (▶ Original / ▶ AI Sound = mezclas reales de 15 s desde el instante elegido, Deshacer todo, Aplicar a
Resolve —solo tras un GO con el director; plan `solo_ai` por `efectos_visuales.aplicar`—, Rediseñar sonido), controles (Estilo + intensidad,
densidad, prioridad de voz, música, ambiente; AUTO = sin clave en `ai_sound_controles`), la línea (VIDEO · VOZ · MÚSICA · AMBIENTE · SONIDOS IA; clic =
el sonido más cercano, otro clic en el mismo sitio pasa al siguiente solapado), el inspector (diseño IA, por qué, importancia; Oír, Menos…/Más… con
sus opciones, Regenerar, Silenciar, Bloquear) y «Dile a AI Sound Director…» (reglas en español: menos/más sonidos, la voz más clara, estilos, sin
música/ambiente, «quita el sonido de X», «rediseña el inicio/el final», «como estaba»). Los retoques van a `estado['ajustes']` por la `clave` del
evento (origen|caption|tipo|instante) y SOLO ese evento se rehace (los demás reutilizan su WAV: el nombre es su contenido); «Rediseñar» sube la ronda
(otras variaciones, lo bloqueado se queda). Si el video de Inicio no pasó por GO con el director, la página enseña el último que sí (lo dice). Sin
globos: todo en una línea de estado. Textos traducidos (5 idiomas).

**v5.37 — el director se encarga de TODO (el usuario: «en el Tema 1 aún suenan las reglas viejas y la página no hace nada»):** tres fallos
encontrados con el Registro, `contexto.json` y una lectura del timeline: (1) `efectos_visuales.aplicar` no pasaba `apagar_sfx` al plan de Resolve,
así que las pistas SFX/SFX 2 de las reglas quedaban encendidas — ahora va en `datos`; (2) `_preparar_sfx` mandaba los sonidos de `sfx_rules` a
Resolve aunque el director estuviera encendido — ahora devuelve `{}` (los `sfx_eventos` se quedan en los bloques para las decisiones del director);
(3) el Tema 1 neón llega sin los `runs` del tema (los arma el kit en la PRO): `director_sonido_diseno._momento_caption` usa la línea `main` (la
palabra principal entra con el «pop»). Los sonidos que la PRO arma AL APLICAR (kit neón, gráficos, Motions completo) ya no se borran sin más:
`director_sonido.sonidos_pro` → `redisenar_pro` los REHACE en su mismo instante (pico del WAV original + `ini`), tipo por pista (PRO-WHOOSH/RISER/HIT)
o por lo que describen (pop/tic), nada a < 0,15 s de un acento de caption ni encima de un motion que el director ya sonorizó, densidad por ventanas
de 10 s con lo del director, `fabricar` híbrido; quedan en `pro_sound_events`/`pro_sfx_plan` (si falla: fuera, salvo Motions completo). El
director viene ENCENDIDO por defecto (`activo`: sin preferencia = sí; «apagado» sigue siendo GO como antes).
**Biblioteca del autor entera (`director_sonido_biblioteca`):** índice de TODO su material (EFECTOS SONIDO + BODAS & XV SONIDOS + «Mis sonidos» =
`sound_director/biblioteca`, para lo que añada o descargue con licencia) por CARPETAS (IMPACTOS, Pads_Drones, Chord Hits, AMBIENTE…) y, si no,
por las palabras núcleo del nombre; fuera canciones, memes, gritos, aplausos, animales, melodías, bucles a tempo y el obturador de cámara.
3 105 archivos: 1 081 whooshes · 187 golpes · 634 risers · 392 tonales · 53 clics · 5 trazos · 676 camas de score · 77 ambientes. A disco
(`cache/indice_biblioteca.json`, se rehace si cambia una carpeta de primer nivel o a los 7 días). `director_sonido_fuentes.candidatos` añade 60 por
tipo (semántica primero, repartidos por packs) y `_palabras` lee también la carpeta (+ palabras en español: SELECCION, POSITIVO, risex, chord…).
**Música sin Epidemic:** `director_sonido_capas._musica_del_autor` = cama de score de sus colecciones de Film Score (modo mayor si el video es
luminoso, menor si es sobrio; nada oscuro en un video luminoso), Quality Gate, una por video (hash), mismo proceso (bucle, EQ, ducking por
frases) y 2 dB más baja (−17 bajo la voz, −23 cuando habla). También si nada de Epidemic encaja. **Ambiente:** `_ambiente_del_autor` = la
grabación del autor de ESE entorno (`AMBIENTE_DE`: calle, naturaleza, agua, gente, café, viento…; lluvia solo donde llueve); un entorno sin
grabación (interior) → silencio.
**La página hace de verdad:** cada cambio (control, retoque, Rediseñar, Deshacer, «Dile…») va SOLO a Resolve en el mismo hilo
(`director_sonido_sesion.aplicar_al_momento`: si el último GO fue con el director y Resolve está abierto; si no, queda pendiente). Cabecera con
«En Resolve y al día · hh:mm» o «Hay cambios que aún no están en Resolve» (y «Aplicar a Resolve» pasa a botón principal); secciones con título;
fila «Material» (cuánto material de las bibliotecas); carril MOTIONS PRO (los rehechos y los callados); el inspector dice qué archivo de la
biblioteca eligió o si se sintetizó; anillo del Sound Score más grande. Descargas CC0 (Kenney) o Sonniss: solo con el permiso del usuario, a «Mis
sonidos».

**Probar (sin el Resolve del usuario):** `python 1_codigo/herramientas_dev/probar_pagina_director.py` (la página: motor + Qt sin pantalla, capturas
PNG; 43) y `python 1_codigo/herramientas_dev/probar_director_sonido.py --fase 0|1|2|3|4|5|todo [--salida X] [--muestras Y]` (322; fase 4 con el
Epidemic FALSO de `probar_epidemic.py` sirviendo audio de verdad; fase 5 compara la mezcla medida con una suma independiente). También con Python 3.15.1
(`6_compilacion/venv315`).
(fase 3: los 6 temas con PRUEBA ESPAÑOL —silencio mayoritario, WAV, densidad, anti-repetición, golpe ±1 fotograma, identidad, «Hit» viejos—,
`al_colocar`/`sonidos_pro`, fallback, `colocar_efectos.py` y el `.lua` (con y sin io) apagando Simple, GO de punta a punta; 290 en total)
(Registro a una lista, prefs en memoria, estado en la salida; Resolve falso `herramientas_dev/resolve_falso.py` para el `.py`, LuaJIT/lupa para el
`.lua`, con y sin io; voz limpia de referencia con SAPI por COM `herramientas_dev/_voz_sapi.py` + fondos: ruido + hum, música sintética, ambientes de
`sfx_library/Ambientes`, aire acondicionado; regresión «apagado = HEAD» con `git show`; de punta a punta GO → `efectos_visuales.aplicar` → Resolve
falso). Deja VOICE_ORIGINAL_* / VOICE_AI_* para escuchar.

### Revisión de la página Sonido — 21 de octubre de 2026

Cambio limitado al contenido de Sonido y su lógica. La navegación, `isla_ui`, `qt_kit`, Inicio, los estilos globales y la versión quedan intactos.

`PaginaDirector` conserva los componentes Qt existentes. La línea, el tramo A/B, Aplicar y la lista de eventos aparecen antes de los controles y del diagnóstico. El inspector se coloca al lado a partir de 1000 px de ancho útil y debajo en ventanas menores. Los seis controles usan los Combo existentes; sus preferencias siguen siendo globales y se indica que también afectan a próximos GO. El diagnóstico conserva sus ocho estados, plegado de inicio. Las acciones se llaman «Crear otra versión» y «Restaurar diseño IA».

Los cambios de la página se guardan localmente y quedan pendientes: solo «Aplicar a Resolve» envía. La página bloquea los controles afectados durante un trabajo, conserva la frase si se rechaza o falla, mantiene los errores visibles y muestra «Medición pendiente» cuando el score quedó desactualizado. La lista permite elegir con las flechas y escuchar con Enter. La selección también mueve el tramo A/B.

`director_sonido_sesion.resumen` respeta el video elegido; no lo sustituye por el último diseñado. Los pedidos con negación no pueden caer en su regla positiva; los controles por tramo no compatibles piden aclaración sin ejecutar. Una orden combinada de capas y sección recalcula ambas partes.

El último GO guarda destino (proyecto, timeline e ID cuando existe) y sesión. Preparar el plan deja pendiente; `confirmar_colocacion` confirma solo tras éxito real y si la sesión sigue vigente. `Aplicar` compara el destino antes y después del envío. Los gemelos `colocar_efectos.py` y `CineCaptions_Efectos.lua` comprueban `destino_ai` antes de tocar bins o pistas; sin ese campo conservan el comportamiento previo. En Free, la comprobación autoritativa ocurre dentro del script. Un GO antiguo sin destino pide repetir GO para vincularlo.

`cerrar_preparacion` congela el resultado compartido mediante un candado: después del límite de espera, el trabajador puede terminar su cálculo pero no publicar ni sobrescribir el diseño colocado. Si GO reconstruye automáticamente un timeline tras un fallo, `revincular_colocacion` renueva solo su sesión/destino antes de repetir, conservando el audio. No se revincula ante un cambio manual de destino.

Pruebas aisladas: página/motor 48; fase 0, 32; sesión segura, 17; guardia Python/Lua con y sin io, 32; ciclo y resultados tardíos, 7. Todas pasan. Sin Resolve real ni preferencias del usuario. Capturas y mediciones en `4_diseno/propuesta_sonido/auditoria_2026_10_21/implementacion/`: a 1240×900 la línea empieza en y=298 del área útil (antes y=789), con inspector y acciones visibles.

**Página SONIDO = «elige una versión» (v5.42, diseño C elegido por el usuario: «la página de sonido me estresa»):** a la vista solo «Sonido», el video · Tema N, una pastilla de estado (En Resolve y al día / Cambios sin aplicar / Listo para aplicar / Haz GO…), el cuadro del video en su formato (`VistaVideo`, un cuadro a 1/4 leído con PyAV en un hilo) con ▶ y «Antes | Con sonido», y tres `TarjetaVersion`: Suave · Cinemática (la que diseñó la IA = controles en Auto, «Recomendada») · Con energía. Cada versión es un juego de los controles de siempre (`VERSIONES`, solo estilo/intensidad/densidad/música; voz y ambiente son del usuario): elegirla = `poner_control` + `_rehacer(capas=True)` en un hilo, queda pendiente; ▶ en otra la prepara, la elige y suena; `version_de(controles)` dice cuál está (None = ajustada a mano). Si el video ya trae música, las descripciones dicen «respeta la música del video». «Ajustar a mano» (plegado) guarda el interruptor del director, la línea con su inspector y los seis controles. Fuera de la página: el Sound Score, «Dile a AI Sound Director…» y el diagnóstico (el motor los sigue calculando). Pruebas: `herramientas_dev/probar_pagina_director.py` (53).

## sonido-biblioteca — Sonido con la biblioteca del autor (v5.43: reemplaza el diseño de SFX del AI Sound Director y su página)

**Qué:** el sonido de GO lo decide `sonido_skill` con la biblioteca del autor (carpetas `01_SFX/NN_CATEGORIA`, prefijo `CATEGORIA - `) y las reglas de su `MAPA_SFX.md`. **Dónde vive (2026-10-27, pedido del usuario: «es algo vital del programa»):** `CineCaptions/5_SFX` (8 GB con la música y los videos de creadores; en `.gitignore`: no va a Git ni al instalador, parte de la música no se puede redistribuir); `Desktop\SFX` queda como ENLACE (junction) a ella, así la skill, `aprobados.json` y el .exe siguen igual. `biblioteca()` prueba la preferencia, `LIB_PROPIA` (5_SFX) y `LIB_AUTOR` (Desktop\SFX); `sonido_musica._de_la_skill` busca la medida de la skill con las dos rutas. La mudanza la termina `5_SFX/00_TERMINAR_MUDANZA.ps1` (con Claude cerrado: sincroniza, comprueba, crea el enlace y manda la carpeta vieja a la Papelera). Es el MISMO motor que la skill de Claude «sonorizar-sfx» (`~/.claude/skills/sonorizar-sfx/scripts/proponer_timeline.py`): `REGLAS`, `POOLS` y `ESTILO` deben quedar iguales en los dos. Decisión del usuario (2026-10-23): esta lógica reemplaza al AI Sound Director.

**Mac sin avisos de permisos (v5.88):** en la Mac `biblioteca()` NO mira `~/Desktop/SFX` (`LIB_AUTOR`, solo existe en el Windows del autor): macOS pregunta «¿Permitir acceso a tu carpeta Escritorio?» en cuanto una app mira dentro, y salía en el primer GO de cada cliente. Igual la limpieza del arranque (`_podar_renders_viejos`) ya no mira Descargas en la Mac. Banco: `mac_no_toca_escritorio_ni_descargas_por_su_cuenta`.

**Eventos (sin mirar el video, de la metadata REAL de GO):** `etiquetas_de_go(ctx)` lee `director_sonido_eventos.captions` (palabra clave `main` → «Palabra clave» en el segundo donde Simple ponía su toque, `sfx_eventos`; clips `k ring/line trazo` → ARO = KINETIC; VIRAL shatter → acento, drag → swoosh, select → tic; `k hero` → golpe en p≈0,37 de 10 f; dinero en la clave o en una frase DATA → DINERO), `motions` (Efectos: corte, icono, número, pegatina, énfasis, B-roll; PRO por el nombre de la pieza: barra/mapa → carga, check, toggle, notificación, logo, calendario → página, glitch, neón…; kit neón: barrido → shine) y los `cortes` de GO (swoosh corto). La narrativa (`_rol_en`, `PESO_ROL`) da la fuerza para elegir los acentos.

**Decisión (`elegir`, `asignar`):** acento = el texto grande más fuerte de cada ventana de 4 s (no en ventanas seguidas); si dos chocan (< 0,25 s, o < 0,5–0,6 s entre pops) gana la prioridad mayor; máx. 2 impactos (logo + brillo); tope por ventana de 10 s según el estilo (v5.48: la densidad de los creadores, ver abajo; los subtítulos chicos solo suenan en cinética). Estilo: preferencia `sonido_estilo` o por el pack (VIRAL → cinética, Referencia/guion → elegante, el resto dinámico). Gancho (riser) solo si Efectos no puso ya una intro con sonido (`intro_con_sonido`). Variantes: `Elector` (v5.48, ver abajo), nunca la misma familia seguida.

**Archivos y nivel:** `catalogo()` usa `catalogo_sfx.json` de la biblioteca (lo escribe la skill: duración, PICO, fin audible) o mide con PyAV y guarda en `sound_director/cache/catalogo_biblioteca.json`. `hornear` escribe cada SFX recortado (whoosh = pico + 1 s; cola en silencio fuera), con fundido de 0,2 s y su nivel DENTRO del WAV (Resolve ignora el volumen de clip por script): pico objetivo por categoría −3 dB con voz, ≤ −1 dBFS, en `sound_director/<huella>/sfx_biblioteca/`. El PICO de cada sonido cae en el frame del evento (`ini = segundo − pico`).

**Enganche en GO:** `_director_sonido_arrancar` → si la preferencia `sonido_skill` (encendida por defecto) → `sonido_skill.preparar(ctx, res)` en vez de `director_sonido.preparar` (si el interruptor del director estaba apagado se enciende: su tubería es la que coloca). `res['sfx']` tiene la forma de `director_sonido_sfx.fabricar`, así que `al_colocar`, las pistas `AI SFX …`, `apagar_sfx` de Simple, `confirmar_colocacion` y `director_sonido_sesion.aplicar` siguen iguales. El diseño queda en el estado del video (`sfx_plan`, `sonido_skill`) y la foto de GO en `contexto.json` (para rehacer sin GO).

**Página SONIDO = editor visual A+B (`sonido_skill_ui.PaginaSonido`; el usuario eligió combinar dos propuestas):** la página del AI Sound Director ya NO se muestra (`director_sonido_ui.py` sigue en el código: lo usan pruebas y el MCP). Todo en un desplazable vertical: cabecera (logo, video · sonidos · estilo, «● cambios sin aplicar», «Rehacer», «Aplicar a Resolve»); (B) cinco `TarjetaEstilo` (Automático, Elegante, Dinámico, Lista, Cinética), `AroTipos` (cuántos de cada pista), Gancho al inicio / Fiesta o mar y la carpeta; (A) `CuadroVideo` (el fotograma del momento elegido con su etiqueta; clic = escuchar) e inspector (`IconoGrande`, tipo · segundo, archivo · pista, `Onda` del WAV horneado, POR QUÉ, ▶ Escuchar · Otra variante · ◀/▶ un fotograma · Quitar = `sonido_skill.editar`, y la revisión); (A) `LineaTiempo`: tira de fotogramas, onda de la voz, un carril por pista con bloques de color (ícono dibujado `pintar_icono` + onda), línea en el PICO, cabezal rojo en el momento elegido, zoom −/+ (elegir centra el editor ahí); (B) `TarjetaMomento` por sonido (fotograma, segundo, ícono, nombre, onda, porqué; clic = elegir). Datos: `resumen` + `visual(video, filas)` (miniaturas por segundo con PyAV solo de fotogramas clave —`skip_frame='NONKEY'`, rotación como `cuadro_del_video`—, voz en 1200 barras, ondas de cada WAV; caché `miniaturas/` + `visual.json` en la carpeta del video: ESPAÑOL 8,3 s la 1.ª vez, 0,5 s después). Pruebas (scratchpad, sin Resolve, aislado): Tema 1 real sobre ESPAÑOL.mov, PRUEBAS (7).mp4 y «3 things from beginner to pro.mp4»: palabras clave con sonido 34/35, 49/49, 35/35; aros → KINETIC 19/20, 23/24, 15/15; 50, 53 y 39 sonidos; miniaturas 63/85/77; TODO PASA.

**Lo aprendido de los creadores (v5.48):** la skill midió 70 videos de 5 creadores de Instagram y el usuario pidió llevarlo a la página. (1) **Solo sonidos curados** (`curado`): nunca `17_EXTRAIDOS_REFERENCIAS`, `_DE_REFERENCIAS` ni `solo_ejercicio` (los recortes sacados de los videos de creadores le sonaron «de primaria»). (2) **`Elector`** igual al de la skill (`apoyo_decision.Elector`): por pool 1 principal + `VARIANTES_POR_ROL` = 3 de otras familias (`familia` del catálogo), nunca la misma familia seguida, ningún archivo en más del `TOPE_REPETIR` = 40 % de su pool; si un pool se queda sin lugar, `RESPALDO` da el vecino (antes rotaba por TODO el pool: 19–23 archivos distintos en un video; los creadores usan 3–4 por tipo). (3) **Lo aprobado primero** (`usos_aprobados`, `pools_de`): las filas de los CSV de `_datos_catalogo/aprobados.json` pesan 5 y las réplicas de creadores (`00_REFERENCIAS_CREADORES/*/*/EJERCICIO - linea de tiempo.csv`) 1; el pool se ordena por ese peso. (4) **Densidad de los creadores** (`densidad_creadores` de `~/.sonorizar-sfx/datos/refs.json`, estilos con ≥ 5 videos; `max10`): elegante ~3, dinámico ~7, cinética ~16 por ventana de 10 s (antes 7/11/16); sin datos, `DENSIDAD_ESTILO`. (5) El brillo tras un impacto no entra si cae a < 0,25 s de otro sonido. Medido sobre el GO real de ESPAÑOL.mov (62 s, 60 eventos): elegante 30 → 11 SFX, dinámico 50 → 30, cinética 53 → 53; archivos distintos 19–23 → 7–10; 0 extraídos; revisión sin avisos.

**Música (v5.48, `sonido_musica`):** con `sonido_skill` encendido ahora SÍ hay música, de `02_MUSICA` de la biblioteca (mismo criterio que `musica.py` de la skill: `MOODS` y `puntuar` iguales). Carpetas: las del ánimo por las palabras del video y el pack (`carpetas_para`; «Fiesta o mar» suma fiesta y reggae chill) y, si nada encaja, las que más usan los creadores (`DE_CREADORES`: lo-fi, reggae chill, corporativa, house). En cada pista el mejor arranque EN UN COMPÁS (`puntuar`: cortes de GO y golpes whoosh/impacto/riser/glitch/flash en el beat 45 %, energía pareja 25 %, que no sea intro muda 20 %, cierre en compás 10 %); 3 opciones de carpetas distintas (`candidatos`). Medidas de cada pista: la caché de la skill (`~/.sonorizar-sfx/cache/musica`, librosa) o `bpm.py` + energía por pulso en `DaVinciSubtitles/musica_biblioteca_medidas.json`. `hornear`: tramo con fundidos 0,5 s / ~1,5 s, ducking suave (`ducking.curva_de_ganancia`, −4 dB al hablar) y −6 dB bajo la voz MEDIDO después del ducking (`sfx_rules.nivel_de_audio`; el usuario la quería así: a −20 y −11 no se oía), pico ≤ −1 dBFS; sin voz, −20 dB. Las 3 se hornean en `sound_director/<huella>/musica_biblioteca/`; la 1.ª queda elegida: `res['capas']['musica']['plan']` (GO la coloca en `AI MUSIC` con `al_colocar`, y la música de Efectos sale) y `estado['music_plan']` (lo que pone «Aplicar a Resolve»). Pistas de Kevin MacLeod: `credito` (bloque de `CREDITOS.txt` de su carpeta, CC BY 4.0 obligatorio). Preferencia `sonido_musica` (encendida por defecto). Página: tarjeta «Música» con las 3 opciones + «Sin música» (`sonido_musica.elegir` → pendiente), ▶ Escuchar, carpeta · BPM · nivel, crédito y su interruptor. Prueba (scratchpad, ESPAÑOL.mov): Fuego / Jamaican / Ocean, música 6,0 dB bajo la voz medida, cambiar de opción y «Sin música» cambian `music_plan`, `plan_para_resolve` lleva 31 SFX + 1 AI MUSIC; 6 s la primera vez.

**Pulido de la página (v5.48, el usuario eligió A + C entre 3 propuestas renderizadas con la página real):** (1) la `LineaTiempo` dibuja solo los carriles que suenan (`carriles`, `alto_total`; el alto del desplazable se ajusta en `_pintar`) y un carril **Música** (`COLOR_MUSICA`) con la onda de la pista elegida y su nombre (`_musica_linea`: la onda se lee una vez y queda en memoria); (2) el inspector ya no deja un hueco: cuadro del video 200 × 356 y **◀ Anterior · n / N · Siguiente ▶** para recorrer los sonidos; (3) textos: la música dice «Deporte · 144 BPM · debajo de tu voz, baja sola al hablar», la biblioteca solo el nombre de la carpeta, el estado no repite «cambios sin aplicar» (la pastilla de la cabecera ya lo dice; `_estado` oculta la línea vacía) y el crédito solo aparece si la pista lo pide; (4) **momentos compactos**: `TarjetaMomento` de 268 × 78 (miniatura, tipo · segundo, archivo, porqué) en vez de la foto grande de 330 px: la página queda ~250 px más corta. Los bloques de la página se arman en `bloques` y se añaden en un orden fijo. Arnés de captura con fuentes reales (no `offscreen`): ventana en x = −5000, `qt_kit.crear_app()`, la hoja de estilo del raíz con selector `#raiz` (un `background:` sin selector pisa los botones primarios).

**Captions primero, más sonidos y colocación exacta (2026-10-27; el usuario: «muy pobre, no tiene línea de captions, los sonidos no se aplican bien y son muy pocos»):** (1) en ESPAÑOL.mov el tope de 10 s se comía 20 de las 33 palabras clave para dejar swooshes en los cortes: `_peso` hace que los captions y las piezas animadas ganen a lo que es `RELLENO` (cortes, transiciones, íconos, tarjetas) al chocar y al pasar del tope; (2) `max10` = el MAYOR entre la tabla `ESTILO` (7/11/11/16) y la densidad de los creadores (con solo la de los creadores, dinámico ~7, no cabían los cortes): dinámico 30 → 50 sonidos, 34/35 captions con su sonido y 15 cortes; (3) `hornear` alinea el `punto_sync` del catálogo (ataque, pico o fin, como la skill) y no el pico (hasta 160 ms de error en un riser); si el sonido empezaría antes del 0 se recorta su comienzo en vez de correrlo (error de colocación medido: 0 ms); (4) carril **Captions** en la `LineaTiempo` (`bloques_captions` → `guia['bloques']`; diseños viejos los leen de `contexto.json`): cada bloque con su palabra clave en blanco y una marca en el momento de la clave, verde si tiene su sonido (`sonido_de`, ±60 ms) y gris si no; clic en un caption con sonido = elegirlo.

**Tema 1 con reglas fijas (2026-10-27; el usuario: «el Tema 1 aprende así, ya sabes cómo poner SFX ya que no cambia; hay sonidos que no van»):** probado con un GO real de Tema 1 sobre SOLO VOZ.mov (sin Resolve). Los bloques que GO le pasa al sonido no traen la animación, pero el Tema 1 la escribe en `DaVinciSubtitles/{video}.{idioma}.kinetic.json` (`runs` por bloque: `k hero / ring / line / tape / label / serif / script` con su `t`): `cues_kinetic` lo lee (solo si sus bloques coinciden con los de este GO) y `etiquetas_tema1` aplica las reglas de la biblioteca (`03_CAPTIONS_TAP_TECLEO/TEMA_1/00_REGLAS_DE_USO.txt`, MAPA_SFX.md): **un sonido por bloque**; si se dibuja un aro o subrayado → **KINETIC** («va en TODO caption con aro»; `SIEMPRE_SU_SONIDO`: sin tope ni vecino, rota sus variantes de tono) que EMPIEZA en el primer cuadro del trazo (`hornear` alinea su ataque, no su golpe de 0,34 s); si no, el golpe del **héroe** en su rebote (`HEROE_GOLPE` = p 0,37 de 10 cuadros); si solo hay pegatina, `pegatina` → burbuja (`REGLAS_CC`); label, serif y script no suenan. Arreglos de paso: «QUETZALTENANGO» contaba como dinero (`DINERO_RX` ahora con palabras enteras); el riser del gancho solo si el primer momento llega a `GANCHO_MIN` = 0,45 s (si no, quedaba una cola de 0,06 s); un «corte» antes de `CORTE_MIN` = 0,3 s es el comienzo del video. Antes: 53 sonidos con 2–3 por bloque, aros sonando 0,34 s antes del trazo y el pop en la primera línea en vez del héroe; ahora: 50 (35 bloques con exactamente 1 sonido, 18 KINETIC al cuadro, 15 cortes), revisión sin avisos.

**Pulido de aros y pops (2026-10-27; el usuario: «los aros… bájales el sonido y hazlo variado para que no se repita siempre exactamente; en el texto principal, tap o pop, mejóralo»):** medido: el KINETIC es casi todo siseo (timbre ~10 kHz) y sonaba al nivel de la voz (−0,8 dB); «POP 3» es un golpe grave (174 Hz, cola 0,22 s) que suena a tocar una puerta. `PULIDO` por pool (`kinetic`, `pop`, `acento`) y `pulir` en `hornear`: a cada sonido su propio tono (±3,5 / 4 / 2,5 %), nivel (±1,5 / 1 / 0,8 dB) y brillo (corte de agudos al azar 6–9,5 kHz en el KINETIC), corte de graves (180 / 140 / 110 Hz) y fundido final corto; azar FIJO por sonido (rehacer da lo mismo). Nivel: KINETIC −9 dB (el usuario lo pidió dos veces: queda ~12 dB bajo la voz; antes −0,8), pop −1,5 dB, acento −1 dB. `POP_FUERA` saca «POP 3» de los pops de caption (el héroe suena con TAP_POP, POP 2, 5, 6…). Resultado en SOLO VOZ: 18 aros con 17 versiones distintas, 10 pops todos distintos.

**Motions del Tema 1 con su sonido (2026-10-27; el usuario: «los motions no tienen SFX»):** los motions del kit neón (`plan_pro['kitneon_motions']`: notificación, tarjetaInferior, barrido, órbita, avataresArco, interruptores, lineaIcono, etiquetas, tarjetaRuta, tarjetasProducto, checks, avión, logoCierre) no sonaban: `al_colocar` le quita a la PRO sus sonidos (`_ai_sound`) y el motor no los leía (`director_sonido_eventos.motions` solo mira `piezas`). `motions_neon` (de `kitneon_motions` o de las piezas `neon_motion`) + `etiquetas_neon`: cada pieza con sus TIEMPOS INTERNOS y su sonido fijo, calibrado con la línea de tiempo aprobada de SOLO VOZ (el mismo kit): notificación → NOTIFICACION (+0,18 s) · tarjeta que sube / de ruta / de opciones → swoosh corto (`sube`) · barrido → whoosh 0,1 s antes de su centro (`barrido_kit`) · órbita, avatares, chips, etiquetas → burbuja · cada interruptor → ACTIVAR ON (+0,08 s; `SIEMPRE_SU_SONIDO` como el KINETIC) · ruta → CARGA (+0,3 s) y último hito → POSITIVO · tarjetas en cascada → UI tarjeta cada 0,2 s (`tarjeta_kit`) · checks → ACTIVAR ON y el último POSITIVO · logo de cierre → SHINE (`logo_kit`); avión y degradado no suenan. Tipos nuevos en `REGLAS_CC`. Prueba (SOLO VOZ con los motions de `escena_motions`): 17 sonidos de motion, casi todos a ±0,1 s de los aprobados; los 8 que no entran chocan a < 0,25 s con otro (un sonido cubre los dos, como en lo aprobado).

**Al cuadro: el sonido empieza con la animación (2026-10-27; el usuario: «está desfasado, el video pasa y el sonido después… que el SFX empiece justo en la animación; hay SFX que tienen milisegundos vacíos»):** medido sobre el render de GO (el héroe «HACIENDO» empieza a entrar en 3,77 s y el pop sonaba en 3,89: `HEROE_GOLPE` lo ponía en p≈0,37 del rebote) y sobre cada WAV: (1) `sin_silencio_inicial` quita el silencio del comienzo de cada archivo (deja 2 ms y un fundido de entrada de 2 ms: sin clic); (2) todo lo que APARECE (pop, aro, burbuja, notificación, interruptor, check, tarjeta, carga, brillo) alinea su PRIMER sonido audible (−30 dB del pico, `UMBRAL_INICIO`) con el primer cuadro de su animación; solo lo que SUBE hacia un momento sigue con el sync del catálogo (`SYNC_CATALOGO`: whoosh/swoosh al corte, riser, acento —regla de la biblioteca: empieza 0,34 s antes de la palabra—, impacto, flash), salvo la tarjeta que sube (`ARRANCAN_CON_LA_ANIMACION`); (3) `HEROE_GOLPE` = 0 y los motions del kit sin los adelantos de la línea aprobada (+0,08…+0,2 s). Medido después: pops, aros, burbujas, notificación, interruptores, tarjetas, carga y brillo suenan a +0–2 ms del primer cuadro (antes hasta +0,6 s); silencio inicial de los WAV ≤ 2 ms. Ojo al probar con SOLO VOZ.mov: ese video YA trae captions y motions grabados de una edición anterior con otros tiempos; para juzgar la sincronía usar el render de GO.

**Nunca sonidos hechos por IA (2026-10-27; el usuario: «NO USES SONIDOS CREADOS POR IA»):** `hecho_por_ia` (igual en la skill: `apoyo_decision.hecho_por_ia`) = el campo `generado` del catálogo (`variante`: 76 copias de tono «v±Nst» en `_VARIANTES`; `sintetizado`: 49 de `_SINTETIZADOS`; `tema`: 15 de `TEMA_2…6` armados por la skill) o esas carpetas; `curado` los deja fuera. Quedan solo grabaciones reales (la skill: 85 aptas para video nuevo). En el Tema 1 el KINETIC y el ACTIVAR ON pasan a ser UN archivo real cada uno: la variedad de los aros sale solo del `PULIDO` (nivel, brillo y tono leve por sonido); la revisión avisa «faltan variantes» de kinetic y boton_on (grabar o conseguir más versiones reales).

**Tema 1 solo captions ≠ Tema 1 con PRO (2026-10-27; el usuario: «estás confundiendo el Tema 1 solo captions con el PRO, hay sonidos donde no deberían ir»):** video base para pulir = ESPAÑOL.mov crudo con Tema 1 (GO sin Resolve, `herramientas_dev/probar_go_sin_resolve.py --tema Kinetic`, sin PRO). Ahí sonaban 15 whooshes en los cortes del video: con el Tema 1 los cortes de GO (`ctx['cortes']`) ya NO suenan; cada sonido sale de un caption (35 bloques → 35 sonidos: 18 KINETIC, 10 pops, 7 acentos). Un corte solo suena si lo anima alguien: transiciones de Efectos (sus eventos `corte`) o barridos del kit en la PRO (`etiquetas_neon`).

**Los SFX viajan en el .exe (v5.56, el usuario: «el Tema 1 no está poniendo SFX»; «los SFX ya deben de venir en el exe»):** en su equipo `Desktop\SFX` ya no existía (ni enlace ni carpeta) y el .exe solo buscaba ahí y en 5_SFX junto al código: `biblioteca()` caía en «Mis sonidos» vacío → «0 sonidos de la biblioteca», y como el director ya había apagado los 35 de Simple, el GO salía sin ningún SFX. Ahora `3_compilar/empaquetar_sonidos.py` (lo corre `Construir_Instalador.ps1` antes de PyInstaller; `--comprobar` dice si está al día) copia a `2_recursos/biblioteca_sonido` SOLO lo que GO puede poner: los archivos curados de los grupos de `POOLS` (`pools_de`: 66 archivos, 12,7 MB, grabaciones reales) y `catalogo_sfx.json` con esas entradas; sin música ni videos de creadores (no se pueden redistribuir: con ella GO va «sin música»). Va en los dos .spec (Windows y Mac). `biblioteca()` la prueba tras 5_SFX y Desktop\SFX (`lib_incluida`, `INCLUIDA`). Respaldo: si no hay ninguna biblioteca (`disponible()` = False), GO NO apaga los sonidos de Simple (`_preparar_sfx`: la condición del director) ni arranca el sonido (`_director_sonido_arrancar`, aviso en el Registro). Probado como el .exe (`sys.frozen`, sin 5_SFX ni Desktop\SFX) con la foto real del GO de ESPAÑOL.mov: 36 SFX (20 KINETIC en los aros, 15 pops del héroe, 1 riser) en 5,3 s, decisiones IDÉNTICAS a las de la biblioteca completa. Otra causa del mismo GO: una vista real en mitad de GO (tema `vista-real-previo`). Tras la revisión adversarial: `disponible()` solo es True si de la biblioteca SALEN sonidos (algún grupo de `pools_de` con archivos; en caché por carpeta y fecha, 0,1 s la primera vez) y la preferencia `sonido_biblioteca` solo vale si trae `01_SFX` (si no, tapaba la copia incluida); `Actualizar_Windows.ps1` corre `empaquetar_sonidos.py` antes de la huella (con `-Comprobar`, `--comprobar`: un cambio en 5_SFX ya dice «DESACTUALIZADO»). Probado en Resolve Studio real con «🥊🔥 ¡VENTAS ESPECIALES…!»: 9 bloques → 9 SFX de la biblioteca en las pistas AI SFX.

**Pendiente:** con `sonido_skill` encendido NO se hacen la voz restaurada ni el ambiente del director (para tenerlos, apagar el interruptor de la página); los aros solo se ven si los bloques traen sus clips `k ring…`. (El nivel fijo de los SFX, −3 dB con voz, ya sigue a la voz medida desde la v5.93: tema `sonido-oido`.)

**Página SONIDO «Mezclador» (v5.67, propuesta C elegida por el usuario entre 3 renderizadas):** tres columnas sin desplazable general sobre el cielo de constelaciones (`proyecto_ui.CieloDePagina` en `_pagina_sfx`, que no repinta las zonas de las tarjetas: `PaginaSonido.zonas()`). Izquierda (330): logo, video · sonidos, «● cambios sin aplicar», estado; ESTILO = 5 `TarjetaEstilo` tipo radio (50 px); OPCIONES = Gancho al inicio, Fiesta o mar, «Música en los próximos GO» (`sonido_musica.PREF_MUSICA`) y «Sonido en los próximos GO» (`sonido_skill.PREF_ON`); BIBLIOTECA (nombre de la carpeta + Cambiar carpeta…); abajo «Aplicar a Resolve» y «Rehacer». Centro: MEZCLA con ◀ n/N ▶ (recorrer sonidos), −/+ y «Ajustar» (`_ajustar_zoom` → `LineaTiempo.ajustar_ancho`: todo el video a lo ancho); la `LineaTiempo` sin tira de fotogramas (`TIRA = 0`) llena el alto (`ajustar_alto`: voz ~34 % hasta 170 px, carriles hasta 112) con cabezal blanco y burbuja de tiempo; debajo el inspector (ícono, tipo · tiempo, archivo, por qué, `Onda` que encoge, Escuchar · Otra variante · ◀/▶ 1 fotograma · Quitar, revisión). Derecha (326): `CuadroVideo` vertical 9:16 (alto según la ventana, `resizeEvent`) y MÚSICA (3 candidatas + Sin música + Escuchar, crédito). `AroTipos` y la tira de `TarjetaMomento` siguen creados pero ocultos. Los glifos «⇄» salían como cuadro en Qt: textos sin ellos. **Audio suelto:** `sonido_skill.visual` rompía con un .wav/.mp3 (`streams.video[0]`, IndexError en el hilo → la página quedaba vacía); ahora sin imágenes guarda `solo_audio` en `visual.json` y sigue con la voz y las ondas. Probado sin pantalla a 2293×960 y 1600×760 con un diseño real de 35 sonidos cargado en memoria.

**El Estilo 7 ya suena, y el tope no crece al cubo (v6.13):** sus captions son de UNA línea sin palabra clave ni tamaño: todos quedaban `texto_chico`, que en «dinámico» no suena, y GO le ponía 0 sonidos teniendo juego propio (`21_ESTILOS/ESTILO_7`); en `etiquetas_de_go`, si ningún caption destaca (`sin_clave`) y el estilo de sonido no lleva chicos, cada uno cuenta como `texto_grande` (el Estilo 3 no cambia). Un diseño vacío sigue pudiendo ser silencio a propósito: no poner un «seguro» en `al_colocar`. El tope por 10 s ya no vuelve al principio cada vez que quita uno: 20 min de video, 17,5 s → 0,04 s, con el mismo resultado en 960 casos al azar.

## sonido-oido — El «Oído» del sonido (v5.93: medidas de earshot en todos los estilos)

**Qué:** el usuario pidió llevar el sonido «a otro nivel» con earshot (github.com/Leonxlnx/earshot, MIT), una herramienta que da oído a un agente: mide sonoridad y sincronía, audita SFX y trae reglas medidas en 7 películas de lanzamiento profesionales. Se usan SOLO sus medidas y criterios (`sonido_oido.py`); su banco de sonidos sintetizados por código NO (regla «nunca sonidos hechos por IA»). No se instala earshot ni sus modelos (CLAP/AST, ~1,1 GB): quedó como opción de desarrollo pendiente de permiso del usuario.

**Sincronía exacta por tipo (`OFFSET_MS`):** el punto de sync de cada sonido cae en el cuadro del evento + su offset medido: whoosh corto +37 ms tras el corte, whoosh largo +3, riser termina 23 ms antes del golpe, flash +9, clic/interruptor −11, campana/notificación −20, pop/burbuja +4; lo demás 0. Lo que APARECE sigue arrancando con su animación (regla 2026-10-27). Resolve coloca por cuadros (`round(ini·fps)` en `colocar_efectos`): `hornear` pone el clip en el cuadro de antes y mete el resto (< 1 cuadro) en silencio dentro del WAV → medido: error ≤ 2,3 ms (los 2 ms de entrada de `sin_silencio_inicial`). `fps_de(ctx)`: plan de Efectos / PRO o el video; queda en `sonido_skill['fps']` para rehornear.

**Nivel que sigue a la voz (`Cama`):** sonoridad K (BS.1770, filtro en frecuencia) del audio del video en bloques de 50 ms, en tiempo del timeline (con Quitar pausas), en caché `oido_cama.npz` de la carpeta del video. Cada SFX se mueve `voz del video − VOZ_REF` (−14 LUFS, medido en PRUEBAS-EN-ESPAÑOL (1).mov, donde se afinaron NIVEL y PULIDO: allí el ajuste medio es −0,3 dB) + la frase frente a la voz media (±6 dB; en pausa −2 dB); total entre −10 y +8 dB. Medido: (3).mp4 (voz −11) sube +3 dB; el audio extraído (voz −19,9) baja ~6 dB.

**Ráfagas (`en_rafaga`, `cerrar_rafagas`, `ganancia_rafaga`):** solo en estilos cinética y lista: dos sonidos del mismo pool de UI que antes chocaban se quedan si los separa el `min_gap_ms` de earshot (pop/burbuja 114 ms, clics 85, campana 110), hasta 6 seguidos; las notas de paso −3 dB y la última +1 dB (acento al final). Elegante y dinámico, igual que antes. REGLAS/POOLS/ESTILO siguen iguales a la skill.

**La música respira (`caidas_musica`, `curva_caidas`):** antes de cada impacto, riser (gancho), whoosh o acento (separados ≥ 2 s) la música baja 8 dB durante 0,4 s (rampa de 80 ms) y vuelve EN el golpe (50 ms) — earshot: el 53 % de los golpes fuertes profesionales llega tras una caída ≥ 6 dB (9 % al azar). Se hornea en el WAV de la música después del nivel (solo baja). Si la página cambia los golpes, `rehacer_caidas` rehornea las 3 opciones. Medido: −21,1 → −29,0 dB en la caída y −21,6 tras el golpe.

**Auditoría de la biblioteca (`auditar`, `filtrar_pools`):** las pruebas de «sfx check» que sirven para grabaciones reales. GRAVES (fuera de GO si su pool tiene otro): casi mudo, saturado (≥ 3 tramos pegados o mesetas en el pico), golpe doble (solo impacto). ARREGLABLES al hornear: DC (se quita), bordes y cola cortada (fundidos; además 1 ms de entrada si empieza sonando). AVISOS: clic suelto, resonancia metálica (solo no tonales), cola que vuelve a subir (ya en la cola, sostenida y audible). Caché en `sound_director/cache/oido_auditoria.json` por tamaño y fecha; solo se mide lo que el Elector usa (1 + variantes por pool). En la biblioteca del autor (51 archivos medidos): ningún grave; 1 DC (POSITIVO 6), colas cortadas y alguna cola que sube.

**Escuchar la mezcla (`escuchar`, `arreglar`):** en un hilo y en caché (`oido.json`, por firma del plan): la mezcla completa con `director_sonido_mezcla.medir` (LUFS, LRA, true peak, clipping) y por sonido su semáforo: verde ≤ 1 cuadro del cuadro de SU animación (`visual`, que no cambia al moverlo a mano), ámbar ≤ 100 ms, rojo más; «pisa la voz» si queda a menos de 1,5 dB de la voz de su frase (K; lo aprobado queda ≤ −2,5 dB) y «tapado» si va 10 dB bajo la música (los aros KINETIC no: van bajos a propósito). Veredicto Listo para publicar / Casi / Revisar y acciones por segundo; las que tienen arreglo (mover a su cuadro, subir/bajar dB, quitar el amontonado) las aplica `arreglar` en una sola horneada (`rehornear`). El pico distingue si el video ya llega saturado o lo empujan los sonidos. `editar` gana la acción 'nivel'. Medido: 1,5 s en un video de 62 s y 26 sonidos.

**Página (el usuario eligió la C de 3 renderizadas, 2026-11-17: «el inspector es el Oído»):** en `sonido_skill_ui` el inspector crece a 218 px (la voz de la mezcla baja a 104) y tiene tres partes. Izquierda: lo de siempre (ícono, tipo · tiempo, archivo, «Por qué» en una línea con «Tema N» → «Estilo N») + «PARA REVISAR» con 4 `ChipAccion` en 2×2 (punto de color, tiempo, qué pasa, arreglo en verde; tocar = `sonido_oido.arreglar(video, solo={i})` en `_trabajar`) o «Todo en orden…». Centro: `CuadroACuadro` (la onda real del WAV colocado como en Resolve, `s['onda']` de `escuchar`, sobre una regla de −4 a +12 cuadros; zona verde ±1 cuadro y ámbar ±100 ms centradas donde DEBE sonar —el offset del tipo—; línea blanca «empieza la animación», discontinua «suena»; píldora Al cuadro / Casi / Fuera de cuadro / Sin sonido + ms). Derecha: `SelloOido` (LISTO / CASI / REVISAR girado −8°, «N por revisar») y tres medidores con zona buena y frase: Volumen (−16…−12 LUFS «bien para redes»), Pico (≤ −1 dBTP «sin saturar»), Rango (≤ 10 LU «cómodo en el móvil»). En la mezcla, raya de estado bajo cada bloque y borde ámbar/rojo con brillo (`LineaTiempo.estados`). `_escuchar` corre en un hilo tras cada `_pintar` (en caché si el plan no cambió; una respuesta vieja se descarta por contador). Recuadro estrecho: primero se esconde el cuadro a cuadro (< 1160 px) y luego el sello (< 872), y el veredicto pasa a «PARA REVISAR · CASI» en su color. Textos con `tr` (45 nuevos en `traducciones_extra.json`, aplicados a los 9 catálogos). Probado sin pantalla con la ventana real a 2293×960 y 1600×760 (`captura_oido.py` del scratchpad: escribe solo ahí), con datos reales y con problemas inyectados, y el clic en una acción (mueve el sonido 140 ms y queda pendiente de Aplicar).

## sonido-frases — El sonido por frases: juegos con capas, motions por gestos y sitio para la voz (v6.14)

**Qué (v6.14):** pedido del dueño: «mejora los SFX de todos los estilos». Medido antes sobre 47 s de voz: el acento del Estilo 2 salía 7 dB POR ENCIMA de la voz (su `max_db` del catálogo se midió a 8 kHz y el sonido vive en 10 kHz), las mezclas llegaban a +2,4 dBTP, los juegos de la 5.95 traían ruido de fondo, dos y tres golpes por archivo y colas cortadas, el conjunto variaba 15 dB de un estilo a otro y sonaba un pop por caption con 2-3 archivos rotando.

**Juegos nuevos (v6.14):** `4_diseno/sonidos_estilos` (`dsp.py` herramientas, `juegos.py` los nueve estilos, `gestos.py` los motions, `construir.py` los hornea; ~2-3 min) → `21_ESTILOS/ESTILO_N/*.flac` y `22_MOTIONS/*.flac` (277 archivos, 10,6 MB, FLAC a 48 kHz). Cada estilo, un material: 1 neón (contacto, arco de 120 Hz, vidrio) · 2 piano con fieltro y seda · 3 chasquido, vidrio y látigo · 4 marimba en tres alturas · 5 piedra, sub y metal · 6 lápiz, hoja real y campanita · 7 sello y máquina, seco · 8 kalimba y campana · 9 piano grave, obturador y sala oscura. Los golpes son 2-5 capas (ataque + cuerpo + cola en una sala generada). `para_movil` baja los graves hasta que el golpe se oiga también en un teléfono (sin nada por debajo de 320 Hz pierde ≤ 6,5 dB).

**Un sonido por objeto (v6.14):** el dueño: «agrega más SFX»; y a las grabaciones con síntesis: «sí a todo» (2026-12-25). Cada motion del tema (`motions_tema.OBJETOS`) tiene el suyo en `23_FOLEY` (dos tomas, que al usarlas varían de tono y brillo): `foley.py` define unas cien materias («granos»: llave, bisagra, loza, papel, fuego, tela, motor…, grabaciones de `sfx_library` donde las hay y síntesis donde no) y `FOLEY` escribe cada objeto en una línea, `grano[*valor]:segundo[/dB]`, en segundos respecto a su golpe y con sus `ecos` dentro. Un objeto nuevo en `motions_tema_lexico` = una línea aquí y `construir.py foley faltan` (una prueba avisa si falta). Las formas que no hacen su gesto (recorrido, comparación, pasos, crecimiento, antes y después) siguen con los gestos; «cuenta» suena solo con el golpe, una vez por cosa.

**Vestido por el estilo (v6.14):** el foley va limpio y `sonido_fino.vestir` le pone, al hornear, el color del estilo (`COLOR`), un `detalle` de su juego 10 dB por debajo del golpe y su habitación (`26_SALAS`, una respuesta por estilo). Una llave suena a llave en los nueve, con el material de cada uno. El golpe no se mueve (< 12 ms, probado).

**Planos, transiciones y ambientes (v6.14):** `escenas.py` hornea, por estilo, `plano` (entra un plano de concepto y se posa), `revela` (la idea grande, sin voz), `detras` (la palabra detrás de la persona) y `arco`; dieciséis transiciones (`24_TRANSICIONES`; la dirección la pone `sonido_fino.cruzar`: solo cruza lo que pasa de 300 Hz) y diez ambientes de 8 s en bucle (`25_AMBIENTES`). `sonido_planos.del_montaje(plan, estilo)` dice qué suena en un plan de `montaje_pro` y `hornear` da los WAV. Contención: un sonido por idea, nada a menos de 0,32 s, una transición cada 3,5 s como mucho, ambiente solo en planos de concepto y 24 dB por debajo de la voz. Donde un piloto tiene sonidos propios (`27_PLANOS`: la paleta del 1, que son los nombres de `montaje_pro.SONIDO`, y los del 6, 7, 8 y 9; `construir.py importar <carpeta> [prefijo]`) manda `PROPIOS`. `entregar` los deja sueltos para un proyecto editable: `4 Sonido/Efectos/NN Nombre.wav` y `Ambiente.wav` a 48 kHz y 24 bits, cada uno empezando en un cuadro exacto, y devuelve su parte de `capas.json`. En la PRO de hoy, los pases grandes (`escena`, `desliza_grande`) alternan sus tomas con las dos primeras transiciones del estilo: más variedad, los mismos sonidos.

**Para elegir a mano (v6.14):** `construir.py lista` deja en `2_recursos/sfx_library` las carpetas «Objetos», «Transiciones con dirección» y «Ambientes en bucle» (solo los tres hechos aquí: los grabados ya están en «Ambientes»), en MP3 (los OGG de la biblioteca solo los abre el programa, que los hornea a WAV; no se colocan tal cual en DaVinci).

**Quitar la síntesis (v6.14):** cada sonido propio dice en el catálogo su `origen` ('real', 'mixto', 'sintesis') y sus `grabaciones`; `construir.py --origen` lo resume. `sonido_skill.SIN_SINTESIS = True` los quita todos, devuelve las grabaciones de antes y deja los motions con los sonidos de siempre (y se borran a mano las tres carpetas de `sfx_library` de arriba).

**Estilo 2 (v6.14):** con las medidas de «elegante» sonaba 6 veces en 23 s de voz real; con las suyas (`MEDIDAS_ESTILO`), 12, y ocho toques pequeños en vez de cuatro (hoja, lápiz, fieltro, cuerda apagada).

**Grabación real y síntesis (v6.14):** el dueño dijo «no uses sonidos creados por IA» (2026-10-27). Aquí no hay IA: capas de grabaciones que ya viajaban (Kenney CC0, hojas, obturadores, el trazo KINETIC) + síntesis propia con numpy. Llevan `hecho_con` y `juego` = 2 en el catálogo. Los de Higgsfield (5.95) quedan `retirado`: GO no los elige y un proyecto ya hecho los sigue encontrando. NO borrarlos.

**El arco de la frase (v6.14):** `sonido_frases.frasear` (tras `sonido_skill.elegir`): por frase, un `acento` (la palabra con más fuerza, si la frase importa y pasó su tiempo: `MEDIDAS`), `pop` = claves, `detalle` = lo que acompaña (6 dB menos; pegado a otro, calla), `cierre` al final si detrás hay pausa y `subida` antes de los pocos golpes más fuertes, que se calla 70 ms antes (`HUECO_ANTES`). El acento ya no empieza antes de su palabra: su ataque cae en ella. Un tramo largo sin nada recibe el caption chico que más cuenta (`_sin_huecos`). `Turno` rota las tomas sin repetir y sube de nota dentro de la frase.

**Nivel y mezcla (v6.14):** los juegos van por lo que se OYE (`sonoridad` = LUFS de sus mejores 100 ms, `sonido_oido.sonoridad_corta`; `OIDO` por papel: clave −10, acento −6,5, detalle −16…), no por su pico; `TOPE_OIDO`: ningún sonido, del juego que sea, a menos de 4,5 dB de la voz. `sonido_fino.esquivar` baja SOLO las bandas de la voz (200-4000 Hz) donde el sonido la taparía y devuelve hasta 3 dB en el resto; `techo` baja el sonido unos ~40 ms donde, sumado a la voz, pasaría de −1 dBTP. Todo va dentro del WAV: igual en DaVinci, Premiere y MP4. Las bandas y la onda de la voz están en la `Cama` (`CAMA_VERSION` 2).

**Audio que «empieza tarde» (v6.14):** no se corrige, a propósito. Un WebM real declaraba 0,157 s de retraso y era falso: con los labios («Palma», «aplicar», «puentes») la muestra 0 del audio va con el cuadro 0. Se probó a sumarlo y descuadraba.

**Tono de la música (v6.14):** `sonido_fino.tonalidad` (croma + perfiles de Krumhansl; None si no está clara) y `semitonos`: los sonidos afinados (`raiz` en el catálogo; solo fundamental, quinta y novena) se mueven como mucho 3 semitonos.

**Estilo 1, lo que se VE (v6.14):** en vertical se dibujan los clips del kit neón (`kit_neon.escena_captions`), no los Text+ de respaldo: la palabra grande entra cuando se dice y el sonido (que miraba el `.kinetic.json`) llegaba hasta 0,29 s tarde. `sonido_skill.cues_neon` usa los tiempos de la escena. Y `director_sonido._foto_pro` pasa `kitneon_motions`: sin ellos el sonido no sabía que había una notificación o un barrido.

**Motions por gestos (v6.14):** `sonido_motions.sonorizar` (desde `director_sonido.sonidos_pro`, en los tres destinos): cada pieza suena como lo que hace —barra que crece y clava, contador que rueda y para, tarjeta que cae, emoji que rebota (0 · 0,20 · 0,47 s, como su clip)— con el golpe donde aterriza: `golpe`/`golpes` de la pieza (Unisono, motions del tema) o los tiempos de su .tsx, comprobados con `medir_clip` sobre clips ya renderizados. Antes, fuera de DaVinci, cada motion sonaba dos veces con un clic cualquiera y la mezcla subía a +3,4 dBTP (y el MP4 bajaba entonces la voz). Un componente nuevo sin regla cae en `POR_TEXTO` o en un pop en su golpe: añadirle su gesto en `COMPONENTE`.

**Fuerza por ambiente (v6.14):** `op['_direccion']` («Todo por ti»): `sonido` suave | normal | fuerte, `tono` (triste, emotivo, testimonio… con suave = casi nada: ni golpes, ni subidas, ni cortes), `callado` (ni uno) y `silencios` (ahí no suena nada). Lo que el usuario pidió para una palabra (`mia`) suena siempre.

**Carácter: Suave / Normal / Cine (v6.14):** preferencia `sonido_caracter` ('suave' | 'normal' | 'cine'; sin ella, normal), la lee `sonido_frases.direccion`. Sale de medir la referencia del dueño (2026-12-25: un vídeo de 44 s con unos cinco grupos de efectos propios, el golpe mayor en el segundo 0, los textos callados mientras se habla y los momentos grandes sin voz). Suave: pocos golpes, 4 dB más bajos y oscuros. Cine: solo golpes (uno cada ≥ 7 s), su subida y el cierre; el acento del estilo lleva DEBAJO un grave de sala (`golpe_cine`, afinado a su nota: `sonido_skill._con_grave_de_cine`), dura el doble y va ~2,5 dB más fuerte; de los motions, solo los que llegan a algo, separados ≥ 2 s. Medido en 47 s (Estilo 4): 9 / 23 / 9 sonidos, golpes a −12 / −8 / −6 dB de la voz. Un vídeo triste («Todo por ti» dice suave) sigue siendo suave aunque se haya elegido Cine. `sonido_frases.muestra(caracter, pack)` da la ruta de su muestra para el botón de escuchar: viajan horneadas (`biblioteca_sonido/muestras/ESTILO_<n>_<carácter>.ogg`, 30 archivos, 0,83 MB; n = 0 los packs propios) y solo se calcula si falta; tras cambiar los sonidos o el fraseo, `construir.py muestras`. En un pack propio, Suave y Cine también llevan arco (`sin_juego`: con la biblioteca general); en Normal suena como siempre.

**Motions del tema (v6.14):** `sonido_motions.TEMA`: el gesto de cada objeto de `motions_tema.OBJETOS`. Un objeto nuevo sin entrada cae como una tarjeta: añadirlo ahí.

**El kit del Estilo 1 en el MP4 (v6.14):** `kit_neon_mp4` añadía los sonidos de siempre del kit encima de los de la biblioteca (la notificación y el barrido, dos veces): ahora solo si los captions no traen `sfx_eventos`.

**Ajustes del usuario (v6.14):** `pro_sonidos`, su nivel y sus familias también mandan fuera de DaVinci y sobre los motions del kit del Estilo 1; antes `redisenar_pro` ignoraba el nivel.

**Cómo se comprueba (v6.14):** `simular_equipos.py "Sonido "` (siete casos: los nueve estilos en su palabra, bajo la voz, sin saturar y sin repetirse; suave y callado; carácter; motions; biblioteca entera y proyectos viejos; tono). Elegido por medida y espectrograma, NO de oído: falta que el dueño lo escuche.

## sonido-por-estilo — Cada estilo con SUS sonidos (v5.95, sin compilar)

**Sustituido (v6.14):** los juegos de aquí (Higgsfield) quedan retirados para los proyectos ya hechos; los de ahora, su reparto por frases y su nivel: tema `sonido-frases`.

**Qué:** pedido del usuario (2026-11-17): «pule todos los estilos y sus SFX, créalos con Higgsfield, los sonidos están fatales». Hasta la 5.94 los nueve estilos sonaban con los MISMOS pops (`CAPTIONS_TAP_TECLEO - POP n`, ACENTO 1/2 y Swoosh corto 1/2). Ahora cada estilo de fábrica tiene su juego: `5_SFX/01_SFX/21_ESTILOS/ESTILO_N/«ESTILO_N - <rol> <n>.wav»` con tres roles: `clave` (la palabra clave del bloque → pool `pop`), `acento` (la palabra más fuerte de cada tramo → pool `acento`, su pico cae en la palabra) y `paso` (corte o cambio de plano → pool `swoosh`, su pico cae en el corte).

**Dónde:** `sonido_skill.py` · `ESTILO_DE_PACK` (Kinetic 1 … Tema9 9), `ROL_DE_POOL`, `numero_estilo(pack)`, `sonidos_de_estilo(cat, n)` y `pools_de(cat, lib, pack)`: con un pack de fábrica esos tres pools se cambian por el juego del estilo; lo demás (aros KINETIC, motions, dinero, riser, interruptores) sigue con la biblioteca general. `asignar(…, pack)` y `disenar` lo pasan; «Otra variante» de la página usa el `pack` guardado en el estado. Packs propios y mezclas: la biblioteca general, como antes. `REGLAS`/`POOLS`/`ESTILO` no cambian (siguen iguales a la skill).

**Carácter de cada juego:** 1 neón/sintético · 2 pluck suave de piano + campanilla + roce de aire · 3 pop redondo + cristal roto + látigo · 4 toque de madera limpio · 5 golpe grave + bajo + whoosh con cuerpo · 6 papel/lápiz + hoja + campanita · 7 sello/caja dura + pisotón + látigo · 8 kalimba y campana cálida · 9 obturador/madera + piano grave + barrido lento.

**Cómo se hicieron:** Higgsfield, modelo `mirelo_text_to_audio` (0,25 créditos por toma de 2 s; ~51 tomas ≈ 13 créditos). El modelo llena los 2 s con varios golpes: de cada toma se recorta el golpe más fuerte y sus variantes (claves), o la ventana alrededor del pico (acento, paso), con fundidos y normalizado a −3 dBFS. Tomas descartadas: chasquidos de 10-60 ms sin cuerpo y tomas casi mudas. Scripts en el scratchpad de la sesión f6056aaa (`higgs/procesar.py`, `instalar.py`); cada entrada del catálogo lleva `hecho_con`, `descripcion` (el texto pedido), `estilo` y `rol`. **Elegidos por medida, no de oído:** falta que el usuario los escuche; cambiar uno = reemplazar el .wav con el mismo nombre y rehacer su entrada.

**Regla «nunca sonidos hechos por IA»:** sigue para todo lo demás (`hecho_por_ia`: campo `generado` y carpetas `_VARIANTES`/`_SINTETIZADOS`); estos juegos son la excepción que pidió el usuario (llevan `hecho_con`, no `generado`).

**Pulido:** `hornear` da a cada pop/acento su tono y nivel propios (`PULIDO`), pero a los de un estilo no les corta los graves (`GRAVES_ESTILO` = 40 Hz: el golpe del Estilo 5 vive en 300-450 Hz).

**Instalador:** `3_compilar/empaquetar_sonidos.py` añade todo `21_ESTILOS` a `2_recursos/biblioteca_sonido` (correrlo antes de compilar; `--comprobar`).

**Probado:** sin Resolve, con la foto de un GO real (`contexto.json`, 44 s): cada uno de los 9 packs elige su `ESTILO_N - …` para clave, acento y paso; el Estilo 2 queda con 27 sonidos (los mismos momentos que antes). Sin probar en Resolve real.

**«Video sin editores» (v5.95):** el MP4 salía con los toques de «Modo simple» aunque el sonido de la biblioteca ya se diseñaba y horneaba en cada GO (solo se colocaba en Resolve). `SubtitleApp._cues_con_sonido_de_biblioteca` (en el hilo del render) espera a ese diseño y sus sonidos sustituyen a los de los bloques, como en Resolve; sin diseño, los de siempre. El Estilo 1 neón (`kit_neon_mp4`) no cambia. Probado con GO real sin pantalla (Estilo 2, 44 s): «25 sonidos de la biblioteca en lugar de los de Modo simple». **Pendiente:** Premiere sigue con «Modo simple»; el MP4 no lleva la música de la biblioteca.
