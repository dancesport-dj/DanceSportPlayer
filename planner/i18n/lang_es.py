"""Spanish chrome, keyed by the English string as it stands in the code.

Built against planner/i18n/lang_de.py, which holds the full key set and the rules
(keys copied character for character, the emoji stays, only chrome). A key
missing here falls back to English on its own.

Vocabulary: tú throughout. Heat = grupo, Round = ronda, Playlist = lista,
Track = tema (título for a title), Settings = Ajustes, Reference path =
ruta de referencia, Practice = práctica. Deck, Cartwall and Pad are left as
they are; dances and rounds keep their international English names.
"""

CATALOG = {
    "Cancel": "Cancelar",
    "Nb.": "N.º",
    "none": "ninguno",
    "e.g. 6-3-2-1": "p. ej. 6-3-2-1",
    "Group A–D": "Grupo A–D",
    "Group E–H": "Grupo E–H",
    "Preview-player options": "Opciones del reproductor de vista previa",
    "Fade every running pad out (Esc)": "Fundir todos los pads en curso (Esc)",
    "Fade between music and timetable every":
        "Alternar entre música y horario cada",
    "Select all":
        "Seleccionar todo",
    "Close": "Cerrar",
    "Replace": "Reemplazar",
    "Reset": "Restablecer",
    "Generate": "Generar",
    "Colour": "Color",
    "Label": "Etiqueta",
    "Heading": "Encabezado",
    "A new line at the end": "Una línea nueva al final",
    "Take the selected line out": "Quitar la línea seleccionada",
    "Move the selected line up": "Subir la línea seleccionada",
    "Move the selected line down": "Bajar la línea seleccionada",
    "Shortcut": "Atajo",
    "Class": "Clase",
    "Class:": "Clase:",
    "Style:": "Estilo:",
    "Method:": "Método:",
    "Model:": "Modelo:",
    "Count:": "Cantidad:",
    "Context:": "Contexto:",
    "Volume": "Volumen",
    "Master volume": "Volumen general",
    "Fade out": "Fundido de salida",
    "within the length": "dentro de la duración",
    "Ticked: the fade-out ends at the play length.\n"
    "Unticked: the title plays its full length, then fades out.":
        "Marcado: el fundido de salida termina con la duración.\n"
        "Sin marcar: el título suena toda la duración y luego se funde.",
    "fade-out → within the length": "fundido de salida → dentro de la duración",
    "fade-out → after the length": "fundido de salida → después de la duración",
    "Fade-out:": "Fundido de salida:",
    "Own colour": "Color propio",
    "Own fade-out": "Fundido propio",
    "Play length:": "Duración:",
    "Start after:": "Empezar tras:",
    "Stop after highlight:": "Parar tras el clímax:",
    "Max tracks:": "Máx. temas:",
    "🏁  Competition training list (heats per dance, then the final)": "🏁  Lista de entrenamiento de torneo (rondas por baile, luego la final)",
    "Dances (untick the ones you do not need):": "Bailes (desmarca los que no necesites):",
    "Heats per round:": "Mangas por ronda:",
    "Rounds:": "Rondas:",
    "Final heats:": "Mangas de la final:",
    "Every dance gets this many tracks in a round, one per heat.": "Cada baile recibe esta cantidad de temas por ronda, uno por manga.",
    "The last round is the final.": "La última ronda es la final.",
    "Heats per dance in the final.": "Mangas por baile en la final.",
    "%d tracks: %d dances x %d heats": "%d temas: %d bailes x %d mangas",
    "Competition Training": "Entrenamiento de competición",
    "Tick at least one dance.": "Marca al menos un baile.",
    "Proven": "Probados",
    "Top Proven": "Los más probados",
    "Fresh": "Nuevos",
    "Rarely played": "Poco tocadas",
    "Mostly Proven": "Sobre todo probados",
    "Even Mix": "Mezcla equilibrada",
    "Songs you have played before (fresh as fallback).":
        "Temas que ya has puesto antes (nuevos como reserva).",
    "Only your most-played songs.": "Solo tus temas más puestos.",
    "New songs first, at most 2 years in the library (proven as fallback).":
        "Primero temas nuevos, de como máximo 2 años en la biblioteca (probados como reserva).",
    "Rarely or never played songs first, whatever their age (proven as fallback).":
        "Primero temas poco o nunca puestos, sin importar su antigüedad (probados como reserva).",
    "Proven + fresh together, but favors songs you have played before.":
        "Probados + nuevos juntos, pero prefiere temas que ya has puesto.",
    "Proven + fresh with no preference — equal chance, maximum variety.":
        "Probados + nuevos sin preferencia — misma probabilidad, máxima variedad.",
    "🌐  Search mode: Global — whole repository":
        "🌐  Modo de búsqueda: Global — todo el repositorio",
    "🎯  Search mode: Favorites library only":
        "🎯  Modo de búsqueda: solo la biblioteca de favoritos",
    "Library: %d files": "Biblioteca: %d archivos",
    "Favorites: %d": "Favoritos: %d",
    "Library loaded — %s MP3 files, %s favorites songs, %s audio cached.":
        "Biblioteca cargada — %s archivos MP3, %s temas favoritos, %s en la caché de audio.",
    "📁 This folder is not there — no playlist history is learned.":
        "📁 Esta carpeta no existe — no se aprende ningún historial de listas.",
    "— Indexes (analyzed / total) —": "— Índices (analizados / total) —",
    "🔗 Fingerprints: %s": "🔗 Huellas: %s",
    "📊 Loudness: %s": "📊 Sonoridad: %s",
    "🔇 Silences: %s": "🔇 Silencios: %s",
    "🐂 PD highlights: %s": "🐂 Clímax de PD: %s",
    "🎙️ Demucs vocals: %s measured": "🎙️ Voces Demucs: %s medidos",
    "🌐 Global index: %s files, %s analyzed":
        "🌐 Índice global: %s archivos, %s analizados",
    "🌐 The repository changed while it loaded — please try again.":
        "🌐 El repositorio cambió mientras se cargaba — inténtalo de nuevo.",
    "🌐 Global index: %s files built (loads on first global search)":
        "🌐 Índice global: %s archivos construidos (se carga en la primera búsqueda global)",
    "🌐 Global index: not built (⚙ Settings to build)":
        "🌐 Índice global: sin construir (⚙ Ajustes para construirlo)",
    "(MERT not available)": "(MERT no disponible)",
    "(chroma not available)": "(Chroma no disponible)",
    "no Paso Doble in the library": "no hay Paso Doble en la biblioteca",
    "%s file(s) in the favorites library have no\n"
    "analysis yet":
        "%s archivo(s) de la biblioteca de favoritos aún\n"
        "sin analizar",
    "an index of the favorites library is not complete yet":
        "un índice de la biblioteca de favoritos aún no está completo",
    "🧱 Build ALL caches — %s. Asks for the scope\n"
    "first; reuses everything already cached and can be cancelled.":
        "🧱 Construir TODAS las cachés — %s. Pregunta primero por el\n"
        "alcance; reutiliza todo lo que ya está en caché y se puede cancelar.",
    "audio fingerprints": "huellas de audio",
    "loudness": "sonoridad",
    "silences": "silencios",
    "PD highlights": "clímax de PD",
    "librosa audio analysis (no working audio decoder)":
        "análisis de audio librosa (ningún decodificador de audio funciona)",
    "loudness + silences (no ffmpeg)": "sonoridad + silencios (sin ffmpeg)",
    "%s (not installed)": "%s (no instalado)",
    "\n"
    "\n"
    "Skipped: %s":
        "\n"
        "\n"
        "Omitido: %s",
    "Nothing can be built on this machine right now.":
        "Ahora mismo no se puede construir nada en este equipo.",
    "Build every index over %s tracks from %s?":
        "¿Construir todos los índices sobre %s temas de %s?",
    "Runs %s back-to-back. Each is slow the first time, then cached; reuses anything already built. You can cancel between or within steps.":
        "Ejecuta %s uno tras otro. Cada uno es lento la primera vez y luego queda en caché; reutiliza todo lo ya construido. Puedes cancelar entre pasos o durante uno.",
    "Read-only — your audio files are never modified.":
        "Solo lectura — tus archivos de audio nunca se modifican.",
    "the favorites library": "la biblioteca de favoritos",
    "the whole repository": "todo el repositorio",
    "the whole repository + favorites library":
        "todo el repositorio + la biblioteca de favoritos",
    "All %s files in %s are already analyzed.":
        "Los %s archivos de %s ya están analizados.",
    "%s of %s files in %s need analysis (~%s min).\n"
    "\n"
    "Analysis only reads your files — never modifies them. Results are cached.\n"
    "\n"
    "Run now?":
        "%s de %s archivos de %s necesitan análisis (~%s min).\n"
        "\n"
        "El análisis solo lee tus archivos — nunca los modifica. Los resultados se guardan en caché.\n"
        "\n"
        "¿Empezar ahora?",
    "Audio index: analyzing %s files…":
        "Índice de audio: analizando %s archivos…",
    "Building audio index (%s)…": "Construyendo el índice de audio (%s)…",
    "Global index: %s/%s%s": "Índice global: %s/%s%s",
    "  (%s errors)": "  (%s errores)",
    " (%s errors)": " (%s errores)",
    "Audio index built — %s files analyzed":
        "Índice de audio construido — %s archivos analizados",
    "Analyzed %s files in %s": "%s archivos analizados en %s",
    ".\n"
    "Similarity search will now match across them.":
        ".\n"
        "La búsqueda de similares ahora compara entre todos ellos.",
    "Audio index cancelled — %s files analyzed so far (progress is cached).":
        "Índice de audio cancelado — %s archivos analizados hasta ahora (el progreso queda en caché).",
    "🧹  Comparing titles with the other playlists…":
        "🧹  Comparando los títulos con las otras listas…",
    "🧹  Checking which files are still on disk…":
        "🧹  Comprobando qué archivos siguen en el disco…",
    "🧱  Looking for ffmpeg and the AI backends…":
        "🧱  Buscando ffmpeg y los motores de IA…",
    "🧱  Checking what this machine can build…":
        "🧱  Comprobando qué puede construir este equipo…",
    "🔬  Checking that audio can be decoded…":
        "🔬  Comprobando que el audio se puede decodificar…",
    "🎵  Measuring the tempo…":
        "🎵  Midiendo el tempo…",
    "librosa is not installed, so tempo and timbre cannot be measured and similar-track search stays unavailable.\n"
    "\n"
    "Install it, then restart the app:\n"
    "    pip install librosa":
        "librosa no está instalado, así que no se pueden medir el tempo ni el timbre y la búsqueda de temas similares no está disponible.\n"
        "\n"
        "Instálalo y reinicia la app:\n"
        "    pip install librosa",
    "Nothing on this computer can decode an MP3, so tempo and timbre cannot be measured and similar-track search stays unavailable.\n"
    "\n"
    "Install ffmpeg and make sure it is on PATH (not just next to the app), then restart.":
        "Nada en este equipo puede decodificar un MP3, así que no se pueden medir el tempo ni el timbre y la búsqueda de temas similares no está disponible.\n"
        "\n"
        "Instala ffmpeg y asegúrate de que esté en el PATH (no solo junto a la app), luego reinicia.",
    "The audio decoder could not read %s, so the analysis would fail for every file. See the log for the error.":
        "El decodificador de audio no pudo leer %s, así que el análisis fallaría con cada archivo. El error está en el registro.",
    "Nothing could be built for these, and nothing will be:":
        "Para estos no se pudo construir nada, y no se podrá:",
    "Caches built for %s — with problems, see the log.":
        "Cachés construidas para %s — con problemas, mira el registro.",
    "Finished for %s, but not everything worked:":
        "Terminado para %s, pero no todo funcionó:",
    "Ran: %s.": "Ejecutado: %s.",
    "All caches built for %s.": "Todas las cachés construidas para %s.",
    "All caches are built for %s.":
        "Todas las cachés están construidas para %s.",
    "Build all caches — librosa: analyzing %s files…":
        "Construir todas las cachés — librosa: analizando %s archivos…",
    "Build all caches — %s…": "Construir todas las cachés — %s…",
    "Build all caches — step %s of %s: %s…": "Construir todas las cachés — paso %s de %s: %s…",
    "🔁 Endless repeat: plays over and over until tapped again or ⏹": "🔁 Repetición sin fin: suena una y otra vez hasta volver a pulsarlo o ⏹",
    "🔁 Own crossover: %s s": "🔁 Fundido propio: %s s",
    "🎶 Background: steps aside while a title plays, back in the pauses": "🎶 Fondo: se aparta mientras suena un título y vuelve en las pausas",
    "↓ Pulls the main music down while it plays": "↓ Baja la música principal mientras suena",
    "↓ Pulls the other pads down while it plays": "↓ Baja los demás pads mientras suena",
    "🅂 Stops the other pads when it starts": "🅂 Detiene los demás pads al empezar",
    "🔇 Starts where the music does and ends where it stops": "🔇 Empieza donde empieza la música y termina donde se detiene",
    "🔉 Plays at %d %% of its level": "🔉 Suena al %d %% de su nivel",
    "⏱ Own fade-out: hard cut": "⏱ Fundido de salida propio: corte seco",
    "⏱ Own fade-out: %s s": "⏱ Fundido de salida propio: %s s",
    "🎶 Only background pads can join the queue.\nTick 🎶 Background in the pad's settings first.":
        "🎶 Solo los pads de fondo pueden entrar en la cola.\nMarca primero 🎶 Fondo en los ajustes del pad.",
    "🔎 Checking what is already built…": "🔎 Comprobando qué está ya construido…",
    "Build all caches — %s embeddings…":
        "Construir todas las cachés — embeddings de %s…",
    "mostly: %s": "sobre todo: %s",
    "%s: %s file(s) failed": "%s: %s archivo(s) fallaron",
    ", %s cached": ", %s en caché",
    "%s: %s file(s) skipped — not on disk any more":
        "%s: %s archivo(s) omitidos — ya no están en el disco",
    "Build all caches cancelled during %s — %s done so far (cached).":
        "Construcción de cachés cancelada durante %s — %s hechos hasta ahora (en caché).",
    "🎛  Both — plan and play": "🎛  Ambos — planificar y reproducir",
    "The full app: build playlists at home, run them at the tournament.":
        "La app completa: crea las listas en casa y ponlas en el torneo.",
    "📝  Planner only": "📝  Solo planificador",
    "Build and curate playlists. The tournament floor's playing panel, its timed play / announcements and the 🎛 cartwall stay hidden.":
        "Crear y cuidar listas. El panel de reproducción de la pista del torneo, su reproducción temporizada / anuncios y la 🎛 Cartwall quedan ocultos.",
    "▶  Player only": "▶  Solo reproductor",
    "Run prepared playlists at the venue. Everything that generates or checks a playlist stays hidden.":
        "Poner las listas preparadas en el lugar del evento. Todo lo que genera o comprueba una lista queda oculto.",
    "◧  Beside the playlists — at the head of the ▶ Playing panel":
        "◧  Junto a las listas — en la cabecera del panel ▶ Reproducción",
    "The player card stands in the left panel, above the timed-play controls.":
        "La tarjeta del reproductor está en el panel izquierdo, encima de los controles de reproducción temporizada.",
    "▤  Above the playlists — one wide strip over the decks":
        "▤  Encima de las listas — una franja ancha sobre los decks",
    "The same player, laid out along the width above the decks — the shape a DJ desk uses. It shows in ▶ Playing mode.":
        "El mismo reproductor, extendido a lo ancho encima de los decks — la forma de una mesa de DJ. Se muestra en el modo ▶ Reproducción.",
    "🎬  FFmpeg — Qt's own engine (default)":
        "🎬  FFmpeg — el motor propio de Qt (predeterminado)",
    "🎬  FFmpeg — Qt's own engine": "🎬  FFmpeg — el motor propio de Qt",
    "🪟  Windows Media Foundation — the OS's own":
        "🪟  Windows Media Foundation — el del sistema operativo",
    "🔊  Automatic — whatever this system uses (default)":
        "🔊  Automático — lo que use este sistema (predeterminado)",
    "☀  Light (default)": "☀  Claro (predeterminado)",
    "White decks, dark text: the look every colour in the app was picked for.":
        "Decks blancos, texto oscuro: el aspecto para el que se eligió cada color de la app.",
    "🌙  Dark": "🌙  Oscuro",
    "Platform looks": "Aspectos de plataforma",
    "Desk looks": "Aspectos de mesa",
    "Modern looks": "Aspectos modernos",
    "No preview picture for this theme.":
        "No hay imagen de vista previa para este tema.",
    "A look brings its own accent colour — this one is for Light and Dark.":
        "Un aspecto trae su propio color de acento — este es para Claro y Oscuro.",
    "Windows 11 · Light": "Windows 11 · Claro",
    "Fluent: 4 px corners, Segoe UI Variable, the Windows blue and an accent line under the active field.":
        "Fluent: esquinas de 4 px, Segoe UI Variable, el azul de Windows y una línea de acento bajo el campo activo.",
    "Windows 11 · Dark": "Windows 11 · Oscuro",
    "Fluent in dark: the Windows 11 dark greys with the light blue accent.":
        "Fluent en oscuro: los grises oscuros de Windows 11 con el acento azul claro.",
    "macOS · Light": "macOS · Claro",
    "Aqua as of Sonoma: 6 px corners, a solid blue selection with white text and an accent ring around the active field.":
        "Aqua como en Sonoma: esquinas de 6 px, una selección azul intensa con texto blanco y un anillo de acento alrededor del campo activo.",
    "macOS · Dark": "macOS · Oscuro",
    "Aqua in dark mode: charcoal panes, grey keys, the bright system blue.":
        "Aqua en modo oscuro: paneles antracita, teclas grises, el azul brillante del sistema.",
    "Linux GNOME · Light": "Linux GNOME · Claro",
    "Adwaita: 6 px corners, flat grey buttons without a frame, the GNOME blue.":
        "Adwaita: esquinas de 6 px, botones grises planos sin marco, el azul de GNOME.",
    "Linux GNOME · Dark": "Linux GNOME · Oscuro",
    "Adwaita dark: soft charcoal, flat buttons, the GNOME blue.":
        "Adwaita oscuro: antracita suave, botones planos, el azul de GNOME.",
    "Console": "Consola",
    "Graphite, keys lit from above like a mixing desk, a pressed key glows blue. Lettering in Bahnschrift.":
        "Grafito, teclas iluminadas desde arriba como en una mesa de mezclas, una tecla pulsada brilla en azul. Letra Bahnschrift.",
    "Jet black with metal gradients and orange as the light: harder and higher in contrast, like a hardware controller in a dark hall.":
        "Negro azabache con degradados metálicos y naranja como luz: más duro y con más contraste, como un controlador de hardware en una sala oscura.",
    "Flat night blue with cyan as the light: whatever is on gets a glowing rim instead of a fill. Rounder corners.":
        "Azul noche plano con cian como luz: lo que está encendido recibe un borde brillante en lugar de un relleno. Esquinas más redondas.",
    "The bright desk: brushed aluminium, keys lit from above, orange as the accent. For daylight and bright halls.":
        "La mesa clara: aluminio cepillado, teclas iluminadas desde arriba, naranja como acento. Para la luz del día y salas luminosas.",
    "Graphite": "Grafito",
    "Calm neutral dark: near-white text on graphite, soft filled buttons with round corners, a clear blue. Easy on the eyes for a long evening.":
        "Oscuro neutro y tranquilo: texto casi blanco sobre grafito, botones rellenos suaves con esquinas redondas, un azul claro. Descansa la vista en una noche larga.",
    "Midnight": "Medianoche",
    "Deep navy with a teal accent and pill-shaped buttons: modern and quiet, the text stays crisp against the dark blue.":
        "Azul marino profundo con acento verde azulado y botones en forma de píldora: moderno y tranquilo, el texto se mantiene nítido sobre el azul oscuro.",
    "Dark with a violet accent: soft filled buttons, warm dark greys, light lavender for links and focus.":
        "Oscuro con acento violeta: botones rellenos suaves, grises oscuros cálidos, lavanda claro para enlaces y foco.",
    "Paper": "Papel",
    "Clean and bright: white panes, nearly black text, soft grey buttons with round corners and a strong blue. Crisp in daylight.":
        "Limpio y claro: paneles blancos, texto casi negro, botones grises suaves con esquinas redondas y un azul intenso. Nítido a la luz del día.",
    "High contrast · Dark": "Alto contraste · Oscuro",
    "Black and white with a yellow accent, 2 px frames and a yellow selection: readable from across the hall and in bright stage light.":
        "Blanco y negro con acento amarillo, marcos de 2 px y selección amarilla: legible desde el otro lado de la sala y con luz de escenario intensa.",
    "High contrast · Light": "Alto contraste · Claro",
    "Black on white with a deep blue accent and 2 px frames: the most readable light look, also on a weak projector or laptop screen.":
        "Negro sobre blanco con acento azul profundo y marcos de 2 px: el aspecto claro más legible, también en un proyector débil o en la pantalla de un portátil.",
    "The same colours put through a lightness flip, so a warning stays red and the ▶ player panel — dark already — is left as it is.":
        "Los mismos colores pasados por una inversión de luminosidad, para que una advertencia siga roja y el panel del reproductor ▶ — ya oscuro — quede como está.",
    "  %s  —  pick a colour…": "  %s  —  elegir un color…",
    "Accent colour": "Color de acento",
    "  ~%s left": "  ~%s restantes",
    "(%s errors)": "(%s errores)",
    ", %s errors": ", %s errores",
    "%s done — %s %s": "%s terminado — %s %s",
    " (all were already cached)": " (todo estaba ya en caché)",
    "%s cancelled — %s %s so far.": "%s cancelado — %s %s hasta ahora.",
    "%s failed:\n"
    "%s":
        "%s falló:\n"
        "%s",
    "files cached": "archivos en caché",
    "tracks measured": "temas medidos",
    "tracks probed": "temas sondeados",
    "tracks analyzed": "temas analizados",
    "All %s files are already cached.\n"
    "\n"
    "Re-analyze the whole library anyway to refresh the measured tempo with the current method?":
        "Los %s archivos ya están en caché.\n"
        "\n"
        "¿Volver a analizar toda la biblioteca de todos modos para actualizar el tempo medido con el método actual?",
    "%s files will be re-analyzed (~%s min, cached afterwards).\n"
    "\n"
    "Run now?":
        "Se volverán a analizar %s archivos (~%s min, luego en caché).\n"
        "\n"
        "¿Empezar ahora?",
    "%s files need librosa analysis (~%s min, cached afterwards).\n"
    "\n"
    "Run now?":
        "%s archivos necesitan análisis con librosa (~%s min, luego en caché).\n"
        "\n"
        "¿Empezar ahora?",
    "Audio analysis started — %s files…":
        "Análisis de audio iniciado — %s archivos…",
    "Analyze Audio (Timbre)": "Analizar audio (timbre)",
    "Re-analyze All Audio": "Volver a analizar todo el audio",
    "Measure the loudness of the whole library (%s tracks)?\n"
    "\n"
    "Already-measured tracks are skipped — only new ones are\n"
    "decoded (≈1 s each). You can cancel anytime; results so far\n"
    "are kept.":
        "¿Medir la sonoridad de toda la biblioteca (%s temas)?\n"
        "\n"
        "Los temas ya medidos se omiten — solo se decodifican\n"
        "los nuevos (≈1 s cada uno). Puedes cancelar cuando quieras;\n"
        "los resultados obtenidos se conservan.",
    "Probe the silent stretches of the whole library (%s tracks, %s not probed yet)?\n"
    "\n"
    "Already-probed tracks are skipped — only new ones are\n"
    "decoded (≈0.3 s each). You can cancel anytime; results so far\n"
    "are kept.":
        "¿Sondear los tramos silenciosos de toda la biblioteca (%s temas, %s aún sin sondear)?\n"
        "\n"
        "Los temas ya sondeados se omiten — solo se decodifican\n"
        "los nuevos (≈0,3 s cada uno). Puedes cancelar cuando quieras;\n"
        "los resultados obtenidos se conservan.",
    "All %s tracks already have a measured vocal share.":
        "Los %s temas ya tienen una proporción de voz medida.",
    "Separate the vocals of %s not-yet-measured tracks (~%s min)?\n"
    "\n"
    "Demucs actually extracts the singing from each track — slow\n"
    "(~7 s per track) but far more reliable than the heuristics.\n"
    "You can cancel anytime; results so far are kept.":
        "¿Separar las voces de %s temas aún sin medir (~%s min)?\n"
        "\n"
        "Demucs extrae de verdad el canto de cada tema — lento\n"
        "(~7 s por tema) pero mucho más fiable que las heurísticas.\n"
        "Puedes cancelar cuando quieras; los resultados obtenidos se conservan.",
    "Detect the highlights of every Paso Doble in the library (%s tracks)?\n"
    "\n"
    "Already-analyzed tracks are skipped — only new ones are\n"
    "decoded (a few seconds each). You can cancel anytime;\n"
    "results so far are kept.":
        "¿Detectar los clímax de cada Paso Doble de la biblioteca (%s temas)?\n"
        "\n"
        "Los temas ya analizados se omiten — solo se decodifican\n"
        "los nuevos (unos segundos cada uno). Puedes cancelar cuando quieras;\n"
        "los resultados obtenidos se conservan.",
    "Fresh mix:": "Mezcla de nuevos:",
    "Set clock to": "Poner el reloj a",
    "Draw tracks from": "Tomar temas de",
    "Songs needed for:": "Temas necesarios para:",
    "What to build": "Qué crear",
    "Round Strategy": "Estrategia de ronda",
    "Middle of the round": "Media de la ronda",
    "Lower — T%s": "Bajo — T%s",
    "Middle — T%s": "Medio — T%s",
    "Upper — T%s": "Alto — T%s",
    "Please wait": "Espera, por favor",
    "Failed.": "Falló.",
    "Add a page": "Añadir una página",
    "Next page": "Página siguiente",
    "Previous page": "Página anterior",
    "Keep all": "Conservar todos",
    "Keep both": "Conservar ambos",
    "Replace all": "Reemplazar todos",
    "Keep it": "Conservarlo",
    "🔈 Music volume": "🔈 Volumen de la música",
    "Keep existing": "Conservar el existente",
    "No key": "Sin tecla",
    "Print / Export": "Imprimir / Exportar",
    "USB export": "Exportar a USB",
    "Duplicate titles": "Títulos duplicados",
    "Possible duplicate": "Posible duplicado",
    "Check duplicates": "Buscar duplicados",
    "Pad settings": "Ajustes del pad",
    "Clear this pad": "Vaciar este pad",
    "Columns in the library": "Columnas de la biblioteca",
    "Columns in the track list": "Columnas de la lista de pistas",
    "Open wishlists": "Listas de deseos abiertas",
    "Analyze PD highlights": "Analizar clímax de PD",
    "Vocal + instr.": "Voz + instr.",
    "Use Timbre Similarity": "Usar similitud de timbre",
    "Load models": "Cargar modelos",
    "Copy to clipboard": "Copiar al portapapeles",
    "Press the keys you want": "Pulsa las teclas que quieras",
    "Click, then press the key that should do it": "Haz clic y pulsa la tecla que debe hacerlo",
    "Restore slot defaults": "Restaurar las teclas predeterminadas",
    "Back to %s…%s, leaving the pad keys alone":
        "Volver a %s…%s, sin tocar las teclas de los pads",
    "\n"
    "Key: %s":
        "\n"
        "Tecla: %s",
    "\n"
    "⚠️ File not found":
        "\n"
        "⚠️ Archivo no encontrado",
    "Remove this page": "Quitar esta página",
    "Remove this competition": "Quitar esta competición",
    "Save all playlists": "Guardar todas las listas",
    "Save tournament day": "Guardar el día de torneo",
    "Clear all tournament-day playlists":
        "Vaciar todas las listas del día de torneo",
    "All dances": "Todos los bailes",
    "All classes": "Todas las clases",
    "All categories": "Todas las categorías",
    "Added: all": "Añadidos: todos",
    "Plays: all": "Reproducidos: todos",
    "Parse schedule": "Leer el horario",
    "Filter by the instrumental tag": "Filtrar por la marca de instrumental",
    "Short dance names  (LW, SB)": "Nombres de baile cortos  (LW, SB)",
    "Date only (no hour)": "Solo fecha (sin hora)",
    "🔢  Numbers (place in the list)": "🔢  Números (posición en la lista)",
    "Auto re-roll round on strategy change":
        "Volver a sortear la ronda al cambiar de estrategia",
    "Re-analyze tracks that already have highlights":
        "Volver a analizar temas que ya tienen clímax",
    "An .m3u playlist file": "Un archivo de lista .m3u",
    "Focused playlist (current deck)": "Lista activa (deck actual)",
    "Number of titles in this wishlist":
        "Número de títulos en esta lista de deseos",
    "Own looks": "Aspectos propios",
    "none yet — ＋ New look…": "ninguno todavía — ＋ Nuevo aspecto…",
    "＋  New look…": "＋  Nuevo aspecto…",
    "A look of your own, starting as a copy of the selected one.":
        "Un aspecto propio, que empieza como copia del seleccionado.",
    "✎  Edit…": "✎  Editar…",
    "🗑  Delete": "🗑  Eliminar",
    "Import…": "Importar…",
    "Add a look someone exported.": "Añadir un aspecto que alguien exportó.",
    "Export…": "Exportar…",
    "Save the selected look of your own as a file, to pass it on.":
        "Guardar el aspecto propio seleccionado como archivo, para compartirlo.",
    "A look of your own, kept on this computer. ✎ Edit changes it, Export passes it on.":
        "Un aspecto propio, guardado en este ordenador. ✎ Editar lo cambia, Exportar lo comparte.",
    "%s (own)": "%s (propio)",
    "Look not saved": "Aspecto no guardado",
    "The looks file could not be written. The log names the reason.":
        "No se pudo escribir el archivo de aspectos. El registro indica el motivo.",
    "Delete look": "Eliminar aspecto",
    "Delete the look “%s”? This cannot be undone; an exported file of it stays.":
        "¿Eliminar el aspecto «%s»? No se puede deshacer; un archivo exportado de él se conserva.",
    "Import a look": "Importar un aspecto",
    "Look not imported": "Aspecto no importado",
    "This file holds no look the app can use:\n"
    "%s":
        "Este archivo no contiene ningún aspecto que la app pueda usar:\n"
        "%s",
    "Export the look": "Exportar el aspecto",
    "Look not exported": "Aspecto no exportado",
    "The file could not be written:\n"
    "%s":
        "No se pudo escribir el archivo:\n"
        "%s",
    "🎨  Edit look": "🎨  Editar aspecto",
    "Family: %s. The details it shares with the built-in looks of that group stay: faders, checkboxes, headers.":
        "Familia: %s. Lo que comparte con los aspectos integrados de ese grupo se mantiene: faders, casillas, cabeceras.",
    "Grounds": "Fondos",
    "Window": "Ventana",
    "The ground of the main window and the dialogs.":
        "El fondo de la ventana principal y de los diálogos.",
    "Lists and fields": "Listas y campos",
    "Tables, lists and text fields.": "Tablas, listas y campos de texto.",
    "Every other row": "Una fila de cada dos",
    "The second row colour of a table.":
        "El segundo color de fila de una tabla.",
    "Headers": "Cabeceras",
    "Table headers and the menu bar.":
        "Cabeceras de tabla y la barra de menús.",
    "The ground of a tooltip.": "El fondo de un tooltip.",
    "Buttons": "Botones",
    "Button face": "Cara del botón",
    "A button at rest.": "Un botón en reposo.",
    "Under the mouse": "Bajo el ratón",
    "A button the mouse is over.": "Un botón con el ratón encima.",
    "Pressed": "Pulsado",
    "A button held down.": "Un botón mantenido pulsado.",
    "Light from above": "Luz desde arriba",
    "Set, a button fades from this colour down to its face, like a key on a mixing desk. Off, the face is flat.":
        "Activado, un botón pasa de este color hacia abajo a su cara, como una tecla de mesa de mezclas. Desactivado, la cara es plana.",
    "Header light from above": "Luz de cabecera desde arriba",
    "The same fade for the table headers and the deck title strips.":
        "El mismo degradado para las cabeceras de tabla y las franjas de título de los decks.",
    "Lines": "Líneas",
    "Hairlines": "Líneas finas",
    "Frames, the table grid and separators.":
        "Marcos, la cuadrícula de la tabla y los separadores.",
    "Outlines": "Contornos",
    "A control's frame and the scrollbar handle.":
        "El marco de un control y el tirador de la barra de desplazamiento.",
    "All ordinary text.": "Todo el texto normal.",
    "Dim text": "Texto atenuado",
    "Disabled text, placeholders and side notes.":
        "Texto desactivado, marcadores de posición y notas al margen.",
    "Accent": "Acento",
    "The default button and a switched-on toggle.":
        "El botón predeterminado y un interruptor encendido.",
    "Text on the accent": "Texto sobre el acento",
    "The caption on an accent fill.": "El rótulo sobre un relleno de acento.",
    "Accent as text": "Acento como texto",
    "Links, focus rings and the round bands' lettering.":
        "Enlaces, anillos de foco y las letras de las bandas de ronda.",
    "Selection": "Selección",
    "Selected row": "Fila seleccionada",
    "The band of the selected row.": "La banda de la fila seleccionada.",
    "Text on the selection": "Texto sobre la selección",
    "The text in that band.": "El texto en esa banda.",
    "Fade": "Degradado",
    "off": "no",
    "Shape and lettering": "Forma y letra",
    "Corners:": "Esquinas:",
    "Buttons:": "Botones:",
    "Tabs:": "Pestañas:",
    "Focus:": "Foco:",
    "Font:": "Letra:",
    "Outlined": "Con contorno",
    "Flat, no frame": "Plano, sin marco",
    "Desk key, lit from above": "Tecla de mesa, iluminada desde arriba",
    "Dark, glowing rim when on": "Oscuro, borde brillante al encender",
    "Soft filled": "Relleno suave",
    "Pill, fully rounded": "Píldora, totalmente redondeado",
    "2 px frame, high contrast": "Marco de 2 px, alto contraste",
    "Underlined": "Subrayado",
    "Segmented": "Segmentado",
    "Desk keys": "Teclas de mesa",
    "Pills": "Píldoras",
    "Ring around the field": "Anillo alrededor del campo",
    "Line under the field": "Línea bajo el campo",
    "Saved looks are kept on this computer. The app takes a changed look on its next start.":
        "Los aspectos guardados se quedan en este ordenador. La app aplica un aspecto modificado en su próximo inicio.",
    "⚠ Hard to read:": "⚠ Difícil de leer:",
    "✓ Every text reads clearly against its ground.":
        "✓ Todo el texto se distingue bien de su fondo.",
    "%s: %.1f : 1, should be at least %.1f":
        "%s: %.1f : 1, debería ser al menos %.1f",
    "Text on lists": "Texto sobre listas",
    "Text on every other row": "Texto sobre una fila de cada dos",
    "Text on the window": "Texto sobre la ventana",
    "Text on buttons": "Texto sobre botones",
    "Dim text on lists": "Texto atenuado sobre listas",
    "Planning": "Planificación",
    "Playing": "Reproducción",
    "Group": "Grupo",
    "Heat %d": "Grupo %d",
    "▼  PRELIMINARY ROUND  (2 heats)": "▼  PRELIMINARY ROUND  (2 grupos)",
    "Button": "Botón",
    "Switched on": "Encendido",
    "Disabled": "Desactivado",
    "Search…": "Buscar…",
    "Ticked": "Marcado",
    "Dim text: a hint, a placeholder.":
        "Texto atenuado: una pista, un marcador de posición.",
    "Welcome to DanceSport Planner & Player":
        "Bienvenido a DanceSport Planner & Player",
    "AI Song Suggestions": "Sugerencias de temas por IA",
    "Previous session crashed": "La sesión anterior se cerró inesperadamente",
    "Previous session logged an error": "La sesión anterior registró un error",
    "⚠  Last session hit an error it did not handle; the app may have kept running.\n"
    "\n"
    "The error is under 'Show Details…' (it is overwritten on every start).":
        "⚠  La última sesión tuvo un error no controlado; puede que la app siguiera funcionando.\n"
        "\n"
        "El error está en 'Mostrar detalles…' (se sobrescribe en cada inicio).",
    "Settings — app mode, library paths & analysis":
        "Ajustes — modo, rutas de la biblioteca y análisis",
    "Settings — library paths, global search & analysis":
        "Ajustes — rutas de la biblioteca, búsqueda global y análisis",
    "⌨  Keyboard shortcuts  (F1)": "⌨  Atajos de teclado  (F1)",
    "⛶  Fullscreen  (F11)": "⛶  Pantalla completa  (F11)",
    "⛶  Exit Fullscreen  (F11)": "⛶  Salir de pantalla completa  (F11)",
    "⛶  Fullscreen clock:":
        "⛶  Reloj en pantalla completa:",
    "Date and time (Sat, 10.10.2026 20:45:12)":
        "Fecha y hora (Sáb, 10.10.2026 20:45:12)",
    "Only the time (20:45:12)":
        "Solo la hora (20:45:12)",
    "Shortcuts (F1), manual and about this app":
        "Atajos (F1), manual y acerca de esta app",
    "ℹ  About…": "ℹ  Acerca de…",
    "About": "Acerca de",
    "Project": "Proyecto",
    "Closing": "Cerrando",
    "🔉 Fading out the music…\nThe app closes in a moment.":
        "🔉 Bajando la música…\nLa app se cierra en un momento.",
    "Music is playing": "Está sonando música",
    "Music is playing. Quit anyway and stop it?":
        "Está sonando música. ¿Salir de todos modos y detenerla?",
    "Author": "Autor",
    "License": "Licencia",
    "App icon": "Icono de la app",
    "Icons": "Iconos",
    "Voices": "Voces",
    "AI-generated, non-commercial use":
        "Generado por IA, solo uso no comercial",
    "Model": "Modelo",
    "Libraries": "Bibliotecas",
    "Word lists: %s": "Listas de palabras: %s",
    "all licences": "todas las licencias",
    "Which library should this index cover?":
        "¿Qué biblioteca debe cubrir este índice?",
    "What should be exported?":
        "¿Qué debe ir en el paquete del local?",
    "Settings saved.": "Ajustes guardados.",
    "Database cleanup done.": "Limpieza de la base de datos terminada.",
    "Loading library…": "Cargando la biblioteca…",
    "Loading music library…": "Cargando la biblioteca de música…",
    "Library: loading…": "Biblioteca: cargando…",
    "Generating playlist…": "Generando la lista…",
    "Matching against your library…": "Comparando con tu biblioteca…",
    "Dance music for kids from the last 18 months": "Música de baile para niños de los últimos 18 meses",
    "🤖  The model is thinking": "🤖  El modelo está pensando",
    "Asking the model…": "Preguntando al modelo…",
    "Asking the model for a playlist…": "Pidiendo una lista al modelo…",
    "Fetching the model list…": "Obteniendo la lista de modelos…",
    "Cancelling…": "Cancelando…",
    "Analysis failed.": "El análisis falló.",
    "AI playlist failed.": "La lista por IA falló.",
    "AI playlist: nothing usable.": "Lista por IA: nada aprovechable.",
    "Practice failed.": "La práctica falló.",
    "Practice: no matching tracks.": "Práctica: no hay temas que encajen.",
    "Global index failed.": "El índice global falló.",
    "Similar-track analysis failed.": "El análisis de temas similares falló.",
    "Repository scan cancelled.": "Exploración del repositorio cancelada.",
    "Import: no tracks detected": "Importar: no se detectaron temas",
    "No parseable suggestions returned.":
        "No se recibieron sugerencias aprovechables.",
    "Could not fetch models (using fallback list).":
        "No se pudieron obtener los modelos (se usa la lista de reserva).",
    "Load the music library first.": "Primero carga la biblioteca de música.",
    "Nothing to export — all playlists are empty.":
        "Nada que exportar — todas las listas están vacías.",
    "Nothing to save — all playlists are empty.":
        "Nada que guardar — todas las listas están vacías.",
    "Nothing to save — the day decks are empty.":
        "Nada que guardar — los decks del día están vacíos.",
    "Nothing to save yet.": "Todavía no hay nada que guardar.",
    "Nothing to undo yet": "Todavía no hay nada que deshacer",
    "Nothing to redo": "Nada que rehacer",
    "Undo: %s\n"
    "%s step(s) available  ·  Ctrl+Z":
        "Deshacer: %s\n"
        "%s paso(s) disponible(s)  ·  Ctrl+Z",
    "Redo: %s\n"
    "%s step(s) available  ·  Ctrl+Y":
        "Rehacer: %s\n"
        "%s paso(s) disponible(s)  ·  Ctrl+Y",
    "↶  Undo — %s": "↶  Deshacer — %s",
    "↷  Redo — %s": "↷  Rehacer — %s",
    "restored %s": "%s restaurado",
    "removed %s": "%s quitado",
    "replaced %s → %s": "%s reemplazado → %s",
    "moved %s": "%s movido",
    "playlist rename": "lista renombrada",
    "deck layout change": "cambio de distribución de decks",
    "view / settings change": "cambio de vista / ajustes",
    "“%s” and “%s”": "«%s» y «%s»",
    "%s tracks (“%s”, “%s”, …)": "%s temas («%s», «%s», …)",
    "No files added yet.": "Todavía no se han añadido archivos.",
    "No song selected": "Ningún tema seleccionado",
    "No playing row found.": "No se encontró ninguna fila en reproducción.",
    "No dances for this class.": "No hay bailes para esta clase.",
    "No similar tracks found.": "No se encontraron temas similares.",
    "No similar tracks found for that file.":
        "No se encontraron temas similares a ese archivo.",
    "No reference playlist yet.": "Todavía no hay lista de referencia.",
    "No auto-advance pause is running to extend.":
        "No hay ninguna pausa de avance automático en curso que alargar.",
    "The cartwall's page, cursor and volume keys are on the ⌨  Desk keys tab.":
        "Las teclas de página, cursor y volumen de la Cartwall están en la pestaña ⌨  Teclas de la mesa.",
    "This wall has no pads yet.": "Esta Cartwall todavía no tiene pads.",
    "Your wishlist is empty — add tracks to a wishlist first.":
        "Tu lista de deseos está vacía — primero añade temas a una lista de deseos.",
    "Saved — it takes effect the next time you start the app.":
        "Guardado — se aplica la próxima vez que inicies la app.",
    "Then restart the app — nothing else to configure.":
        "Luego reinicia la app — no hay nada más que configurar.",
    "ffmpeg not found": "ffmpeg no encontrado",
    "In a terminal:":
        "En un terminal:",
    "…no Homebrew yet? That line first:":
        "…¿aún sin Homebrew? Primero esta línea:",
    "…or with Homebrew, on any distro:":
        "…o con Homebrew, en cualquier distribución:",
    "…or download a build from <a href='https://www.gyan.dev/ffmpeg/builds/'>gyan.dev/ffmpeg/builds</a> and drop <code>ffmpeg.exe</code> into this app's folder.":
        "…o descarga una compilación de <a href='https://www.gyan.dev/ffmpeg/builds/'>gyan.dev/ffmpeg/builds</a> y pon <code>ffmpeg.exe</code> en la carpeta de esta app.",
    "(multimedia unavailable)": "(multimedia no disponible)",
    "Play a title first — then TSO sets its heat tempo.":
        "Reproduce primero un título — entonces TSO fija el tempo de su grupo.",
    "This title has no detected tempo — can't equalize.":
        "Este título no tiene tempo detectado — no se puede igualar.",
    "The fader can't reach that tempo for this title.":
        "El fader no alcanza ese tempo para este título.",
    "Preview player disabled — re-enable it in ⚙ Settings.":
        "Reproductor de vista previa desactivado — vuelve a activarlo en ⚙ Ajustes.",
    "Pick a playlist again to choose a different track":
        "Elige de nuevo una lista para tomar otro tema",
    "Pick “Replace…” again to choose a different track":
        "Elige de nuevo «Reemplazar…» para tomar otro tema",
    "%s: strategy set to %s — ↺ a song or dance to apply":
        "%s: estrategia fijada en %s — ↺ en un tema o baile la aplica",
    "%s: %s · %s — ↺ a song or dance to apply":
        "%s: %s · %s — ↺ en un tema o baile la aplica",
    "↻ %s re-rolled — %s": "↻ %s sorteado de nuevo — %s",
    "↻ %s re-rolled — %s · %s": "↻ %s sorteado de nuevo — %s · %s",
    "Re-roll failed: %s": "Falló el nuevo sorteo: %s",
    "this comp": "esta competición",
    "all playlists": "todas las listas",
    "Listen to this track": "Escuchar este tema",
    "Play / stop this track": "Reproducir / detener este tema",
    "Play / stop this file": "Reproducir / detener este archivo",
    "Play / stop the base track these results are based on":
        "Reproducir / detener el tema base de estos resultados",
    "Listen to this pad while you set its level":
        "Escuchar este pad mientras ajustas su nivel",
    "Jump back to the start (0:00) of this track":
        "Volver al inicio (0:00) de este tema",
    "Click to collapse / expand": "Clic para contraer / expandir",
    "Click to focus · right-click or double-click to rename":
        "Clic para activar · clic derecho o doble clic para renombrar",
    "Double-click to rename this page":
        "Doble clic para renombrar esta página",
    "Double-click to type a value": "Doble clic para escribir un valor",
    "Drag here to move": "Arrastra aquí para mover",
    "Drag here to move the preview player":
        "Arrastra aquí para mover el reproductor de vista previa",
    "Unfold this playlist": "Desplegar esta lista",
    "Fold the library pane to its header":
        "Plegar el panel de la biblioteca a su cabecera",
    "%s — folded.  Click to unfold.": "%s — plegado.  Clic para desplegar.",
    "%s — folded.  Click to open.": "%s — plegado.  Clic para abrir.",
    "Open the %s panel.": "Abrir el panel %s.",
    "Compact the %s panel to its header tab —\n"
    "click the tab (or this arrow) to open it again.":
        "Compactar el panel %s a su pestaña de cabecera —\n"
        "haz clic en la pestaña (o en esta flecha) para abrirlo de nuevo.",
    "Close the preview and stop playback  (Ctrl+X / Esc)":
        "Cerrar la vista previa y detener la reproducción  (Ctrl+X / Esc)",
    "Close the tournament day — clears all 📅 day decks":
        "Cerrar el día de torneo — vacía todos los 📅 decks del día",
    "Back to this slot's default key":
        "Volver a la tecla predeterminada de esta posición",
    "Export or import this wall": "Exportar o importar esta Cartwall",
    "🔉  Duck to:": "🔉  Bajar al:",
    "How loud everything stays while 🔉 Duck is pressed on the player\ncard, the mini player or the presenter screen: low enough to talk\nover, loud enough to keep the floor moving. 0 % is silence.":
        "Cuánto suena todo mientras 🔉 Bajar está pulsado en la tarjeta del\nreproductor, el minirreproductor o la pantalla de presentación: lo\nbastante bajo para hablar encima, lo bastante alto para que la pista\nsiga bailando. 0 % es silencio.",
    "🎵  When the main player starts a title:":
        "🎵  Cuando el reproductor principal empieza un título:",
    "<b>🎛 Cartwall</b> — what the pads do to the music, and what every pad follows unless it was given its own.":
        "<b>🎛 Cartwall</b> — lo que los pads hacen con la música y lo que sigue cada pad salvo que tenga su propio ajuste.",
    "🎛  All pads":
        "🎛  Todos los pads",
    "🎶  Pads set to 🎶 Background":
        "🎶  Pads en 🎶 Fondo",
    "Tapped again or ⏹, a background pad fades out like every other pad (⏱ above).":
        "Pulsado otra vez o con ⏹, un pad de fondo se desvanece como cualquier otro pad (⏱ arriba).",
    "⏱  Tapped again or ⏹ — fade the pad out over:":
        "⏱  Pulsado otra vez o ⏹ — el pad se desvanece en:",
    "How long a pad takes to let go when it is tapped again or ⏹\nstops the wall. A pad can override this in its own settings.":
        "Cuánto tarda un pad en apagarse cuando se vuelve a pulsar o ⏹\ndetiene la cartwall. Cada pad puede cambiarlo en sus propios ajustes.",
    "🔉  Ticking 🎶 Background sets the pad's volume to:":
        "🔉  Marcar 🎶 Fondo pone el volumen del pad en:",
    "A bed at full volume is as loud as the dance music it fills in\nfor. Pads already set to 🎶 Background keep their own volume.":
        "Un fondo a volumen completo suena tan fuerte como la música de baile\ncuya pausa llena. Los pads ya marcados como 🎶 Fondo conservan su volumen.",
    "▶  When fired — fade the pad in over:":
        "▶  Al dispararlo — el pad entra con fundido en:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to come\nup from silence when it is fired. 0 s starts it at full volume.":
        "Cuánto tarda un pad del 🎛 cartwall marcado como 🎶 Fondo en\nsubir desde el silencio al dispararlo. 0 s lo inicia a volumen completo.",
    "🌙  …fading the pad out over:":
        "🌙  …desvaneciendo el pad en:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to go\nsilent once a title starts.":
        "Cuánto tarda un pad del 🎛 cartwall marcado como 🎶 Fondo en\nquedar en silencio cuando empieza un título.",
    "⏳  When the main player stops — wait:":
        "⏳  Cuando para el reproductor principal — esperar:",
    "How long the main player has to stay stopped before a 🎛 cartwall\npad set to 🎶 Background fades back in.\n\nBetween two titles the deck stops for a moment. Without a wait,\nthe bed would swell up in every such gap and dip again as soon as\nthe next title starts. A title starting during the wait keeps the\nbed down.\n\nThere is no wait when a title starts: the bed gets out of the way\nat once, so it never plays over the first notes.\n\n0 s brings it back the moment the music stops, gaps included.\nStandard 0.3 s; much longer feels as if the bed lags behind.":
        "Cuánto tiempo debe estar parado el reproductor principal antes de que\nun pad del 🎛 cartwall marcado como 🎶 Fondo vuelva con fundido.\n\nEntre dos títulos el deck se detiene un momento. Sin espera, el fondo\nsubiría en cada hueco y volvería a bajar en cuanto empezara el\nsiguiente título. Si un título empieza durante la espera, el fondo\nse queda abajo.\n\nCuando empieza un título no hay espera: el fondo se aparta enseguida\ny nunca suena sobre las primeras notas.\n\n0 s lo trae de vuelta en cuanto para la música, también en los huecos.\nEstándar 0,3 s; mucho más parece que el fondo va con retraso.",
    "🌅  …then fade the pad back in over:":
        "🌅  …y luego el pad vuelve con fundido en:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to come\nback up to its full volume once the music stops.":
        "Cuánto tarda un pad del 🎛 cartwall marcado como 🎶 Fondo en\nvolver a su volumen completo cuando la música para.",
    "🖌  Default wall colour:":
        "🖌  Color por defecto de la cartwall:",
    "The wall's default colour: every pad without a colour of its own\n(🎨 Colour ▸ Wall default) shows it. A pad given its own keeps it.":
        "El color por defecto de la cartwall: cada pad sin color propio\n(🎨 Color ▸ Por defecto de la cartwall) lo muestra. Un pad con color propio lo conserva.",
    "Mute and keep playing":
        "Silenciar y seguir sonando",
    "Pause":
        "Pausa",
    "What a 🎛 cartwall pad set to 🎶 Background does once the music\nstarts.\n\nMute and keep playing: it runs on silently under the title and\nfades back in when the music stops.\nPause: it holds where it was and carries on from there when\nthe music stops.":
        "Qué hace un pad del 🎛 cartwall marcado como 🎶 Fondo cuando empieza\nla música.\n\nSilenciar y seguir sonando: sigue en silencio bajo el título y\nvuelve a entrar con fundido cuando la música para.\nPausa: se detiene donde estaba y sigue desde ahí cuando\nla música para.",
    "🎶  Background: pause while a title plays":
        "🎶  Fondo: pausar mientras suena un título",
    "The other way round from 🔈: a title starting on the main\nplayer pauses this pad, and it carries on from where it was\nwhen the music stops.\n(⚙ Settings → 🎛 Cartwall → 🎶 Background pads)":
        "Al revés que 🔈: cuando empieza un título en el reproductor\nprincipal, este pad se pausa y sigue desde donde estaba\ncuando la música para.\n(⚙ Ajustes → 🎛 Cartwall → 🎶 Pads de fondo)",
    "🔈  While a pad plays, the main music ducks to:":
        "🔈  Mientras suena un pad, la música principal baja al:",
    "How loud the music stays while a 🎛 cartwall pad set to 🔈 pull\nthe music down plays, in percent of its volume like 🔉 Duck to.\n10 % is about −20 dB: a fanfare cuts through. 30 % (about −10 dB)\nonly sits the music back. 0 % is silence.":
        "Qué volumen conserva la música mientras suena un pad del 🎛 cartwall con\n🔈 bajar la música, en porcentaje de su volumen como en 🔉 Bajar al.\n10 % son unos −20 dB: una fanfarria se abre paso. 30 % (unos −10 dB)\nsolo aparta la música. 0 % es silencio.",
    "A duck, here or a pad's on the 🎛 Cartwall tab, is a percentage of the music's volume, not of its loudness: 50 % ≈ −6 dB, 30 % ≈ −10 dB (sounds about half as loud), 20 % ≈ −14 dB, 10 % ≈ −20 dB.":
        "Una atenuación, aquí o la de un pad en la pestaña 🎛 Cartwall, es un porcentaje del volumen de la música, no de su sonoridad: 50 % ≈ −6 dB, 30 % ≈ −10 dB (suena más o menos la mitad de fuerte), 20 % ≈ −14 dB, 10 % ≈ −20 dB.",
    "↩  Fade in at a time marker over:":
        "↩  Entrada gradual en una marca de tiempo:",
    "A title picked up at its ↩ time marker lands in the middle of the\n"
    "music, so the big player brings it up over these seconds. A Paso\n"
    "Doble always starts abruptly: the couples stand and go on the beat.\n"
    "0 = off.":
        "Un tema retomado en su ↩ marca de tiempo cae en medio de la música,\nasí que el reproductor grande lo sube durante estos segundos. Un Paso\nDoble siempre empieza de golpe: las parejas esperan y salen al compás.\n0 = apagado.",
    "🌅  Fade each title in over:":
        "🌅  Entrada gradual de cada tema en:",
    "The big player starts every title at silence and brings it up\nover these seconds of music. Not a title a 🔀 crossfade brings in,\nwhich has its own ramp. Couples start on the first downbeat, so\nleave it off for a competition. 0 = off.":
        "El reproductor grande empieza cada tema en silencio y lo sube\ndurante estos segundos de música. No un tema que trae un\n🔀 fundido cruzado, que tiene su propia rampa. Las parejas\nempiezan en el primer tiempo, así que déjalo apagado en una\ncompetición. 0 = apagado.",
    "⏩  Start each title this far in:":
        "⏩  Empezar cada tema tan adentro:",
    "The big player skips the first seconds of every title. They do\nnot count against the play length. A title picked up where it\nwas left starts there instead, and a silent intro is still\nskipped on top. Cuts the same seconds from every title. 0 = off.":
        "El reproductor grande salta los primeros segundos de cada tema.\nNo cuentan para la duración. Un tema retomado donde se dejó\nempieza allí, y una intro en silencio se salta además.\nCorta los mismos segundos de cada tema. 0 = apagado.",
    "Reset the tempo to ±0 % (or double-click the fader)":
        "Restablecer el tempo a ±0 % (o doble clic en el fader)",
    "Volume adjustment of this track by Equalize volume (R128)":
        "Ajuste de volumen de este tema por Igualar volumen (R128)",
    "When the library first saw the file (the date it was imported)":
        "Cuándo vio la biblioteca el archivo por primera vez (la fecha de importación)",
    "When the file was created on disk (a copied file gets a new creation time)":
        "Cuándo se creó el archivo en el disco (un archivo copiado recibe una nueva fecha de creación)",
    "When the file was last written, tag edits included":
        "Cuándo se escribió el archivo por última vez, incluidos los cambios de etiquetas",
    "Year from the MP3 tag; the file name only when the tag has none":
        "Año de la etiqueta MP3; el nombre del archivo solo si la etiqueta no lo tiene",
    "Created": "Creado",
    "Modified": "Modificado",
    "Replace via the similar-tracks picker":
        "Reemplazar mediante el selector de temas similares",
    "Put the shipped rule set back.": "Restaurar el reglamento incluido.",
    "Put the whole transcript on the clipboard.":
        "Copiar toda la conversación al portapapeles.",
    "Pick a length or type one: m:ss, seconds, or 'full'":
        "Elige una duración o escríbela: m:ss, segundos o 'completo'",
    "%s — its own length":
        "%s — duración propia",
    "This dance has its own play length in the 🏆 tournament set\n(⚙ Settings → 🎛 Playsets). − / + and typing change it there.":
        "Este baile tiene su propia duración en el set 🏆 de torneo\n(⚙ Ajustes → 🎛 Sets de reproducción). − / + y escribir la cambian allí.",
    "<b>⏱ Per dance</b> — a dance given a length of its own is cut there instead, as long as a list plays this set's length and is not on ⏭ Auto with no pause. The ▶ Playing panel names the dance under its length.":
        "<b>⏱ Por baile</b> — un baile con duración propia se corta ahí, mientras una lista suene con la duración de este set y no vaya en ⏭ Auto sin pausa. El panel ▶ Reproducción nombra el baile bajo su duración.",
    "— the set's length":
        "— la duración del set",
    "<b>💃 Per dance</b> — pick a dance: its length, its rounds, its pitch target and its relaxed top tempo. The list names what differs from the default.":
        "<b>💃 Por baile</b> — elige un baile: su duración, sus rondas, su compás objetivo y su tempo máximo tranquilo. La lista indica lo que difiere del valor predeterminado.",
    "🎉 Party dances":
        "🎉 Bailes de fiesta",
    "⏱  Length:":
        "⏱  Duración:",
    "🎚  Pitch to:":
        "🎚  Ajustar a:",
    "🛋  Top tempo:":
        "🛋  Tempo máximo:",
    "<b>⏱ Per round</b> — the lengths of one kind of round, every heat of it alike, on top of the per-dance ones. Left on “— the dance's length”, a dance runs its per-dance length in that round. One setting covers every intermediate round.":
        "<b>⏱ Por ronda</b> — las duraciones de un tipo de ronda, iguales en cada una de sus series, por encima de las de cada baile. Dejado en «— la duración del baile», un baile usa en esa ronda su duración por baile. Un mismo ajuste vale para cada ronda intermedia.",
    "after highlight %d":
        "tras el clímax %d",
    "Full, or stop after a highlight — the same as 🐂 Paso Doble: stop after highlight above.":
        "Completo, o parar tras un clímax — lo mismo que 🐂 Paso Doble: parar tras el clímax arriba.",
    "Full, or stop after a highlight in this kind of round — a final in full, a Vorrunde after the 2nd.":
        "Completo o parar tras un clímax en este tipo de ronda: una final completa, una primera ronda tras el 2.º.",
    "— the dance's length":
        "— la duración del baile",
    "m:ss, seconds, or 'full' — Enter to keep, Esc to abandon":
        "m:ss, segundos o 'completo' — Intro la conserva, Esc la descarta",
    "full — to each title's own end":
        "completo — hasta el final propio de cada título",
    "full": "completo",
    "🎯  no marks — scrub to a crash and mark it":
        "🎯  sin marcas — avanza hasta un golpe y márcalo",
    "“Proven” = songs in any of your playlists · “New” = in none.":
        "«Probados» = temas de alguna de tus listas · «Nuevos» = de ninguna.",
    "e.g. a song title, mood, or leave blank":
        "p. ej. un título, un ambiente, o déjalo en blanco",
    "API base URL:": "URL base de la API:",
    "API key  (free OpenRouter key from openrouter.ai/keys):":
        "Clave de API  (clave gratuita de OpenRouter en openrouter.ai/keys):",
    "Drag in playlists / files…": "Arrastra listas / archivos aquí…",
    "Drop .m3u playlists or audio files here, or click to browse":
        "Suelta aquí listas .m3u o archivos de audio, o haz clic para buscar",
    "Drop an audio file here, or click to browse":
        "Suelta aquí un archivo de audio, o haz clic para buscar",
    "Drop saved .m3u playlists here, or click to browse":
        "Suelta aquí listas .m3u guardadas, o haz clic para buscar",
    "Drop playlists above to check them.":
        "Suelta listas arriba para comprobarlas.",
    "Saved playlists dragged in (.m3u)…":
        "Listas guardadas arrastradas (.m3u)…",
    "Choose an .m3u file…": "Elegir un archivo .m3u…",
    "Browse…": "Examinar…",
    "Add…": "Añadir…",
    "Build / refresh…": "Crear / actualizar…",
    "  Pick a colour…": "  Elegir un color…",
    "↑ resolved above": "↑ resuelto arriba",
    "— Latin —": "— Latino —",
    "⚙  Settings": "⚙  Ajustes",
    "⚗ Analysis": "⚗ Análisis",
    "Default: %s": "Predeterminado: %s",
    "<span style=\"color:%s\">Blue</span>: changed from the default":
        "<span style=\"color:%s\">Azul</span>: distinto del predeterminado",
    "🔎 Find a setting…": "🔎 Buscar un ajuste…",
    "Enter: the next match. Esc: empty the field.": "Intro: la siguiente coincidencia. Esc: vaciar el campo.",
    "No match": "Sin coincidencias",
    "🗄 Database": "🗄 Base de datos",
    "💾 Daily backup": "💾 Copia de seguridad diaria",
    "🔀 Between PCs": "🔀 Entre PCs",
    "🧹 Upkeep": "🧹 Mantenimiento",
    "🎨 Look": "🎨 Aspecto",
    "🖥 Presenter": "🖥 Presentación",
    "📁 Paths": "📁 Rutas",
    "🔊 Sound": "🔊 Sonido",
    "🎚 Equalizer": "🎚 Ecualizador",
    "▶ Player": "▶ Reproductor",
    "📁  New folder…": "📁  Nueva carpeta…",
    "⌨  Shortcuts…": "⌨  Atajos…",
    "⚙  Cartwall settings…": "⚙  Ajustes de la Cartwall…",
    "❔  Shortcuts": "❔  Atajos",
    "▶  Playing": "▶  Reproducción",
    "▶  Playing mode": "▶  Modo reproducción",
    "▶  Load onto the focused deck": "▶  Cargar en el deck activo",
    "▴  Fold decks": "▴  Decks",
    "⊟  Collapse all": "⊟  Contraer",
    "⏹  Stop all": "⏹  Detener todo",
    "⏸  Auto-advance…": "⏸  Avance automático…",
    "⏱ calculating…": "⏱ calculando…",
    "⏳  Comparing…": "⏳  Comparando…",
    "⚡  Generate Playlist": "⚡  Generar lista",
    "✅  Apply": "✅  Aplicar",
    "✅  Keep": "✅  Conservar",
    "✅  Keep all": "✅  Conservar todos",
    "✅  Use this track as replacement": "✅  Usar este tema como reemplazo",
    "✅  No duplicate songs across your open playlist(s).":
        "✅  No hay temas duplicados en tus listas abiertas.",
    "✎  Rename…": "✎  Renombrar…",
    "✏  Rename": "✏  Renombrar",
    "📅  New tournament day…": "📅  Nuevo día de torneo…",
    "✏️  Rename tab…": "✏️  Renombrar pestaña…",
    "✏️  Edit highlights": "✏️  Editar clímax",
    "✏  Editing — pads do not play. Ctrl+click picks several, right-click ⚙ Settings… sets them together.":
        "✏  Editando — los pads no suenan. Ctrl+clic elige varios, clic derecho ⚙ Ajustes… los ajusta juntos.",
    "✕  Close tournament day": "✕  Cerrar el día de torneo",
    "✦  Only never played": "✦  Solo nunca reproducidos",
    "✦ Never played": "✦ Nunca reproducido",
    "➕  Add": "➕  Añadir",
    "➕  Add a heat to this round": "➕  Añadir un grupo a esta ronda",
    "➕  Add files…": "➕  Añadir archivos…",
    "➕  Both": "➕  Ambos",
    "➕ Add competition": "➕ Añadir competición",
    "➖  Remove selected": "➖  Quitar selección",
    "＋  Add playlists…": "＋  Añadir listas…",
    "⬆  Move backup up into this empty slot":
        "⬆  Subir la reserva a este hueco libre",
    "⇅  Swap these two titles\tAlt+S":
        "⇅  Intercambiar estos dos títulos\tAlt+S",
    "♊  Remove duplicate titles in this list":
        "♊  Quitar títulos duplicados de esta lista",
    "⭐  Favorites": "⭐  Favoritos",
    "⭐  Favorites library": "⭐  Biblioteca de favoritos",
    "🎯  Favorites library": "🎯  Biblioteca de favoritos",
    "⭐  Open wishlists": "⭐  Listas de deseos abiertas",
    "⭐  Only tracks in my wishlist(s)":
        "⭐  Solo temas de mis listas de deseos",
    "⭐  Find similar (in my wishlist only)":
        "⭐  Buscar similares (solo en mi lista de deseos)",
    "⭐  Find similar in wishlist (run Audio Analysis first)":
        "⭐  Buscar similares en la lista de deseos (primero ejecuta el análisis de audio)",
    "⭐  Find similar in wishlist (wishlist is empty)":
        "⭐  Buscar similares en la lista de deseos (la lista de deseos está vacía)",
    "🌱  Find similar (never played)":
        "🌱  Buscar similares (nunca reproducidos)",
    "🌱  Find similar, never played (run Audio Analysis first)":
        "🌱  Buscar similares nunca reproducidos (primero ejecuta el análisis de audio)",
    "🌱  Freshness: all tracks": "🌱  Novedad: todos los temas",
    "🔎  Find similar tracks": "🔎  Buscar temas similares",
    "🔎  Find similar (run Audio Analysis first)":
        "🔎  Buscar similares (primero ejecuta el análisis de audio)",
    "🔍  Compare": "🔍  Comparar",
    "🔍  Filter title / artist / comment tag…":
        "🔍  Filtrar título / artista / comentario…",
    "🆕 Last 30 days": "🆕 Últimos 30 días",
    "🆕 Last 90 days": "🆕 Últimos 90 días",
    "🆕 Last 12 months": "🆕 Últimos 12 meses",
    "🆕 Last 18 months": "🆕 Últimos 18 meses",
    '🆕 Last 24 months': '🆕 Últimos 24 meses',
    "🆕 Unplanned": "🆕 Sin planificar",
    "📅  Only not since 1 y": "📅  Solo no reproducidos desde hace 1 año",
    "📅 Not since 1 y": "📅 No desde hace 1 año",
    "📅  Day plan": "📅  Plan del día",
    "📅 Plan tournament day": "📅 Planificar el día de torneo",
    "📅 Tournament day": "📅 Día de torneo",
    "📅 Tournament day closed.": "📅 Día de torneo cerrado.",
    "📜  Find planned before": "📜  Buscar planificados antes",
    "📜  Find planned before (load library first)":
        "📜  Buscar planificados antes (primero carga la biblioteca)",
    "📜  Re-learn playlist popularity…":
        "📜  Volver a aprender la popularidad de las listas…",
    "📚  Library": "📚  Biblioteca",
    "📚  Show never-played tracks": "📚  Mostrar temas nunca reproducidos",
    "📋  Copy": "📋  Copiar",
    "📋  Copy file path": "📋  Copiar ruta del archivo",
    "📋  Copy file path (unavailable)":
        "📋  Copiar ruta del archivo (no disponible)",
    "📋  Copy file path (not in your library)":
        "📋  Copiar ruta del archivo (no está en tu biblioteca)",
    "📋  Based on my playlist history (tracks I play together)":
        "📋  Según mi historial de listas (temas que pongo juntos)",
    "📝  Copy details": "📝  Copiar detalles",
    "📝  Planning": "📝  Planificación",
    "📝  Wish list — the titles below, in that order":
        "📝  Lista de deseos — los títulos de abajo, en ese orden",
    "📂  Open folder": "📂  Abrir carpeta",
    "📂  Show in Explorer": "📂  Mostrar en el Explorador",
    "📂  Show in Explorer (unavailable)":
        "📂  Mostrar en el Explorador (no disponible)",
    "📂  Import M3U…": "📂  Importar M3U…",
    "📂  Add a folder of playlists…": "📂  Añadir una carpeta de listas…",
    "📂  Import — track paths": "📂  Importar — rutas de temas",
    "📂  Drag files in": "📂  Arrastrar archivos aquí",
    "📂  Assign files…": "📂  Asignar archivos…",
    "📂  An .m3u playlist file": "📂  Un archivo de lista .m3u",
    "📂  Drop saved .m3u playlists here, or click to browse":
        "📂  Suelta aquí listas .m3u guardadas, o haz clic para buscar",
    "📄  All pads on one page": "📄  Todos los pads en una página",
    "📊  Analyze loudness (R128)…": "📊  Analizar sonoridad (R128)…",
    "📊  Library gaps…": "📊  Huecos de la biblioteca…",
    "📊 Library gaps": "📊 Huecos de la biblioteca",
    "📤  Export wall…": "📤  Exportar Cartwall…",
    "📥  Import wall…": "📥  Importar Cartwall…",
    "📌  Save state": "📌  Estado",
    "📌 Cartwall docked": "📌 Cartwall acoplada",
    "💾  Save M3U": "💾  Guardar M3U",
    "💾  Save as M3U…": "💾  Guardar como M3U…",
    "💾  Save all": "💾  Guardar",
    "💾  Save all competition M3Us": "💾  Guardar todos los M3U de competición",
    "💾  Save all playlists as M3U": "💾  Guardar todas las listas como M3U",
    "🏆  Save all and add to Tournaments": "🏆  Guardar todo y añadir a Torneos",
    "🏆  Save and add to Tournaments…": "🏆  Guardar y añadir a Torneos…",
    "🏆 Saved and added %d playlist to Tournaments":
        "🏆 Guardada y añadida %d lista a Torneos",
    "🏆 Saved and added %d playlists to Tournaments":
        "🏆 Guardadas y añadidas %d listas a Torneos",
    "🏆 Saved — already in Tournaments": "🏆 Guardado — ya está en Torneos",
    "🔁  Check duplicates": "🔁  Comprobar duplicados",
    "🔁  Endless repeat": "🔁  Repetición sin fin",
    "🔁  Replace…": "🔁  Reemplazar…",
    "🔁  Reset all replacement marks":
        "🔁  Restablecer todas las marcas de reemplazo",
    "🔇  Probe silences…": "🔇  Sondear silencios…",
    "🔇 No audio backend — the cartwall cannot play here.":
        "🔇 Sin motor de audio — la Cartwall no puede sonar aquí.",
    "🔈  Pull the main music down while this pad plays":
        "🔈  Bajar la música principal mientras suena este pad",
    "🔈  While a pad pulling the other pads down plays, they duck to:":
        "🔈  Mientras suena un pad que baja los otros pads, estos bajan al:",
    "How loud a title running on another pad stays while a pad set to\npull the other pads down plays, in percent of that pad's own\nvolume. It comes back to its volume when the pad is over.\nApart from the music duck above. 10 % is about −20 dB, 0 % is silence.":
        "Cuánto suena un título de otro pad mientras suena un pad que baja los\notros pads, en porcentaje del volumen propio de ese título.\nVuelve a su volumen cuando el pad termina.\nAparte del duck de la música de arriba. 10 % son unos −20 dB, 0 % es silencio.",
    "🔈  Pull the other pads down while this pad plays":
        "🔈  Bajar los otros pads mientras suena este pad",
    "A title running on another pad goes down while this pad plays\nand comes back to its own volume afterwards.\nIndependent of the box above: tick one, the other or both.":
        "Un título de otro pad baja mientras suena este pad\ny luego vuelve a su propio volumen.\nIndependiente de la casilla de arriba: marca una, la otra o ambas.",
    "🔁  At a pad's loop point:":
        "🔁  En el punto de bucle de un pad:",
    "Crossover: the next round starts on a second voice shortly before the\nfile ends; the old round fades out while the new one fades in.\nFade out and restart: the pad fades itself out, then starts again\nfrom the top at full level.\nHard stop and restart: the pad jumps straight back to the start.\nHow long that takes is set below.":
        "Fundido cruzado: la siguiente vuelta empieza en una segunda voz poco antes\ndel final del archivo; la vieja se desvanece mientras la nueva aparece.\nFundido y reinicio: el pad se desvanece y vuelve a empezar\ndesde el principio a pleno volumen.\nCorte seco y reinicio: el pad salta de golpe al principio.\nLa duración se ajusta debajo.",
    "🔁  …blend or dip over:":
        "🔁  …fundir o atenuar durante:",
    "How long the crossover, or the dip before the restart, lasts,\ncounted back from the end of the file (never more than a third\nof it). 0 restarts at once. A pad can override this in its own\nsettings.":
        "Cuánto dura el fundido cruzado, o el descenso antes del reinicio,\ncontado hacia atrás desde el final del archivo (nunca más de un tercio\nde este). 0 reinicia de inmediato. Un pad puede cambiarlo en sus\npropios ajustes.",
    "Own crossover":
        "Fundido cruzado propio",
    "How long this pad takes to blend into its next round when it\nloops. Unticked it follows ⚙ Settings → 🎛 Cartwall.":
        "Cuánto tarda este pad en fundirse con su siguiente vuelta cuando\nestá en bucle. Sin marcar, sigue ⚙ Ajustes → 🎛 Cartwall.",
    "Crossover":
        "Fundido cruzado",
    "Fade out and restart":
        "Fundido y reinicio",
    "Hard stop and restart":
        "Corte seco y reinicio",
    "🔇  Skip the silence at the start and end of the file":
        "🔇  Saltar el silencio al principio y al final del archivo",
    "The pad starts where the music does and ends where it stops: a\njingle that opens with a moment of dead air sounds on the tap, not\na beat later, and the next pad in a queue follows without a gap.":
        "El pad empieza donde empieza la música y acaba donde termina: un\njingle que abre con un instante de silencio suena al pulsar, no un\ntiempo después, y el siguiente pad de una cola sigue sin hueco.",
    "S  Stop the other pads when this one starts":
        "S  Detener los demás pads cuando este empieza",
    "Every other running pad fades out as this one starts —\n"
    "for an anthem or a winners' fanfare that needs the room.":
        "Todos los demás pads en marcha se desvanecen cuando este empieza —\n"
        "para un himno o una fanfarria de ganadores que necesita el espacio.",
    "🎶  Background: dip under the music while a title plays":
        "🎶  Fondo: bajar bajo la música mientras suena un título",
    "The other way round from 🔈: this pad goes silent while the\n"
    "main player plays and comes back up in the pauses.":
        "Al revés que 🔈: este pad se calla mientras suena el\n"
        "reproductor principal y vuelve a subir en las pausas.",
    "🔈 No announcement recordings found for this voice.":
        "🔈 No se encontraron grabaciones de anuncios para esta voz.",
    "🖥  Presenter": "🖥  Presentación",
    "🖥  Presenter — DanceSport Player": "🖥  Presentación — DanceSport Player",
    "🕒 Timetable — presenter screen": "🕒 Horario — pantalla de presentación",
    "✖  Remove": "✖  Quitar",
    "🖨  Print": "🖨  Imprimir",
    "🖨  Export PDF": "🖨  Exportar PDF",
    "🗑  Clear": "🗑  Vaciar",
    "🗑  Remove": "🗑  Quitar",
    "🗑  Remove this title (keep slot)":
        "🗑  Quitar este título (mantener la posición)",
    "🗑  Remove %d selected titles (keep slots)":
        "🗑  Quitar %d títulos seleccionados (mantener las posiciones)",
    "🗑  Remove this title": "🗑  Quitar este título",
    "🗑  Remove %d selected titles": "🗑  Quitar %d títulos seleccionados",
    "🗑  Remove from tree": "🗑  Quitar del árbol",
    "🗑  Remove from wishlist": "🗑  Quitar de la lista de deseos",
    "🗑  Remove this backup\tCtrl+Del": "🗑  Quitar esta reserva\tCtrl+Supr",
    "🗑  Remove this empty slot": "🗑  Quitar este hueco vacío",
    "🗑  Remove this heat (all dances)\tCtrl+Del":
        "🗑  Quitar este grupo (todos los bailes)\tCtrl+Supr",
    "🗑  Remove this round (all heats)":
        "🗑  Quitar esta ronda (todos los grupos)",
    "🗜  Compact": "🗜  Compacto",
    "🚫  No groups": "🚫  Sin grupos",
    "🔢  Numbers": "🔢  Números",
    "Full headers": "Cabeceras completas",
    "Split 50:50": "Dividir 50:50",
    "Click picks the header view, the mouse wheel steps through them.": "Un clic elige la vista de cabeceras, la rueda del ratón las recorre.",
    "🧹  Clear": "🧹  Vaciar",
    "🧹  Clear all playlists": "🧹  Vaciar todas las listas",
    "🧹  Empty this playlist": "🧹  Vaciar esta lista",
    "🧹  Clean up database…": "🧹  Limpiar la base de datos…",
    "🧹  Export unused": "🧹  Exportar no usados",
    "🧹  Reference base": "🧹  Base de referencia",
    "🧹  Remove": "🧹  Quitar",
    "🧹  Remove tracks already in a playlist":
        "🧹  Quitar temas que ya están en una lista",
    "🧹 Tournament-day playlists cleared.":
        "🧹 Listas del día de torneo vaciadas.",
    "🧳  USB export": "🧳  A USB",
    "🧳 USB export": "🧳 Exportar a USB",
    "🧳 USB export aborted — incomplete bundle removed.":
        "🧳 Exportación a USB cancelada — paquete incompleto eliminado.",
    "🧭  Fix paths": "🧭  Corregir rutas",
    "🧭  Fix (overwrite)": "🧭  Corregir (sobrescribir)",
    "🧭  Fix (swap in playlists)": "🧭  Corregir (cambiar en las listas)",
    "🧱  Build ALL caches…": "🧱  Crear TODAS las cachés…",
    "🤖  AI Playlist…": "🤖  Lista por IA…",
    "🤖  AI playlist": "🤖  Lista por IA",
    "🤖  Build": "🤖  Crear",
    "🤖  Get Suggestions": "🤖  Obtener sugerencias",
    "🤖  Conversation with the model": "🤖  Conversación con el modelo",
    "🤸  Practice / party playlist": "🤸  Lista de práctica / fiesta",
    "🎉  Party set": "🎉  Set de fiesta",
    "🎉  Party playlist (alternating 3-dance rounds, all dances)":
        "🎉  Lista de fiesta (rondas alternas de 3 bailes, todos los bailes)",
    "🏆  Tournaments": "🏆  Torneos",
    "🏆  Tournament set": "🏆  Set de torneo",
    "🏆 Tournament only": "🏆 Solo torneo",
    "🏷  Re-read MP3 tags": "🏷  Volver a leer etiquetas MP3",
    "🏷  Re-read MP3 tags (unavailable)":
        "🏷  Volver a leer etiquetas MP3 (no disponible)",
    "🐂  Analyze PD highlights…": "🐂  Analizar clímax de PD…",
    "🎯  Mark highlight now": "🎯  Marcar clímax ahora",
    "🎯 Highlights cleared — 🐂 auto-detection will run again.":
        "🎯 Clímax borrados — 🐂 la detección automática volverá a ejecutarse.",
    "🎯 Last mark deleted — 🐂 auto-detection takes over again.":
        "🎯 Última marca borrada — 🐂 la detección automática vuelve a encargarse.",
    "🎯 Play a Paso Doble first, then click when a highlight hits.":
        "🎯 Reproduce primero un Paso Doble y haz clic cuando llegue un clímax.",
    "🎵  Check music": "🎵  Comprobar música",
    "🎵  Check music speed": "🎵  Comprobar velocidad de la música",
    "🎵  Check music speed (unavailable)":
        "🎵  Comprobar velocidad de la música (no disponible)",
    "🎵  Music check": "🎵  Comprobación de música",
    "🎵 Checks": "🎵 Comprobaciones",
    "🎵 Music speed": "🎵 Velocidad de la música",
    "🎵 Music check aborted.": "🎵 Comprobación de música cancelada.",
    "🎵  One flat list of": "🎵  Una lista plana de",
    "🎵  Show its tracks": "🎵  Mostrar sus temas",
    "🎵 0 titles": "🎵 0 títulos",
    "🎵 %d title": "🎵 %d título",
    "🎵 %d titles": "🎵 %d títulos",
    "  ·  ✦ %d new": "  ·  ✦ %d nuevos",
    "🎼  Build chroma cover / remix index…":
        "🎼  Crear índice chroma de versiones / remixes…",
    "🎚️  Open playlists": "🎚️  Listas abiertas",
    "🎚️  Timbre + Rhythm (librosa)": "🎚️  Timbre + ritmo (librosa)",
    "🎛 Playsets": "🎛 Sets de reproducción",
    "🎛 No free pad voice — every voice holds a looping pad.":
        "🎛 No hay voz de pad libre — cada voz tiene un pad en bucle.",
    "🎤 Vocal": "🎤 Voz",
    "🎙️  Only instrumental tracks (no vocals)":
        "🎙️  Solo temas instrumentales (sin voz)",
    "🎧  Open in external player": "🎧  Abrir en reproductor externo",
    "🌐  Whole repository": "🌐  Todo el repositorio",
    "🌐  Build librosa index (needs librosa)":
        "🌐  Crear índice librosa (necesita librosa)",
    "🌐  Build / refresh librosa audio index (whole repo)…":
        "🌐  Crear / actualizar índice de audio librosa (todo el repositorio)…",
    "🔬  Timbre Gaussian / KL (Mandel-Ellis)":
        "🔬  Timbre gaussiano / KL (Mandel-Ellis)",
    "⚠  That spot is no longer in an open deck.":
        "⚠  Ese punto ya no está en ningún deck abierto.",
    "↺  Default blue": "↺  Azul predeterminado",
    "↺  Default rules": "↺  Reglas predeterminadas",
    "1 playlist": "1 lista",
    "%d playlist": "%d lista",
    "%d playlists": "%d listas",
    "No playlist": "Ninguna lista",
    "No wishlist": "Ninguna lista de deseos",
    "1 wishlist": "1 lista de deseos",
    "2 wishlists": "2 listas de deseos",
    "3 wishlists": "3 listas de deseos",
    "4 wishlists": "4 listas de deseos",
    "4 wishlists (2×2)": "4 listas de deseos (2×2)",
    "Build a practice playlist into the focused deck:\n"
    "• Practice for a tournament class — the class's dances round-robin\n"
    "  (e.g. Latin S: SA, CC, RB, PD, JI …), TSO-conform, popular + fresh.\n"
    "• Party — alternating 3-dance rounds across all dances.\n"
    "Draw from your ⭐ Favorites (unused tracks), the open wishlists\n"
    "or a chosen .m3u file.":
        "Crear una lista de práctica en el deck activo:\n"
        "• Práctica para una clase de torneo — los bailes de la clase por turnos\n"
        "  (p. ej. Latin S: SA, CC, RB, PD, JI …), conforme al TSO, populares + nuevos.\n"
        "• Fiesta — rondas alternas de 3 bailes con todos los bailes.\n"
        "Toma los temas de tus ⭐ Favoritos (temas sin usar), de las listas de deseos\n"
        "abiertas o de un archivo .m3u elegido.",
    "Check every deck track for tournament problems:\n"
    "• Tempo: filename label (T51 = takt/bars per minute, via the dance's\n"
    "  meter) vs the tempo librosa measured — catches mislabeled files.\n"
    "• TSO range: is the tempo inside the official per-dance takt range.\n"
    "• Length: warns when a song is shorter than the 1:30–1:45 play time\n"
    "  or longer than 4:00.\n"
    "• Round structure: uneven dance counts in a round and final/semifinal\n"
    "  heat-count deviations.\n"
    "Suspects can be listened to, removed or replaced from the report.\n"
    "Tempo/range checks need 🔬 Audio Analysis for the measured tempo.":
        "Comprobar cada tema de los decks en busca de problemas de torneo:\n"
        "• Tempo: etiqueta del nombre de archivo (T51 = compases por minuto, según\n"
        "  el compás del baile) frente al tempo medido por librosa — detecta archivos mal etiquetados.\n"
        "• Rango TSO: si el tempo está dentro del rango oficial de compases del baile.\n"
        "• Duración: avisa si un tema es más corto que el tiempo de baile de 1:30–1:45\n"
        "  o más largo que 4:00.\n"
        "• Estructura de ronda: número desigual de bailes en una ronda y desviaciones\n"
        "  en el número de grupos de final/semifinal.\n"
        "Los sospechosos se pueden escuchar, quitar o reemplazar desde el informe.\n"
        "Las comprobaciones de tempo/rango necesitan 🔬 Análisis de audio para el tempo medido.",
    "Collapse every round and dance header of every playlist —\n"
    "click again to open them all.":
        "Contraer todas las cabeceras de ronda y de baile de todas las listas —\n"
        "haz clic de nuevo para abrirlas todas.",
    "The playlist headers: full → 🗜 Compact (per-dance header rows\n"
    "hidden, each round lists its songs directly) → 🚫 No groups (round and\n"
    "─── section headers dropped too, so the list — a Practice / party\n"
    "list above all — is one flat run of songs) → 🔢 Numbers (no groups,\n"
    "plus an Nb. column up front counting the titles).":
        "Las cabeceras de las listas: completo → 🗜 Compacto (filas de cabecera\n"
        "por baile ocultas, cada ronda lista sus temas directamente) → 🚫 Sin grupos (también\n"
        "se quitan las cabeceras de ronda y de sección ───, así que la lista — sobre todo una\n"
        "lista de práctica / fiesta — es una serie continua de temas) → 🔢 Números (sin grupos,\n"
        "más una columna Nº delante que cuenta los títulos).",
    "Pick the wishlist area: off, 1, 2, 3, 4 or 4 stacked 2×2.\n"
    "The mouse wheel steps through them, a right click steps back.\n"
    "Off hides it entirely, even with multiple decks.\n"
    "Double-click any deck/wishlist title to rename it.":
        "Elegir la zona de listas de deseos: apagada, 1, 2, 3, 4 o 4 en 2×2.\n"
        "La rueda del ratón las recorre, el clic derecho retrocede un paso.\n"
        "Apagada la oculta por completo, incluso con varios decks.\n"
        "Doble clic en el título de un deck o lista de deseos para renombrarlo.",
    "Export the playlist decks, the party list and the wishlists,\n"
    "each to its own .m3u named after it. Asks first which ones,\n"
    "and where: the playlist folder or a folder of your own.":
        "Exportar los decks de listas, la lista de fiesta y las listas de deseos,\n"
        "cada uno a su propio .m3u con su nombre. Pregunta antes cuáles\n"
        "y dónde: la carpeta de listas o una carpeta propia.",
    "💾 Save all playlists": "💾 Guardar todas las listas",
    "What should be saved?": "¿Qué se debe guardar?",
    "Where?": "¿Dónde?",
    "The playlist folder: %s": "La carpeta de listas: %s",
    "A folder of your own:": "Una carpeta propia:",
    "📂  Choose…": "📂  Elegir…",
    "💾  Save": "💾  Guardar",
    "Put the notes back into the main window.\n"
    "They return to the edge they were last docked at.":
        "Devolver las notas a la ventana principal.\n"
        "Vuelven al borde donde estaban acopladas por última vez.",
    "Import notes from a Markdown or text file, at the cursor.\n"
    "Dropping the file onto the sheet does the same.":
        "Importar notas de un archivo Markdown o de texto, en el cursor.\n"
        "Arrastrar el archivo sobre la hoja hace lo mismo.",
    "Export the notes as a Markdown file (Ctrl+S).": "Exportar las notas como archivo Markdown (Ctrl+S).",
    "Empty the whole sheet, no selection needed.\nCtrl+Z brings the notes back.":
        "Vaciar toda la hoja, sin seleccionar nada.\nCtrl+Z recupera las notas.",
    "Import notes": "Importar notas",
    "Export notes": "Exportar notas",
    "Notes (*.md *.markdown *.txt);;All files (*)": "Notas (*.md *.markdown *.txt);;Todos los archivos (*)",
    "Could not read file:\n%s": "No se pudo leer el archivo:\n%s",
    "Export playlists as a self-contained venue bundle — asks first\n"
    "what to take: open decks, the 📅 tournament day, the party list,\n"
    "⭐ wishlists or saved .m3u files, in any combination.\n"
    "One sub-folder per playlist holding its tracks copied in numbered\n"
    "play order (0_0_1 - Title WW29.mp3) plus the playlist's .m3u — each\n"
    "folder plays in order even without the M3U, from any drive,\n"
    "laptop or UltraMixer at the venue (no path fixing needed there).\n"
    "Also offers the 📦 venue pack: this desk in one file for another PC.":
        "Exportar las listas como un paquete autónomo para el local — pregunta primero\n"
        "qué llevar: decks abiertos, el 📅 día de torneo, la lista de fiesta,\n"
        "⭐ listas de deseos o archivos .m3u guardados, en cualquier combinación.\n"
        "Una subcarpeta por lista con sus temas copiados en orden de\n"
        "reproducción numerado (0_0_1 - Title WW29.mp3) más el .m3u de la lista — cada\n"
        "carpeta suena en orden incluso sin el M3U, desde cualquier unidad,\n"
        "portátil o UltraMixer en el local (allí no hace falta corregir rutas).\n"
        "También ofrece el 📦 paquete de sala: esta mesa en un archivo para otro PC.",
    "Export the focused playlist as a printable PDF\n"
    "(rounds, heats, titles, lengths) into the playlist folder.":
        "Exportar la lista activa como PDF imprimible\n"
        "(rondas, grupos, títulos, duraciones) a la carpeta de listas.",
    "Fold every visible playlist deck and wishlist to its header tab —\n"
    "click again to open them all.\n"
    "Click a single tab (or its arrow) to open just that one.":
        "Plegar cada deck de lista y cada lista de deseos visible a su pestaña de cabecera —\n"
        "haz clic de nuevo para abrirlos todos.\n"
        "Haz clic en una sola pestaña (o en su flecha) para abrir solo esa.",
    "Plan a whole tournament day: define the day's competitions\n"
    "(style, age, class, round pattern) and generate them all at once\n"
    "into the 📅 Tournament-day tab — eight dedicated day decks in two\n"
    "sub-tabs, separate from the normal playlists; more than 8\n"
    "competitions stack several per deck. All share one no-repeat\n"
    "pool, so a song never appears in two of the day's competitions\n"
    "(Paso excepted). Exports write one M3U per competition.":
        "Planificar un día de torneo completo: define las competiciones del día\n"
        "(estilo, edad, clase, esquema de rondas) y genéralas todas a la vez\n"
        "en la pestaña 📅 Día de torneo — ocho decks del día propios en dos\n"
        "subpestañas, separados de las listas normales; con más de 8\n"
        "competiciones se apilan varias por deck. Todas comparten un mismo\n"
        "fondo sin repeticiones, así que un tema nunca aparece en dos competiciones\n"
        "del día (salvo el Paso). La exportación escribe un M3U por competición.",
    "Relocate broken track references in the visible deck(s) to matching\n"
    "real files in the library — fixes moved folders / changed drive\n"
    "letters after an import. Anything still unresolved is reported.":
        "Redirigir las referencias rotas de los decks visibles a los archivos\n"
        "reales que coincidan en la biblioteca — corrige carpetas movidas / letras de unidad\n"
        "cambiadas tras una importación. Lo que siga sin resolver se informa.",
    "Save the whole working session right now — every deck, wishlist and the\n"
    "window layout — so it comes back exactly on the next launch.  (Ctrl+Shift+S)\n"
    "(This also happens automatically on every edit and on close.)":
        "Guardar ahora toda la sesión de trabajo — cada deck, lista de deseos y la\n"
        "distribución de la ventana — para que vuelva exactamente igual en el próximo inicio.  (Ctrl+Shift+S)\n"
        "(Esto también ocurre automáticamente con cada cambio y al cerrar.)",
    "Scan the visible playlist deck(s) for songs that appear more than once,\n"
    "then resolve each: keep the ones you want and replace the rest with a\n"
    "similar track (chosen from the Similar-Tracks picker).":
        "Buscar en los decks visibles temas que aparecen más de una vez\n"
        "y resolver cada caso: conserva los que quieras y reemplaza el resto por un\n"
        "tema similar (elegido en el selector de temas similares).",
    "Show / hide the library browser under the wishlists:\n"
    "filter the whole competition library and drag tracks\n"
    "straight into a deck or wishlist.":
        "Mostrar / ocultar el explorador de la biblioteca bajo las listas de deseos:\n"
        "filtra toda la biblioteca de competición y arrastra temas\n"
        "directamente a un deck o lista de deseos.",
    "Show / hide the 🎛 sample-pad wall:\n"
    "drop Tusch, applause or a background bed onto a pad and tap it —\n"
    "it plays on top of the running music instead of replacing it.\n"
    "Drag its title bar to dock it left / right / below, or float it.":
        "Mostrar / ocultar la pared de pads 🎛:\n"
        "suelta un Tusch, aplausos o un fondo sonoro en un pad y púlsalo —\n"
        "suena encima de la música en curso en lugar de reemplazarla.\n"
        "Arrastra su barra de título para acoplarla a la izquierda / derecha / abajo, o déjala flotante.",
    "Space: play / stop the selected song\n"
    "Ctrl + ← / → : seek 30 s back / forward\n"
    "Click a round / dance header to collapse or expand it":
        "Espacio: reproducir / detener el tema seleccionado\n"
        "Ctrl + ← / → : saltar 30 s atrás / adelante\n"
        "Clic en una cabecera de ronda / baile para contraerla o expandirla",
    "💥  The app did not shut down cleanly last time.\n"
    "\n"
    "The crash log of that session is under 'Show Details…' (it is overwritten on every start).":
        "💥  La app no se cerró correctamente la última vez.\n"
        "\n"
        "El registro del fallo de esa sesión está en 'Mostrar detalles…' (se sobrescribe en cada inicio).",
    "AI Error": "Error de IA",
    "CLAUDE_CONFIG_DIR — which claude login the CLI uses.\n"
    "Empty leaves it to the CLI (~/.claude).":
        "CLAUDE_CONFIG_DIR — qué inicio de sesión de claude usa la CLI.\n"
        "Vacío lo deja a la CLI (~/.claude).",
    "Free text. The tempo table, the track catalog and the answer\n"
    "format are added automatically — describe only what makes a\n"
    "playlist good in your eyes.":
        "Texto libre. La tabla de tempos, el catálogo de temas y el formato\n"
        "de respuesta se añaden automáticamente — describe solo lo que para ti\n"
        "hace buena una lista.",
    "How much text this run moves.\n"
    "\n"
    "Sent is everything the model was given (the rules, the library summary, the catalog rows), back is what it answered. The biggest turn is the one that has to fit the model's context window: one prompt plus its reply.\n"
    "\n"
    "Token counts are estimated at ~4 characters each — no backend here reports its real usage.":
        "Cuánto texto mueve esta ejecución.\n"
        "\n"
        "Enviado es todo lo que recibió el modelo (las reglas, el resumen de la biblioteca, las filas del catálogo), recibido es lo que respondió. El turno más grande es el que tiene que caber en la ventana de contexto del modelo: una petición más su respuesta.\n"
        "\n"
        "Los tokens se estiman a ~4 caracteres cada uno — ningún backend aquí informa de su uso real.",
    "Name the tracks yourself. The model does the looking up: it finds\n"
    "the library title behind every shortened or mistyped wish.":
        "Nombra tú los temas. El modelo se encarga de buscarlos: encuentra\n"
        "el título de la biblioteca detrás de cada deseo abreviado o mal escrito.",
    "Style, age, start class, dances and the round pattern come from\n"
    "the panel on the left. The model only picks and orders the music.":
        "Estilo, edad, clase, bailes y el esquema de rondas vienen del\n"
        "panel de la izquierda. El modelo solo elige y ordena la música.",
    "Write the wishes however you like — one per line, a sentence, or a whole sheet pasted in with a column per dance:\n"
    "\n"
    "lw            t               ww        qs\n"
    "White wings   a new life      Willow    quit playing games !!\n"
    "melancolia !  Dance of love   Kiss me   youre so fine\n"
    "\n"
    "Short names and typos are fine. A two-letter code beside a title names its dance, ! or !! marks the ones you really want, and anything else you write here is read as an instruction.":
        "Escribe los deseos como quieras — uno por línea, una frase o una hoja entera pegada con una columna por baile:\n"
        "\n"
        "lw            t               ww        qs\n"
        "White wings   a new life      Willow    quit playing games !!\n"
        "melancolia !  Dance of love   Kiss me   youre so fine\n"
        "\n"
        "Los nombres cortos y las erratas no son problema. Un código de dos letras junto a un título indica su baile, ! o !! marca los que de verdad quieres, y todo lo demás que escribas aquí se lee como una instrucción.",
    "e.g. 'club evening, keep it modern', 'no covers in the final',\n"
    "'the wishes are for a show — put the two marked ones last'":
        "p. ej. 'velada del club, que sea moderno', 'sin versiones en la final',\n"
        "'los deseos son para un espectáculo — pon los dos marcados al final'",
    "🏆  Competition playlist — rounds and heats from the left panel":
        "🏆  Lista de competición — rondas y grupos del panel izquierdo",
    "Drag .m3u playlists or audio files here; drag a title out (e.g. to the reference field) to remove it":
        "Arrastra aquí listas .m3u o archivos de audio; arrastra un título fuera (p. ej. al campo de referencia) para quitarlo",
    "Open file": "Abrir archivo",
    "Open folder": "Abrir carpeta",
    "Show in Explorer": "Mostrar en el Explorador",
    "📂  Drop .m3u playlists (or audio files) here, or click to browse":
        "📂  Suelta aquí listas .m3u (o archivos de audio), o haz clic para buscar",
    "Could not parse any competition lines from the pasted text.\n"
    "Each line needs a class label, a style (STD/LAT) and the\n"
    "heat counts, e.g.  'U21 STD (50) 4 - 4 - 3 - 2 - 1'.":
        "No se pudo leer ninguna línea de competición del texto pegado.\n"
        "Cada línea necesita una etiqueta de clase, un estilo (STD/LAT) y el\n"
        "número de grupos, p. ej.  'U21 STD (50) 4 - 4 - 3 - 2 - 1'.",
    "Let a model build the playlist instead of the scoring algorithm.\n"
    "You give it the rules (a default set is filled in), it picks and\n"
    "orders the music — either into the rounds/heats configured above\n"
    "or as one flat list.\n"
    "Runs on your Claude subscription via the claude CLI, with\n"
    "OpenRouter as fallback.":
        "Deja que un modelo cree la lista en lugar del algoritmo de puntuación.\n"
        "Tú le das las reglas (hay un conjunto predeterminado), él elige y\n"
        "ordena la música — en las rondas/grupos configurados arriba\n"
        "o como una única lista plana.\n"
        "Funciona con tu suscripción de Claude mediante la CLI claude, con\n"
        "OpenRouter como alternativa.",
    "Runs through the claude CLI on your Claude subscription — no API key. Falls back to OpenRouter if that fails.":
        "Funciona mediante la CLI claude con tu suscripción de Claude — sin clave de API. Si falla, recurre a OpenRouter.",
    "⚠ claude CLI not found — OpenRouter will be used. Set the CLAUDE_BIN environment variable to use your subscription.":
        "⚠ CLI claude no encontrada — se usará OpenRouter. Define la variable de entorno CLAUDE_BIN para usar tu suscripción.",
    "Load an existing .m3u into the focused deck or wishlist.\n"
    "Decks detect rounds, dances and heats automatically — a final\n"
    "with extra backup variants (e.g. two Sambas) is handled too.\n"
    "A focused wishlist appends the tracks flat.":
        "Cargar un .m3u existente en el deck o la lista de deseos activos.\n"
        "Los decks detectan rondas, bailes y grupos automáticamente — también una final\n"
        "con variantes de reserva adicionales (p. ej. dos Sambas).\n"
        "Una lista de deseos activa añade los temas sin estructura.",
    "No competitions parsed": "No se reconoció ninguna competición",
    "On: changing a round's strategy re-rolls that whole round.\n"
    "Off: keep the current grid and change only the songs you want\n"
    "via the ↺ buttons (they use the newly selected strategy).":
        "Activado: cambiar la estrategia de una ronda vuelve a sortear toda la ronda.\n"
        "Desactivado: se mantiene la cuadrícula actual y solo cambias los temas que quieras\n"
        "con los botones ↺ (usan la estrategia recién elegida).",
    "Open the last conversation with the model again.\n"
    "It is kept until the next AI run starts.":
        "Volver a abrir la última conversación con el modelo.\n"
        "Se conserva hasta que empieza la siguiente ejecución de IA.",
    "When enabled, songs within a round are scored for\n"
    "timbral similarity to the round's first song.\n"
    "Disable for more varied song choices.":
        "Si está activado, los temas de una ronda se puntúan por\n"
        "similitud de timbre con el primer tema de la ronda.\n"
        "Desactívalo para una selección más variada.",
    "Which titles ⚡ Generate may pick from.\n"
    "Favorites library — everything scanned from your library folder.\n"
    "Open wishlists — only what you parked in the ⭐ wishlists.\n"
    "An .m3u file — only the tracks in that one playlist.\n"
    "With the last two, a dance the pool cannot cover stays blank.":
        "De qué títulos puede elegir ⚡ Generar.\n"
        "Biblioteca de favoritos — todo lo explorado en tu carpeta de biblioteca.\n"
        "Listas de deseos abiertas — solo lo que dejaste en las ⭐ listas de deseos.\n"
        "Un archivo .m3u — solo los temas de esa lista.\n"
        "Con las dos últimas, un baile que el fondo no puede cubrir queda vacío.",
    "“Proven” = songs you played in THIS competition's past lists · “New” = never played.  🎯 keeps a round to this competition; untick it to draw that round from ALL your playlists.":
        "«Probados» = temas que pusiste en listas anteriores de ESTA competición · «Nuevos» = nunca reproducidos.  🎯 mantiene una ronda en esta competición; desmárcalo para sacar esa ronda de TODAS tus listas.",
    "🎯 ticked: draw this round's songs from THIS competition's past lists only.\n"
    "Unticked: draw from ALL your playlists.":
        "🎯 marcado: tomar los temas de esta ronda solo de las listas anteriores de ESTA competición.\n"
        "Desmarcado: tomarlos de TODAS tus listas.",
    "<b>App mode</b> — which side of the app is shown:":
        "<b>Modo de la app</b> — qué parte de la app se muestra:",
    "<b>Favorites library</b> — scanned on start (your tanzcds folder):":
        "<b>Biblioteca de favoritos</b> — se explora al iniciar (tu carpeta tanzcds):",
    "<b>Reference path</b> — base folder the playlist files live in on THIS PC; 🧭 Fix paths re-roots broken references here (e.g. C:\\Users\\…\\my music\\tanzcds):":
        "<b>Ruta de referencia</b> — carpeta base donde están los archivos de las listas en ESTE PC; 🧭 Corregir rutas vuelve a enlazar aquí las referencias rotas (p. ej. C:\\Users\\…\\my music\\tanzcds):",
    "<b>Save-as folder</b> — where 'Save as M3U…' starts (e.g. D:\\Playlists):":
        "<b>Carpeta de Guardar como</b> — donde empieza 'Guardar como M3U…' (p. ej. D:\\Playlists):",
    "<b>Playlist file format</b> — what 'Save as M3U' and the exports write:":
        "<b>Formato de archivo de lista</b> — lo que escriben 'Guardar como M3U' y las exportaciones:",
    "UTF-8 (.m3u) — default": "UTF-8 (.m3u) — predeterminado",
    "UTF-8 with BOM (.m3u) — for Windows tools that guess ANSI":
        "UTF-8 con BOM (.m3u) — para herramientas de Windows que suponen ANSI",
    "UTF-8 (.m3u8) — the encoding named in the extension":
        "UTF-8 (.m3u8) — la codificación indicada en la extensión",
    "UTF-8 keeps every umlaut and is what current players read.\n"
    "Pick the BOM variant only if an older Windows tool shows 'Ã¼' instead\n"
    "of 'ü'; .m3u8 is the same UTF-8 under the extension some players expect.":
        "UTF-8 conserva cada tilde y diéresis y es lo que leen los reproductores actuales.\n"
        "Elige la variante con BOM solo si una herramienta antigua de Windows muestra 'Ã¼' en lugar\n"
        "de 'ü'; .m3u8 es el mismo UTF-8 con la extensión que esperan algunos reproductores.",
    "<b>Search folders</b> — where else to look for a track when a playlist was written on another PC, one folder per line (e.g. F:\\my music and C:\\Users\\…\\Documents\\datein\\my music):":
        "<b>Carpetas de búsqueda</b> — dónde más buscar un tema cuando una lista se escribió en otro PC, una carpeta por línea (p. ej. F:\\my music y C:\\Users\\…\\Documents\\datein\\my music):",
    "<b>Tournament playlists</b> — learned for popularity: .m3u files and/or tournament folders with copied music (e.g. H:\\DM Latein 2026):":
        "<b>Listas de torneo</b> — se aprenden para la popularidad: archivos .m3u y/o carpetas de torneo con música copiada (p. ej. H:\\DM Latein 2026):",
    "<b>What do you want to use this app for?</b>":
        "<b>¿Para qué quieres usar esta app?</b>",
    "<b>Whole music repository</b> — used by global search (e.g. F:\\my music):":
        "<b>Todo el repositorio de música</b> — lo usa la búsqueda global (p. ej. F:\\my music):",
    "<b>▶ Player position</b> — where the master player stands in ▶ Playing mode:":
        "<b>▶ Posición del reproductor</b> — dónde está el reproductor principal en el modo ▶ Reproducción:",
    "<b>🌐 Language</b> — menus, buttons and dialogs:":
        "<b>🌐 Idioma</b> — menús, botones y diálogos:",
    "🇬🇧  English — the language the app is written in (default)":
        "🇬🇧  English — el idioma en el que está escrita la app (predeterminado)",
    "Every label exactly as the app ships it.":
        "Cada rótulo exactamente como lo trae la app.",
    "Menus, buttons and dialogs are translated. Track names, dance names and anything read from your files stay as they are.":
        "Los menús, botones y diálogos se traducen. Los nombres de los temas, de los bailes y todo lo que se lee de tus archivos se queda como está.",
    "<b>🖥 Presenter screen</b> — the colours it wears:":
        "<b>🖥 Presentación</b> — los colores que lleva:",
    "🖼 From a picture": "🖼 A partir de una imagen",
    "🖼 Choose picture…": "🖼 Elegir imagen…",
    "A picture behind the presenter screen: a flyer, a screenshot or a\n"
    "photo (JPEG, PNG, JFIF). It fills the screen under a veil, and the\n"
    "text takes colours that read on it. A copy is kept with the app.":
        "Una imagen detrás de la pantalla del presentador: un folleto, una captura o una\n"
        "foto (JPEG, PNG, JFIF). Llena la pantalla bajo un velo, y el\n"
        "texto toma colores que se leen bien sobre ella. La app guarda una copia.",
    "No picture chosen": "Ninguna imagen elegida",
    "Picture for the presenter screen": "Imagen para la pantalla del presentador",
    "🤖 Colours and font by AI":
        "🤖 Colores y fuente por IA",
    "Shows the picture to the AI of ⚙ Settings → 🤖 AI (the chosen CLI\nand the host, in the order set there) and takes its colours and font\nfor the presenter screen. The model must be able to see pictures.\nThe veil stays, so the text reads.":
        "Muestra la imagen a la IA de ⚙ Ajustes → 🤖 IA (la CLI elegida\ny el proveedor, en el orden fijado allí) y toma sus colores y su fuente\npara la pantalla del presentador. El modelo debe poder ver imágenes.\nEl velo se mantiene, así el texto se lee bien.",
    "🤖 Asking…":
        "🤖 Preguntando…",
    "Colours and font by AI":
        "Colores y fuente por IA",
    "The picture could not be copied:\n%s":
        "No se pudo copiar la imagen:\n%s",
    "The picture cannot be read.":
        "No se puede leer la imagen.",
    "The AI sent no colours:":
        "La IA no envió colores:",
    "The AI did not answer:":
        "La IA no respondió:",
    "🤖 Landscape without text by AI":
        "🤖 Paisaje sin texto por IA",
    "Makes the picture a wide background for the beamer, without its\ntext (date, prices), in the order of ⚙ Settings → 🤖 AI: the chosen\nCLI edits a copy with a script, an image model on OpenRouter paints\nit anew for a few cents. The result becomes the picture; every try\nturns out differently.":
        "Convierte la imagen en un fondo ancho para el proyector, sin su\ntexto (fecha, precios), en el orden de ⚙ Ajustes → 🤖 IA: la CLI\nelegida edita una copia con un script, un modelo de imagen de OpenRouter\nla pinta de nuevo por unos céntimos. El resultado pasa a ser la imagen;\ncada intento sale distinto.",
    "🤖 Painting…":
        "🤖 Pintando…",
    "Landscape without text by AI":
        "Paisaje sin texto por IA",
    "＋  Save as new theme…":
        "＋  Guardar como tema nuevo…",
    "Keeps the theme picked above under a name of your own: with a\npicture, the picture and its colours and font too. Its colours\ncan be changed by hand before saving.":
        "Guarda el tema elegido arriba con un nombre propio: con una\nimagen, también la imagen con sus colores y su fuente. Los colores\nse pueden cambiar a mano antes de guardar.",
    "✎  Edit colours…":
        "✎  Editar colores…",
    "Change the colours and the font of a theme of your own by hand.":
        "Cambia a mano los colores y la fuente de un tema propio.",
    "Only a theme of your own can be edited. Pick one in the list,\nor first keep this one with ＋ Save as new theme…":
        "Solo se puede editar un tema propio. Elige uno de la lista\no guarda antes este con ＋ Guardar como tema nuevo…",
    "Delete presenter theme":
        "Eliminar tema de presentación",
    "Delete the presenter theme “%s”? This cannot be undone.":
        "¿Eliminar el tema de presentación «%s»? No se puede deshacer.",
    "Presenter theme not saved":
        "Tema de presentación no guardado",
    "The presenter themes file could not be written. The log names the reason.":
        "No se pudo escribir el archivo de temas de presentación. El registro indica el motivo.",
    "🖥  Presenter theme":
        "🖥  Tema de presentación",
    "Ground":
        "Fondo",
    "Dance now":
        "Baile actual",
    "Titles":
        "Títulos",
    "Time left":
        "Tiempo restante",
    "Last seconds":
        "Últimos segundos",
    "Bar track":
        "Barra, por venir",
    "Bar fill":
        "Barra, reproducida",
    "The dance":
        "El baile",
    "Font of the dance:":
        "Fuente del baile:",
    "✓ Every line reads clearly against its ground.":
        "✓ Cada línea se lee bien sobre su fondo.",
    "Saved themes are kept on this computer. An open presenter screen takes the change when ⚙ Settings is saved.":
        "Los temas guardados se quedan en este ordenador. Una pantalla de presentación abierta toma el cambio al guardar ⚙ Ajustes.",
    "The whole screen.":
        "Toda la pantalla.",
    "The running dance, and the queue rows behind the next.":
        "El baile en curso y las filas de la cola detrás del siguiente.",
    "Song titles, headers and the elapsed time.":
        "Títulos de canciones, encabezados y el tiempo transcurrido.",
    "The dance that comes next: the accent.":
        "El baile que viene después: el color de acento.",
    "The remaining time.":
        "El tiempo que queda.",
    "The time left blinks in this over the last seconds.":
        "En este color parpadea el tiempo restante en los últimos segundos.",
    "The title the evening has already spent.":
        "El título que la velada ya ha dejado atrás.",
    "The lines between the queue rows, and the foot hint.":
        "Las líneas entre las filas de la cola y la nota del pie.",
    "The part of the progress bar still to come.":
        "La parte de la barra de progreso que aún falta.",
    "The part of the progress bar already played.":
        "La parte de la barra de progreso ya reproducida.",
    "How the presenter screen looks in this theme.":
        "Así se ve la pantalla de presentación con este tema.",
    'Command:':
        'Comando:',
    'Run with:':
        'Ejecutar con:',
    'e.g. ollama run llama3':
        'p. ej. ollama run llama3',
    "Claude login":
        'Inicio de sesión de Claude',
    "Fills in the line for another Claude Code login on this PC (a\n~/.claude-… folder): claude then answers with that login's account.":
        'Rellena la línea para otro inicio de sesión de Claude Code en este PC (una\ncarpeta ~/.claude-…): claude responde entonces con la cuenta de ese inicio de sesión.',
    'own command':
        'comando propio',
    'Program directly':
        'Programa directamente',
    'A program of your own that answers: the question goes in on its\ninput (stdin), the answer is what it prints. It runs with your\nrights. Kept on this PC only, never in a venue pack.':
        'Un programa propio que responde: la pregunta entra por su\nentrada (stdin) y la respuesta es lo que imprime. Se ejecuta con tus\npermisos. Solo se guarda en este PC, nunca en un paquete de sede.',
    "How the line is started: as a program, or read by a shell. A\nPowerShell script that reads $input gets umlauts in the console's\ncode page; a program it starts gets them unchanged.":
        'Cómo se inicia la línea: como programa o leída por un shell. Un\nscript de PowerShell que lee $input recibe las diéresis en la página\nde códigos de la consola; un programa que inicie las recibe intactas.',
    "Add a presenter theme someone exported.":
        "Añadir un tema de presentación que alguien exportó.",
    "Save the selected theme of your own as a file, its picture\ninside, to give it to another PC or person.":
        "Guarda el tema propio elegido como archivo, con la imagen\ndentro, para pasarlo a otro PC o a otra persona.",
    "Import a presenter theme":
        "Importar un tema de presentación",
    "Presenter themes (*.json)":
        "Temas de presentación (*.json)",
    "Presenter theme not imported":
        "Tema de presentación no importado",
    "This file holds no presenter theme the app can use:\n%s":
        "Este archivo no contiene ningún tema de presentación que la app pueda usar:\n%s",
    "Export the presenter theme":
        "Exportar el tema de presentación",
    "Presenter theme not exported":
        "Tema de presentación no exportado",
    "<b>🎚 Accent colour</b> — the blue the buttons, sliders and the ▶ player panel are built around:":
        "<b>🎚 Color de acento</b> — el azul en torno al que se construyen los botones, los deslizadores y el panel ▶ del reproductor:",
    "<b>🎚 TSO pitch target</b> — which takt the 🎚 button pitches a heat to. <i>Middle of the round</i> puts the round on one takt: the takt most of its titles are on where a step of one gets the rest there cheaply (T30+T31+T31 Cha-Chas → 31), the middle of its takte where it does not (T24+T25+T25 Rumbas → 24.5, T50+T52+T52 Quicksteps → 51). Nothing moves more than a takt. A fixed takt puts every title of that dance on the same tempo instead — worth setting on the slow dances, where one takt out of 24 is twice the pitch shift one takt out of 50 is.":
        "<b>🎚 Objetivo de tono TSO</b> — a qué compás lleva el botón 🎚 un grupo. <i>Media de la ronda</i> pone la ronda en un solo compás: el compás en el que están la mayoría de sus títulos, si un paso de uno lleva al resto allí con poco coste (Cha-Chas T30+T31+T31 → 31), y el punto medio de sus compases si no (Rumbas T24+T25+T25 → 24,5, Quicksteps T50+T52+T52 → 51). Nada se mueve más de un compás. Un compás fijo pone en cambio cada título de ese baile en el mismo tempo — vale la pena en los bailes lentos, donde un compás de 24 es el doble de cambio de tono que un compás de 50.",
    "<b>🎛 Playsets</b> — the set buttons on the ▶ Playing panel put the controls on these values in one press:":
        "<b>🎛 Sets de reproducción</b> — los botones de set del panel ▶ Reproducción ponen los controles en estos valores con una sola pulsación:",
    "<b>🎨 Theme</b> — the classic light or dark, or one of the looks:":
        "<b>🎨 Tema</b> — el clásico claro u oscuro, o uno de los aspectos:",
    "<b>🎵 Check music</b> — thresholds used by the tournament checks (open decks and dragged-in files):":
        "<b>🎵 Comprobar música</b> — umbrales de las comprobaciones de torneo (decks abiertos y archivos arrastrados):",
    "<b>🔊 Audio backend</b> — the engine every title is played through:":
        "<b>🔊 Motor de audio</b> — el motor con el que se reproduce cada título:",
    "Build everything on this tab in one go for a chosen library, in turn:\n"
    "🎚 librosa → 📊 loudness → 🔇 silences → 🐂 PD highlights → 🧠 MERT →\n"
    "🎼 Chroma. Reuses anything already cached and can be cancelled\n"
    "between/within steps. Read-only; your audio files are never modified.\n"
    "Skips models that aren't installed — and 🎙 Demucs vocals, which are far\n"
    "slower than the rest and stay a deliberate choice.":
        "Crear todo lo de esta pestaña de una vez para una biblioteca elegida, por turnos:\n"
        "🎚 librosa → 📊 sonoridad → 🔇 silencios → 🐂 clímax de PD → 🧠 MERT →\n"
        "🎼 Chroma. Reutiliza todo lo que ya está en caché y se puede cancelar\n"
        "entre pasos o durante ellos. Solo lectura; tus archivos de audio nunca se modifican.\n"
        "Omite los modelos no instalados — y las voces 🎙 Demucs, que son mucho\n"
        "más lentas que el resto y quedan como decisión aparte.",
    "Chroma vectors match melody/harmony instead of sound, so the\n"
    "Similar-Tracks window can find remixes & covers of the same tune.\n"
    "librosa-only; reuses anything already cached.":
        "Los vectores chroma comparan melodía/armonía en lugar de sonido, para que\n"
        "la ventana de temas similares encuentre remixes y versiones de la misma canción.\n"
        "Solo con librosa; reutiliza todo lo que ya está en caché.",
    "Close this and filter the library pane to the selected\n"
    "row's dance + class, showing only tracks you have never played.":
        "Cerrar esto y filtrar el panel de la biblioteca por el baile + clase\n"
        "de la fila seleccionada, mostrando solo temas que nunca has puesto.",
    "Compute the selected similarity index over the library (global repo\n"
    "when global search is on, else the favorites library). Reuses anything\n"
    "already cached; only missing vectors are added.":
        "Calcular el índice de similitud elegido sobre la biblioteca (el repositorio global\n"
        "si la búsqueda global está activada, si no la biblioteca de favoritos). Reutiliza todo\n"
        "lo que ya está en caché; solo se añaden los vectores que faltan.",
    "Detect the highlights of every Paso Doble in the music library\n"
    "and store them in the local database, so the highlight stop is\n"
    "armed instantly on playback (already-analyzed tracks are skipped).":
        "Detectar los clímax de cada Paso Doble de la biblioteca de música\n"
        "y guardarlos en la base de datos local, para que la parada en el clímax\n"
        "esté lista al instante al reproducir (los temas ya analizados se omiten).",
    "Find the silent stretches of every track of the music library\n"
    "(via ffmpeg; already-probed tracks are skipped, results are\n"
    "cached). Playback probes each new title itself — doing it up\n"
    "front keeps that decode off the disk during a tournament.":
        "Encontrar los tramos silenciosos de cada tema de la biblioteca de música\n"
        "(con ffmpeg; los temas ya sondeados se omiten, los resultados se\n"
        "guardan en caché). La reproducción sondea cada título nuevo por sí misma — hacerlo\n"
        "antes evita esa decodificación en el disco durante un torneo.",
    "Global search needs the repo's audio analyzed once (⚗ Analysis tab). Analysis only <i>reads</i> your files — it never modifies them. Results are cached, so repeat searches are fast.":
        "La búsqueda global necesita analizar el audio del repositorio una vez (pestaña ⚗ Análisis). El análisis solo <i>lee</i> tus archivos — nunca los modifica. Los resultados se guardan en caché, así que las búsquedas repetidas son rápidas.",
    "Shorter by %s s": "%s s más corto",
    "Longer by %s s — past %s the title plays to its end":
        "%s s más largo — a partir de %s el título suena hasta el final",
    "Tempo %s %s — hold to glide":
        "Tempo %s %s — mantén pulsado para deslizar",
    "slower": "más lento",
    "faster": "más rápido",
    "How long the volume takes to ramp down to 0 when\n"
    "the play length cuts a title — half-second steps":
        "Cuánto tarda el volumen en bajar a 0 cuando\n"
        "la duración de reproducción corta un título — en pasos de medio segundo",
    "Invalid rounds": "Rondas no válidas",
    "Library gap dashboard: per dance × class — pool size, tournament-\n"
    "tempo compliance, proven/fresh split and staleness. Thin pools\n"
    "are marked red.":
        "Panel de huecos de la biblioteca: por baile × clase — tamaño del fondo, cumplimiento\n"
        "del tempo de torneo, reparto probados/nuevos y antigüedad. Los fondos escasos\n"
        "se marcan en rojo.",
    "Measure each track's vocal share by actually separating the vocals\n"
    "from the music (Demucs source separation) — far more reliable than\n"
    "the tag/filename heuristics for the Vocal/Instrumental filter.\n"
    "~7 s per track, cached; already-measured tracks are skipped.":
        "Medir la proporción de voz de cada tema separando de verdad las voces\n"
        "de la música (separación de fuentes Demucs) — mucho más fiable que\n"
        "las heurísticas de etiquetas/nombre de archivo para el filtro Voz/Instrumental.\n"
        "~7 s por tema, en caché; los temas ya medidos se omiten.",
    "Measure the EBU R128 loudness of every track of the music\n"
    "library (via ffmpeg; already-measured tracks are skipped,\n"
    "results are cached). Enables 🔊 Equalize volume in Playing mode.":
        "Medir la sonoridad EBU R128 de cada tema de la biblioteca\n"
        "de música (con ffmpeg; los temas ya medidos se omiten,\n"
        "los resultados se guardan en caché). Activa 🔊 Igualar volumen en el modo Reproducción.",
    "One row per competition, each in its own 📅 day deck. No title plays twice that day (Paso Doble may).":
        "Una fila por competición, cada una en su propio 📅 deck del día. Ningún título suena dos veces ese día (el Paso Doble sí).",
    "More than 8 competitions share decks, with labeled round headers.":
        "Con más de 8 competiciones se comparten decks, con cabeceras de ronda rotuladas.",
    "↶ Undo remove":
        "↶ Restaurar",
    "Bring back the competition removed last":
        "Recupera la última competición quitada",
    "Only change this if the sound gives you trouble: a title that\n"
    "won't play, or the short gap a pitch change costs — the two\n"
    "engines handle that differently. Takes effect on the next start.":
        "Cámbialo solo si el sonido da problemas: un título que\n"
        "no suena, o el pequeño corte que cuesta un cambio de tono — los dos\n"
        "motores lo manejan de forma distinta. Se aplica en el próximo inicio.",
    "Only the accent's own family of tints follows this colour.\n"
    "A red warning, a green proven mark and the popularity amber mean\n"
    "something, so they keep their hue.":
        "Solo la propia familia de tonos del acento sigue este color.\n"
        "Una advertencia roja, una marca verde de probado y el ámbar de popularidad\n"
        "significan algo, así que conservan su tono.",
    "Planner only hides the tournament floor's playing panel;\n"
    "Player only hides everything that generates or checks a playlist.\n"
    "Nothing is removed — switching back brings it all straight back.":
        "Solo planificador oculta solo el panel de reproducción de la pista del torneo;\n"
        "Solo reproductor oculta solo lo que genera o comprueba una lista.\n"
        "No se quita nada — al volver atrás todo reaparece al instante.",
    "Playlists still build and play without it. These need it and stay unavailable:<ul><li>analysing the library — tempo, similar tracks</li><li>🔊 loudness levelling (EBU R128)</li><li>🔇 silence detection at the start and end of a track</li></ul>":
        "Las listas se pueden crear y reproducir sin él. Esto lo necesita y queda no disponible:<ul><li>analizar la biblioteca — tempo, temas similares</li><li>🔊 nivelación de sonoridad (EBU R128)</li><li>🔇 detección de silencio al principio y al final de un tema</li></ul>",
    "Re-read every M3U and tournament music folder in the tournament\n"
    "playlist folder and rebuild the popularity / co-occurrence index from\n"
    "it — WITHOUT rescanning files or audio. Use after exporting a played\n"
    "tournament so it counts right away.":
        "Volver a leer cada M3U y cada carpeta de música de torneo en la carpeta de\n"
        "listas de torneo y reconstruir con ellos el índice de popularidad / coaparición\n"
        "— SIN volver a explorar archivos ni audio. Úsalo tras exportar un torneo\n"
        "ya celebrado para que cuente de inmediato.",
    "Remove cached rows for music files that no longer exist (features,\n"
    "embeddings, loudness, …) and compact the database file (VACUUM).\n"
    "Slow on a big library; refuses to run when the music drive looks\n"
    "unmounted so cached analysis can't be wiped by accident.":
        "Quitar las filas en caché de archivos de música que ya no existen (características,\n"
        "embeddings, sonoridad, …) y compactar el archivo de la base de datos (VACUUM).\n"
        "Lento en una biblioteca grande; se niega a ejecutarse si la unidad de música parece\n"
        "desmontada, para que el análisis guardado no se borre por accidente.",
    "Run librosa on the favorites library's MP3 files not yet cached.\n"
    "Required for timbral similarity scoring; when everything is cached\n"
    "a click offers a full re-analysis (e.g. after a tempo-method change).":
        "Ejecutar librosa sobre los MP3 de la biblioteca de favoritos aún sin caché.\n"
        "Necesario para puntuar la similitud de timbre; cuando todo está en caché\n"
        "un clic ofrece un nuevo análisis completo (p. ej. tras cambiar el método de tempo).",
    "Scan the whole repository and analyze any files not yet cached, using the\n"
    "fast librosa timbre+rhythm features (the default similarity method).\n"
    "Read-only; runs in the background and can be left to finish.":
        "Explorar todo el repositorio y analizar los archivos aún sin caché, con las\n"
        "rápidas características de timbre+ritmo de librosa (el método de similitud predeterminado).\n"
        "Solo lectura; se ejecuta en segundo plano y puede dejarse terminar.",
    "Takes effect after restarting the app. If the sound stays away afterwards, switch back here — the setting is only read at start, so nothing else in the app depends on it.":
        "Se aplica tras reiniciar la app. Si después sigue sin haber sonido, vuelve a cambiarlo aquí — el ajuste solo se lee al iniciar, así que nada más en la app depende de él.",
    "🐂 Each set carries its own Paso Doble values. Under 🏆 the highlight stop is <i>off</i> by default: the detection is not good enough yet to cut a competition Paso Doble on, and a heat stopped in the wrong bar is danced twice. Under 🎉 it stops after the 2nd highlight and waits 1 s, under 🏃 2 s, so the couples can take their position.":
        "Cada set tiene sus propios valores 🐂 de Paso Doble. En 🏆 la parada en el clímax está <i>desactivada</i> por defecto: la detección aún no es lo bastante buena para cortar un Paso Doble de competición, y una ronda parada en el compás equivocado se baila dos veces. En 🎉 para tras el 2.º clímax y espera 1 s, en 🏃 2 s, para que las parejas tomen su posición.",
    "Shut the music off at the chosen highlight instead of\nthe play length. On by default: at a party the\nPaso Doble ends on its 2nd highlight.":
        "Apagar la música en el clímax elegido en lugar de en la\nduración. Activado por defecto: en una fiesta el\nPaso Doble termina en su 2.º clímax.",
    "Hold a Paso Doble back this long before the music\nstarts, so the couples can take their position.":
        "Retener un Paso Doble este tiempo antes de que empiece\nla música, para que las parejas tomen su posición.",
    "🐂  Paso Doble: stop after highlight":
        "🐂  Paso Doble: parar tras el clímax",
    "Shut the music off at the chosen highlight instead of\nthe play length. Off by default: a highlight detected\nin the wrong bar cuts the heat short.":
        "Apagar la música en el clímax elegido en lugar de en la\nduración. Desactivado por defecto: un clímax detectado\nen el compás equivocado corta la ronda antes de tiempo.",
    "Hold a Paso Doble back this long before the music\nstarts. 0 s = at once: at a competition the couples\nstand before the music, the chairman's call is the wait.":
        "Retener un Paso Doble este tiempo antes de que empiece\nla música. 0 s = enseguida: en competición las parejas\nesperan antes de la música, la llamada del juez es la espera.",
    "Theme, accent and language are read when the app starts, so a change takes effect after a restart — you are asked once you save.":
        "El tema, el acento y el idioma se leen al iniciar la app, así que un cambio se aplica tras reiniciar — se te pregunta al guardar.",
    "Keep the German dance and round names on a screen in another language (Langsamer Walzer, Vorrunde, Standardrunde 1, Eintanzen …)":
        "Mantener los nombres alemanes de bailes y rondas en una pantalla en otro idioma (Langsamer Walzer, Vorrunde, Standardrunde 1, Eintanzen …)",
    "On: the presenter screen and the recorded announcements are German too, a 🤸 practice list is called Eintanzen, also in its saved file, and the tempo rules are named TSO (off: WDSF CR).\n"
    "Off: Slow Waltz, Round 1, Standard round 1, Practice … — the playlists and exports keep the German dance and round names either way.":
        "Activado: la pantalla de presentación y los anuncios grabados también son en alemán, una lista 🤸 de práctica se llama Eintanzen, también en su archivo guardado, y las reglas de tempo se llaman TSO (desactivado: WDSF CR).\n"
        "Desactivado: Slow Waltz, Round 1, Standard round 1, Práctica … — las listas y exportaciones conservan los nombres alemanes de bailes y rondas en cualquier caso.",
    "You can change this later under ⚙ Settings → ⚙ General.":
        "Puedes cambiarlo más tarde en ⚙ Ajustes → ⚙ General.",
    "lower": "bajo",
    "middle": "medio",
    "upper": "alto",
    "⚠️  <b>ffmpeg is not installed on this computer.</b>":
        "⚠️  <b>ffmpeg no está instalado en este ordenador.</b>",
    "🌐  Global search — match dropped files against the whole repository (default: favorites library only)":
        "🌐  Búsqueda global — comparar los archivos soltados con todo el repositorio (predeterminado: solo la biblioteca de favoritos)",
    "🎧  Preview player":
        "🎧  Reproductor de vista previa",
    "Floats a mini player (seek / skip / volume) over the deck when a ▶ button is clicked.":
        "Muestra un mini reproductor (avance / salto / volumen) sobre el deck al pulsar un botón ▶.",
    "🐘 Heavy — AI models, needs the FULL build (or the requirements-full.txt extras)":
        "🐘 Pesado — modelos de IA, necesita la versión COMPLETA (o los extras de requirements-full.txt)",
    "🔇  Release the sound card between titles":
        "🔇  Liberar la tarjeta de sonido entre títulos",
    "Takes away the hiss an onboard output puts on the PA while the app holds it open.":
        "Quita el siseo que una salida integrada mete en el equipo de sonido mientras la app la mantiene abierta.",
    "🔕  Mute system sounds while the evening runs":
        "🔕  Silenciar los sonidos del sistema durante la velada",
    "No error ding or notification chime over the speakers.":
        "Ningún aviso de error ni de notificación por los altavoces.",
    "⚠️ The settings could not be saved — is the settings folder writable and the disk not full?":
        "⚠️ No se pudieron guardar los ajustes: ¿se puede escribir en la carpeta de ajustes y el disco no está lleno?",
    "🔧 “%s” is damaged and plays from a repaired copy — replace the file at its source.":
        "🔧 «%s» está dañado y suena desde una copia reparada: sustituye el archivo en su origen.",
    "🐞  Send error reports — when the app hits an error, send its technical details to the developer":
        "🐞  Enviar informes de errores — cuando la app encuentra un error, envía sus detalles técnicos al desarrollador",
    "Goes to the developer's GlitchTip project (app.glitchtip.com),\n"
    "which also sees the IP address a report comes from.\n"
    "\n"
    "Sent: the error and where in the program it happened, the last\n"
    "log lines before it (they can name the title that was playing),\n"
    "the operating system and the app version.\n"
    "\n"
    "Not sent: your music, your playlists, your computer's name.\n"
    "Your user folder is cut out of every path.\n"
    "\n"
    "Off by default. Applies as soon as you save.":
        "Se envía al proyecto GlitchTip del desarrollador (app.glitchtip.com),\n"
        "que también ve la dirección IP de la que procede un informe.\n"
        "\n"
        "Se envía: el error y en qué parte del programa ocurrió, las últimas\n"
        "líneas del registro antes de él (pueden nombrar el título que sonaba),\n"
        "el sistema operativo y la versión de la app.\n"
        "\n"
        "No se envía: tu música, tus listas, el nombre de tu ordenador.\n"
        "Tu carpeta de usuario se recorta de cada ruta.\n"
        "\n"
        "Desactivado por defecto. Se aplica en cuanto guardas.",
    "Error reports": "Informes de errores",
    "Send error reports to the developer?":
        "¿Enviar informes de errores al desarrollador?",
    "When the app hits an error, it can send the technical details\n"
    "to the developer's GlitchTip project (app.glitchtip.com),\n"
    "so the error gets fixed. GlitchTip also sees the IP address\n"
    "a report comes from.\n"
    "\n"
    "Responsible: marcelkb, the developer. Questions about your data\n"
    "or deleting reports: github.com/dancesport-dj/DanceSportPlayer/issues\n"
    "\n"
    "Sent: the error and where in the program it happened, the last\n"
    "log lines before it (they can name the title that was playing),\n"
    "the operating system and the app version.\n"
    "\n"
    "Not sent: your music, your playlists, your computer's name.\n"
    "Your user folder is cut out of every path.\n"
    "\n"
    "You can change this at any time under ⚙ Settings → ⚙ General.":
        "Cuando la app encuentra un error, puede enviar los detalles técnicos\n"
        "al proyecto GlitchTip del desarrollador (app.glitchtip.com),\n"
        "para que el error se corrija. GlitchTip también ve la dirección IP\n"
        "de la que procede un informe.\n"
        "\n"
        "Responsable: marcelkb, el desarrollador. Preguntas sobre tus datos\n"
        "o borrado de informes: github.com/dancesport-dj/DanceSportPlayer/issues\n"
        "\n"
        "Se envía: el error y en qué parte del programa ocurrió, las últimas\n"
        "líneas del registro antes de él (pueden nombrar el título que sonaba),\n"
        "el sistema operativo y la versión de la app.\n"
        "\n"
        "No se envía: tu música, tus listas, el nombre de tu ordenador.\n"
        "Tu carpeta de usuario se recorta de cada ruta.\n"
        "\n"
        "Puedes cambiarlo en cualquier momento en ⚙ Ajustes → ⚙ General.",
    "Send reports": "Enviar informes",
    "Don't send": "No enviar",
    "Once per start, the app asks GitHub (api.github.com) for the latest\n"
    "release. The request carries nothing about you or your music; GitHub\n"
    "sees the IP address it comes from. A newer version is announced once,\n"
    "with a link to its download page. Nothing is downloaded or installed unless you ask.\n"
    "\n"
    "You can change this at any time under ⚙ Settings → ⚙ General.":
        "Una vez por inicio, la app pregunta a GitHub (api.github.com) por la\n"
        "última versión publicada. La petición no lleva nada sobre ti ni sobre tu\n"
        "música; GitHub ve la dirección IP de la que procede. Una versión más\n"
        "nueva se anuncia una sola vez, con un enlace a su página de descarga.\n"
        "No se descarga ni se instala nada sin que lo pidas.\n"
        "\n"
        "Puedes cambiarlo en cualquier momento en ⚙ Ajustes → ⚙ General.",
    "New versions": "Versiones nuevas",
    "Tell you when a new version is out?": "¿Avisarte cuando salga una versión nueva?",
    "Check for new versions": "Buscar versiones nuevas",
    "Don't check": "No buscar",
    "🔔  Check for new versions — once per start, ask GitHub whether a newer release is out":
        "🔔  Buscar versiones nuevas — una vez por inicio, preguntar a GitHub si hay una versión más reciente",
    "Asks api.github.com for the latest release. The request carries\n"
    "nothing about you or your music; GitHub sees the IP address it\n"
    "comes from. A newer version is announced once, with a link to\n"
    "its download page. Nothing is downloaded or installed unless you ask.\n"
    "\n"
    "Off by default. Applies from the next start.":
        "Pregunta a api.github.com por la última versión publicada. La petición\n"
        "no lleva nada sobre ti ni sobre tu música; GitHub ve la dirección IP de\n"
        "la que procede. Una versión más nueva se anuncia una sola vez, con un\n"
        "enlace a su página de descarga. No se descarga ni se instala nada sin que lo pidas.\n"
        "\n"
        "Desactivado por defecto. Se aplica a partir del próximo inicio.",
    "New version": "Versión nueva",
    "Version %s is out.": "Ya está disponible la versión %s.",
    "You are running %s. The download page lists what changed.":
        "Usas la %s. La página de descarga indica qué ha cambiado.",
    "🔔  Check for updates":
        "🔔  Buscar actualizaciones",
    "Only a release build with internet access can check.":
        "Solo una versión publicada con acceso a internet puede buscar.",
    "Asking GitHub…":
        "Consultando a GitHub…",
    "GitHub could not be reached. Try again later.":
        "No se pudo contactar con GitHub. Inténtalo más tarde.",
    "You have the latest version (%s).":
        "Tienes la versión más reciente (%s).",
    "Open download page": "Abrir página de descarga",
    "Download and install":
        "Descargar e instalar",
    "Downloading version %s …":
        "Descargando la versión %s…",
    "Preparing version %s for the install …":
        "Preparando la versión %s para la instalación…",
    "The update could not be downloaded:\n%s\n\nOpen the download page instead?":
        "No se pudo descargar la actualización:\n%s\n\n¿Abrir la página de descarga?",
    "Version %s is downloaded. The app closes, installs it and starts again.\n\nInstall now?":
        "La versión %s está descargada. La aplicación se cierra, la instala y se vuelve a abrir.\n\n¿Instalar ahora?",
    "Could not start the setup — please start the app again yourself.":
        "No se pudo iniciar el instalador; vuelve a abrir la aplicación tú mismo.",
    "Later": "Más tarde",
    "The music and the computer share the one sound card, so every\n"
    "sound the system makes goes out over the PA too.\n"
    "\n"
    "Muted all through Playing mode and whenever something plays,\n"
    "put back when you return to planning or close the app.\n"
    "Windows: the System Sounds slider of the volume mixer.\n"
    "macOS: the alert volume. Linux (GNOME): event sounds.":
        "La música y el ordenador comparten la misma tarjeta de sonido, así que\n"
        "cada sonido del sistema sale también por la megafonía.\n"
        "\n"
        "Silenciado durante todo el modo Reproducir y siempre que algo suena,\n"
        "restablecido al volver a planificar o al cerrar la app.\n"
        "Windows: el control Sonidos del sistema del mezclador de volumen.\n"
        "macOS: el volumen de alertas. Linux (GNOME): sonidos de eventos.",
    "🧭 Fix paths tries the Reference path first and then these folders,\n"
    "in order, cutting the foreign path down until what is left lands on a\n"
    "real file underneath one of them. A path is only ever rewritten to a\n"
    "file that is actually there.":
        "🧭 Reparar rutas prueba primero la ruta de referencia y luego estas carpetas,\n"
        "en orden, recortando la ruta ajena hasta que lo que queda cae en un\n"
        "archivo real debajo de una de ellas. Una ruta solo se reescribe hacia\n"
        "un archivo que existe de verdad.",
    "Drag <b>.m3u playlists</b> here (audio files work too) to check whether any of their tracks are duplicates of <b>each other</b> — across the dropped playlists, by audio content, else title.":
        "Arrastra aquí <b>listas .m3u</b> (también sirven archivos de audio) para comprobar si alguno de sus temas es un duplicado de <b>otro</b> — entre las listas soltadas, por contenido de audio, si no por título.",
    "Drop a <b>reference playlist</b> (.m3u) and the <b>tournament files</b> (.m3u playlists or audio) below. The reference is compared against the tournament tracks and every <b>hard duplicate</b> (byte-identical audio) is removed; the leftover <b>unused</b> tracks are exported to a new .m3u. <span style='color:#666'>Paso Doble is excluded from the comparison and always kept.</span>":
        "Suelta abajo una <b>lista de referencia</b> (.m3u) y los <b>archivos del torneo</b> (listas .m3u o audio). La referencia se compara con los temas del torneo y se quita cada <b>duplicado exacto</b> (audio idéntico byte a byte); los temas <b>sin usar</b> que quedan se exportan a un nuevo .m3u. <span style='color:#666'>El Paso Doble queda fuera de la comparación y siempre se conserva.</span>",
    "Duplicate songs across your open playlist(s), in playlist order.<br><span style='color:#666'>🟰 <b>Exact</b> = identical audio. ≈ <b>Similar</b> = same title, a different recording. Keep the ones you want; switch the others to <b>Replace</b> and pick a track for each, or to <b>Remove</b>.</span>":
        "Canciones duplicadas en tus listas abiertas, en el orden de la lista.<br><span style='color:#666'>🟰 <b>Exacto</b> = audio idéntico. ≈ <b>Similar</b> = mismo título, otra grabación. Conserva las que quieras; pon las demás en <b>Reemplazar</b> y elige un tema para cada una, o en <b>Quitar</b>.</span>",
    "Every copy of this song is already controlled by the within-playlist\n"
    "section above, so there is nothing left to resolve on this row.":
        "Cada copia de esta canción ya la controla la sección\n"
        "«dentro de la lista» de arriba, así que en esta fila no queda nada que resolver.",
    "Export unused tracks": "Exportar temas sin usar",
    "No hard duplicates of the tournament files were found in the reference — nothing to remove.":
        "No se encontraron duplicados exactos de los archivos del torneo en la referencia — nada que quitar.",
    "Nothing to change — no occurrence is set to Replace or Remove.":
        "Nada que cambiar — ninguna aparición está en Reemplazar o Quitar.",
    "Reference base": "Base de referencia",
    "Resolve duplicates": "Resolver duplicados",
    "Sort the exported tracks by dance?\n"
    "\n"
    "(%s)":
        "¿Ordenar los temas exportados por baile?\n"
        "\n"
        "(%s)",
    "The reference base must be a single .m3u playlist.":
        "La base de referencia debe ser una sola lista .m3u.",
    "This list holds some titles more than once.<br><span style='color:#666'>For each title, pick the file to keep — the others are removed. <b>Keep all</b> leaves that title alone.</span>":
        "Esta lista contiene algunos títulos más de una vez.<br><span style='color:#666'>Para cada título, elige el archivo que se queda — los demás se quitan. <b>Conservar todos</b> deja ese título como está.</span>",
    "Browse by library category — 🏆 Tournament hides the non-tournament\n"
    "folders (anthems, background, wrong-tempo, duplicates, seasonal);\n"
    "pick a category to look only at those (handy for parties).":
        "Explorar por categoría de la biblioteca — 🏆 Torneo oculta las carpetas\n"
        "ajenas al torneo (himnos, fondo, tempo erróneo, duplicados, de temporada);\n"
        "elige una categoría para ver solo esa (práctico para fiestas).",
    "Drag a track onto a deck or wishlist to use it.\n"
    "▶ to preview · right-click for more · a double-click opens it in\n"
    "the system's music player if ⚙ Settings say so.":
        "Arrastra un tema a un deck o a una lista de deseos para usarlo.\n"
        "▶ para escuchar · clic derecho para más · un doble clic lo abre en el\n"
        "reproductor de música del sistema si ⚙ Ajustes lo indica.",
    "Only tracks suited for one of the ticked starting classes\n(tick several; tracks without a class tag show only with all classes)":
        "Solo pistas adecuadas para una de las clases de inicio marcadas\n(se pueden marcar varias; las pistas sin clase solo con todas las clases)",
    "Only tracks whose file was created in the library that\n"
    "recently. Combine with ✦ Never played to see what you\n"
    "copied in but have never actually used.":
        "Solo temas cuyo archivo se creó en la biblioteca hace tan poco.\n"
        "Combínalo con ✦ Nunca sonado para ver lo que copiaste\n"
        "pero nunca llegaste a usar.",
    "Show only tracks not already used in any open playlist deck —\n"
    "handy for finding fresh music while building rounds.":
        "Mostrar solo temas que no se usan ya en ningún deck de lista abierto —\n"
        "práctico para encontrar música nueva al montar rondas.",
    "Substring of the title, the artist, or a comment marker\n"
    "(vocal_f, classic, eintanzen, …)":
        "Parte del título, del artista o de una marca de comentario\n"
        "(vocal_f, classic, eintanzen, …)",
    "proven": "probado",
    "rare": "raro",
    "Audio analysis unavailable": "Análisis de audio no disponible",
    "Audio cache not ready yet — try again shortly.":
        "La caché de audio aún no está lista — inténtalo de nuevo en un momento.",
    "Build ALL caches": "Construir TODAS las cachés",
    "Build all caches": "Construir todas las cachés",
    "Analyze loudness": "Analizar sonoridad",
    "Analyze vocals (Demucs)": "Analizar voces (Demucs)",
    "No Paso Doble tracks in the library.":
        "No hay temas de Paso Doble en la biblioteca.",
    "Probe silences": "Sondear silencios",
    "Re-analyze Audio": "Reanalizar audio",
    "Redo the 🐂 auto-detection for the whole library — for after the\n"
    "detector changed. Hand-set 🎯 marks are kept untouched.":
        "Repetir la detección automática 🐂 para toda la biblioteca — para cuando\n"
        "el detector haya cambiado. Las marcas 🎯 puestas a mano no se tocan.",
    "The music library is not loaded yet.":
        "La biblioteca de música aún no está cargada.",
    "ffmpeg was not found (neither on PATH nor the copy bundled\n"
    "with the project) — loudness cannot be measured.":
        "No se encontró ffmpeg (ni en el PATH ni la copia incluida\n"
        "con el proyecto) — no se puede medir la sonoridad.",
    "ffmpeg was not found (neither on PATH nor the copy bundled\n"
    "with the project) — silences cannot be probed.":
        "No se encontró ffmpeg (ni en el PATH ni la copia incluida\n"
        "con el proyecto) — no se pueden sondear los silencios.",
    "Clear playlists": "Vaciar listas",
    "Clear tournament day": "Vaciar el día de torneo",
    "Close tournament day": "Cerrar el día de torneo",
    "Competition name (empty = default):":
        "Nombre de la competición (vacío = predeterminado):",
    "Competition name:": "Nombre de la competición:",
    "Free order": "Orden libre",
    "None of these tracks says which dance it is, so there is no grid to build from them — the list stays a free running order.":
        "Ninguno de estos temas indica qué baile es, así que no hay cuadrícula que montar con ellos — la lista sigue siendo un orden libre.",
    "New tournament day": "Nuevo día de torneo",
    "Rename tournament day": "Renombrar el día de torneo",
    "Rename tab": "Renombrar pestaña",
    "Name (empty = default):": "Nombre (vacío = predeterminado):",
    "Shuffle — the whole list at random, or refresh the proven\nstart with titles from further down (asks how).":
        "Mezclar — toda la lista al azar, o refrescar el inicio\nprobado con títulos de más abajo (pregunta cómo).",
    "🔀  Shuffle the party list":
        "🔀  Mezclar la lista de fiesta",
    "🎲  Random — the whole list in a fresh order":
        "🎲  Al azar — toda la lista en un orden nuevo",
    "♻  Refresh — keep the proven start, bring in titles from below":
        "♻  Refrescar — mantener el inicio probado, traer títulos de abajo",
    "Refresh":
        "Refrescar",
    "Proven start: the first":
        "Inicio probado: los primeros",
    "titles, of them keep":
        "títulos, de ellos mantener",
    "Keep the order — a title makes room for one of the same dance\nin its place (otherwise the start is shuffled again)":
        "Mantener el orden — un título deja su sitio a uno del mismo baile\nen su lugar (si no, el inicio se mezcla de nuevo)",
    "→ %d of the first %d titles come from further down the list,\nthe never played first, then the longest unheard":
        "→ %d de los primeros %d títulos vienen de más abajo en la lista,\nprimero los nunca tocados, luego los que más tiempo llevan sin sonar",
    "♻ %s refreshed — %d of the first %d titles came from below, %d of them not played on the ticked evenings":
        "♻ %s refrescada — %d de los primeros %d títulos vinieron de abajo, %d de ellos no tocados en las noches marcadas",
    "Heard by these guests on (📜 play log)":
        "Ya escuchado por estos invitados el (📜 registro de reproducción)",
    "No evening in the play log yet — every title counts as fresh.":
        "Aún no hay ninguna noche en el registro — todos los títulos cuentan como nuevos.",
    "%d titles":
        "%d títulos",
    "Total play time of this playlist\n"
    "(↳ backup rows not counted — they only play as stand-ins)\n"
    "Click ▸ for the songs per dance":
        "Duración total de esta lista\n"
        "(las filas ↳ de reserva no cuentan — solo suenan como sustitutas)\n"
        "Haz clic en ▸ para ver las canciones por baile",
    "Every similar track is already in an open playlist.":
        "Todos los temas similares ya están en una lista abierta.",
    "No similar tracks found — the song may not be audio-analyzed yet.":
        "No se encontraron temas similares — puede que la canción aún no tenga análisis de audio.",
    "Replace duplicate": "Reemplazar duplicado",
    "Audio index": "Índice de audio",
    "Audio index ready": "Índice de audio listo",
    "Build audio index": "Construir índice de audio",
    "Embedding index error": "Error del índice de embeddings",
    "Favorites library isn't loaded yet.":
        "La biblioteca de favoritos aún no está cargada.",
    "The whole-repository library isn't loaded yet. Drop a file (or build the librosa index over the repository) once to load it, then retry.":
        "La biblioteca de todo el repositorio aún no está cargada. Suelta un archivo (o construye el índice librosa sobre el repositorio) una vez para cargarla y vuelve a intentarlo.",
    "Titles saved with their own path": "Títulos guardados con su propia ruta",
    "Save Error": "Error al guardar",
    "Save as M3U": "Guardar como M3U",
    "This deck is empty.": "Este deck está vacío.",
    "Fold this playlist to a tab —\n"
    "the other open playlists get its space.":
        "Plegar esta lista en una pestaña —\n"
        "las otras listas abiertas ocupan su espacio.",
    "AI playlist": "Lista con IA",
    "AI playlist failed": "La lista con IA falló",
    "All picks are TSO-conform (T24 Rumba / T58-59 Paso allowed, like the normal playlist).":
        "Todas las elecciones cumplen el TSO (se permiten Rumba T24 / Paso T58-59, como en la lista normal).",
    "Cap the party-list length — handy when drawing from the whole library.\n"
    "The round it lands in is played out, so the list can run a title or two over.\n"
    "0 = No limit (use every eligible track).":
        "Limitar la longitud de la lista de fiesta — práctico al tomar de toda la biblioteca.\n"
        "La ronda en la que cae se toca entera, así que la lista puede pasarse uno o dos títulos.\n"
        "0 = Sin límite (usar todos los temas aptos).",
    "Choose an .m3u file first.": "Elige primero un archivo .m3u.",
    "Day plan": "Plan del día",
    "Draw from your library, exactly like the left panel's Favorites mode.":
        "Tomar de tu biblioteca, exactamente como el modo Favoritos del panel izquierdo.",
    "Draw only from the tracks currently parked in your open ⭐ wishlists.":
        "Tomar solo de los temas que ahora están en tus ⭐ listas de deseos abiertas.",
    "Practice Error": "Error de práctica",
    "Enter a valid round pattern (e.g. 6-3-2-1).":
        "Introduce un esquema de rondas válido (p. ej. 6-3-2-1).",
    "Generate Error": "Error al generar",
    "History Error": "Error del historial",
    "Library gaps": "Huecos de la biblioteca",
    "No Competition": "Sin competición",
    "No Dances": "Sin bailes",
    "No Matches": "Sin coincidencias",
    "No Rounds": "Sin rondas",
    "No Theme": "Sin temática",
    "No candidate tracks for those settings — check the dances, the\n"
    "start class and that the library actually holds those tempos.":
        "No hay temas candidatos para estos ajustes — revisa los bailes, la\n"
        "clase de inicio y que la biblioteca tenga de verdad esos tempos.",
    "No matching tracks for the chosen options — check the class, the source and that the library / .m3u actually has those dances.":
        "No hay temas que encajen con las opciones elegidas — revisa la clase, la fuente y que la biblioteca / el .m3u tenga de verdad esos bailes.",
    "No resolvable tracks in %s.":
        "Ningún tema de %s se pudo resolver.",
    "Error loading library:\n%s":
        "Error al cargar la biblioteca:\n%s",
    "🧭  1 track in %s named a folder this machine does not have. It was found under the search folders and the deck points at that file now.":
        "🧭  1 tema de %s estaba en una carpeta que no existe en este equipo. Se encontró en las carpetas de búsqueda y la lista apunta ahora a ese archivo.",
    "🧭  %d tracks in %s named a folder this machine does not have. They were found under the search folders and the deck points at those files now.":
        "🧭  %d temas de %s estaban en una carpeta que no existe en este equipo. Se encontraron en las carpetas de búsqueda y la lista apunta ahora a esos archivos.",
    "⚠  1 track could not be found at all — that slot stays in the deck but has no file.\nAdd the folder your music is in under Settings → search folders, then import again.":
        "⚠  1 tema no se encontró en ninguna parte: su hueco sigue en la lista, pero sin archivo.\nAñade la carpeta de tu música en Ajustes → carpetas de búsqueda e importa de nuevo.",
    "⚠  %d tracks could not be found at all — those slots stay in the deck but have no file.\nAdd the folder your music is in under Settings → search folders, then import again.":
        "⚠  %d temas no se encontraron en ninguna parte: sus huecos siguen en la lista, pero sin archivo.\nAñade la carpeta de tu música en Ajustes → carpetas de búsqueda e importa de nuevo.",
    "No resolvable tracks in that .m3u file.":
        "Ningún tema de ese archivo .m3u se pudo resolver.",
    "Paste a schedule and click 'Parse schedule', then pick a competition.":
        "Pega un horario, haz clic en «Analizar horario» y luego elige una competición.",
    "Pick at least Standard or Latin dances.":
        "Elige al menos bailes Standard o Latin.",
    "Please select a theme.": "Elige una temática.",
    "Please select at least one dance.": "Elige al menos un baile.",
    "Replace day plan": "Reemplazar el plan del día",
    "Share of slots that lean FRESH (least-played) instead of proven favourites.\n"
    "Higher = more never/barely-played tracks — at 100 % the list is\n"
    "built from the least-played tracks upward (not just the few with zero plays).":
        "Proporción de huecos que se inclinan a lo NUEVO (lo menos tocado) en vez de a favoritos probados.\n"
        "Más alto = más temas nunca o apenas tocados — al 100 % la lista se\n"
        "monta desde los temas menos tocados hacia arriba (no solo los pocos sin ninguna reproducción).",
    "The Tournament-day tab still holds an earlier day plan.\n"
    "\n"
    "Replace it with the new one?":
        "La pestaña Día de torneo aún contiene un plan del día anterior.\n"
        "\n"
        "¿Reemplazarlo por el nuevo?",
    "The library is still loading — try again in a moment.":
        "La biblioteca aún se está cargando — inténtalo de nuevo en un momento.",
    "The model answered, but none of its picks matched the\n"
    "catalog. Try again — or lower the round count.":
        "El modelo respondió, pero ninguna de sus elecciones coincidió con el\n"
        "catálogo. Inténtalo de nuevo — o baja el número de rondas.",
    "The model answered, but none of its picks matched the catalog.":
        "El modelo respondió, pero ninguna de sus elecciones coincidió con el catálogo.",
    "The selected competition has no valid heat counts.":
        "La competición elegida no tiene números de grupos válidos.",
    "The wish list is empty — write the titles you want, one\n"
    "per line or a column per dance.":
        "La lista de deseos está vacía — escribe los títulos que quieras, uno\n"
        "por línea o una columna por baile.",
    "Theme Error": "Error de temática",
    "Upper limit. The list stops here or when the TSO-conform pool runs dry — whichever comes first.":
        "Límite superior. La lista se detiene aquí o cuando se agota el conjunto conforme al TSO — lo que ocurra primero.",
    "Your open wishlists are empty — park some tracks there first.":
        "Tus listas de deseos abiertas están vacías — deja primero algunos temas allí.",
    "🆕 This competition has no saved work yet — press ⚡ Generate from History to seed it":
        "🆕 Esta competición aún no tiene trabajo guardado — pulsa ⚡ Generar desde el historial para iniciarla",
    "🏆  Practice for a tournament class (round-robin through the class's dances)":
        "🏆  Práctica para una clase de torneo (los bailes de la clase por turnos)",
    "Analysis Error": "Error de análisis",
    "Build librosa index": "Construir índice librosa",
    "Clean up database": "Limpiar la base de datos",
    "Could not start a new instance — please start the app again yourself.":
        "No se pudo iniciar una nueva instancia — inicia la app tú mismo de nuevo.",
    "Finding similar tracks for a file needs librosa + ffmpeg.\n"
    "Install them, then retry.":
        "Buscar temas similares a un archivo necesita librosa + ffmpeg.\n"
        "Instálalos y vuelve a intentarlo.",
    "Global Index Error": "Error del índice global",
    "Global search": "Búsqueda global",
    "Library Load Error": "Error al cargar la biblioteca",
    "Re-learn playlists": "Reaprender listas",
    "Set a valid music repository folder first.":
        "Define primero una carpeta válida para el repositorio de música.",
    "Set a valid music repository folder in ⚙ Settings first.":
        "Define primero una carpeta válida para el repositorio de música en ⚙ Ajustes.",
    "Settings saved": "Ajustes guardados",
    "Similar Tracks": "Temas similares",
    "The favorites library path changed.\n"
    "Restart the app to load the new library.":
        "La ruta de la biblioteca de favoritos cambió.\n"
        "Reinicia la app para cargar la nueva biblioteca.",
    "Couldn't detect any danceable tracks in that playlist.":
        "No se pudo reconocer ningún tema bailable en esa lista.",
    "Import Error": "Error de importación",
    "Import M3U": "Importar M3U",
    "Not enough free playlists": "No hay suficientes listas libres",
    "Nothing imported": "Nada importado",
    "Remove from the playlist(s) — the slot stays empty (Ctrl+Z undoes)":
        "Quitar de la(s) lista(s) — el hueco queda vacío (Ctrl+Z lo deshace)",
    "Drop <b>.m3u playlists</b> here — only playlists carry track paths to fix.":
        "Suelta aquí <b>listas .m3u</b> — solo las listas llevan rutas de temas que corregir.",
    "Fix & overwrite": "Corregir y sobrescribir",
    "Fix paths": "Reparar rutas",
    "No track paths that can be re-rooted under the search folders.":
        "No hay rutas de temas que se puedan reubicar bajo las carpetas de búsqueda.",
    "Set a Reference path or a search folder in Settings before fixing dropped playlists.":
        "Define una ruta de referencia o una carpeta de búsqueda en Ajustes antes de corregir las listas soltadas.",
    "⚠  No <b>search folder</b> set — open Settings and name the base folder(s) the music lives in on this PC.":
        "⚠  No hay <b>carpeta de búsqueda</b> — abre Ajustes e indica la(s) carpeta(s) base donde está la música en este PC.",
    "Nothing to print — no songs found.":
        "Nada que imprimir — no se encontraron canciones.",
    "Print playlist": "Imprimir lista",
    "Add folder": "Añadir carpeta",
    "No alternative Practice track found.":
        "No se encontró otro tema de práctica.",
    "No alternative song found.": "No se encontró otra canción.",
    "Re-roll this song — best timbre match first  (Ctrl+R / Ctrl+N)":
        "Volver a sortear esta canción — primero la que mejor coincide en timbre  (Ctrl+R / Ctrl+N)",
    "Swap with a %s from the end of the list — a leftover that fits no round first; clicked again, one from the bottom 30%% as well  (Ctrl+R / Ctrl+N)":
        "Cambiar por un %s del final de la lista — primero un sobrante que no encaja en ninguna ronda; al volver a pulsar, también uno del 30%% final  (Ctrl+R / Ctrl+N)",
    "↺ click to swap it with a %s from the end of the list":
        "↺ clic para cambiarlo por un %s del final de la lista",
    "↺ click to re-roll a replacement": "↺ clic para sortear un sustituto",
    "🔁 Marked for potential replace  (Ctrl+M to toggle)":
        "🔁 Marcado para un posible cambio  (Ctrl+M lo alterna)",
    "⚠ File not found on disk:\n"
    "%s":
        "⚠ Archivo no encontrado en el disco:\n"
        "%s",
    "Is the drive unplugged, or was the file moved or renamed? It cannot play until it is back.":
        "¿Está desconectada la unidad, o se movió o renombró el archivo? No puede sonar hasta que vuelva.",
    "Regenerate": "Regenerar",
    "Regenerate Error": "Error al regenerar",
    "Track length (m:ss)\n"
    "orange = shorter than the configured play length, or 5 s or more\n"
    "of stillness at an edge that the player skips (the cell's own\n"
    "tooltip says which, and how long it really plays)":
        "Duración del tema (m:ss)\n"
        "naranja = más corto que la duración de reproducción configurada, o 5 s o más\n"
        "de silencio en un extremo que el reproductor salta (el tooltip de la\n"
        "propia celda dice cuál, y cuánto suena realmente)",
    "Playlist": "Lista",
    "Wishlist": "Lista de deseos",
    "Rating — click a star to set it, the last lit one again to clear it.\n"
    "Kept in the app's database; the MP3 itself is not changed.":
        "Valoración — haz clic en una estrella para ponerla, otra vez en la última encendida para quitarla.\n"
        "Se guarda en la base de datos de la app; el MP3 no se modifica.",
    "≈  timbral similarity to round anchor\n"
    "    (only shown after running Audio Analysis)\n"
    "[D,C,…]  class tags from MP3 COMM field":
        "≈  similitud de timbre con el ancla de la ronda\n"
        "    (solo visible tras ejecutar el análisis de audio)\n"
        "[D,C,…]  clases del campo COMM del MP3",
    "Audio cache/library not available for this search.":
        "Caché de audio / biblioteca no disponible para esta búsqueda.",
    "Embedding error": "Error de embeddings",
    "Gaussian/KL: per-song MFCC distribution (mean+covariance)\n"
    "compared by symmetric KL — the Mandel-Ellis model, like the old Java\n"
    "app. Cleanest sound-alike ranking; genuine matches read ≳ 80 %.\n"
    "Librosa: fast hand-crafted timbre+rhythm vector (cosine).\n"
    "MERT: a pretrained neural music embedding — often closer to\n"
    "perceived 'sounds-alike'. Needs:  pip install torch transformers\n"
    "Chroma cover/remix: matches MELODY/harmony, not timbre — finds\n"
    "remixes & covers of the same tune even with a different sound,\n"
    "key or tempo. librosa only; build its index once like the others.\n"
    "Combined (default): where a title ranks by Gaussian/KL, librosa and chroma,\n"
    "averaged — the ones all three rank high come first.\n"
    "Combined + MERT: the same, with MERT as a fourth view.":
        "Gaussiano/KL: distribución MFCC por canción (media+covarianza)\n"
        "comparada por KL simétrica — el modelo Mandel-Ellis, como la antigua\n"
        "app Java. La clasificación más limpia de parecidos; las coincidencias reales dan ≳ 80 %.\n"
        "Librosa: vector rápido de timbre+ritmo hecho a mano (coseno).\n"
        "MERT: un embedding musical neuronal preentrenado — a menudo más cercano\n"
        "al ‘suena parecido’ percibido. Necesita:  pip install torch transformers\n"
        "Chroma cover/remix: compara MELODÍA/armonía, no timbre — encuentra\n"
        "remixes y versiones de la misma canción aunque cambien sonido,\n"
        "tonalidad o tempo. Solo librosa; construye su índice una vez como los demás.\n"
        "Combinado (predeterminado): el puesto medio de un título en Gaussiano/KL,\n"
        "librosa y chroma — los que los tres sitúan arriba van primero.\n"
        "Combinado + MERT: lo mismo, con MERT como cuarta vista.",
    "Off: sound-alike tracks (audio timbre).\n"
    "On: tracks that keep appearing in the same old playlists as this one.":
        "Apagado: temas que suenan parecido (timbre del audio).\n"
        "Encendido: temas que aparecen una y otra vez en las mismas listas antiguas que este.",
    "Replace the duplicate with the selected track (Enter, or double-click a row)":
        "Reemplazar el duplicado por el tema seleccionado (Intro, o doble clic en una fila)",
    "Several copies of a song often exist under slightly different names\n"
    "(e.g. '… DJ Ice', 'jive(43) - Bim Bam', '16 Bim Bam'). When on, only the\n"
    "first copy of each song title is shown.":
        "A menudo hay varias copias de una canción con nombres algo distintos\n"
        "(p. ej. ‘… DJ Ice’, ‘jive(43) - Bim Bam’, ‘16 Bim Bam’). Si está activo,\n"
        "solo se muestra la primera copia de cada título.",
    "Show only tracks considered instrumental: an explicit 'instr' tag /\n"
    "'(Instr.)' filename marker, a Demucs-measured vocal share (🎙️ Analyze\n"
    "vocals), or the learned audio probability. Unknown tracks count as\n"
    "vocal, so they are hidden while this is on.":
        "Mostrar solo temas considerados instrumentales: una etiqueta ‘instr’ explícita /\n"
        "la marca ‘(Instr.)’ en el nombre del archivo, una proporción de voz medida con Demucs (🎙️ Analizar\n"
        "voces) o la probabilidad de audio aprendida. Los temas desconocidos cuentan como\n"
        "cantados, así que se ocultan mientras esto esté activo.",
    "Space: play / stop the selected track\n"
    "Ctrl + ← / → : seek 30 s back / forward":
        "Espacio: reproducir / detener el tema seleccionado\n"
        "Ctrl + ← / → : saltar 30 s atrás / adelante",
    "This track isn't in any of your old playlists yet — nothing to learn from. Switch the toggle off for sound-alike tracks.":
        "Este tema aún no está en ninguna de tus listas antiguas — no hay nada que aprender. Apaga el interruptor para ver temas que suenan parecido.",
    "🧹  Hide duplicate copies (same song, ignoring DJ / dance / BPM tags)":
        "🧹  Ocultar copias duplicadas (misma canción, sin tener en cuenta DJ / baile / BPM)",
    "Clear playlist": "Vaciar lista",
    "Clear wishlist": "Vaciar lista de deseos",
    "Find planned before": "Buscar planificaciones anteriores",
    "No similar tracks found (audio features may be missing).":
        "No se encontraron temas similares (puede que falten las características de audio).",
    "Select exactly two titles of the same dance to swap them.":
        "Selecciona exactamente dos títulos del mismo baile para intercambiarlos.",
    "Swap titles": "Intercambiar títulos",
    "Already planned": "Ya planificado",
    "Different dance": "Otro baile",
    "Move Error": "Error al mover",
    "Move track": "Mover tema",
    "Replace Error": "Error al reemplazar",
    "Different style": "Otra sección",
    "Load playlist": "Cargar lista",
    "Name (competition, day, tournament):":
        "Nombre (competición, día, torneo):",
    "New folder": "Nueva carpeta",
    "Remove": "Quitar",
    "Remove this song from its slot? The slot stays empty.":
        "¿Quitar esta canción de su hueco? El hueco queda vacío.",
    "Remove %d songs from their slots? The slots stay empty.":
        "¿Quitar %d canciones de sus huecos? Los huecos quedan vacíos.",
    "Remove this song from the running order?":
        "¿Quitar esta canción del orden de reproducción?",
    "Remove %d songs from the running order?":
        "¿Quitar %d canciones del orden de reproducción?",
    "Rename": "Renombrar",
    "Songs and total play time of the selected playlist\n"
    "(tracks this library doesn't know count, but add no time)":
        "Canciones y duración total de la lista seleccionada\n"
        "(los temas que esta biblioteca no conoce cuentan, pero no suman tiempo)",
    "The playlists filed in the selected folder, one slot each.\n"
    "Drag a slot onto a deck to load that round · double-click it to\n"
    "load it onto the focused deck · right-click to rename, remove or\n"
    "read its tracks.":
        "Las listas archivadas en la carpeta seleccionada, una por hueco.\n"
        "Arrastra un hueco a un deck para cargar esa ronda · doble clic para\n"
        "cargarla en el deck activo · clic derecho para renombrar, quitar o\n"
        "leer sus temas.",
    "The tracks of the selected playlist, in playing order.\n"
    "▶ or Space previews · drag them onto a deck or the player list ·\n"
    "a double-click opens or 🏷 edits them as ⚙ Settings say.":
        "Los temas de la lista seleccionada, en orden de reproducción.\n"
        "▶ o Espacio para escuchar · arrástralos a un deck o a la lista del reproductor ·\n"
        "un doble clic los abre o 🏷 edita según indiquen los ⚙ Ajustes.",
    "Your competitions, days and tournaments — folders are labels,\n"
    "the 🎵 entries point at .m3u files wherever they lie.\n"
    "\n"
    "Drop .m3u files or a whole folder in from Explorer · pick a folder\n"
    "to lay its playlists out as slots on the right · drag a slot onto\n"
    "a deck to load the round · double-click it to load it onto the\n"
    "focused deck.":
        "Tus competiciones, días y torneos — las carpetas son etiquetas,\n"
        "las entradas 🎵 apuntan a archivos .m3u estén donde estén.\n"
        "\n"
        "Suelta archivos .m3u o una carpeta entera desde el Explorador · elige una carpeta\n"
        "para mostrar sus listas como huecos a la derecha · arrastra un hueco a\n"
        "un deck para cargar la ronda · doble clic para cargarla en el\n"
        "deck activo.",
    "📂  (not in a folder)": "📂  (sin carpeta)",
    "Party play time, songs at full length with no pause.\n"
    "The count simulates the party generator with your library's\n"
    "track lengths per dance (3.5 min where none are known).":
        "Duración de la fiesta, canciones completas sin pausa.\n"
        "El cálculo simula el generador de fiestas con las duraciones de los\n"
        "temas de tu biblioteca por baile (3,5 min donde no se conoce ninguna).",
    "Per dance: songs to have ready — enough for 9 of 10 generated lists.":
        "Por baile: canciones que conviene tener listas — suficientes para 9 de cada 10 listas generadas.",
    "A key given to a pad follows it wherever it is moved and works\n"
    "from any page. Empty = that pad answers to its slot's key.":
        "Una tecla asignada a un pad lo sigue allá donde se mueva y funciona\n"
        "desde cualquier página. Vacía = ese pad responde a la tecla de su hueco.",
    "Export cartwall": "Exportar cartwall",
    "Import cartwall": "Importar cartwall",
    "Pads per page. Making the grid smaller never loses a pad —\n"
    "whatever no longer fits moves to the first free slot.":
        "Pads por página. Reducir la cuadrícula nunca pierde un pad —\n"
        "lo que ya no cabe pasa al primer hueco libre.",
    "Page name:": "Nombre de la página:",
    "Play this pad over and over until it is stopped —\n"
    "for a background bed under a ceremony.":
        "Reproducir este pad una y otra vez hasta que se detenga —\n"
        "para un fondo musical bajo una ceremonia.",
    "Remove page": "Quitar página",
    "Rename page": "Renombrar página",
    "Snap the wall back into the main window.\n"
    "It returns to the edge it was last docked at.":
        "Volver a encajar la pared en la ventana principal.\n"
        "Vuelve al borde donde estuvo acoplada por última vez.",
    "That file is not a cartwall this version can read.":
        "Ese archivo no es una cartwall que esta versión pueda leer.",
    "The key fires whichever pad sits in that slot on the page you are\n"
    "looking at, so the same finger hits the same corner on every page.":
        "La tecla dispara el pad que esté en ese hueco de la página que estás\n"
        "mirando, así el mismo dedo da en la misma esquina en todas las páginas.",
    "No pause started — enable auto-advance and have a next song queued.":
        "No se inició ninguna pausa — activa el avance automático y ten una siguiente canción en cola.",
    "⏹ The playing title is no longer in its deck — the music was stopped.":
        "⏹ El título en reproducción ya no está en su deck — la música se detuvo.",
    "✏️ Title ended — still loaded for editing; scrub back and ⏯ to listen.":
        "✏️ Título terminado — sigue cargado para editar; retrocede y ⏯ para escuchar.",
    "A Paso Doble under this switch is never faded out and ignores\n"
    "the play length — it is danced to its choreographed highlights.\n"
    "the highlights (crescendo → dramatic drop) are auto-detected\n"
    "in the background and the music shuts off at once when the\n"
    "chosen one (its closing gong) hits. A highlight detection\n"
    "can't pin down falls back to the standard phrasing\n"
    "(1st ≈ 0:45, 2nd ≈ 1:15).\n"
    "\n"
    "Off, a Paso Doble is an ordinary title: the play length cuts it\n"
    "and the fade takes it out, like every other dance.":
        "Un Paso Doble bajo este interruptor nunca se funde y no hace caso\n"
        "de la duración de reproducción — se baila hasta sus momentos culminantes coreografiados.\n"
        "los momentos culminantes (crescendo → caída dramática) se detectan solos\n"
        "en segundo plano y la música se corta en seco cuando llega\n"
        "el elegido (su gong final). Un momento culminante que la detección\n"
        "no logra fijar recurre al fraseo estándar\n"
        "(1.º ≈ 0:45, 2.º ≈ 1:15).\n"
        "\n"
        "Apagado, un Paso Doble es un título normal: la duración de reproducción lo corta\n"
        "y el fundido lo saca, como cualquier otro baile.",
    "Append the heat number (\"…, Heat 3\") — the couples hear which\n"
    "heat they are about to dance.\n"
    "\n"
    "Only a round grid has heats: a theme list, the warm-up and a free\n"
    "running order are announced without one. Recorded for heats 1-8;\n"
    "beyond that the number is left out.":
        "Añadir el número de grupo («…, Gruppe 3») — las parejas oyen en qué\n"
        "grupo van a bailar.\n"
        "\n"
        "Solo una cuadrícula de rondas tiene grupos: una lista temática, el calentamiento y un\n"
        "orden libre se anuncian sin él. Grabado para los grupos 1-8;\n"
        "más allá se omite el número.",
    "Compensate loudness differences between tracks on playback:\n"
    "each song's measured EBU R128 loudness is pulled towards a common\n"
    "target, so quiet old recordings and loud modern masters play at\n"
    "a similar level. Needs 📊 Analyze loudness (⚙ Settings) first.":
        "Compensar las diferencias de sonoridad entre temas al reproducir:\n"
        "la sonoridad EBU R128 medida de cada canción se lleva hacia un objetivo\n"
        "común, así las grabaciones antiguas flojas y los masters modernos fuertes suenan a\n"
        "un nivel parecido. Necesita antes 📊 Analizar sonoridad (⚙ Ajustes).",
    "Forget this title's highlights and let 🐂 auto-detection\n"
    "find them again now. Your own marks are lost.":
        "Olvidar los clímax de este título y dejar que la 🐂 detección\n"
        "automática los vuelva a buscar ahora. Tus propias marcas se pierden.",
    "Hold a Paso Doble back this long before the music starts, so the\n"
    "couples reach their position after the dance is called. Applies\n"
    "to every way a PD is started — ▶, a double-click, auto-advance.\n"
    "0 s = start at once, like every other dance.\n"
    "\n"
    "With 🔈 Announce next dance on, the app makes the call and the\n"
    "seconds run from it; off, the hall's announcer does and the wait\n"
    "runs silently — counted down on this panel either way.":
        "Retener un Paso Doble este tiempo antes de que empiece la música, para que\n"
        "las parejas lleguen a su posición después de anunciarse el baile. Vale\n"
        "para cualquier forma de iniciar un PD — ▶, un doble clic, el avance automático.\n"
        "0 s = empezar enseguida, como cualquier otro baile.\n"
        "\n"
        "Con 🔈 Anunciar el siguiente baile activo, la app hace el anuncio y los\n"
        "segundos cuentan desde él; si no, lo hace el locutor de la sala y la espera\n"
        "transcurre en silencio — con cuenta atrás en este panel en ambos casos.",
    "Keep the screensaver and the display timeout off while music is\n"
    "playing or the presenter screen is open.\n"
    "\n"
    "The system counts idle time from the mouse and the keyboard,\n"
    "never from the speakers — so an hour of music with nobody touching\n"
    "the desk blanks the screen mid-heat, the beamer included. It goes\n"
    "back to its normal timeouts ten minutes after both have ended.":
        "Mantener apagados el salvapantallas y el apagado de pantalla mientras suena\n"
        "música o está abierta la pantalla del presentador.\n"
        "\n"
        "El sistema cuenta el tiempo de inactividad del ratón y el teclado,\n"
        "nunca de los altavoces — así que una hora de música sin que nadie toque\n"
        "la mesa apaga la pantalla en mitad de un grupo, proyector incluido. Vuelve\n"
        "a sus tiempos normales diez minutos después de que ambos terminen.",
    "Off: the next song starts the moment the current one ends, with\n"
    "no pause music. The configured time is kept\n"
    "for switching back.\n"
    "\n"
    "Needs ⏭ auto-advance — without it the next song waits for the\n"
    "operator anyway, so there is no gap to fill.":
        "Apagado: la siguiente canción empieza en el momento en que termina la actual, sin\n"
        "música de pausa. El tiempo configurado se conserva\n"
        "para cuando vuelvas a activarlo.\n"
        "\n"
        "Necesita ⏭ avance automático — sin él la siguiente canción espera\n"
        "de todos modos al operador, así que no hay hueco que llenar.",
    "🔈 The pause is off because the next dance is announced: the\n"
    "call comes with the title and needs no gap. Switch the pause\n"
    "back on to have both.":
        "🔈 La pausa está apagada porque se anuncia el siguiente baile: el\n"
        "anuncio llega con la canción y no necesita hueco. Vuelve a activar\n"
        "la pausa para tener ambos.",
    "Pitch every title to the mean tempo of its dance in the\n"
    "current round, kept inside the TSO range — what a heat is\n"
    "danced to. Wrong for a party, where the next song is a\n"
    "different dance at whatever tempo it was recorded at.":
        "Ajustar cada título al tempo medio de su baile en la\n"
        "ronda actual, dentro del rango TSO — así se baila\n"
        "un grupo. Incorrecto para una fiesta, donde la siguiente canción es otro\n"
        "baile al tempo en que se grabó.",
    "Open a second, full-screen window showing only the running title\n"
    "with its dance and the next three songs — big and plain, for a\n"
    "beamer or a monitor turned towards the floor. Pick the screen\n"
    "next to it; Esc (or this button) closes it again.":
        "Abrir una segunda ventana a pantalla completa que muestra solo el título en curso\n"
        "con su baile y las tres canciones siguientes — grande y sencillo, para un\n"
        "proyector o un monitor girado hacia la pista. Elige la pantalla\n"
        "al lado; Esc (o este botón) la vuelve a cerrar.",
    "Pause the music and suspend the highlight stop, so the whole Paso\n"
    "Doble is reachable while you set its marks: scrub to a crash, ⏯ to\n"
    "listen, hit 🎯, delete a wrong mark with its ✕. Marking within 3 s\n"
    "of an existing mark moves that one instead of adding a fourth.\n"
    "\n"
    "Leaving edit mode arms the stop again and PAUSES at it the next\n"
    "time it's reached, so you can hear whether the mark sits right.":
        "Pausar la música y suspender la parada en el momento culminante, para que todo el Paso\n"
        "Doble sea accesible mientras pones sus marcas: busca un golpe, ⏯ para\n"
        "escuchar, pulsa 🎯, borra una marca errónea con su ✕. Marcar a menos de 3 s\n"
        "de una marca existente mueve esa en vez de añadir una cuarta.\n"
        "\n"
        "Salir del modo de edición vuelve a armar la parada y se DETIENE en ella la siguiente\n"
        "vez que se alcanza, para que puedas oír si la marca está bien puesta.",
    "Put the panel back on the competition values in one go: the\n"
    "configured play length, no pause between songs, no auto-advance\n"
    "and no spoken announcement — the settings a heat is run with.\n"
    "\n"
    "Lit gold while the panel stands on those values, the way 🎉 is lit\n"
    "purple during a party. Switches the 🎉 party set off. What exactly\n"
    "it sets is yours to change: ⚙ Settings → 🎛 Playsets.\n"
    "\n"
    "Clicked while lit, it switches itself off: the list goes back to\n"
    "the values it had before the set was pressed.":
        "Devolver el panel a los valores de competición de una vez: la\n"
        "duración de reproducción configurada, sin pausa entre canciones, sin avance automático\n"
        "y sin anuncio hablado — los ajustes con los que se lleva un grupo.\n"
        "\n"
        "Se ilumina en dorado mientras el panel está en esos valores, igual que 🎉 se ilumina\n"
        "en morado durante una fiesta. Desactiva el conjunto 🎉 fiesta. Lo que pone\n"
        "exactamente lo decides tú: ⚙ Ajustes → 🎛 Conjuntos de reproducción.\n"
        "\n"
        "Si está encendido, un clic lo apaga: la lista vuelve a los\n"
        "valores que tenía antes de pulsar el conjunto.",
    "Say the next dance out loud shortly before the pause ends\n"
    "(\"Nächster Tanz: Langsamer Walzer\"). Without a pause the dance\n"
    "is named as the title starts instead (\"Langsamer Walzer\") —\n"
    "over the first bars or before them, as ⚙ Settings → ▶ Player\n"
    "has it.":
        "Decir en voz alta el siguiente baile poco antes de que acabe la pausa\n"
        "(«Nächster Tanz: Langsamer Walzer»). Sin pausa, el baile\n"
        "se nombra al empezar el título («Langsamer Walzer») —\n"
        "sobre los primeros compases o antes de ellos, según esté en\n"
        "⚙ Ajustes → ▶ Reproductor.",
    "The dance is named while the music is already running, ducked\n"
    "under the voice — the hall hears both at once and the title\n"
    "loses none of its first bars.\n"
    "\n"
    "Applies where a title names its dance as it starts: 🔈 Announce\n"
    "next dance on, and no pause between songs (a pause has a gap of\n"
    "its own for the call).":
        "El baile se nombra cuando la música ya está sonando, bajada\n"
        "bajo la voz — la sala oye ambos a la vez y el título\n"
        "no pierde ninguno de sus primeros compases.\n"
        "\n"
        "Se aplica cuando un título nombra su baile al empezar: 🔈 Anunciar el\n"
        "siguiente baile activo, y sin pausa entre canciones (una pausa tiene un hueco\n"
        "propio para el anuncio).",
    "The dance is called into silence and the music follows when the\n"
    "voice is done — the hall hears WHICH dance before it starts, at\n"
    "the cost of a second or two of quiet.\n"
    "\n"
    "Applies where a title names its dance as it starts: 🔈 Announce\n"
    "next dance on, and no pause between songs (a pause has a gap of\n"
    "its own for the call).":
        "El baile se anuncia en silencio y la música sigue cuando la\n"
        "voz termina — la sala oye QUÉ baile viene antes de que empiece, a\n"
        "costa de un segundo o dos de silencio.\n"
        "\n"
        "Se aplica cuando un título nombra su baile al empezar: 🔈 Anunciar el\n"
        "siguiente baile activo, y sin pausa entre canciones (una pausa tiene un hueco\n"
        "propio para el anuncio).",
    "Show a cover picture next to the title on the player.\n"
    "The playlist's own image is used when it has one (an #EXTIMG line\n"
    "in the .m3u or a cover file beside it), otherwise the track's\n"
    "embedded artwork, otherwise a plain ♪ tile.":
        "Mostrar una imagen de portada junto al título en el reproductor.\n"
        "Se usa la imagen propia de la lista cuando la tiene (una línea #EXTIMG\n"
        "en el .m3u o un archivo de portada al lado), si no la carátula\n"
        "incrustada del tema, si no un simple mosaico ♪.",
    "Speak a sample announcement now — check voice and level\n"
    "before the round, not during it.":
        "Pronunciar ahora un anuncio de ejemplo — comprueba voz y nivel\n"
        "antes de la ronda, no durante ella.",
    "Switch the tournament settings over to party playing in one go:\n"
    "every title to its full length, auto-advance to the next one, no\n"
    "pause (so no break music) in between and no spoken announcement.\n"
    "\n"
    "Applied by itself as soon as you play from the 🤸 Practice /\n"
    "party list, and switched back when a tournament deck takes over —\n"
    "a toast says what changed either way. What exactly it sets is\n"
    "yours to change: ⚙ Settings → 🎛 Playsets.\n"
    "\n"
    "Clicked while lit, it switches itself off: the list goes back to\n"
    "the values it had before the set was pressed.":
        "Cambiar los ajustes de torneo a modo fiesta de una vez:\n"
        "cada título a su duración completa, avance automático al siguiente, sin\n"
        "pausa (y por tanto sin música de pausa) entre medias y sin anuncio hablado.\n"
        "\n"
        "Se aplica solo en cuanto reproduces desde la lista 🤸 Práctica /\n"
        "fiesta, y se revierte cuando un deck de torneo toma el relevo —\n"
        "un aviso dice qué cambió en ambos casos. Lo que pone exactamente\n"
        "lo decides tú: ⚙ Ajustes → 🎛 Conjuntos de reproducción.\n"
        "\n"
        "Si está encendido, un clic lo apaga: la lista vuelve a los\n"
        "valores que tenía antes de pulsar el conjunto.",
    "Default (black)": "Default (negro)",
    "The colours of the presenter screen. 'Default' is the black hall\n"
    "display; 'Light' is creme paper with warm brown type and rose\n"
    "gold for the next dance — made for a lit room, where black on a\n"
    "beamer is just a grey rectangle. Applies straight away.":
        "Los colores de la pantalla del presentador. ‘Default’ es la pantalla negra\n"
        "de sala; ‘Light’ es papel crema con letra marrón cálida y oro\n"
        "rosa para el siguiente baile — pensado para una sala iluminada, donde el negro en un\n"
        "proyector es solo un rectángulo gris. Se aplica al instante.",
    "The evening's running order — when dinner is, when the opening\n"
    "dance is — as a second page on the presenter screen.\n"
    "\n"
    "Type it here; on the screen itself, T (or its 🕒 button) switches\n"
    "to it, and it can fade between the two pages by itself.":
        "El programa de la velada — cuándo es la cena, cuándo el baile\n"
        "de apertura — como segunda página en la pantalla del presentador.\n"
        "\n"
        "Escríbelo aquí; en la propia pantalla, T (o su botón 🕒) cambia\n"
        "a él, y puede alternar solo entre las dos páginas con un fundido.",
    "There is one player for every deck, so leaving a title to hear\n"
    "another one loses your place in it. On: the spot a title stopped\n"
    "at is kept and it starts there again — marked by a tick on the\n"
    "seek bar and by ↩ mm:ss on its row.\n"
    "\n"
    "A title played to its end keeps no mark, and the marks are\n"
    "forgotten when the app closes.":
        "Hay un reproductor para cada deck, así que dejar un título para oír\n"
        "otro hace perder tu sitio en él. Encendido: el punto donde se detuvo un título\n"
        "se conserva y vuelve a empezar ahí — marcado con una raya en la\n"
        "barra de búsqueda y con ↩ mm:ss en su fila.\n"
        "\n"
        "Un título tocado hasta el final no guarda marca, y las marcas se\n"
        "olvidan al cerrar la app.",
    "Time for the couples to change / catch breath before the next song":
        "Tiempo para que las parejas cambien / tomen aire antes de la siguiente canción",
    "Volume ramps to 0 over the last N seconds,\n"
    "in steps of half a second":
        "El volumen baja a 0 durante los últimos N segundos,\n"
        "en pasos de medio segundo",
    "When a song ends (fade-out or natural end), pause for the\n"
    "configured time, then play the next song row of the deck —\n"
    "so a whole round runs through hands-free. Stops at the end\n"
    "of the round (🏁) — the next round is started manually.\n"
    "\n"
    "Switching it off stops 🔈 Announce next dance too: nothing\n"
    "should call a dance that nothing then plays. Switching it\n"
    "back on restores the announcement you had.\n"
    "\n"
    "Every playlist keeps its own answer: this is the one of the\n"
    "list last clicked, the same as the ⏭/✋ under that deck.":
        "Cuando termina una canción (fundido o final natural), pausar el\n"
        "tiempo configurado y luego reproducir la siguiente fila de canción del deck —\n"
        "así una ronda entera corre sin tocar nada. Se detiene al final\n"
        "de la ronda (🏁) — la siguiente ronda se inicia a mano.\n"
        "\n"
        "Apagarlo detiene también 🔈 Anunciar el siguiente baile: nada\n"
        "debería anunciar un baile que luego nada reproduce. Volver a\n"
        "encenderlo restaura el anuncio que tenías.\n"
        "\n"
        "Cada lista guarda su propia respuesta: esta es la de la\n"
        "lista en la que hiciste clic por última vez, la misma que ⏭/✋ bajo ese deck.",
    "Auto: a finished song is followed by the next row of the deck, so\n"
    "a whole round runs hands-free.\n"
    "Manual: every song is started by the operator, and 🔈 Announce\n"
    "next dance stops with it — back on Auto it returns.\n"
    "\n"
    "This playlist's own answer, remembered for it: the party list can\n"
    "run hands-free while the round next to it is started by hand.\n"
    "⏭ Auto-advance on the play panel is the same answer while this\n"
    "list is the one last clicked.":
        "Auto: a una canción terminada le sigue la siguiente fila del deck, así\n"
        "una ronda entera corre sin tocar nada.\n"
        "Manual: el operador inicia cada canción, y 🔈 Anunciar el\n"
        "siguiente baile se detiene con ello — al volver a Auto regresa.\n"
        "\n"
        "La respuesta propia de esta lista, recordada para ella: la lista de fiesta puede\n"
        "correr sola mientras la ronda de al lado se inicia a mano.\n"
        "⏭ Avance automático en el panel de reproducción es la misma respuesta mientras esta\n"
        "lista sea la última en la que hiciste clic.",
    "Manual: every song is started by the operator, and 🔈 Announce\n"
    "next dance is off with it.\n"
    "Auto: a finished song is followed by the next row of the deck, so\n"
    "a whole round runs hands-free — and the announcement returns.\n"
    "\n"
    "This playlist's own answer, remembered for it: the party list can\n"
    "run hands-free while the round next to it is started by hand.\n"
    "⏭ Auto-advance on the play panel is the same answer while this\n"
    "list is the one last clicked.":
        "Manual: el operador inicia cada canción, y 🔈 Anunciar el\n"
        "siguiente baile se apaga con ello.\n"
        "Auto: a una canción terminada le sigue la siguiente fila del deck, así\n"
        "una ronda entera corre sin tocar nada — y el anuncio vuelve.\n"
        "\n"
        "La respuesta propia de esta lista, recordada para ella: la lista de fiesta puede\n"
        "correr sola mientras la ronda de al lado se inicia a mano.\n"
        "⏭ Avance automático en el panel de reproducción es la misma respuesta mientras esta\n"
        "lista sea la última en la que hiciste clic.",
    "When the LAST title of the list has finished, carry on with its\n"
    "first one instead of stopping — so a party keeps its music going\n"
    "without anybody at the desk.\n"
    "\n"
    "The 🏁 end of a round is untouched: that one happens between\n"
    "rounds, and still waits for the operator.\n"
    "\n"
    "Needs ⏭ auto-advance.":
        "Cuando el ÚLTIMO título de la lista ha terminado, seguir con el\n"
        "primero en vez de detenerse — así una fiesta mantiene la música\n"
        "sin nadie en la mesa.\n"
        "\n"
        "El final de ronda 🏁 no se toca: ese ocurre entre\n"
        "rondas y sigue esperando al operador.\n"
        "\n"
        "Necesita ⏭ avance automático.",
    "Which highlight ends the Paso Doble — usually the 2nd,\n"
    "in rare cases the 3rd.":
        "Qué momento culminante termina el Paso Doble — normalmente el 2.º,\n"
        "en raros casos el 3.º.",
    "Which monitor the presenter screen fills. Same screen as the app\n"
    "is fine too — double-click the presenter window to shrink it back\n"
    "out of full screen.":
        "Qué monitor ocupa la pantalla del presentador. La misma pantalla que la app\n"
        "también sirve — doble clic en la ventana del presentador para sacarla\n"
        "de la pantalla completa.",
    "Which recorded voice announces the dance. “Mixed” alternates them\n"
    "— she, he, she, he — so an evening doesn't run on a single voice.\n"
    "\n"
    "A dance that was never recorded is not announced.":
        "Qué voz grabada anuncia el baile. «Mezclada» las alterna\n"
        "— ella, él, ella, él — para que una velada no vaya con una sola voz.\n"
        "\n"
        "Un baile que nunca se grabó no se anuncia.",
    "While a Paso Doble plays, click exactly when a highlight (the\n"
    "dramatic gong / drop) hits to teach its position. Click again at\n"
    "the 2nd / 3rd highlight. Manually learned highlights are flagged\n"
    "in the database and are never overwritten by 🐂 auto-detection.":
        "Mientras suena un Paso Doble, haz clic justo cuando llega un momento culminante (el\n"
        "gong / caída dramática) para enseñar su posición. Vuelve a hacer clic en\n"
        "el 2.º / 3.º momento culminante. Los momentos culminantes aprendidos a mano se marcan\n"
        "en la base de datos y la 🐂 detección automática nunca los sobrescribe.",
    "Adjusted play length (timed play / Paso Doble highlight stop)\n"
    "next to the track's full length":
        "Duración de reproducción ajustada (reproducción temporizada / parada en el momento culminante del Paso Doble)\n"
        "junto a la duración completa del tema",
    "Auto-equalize the heat tempo (toggle):\n"
    "while on, every title is pitched to the average tempo of its\n"
    "dance in this round, kept inside the TSO range (e.g. a Rumba\n"
    "at 23 → T24, a Paso Doble at 57 → T58).":
        "Igualar automáticamente el tempo del grupo (interruptor):\n"
        "mientras esté activo, cada título se ajusta al tempo medio de su\n"
        "baile en esta ronda, dentro del rango TSO (p. ej. una Rumba\n"
        "a 23 → T24, un Paso Doble a 57 → T58).",
    "Disable preview player  (re-enable in Settings)":
        "Desactivar el reproductor de escucha previa  (se reactiva en Ajustes)",
    "Endless repeat of THIS title (toggle):\n"
    "while on, the running title starts again every time it ends —\n"
    "for the moment the floor is still full or the speech runs long.\n"
    "\n"
    "It holds the evening on one title, so it beats the 🏁 end of a\n"
    "round and works with ⏭ auto-advance off too. Switch it off and\n"
    "the list carries on where it stands.":
        "Repetición infinita de ESTE tema (interruptor):\n"
        "mientras esté activo, el tema en curso vuelve a empezar cada vez que termina —\n"
        "para cuando la pista sigue llena o el discurso se alarga.\n"
        "\n"
        "Mantiene la velada en un solo tema, así que se impone al 🏁 final de\n"
        "una ronda y funciona también con ⏭ avance automático desactivado. Desactívalo y\n"
        "la lista sigue donde está.",
    "Next dance": "Siguiente baile",
    "Cut the pause short and go to the next dance. Its announcement\n"
    "still plays first; the pause music fades out, like ⏭.":
        "Acortar la pausa e ir al siguiente baile. Su anuncio suena\n"
        "igualmente antes; la música de pausa se desvanece, como con ⏭.",
    "Extend the auto-advance pause (add another pause length) —\n"
    "use it when the heat change is taking longer than planned.":
        "Alargar la pausa del avance automático (añadir otra duración de pausa) —\n"
        "úsalo cuando el cambio de grupo tarde más de lo previsto.",
    "Fade the music out and HOLD it there (over the fade time).\n"
    "Nothing ends and nothing advances — ⏯ resumes at exactly the\n"
    "spot it went quiet. For an announcement or an incident on the floor.\n"
    "The 🎶 background pads come back up meanwhile.":
        "Bajar la música con un fundido y MANTENERLA ahí (durante el tiempo de fundido).\n"
        "Nada termina y nada avanza — ⏯ continúa exactamente en el\n"
        "punto donde se quedó en silencio. Para un aviso o un incidente en la pista.\n"
        "Mientras tanto, los 🎶 pads de fondo vuelven a subir.",
    "Fade this song out now (over the configured fade time), then end it\n"
    "— for a quick, clean finish on the floor.":
        "Hacer un fundido de salida de este tema ahora (durante el tiempo de fundido configurado) y terminarlo\n"
        "— para un final rápido y limpio en la pista.",
    "Go to the pause music — fade this song out (over the configured\n"
    "fade time), then start the between-songs pause (e.g. the dancers\n"
    "are already leaving).":
        "Ir a la música de pausa — hacer un fundido de salida de este tema (durante el\n"
        "tiempo de fundido configurado) e iniciar la pausa entre temas (p. ej. los\n"
        "bailarines ya están saliendo).",
    "Tap along to the beat to measure this track's live tempo by hand,\n"
    "against a target for its dance (Sollwert) — display only, does not\n"
    "touch the fader.":
        "Marca el ritmo con clics para medir a mano el tempo real de este tema,\n"
        "frente a un valor objetivo para su baile (Sollwert) — solo se muestra, no\n"
        "toca el fader.",
    "Tempo −16 % … +16 % without changing the pitch (time stretch) —\n"
    "e.g. to pull a track onto the takt the tournament needs.\n"
    "Stays set across tracks; a double-click on the fader (or the\n"
    "button below) resets it.":
        "Tempo −16 % … +16 %, sin cambiar el tono (time stretch) —\n"
        "p. ej. para llevar un tema al compás que necesita el torneo.\n"
        "Se mantiene entre temas; un doble clic en el fader (o el\n"
        "botón de abajo) lo restablece.",
    "📌 Pin the tempo: the fader stays where you left it when the next\n"
    "title starts.\n"
    "Off: every new title begins at ±0 %.\n"
    "Switching TSO on takes the pin off — TSO pitches each title itself.":
        "📌 Fijar el tempo: el fader se queda donde lo dejaste cuando empieza\n"
        "el siguiente tema.\n"
        "Desactivado: cada tema nuevo empieza en ±0 %.\n"
        "Activar TSO quita la fijación — TSO ajusta cada tema por sí mismo.",
    "Off, the running order goes by this machine's clock.\n"
    "\n"
    "On, it goes by the time you set here — from the moment you save,\n"
    "and running on from there. An evening half an hour behind stays\n"
    "half an hour behind; the screen does not stand still.\n"
    "\n"
    "This is not saved with the programme: the next start of the app\n"
    "is back on the machine's clock.":
        "Desactivado, el programa sigue el reloj de este equipo.\n"
        "\n"
        "Activado, sigue la hora que pongas aquí — desde el momento en que guardas,\n"
        "y avanzando a partir de ahí. Una velada con media hora de retraso sigue\n"
        "con media hora de retraso; la pantalla no se detiene.\n"
        "\n"
        "Esto no se guarda con el programa: el próximo inicio de la app\n"
        "vuelve al reloj del equipo.",
    "Off, the screen stays on whichever page you picked (T on the\n"
    "presenter screen, or its 🕒 button, switches by hand).\n"
    "\n"
    "On, it fades from one to the other by itself — so the hall sees\n"
    "both without anybody at the desk touching anything.":
        "Desactivado, la pantalla se queda en la página que elegiste (T en la\n"
        "pantalla del presentador, o su botón 🕒, cambia a mano).\n"
        "\n"
        "Activado, pasa de una a otra con un fundido por sí sola — así la sala ve\n"
        "ambas sin que nadie en la mesa toque nada.",
    "What the presenter screen shows on its second page — the evening's\n"
    "running order. The line the clock has reached is highlighted, the\n"
    "ones before it are greyed out.\n"
    "\n"
    "A time may be anything you would write on a programme; only real\n"
    "clock times (20:30, 20.30) take part in the highlighting.\n"
    "\n"
    "\"Until\" is optional and is what lets one point hold another: give\n"
    "the party 19:00–01:00 and the opening dance 19:30–19:50, and when\n"
    "the dance is over the highlight goes back to the party. Either an\n"
    "end time (01:00) or a length in minutes (20).":
        "Lo que muestra la pantalla del presentador en su segunda página — el\n"
        "programa de la velada. La línea a la que ha llegado el reloj se resalta,\n"
        "las anteriores se muestran en gris.\n"
        "\n"
        "Una hora puede ser cualquier cosa que escribirías en un programa; solo las horas\n"
        "reales (20:30, 20.30) participan en el resaltado.\n"
        "\n"
        "«Hasta» es opcional y es lo que permite que un punto contenga a otro: pon\n"
        "a la fiesta 19:00–01:00 y al baile de apertura 19:30–19:50, y cuando\n"
        "termine el baile el resaltado vuelve a la fiesta. Una hora de\n"
        "fin (01:00) o una duración en minutos (20).",
    "Dance": "Baile",
    "Title": "Título",
    "📋  Path copied to clipboard": "📋  Ruta copiada al portapapeles",
    "Artist": "Artista",
    "🏷 MP3 tag": "🏷 Etiqueta MP3",
    "🔬 Measured": "🔬 Medido",
    "🔀  Shared between playlists": "🔀  Compartido entre listas",
    "Action": "Acción",
    "“%s” is playing or was changed while the model was working, and "
    "no deck is free.\n\nReplace its list with the new one?":
        "«%s» está sonando o se cambió mientras el modelo trabajaba, y no hay "
        "ningún deck libre.\n\n¿Reemplazar su lista por la nueva?",
    "The list was not used — the decks were left alone.":
        "La lista no se usó — los decks no se tocaron.",
    "Nothing usable — the decks were left alone.":
        "Nada aprovechable — los decks no se tocaron.",
    "Issue(s)": "Problema(s)",
    "Remove song": "Quitar tema",
    "Remove dance": "Quitar baile",
    " tracks": " temas",
    "In your own words — what this list is for (optional):":
        "Con tus propias palabras — para qué es esta lista (opcional):",
    "Rules the model has to follow:": "Reglas que el modelo debe seguir:",
    "Claude login:": "Inicio de sesión de Claude:",
    "📝  Details copied to clipboard": "📝  Detalles copiados al portapapeles",
    "Mode:": "Modo:",
    "Favorites": "Favoritos",
    "Theme": "Temática",
    "Past Competitions": "Competiciones anteriores",
    "Draw tracks from:": "Tomar temas de:",
    "Dance Style:": "Estilo de baile:",
    "Age Class:": "Categoría de edad:",
    "Start Class:": "Clase de inicio:",
    "Dances:": "Bailes:",
    "Heats per round  (e.g. 6-3-2-1):": "Grupos por ronda  (p. ej. 6-3-2-1):",
    "Paste competition schedule:": "Pegar el horario de la competición:",
    "Competition:": "Competición:",
    "Seeds the grid from songs you played at this\n"
    "class before (matching per-class M3U files).":
        "Llena la cuadrícula con temas que ya pusiste en esta\n"
        "clase (archivos M3U por clase que coincidan).",
    "Theme:": "Temática:",
    "Number of tracks:": "Número de temas:",
    "Themes use ID3 year tags + themes.json overrides.\n"
    "Decade themes need year data in your MP3s.":
        "Las temáticas usan las etiquetas ID3 de año + ajustes de themes.json.\n"
        "Las temáticas por década necesitan el año en tus MP3.",
    "⏱  Too short — at or below:": "⏱  Demasiado corto — igual o inferior a:",
    "The cut must cover the 1:30–1:45 TSO play time; default 1:45.":
        "El corte debe cubrir el tiempo de reproducción TSO de 1:30–1:45; por defecto 1:45.",
    "⏳  Too long — above:": "⏳  Demasiado largo — más de:",
    "Only flagged when the ⏳ checkbox in the Music-check window is on (Practice playlists); default 4:00.":
        "Solo se marca si la casilla ⏳ de la ventana de revisión musical está activada (listas de práctica); por defecto 4:00.",
    "⚡  Tempo mismatch — deviation above:":
        "⚡  Tempo no coincide — desviación de más de:",
    "Measured tempo vs the filename label (detector ×2, ×3, ×1.5 … slips are excused first); default 10 %.":
        "Tempo medido frente a la etiqueta del nombre de archivo (antes se perdonan los deslices del detector ×2, ×3, ×1,5 …); por defecto 10 %.",
    "🔇  Hiss — noise floor above:": "🔇  Siseo — ruido de fondo por encima de:",
    "How quiet a track must get somewhere. A clean file reaches its lead-in silence, a tape rip never gets below its own hiss; default −50 dB. Only flagged when the 🔇 checkbox in the Music-check window is on.":
        "Lo silencioso que debe llegar a ser un tema en algún punto. Un archivo limpio alcanza su silencio inicial, una copia de cinta nunca baja de su propio siseo; por defecto −50 dB. Solo se marca si la casilla 🔇 de la ventana de revisión musical está activada.",
    "📄 File name": "📄 Nombre de archivo",
    "Source": "Origen",
    "Speed": "Velocidad",
    "— (no BPM tag)": "— (sin etiqueta BPM)",
    "— (not measured)": "— (sin medir)",
    "🔁  Doubled inside one playlist": "🔁  Duplicado dentro de una lista",
    "File": "Archivo",
    "📌  Reference base (single .m3u)": "📌  Base de referencia (un solo .m3u)",
    "🎯  Tournament files (compared against)":
        "🎯  Archivos del torneo (con los que se compara)",
    "🔁  Doubled inside a playlist": "🔁  Duplicado dentro de una lista",
    "Added": "Añadido",
    "Last": "Último",
    "Build all caches — librosa…": "Crear todas las cachés — librosa…",
    "Analyzing audio (timbre)…": "Analizando audio (timbre)…",
    "Audio analysis": "Análisis de audio",
    "Measuring loudness (EBU R128)…": "Midiendo la sonoridad (EBU R128)…",
    "Loudness analysis": "Análisis de sonoridad",
    "Probing silent stretches…": "Comprobando tramos en silencio…",
    "Silence probe": "Comprobación de silencios",
    "Separating vocals (Demucs)…": "Separando voces (Demucs)…",
    "Vocal separation": "Separación de voces",
    "Detecting Paso Doble highlights…":
        "Detectando los momentos culminantes del Paso Doble…",
    "PD highlight detection": "Detección de culminaciones del PD",
    "✅  No other open playlist to compare against":
        "✅  No hay otra lista abierta con la que comparar",
    "✅  Nothing here is in another open playlist":
        "✅  Nada de esto está en otra lista abierta",
    "Remove duplicates": "Quitar duplicados",
    "🌐  Whole repository — every file under your music repo (global search).\n"
    "🎯  Favorites library — just your tanzcds folder.\n"
    "➕  Both — the repository and the favorites library.":
        "🌐  Repositorio completo — todos los archivos de tu repositorio de música (búsqueda global).\n"
        "🎯  Biblioteca de favoritos — solo tu carpeta tanzcds.\n"
        "➕  Ambos — el repositorio y la biblioteca de favoritos.",
    "Standard dances": "Bailes estándar",
    "Latin dances": "Bailes latinos",
    "Interleave short social-dance rounds — needs those tracks in your library.":
        "Intercalar rondas cortas de bailes sociales — necesita esos temas en tu biblioteca.",
    "No Paso Doble": "Sin Paso Doble",
    # 🤸 party round order
    "Dances come in rounds; the round order below sets which and how long (not competition rounds).":
        "Los bailes llegan en rondas; el orden de rondas de abajo fija cuáles y cuánto duran (no rondas de competición).",
    "Round order:":
        "Orden de rondas:",
    "Standard %s":
        "Estándar %s",
    "Latin %s":
        "Latino %s",
    "%s Standard":
        "%s estándar",
    "%s Latin":
        "%s latino",
    "Standard":
        "Estándar",
    "Latin":
        "Latino",
    "+ Add round":
        "+ Añadir ronda",
    "Add a round at the end; drag it where it belongs.":
        "Añade una ronda al final; arrástrala a su sitio.",
    "Drag to move this round.":
        "Arrastra para mover esta ronda.",
    "Titles in this round.":
        "Títulos en esta ronda.",
    "Remove this round.":
        "Quitar esta ronda.",
    "A ready-made order; it sets the rounds below.":
        "Un orden predefinido; ajusta las rondas de abajo.",
    "The rounds, repeated to the end of the list (drag a round to move it):":
        "Las rondas, repetidas hasta el final de la lista (arrastra una ronda para moverla):",
    "Save as preset":
        "Guardar como preajuste",
    "Keep the rounds below in the list.":
        "Guarda las rondas de abajo en la lista.",
    "Take your own preset out of the list.":
        "Quita tu propio preajuste de la lista.",
    "🧒 Kids: all":
        "🧒 Niños: todas",
    "✅ Fine for kids":
        "✅ Apto para niños",
    "🚫 Not for kids":
        "🚫 No apto para niños",
    'By the kid flag: your own flag first, else the lyrics analysis.\nFine needs your ✅ or the whole song heard without a hit;\nmaybe is a mild word, or the word lists and the AI check disagree;\na title nobody analysed shows only under 🧒 Kids: all.':
        'Según la marca infantil: primero la tuya, si no el análisis de la letra.\nApto necesita tu ✅ o la canción entera escuchada sin coincidencias;\nQuizá es una palabra suave, o las listas de palabras y la comprobación de IA no coinciden;\nun tema que nadie analizó solo aparece en 🧒 Niños: todas.',
    '🟡 Maybe for kids':
        '🟡 Quizá apto para niños',
    "📤  Export database…":
        "📤  Exportar la base de datos…",
    "📤 Export database":
        "📤 Exportar la base de datos",
    "Exporting the database…":
        "Exportando la base de datos…",
    "The export did not run:":
        "La exportación no se ha ejecutado:",
    "again from the start":
        "otra vez desde el principio",
    "Round order: %s":
        "Orden de rondas: %s",
    "“%s” is not a block like S3, L3 or M1-2":
        "«%s» no es un bloque como S3, L3 o M1-2",
    "“%s”: only a social block may be 1-2":
        "«%s»: solo un bloque social puede ser 1-2",
    "“%s”: 1 to %d titles":
        "«%s»: de 1 a %d títulos",
    "needs at least one Standard (S) or Latin (L) block":
        "necesita al menos un bloque estándar (S) o latino (L)",
    "all Standard rounds hold the same number of titles, and so do all Latin rounds":
        "todas las rondas estándar tienen el mismo número de títulos, y también todas las latinas",
    "Standard and Latin rounds take turns":
        "las rondas estándar y latinas se alternan",
    "Late Wiener Walzer (hold back early / not back-to-back)":
        "Vals vienés tarde (retenerlo al principio / no seguidos)",
    "Late Paso Doble (not in the first ~40 songs)":
        "Paso Doble tarde (no en los primeros ~40 temas)",
    "Failed — nothing was changed.": "Error — no se ha cambiado nada.",
    "♻️  Restoring your last session…": "♻️  Restaurando tu última sesión…",
    "Indexing whole repository…": "Indexando el repositorio completo…",
    "Build / refresh librosa audio index":
        "Crear / actualizar el índice de audio de librosa",
    "Scanning repository…": "Explorando el repositorio…",
    "Cleaning up database…": "Limpiando la base de datos…",
    "Re-learning playlist popularity…":
        "Volviendo a aprender la popularidad de las listas…",
    "Loading repository from cache…":
        "Cargando el repositorio desde la caché…",
    "🔊 Audio backend": "🔊 Motor de audio",
    "The audio backend is chosen when the app starts, so the new one takes over after a restart.\n"
    "\n"
    "Restart now?":
        "El motor de audio se elige al iniciar la app, así que el nuevo se aplica tras reiniciar.\n"
        "\n"
        "¿Reiniciar ahora?",
    "The theme, the accent colour and the language are applied while the app starts, so they take over after a restart.\n"
    "\n"
    "Restart now?":
        "El aspecto, el color de acento y el idioma se aplican al iniciar la app, así que se aplican tras reiniciar.\n"
        "\n"
        "¿Reiniciar ahora?",
    "📂  Nothing new — all tracks already in the wishlist":
        "📂  Nada nuevo — todos los temas ya están en la lista de deseos",
    "Length": "Duración",
    "Drag <b>.m3u playlists</b> (or audio files) here to check their tracks for the same issues — tempo label vs measured, TSO takt range, play length — plus the playlists' round structure (heat tempo spread).":
        "Arrastra aquí <b>listas .m3u</b> (o archivos de audio) para revisar sus temas con los mismos criterios — etiqueta de tempo frente a medición, rango de compás TSO, duración — además de la estructura de rondas de las listas (dispersión del tempo por grupo).",
    "Drag <b>.m3u playlists</b> here to check their track paths against the <b>search folders</b> (Settings). Broken references <b>and valid paths on a different root</b> (e.g. C:) that can be re-rooted there are listed per playlist; <b>🧭 Fix &amp; overwrite</b> rewrites those path lines <b>in place</b> — only the file path changes, every #EXTINF / comment line is kept exactly as-is.":
        "Arrastra aquí <b>listas .m3u</b> para comprobar las rutas de sus temas frente a las <b>carpetas de búsqueda</b> (Ajustes). Las referencias rotas <b>y las rutas válidas en otra unidad</b> (p. ej. C:) que pueden reubicarse allí se listan por lista; <b>🧭 Corregir &amp; sobrescribir</b> reescribe esas líneas de ruta <b>en el mismo archivo</b> — solo cambia la ruta, cada línea #EXTINF / de comentario se conserva tal cual.",
    "↶  Nothing to undo": "↶  Nada que deshacer",
    "↷  Nothing to redo": "↷  Nada que rehacer",
    "✅  No wishlist tracks are in an open playlist":
        "✅  Ningún tema de la lista de deseos está en una lista abierta",
    "Heat": "Grupo",
    "🔁  Cleared all replacement marks":
        "🔁  Se borraron todas las marcas de reemplazo",
    "✅  Kept all titles": "✅  Se mantuvieron todos los títulos",
    "✅  No duplicate titles in this list":
        "✅  No hay títulos duplicados en esta lista",
    "Already in the list — nothing added":
        "Ya está en la lista — no se añadió nada",
    "⭐  Already in the wishlist — nothing added":
        "⭐  Ya está en la lista de deseos — no se añadió nada",
    "Replace the existing track with this one?":
        "¿Reemplazar el tema existente por este?",
    "Remove heat": "Quitar grupo",
    "Remove round": "Quitar ronda",
    "Remove backup": "Quitar reserva",
    "Remove this backup song?": "¿Quitar este tema de reserva?",
    "⬆  Backup moved up into the empty slot":
        "⬆  La reserva subió al hueco libre",
    "Couldn't read the dropped track(s).":
        "No se pudieron leer los temas soltados.",
    "📊 Loudness probe failed": "📊 Falló la medición de sonoridad",
    "🔇 Silence probe failed": "🔇 Falló la comprobación de silencios",
    "Slot defaults — apply to every page":
        "Valores por defecto de las casillas — se aplican a todas las páginas",
    "Pad keys — travel with the pad": "Teclas de pad — viajan con el pad",
    "🔈  announcing…": "🔈  anunciando…",
    "🛑  held": "🛑  en espera",
    "🐂  detecting highlights…": "🐂  detectando culminaciones…",
    "🐂  plays to the end": "🐂  suena hasta el final",
    "🎯  stop reached — ⏯ to go on": "🎯  parada alcanzada — ⏯ para seguir",
    "🐂  Stop Paso Doble after highlight":
        "🐂  Parar el Paso Doble tras la culminación",
    "⏭  Auto-advance to next song": "⏭  Avance automático al siguiente tema",
    "over the first bars": "sobre los primeros compases",
    "before the music starts": "antes de que empiece la música",
    "⏸  No pause between songs": "⏸  Sin pausa entre temas",
    "🔁  Start again at the end": "🔁  Volver a empezar al final",
    "🗑  Remove played titles from the list":
        "🗑  Quitar de la lista los títulos reproducidos",
    "A title that ran to its end leaves its list, so the list only\nholds what is still to come. ⏭ or starting another title does\nnot count as played. ↶ Undo brings a title back.\n\nWhile it is on, 🔁 Start again at the end is off: an emptied\nlist has nothing to start again with.":
        "Un título que sonó hasta el final sale de su lista, así la lista\nsolo contiene lo que aún queda. ⏭ o empezar otro título no\ncuenta como reproducido. ↶ Deshacer recupera un título.\n\nMientras está activo, 🔁 Volver a empezar al final queda\ndesactivado: una lista vacía no tiene con qué volver a empezar.",
    "⏹  Stop:":
        "⏹  Parar:",
    "Never":
        "Nunca",
    "After this title":
        "Tras este título",
    "After … titles":
        "Tras … títulos",
    "At …":
        "A las …",
    "Let the music stop by itself: after the title playing now,\nafter a number of titles (the one playing now is the first),\nor with the first title that ends at or after a time of day.\n\nA title is not cut: it plays to its end, then the next one\nwaits on the player for ⏯ — unless an \"At …\" time is set to\nfade it. A ⏭ skip does not count as an end.\n\nSet for this evening only. After a crash or a restart\nthe app offers to set a time again.\n\nNeeds ⏭ auto-advance.":
        "Dejar que la música se detenga sola: tras el título que suena,\ntras un número de títulos (el que suena es el primero)\no con el primer título que termine a una hora o después.\n\nUn título no se corta: suena hasta el final y el siguiente\nespera en el reproductor a ⏯, salvo que una hora «A las …»\nesté puesta en fundido. Saltar con ⏭ no cuenta como final.\n\nSolo para esta noche. Tras un fallo o un reinicio\nla aplicación ofrece volver a poner la hora.\n\nNecesita ⏭ avance automático.",
    "play it to its end":
        "tocarlo hasta el final",
    "fade out at the time":
        "fundido a la hora",
    "hybrid: fade if ≥ 1:30 played":
        "híbrido: fundido si sonó ≥ 1:30",
    "What the title playing at the time does:\n\nPlay it to its end — the first title that ends at or after the\ntime is the last.\nFade out at the time — it fades out the moment the time comes.\nHybrid — it fades if it had played 1:30 by then, a younger\none plays to its end.\n\nA title that starts after the time always plays to its end.\nThis choice is remembered.":
        "Qué hace el título que suena a esa hora:\n\nTocarlo hasta el final — el primer título que termine a esa\nhora o después es el último.\nFundido a la hora — se apaga en cuanto llega la hora.\nHíbrido — se apaga si para entonces sonó 1:30; uno más\nreciente suena hasta el final.\n\nUn título que empieza después de la hora siempre suena hasta el final.\nEsta elección se recuerda.",
    "The first title that ends at or after this time is the last.\nOnly times still to come are offered, on through midnight to about 2.\nDouble-click the time to type any other.":
        "El primer título que termine a esta hora o después es el último.\nSolo se ofrecen horas aún por llegar, pasada la medianoche hasta eso de las 2.\nDoble clic en la hora para escribir otra.",
    "⏹  Stops after this title":
        "⏹  Se detiene tras este título",
    "⏹  Stops after %d titles":
        "⏹  Se detiene tras %d títulos",
    "⏹  Stops at %s":
        "⏹  Se detiene a las %s",
    "⏹  Stopped as planned":
        "⏹  Detenido según lo previsto",
    "⏹ Stopped as planned — ⏯ plays the next title.":
        "⏹ Detenido según lo previsto — ⏯ reproduce el siguiente título.",
    "The evening stopped %d min ago, with %d titles played.":
        "La noche se interrumpió hace %d min, con %d títulos sonados.",
    "Grey them out again? Nothing starts by itself.":
        "¿Volver a mostrarlos en gris? Nada empieza solo.",
    "The music was set to stop at %s.":
        "La música debía detenerse a las %s.",
    "Set this time again? Nothing starts by itself.":
        "¿Volver a poner esta hora? Nada empieza solo.",
    "The music stops at %s again.":
        "La música vuelve a detenerse a las %s.",
    "The %d titles played this evening grey out again.":
        "Los %d títulos sonados esta noche vuelven a verse en gris.",
    "▶ Pick up the evening?":
        "▶ ¿Retomar la noche?",
    "▶  Pick up":
        "▶  Retomar",
    "Start fresh":
        "Empezar de nuevo",
    "▶ Evening picked up — %d titles played.":
        "▶ Noche retomada — %d títulos sonados.",
    "Pause between songs:": "Pausa entre temas:",
    "🔈  Announce next dance": "🔈  Anunciar el siguiente baile",
    "…with heat": "…con grupo",
    "Endless repeat":
        "Repetición sin fin",
    "🔁 This title has a play length of %s, so it would fade out there and start again.\n\nRepeat it at its full length instead?":
        "🔁 Este título tiene una duración de %s, así que se desvanecería ahí y volvería a empezar.\n\n¿Repetirlo mejor con su duración completa?",
    "Full length":
        "Duración completa",
    "Play length %s":
        "Duración %s",
    "Endless repeat is on":
        "La repetición infinita está activada",
    "🔁 This title starts again every time it ends, so the list\n"
    "will not move on to the next one.\n\n"
    "Switch endless repeat off?":
        "🔁 Este tema vuelve a empezar cada vez que termina, así que la lista\n"
        "no pasará al siguiente.\n\n"
        "¿Desactivar la repetición infinita?",
    "🔊  Equalize volume": "🔊  Igualar volumen",
    "🖼  Show artwork":
        "🖼  Mostrar carátula",
    "A cover next to the title on the player card.":
        "Una portada junto al título en la tarjeta del reproductor.",
    "〰  Show waveform":
        "〰  Mostrar forma de onda",
    "The title's waveform in place of the player card's seek bar.":
        "La forma de onda del título en lugar de la barra de posición de la tarjeta del reproductor.",
    "Draw the playing title's waveform in place of the seek bar: quiet\n"
    "passages, the skipped silence, the Paso Doble highlights and\n"
    "where the fade-out of a timed cut begins. Click it to jump.":
        "Dibujar la forma de onda del tema en curso en lugar de la barra de búsqueda: pasajes\n"
        "suaves, el silencio que se salta, las culminaciones del Paso Doble y\n"
        "dónde empieza el fundido de un corte por tiempo. Haz clic para saltar.",
    "The waveform of the title — what has played is blue, all of it\n"
    "red in the final seconds. The broad orange bar is where it plays.\n"
    "Shaded: silence the player skips · thin orange: Paso Doble\n"
    "highlights · red-tinted: the fade-out of a timed cut · gold: the\n"
    "fade-in · green line: where the title starts · golden line: where\n"
    "a final's title faded out into the celebration.\n"
    "Click to jump there.":
        "La forma de onda del tema — lo que ya ha sonado está en azul, todo\n"
        "en rojo en los últimos segundos. La barra naranja ancha marca dónde suena.\n"
        "Sombreado: silencio que el reproductor salta · naranja fino: culminaciones\n"
        "del Paso Doble · tono rojizo: el fundido de un corte por tiempo · dorado:\n"
        "la entrada gradual · línea verde: donde empieza el tema · línea dorada:\n"
        "donde un tema de la final se atenuó hacia la celebración.\n"
        "Haz clic para saltar allí.",
    "▶️  Double-click starts the title": "▶️  El doble clic inicia el tema",
    "Reset the time marker?": "¿Restablecer la marca de tiempo?",
    "A title is playing. “%s” has a time marker at %s.\n"
    "Stop the playing title and start it from where?":
        "Hay un tema sonando. «%s» tiene una marca de tiempo en %s.\n"
        "¿Detener el tema que suena y empezar desde dónde?",
    "At the marker": "En la marca",
    "From the beginning": "Desde el principio",
    "Start from where?": "¿Desde dónde empezar?",
    "You moved the playhead of “%s” to %s.\nStart it from where?": "Has movido el cabezal de «%s» a %s.\n¿Desde dónde empezar?",
    "At %s": "En %s",
    "🎚  TSO pitch to the heat tempo": "🎚  TSO: ajustar al tempo del grupo",
    "↩  Remember where a title stopped": "↩  Recordar dónde se detuvo un tema",
    "☀  Keep the screen awake": "☀  Mantener la pantalla encendida",
    "Show the transport on this screen":
        "Mostrar los controles en esta pantalla",
    "Show the title played before this one": "Mostrar el tema anterior",
    "Show the timetable  ·  T\n"
    "Right-click to edit it":
        "Mostrar el horario  ·  T\n"
        "Clic derecho para editarlo",
    "Close the presenter screen": "Cerrar la pantalla del presentador",
    "Pause / resume\nWhile paused, the 🎶 background pads stay down.":
        "Pausa / continuar\nEn pausa, los 🎶 pads de fondo siguen bajados.",
    "Previous title": "Tema anterior",
    "Play / pause": "Reproducir / pausa",
    "Next title": "Tema siguiente",
    "Position in the title": "Posición en el tema",
    "Over to the break music": "Pasar a la música de pausa",
    "Back 10 s": "Retroceder 10 s",
    "Forward 10 s": "Avanzar 10 s",
    "Extend the pause": "Alargar la pausa",
    "Fade out and hold": "Fundir y detener",
    "Duck the music": "Bajar la música",
    "Waveform": "Forma de onda",
    "Pin the tempo": "Fijar el tempo",
    "Number of titles": "Número de temas",
    "Time of the stop": "Hora de la parada",
    "How the last title ends": "Cómo termina el último tema",
    "Shape of the crossfade": "Forma del fundido cruzado",
    "Screen for the presenter": "Pantalla para la presentación",
    "Time": "Hora",
    "Until": "Hasta",
    "What": "Qué",
    "Note": "Nota",
    "♪ Takt meter": "♪ Medidor de compás",
    "Takt count:": "Compases contados:",
    "Target:": "Objetivo:",
    " Takt/min": " compases/min",
    "Correction needed:": "Corrección necesaria:",
    "Apply": "Aplicar",
    "Apply this correction to the tempo fader.":
        "Aplicar esta corrección al fader de tempo.",
    "Next dances": "Próximos bailes",
    "⌨  Keyboard": "⌨  Teclado",
    "Space": "Espacio",
    "Play / stop the selected song":
        "Reproducir / detener el tema seleccionado",
    "Seek 30 s back / forward while playing":
        "Saltar 30 s atrás / adelante durante la reproducción",
    "Ctrl + R  or  Ctrl + N": "Ctrl + R  o  Ctrl + N",
    "Re-roll (regenerate) the selected song":
        "Volver a elegir (regenerar) el tema seleccionado",
    "Save the focused playlist / wishlist as M3U":
        "Guardar la lista / lista de deseos activa como M3U",
    "Ctrl + Shift + S": "Ctrl + Mayús + S",
    "Save the whole session state (decks, wishlists, layout)":
        "Guardar todo el estado de la sesión (decks, listas de deseos, disposición)",
    "Undo / redo (also Ctrl + Shift + Z)":
        "Deshacer / rehacer (también Ctrl + Mayús + Z)",
    "Ctrl + X  or  Ctrl + W": "Ctrl + X  o  Ctrl + W",
    "Close the active dialog or the preview mini player":
        "Cerrar el diálogo activo o el minirreproductor de escucha previa",
    "Del": "Supr",
    "Remove the selected rows (wishlist) / empty the selected heat slots (deck)":
        "Quitar las filas seleccionadas (lista de deseos) / vaciar los huecos de grupo seleccionados (deck)",
    "Del  with nothing selected": "Supr  sin nada seleccionado",
    "Clear that whole playlist / wishlist (confirmed) — same when every song is selected at once":
        "Vaciar toda esa lista / lista de deseos (con confirmación) — igual cuando todos los temas están seleccionados a la vez",
    "Clear the focused playlist / wishlist (confirmed), wherever the cursor is":
        "Vaciar la lista / lista de deseos activa (con confirmación), esté donde esté el cursor",
    "Ctrl + Shift + Del": "Ctrl + Mayús + Supr",
    "Ctrl + Del": "Ctrl + Supr",
    "Dynamic deck: remove the whole heat under the cursor (on a ↳ backup row: just that backup)":
        "Deck dinámico: quitar todo el grupo bajo el cursor (en una fila de reserva ↳: solo esa reserva)",
    "Dynamic deck or free running order: mark / unmark the selected song(s) for potential replace (❗ orange). Ctrl + 1 does the same, but only while the 🎛 cartwall is hidden — the wall claims that key for its first pad":
        "Deck dinámico u orden libre: marcar / desmarcar los temas seleccionados para un posible reemplazo (❗ naranja). Ctrl + 1 hace lo mismo, pero solo mientras la 🎛 cartwall está oculta — la cartwall reserva esa tecla para su primer pad",
    "F2  in the 📅 tournament tree": "F2  en el árbol 📅 de torneos",
    "Rename the entry under the cursor (Del removes it)":
        "Renombrar la entrada bajo el cursor (Supr la quita)",
    "Ctrl + A  in 🏆 Tournaments": "Ctrl + A  en 🏆 Torneos",
    "Mark every slot of the folder, or every entry of the tree — Del and a drag then take them all":
        "Marcar todas las casillas de la carpeta, o todas las entradas del árbol — Supr y arrastrar se las llevan todas",
    "Click a star in the ★ column": "Clic en una estrella de la columna ★",
    "Rate the title; click the star the rating ends on to clear it":
        "Valorar el tema; clic en la estrella donde termina la valoración para borrarla",
    "Esc  in the 🖥 presenter window": "Esc  en la ventana 🖥 del presentador",
    "This cheat sheet": "Esta chuleta",
    "Nothing found": "No se encontró nada",
    "🔍  Find a key or an action…": "🔍  Buscar una tecla o una acción…",
    "⚙  Settings…  (F12 / Ctrl+Alt+S)": "⚙  Ajustes…  (F12 / Ctrl+Alt+S)",
    "Open ⚙ Settings": "Abrir ⚙ Ajustes",
    "Fullscreen on / off — with date and time in the status bar":
        "Pantalla completa sí / no — con fecha y hora en la barra de estado",
    "🖱  Mouse": "🖱  Ratón",
    "Click a round / dance header": "Clic en una cabecera de ronda / baile",
    "Collapse or expand that section": "Plegar o desplegar esa sección",
    "Double-click a deck title": "Doble clic en el nombre de un deck",
    "Rename the playlist / wishlist": "Renombrar la lista / lista de deseos",
    "▾ / ▸ arrow in a deck header": "Flecha ▾ / ▸ en la cabecera de un deck",
    "Fold the deck to a header tab (click the tab to reopen)":
        "Plegar el deck a una pestaña de cabecera (clic en la pestaña para reabrirlo)",
    "Drag a row": "Arrastrar una fila",
    "Move a song to another slot, deck, wishlist — or drop it into Explorer / UltraMixer":
        "Mover un tema a otro hueco, deck o lista de deseos — o soltarlo en el Explorador / UltraMixer",
    "Drag a dance header": "Arrastrar una cabecera de baile",
    "Reorder the dance columns of a static deck":
        "Reordenar las columnas de baile de un deck estático",
    "Right-click ▸ 🔍 Find a genre": "Clic derecho ▸ 🔍 Buscar un género",
    "Jump to a song by name; or highlight every row of a genre at once":
        "Saltar a un tema por su nombre; o resaltar todas las filas de un "
        "género a la vez",
    "Ctrl + drag onto a filled slot":
        "Ctrl + arrastrar sobre un hueco ocupado",
    "Dynamic deck: replace the song in that slot with the dragged one":
        "Deck dinámico: reemplazar el tema de ese hueco por el arrastrado",
    "Drop a file from outside": "Soltar un archivo desde fuera",
    "Replace a slot / add to a wishlist (.m3u on a deck imports it)":
        "Reemplazar un hueco / añadir a una lista de deseos (un .m3u sobre un deck lo importa)",
    "▶ or Space on a 📚 library row":
        "▶ o Espacio en una fila de la 📚 biblioteca",
    "Preview that track in the mini player":
        "Escuchar ese tema en el minirreproductor",
    "Double-click a 📚 library row":
        "Doble clic en una fila de la 📚 biblioteca",
    "Open the track in your external audio player — when ⚙ Settings → ▶ Player allows it":
        "Abrir el tema en tu reproductor de audio externo — cuando ⚙ Ajustes → ▶ Reproductor lo permita",
    "📂  Double-click on a title in 📚 the library:":
        "📂  Doble clic en un título en 📚 la biblioteca:",
    "📚 Library":
        "📚 Biblioteca",
    "Only for 📚 the library and the 🏆 lists while planning. In ▶ Playing mode a double-click always plays or cues the title.":
        "Solo para 📚 la biblioteca y las listas 🏆 al planificar. En el modo ▶ Reproducir, un doble clic siempre reproduce o prepara el título.",
    "Nothing":
        "Nada",
    "Open external player":
        "Abrir en reproductor externo",
    "What a double-click on a title does in 📚 the library and the 🏆\ntournament lists.\n\nNothing: the title stays as it is; ▶ plays it.\nOpen external player: the program your system plays music with\n(on a Mac, Music) — in the decks and the dialogs too.\nEdit tags: the 🏷 Tags editor, where you choose what Save\nwrites into the file and what stays in the app.\n\nRight-click still offers all of it, and in Playing mode a\ndouble-click always plays or cues the title.":
        "Lo que hace un doble clic en un título en 📚 la biblioteca y las listas\n🏆 de torneo.\n\nNada: el título se queda como está; ▶ lo reproduce.\nAbrir en reproductor externo: el programa con el que tu sistema\nreproduce música (en un Mac, Música) — también en los decks y diálogos.\nEditar etiquetas: el editor 🏷 Etiquetas, donde eliges qué escribe\nGuardar en el archivo y qué se queda en la aplicación.\n\nClic derecho sigue ofreciéndolo todo, y en el modo de reproducción\nun doble clic siempre reproduce o prepara el título.",
    "Edit tags":
        "Editar etiquetas",
    "Album:":
        "Álbum:",
    "Genre:":
        "Género:",
    "▶ / ■ in a row": "▶ / ■ en una fila",
    "Play / stop exactly that song":
        "Reproducir / detener exactamente ese tema",
    "↺ in a row / header": "↺ en una fila / cabecera",
    "Re-roll that song / every song of the dance or round":
        "Volver a elegir ese tema / todos los temas del baile o la ronda",
    "Drop files on a pad": "Soltar archivos sobre un pad",
    "Assign that sample — a multi-select fills the free pads after it (an empty pad can also be clicked to browse)":
        "Asignar ese sample — una selección múltiple llena los pads libres siguientes (también se puede hacer clic en un pad vacío para buscar)",
    "Click a pad": "Clic en un pad",
    "Fire it over the running music; click again to fade it out":
        "Lanzarlo sobre la música en curso; clic de nuevo para hacer un fundido de salida",
    "Fire the first nine pads of the page on screen (works from anywhere while the wall is shown, and takes Ctrl + 1 away from the mark shortcut above)":
        "Lanzar los nueve primeros pads de la página en pantalla (funciona desde cualquier sitio mientras la cartwall está visible, y le quita Ctrl + 1 al atajo de marcar de arriba)",
    "Right-click a pad": "Clic derecho en un pad",
    "🎨 colour straight away, or Settings… for label, volume, its own key, 🔁 endless repeat and whether it ducks the music":
        "🎨 color directamente, o Ajustes… para etiqueta, volumen, su propia tecla, 🔁 repetición infinita y si baja la música",
    "Drag a pad onto another": "Arrastrar un pad sobre otro",
    "Swap the two pads": "Intercambiar los dos pads",
    "Stop every pad (same as ⏹ Stop all)":
        "Detener todos los pads (igual que ⏹ Detener todo)",
    "⚙  Settings…": "⚙  Ajustes…",
    "🎨  Colour": "🎨  Color",
    "🗑  Clear pad": "🗑  Vaciar pad",
    "Wall default": "Por defecto de la cartwall",
    "Grey": "Gris",
    "Green": "Verde",
    "Red": "Rojo",
    "Olive": "Oliva",
    "Purple": "Morado",
    "Amber": "Ámbar",
    "White": "Blanco",
    "📂  Show in Explorer (not saved as a file yet)":
        "📂  Mostrar en el Explorador (aún no guardada como archivo)",
    "Unfold this wishlist": "Desplegar esta lista de deseos",
    "Fold to a tab": "Plegar a una pestaña",
    "🔁  Mark for potential replace\tCtrl+M":
        "🔁  Marcar para posible reemplazo\tCtrl+M",
    "🔁  Unmark (potential replace)\tCtrl+M":
        "🔁  Quitar la marca (posible reemplazo)\tCtrl+M",
    "➕  Create new round": "➕  Crear una ronda nueva",
    "➕  Insert new round after %s":
        "➕  Insertar una ronda nueva después de %s",
    "🗑  Remove %s from this round (keep other dances)":
        "🗑  Quitar %s de esta ronda (los demás bailes se quedan)",
    "🗑  Remove %s from all rounds and heats":
        "🗑  Quitar %s de todas las rondas y grupos",
    "🔒  Back to a planned grid": "🔒  Volver a una cuadrícula planificada",
    "🔒  Switch to static mode": "🔒  Cambiar al modo estático",
    "🔓  Switch to dynamic mode": "🔓  Cambiar al modo dinámico",
    "🧹  Empty this wishlist": "🧹  Vaciar esta lista de deseos",
    "Columns in every playlist": "Columnas en cada lista",
    "Columns in every wishlist": "Columnas en cada lista de deseos",
    "Columns in every party list": "Columnas en cada lista de fiesta",
    "Σ  %d song": "Σ  %d tema",
    "Σ  %d songs": "Σ  %d temas",
    "other": "otro",
    "✦new": "✦nuevo",
    "new": "nuevo",
    "Round": "Ronda",
    "Female": "Femenino",
    "Male": "Masculino",
    "Mixed": "Mixto",
    # ── 🎙 the voice line under 🔈 Announce next dance ──
    "🎙  Announcement voice:": "🎙  Voz de los anuncios:",
    "The voice, the heat number and whether the dance is\nnamed over the music or before it are set in\n⚙ Settings → ▶ Player.":
        "La voz, el número de grupo y si el baile se nombra sobre la música\no antes de ella se ajustan en\n⚙ Ajustes → ▶ Reproductor.",
    "Female voice": "Voz femenina",
    "Male voice": "Voz masculina",
    "Mixed voices": "Voces mixtas",
    "with heat": "con grupo",
    "heat only": "solo el grupo",
    "Only the heat is announced": "Solo se anuncia el grupo",
    "The announcement is set to say only the heat (“Heat 1”),\nnot the dance.\n\nWhat should it say?": "El anuncio está configurado para decir solo el grupo («Grupo 1»),\nno el baile.\n\n¿Qué debe anunciar?",
    "Only the dance": "Solo el baile",
    "Dance with heat": "Baile con grupo",
    "Only the heat": "Solo el grupo",
    "🔢  Only the heat, not the dance (practice)": "🔢  Solo el grupo, no el baile (entrenamiento)",
    "On: every call says just “Heat 1”, without “Next dance” and\n"
    "without the dance, whatever the two boxes above say.\n"
    "Where there is no heat to call (or one past 8, which was never\n"
    "recorded), the dance is called as usual.":
        "Activado: cada anuncio dice solo “Grupo 1”, sin “Siguiente baile” y\n"
        "sin el baile, digan lo que digan las dos casillas de arriba.\n"
        "Donde no hay grupo que anunciar (o uno por encima de 8, que nunca se\n"
        "grabó), el baile se anuncia como siempre.",
    "📣  Say “Next dance” before the dance": "📣  Decir “Siguiente baile” antes del baile",
    "On: the pause announces “Next dance: Rumba”.\n"
    "Off: just “Rumba” (with the heat number, if that is on).\n"
    "\n"
    "A dance named as its music starts is always said without it.":
        "Sí: la pausa anuncia «Siguiente baile: Rumba».\n"
        "No: solo «Rumba» (con el número de grupo, si está activado).\n"
        "\n"
        "Un baile nombrado al empezar su música siempre se dice sin ello.",
    "🗣  Dance is named:": "🗣  El baile se nombra:",
    "over the music": "sobre la música",
    "before the music": "antes de la música",
    "🎉  Party check": "🎉  Revisión de fiesta",
    "Check the party list — rounds, the late WW / PD rules,\n"
    "duplicates, takt and over-long titles.":
        "Revisar la lista de fiesta — rondas, las reglas «vals vienés tarde» / «Paso Doble tarde»,\n"
        "duplicados, compás y títulos demasiado largos.",
    "Party list": "Lista de fiesta",
    "Undo": "Deshacer",
    "Redo": "Rehacer",
    "Search the transcribed lyrics too": "Buscar también en las letras transcritas",
    "Collapse every folder": "Contraer todas las carpetas",
    "Open every folder": "Abrir todas las carpetas",
    "Shuffle the party list": "Mezclar la lista de fiesta",
    "Check the party list": "Revisar la lista de fiesta",
    "Fold the panel to its header": "Plegar el panel a su cabecera",
    "Back to the automatic party list": "Volver a la lista de fiesta automática",
    "Edit the party list by hand": "Editar la lista de fiesta a mano",
    "Fold this playlist to a tab": "Plegar esta lista en una pestaña",
    "Fold the library and the tournaments away": "Plegar la biblioteca y los torneos",
    "Fold the panel on the left away": "Plegar el panel de la izquierda",
    "Forget this title's highlights": "Olvidar los clímax de este título",
    "Pick the closing song": "Elegir la canción de cierre",
    "The evening's running order": "El programa de la velada",
    "Guest requests": "Peticiones de invitados",
    "Relaxed": "Tranquilo",
    "Reset the tempo": "Restablecer el tempo",
    "Tempo check and equalizer": "Control de tempo y ecualizador",
    "🎉 <b>%s</b> — %d titles, 1 finding":
        "🎉 <b>%s</b> — %d títulos, 1 hallazgo",
    "🎉 <b>%s</b> — %d titles, %d findings":
        "🎉 <b>%s</b> — %d títulos, %d hallazgos",
    "✅  Nothing to report — the list reads like one the party builder would have made.":
        "✅  Nada que señalar — la lista parece una que habría hecho el generador de fiestas.",
    "↻  Check again": "↻  Revisar de nuevo",
    "🔁 Rounds": "🔁 Rondas",
    "⏳ Spacing": "⏳ Distancias",
    "👯 Duplicates": "👯 Duplicados",
    "⏱ Length": "⏱ Duración",
    "row %d": "fila %d",
    "Standard rounds": "Rondas de Standard",
    "Latin rounds": "Rondas latinas",
    "Social rounds": "Rondas sociales",
    "“%s” is %d title long, not %d — from ":
        "«%s» tiene %d título, no %d — desde ",
    "“%s” is %d titles long, not %d — from ":
        "«%s» tiene %d títulos, no %d — desde ",
    "a round": "una ronda",
    "the Samba plays two %s running, the second at ":
        "la Samba suena en dos %s seguidas, la segunda en ",
    "“%s” opens the section with %s, not %s — from ":
        "«%s» abre la sección con %s, no con %s — desde ",
    "nothing": "nada",
    "two %s run back to back — “%s” starts at ":
        "dos %s seguidas — «%s» empieza en ",
    ", with no round of the other section between them.":
        ", sin una ronda de la otra sección entre ellas.",
    "the %s never plays — %d %s and not one of them.":
        "el %s no suena nunca — %d %s y en ninguna.",
    "the %s sits out %d %s running, from ":
        "el %s descansa %d %s seguidas, desde ",
    "the Wiener Walzer opens the evening at ":
        "el Wiener Walzer abre la velada en ",
    " — “late WW” holds it back until %d titles have played.":
        " — «vals vienés tarde» lo retiene hasta que hayan sonado %d títulos.",
    "a Paso Doble plays at ": "un Paso Doble suena en ",
    " — “late PD” holds the first one back until %d titles have played.":
        " — «Paso Doble tarde» retiene el primero hasta que hayan sonado %d títulos.",
    "two Paso Dobles sit %d Latin round apart, the second at ":
        "dos Paso Dobles están a %d ronda latina de distancia, el segundo en ",
    "two Paso Dobles sit %d Latin rounds apart, the second at ":
        "dos Paso Dobles están a %d rondas latinas de distancia, el segundo en ",
    " — the rule is %d.": " — la regla dice %d.",
    "“%s” plays %d times, at ": "«%s» suena %d veces, en ",
    "“%s” and “%s” look like the same song, at ":
        "«%s» y «%s» parecen el mismo tema, en ",
    "“%s” is a %s at T%d, outside T%d–T%d — ":
        "«%s» es un %s a T%d, fuera de T%d–T%d — ",
    "“%s” runs %d:%02d, past %d:%02d — ":
        "«%s» dura %d:%02d, más de %d:%02d — ",
    "Class %s": "Clase %s",
    "★ Rarely (1–%d)": "★ Pocas veces (1–%d)",
    "★ Proven (≥%d)": "★ Probado (≥%d)",
    "Filter by how the track was used so far:\n"
    "✦ never — in none of your playlists\n"
    "★ rarely / proven — in 1–%d vs. %d+ of them\n"
    "📅 not since — played, but the newest playlist\n"
    "carrying it is that old (the year comes from the\n"
    "playlist's path; undated lists don't count as old).":
        "Filtrar según cómo se ha usado el tema hasta ahora:\n"
        "✦ nunca — en ninguna de tus listas\n"
        "★ pocas veces / probado — en 1–%d frente a %d+ de ellas\n"
        "📅 no desde — sonó, pero la lista más reciente\n"
        "que lo lleva es así de antigua (el año sale de la\n"
        "ruta de la lista; las listas sin fecha no cuentan como antiguas).",
    "🎄 Seasonal / Christmas": "🎄 Temporada / Navidad",
    "🎺 Anthems": "🎺 Himnos",
    "🎶 Background / non-dance": "🎶 Fondo / no bailable",
    "⏱️ Wrong tempo / not tournament": "⏱️ Tempo incorrecto / no de torneo",
    "👥 Duplicates / raw versions": "👥 Duplicados / versiones en bruto",
    # The deck/library column with the cleaned-up file name.
    "Filename": "Nombre de archivo",
    # …and the one with the ID3 album tag.
    "Album": "Álbum",
    # ⚙ Settings → 🔊 Sound: an output per source.
    "<b>🔈 Outputs</b> — where each part of the evening is heard:":
        "<b>🔈 Salidas</b> — dónde se oye cada parte de la velada:",
    "🎵  Music:":
        "🎵  Música:",
    "🔈  Announcements:":
        "🔈  Anuncios:",
    "🔈 Announcements": "🔈 Anuncios",
    "System default (follows the OS)":
        "Predeterminado del sistema (sigue al sistema)",
    "Same as the music":
        "Igual que la música",
    'Every output the operating system lists can be chosen. On a sound card\nwith several outputs, each pair that shows up as a device of its own\n("Out 3/4" next to "Out 1/2") can take a source of its own. A card\nlisted as ONE multichannel device offers its further pairs as\n"— Out 3/4" entries. There the app makes the music\'s tempo\nitself (⏩ Tempo): the pitch stays.\n\nA card that is not plugged in plays on the system default until it is back.':
        'Se puede elegir cualquier salida que muestre el sistema operativo. En una\ntarjeta de sonido con varias salidas, cada par que aparece como dispositivo\npropio ("Out 3/4" junto a "Out 1/2") puede llevar su propia fuente. Una\ntarjeta que aparece como UN dispositivo multicanal ofrece sus otros pares\ncomo entradas "— Out 3/4". Ahí la aplicación hace el tempo de la\nmúsica por sí misma (⏩ Tempo): el tono se mantiene.\n\nUna tarjeta no conectada suena en el predeterminado del sistema hasta que vuelva.',
    '🔀 A card listed as one multichannel device offers its further outputs ("— Out 3/4") to every source. There the app makes the music\'s tempo itself, with the stretch chosen under ⏩ Tempo: the pitch stays, at a little more CPU than on a whole output.':
        '🔀 Una tarjeta que aparece como un único dispositivo multicanal ofrece sus otras salidas ("— Out 3/4") a todas las fuentes. Ahí la aplicación hace el tempo de la música por sí misma, con el estiramiento elegido en ⏩ Tempo: el tono se mantiene, con un poco más de CPU que en una salida completa.',
    "Music on a channel pair":
        "Música en un par de canales",
    'On %s the app makes the tempo itself, with the stretch chosen under ⏩ Tempo: the pitch stays, at a little more CPU than on a whole output.\n\nPlay the music on this pair anyway?':
        'En %s la aplicación hace el tempo por sí misma, con el estiramiento elegido en ⏩ Tempo: el tono se mantiene, con un poco más de CPU que en una salida completa.\n\n¿Reproducir la música en este par de todos modos?',
    "⚠  %s (not connected)":
        "⚠  %s (no conectado)",
    "The music plays on %s — click for the sound settings.":
        "La música suena en %s — clic para los ajustes de sonido.",
    "⏹ Stop all music":
        "⏹ Parar toda la música",
    "Cuts the music, every pad and the pre-listen at once, without a fade.":
        "Corta la música, cada pad y la preescucha al instante, sin fundido.",
    "🔈 %s is not connected — playing on the system default until it is back.":
        "🔈 %s no está conectado — suena en el predeterminado del sistema hasta que vuelva.",
    "🔈 %s was unplugged — the music has stopped. ▶ plays on the system default until it is back.":
        "🔈 %s se ha desconectado — la música se ha detenido. ▶ suena en el predeterminado del sistema hasta que vuelva.",
    "🔈 %s refused the channel pair or the equalizer — playing on the whole device without them.":
        "🔈 %s rechazó el par de canales o el ecualizador — suena en todo el dispositivo sin ellos.",
    # ⚙ Settings → 🔊 Sound: 🎧 pre-listen.
    "🎧  Pre-listen:":
        "🎧  Preescucha:",
    "▶ in the library pane, the 🏆 pane, the Similar window and the\n"
    "event plan plays here, with a mini player of its own, and the\n"
    "music keeps running. Refused while it is the output the music\n"
    "plays on, unless it is the only output. \"Same as the music\": they\n"
    "play on the music's player.":
        "▶ en el panel de biblioteca, el panel 🏆, la ventana de pistas similares\n"
        "y el plan del evento suena aquí, con un minirreproductor propio, y la\n"
        "música sigue. Se rechaza mientras sea la salida de la música,\n"
        "salvo que sea la única.\n"
        "«Igual que la música»: suenan en el reproductor de la música.",
    "🎧 The pre-listen output is not connected, and the system default is the music's own output.":
        "🎧 La salida de preescucha no está conectada y la salida predeterminada del sistema es la de la música.",
    "🎧 Pre-listen refused — its output is the one the music plays on. Choose another in ⚙ Settings.":
        "🎧 Preescucha rechazada — su salida es la de la música. Elige otra en ⚙ Ajustes.",
    # ⌨ Desk keys: the dialog, the volume steps and the F1 sheet.
    "🔼  Music volume up":
        "🔼  Subir el volumen de la música",
    "🔽  Music volume down":
        "🔽  Bajar el volumen de la música",
    "🎛  Cartwall volume (fader or knob)":
        "🎛  Volumen del cartwall (fader o potenciómetro)",
    "🔼  Cartwall volume up":
        "🔼  Subir el volumen del cartwall",
    "🔽  Cartwall volume down":
        "🔽  Bajar el volumen del cartwall",
    "◀  Previous cartwall page":
        "◀  Página anterior del cartwall",
    "▶  Next cartwall page":
        "▶  Página siguiente del cartwall",
    "Cartwall volume — every pad, apart from the music volume.\n"
    "Also on a controller fader and the desk keys (⌨).":
        "Volumen del cartwall — todos los pads, aparte del volumen de la música.\n"
        "También con un fader del controlador y las teclas de mesa (⌨).",
    "🎚  Tempo / pitch (fader or knob)":
        "🎚  Tempo / pitch (fader o potenciómetro)",
    "⏫  Tempo up":
        "⏫  Subir el tempo",
    "⏬  Tempo down":
        "⏬  Bajar el tempo",
    "🎯  Tempo back to ±0 %":
        "🎯  Tempo de vuelta a ±0 %",
    '📌  Pin the tempo on / off':
        '📌  Fijar el tempo sí / no',
    'TSO  Equalize the heat tempo on / off':
        'TSO  Igualar el tempo del grupo sí / no',
    "🎚  Music EQ: bass (knob)":
        "🎚  EQ de la música: graves (mando)",
    "🎚  Music EQ: low mid (knob)":
        "🎚  EQ de la música: medios graves (mando)",
    "🎚  Music EQ: presence (knob)":
        "🎚  EQ de la música: presencia (mando)",
    "🎚  Music EQ: treble (knob)":
        "🎚  EQ de la música: agudos (mando)",
    "🎚  The music EQ is off: switch it on in the 🎚 card first.":
        "🎚  El EQ de la música está apagado: actívalo primero en la tarjeta 🎚.",
    "⌨  Keys":
        "⌨  Teclas",
    "Keys: the pads' and the desk's, in one window":
        "Teclas: las de los pads y las de la mesa, en una sola ventana",
    "⌨  Desk keys":
        "⌨  Teclas de la mesa",
    "⌨  Keys…":
        "⌨  Teclas…",
    "The player's actions on the keyboard, from anywhere in the window — the same ones the 📱 phone and a 🎛 controller run.":
        "Las acciones del reproductor en el teclado, desde cualquier parte de la ventana — las mismas que ejecutan el 📱 móvil y un 🎛 controlador.",
    "💡 A Stream Deck or a macro keypad can send F13–F24: no keyboard has them, so they never clash. A MIDI pad goes through 🎛 Controller instead (on Windows via loopMIDI).":
        "💡 Un Stream Deck o un teclado de macros puede enviar F13–F24: ningún teclado las tiene, así que nunca chocan. Un pad MIDI va por 🎛 Controlador (en Windows con loopMIDI).",
    "↺  Restore defaults":
        "↺  Restablecer valores predeterminados",
    "⚠ moved to %s": "⚠ movido a %s",
    "⚠ The app uses this key":
        "⚠ La app usa esta tecla",
    "Remove this key": "Quitar esta tecla",
    "Another key for this action": "Otra tecla para esta acción",
    "⚠ Also on %s — that one keeps it":
        "⚠ También en %s — esa la conserva",
    "Ctrl + Shift + →":
        "Ctrl + Mayús + →",
    "Ctrl + Shift + ←":
        "Ctrl + Mayús + ←",
    "Ctrl + Shift + P":
        "Ctrl + Mayús + P",
    "Ctrl + Shift + F":
        "Ctrl + Mayús + F",
    "Ctrl + Shift + H":
        "Ctrl + Mayús + H",
    "Ctrl + Shift + D":
        "Ctrl + Mayús + D",
    "Ctrl + Shift + A":
        "Ctrl + Mayús + A",
    "Ctrl + Shift + G":
        "Ctrl + Mayús + G",
    "Alt + PgUp":
        "Alt + RePág",
    "Alt + PgDown":
        "Alt + AvPág",
    "Ctrl + Shift + K":
        "Ctrl + Mayús + K",
    "Ctrl + Shift + B":
        "Ctrl + Mayús + B",
    "Ctrl + Shift + J":
        "Ctrl + Mayús + J",
    "Ctrl + Shift + L":
        "Ctrl + Mayús + L",
    "Ctrl + Shift + O":
        "Ctrl + Mayús + O",
    "Ctrl + Shift + U":
        "Ctrl + Mayús + U",
    "Ctrl + Shift + V":
        "Ctrl + Mayús + V",
    "Ctrl + Shift + I":
        "Ctrl + Mayús + I",
    "Ctrl + Shift + T":
        "Ctrl + Mayús + T",
    "Ctrl + Shift + W":
        "Ctrl + Mayús + W",
    "Ctrl + Shift + ↑":
        "Ctrl + Mayús + ↑",
    "Ctrl + Shift + ↓":
        "Ctrl + Mayús + ↓",
    "Ctrl + Shift + PgUp":
        "Ctrl + Mayús + RePág",
    "Ctrl + Shift + PgDown":
        "Ctrl + Mayús + AvPág",
    "Ctrl + Shift + Home":
        "Ctrl + Mayús + Inicio",
    "Ctrl + Shift + X":
        "Ctrl + Mayús + X",
    "Shift + Esc":
        "Mayús + Esc",
    "Shift":
        "Mayús",
    "🏷 No class": "🏷 Sin clase",
    "🏷  Leave titles without a class out of generated playlists":
        "🏷  Dejar fuera de las listas generadas los temas sin clase",
    "Competition titles whose comment carries no class tag are listed\n"
    "under the '🏷 No class' library category either way. Ticked, they\n"
    "also stay out of the generated playlists, the warm-up and the AI search.":
        "Los temas de competición sin etiqueta de clase en el comentario aparecen\n"
        "siempre en la categoría '🏷 Sin clase' de la biblioteca. Si se marca, también\n"
        "quedan fuera de las listas generadas, el calentamiento y la búsqueda con IA.",
    "🏷 Only with a class": "🏷 Solo con clase",
    "Hide competition titles without a class tag — the class filter\n"
    "shows those for every class.":
        "Ocultar temas de competición sin etiqueta de clase — el filtro\n"
        "de clase los muestra en todas las clases.",
    "(%d/%d tracks)": "(%d/%d temas)",
    "▶  Play": "▶  Reproducir",
    "⏱  Length": "⏱  Duración",
    "★  Rating": "★  Valoración",
    "Class tags from the MP3 comment field":
        "Etiquetas de clase del campo de comentario del MP3",
    "Newest playlist carrying this track":
        "La lista más reciente que lleva este tema",
    "Never played": "Nunca sonó",
    "Played, but none of those playlists is dated":
        "Sonó, pero ninguna de esas listas tiene fecha",
    "⚡ Light — librosa/ffmpeg, works in every install (lite build)":
        "⚡ Ligero — librosa/ffmpeg, funciona en cualquier instalación (versión lite)",
    "⚡ Light — ffmpeg, works in every install (player build)":
        "⚡ Ligero — ffmpeg, funciona en cualquier instalación (versión reproductor)",
    "🔬  Analyze audio (timbre) — %d files to do":
        "🔬  Analizar audio (timbre) — faltan %d archivos",
    "🔬  Re-analyze audio (timbre)  ✓ all cached":
        "🔬  Volver a analizar audio (timbre)  ✓ todo en caché",
    "🎚️  librosa indexed": "🎚️  librosa indexado",
    "🎼  Chroma indexed": "🎼  Chroma indexado",
    "📊  Loudness measured": "📊  Sonoridad medida",
    "🐂  PD highlights detected": "🐂  Culminaciones de PD detectadas",
    "🔇  Silences probed": "🔇  Silencios comprobados",
    "🧠  MERT indexed": "🧠  MERT indexado",
    "🧠  MERT 'sounds-alike' index": "🧠  Índice MERT «suena parecido»",
    "🎙️  Analyze vocals (Demucs)…": "🎙️  Analizar voces (Demucs)…",
    "  – not installed": "  – no instalado",
    "The values a heat is run with — pressed to get back to them after a party list has pulled the panel somewhere else.":
        "Los valores con los que suena un grupo — púlsalo para recuperarlos después de que una lista de fiesta haya llevado el panel a otra parte.",
    "Applied by itself as soon as you play from the 🤸 Practice / party list, and switched back when a tournament deck takes over.":
        "Se aplica solo en cuanto reproduces desde la lista 🤸 Práctica / de fiesta, y vuelve atrás cuando un deck de torneo toma el relevo.",
    "An onboard sound card un-mutes its output stage the moment an app\n"
    "opens it, and the amplifier carries that hiss across the hall — you\n"
    "hear it start with the app and stop when it closes, whether or not\n"
    "anything is playing.\n"
    "\n"
    "Handing the device back after %.0f s of silence takes it away. The cost is the soft click the card makes re-opening it\n"
    "for the next title, so only switch this on if you hear the hiss.":
        "Una tarjeta de sonido integrada quita el silencio de su etapa de salida en el momento\n"
        "en que una aplicación la abre, y el amplificador lleva ese siseo por toda la sala — lo\n"
        "oyes empezar con la aplicación y parar cuando se cierra, suene algo o no.\n"
        "\n"
        "Devolver el dispositivo tras %.0f s de silencio lo elimina. El precio es el leve clic que hace la tarjeta al reabrirse\n"
        "para el siguiente título, así que actívalo solo si oyes el siseo.",
    "⚠️  Not read — %s": "⚠️  No leído — %s",
    "🧹  Removed %d title already in another playlist":
        "🧹  Quitado %d título que ya estaba en otra lista",
    "🧹  Removed %d titles already in another playlist":
        "🧹  Quitados %d títulos que ya estaban en otra lista",
    "🔁  Replaced %d duplicate": "🔁  Reemplazado %d duplicado",
    "🔁  Replaced %d duplicates": "🔁  Reemplazados %d duplicados",
    "⚠  %d duplicate was no longer in its playlist — left as it is":
        "⚠  %d duplicado ya no estaba en su lista — se deja como está",
    "⚠  %d duplicates were no longer in their playlist — left as they are":
        "⚠  %d duplicados ya no estaban en su lista — se dejan como están",
    "💾  Saved → %s": "💾  Guardado → %s",
    "💾  Saved %d competition playlist(s)":
        "💾  Guardadas %d lista(s) de competición",
    "📅  Planned %d competition(s) into %d deck(s)":
        "📅  Planificada(s) %d competición(es) en %d deck(s)",
    "📂  Added %d track(s) from %d file(s)":
        "📂  Añadido(s) %d tema(s) de %d archivo(s)",
    "📂  Imported %d playlists into %d free slot(s)":
        "📂  Importadas %d listas en %d hueco(s) libre(s)",
    "this playlist":
        "esta lista",
    "You picked %d playlist files.\n\nYes: %s goes into %s and the others into the playlists after it, one each. A playlist that holds tracks asks before it is replaced; kept, it passes its file on to the next one.\n\nNo: only %s is imported, into %s.":
        "Has elegido %d archivos de lista.\n\nSí: %s va a %s y los demás a las listas siguientes, uno en cada una. Una lista que ya tiene pistas pregunta antes de ser reemplazada; si la conservas, pasa su archivo a la siguiente.\n\nNo: solo se importa %s, en %s.",
    "No playlist left for %d file(s), not imported:\n\n%s":
        "No queda lista para %d archivo(s), no importados:\n\n%s",
    "📂  Imported %d playlist file(s)":
        "📂  %d archivo(s) de lista importado(s)",
    "%d extra final-round track(s) kept as backups (stacked under their dance)":
        "%d tema(s) extra de la final guardado(s) como reserva (apilados bajo su baile)",
    "%s line(s) name a file the list already had (imported again, not skipped)":
        "%s línea(s) nombran un archivo que la lista ya tenía (importado de nuevo, no omitido)",
    "%s file(s) not found on disk":
        "%s archivo(s) no encontrado(s) en el disco",
    "%s track(s) with no recognizable dance (skipped)":
        "%s tema(s) sin baile reconocible (omitidos)",
    "%s track(s) left out — no round/dance column to put them in":
        "%s tema(s) omitido(s) — no hay columna de ronda/baile donde ponerlos",
    "%s of %s songs": "%s de %s temas",
    "%s songs": "%s temas",
    "📂 Imported %s · %d round(s) · %d dance(s) (markers)":
        "📂 Importado %s · %d ronda(s) · %d baile(s) (marcadores)",
    "📂 Imported %s · %d round(s) · %d dance(s) (auto-detected)":
        "📂 Importado %s · %d ronda(s) · %d baile(s) (detectado automáticamente)",
    "📂 Imported %s · %d round(s)": "📂 Importado %s · %d ronda(s)",
    "⚠ %d row(s) marked red — play-length / takt issues (hover a red title for details)":
        "⚠ %d fila(s) marcada(s) en rojo — problemas de duración / compás (pasa el ratón por un título rojo para ver los detalles)",
    "🏷  %s is not on disk any more": "🏷  %s ya no está en el disco",
    "🏷  Couldn't re-read %s: %s": "🏷  No se pudo volver a leer %s: %s",
    "★  Couldn't store the rating: %s":
        "★  No se pudo guardar la valoración: %s",
    "🏷  Couldn't store the tags: %s":
        "🏷  No se pudieron guardar las etiquetas: %s",
    "🏷  Custom was not mapped — the tags are still being read. Try again in a moment.":
        "🏷  Custom no se asignó — las etiquetas aún se están leyendo. Inténtalo de nuevo en un momento.",
    "🏷  Edit tags…": "🏷  Editar etiquetas…",
    "🏷  Edit tags of %d tracks…": "🏷  Editar etiquetas de %d temas…",
    "%d tracks — a field they differ in is kept per track until you change it.":
        "%d temas — un campo en el que difieren se mantiene por tema hasta que lo cambies.",
    "keep (differs per track)": "mantener (distinto en cada tema)",
    "no stars": "sin estrellas",
    "Stars:": "Estrellas:",
    "Classes:": "Clases:",
    "None ticked = suits every class.":
        "Ninguna marcada = vale para todas las clases.",
    "Instrumental (no vocals)": "Instrumental (sin voz)",
    "differs per track — typing here replaces them all":
        "distinto en cada tema — escribir aquí los reemplaza todos",
    "e.g. classic, vocal_f": "p. ej. classic, vocal_f",
    "Markers:": "Marcadores:",
    "Add this marker, or take it out again":
        "Añadir este marcador, o quitarlo de nuevo",
    "↺  Back to the file's tags": "↺  Volver a las etiquetas del archivo",
    "Forget every change made here in the app — stars, classes,\n"
    "instrumental, markers and Custom read from the MP3 again.":
        "Olvidar todos los cambios hechos aquí en la aplicación — estrellas, clases,\n"
        "instrumental, marcadores y Custom se vuelven a leer del MP3.",
    "Filled from the MP3 tag %s. What is typed here wins over it.":
        "Rellenado desde la etiqueta MP3 %s. Lo que se escribe aquí tiene prioridad.",
    "Kept in the app only. Right-click a column header to fill it from an MP3 tag.":
        "Guardado solo en la aplicación. Clic derecho en la cabecera de una columna para rellenarla desde una etiqueta MP3.",
    "Changed in the Custom field on the first tab":
        "Se cambia en el campo Custom de la primera pestaña",
    "Map Custom to an MP3 tag…": "Asignar Custom a una etiqueta MP3…",
    "🏷  Custom field": "🏷  Campo Custom",
    "🏷  Fill Custom from this tag": "🏷  Rellenar Custom desde esta etiqueta",
    "In none of the %d sampled MP3s": "En ninguno de los %d MP3 muestreados",
    "The old tag's comment is read only: a value typed in the app stays in the app.":
        "El comentario de la etiqueta antigua es de solo lectura: un valor escrito en la app se queda en la app.",
    "In %d of %d sampled MP3s, e.g. “%s”":
        "En %d de %d MP3 muestreados, p. ej. «%s»",
    "The Custom column shows this tag of each MP3. A value typed in the 🏷 editor wins over it, and on Save it can be written into it.":
        "La columna Custom muestra esta etiqueta de cada MP3. Un valor escrito en el editor 🏷 tiene prioridad y al guardar se puede escribir en ella.",
    "In the app only": "Solo en la aplicación",
    "Frame:": "Marco:",
    "Description:": "Descripción:",
    "e.g. ultramixer_last_played": "p. ej. ultramixer_last_played",
    "Custom — a free field per track, typed in the 🏷 editor.\n"
    "Right-click the header to fill it from an MP3 tag.":
        "Custom — un campo libre por tema, escrito en el editor 🏷.\n"
        "Clic derecho en la cabecera para rellenarlo desde una etiqueta MP3.",
    "Custom goes into the tag it is mapped to.":
        "Custom va a la etiqueta a la que está asignado.",
    "Extended tags": "Etiquetas ampliadas",
    "Every frame of the MP3, written straight into the file on Save. The fields of the form on the first tab are changed there.":
        "Cada marco del MP3, escrito directamente en el archivo al guardar. Los campos del formulario de la primera pestaña se cambian allí.",
    "Changed in the form on the first tab":
        "Se cambia en el formulario de la primera pestaña",
    "In the MP3 file": "En el archivo MP3",
    "In the app": "En la aplicación",
    "In the app's database": "En la base de datos de la aplicación",
    "Kept in the app only — the file itself is not changed.":
        "Solo se guarda en la aplicación — el archivo en sí no cambia.",
    "Only for MP3 files on disk": "Solo para archivos MP3 en el disco",
    "Covers differ": "Las carátulas difieren",
    "Cover can't be shown": "La carátula no se puede mostrar",
    "No cover": "Sin carátula",
    "< keep >": "< mantener >",
    "< blank >": "< vacío >",
    "Title:": "Título:",
    "Artist:": "Artista:",
    "Year:": "Año:",
    "Track:": "Pista:",
    "Comment:": "Comentario:",
    "Album artist:": "Artista del álbum:",
    "Composer:": "Compositor:",
    "Disc number:": "Número de disco:",
    "Description": "Descripción",
    "Value": "Valor",
    "➕  Add field": "➕  Añadir campo",
    "Only for an MP3 file on disk": "Solo para un archivo MP3 en el disco",
    "🏷  Reading the tags of %d titles…": "🏷  Leyendo las etiquetas de %d títulos…",
    "🏷  Writing the tags…": "🏷  Escribiendo las etiquetas…",
    "🏷  Stopped after %d of %d titles. The others are unchanged.":
        "🏷  Detenido tras %d de %d títulos. Los demás no han cambiado.",
    "Couldn't read the MP3 tags: %s":
        "No se pudieron leer las etiquetas MP3: %s",
    "Can only be removed, not edited here":
        "Aquí solo se puede quitar, no editar",
    "🏷  %s is in the player — stop it to write its MP3 tags":
        "🏷  %s está en el reproductor — detenlo para escribir sus etiquetas MP3",
    "🏷  Couldn't write the MP3 tags: %s":
        "🏷  No se pudieron escribir las etiquetas MP3: %s",
    "🏷  Tags":
        "🏷  Etiquetas",
    "🏷  Tags of %d tracks":
        "🏷  Etiquetas de %d temas",
    "Also write these into the MP3 file":
        "Escribir también en el archivo MP3",
    "Stars go into the Windows rating; classes, instrumental and markers into the comment, where other programs see them too. Unticked, they stay in the app only.":
        "Las estrellas van a la valoración de Windows; las clases, instrumental y marcadores al comentario, donde otros programas también los ven. Sin marcar, se quedan solo en la aplicación.",
    "stars": "estrellas",
    "custom": "Custom",
    "Custom text": "Texto propio",
    "Comment": "Comentario",
    "Plays": "Veces",
    "Reset the play counters": "Poner a cero los contadores de reproducción",
    "How often the title has played in the last 24 hours, in any list\n"
    "Right-click the header to reset the counters":
        "Cuántas veces ha sonado el título en las últimas 24 horas, desde cualquier lista\n"
        "Clic derecho en la cabecera para poner los contadores a cero",
    "Custom link": "Enlace propio",
    "Rating": "Valoración",
    "Picture": "Imagen",
    "Private data": "Datos privados",
    "Embedded object": "Objeto incrustado",
    "CD identifier": "Identificador de CD",
    "Unique file id": "Id. único de archivo",
    "Lyrics": "Letra",
    "Play count": "Contador de reproducciones",
    "Volume adjustment": "Ajuste de volumen",
    "Grouping": "Agrupación",
    "Subtitle": "Subtítulo",
    "Album artist": "Artista del álbum",
    "Conductor": "Director",
    "Remixed by": "Remezclado por",
    "Key": "Tonalidad",
    "Composer": "Compositor",
    "Lyricist": "Letrista",
    "Track number": "Número de pista",
    "Disc number": "Número de disco",
    "Year": "Año",
    "Recording date": "Fecha de grabación",
    "Publisher": "Editorial",
    "Language": "Idioma",
    "Length (ms)": "Duración (ms)",
    "Encoded by": "Codificado por",
    "Encoder settings": "Ajustes del codificador",
    "Media type": "Tipo de medio",
    "Grouping (iTunes)": "Agrupación (iTunes)",
    "Comment of the old tag": "Comentario de la etiqueta antigua",
    "🏷  %s: tags unchanged": "🏷  %s: etiquetas sin cambios",
    "⚠  Track no longer in any open deck":
        "⚠  El tema ya no está en ningún deck abierto",
    "🗑  Removed “%s” from 1 slot — Ctrl+Z undoes":
        "🗑  Quitado «%s» de 1 hueco — Ctrl+Z lo deshace",
    "🗑  Removed “%s” from %d slots — Ctrl+Z undoes":
        "🗑  Quitado «%s» de %d huecos — Ctrl+Z lo deshace",
    "↺  Replaced “%s” with “%s” in 1 slot — Ctrl+Z undoes":
        "↺  Reemplazado «%s» por «%s» en 1 hueco — Ctrl+Z lo deshace",
    "↺  Replaced “%s” with “%s” in %d slots — Ctrl+Z undoes":
        "↺  Reemplazado «%s» por «%s» en %d huecos — Ctrl+Z lo deshace",
    "🧭  Fixed %d track path": "🧭  Corregida %d ruta de tema",
    "🧭  Fixed %d track paths": "🧭  Corregidas %d rutas de temas",
    "🧭  Moved %d track onto the Reference path":
        "🧭  Movido %d tema a la ruta de referencia",
    "🧭  Moved %d tracks onto the Reference path":
        "🧭  Movidos %d temas a la ruta de referencia",
    "No tracks in the visible playlists or the wishlists.":
        "No hay temas en las listas visibles ni en las listas de deseos.",
    "Checked %d tracks — %d already valid.":
        "%d temas comprobados — %d ya válidos.",
    "🧭  Relocated %d broken reference to their real files (Ctrl+Z undoes).":
        "🧭  Reubicada %d referencia rota en su archivo real (Ctrl+Z lo deshace).",
    "🧭  Relocated %d broken references to their real files (Ctrl+Z undoes).":
        "🧭  Reubicadas %d referencias rotas en sus archivos reales (Ctrl+Z lo deshace).",
    "⚠  %d still unresolved — no matching file in the library:":
        "⚠  %d siguen sin resolver — ningún archivo coincidente en la biblioteca:",
    "⚠  %d valid track is not on the Reference path %s":
        "⚠  %d tema válido no está en la ruta de referencia %s",
    "⚠  %d valid tracks are not on the Reference path %s":
        "⚠  %d temas válidos no están en la ruta de referencia %s",
    "↪ %d has a copy there — 🧭 Fix swaps them in the playlists.":
        "↪ %d tiene una copia allí — 🧭 Corregir lo cambia en las listas.",
    "↪ %d have a copy there — 🧭 Fix swaps them in the playlists.":
        "↪ %d tienen una copia allí — 🧭 Corregir los cambia en las listas.",
    "⚠ %d has no copy there:":
        "⚠ %d no tiene copia allí:",
    "⚠ %d have no copy there:":
        "⚠ %d no tienen copia allí:",
    "✅  All track paths are valid.":
        "✅  Todas las rutas de temas son válidas.",
    "🎛  Re-pointed %d cartwall pad at its real sample.":
        "🎛  %d Pad de la Cartwall apunta de nuevo a su sample real.",
    "🎛  Re-pointed %d cartwall pads at their real samples.":
        "🎛  %d Pads de la Cartwall apuntan de nuevo a sus samples reales.",
    "🧭  Fixed 1 path in 1 file": "🧭  Corregida 1 ruta en 1 archivo",
    "🧭  Fixed %d paths in 1 file": "🧭  Corregidas %d rutas en 1 archivo",
    "🧭  Fixed %d paths in %d files": "🧭  Corregidas %d rutas en %d archivos",
    "🧹  Removed %d track(s) already in a playlist":
        "🧹  Quitado(s) %d tema(s) que ya estaba(n) en una lista",
    "↺  This is the last %s in the list, nothing to swap with":
        "↺  Este es el último %s de la lista, no hay con quién cambiarlo",
    "🔍  No title matching “%s”": "🔍  Ningún título coincide con «%s»",
    "🔁  Marked %d track for replace": "🔁  Marcado %d tema para reemplazar",
    "🔁  Marked %d tracks for replace": "🔁  Marcados %d temas para reemplazar",
    "🔁  Unmarked %d track": "🔁  Desmarcado %d tema",
    "🔁  Unmarked %d tracks": "🔁  Desmarcados %d temas",
    "📌  Pin — keep this title when the round is re-rolled":
        "📌  Fijar — conservar este título al volver a sortear la ronda",
    "📌  Unpin": "📌  Soltar",
    "📌  Pinned — unpin the title to re-roll it":
        "📌  Fijado — suelta el título para volver a sortearlo",
    "📌  Pinned %d title — the round's ↻ keeps it":
        "📌  Fijado %d título — el ↻ de la ronda lo conserva",
    "📌  Pinned %d titles — the round's ↻ keeps them":
        "📌  Fijados %d títulos — el ↻ de la ronda los conserva",
    "📌  Unpinned %d title": "📌  Soltado %d título",
    "📌  Unpinned %d titles": "📌  Soltados %d títulos",
    "🚦  Check ▾": "🚦  Revisar ▾",
    "🚦 Ready? — the pre-flight before the event, one traffic light per\n"
    "check: missing files, loudness, silence probe, Paso Doble highlights,\n"
    "duplicates and the music check, each with its fix.\n"
    "The menu also opens 🔁 Check duplicates, 🎵 Check music and\n"
    "🧭 Fix paths on their own.":
        "🚦 ¿Listo? — la comprobación previa al evento, un semáforo por\n"
        "prueba: archivos que faltan, sonoridad, prueba de silencios, culminaciones\n"
        "del Paso Doble, duplicados y la comprobación de música, cada uno con su solución.\n"
        "El menú también abre por separado 🔁 Comprobar duplicados, 🎵 Comprobar música y\n"
        "🧭 Corregir rutas.",
    "🚦  Ready?": "🚦  ¿Listo?",
    "Pre-flight before the event, one traffic light per check — over every\n"
    "deck that holds titles and the Practice list, each with its fix.\n"
    "A heading in the report opens its full tool.":
        "Comprobación previa al evento, un semáforo por prueba — en cada\n"
        "deck con títulos y en la lista de práctica, cada uno con su solución.\n"
        "Un encabezado del informe abre su herramienta completa.",
    "No tempo, length or round-structure problem in the decks.":
        "Ningún problema de tempo, duración o estructura de rondas en los decks.",
    "%d titles with a tempo or length problem: %s":
        "%d títulos con un problema de tempo o duración: %s",
    "%d playlists with uneven rounds or heats: %s":
        "%d listas con rondas o grupos desiguales: %s",
    "🎵  Show the report…": "🎵  Mostrar el informe…",
    "Click the heading to open the full tool.":
        "Haz clic en el encabezado para abrir la herramienta completa.",
    "🚦  Ready for the event?": "🚦  ¿Listo para el evento?",
    "🟢  Ready — every check is green.":
        "🟢  Listo — todas las pruebas están en verde.",
    "🟡  Playable, with loose ends.": "🟡  Se puede tocar, con cabos sueltos.",
    "🔴  Not ready — some titles will not play.":
        "🔴  No está listo — algunos títulos no sonarán.",
    "🧭  Fix paths…": "🧭  Corregir rutas…",
    "📊  Measure loudness…": "📊  Medir sonoridad…",
    "🐂  Find highlights…": "🐂  Buscar momentos culminantes…",
    "🔁  Resolve duplicates…": "🔁  Resolver duplicados…",
    "📁  Music files": "📁  Archivos de música",
    "Every title is where the list says.":
        "Cada título está donde dice la lista.",
    "%d titles are not on the Reference path.":
        "%d títulos no están en la ruta de referencia.",
    "%d have a copy there — 🧭 Fix paths swaps them in.":
        "%d tienen allí una copia — 🧭 Corregir rutas las sustituye.",
    "%d have no copy there: %s": "%d no tienen copia allí: %s",
    "Drive %s is not connected — %d titles live there.":
        "La unidad %s no está conectada — allí hay %d títulos.",
    "%d titles not found: %s": "%d títulos no encontrados: %s",
    "🎶  Playlists": "🎶  Listas",
    "Nothing to play yet — load or build a playlist first.":
        "Aún no hay nada que tocar — primero carga o crea una lista.",
    "📊  Loudness": "📊  Sonoridad",
    "Every title is measured — 🔊 Equalize volume can stay on.":
        "Todos los títulos están medidos — 🔊 Igualar volumen puede seguir activado.",
    "%d of %d titles have no loudness measurement — 🔊 Equalize volume stays off.":
        "%d de %d títulos no tienen medición de sonoridad — 🔊 Igualar volumen sigue desactivado.",
    "🔇  Silence probe": "🔇  Prueba de silencios",
    "Every title is probed — playback skips its silent edges.":
        "Todos los títulos están comprobados — la reproducción salta sus bordes en silencio.",
    "%d of %d titles are not probed — each is decoded when it starts.":
        "%d de %d títulos no están comprobados — cada uno se decodifica al empezar.",
    "🐂  Paso Doble highlights": "🐂  Momentos culminantes del Paso Doble",
    "Every Paso Doble knows its highlights.":
        "Cada Paso Doble conoce sus momentos culminantes.",
    "No Paso Doble in tonight's lists.":
        "No hay Paso Doble en las listas de esta noche.",
    "%d of %d Paso Dobles have no highlights — 🐂 cannot stop at one.":
        "%d de %d Pasos Dobles no tienen momentos culminantes — 🐂 no puede parar en ninguno.",
    "🔁  Duplicates": "🔁  Duplicados",
    "%d duplicates across the decks and the Practice list.":
        "%d duplicados entre los decks y la lista de práctica.",
    "No title is planned twice.": "Ningún título está previsto dos veces.",
    "🧹  Removed %d duplicate title": "🧹  Quitado %d título duplicado",
    "🧹  Removed %d duplicate titles": "🧹  Quitados %d títulos duplicados",
    "⭐  Moved %d track(s) to the wishlist":
        "⭐  Movido(s) %d tema(s) a la lista de deseos",
    "⭐  Added %d track(s) to the wishlist":
        "⭐  Añadido(s) %d tema(s) a la lista de deseos",
    "  ·  ⚠ %d already in a playlist (duplicate)":
        "  ·  ⚠ %d ya en una lista (duplicado)",
    "➕  Added %d track(s)": "➕  Añadido(s) %d tema(s)",
    "➕  Added %d track(s) — rounds re-cut":
        "➕  Añadido(s) %d tema(s) — rondas redistribuidas",
    "🎯  Placed %d track(s)": "🎯  Colocado(s) %d tema(s)",
    "  (%d skipped — no free slot)": "  (%d omitido(s) — no hay hueco libre)",
    "… plus %d more": "… y %d más",
    "🔁  Replaced “%s” with “%s”": "🔁  Reemplazado «%s» por «%s»",
    "⚠  “%s” is already in this playlist — not replaced":
        "⚠  «%s» ya está en esta lista — no se reemplazó",
    "🔁  Replaced %d track(s)": "🔁  Reemplazado(s) %d tema(s)",
    "🔁  Replaced %d, ➕ added %d track(s)":
        "🔁  Reemplazados %d, ➕ añadido(s) %d tema(s)",
    "  (%s — skipped)": "  (%s — omitido)",
    "Duplicates in this list":
        "Duplicados en esta lista",
    "Duplicate songs in this list, in running order.<br><span style='color:#666'>🟰 <b>Exact</b> = identical audio. ≈ <b>Similar</b> = same title, a different recording. Keep the ones you want; switch the others to <b>Replace</b> and pick a track for each, or to <b>Remove</b>.</span>":
        "Canciones duplicadas en esta lista, en orden de reproducción.<br><span style='color:#666'>🟰 <b>Exacto</b> = audio idéntico. ≈ <b>Similar</b> = mismo título, otra grabación. Conserva las que quieras; pon las demás en <b>Reemplazar</b> y elige un tema para cada una, o en <b>Quitar</b>.</span>",
    "Duplicate songs across your open playlist(s), in playlist order.":
        "Canciones duplicadas en tus listas abiertas, en el orden de la lista.",
    "🎼  Comparing recordings…":
        "🎼  Comparando grabaciones…",
    "These dropped titles are in the list already. What should happen to each?": "Estos títulos soltados ya están en la lista. ¿Qué hacer con cada uno?",
    "🟰  Same audio": "🟰  Mismo audio",
    "≈  Same title or recording": "≈  Mismo título o grabación",
    "In the list: %s": "En la lista: %s",
    "Dropped: %s": "Soltado: %s",
    "Skip": "Omitir",
    "Tab moves through the titles · S = skip · R = replace · E / B = keep both": "Tab recorre los títulos · S = omitir · R = reemplazar · E / B = conservar ambos",
    "K = keep · R = replace · D / X = remove": "K = conservar · R = reemplazar · D / X = quitar",
    "%d already planned": "%d ya previstos",
    "%d with no dance": "%d sin baile",
    "⚠  Couldn't tell what dance “%s” is — nothing added":
        "⚠  No se pudo saber qué baile es «%s» — no se añadió nada",
    "⚠  “%s” is already in this playlist — nothing added":
        "⚠  «%s» ya está en esta lista — no se añadió nada",
    "Nothing added — %s": "No se añadió nada — %s",
    "TSO tempo equalize → on": "Igualar tempo TSO → activado",
    "TSO tempo equalize → off": "Igualar tempo TSO → desactivado",
    "🎉  Party set — %s": "🎉  Ajuste de fiesta — %s",
    "🏆  Tournament set — %s": "🏆  Ajuste de torneo — %s",
    "🎚  Own settings — %s": "🎚  Ajustes propios — %s",
    "🎉  Party set applied": "🎉  Ajuste de fiesta aplicado",
    "🏆  Tournament set applied": "🏆  Ajuste de torneo aplicado",
    "nothing to change": "nada que cambiar",
    ", running at %s": ", reloj en %s",
    "🕒  Timetable saved — %d entries": "🕒  Horario guardado — %d entradas",
    ", fading every %ss": ", fundido cada %s s",
    "play length → %s": "duración → %s",
    "fade-out → %s s": "fundido de salida → %s s",
    "auto-advance → on": "avance automático → activado",
    "auto-advance → off": "avance automático → desactivado",
    "pause between songs → on": "pausa entre temas → activada",
    "pause between songs → off (no break music)":
        "pausa entre temas → desactivada (sin música de pausa)",
    "announce next dance → on": "anunciar el siguiente baile → activado",
    "announce next dance → off": "anunciar el siguiente baile → desactivado",
    "🐂 Paso Doble highlight stop → on":
        "🐂 Parada en el momento culminante del Paso Doble → activada",
    "🐂 Paso Doble highlight stop → off":
        "🐂 Parada en el momento culminante del Paso Doble → desactivada",
    "🐂 Paso Doble start after → %s s":
        "🐂 Paso Doble: empezar tras → %s s",
    "🐂 Paso Doble stop after highlight → %d":
        "🐂 Paso Doble parar tras el clímax → %d",
    "📌 Session saved — decks, wishlists, 🎛 cartwall and layout.":
        "📌 Sesión guardada — decks, listas de deseos, 🎛 Cartwall y diseño.",
    "Error generating playlist: %s": "Error al generar la lista: %s",
    "  (iteration %d)": "  (iteración %d)",
    " — from %s": " — de %s",
    "Generated %d songs — %s, %s, %s": "Generados %d temas — %s, %s, %s",
    "Skipped competition(s):": "Competiciones omitidas:",
    "📅 Day plan: %d generated, %d skipped":
        "📅 Plan del día: %d generada(s), %d omitida(s)",
    "📅 Day plan: %d competition(s) generated":
        "📅 Plan del día: %d competición(es) generada(s)",
    "Seeding '%s' from past playlists…":
        "Rellenando «%s» con listas anteriores…",
    "Error reading past playlists: %s": "Error al leer listas anteriores: %s",
    "Generated %d songs — %s": "Generados %d temas — %s",
    "Timbre similarity on for ↺ regenerations":
        "Similitud de timbre activada para volver a sortear ↺",
    "Timbre similarity off for ↺ regenerations":
        "Similitud de timbre desactivada para volver a sortear ↺",
    "Building '%s' playlist…": "Creando la lista «%s»…",
    "No tracks matched theme '%s'.":
        "Ningún tema coincide con la temática «%s».",
    "Decade themes require year tags in your MP3s; you can also map\n"
    "songs to themes in themes.json (track_themes).":
        "Las temáticas por décadas necesitan etiquetas de año en tus MP3; también puedes asignar\n"
        "temas a temáticas en themes.json (track_themes).",
    "No tracks matched '%s'.": "Ningún tema coincide con «%s».",
    "Theme '%s' — %d tracks": "Temática «%s» — %d temas",
    "🤸 Building %s…": "🤸 Creando %s…",
    "Building %s…": "Creando %s…",
    "%s — %d tracks": "%s — %d temas",
    "🔀 %s shuffled — %d tracks": "🔀 %s mezclado — %d temas",
    "🤸 Practice: nothing loadable from %s":
        "🤸 Práctica: nada que se pueda cargar desde %s",
    "🎧 Nothing loadable from %s": "🎧 Nada que se pueda cargar desde %s",
    "🤖 %d/%d slots filled by %s": "🤖 %d/%d huecos rellenados por %s",
    "🤖 %d tracks by %s": "🤖 %d temas de %s",
    "%s not installed": "%s no está instalado",
    "Build %s index": "Crear índice %s",
    "Build the %s index over %s tracks from %s?":
        "¿Crear el índice %s con %s temas de %s?",
    "Analyses the melody/harmony of each track once (slow the first time, then cached).":
        "Analiza la melodía/armonía de cada tema una vez (lento la primera vez, luego en caché).",
    "Loads a neural model and embeds each track once (slow the first time, then cached).":
        "Carga un modelo neuronal e incrusta cada tema una vez (lento la primera vez, luego en caché).",
    "Reuses anything already computed.": "Se reutiliza todo lo ya calculado.",
    "Building %s index…": "Creando el índice %s…",
    "%s indexing failed": "Falló la indexación %s",
    "All %d file(s) failed to embed.\n"
    "\n"
    "First error:\n"
    "%s\n"
    "\n"
    "See the console log for the full traceback.":
        "Ninguno de los %d archivo(s) se pudo incrustar.\n"
        "\n"
        "Primer error:\n"
        "%s\n"
        "\n"
        "El registro de la consola muestra la traza completa.",
    "unknown": "desconocido",
    "%s indexing failed.": "Falló la indexación %s.",
    "%s index built — %d embedded, %d failed.":
        "Índice %s creado — %d incrustados, %d fallidos.",
    "%s index built — %d embedded.": "Índice %s creado — %d incrustados.",
    "%s index ready": "Índice %s listo",
    "Embedded %d track(s) (%d failed — see log).":
        "%d tema(s) incrustado(s) (%d fallido(s) — ver registro).",
    "Embedded %d track(s).": "%d tema(s) incrustado(s).",
    "The %s method is now ready in the Similar-Tracks window.":
        "El método %s ya está disponible en la ventana Temas similares.",
    "%s indexing cancelled — %d embedded so far (cached).":
        "Indexación %s cancelada — %d incrustados hasta ahora (en caché).",
    "Library error: %s": "Error de biblioteca: %s",
    "Analyzing %s …": "Analizando %s …",
    "⏳ Still busy with the last job — try again when it is done.":
        "⏳ La última tarea sigue en curso: inténtalo cuando haya terminado.",
    "Only %s of %s tracks are analyzed so far (analysis is still running). Let analysis finish and try again.":
        "Solo %s de %s temas están analizados hasta ahora (el análisis sigue en marcha). Deja que termine el análisis e inténtalo de nuevo.",
    "Only %s of %s tracks are analyzed so far. Let analysis finish and try again.":
        "Solo %s de %s temas están analizados hasta ahora. Deja que termine el análisis e inténtalo de nuevo.",
    "Global search is on but the repository isn't analyzed yet — open ⚙ Settings → “Build / refresh global audio index”.":
        "La búsqueda global está activada, pero el repositorio aún no está analizado — abre ⚙ Ajustes → «Crear / actualizar el índice de audio global».",
    "No tracks are analyzed yet — run 'Analyze Audio' first.":
        "Aún no hay temas analizados — ejecuta primero «Analizar audio».",
    "All tracks are analyzed — this file just has no close match.":
        "Todos los temas están analizados — este archivo simplemente no tiene una coincidencia cercana.",
    "No similar tracks found in %s.":
        "No se encontraron temas similares en %s.",
    "Found %d similar to %s (%s)": "Encontrados %d similares a %s (%s)",
    "Global library ready from cache — %s files.":
        "Biblioteca global lista desde la caché — %s archivos.",
    "Global index: %s files, %s analyzed.":
        "Índice global: %s archivos, %s analizados.",
    "Scanning repository… %s/%s  (%s left)":
        "Escaneando el repositorio… %s/%s  (quedan %s)",
    "Remove cached data of deleted music files and compact %s (%s MB)?":
        "¿Quitar los datos guardados de archivos de música eliminados y compactar %s (%s MB)?",
    "Feature vectors, embeddings and loudness of files that no longer exist on disk are removed for good (they would simply be re-analyzed if the files ever come back). Compacting can take a few minutes.":
        "Los vectores de características, embeddings y sonoridad de archivos que ya no existen en el disco se eliminan para siempre (si los archivos vuelven, simplemente se analizan de nuevo). Compactar puede tardar unos minutos.",
    "deleted tracks": "temas eliminados",
    "tag records": "registros de etiquetas",
    "feature vectors": "vectores de características",
    "AI embeddings": "embeddings de IA",
    "loudness values": "valores de sonoridad",
    "silence maps": "mapas de silencios",
    "vocal shares": "proporciones de voz",
    "noise floors": "niveles de ruido de fondo",
    "playlist index entries": "entradas del índice de listas",
    "stale index markers": "marcadores de índice obsoletos",
    "🧹 Database compacted: %s MB → %s MB (%s MB freed).":
        "🧹 Base de datos compactada: %s MB → %s MB (%s MB liberados).",
    "Removed rows: %s.": "Filas eliminadas: %s.",
    "none — everything is still in use": "ninguna — todo se sigue usando",
    "Cleanup did not run:": "La limpieza no se ejecutó:",
    "🗑  Reset database…":
        "🗑  Restablecer la base de datos…",
    "Empty chosen parts of the database: the tags read from the files,\nthe audio analysis, your own data. A dialog asks which; your own\ndata is backed up first, and the app restarts afterwards.":
        "Vacía las partes elegidas de la base de datos: las etiquetas leídas de los\narchivos, el análisis de audio, tus propios datos. Un diálogo pregunta cuáles;\ntus datos se respaldan antes y la app se reinicia después.",
    "🗑  Reset database":
        "🗑  Restablecer la base de datos",
    "🗑 Reset database":
        "🗑 Restablecer la base de datos",
    "🏷  Tags read from the music files":
        "🏷  Etiquetas leídas de los archivos de música",
    "🎚  Audio analysis":
        "🎚  Análisis de audio",
    "✋  My own data":
        "✋  Mis propios datos",
    "Dance, BPM, class and title of every file, the file list and the learned playlist index. The next library scan reads them again (minutes).":
        "Baile, BPM, clase y título de cada archivo, la lista de archivos y el índice de playlists aprendido. El próximo escaneo de la biblioteca los vuelve a leer (minutos).",
    "Features, AI embeddings, loudness, silences, waveforms, vocal shares and detected PD highlights. ⚗ Analysis builds them again (hours).":
        "Features, embeddings de IA, sonoridad, silencios, formas de onda, partes vocales y highlights PD detectados. ⚗ Análisis los vuelve a crear (horas).",
    "Your tag edits, hand-set PD marks and the 📜 play log. Nothing rebuilds them; only ♻ Restore user data backup brings them back.":
        "Tus ediciones de etiquetas, las marcas PD puestas a mano y el 📜 registro de reproducción. Nada los reconstruye; solo ♻ Restaurar la copia de datos propios los recupera.",
    "Empty the chosen parts of the database. Your own data is backed up first either way, and the app restarts afterwards.":
        "Vacía las partes elegidas de la base de datos. Tus propios datos se respaldan antes en cualquier caso, y la app se reinicia después.",
    "Reset and restart":
        "Restablecer y reiniciar",
    "Resetting database…":
        "Restableciendo la base de datos…",
    "The app still shows the old data until it restarts. Restart now?":
        "La app muestra los datos antiguos hasta que se reinicie. ¿Reiniciar ahora?",
    "Reset did not run:":
        "El restablecimiento no se ejecutó:",
    "<b>Excluded folders</b> — titles in these folders and below stay out of the library, one folder per line:":
        "<b>Carpetas excluidas</b> — los títulos de estas carpetas y sus subcarpetas quedan fuera de la biblioteca, una carpeta por línea:",
    "Left out of ⭐ Favorites and 🌐 Whole library alike: not shown, not\nsearched, never suggested. Nothing on disk changes, and the tags\nread so far stay cached, so a folder taken off the list is back\nafter a restart.":
        "Fuera de ⭐ Favoritos y de 🌐 Toda la biblioteca por igual: no se muestran,\nno se buscan, nunca se sugieren. Nada cambia en el disco y las etiquetas\nleídas siguen guardadas, así que una carpeta quitada de la lista vuelve\ntras un reinicio.",
    "Hide a folder from the library":
        "Ocultar una carpeta de la biblioteca",
    "🙈 Excluded folders":
        "🙈 Carpetas excluidas",
    "The library is loaded when the app starts, so the excluded folders change with the next start.\n\nRestart now?":
        "La biblioteca se carga al iniciar la app, así que las carpetas excluidas cambian con el próximo inicio.\n\n¿Reiniciar ahora?",
    "📤  Export manual PD marks…": "📤  Exportar marcas PD manuales…",
    "📥  Import manual PD marks…": "📥  Importar marcas PD manuales…",
    "Export manual PD marks": "Exportar marcas PD manuales",
    "Import manual PD marks": "Importar marcas PD manuales",
    "Save the Paso Doble highlights you set by hand (🎯) to a file,\n"
    "to take them to another PC. Detected highlights are not included —\n"
    "🐂 finds those again by itself.":
        "Guarda en un archivo los momentos culminantes del Paso Doble puestos a mano (🎯),\n"
        "para llevarlos a otro PC. Los detectados no se incluyen —\n"
        "🐂 los vuelve a encontrar solo.",
    "Load hand-set Paso Doble highlights exported on another PC.\n"
    "They are matched by the music itself, not by the file path, and\n"
    "replace what this PC has for those tracks.":
        "Carga momentos culminantes del Paso Doble puestos a mano y exportados en otro PC.\n"
        "Se asignan por la propia música, no por la ruta del archivo, y\n"
        "reemplazan lo que este PC tiene para esos temas.",
    "No Paso Doble highlight has been set by hand yet.":
        "Aún no se ha puesto a mano ningún momento culminante del Paso Doble.",
    "Could not write the file:": "No se pudo escribir el archivo:",
    "📤 %d hand-set Paso Doble highlight(s) saved to:\n"
    "%s":
        "📤 %d momento(s) culminante(s) del Paso Doble puesto(s) a mano guardado(s) en:\n"
        "%s",
    "This is no manual-PD-marks file:":
        "Este no es un archivo de marcas PD manuales:",
    "📥 %d hand-set Paso Doble highlight(s) imported — %d of them belong to a track this PC already knows.\n"
    "\n"
    "The others are kept and apply as soon as that music turns up here.":
        "📥 %d momento(s) culminante(s) del Paso Doble puesto(s) a mano importado(s) — %d de ellos pertenecen a un tema que este PC ya conoce.\n"
        "\n"
        "Los demás se guardan y se aplican en cuanto esa música aparezca aquí.",
    "<b>Backup folder</b> — where the daily backup of your own data goes (e.g. a Dropbox folder). Empty: next to the database.":
        "<b>Carpeta de copias</b> — dónde va la copia diaria de los datos propios (p. ej. una carpeta de Dropbox). Vacío: junto a la base de datos.",
    "waveforms":
        "formas de onda",
    "chroma fingerprints":
        "huellas cromáticas",
    "AI lyrics checks":
        "revisiones de letras por IA",
    "Added rows: %s.":
        "Filas añadidas: %s.",
    "The merge did not run:":
        "La fusión no se ha ejecutado:",
    "Merging analysis…":
        "Fusionando el análisis…",
    "♻  Restore user data backup…": "♻  Restaurar copia de los datos propios…",
    "Restore user data backup": "Restaurar copia de los datos propios",
    "Merge a daily backup of your tag edits, hand-set Paso Doble\n"
    "highlights and play log back in. The app keeps one per day for the last 7 days.\n"
    "Everything else in the database is left as it is.":
        "Recupera una copia diaria de tus cambios de etiquetas, momentos culminantes\n"
        "del Paso Doble puestos a mano y registro de reproducción. La aplicación guarda una por día durante los últimos 7 días.\n"
        "Todo lo demás de la base de datos queda como está.",
    "Nothing was restored:\n%s": "No se restauró nada:\n%s",
    "This is no user data backup:":
        "Esta no es una copia de los datos propios:",
    '♻ %d tag edit(s), %d hand-set Paso Doble highlight(s), %d kid flag(s) and %d title(s) left out of lyrics runs restored, %d played title(s) added to the play log.\n\nThey take effect after a restart of the app.':
        '♻ %d edición(es) de etiquetas, %d momento(s) destacado(s) de Paso Doble puesto(s) a mano, %d marca(s) infantil(es) y %d tema(s) excluido(s) de las transcripciones de letras restaurados, %d tema(s) reproducido(s) añadido(s) al registro de reproducción.\n\nSurten efecto tras reiniciar la aplicación.',
    "Date": "Fecha",
    "List": "Lista",
    "Duration": "Duración",
    "📜 Played titles": "📜 Títulos tocados",
    "📜  Played titles…": "📜  Títulos tocados…",
    "📝  Export log…":
        "📝  Exportar registro…",
    "Export log — pick a folder":
        "Exportar registro — elegir una carpeta",
    "Export log":
        "Exportar registro",
    "The log could not be exported:\n%s":
        "No se pudo exportar el registro:\n%s",
    "There is no log to export yet.":
        "Todavía no hay ningún registro que exportar.",
    "Log exported to:\n%s":
        "Registro exportado a:\n%s",
    "Nothing has been played yet. A title is logged in playing mode\n"
    "once it has run for 10 seconds, the moment its row greys out.":
        "Aún no se ha tocado nada. Un título se registra en el modo de reproducción\n"
        "en cuanto lleva 10 segundos sonando, el momento en que su fila se vuelve gris.",
    "💾  Save as CSV…": "💾  Guardar como CSV…",
    "Save this evening as a table for Excel: date, start, artist, title,\n"
    "composer, dance, list and how long each title ran — e.g. for a GEMA report.":
        "Guarda esta noche como tabla para Excel: fecha, inicio, artista, título,\n"
        "compositor, baile, lista y cuánto sonó cada título — p. ej. para un informe a la entidad de derechos.",
    "🗑  Delete evening": "🗑  Borrar noche",
    "Delete evening": "Borrar noche",
    "Could not delete the evening:": "No se pudo borrar la noche:",
    "%d title(s)": "%d título(s)",
    "Save played titles": "Guardar títulos tocados",
    "CSV files (*.csv);;All files (*)":
        "Archivos CSV (*.csv);;Todos los archivos (*)",
    "Delete the evening of %s with its %d title(s) from the play log?\n"
    "\n"
    "Its daily backups still hold it for 7 days.":
        "¿Borrar del registro la noche del %s con sus %d título(s)?\n"
        "\n"
        "Las copias diarias la conservan aún 7 días.",
    "Playlist popularity re-learned from %s playlists.":
        "Popularidad de listas reaprendida de %s listas.",
    "📜 %s playlists analyzed (M3U files + tournament folders) — popularity and co-occurrence are up to date, so a just-exported tournament counts now.\n"
    "\n"
    "Rows already in the grid keep their old Pop value until regenerated.":
        "📜 %s listas analizadas (archivos M3U + carpetas de torneos) — la popularidad y la coincidencia están al día, así que un torneo recién exportado ya cuenta.\n"
        "\n"
        "Las filas que ya están en la cuadrícula conservan su valor Pop anterior hasta que se vuelvan a sortear.",
    "Re-learn failed:": "Falló el reaprendizaje:",
    "  … and %d more": "  … y %d más",
    "⚠ %d title(s) are not on the Reference path\n"
    "%s\n"
    "and were saved with their own path:":
        "⚠ %d título(s) no están en la ruta de referencia\n"
        "%s\n"
        "y se guardaron con su propia ruta:",
    "⚠ %d title(s) are not on disk any more\n"
    "and were saved with their old path:":
        "⚠ %d título(s) ya no están en el disco\n"
        "y se guardaron con su ruta anterior:",
    "💾 Saved %d playlist → %s": "💾 Guardada %d lista → %s",
    "💾 Saved %d playlists → %s": "💾 Guardadas %d listas → %s",
    "Saved %d playlist(s) to:\n"
    "%s":
        "%d lista(s) guardada(s) en:\n"
        "%s",
    "Saved %d wishlist(s) to:\n"
    "%s":
        "%d lista(s) de deseos guardada(s) en:\n"
        "%s",
    "Skipped (empty): %s": "Omitidas (vacías): %s",
    "Kept as they were: %s": "Se dejaron como estaban: %s",
    "Errors:": "Errores:",
    "“%s” already exists in the target folder.\n"
    "Replace it, or keep both?":
        "«%s» ya existe en la carpeta de destino.\n"
        "¿Reemplazarla o conservar ambas?",
    "“%s” already exists in the target folder and holds more than a USB export, "
    "so it cannot be replaced.\nKeep both?":
        "«%s» ya existe en la carpeta de destino y contiene más que una "
        "exportación USB, así que no se puede reemplazar.\n¿Conservar ambas?",
    "“%s” already exists in the target folder, and this export reads tracks "
    "from it, so it cannot be replaced.\nKeep both?":
        "«%s» ya existe en la carpeta de destino y esta exportación lee "
        "títulos de ella, así que no se puede reemplazar.\n¿Conservar ambas?",
    "Could not remove “%s”:\n%s\n\nIt may be partly deleted; nothing was exported.":
        "No se pudo eliminar «%s»:\n%s\n\n"
        "Puede que se haya borrado en parte; no se exportó nada.",
    "Could not create “%s”:\n%s":
        "No se pudo crear «%s»:\n%s",
    "🧳 Bundle: %d playlist folder(s), %d track(s), %s MB → %s":
        "🧳 Paquete: %d carpeta(s) de listas, %d tema(s), %s MB → %s",
    "Bundle written to:\n"
    "%s":
        "Paquete escrito en:\n"
        "%s",
    "%d playlist folder(s) · %d track(s) · %s MB — each folder holds the tracks numbered in play order plus the playlist's M3U, so it plays even without the M3U.":
        "%d carpeta(s) de listas · %d tema(s) · %s MB — cada carpeta contiene los temas numerados en orden de reproducción más el M3U de la lista, así que suena incluso sin el M3U.",
    "⚠ %d track(s) were missing on disk and kept their original absolute path.":
        "⚠ %d tema(s) faltaban en el disco y conservaron su ruta absoluta original.",
    "💾 Saved %d competition playlist → %s":
        "💾 Guardada %d lista de competición → %s",
    "💾 Saved %d competition playlists → %s":
        "💾 Guardadas %d listas de competición → %s",
    "Saved %d competition playlist(s) to:\n"
    "%s":
        "%d lista(s) de competición guardada(s) en:\n"
        "%s",
    "Nothing to save.": "Nada que guardar.",
    "Saved → %s": "Guardado → %s",
    "Saved %d competition playlist(s) → %s":
        "%d lista(s) de competición guardada(s) → %s",
    "Close the tournament-day view? This clears %d day playlist.":
        "¿Cerrar la vista del día de torneo? Esto vacía %d lista del día.",
    "Close the tournament-day view? This clears %d day playlists.":
        "¿Cerrar la vista del día de torneo? Esto vacía %d listas del día.",
    "Clear the %d day playlist?": "¿Vaciar la %d lista del día?",
    "Clear all %d day playlists?": "¿Vaciar las %d listas del día?",
    "Clear the %d playlist on “%s”?": "¿Vaciar la %d lista de «%s»?",
    "Clear all %d playlists on “%s”?": "¿Vaciar las %d listas de «%s»?",
    "🧹 %s playlists cleared.": "🧹 Listas de %s vaciadas.",
    " — %d track(s) of no known dance left out":
        " — %d tema(s) sin baile conocido omitido(s)",
    "🔒 Static mode — a drop now replaces a single slot":
        "🔒 Modo estático — soltar ahora reemplaza un solo hueco",
    "Show the tracks of one playlist instead of the slots —\n"
    "the whole tree on the left, the titles of whatever is\n"
    "picked on the right (click again for the slots)":
        "Mostrar los temas de una lista en lugar de los huecos —\n"
        "el árbol entero a la izquierda, los temas de lo elegido\n"
        "a la derecha (otro clic vuelve a los huecos)",
    "Back to the slots —\n"
    "the folders on the left, their playlists as tiles\n"
    "to drag (click again for the tracks)":
        "Volver a los huecos —\n"
        "las carpetas a la izquierda, sus listas como fichas\n"
        "para arrastrar (otro clic vuelve a los temas)",
    "Static deck — drops replace a single slot.\n"
    "Click to switch to Dynamic: drag songs in to\n"
    "build rounds & heats automatically.":
        "Deck estático — soltar reemplaza un solo hueco.\n"
        "Haz clic para pasar a Dinámico: arrastra temas aquí\n"
        "y las rondas y grupos se montan solos.",
    "Dynamic deck — drag songs in to build rounds & heats.\n"
    "Click to switch to Free order: one running order,\n"
    "every row draggable anywhere (like the party list).":
        "Deck dinámico — arrastra temas aquí para montar rondas y grupos.\n"
        "Haz clic para pasar a Orden libre: un solo orden,\n"
        "cada fila se arrastra a cualquier sitio (como la lista de fiesta).",
    "Free order — one running order, drag any row anywhere\n"
    "and a dropped song lands where you drop it.\n"
    "Click to go back to a planned Static grid.":
        "Orden libre — un solo orden, arrastra cualquier fila a cualquier sitio\n"
        "y un tema soltado queda justo donde lo sueltas.\n"
        "Haz clic para volver a la cuadrícula estática planificada.",
    "Remove the selected entry from the tree —\n"
    "the playlist file on disk is left alone (Del)":
        "Quitar del árbol la entrada seleccionada —\n"
        "el archivo de la lista en el disco no se toca (Supr)",
    "New folder — a day, a venue, a competition":
        "Nueva carpeta — un día, un lugar, una competición",
    "Add playlist files (.m3u) to the selected folder":
        "Añadir archivos de lista (.m3u) a la carpeta seleccionada",
    "Rename the selected entry (F2)":
        "Renombrar la entrada seleccionada (F2)",
    "Regenerate every dance in this round":
        "Regenerar todos los bailes de esta ronda",
    "Regenerate every heat of this dance (this round only)":
        "Regenerar todos los grupos de este baile (solo en esta ronda)",
    "🔓 Dynamic mode — drag songs from the wishlist or another deck to build rounds & heats":
        "🔓 Modo dinámico — arrastra temas desde la lista de deseos u otro deck para montar rondas y grupos",
    "✋ Free order — every row can be dragged anywhere, and a dropped song lands where you drop it":
        "✋ Orden libre — cada fila se puede arrastrar a cualquier sitio, y un tema soltado queda justo donde lo sueltas",
    "%d of these %d tracks say nothing about which dance they are. A grid has no column to put them in, so building one leaves them out of the deck.\n"
    "\n"
    "Build the grid without them?":
        "%d de estos %d temas no dicen qué baile son. Una cuadrícula no tiene columna para ellos, así que al montarla quedan fuera del deck.\n"
        "\n"
        "¿Montar la cuadrícula sin ellos?",
    "🤸 %s panel shown — drop an .m3u here or build one with 🤸 %s.":
        "🤸 Panel %s visible — suelta aquí un .m3u o crea uno con 🤸 %s.",
    "🤸 %s panel hidden": "🤸 Panel %s oculto",
    "📚 Library filtered: %s": "📚 Biblioteca filtrada: %s",
    "all dances": "todos los bailes",
    " · class %s": " · clase %s",
    " · never played": " · nunca tocado",
    "<b>%d</b> of %d checked tracks have at least one issue.":
        "<b>%d</b> de %d temas comprobados tienen al menos un problema.",
    "Plus <b>%d</b> 🧩 round-structure issue — see the yellow box below.":
        "Además <b>%d</b> problema 🧩 de estructura de rondas — ver el recuadro amarillo de abajo.",
    "Plus <b>%d</b> 🧩 round-structure issues — see the yellow box below.":
        "Además <b>%d</b> problemas 🧩 de estructura de rondas — ver el recuadro amarillo de abajo.",
    "%d tracks skipped — no label/dance/length or not audio-analyzed.":
        "%d temas omitidos — sin indicación/baile/duración o sin análisis de audio.",
    "⚡ tempo label vs measured off > %.0f%% (×2, ×3, ×1.5 … slips excused) · 🐢/🐇 takt outside the official TSO range · ⏱ real play ≤ %s":
        "⚡ tempo indicado frente al medido > %.0f%% (se toleran ×2, ×3, ×1,5 …) · 🐢/🐇 compás fuera del rango oficial TSO · ⏱ duración real ≤ %s",
    "⏳ longer than %s": "⏳ más largo que %s",
    "🔇 noise floor above %.0f dB": "🔇 ruido de fondo por encima de %.0f dB",
    "Thresholds: ⚙ Settings → 🎵 Checks.":
        "Umbrales: ⚙ Ajustes → 🎵 Comprobaciones.",
    "⏳  Also flag long tracks (> %s) — only relevant when building a Practice playlist":
        "⏳  Marcar también los temas largos (> %s) — solo importa al crear una lista de práctica",
    "🔇  Also flag hissy tracks (never quieter than %.0f dB) — measures each track once with ffmpeg, so the first run takes a moment":
        "🔇  Marcar también los temas con ruido (nunca por debajo de %.0f dB) — mide cada tema una vez con ffmpeg, así que la primera pasada tarda un poco",
    "🧩 <b>Round structure</b> — click a spot to jump to it":
        "🧩 <b>Estructura de rondas</b> — haz clic en un punto para saltar a él",
    "In playlist: %s": "En la lista: %s",
    "⚠  “%s” is no longer in an open deck.":
        "⚠  «%s» ya no está en ningún deck abierto.",
    "<b>%d</b> of %d checked tracks have an issue.":
        "<b>%d</b> de %d temas comprobados tienen un problema.",
    "%d skipped — not found / not audio-analyzed.":
        "%d omitidos — no encontrados / sin análisis de audio.",
    "⚡ tempo label vs measured · 🐢/🐇 takt outside the TSO range · ⏱ short · ⏳ long · 🔇 hiss · 🧩 round structure (uneven dances, heat taper, heat tempo spread).":
        "⚡ tempo indicado frente al medido · 🐢/🐇 compás fuera del rango TSO · ⏱ corto · ⏳ largo · 🔇 ruido · 🧩 estructura de rondas (bailes desiguales, grupos que menguan, dispersión de tempo por grupo).",
    "🧩 <b>Round structure</b>": "🧩 <b>Estructura de rondas</b>",
    "%d valid · %d unresolved across %d playlist.":
        "%d válidos · %d sin resolver en %d lista.",
    "%d valid · %d unresolved across %d playlists.":
        "%d válidos · %d sin resolver en %d listas.",
    "🔧 %d path line to fix": "🔧 %d línea de ruta por corregir",
    "🔧 %d path lines to fix": "🔧 %d líneas de ruta por corregir",
    "✅ Nothing to fix": "✅ Nada que corregir",
    "🔧 %d track can be moved onto the Reference path":
        "🔧 %d tema se puede mover a la ruta de referencia",
    "🔧 %d tracks can be moved onto the Reference path":
        "🔧 %d temas se pueden mover a la ruta de referencia",
    "%d tracks — <span style='color:#2a7a45;'>%d valid</span> · <b style='color:#e07b00; font-size:13px;'>🔧 %d to fix</b> · <span style='color:#a33;'>%d unresolved</span>":
        "%d temas — <span style='color:#2a7a45;'>%d válidos</span> · <b style='color:#e07b00; font-size:13px;'>🔧 %d por corregir</b> · <span style='color:#a33;'>%d sin resolver</span>",
    "⚠  unresolved (no match under the search folders):":
        "⚠  sin resolver (ninguna coincidencia en las carpetas de búsqueda):",
    "Rewrite %d path line(s) across %d playlist(s) in place?\n"
    "\n"
    "Only the file-path lines change — #EXTINF and every other line stay exactly as-is. This overwrites the .m3u files on disk; each original is kept next to it as <name>.m3u.bak.":
        "¿Reescribir %d línea(s) de ruta en %d lista(s) directamente?\n"
        "\n"
        "Solo cambian las líneas de ruta de archivo — #EXTINF y todas las demás líneas quedan exactamente igual. Esto sobrescribe los archivos .m3u en el disco; cada original se conserva al lado como <name>.m3u.bak.",
    "🧭  Rewrote %d path line(s) in %d playlist(s).":
        "🧭  %d línea(s) de ruta reescrita(s) en %d lista(s).",
    "⚠  Left unchanged:": "⚠  Sin cambios:",
    "… and %d more": "… y %d más",
    "Could not apply snapshot: %s": "No se pudo aplicar la instantánea: %s",
    "Could not restore saved playlist: %s":
        "No se pudo restaurar la lista guardada: %s",
    "⚠  %d saved track(s) not found.":
        "⚠  %d tema(s) guardado(s) no encontrado(s).",
    "Is the music drive plugged in?":
        "¿Está conectada la unidad de música?",
    "The saved session is kept as %s.":
        "La sesión guardada se conserva como %s.",
    "↩  Restored your in-progress playlist — %d songs (%s, %s)":
        "↩  Tu lista en curso se ha restaurado — %d temas (%s, %s)",
    "↩  Restored your running order — %d tracks":
        "↩  Tu orden de actuación se ha restaurado — %d temas",
    "↩  Restored your themed playlist — %d tracks":
        "↩  Tu lista temática se ha restaurado — %d temas",
    "All %d playlists already hold tracks — there's no free slot to import into.\n"
    "\n"
    "Clear a playlist first, or pick a single file to overwrite the focused deck.":
        "Las %d listas ya contienen temas — no hay ningún hueco libre para importar.\n"
        "\n"
        "Vacía primero una lista o elige un solo archivo para sobrescribir el deck enfocado.",
    "You picked %d files but only %d playlist slot(s) are free.\n"
    "\n"
    "Import the first %d into the free slots and skip the rest?":
        "Has elegido %d archivos, pero solo hay %d hueco(s) de lista libre(s).\n"
        "\n"
        "¿Importar los primeros %d en los huecos libres y omitir el resto?",
    "Importing %s …": "Importando %s …",
    "Import failed: %s": "Falló la importación: %s",
    "Remove %d title from %s?\n"
    "It is already planned in: %s":
        "¿Quitar %d título de %s?\n"
        "Ya está planificado en: %s",
    "Remove %d titles from %s?\n"
    "They are already planned in: %s":
        "¿Quitar %d títulos de %s?\n"
        "Ya están planificados en: %s",
    "↩  Restored your worked playlist for “%s” — %d songs":
        "↩  Tu lista trabajada para «%s» se ha restaurado — %d temas",
    "this competition": "esta competición",
    "⚠  Session not saved — the snapshot failed: %r":
        "⚠  Sesión no guardada — falló la instantánea: %r",
    "⚠  Session NOT saved — the autosave file could not be written. Check the disk and try again.":
        "⚠  Sesión NO guardada — no se pudo escribir el archivo de autoguardado. Revisa el disco e inténtalo de nuevo.",
    "Could not write the PDF:\n"
    "%s":
        "No se pudo escribir el PDF:\n"
        "%s",
    "🖨 Playlist saved — %s": "🖨 Lista guardada — %s",
    "Playlist saved as\n"
    "%s\n"
    "\n"
    "Open it now?":
        "Lista guardada como\n"
        "%s\n"
        "\n"
        "¿Abrirla ahora?",
    "Click picks 1, 2, 4 or 8 playlists, or none.":
        "Un clic elige 1, 2, 4 u 8 listas, o ninguna.",
    "Click picks 1, 2 or 4 playlists, or none.":
        "Un clic elige 1, 2 o 4 listas, o ninguna.",
    "The mouse wheel steps through them, a right click steps back.":
        "La rueda del ratón las recorre, el clic derecho retrocede un paso.",
    "8 splits into two tabs of four (Group A–D / Group E–H).":
        "8 se divide en dos pestañas de cuatro (Grupo A–D / Grupo E–H).",
    "No-playlist hides every deck so the Practice / wishlist / library panes take over.":
        "«Sin listas» oculta todos los decks para que los paneles de práctica / lista de deseos / biblioteca ocupen el espacio.",
    "Two or more decks also reveal the wishlist below.":
        "Con dos o más decks también aparece debajo la lista de deseos.",
    "Generate / Save / ↺ / play act on whichever deck has focus.":
        "Generar / Guardar / ↺ / reproducir actúan sobre el deck que tenga el foco.",
    "Show / hide the %s panel.\n"
    "Opens an empty panel — drop an existing .m3u onto it, or build a fresh list with 🤸 %s.":
        "Mostrar / ocultar el panel %s.\n"
        "Abre un panel vacío — suelta en él un .m3u existente o crea una lista nueva con 🤸 %s.",
    "⭐ Swapped %s ⇄ %s": "⭐ Intercambiados %s ⇄ %s",
    "Show only the %d track(s) currently in your wishlist(s),\n"
    "ranked by how well they match this song — pick the best one to add.\n"
    "Matches by song (title / fingerprint), so a different copy still counts.":
        "Muestra solo los %d tema(s) que están ahora en tus listas de deseos,\n"
        "ordenados por lo bien que encajan con este tema — elige el mejor para añadirlo.\n"
        "Se compara por canción (título / huella), así que otra copia también cuenta.",
    "🎼  Chroma cover / remix (melody/harmony, same tune)":
        "🎼  Chroma versión / remix (melodía/armonía, la misma melodía)",
    "🧠  MERT (deep embedding)": "🧠  MERT (embedding profundo)",
    "🎧 Hear and choose — %s": "🎧 Escuchar y elegir — %s",
    "🎧 Hear and choose…": "🎧 Escuchar y elegir…",
    "Now: %s": "Ahora: %s",
    "Now: —": "Ahora: —",
    "Where from": "De dónde",
    "Offered for this slot": "Ofrecido para este hueco",
    "Play / stop this title": "Reproducir / detener este título",
    "▶ or Space plays a title, again stops it, Ctrl+←/→ seeks 30 s, Ctrl+Shift+←/→ plays the title before or after it; a double click or \"Take\" puts it into the slot.":
        "▶ o Espacio reproduce un título, otra vez lo detiene, Ctrl+←/→ salta 30 s, Ctrl+Mayús+←/→ reproduce el título anterior o siguiente; un doble clic o «Tomar» lo pone en el hueco.",
    "Take": "Tomar",
    "⚖️  Combined: timbre + groove + melody (mean)":
        "⚖️  Combinado: timbre + groove + melodía (media)",
    "⚖️  Combined + MERT: timbre + groove + melody + MERT (mean)":
        "⚖️  Combinado + MERT: timbre + groove + melodía + MERT (media)",
    "⚖️ Combined + MERT — the mean of where each title ranks by timbre, groove, melody and MERT.":
        "⚖️ Combinado + MERT — la media de la posición de cada título por timbre, groove, melodía y MERT.",
    "⚖️ Combined — the mean of where each title ranks by timbre, groove and melody.":
        "⚖️ Combinado — la media de la posición de cada título por timbre, groove y melodía.",
    "★  Only rarely played (1–%d playlists)":
        "★  Solo los poco tocados (1–%d listas)",
    "The same three picks as 📚 the library's ★ Plays selector.\n"
    "'Never played': the track is in none of your old playlists.\n"
    "'Rarely played': in 1–%d of them — %d+ is a proven title.\n"
    "'Not since 1 y': it is played, but the newest playlist carrying\n"
    "it is from an earlier year — the year comes from the playlist's\n"
    "path, so lists without a date never count as old.":
        "Los mismos tres filtros que el selector ★ Tocado de la 📚 biblioteca.\n"
        "«Nunca tocado»: el tema no está en ninguna de tus listas antiguas.\n"
        "«Poco tocado»: en 1–%d de ellas — a partir de %d es un título probado.\n"
        "«No desde hace 1 año»: se toca, pero la lista más reciente que lo lleva\n"
        "es de un año anterior — el año sale de la ruta de la lista,\n"
        "así que las listas sin fecha nunca cuentan como antiguas.",
    "%d %s tracks most often played together with this one — ▶ to preview, double-click to open, drag rows into another app":
        "%d temas de %s tocados más a menudo junto con este — ▶ para escuchar, doble clic para abrir, arrastra filas a otra aplicación",
    "%d %s tracks most similar (sound-alike) to this one — ▶ to preview, double-click to open, drag rows into another app":
        "%d temas de %s que más se parecen (suenan igual) a este — ▶ para escuchar, doble clic para abrir, arrastra filas a otra aplicación",
    "⭐ wishlist only": "⭐ solo lista de deseos",
    "📜 played in this round before": "📜 tocado antes en esta ronda",
    "📜  Only titles I played in this round before (%s)":
        "📜  Solo títulos que toqué antes en esta ronda (%s)",
    "Show only titles your past competitions played in this round —\n"
    "any heat of it, from lists of a class and age category that fit\n"
    "this deck (the same history as 📜 Find planned before).\n"
    "Still ranked by how much they sound like this one.":
        "Muestra solo títulos que tus competiciones anteriores tocaron en esta ronda —\n"
        "en cualquier grupo, de listas de una clase y categoría de edad que encajen\n"
        "con este deck (el mismo historial que 📜 Buscar planificados antes).\n"
        "Siguen ordenados por lo mucho que suenan como este.",
    "🎙 instrumental only (%d vocal hidden)":
        "🎙 solo instrumental (%d con voz ocultos)",
    "%s (%d hidden)": "%s (%d ocultos)",
    "%d duplicate hidden": "%d duplicado oculto",
    "%d duplicates hidden": "%d duplicados ocultos",
    "%d track(s) you planned for this dance &amp; round in past competitions — best competition match first (see Class) — ▶ to preview, drag a row onto the slot, double-click to open":
        "%d tema(s) que planificaste para este baile &amp; ronda en competiciones anteriores — mejor coincidencia de competición primero (ver Clase) — ▶ para escuchar, arrastra una fila al hueco, doble clic para abrir",
    "Similar to: %s": "Similar a: %s",
    "📋 Learned from your playlists — %d often played together.":
        "📋 Aprendido de tus listas — %d tocados a menudo juntos.",
    "%s vectors for these %d tracks haven't been built yet.\n"
    "\n"
    "Building analyses each track once (slow the first time, then cached).\n"
    "Build now?":
        "Los vectores %s de estos %d temas aún no se han creado.\n"
        "\n"
        "Crearlos analiza cada tema una vez (lento la primera vez, luego en caché).\n"
        "¿Crearlos ahora?",
    "Building %s embedding index…": "Creando el índice de embeddings %s…",
    "All %d file(s) failed to embed.\n"
    "\n"
    "First error:\n"
    "%s\n"
    "\n"
    "Common causes: the neural model couldn't load, or the deps are mismatched. See the console log for the full traceback.":
        "Falló la incrustación de los %d archivo(s).\n"
        "\n"
        "Primer error:\n"
        "%s\n"
        "\n"
        "Causas habituales: el modelo neuronal no se pudo cargar o las dependencias no encajan. El registro de la consola muestra la traza completa.",
    "🧠 %s index ready (%d embedded, %d failed).":
        "🧠 Índice %s listo (%d incrustados, %d fallidos).",
    "🧠 %s index ready (%d embedded).": "🧠 Índice %s listo (%d incrustados).",
    "%s indexing cancelled — showing librosa results.":
        "Indexación %s cancelada — se muestran los resultados de librosa.",
    "Ranking by %s embedding…": "Ordenando por embedding %s…",
    "No %s matches yet — try building the index over more tracks.":
        "Aún no hay coincidencias %s — prueba a crear el índice sobre más temas.",
    "🧠 %s — %d deep-embedding matches.":
        "🧠 %s — %d coincidencias por embedding profundo.",
    "Refreshed — %d similar to %s": "Actualizado — %d similares a %s",
    "%s / %s  (%s left)": "%s / %s  (quedan %s)",
    "~%s remaining": "quedan ~%s",
    "Listing files…": "Listando archivos…",
    "⬇ Downloading the MERT model (once) — MB":
        "⬇ Descargando el modelo MERT (una sola vez) — MB",
    "This is not an audio file, so it won't be opened:\n"
    "%s":
        "Esto no es un archivo de audio, así que no se abrirá:\n"
        "%s",
    "File not found:\n"
    "%s":
        "Archivo no encontrado:\n"
        "%s",
    "Couldn't open the file:\n"
    "%s":
        "No se pudo abrir el archivo:\n"
        "%s",
    "Folder not found:\n"
    "%s":
        "Carpeta no encontrada:\n"
        "%s",
    "Couldn't open the folder:\n"
    "%s":
        "No se pudo abrir la carpeta:\n"
        "%s",
    "Couldn't reveal the file:\n"
    "%s":
        "No se pudo mostrar el archivo:\n"
        "%s",
    "✅  No duplicates among the %d file added.":
        "✅  Ningún duplicado en el %d archivo añadido.",
    "✅  No duplicates among the %d files added.":
        "✅  Ningún duplicado entre los %d archivos añadidos.",
    "Comparison failed:\n"
    "%s":
        "Falló la comparación:\n"
        "%s",
    "✅  %d hard duplicate(s) to remove, %d unused track(s) to export (of %d; %d Paso Doble kept). Review below, then export.":
        "✅  %d duplicado(s) exacto(s) por quitar, %d tema(s) sin usar por exportar (de %d; %d Paso Doble conservados). Revisa abajo y luego exporta.",
    "Could not write file:\n"
    "%s":
        "No se pudo escribir el archivo:\n"
        "%s",
    "The reference playlist itself was overwritten with the cleaned list.":
        "La propia lista de referencia se sobrescribió con la lista limpia.",
    "The reference playlist was left unchanged.":
        "La lista de referencia quedó sin cambios.",
    "📤  Exported %d track(s) (sorted by dance) → %s":
        "📤  %d tema(s) exportado(s) (ordenados por baile) → %s",
    "📤  Exported %d track(s) → %s": "📤  %d tema(s) exportado(s) → %s",
    "Exported %d unused track(s) to:\n"
    "%s\n"
    "\n"
    "%d hard duplicate(s) removed. %s":
        "%d tema(s) sin usar exportado(s) a:\n"
        "%s\n"
        "\n"
        "%d duplicado(s) exacto(s) quitado(s). %s",
    "🔁  Replace in %s": "🔁  Reemplazar en %s",
    "This song is in %d open playlists. Replacing it on one\n"
    "row leaves the other copies — pick a copy on each of its rows to\n"
    "replace them all (the choices are merged when you press Apply).":
        "Este tema está en %d listas abiertas. Reemplazarlo en una\n"
        "fila deja las otras copias — elige una copia en cada una de sus filas para\n"
        "reemplazarlas todas (las elecciones se combinan al pulsar Aplicar).",
    "%d occurrence(s) are set to Replace but have no replacement track yet.\n"
    "Pick a track for each, or switch them back to Keep.":
        "%d aparición(es) están en Reemplazar pero aún no tienen tema de reemplazo.\n"
        "Elige un tema para cada una o vuelve a ponerlas en Conservar.",
    "%d copy/copies are set to two different changes on different rows.\n"
    "Choose the same on each, or set one back to Keep all.":
        "%d copia(s) tienen dos cambios distintos en filas diferentes.\n"
        "Elige lo mismo en cada una o vuelve a poner una en Conservar todo.",
    "🗑  Remove from %s": "🗑  Quitar de %s",
    "🗑  Removed %d duplicate": "🗑  %d duplicado quitado",
    "🗑  Removed %d duplicates": "🗑  %d duplicados quitados",
    "A track named “%s” is already in this playlist,\n"
    "but it’s a different file.":
        "Un tema llamado «%s» ya está en esta lista,\n"
        "pero es otro archivo.",
    "“%s” is already in this playlist —\n"
    "“%s” looks like the same title in another file.":
        "«%s» ya está en esta lista —\n"
        "«%s» parece el mismo título en otro archivo.",
    "“%s” is already in this playlist.\n"
    "\n"
    "Remove it from the wishlist anyway?":
        "«%s» ya está en esta lista.\n"
        "\n"
        "¿Quitarlo de la lista de deseos de todos modos?",
    "“%s” is already in this playlist.\n"
    "\n"
    "Remove it from the playlist anyway?":
        "«%s» ya está en esta lista.\n"
        "\n"
        "¿Quitarlo de la lista de todos modos?",
    "%d dragged track(s) are already in this playlist.\n"
    "\n"
    "Remove them from the wishlist anyway?":
        "%d tema(s) arrastrado(s) ya están en esta lista.\n"
        "\n"
        "¿Quitarlos de la lista de deseos de todos modos?",
    "%d dragged track(s) are already in this playlist.\n"
    "\n"
    "Remove them from the playlist anyway?":
        "%d tema(s) arrastrado(s) ya están en esta lista.\n"
        "\n"
        "¿Quitarlos de la lista de todos modos?",
    "“%s” looks like a %s track, but this slot is %s.\n"
    "\n"
    "Replace anyway?":
        "«%s» parece un tema de %s, pero este hueco es %s.\n"
        "\n"
        "¿Reemplazar de todos modos?",
    "Remove this whole heat (all dances) from %s?":
        "¿Quitar este grupo entero (todos los bailes) de %s?",
    "Its backup titles (%d) go with it.":
        "Sus temas de reserva (%d) también se quitan.",
    "⬆  %d song(s) moved up into empty slots":
        "⬆  %d tema(s) subido(s) a huecos libres",
    "Remove the entire round “%s” and all %d of its heats?":
        "¿Quitar la ronda entera «%s» con sus %d grupos?",
    "Remove %s from %s?\n"
    "%d song(s) in this round will be cleared.":
        "¿Quitar %s de %s?\n"
        "Se vaciarán %d tema(s) de esta ronda.",
    "Hide the empty %s from %s?": "¿Ocultar %s (vacío) en %s?",
    "Remove %s from all rounds and heats?\n"
    "%d song(s) across the playlist will be cleared.":
        "¿Quitar %s de todas las rondas y grupos?\n"
        "Se vaciarán %d tema(s) en toda la lista.",
    "Hide the empty %s from all rounds?":
        "¿Ocultar %s (vacío) en todas las rondas?",
    "%d dropped track(s) look like %s dances, but this is a %s list.\n"
    "\n"
    "Add them anyway?":
        "%d tema(s) soltado(s) parecen bailes de %s, pero esta es una lista de %s.\n"
        "\n"
        "¿Añadirlos de todos modos?",
    "All open playlists (%d deck)": "Todas las listas abiertas (%d deck)",
    "All open playlists (%d decks)": "Todas las listas abiertas (%d decks)",
    "%d file added.": "%d archivo añadido.",
    "%d files added.": "%d archivos añadidos.",
    "Dance: %s": "Baile: %s",
    "%s (%d beats/bar)": "%s (%d tiempos/compás)",
    "'%s' is not a valid round pattern for %s %s — use heat counts like 6-3-2-1.":
        "«%s» no es un patrón de rondas válido para %s %s — usa números de grupos como 6-3-2-1.",
    "Red: the pool can't carry a competition (pool < %d or proven < %d — a 6-3-2-1 needs 12 per dance).  Orange: < 80 %% of the takt-labelled tracks are tournament tempo, or over half the pool is stale (no dateable playlist in ≥ 3 years; 'never played' always counts as stale).  Double-click a row to browse its never-played tracks in 📚 the library.":
        "Rojo: el repertorio no da para una competición (repertorio < %d o probados < %d — un 6-3-2-1 necesita 12 por baile).  Naranja: < 80 %% de los temas con compás indicado tienen tempo de torneo, o más de la mitad del repertorio está anticuado (ninguna lista fechable en ≥ 3 años; «nunca tocado» siempre cuenta como anticuado).  Doble clic en una fila para ver sus temas nunca tocados en 📚 la biblioteca.",
    "⚠️ %d gap(s) found": "⚠️ %d hueco(s) encontrado(s)",
    "(%d playlist)": "(%d lista)",
    "(%d playlists)": "(%d listas)",
    "%d song": "%d tema",
    "%d songs": "%d temas",
    "The playlist file is gone:\n"
    "\n"
    "%s":
        "El archivo de la lista ya no existe:\n"
        "\n"
        "%s",
    "Folder name": "Nombre de la carpeta",
    "There is already a folder “%s” on this level.":
        "Ya hay una carpeta «%s» en este nivel.",
    "No .m3u playlists found under “%s”.":
        "No se encontraron listas .m3u en «%s».",
    "Couldn't read the folder “%s”:\n"
    "%s":
        "No se pudo leer la carpeta «%s»:\n"
        "%s",
    "Remove “%s” from the tree?\n"
    "\n"
    "%d playlist file(s) are listed under it — they stay on disk, only this entry goes.":
        "¿Quitar «%s» del árbol?\n"
        "\n"
        "Debajo hay %d archivo(s) de lista — se quedan en el disco, solo desaparece esta entrada.",
    "Remove %d entries from the tree?\n"
    "\n"
    "%d playlist file(s) are listed under them — they stay on disk, only these entries go.":
        "¿Quitar %d entradas del árbol?\n"
        "\n"
        "Debajo hay %d archivo(s) de lista — se quedan en el disco, solo desaparecen estas entradas.",
    "%s and %s are different dances.\n"
    "\n"
    "Only titles of the same dance can swap places, so every round keeps its dances.":
        "%s y %s son bailes distintos.\n"
        "\n"
        "Solo los títulos del mismo baile pueden intercambiar sitio, para que cada ronda conserve sus bailes.",
    "No past competition plans found for %s in %s.":
        "No se encontraron planificaciones de competiciones anteriores para %s en %s.",
    "Remove all %d track(s) from wishlist%s?":
        "¿Quitar los %d tema(s) de la lista de deseos%s?",
    "Remove the entire playlist%s? The table will be blank again.":
        "¿Quitar la lista entera%s? La tabla quedará vacía de nuevo.",
    "The title playing now stops.":
        "El título que suena ahora se detendrá.",
    "Couldn't read as an audio track:": "No se pudo leer como tema de audio:",
    "This list": "Esta lista",
    "%s holds %d title twice — the same audio, e.g. a copy of the file on another drive:\n"
    "\n"
    "%s\n"
    "\n"
    "Remove the earlier copy? The last one stays.":
        "%s contiene %d título dos veces — el mismo audio, p. ej. una copia del archivo en otra unidad:\n"
        "\n"
        "%s\n"
        "\n"
        "¿Quitar la copia anterior? La última se queda.",
    "%s holds %d titles twice — the same audio, e.g. a copy of the file on another drive:\n"
    "\n"
    "%s\n"
    "\n"
    "Remove the earlier copies? The last one stays.":
        "%s contiene %d títulos dos veces — el mismo audio, p. ej. una copia del archivo en otra unidad:\n"
        "\n"
        "%s\n"
        "\n"
        "¿Quitar las copias anteriores? La última se queda.",
    "Any OpenAI-compatible /chat/completions host.":
        "Cualquier host /chat/completions compatible con OpenAI.",
    "%d models loaded.": "%d modelos cargados.",
    "%d suggestions — %d in your library.":
        "%d sugerencias — %d en tu biblioteca.",
    "▾  %d more lines": "▾  %d líneas más",
    "thinking…": "pensando…",
    "Couldn't read “%s” as an audio track.":
        "No se pudo leer «%s» como tema de audio.",
    "“%s” holds more than %d tracks (subfolders included).\n"
    "\n"
    "Reading them all takes a moment — every file's tags are read on the way in.\n"
    "\n"
    "Add them?":
        "«%s» contiene más de %d temas (subcarpetas incluidas).\n"
        "\n"
        "Leerlos todos tarda un momento — al entrar se leen las etiquetas de cada archivo.\n"
        "\n"
        "¿Añadirlos?",
    "↩ Left at %s — starts there again":
        "↩ Dejado en %s — vuelve a empezar ahí",
    "Plays %s — the stillness at the edges of the file is skipped":
        "Reproduce %s — se omite el silencio en los bordes del archivo",
    "Shorter than the configured play length (%s)":
        "Más corto que la duración de reproducción configurada (%s)",
    "%s already holds %d track(s).\n"
    "\n"
    "Importing %s REPLACES them — the list is loaded fresh from the file, the tracks in it now are dropped.\n"
    "\n"
    "Import anyway?":
        "%s ya contiene %d tema(s).\n"
        "\n"
        "Importar %s los REEMPLAZA — la lista se carga de nuevo desde el archivo y los temas que tiene ahora desaparecen.\n"
        "\n"
        "¿Importar de todos modos?",
    "“%s” is already used in this playlist.": "«%s» ya se usa en esta lista.",
    "A %s track can only move into another %s slot — not a %s slot.":
        "Un tema de %s solo puede moverse a otro hueco de %s — no a un hueco de %s.",
    "Dances (%d): %s": "Bailes (%d): %s",
    "Order: %s, %s, …": "Orden: %s, %s, …",
    "🟰  Identical files (%d)": "🟰  Archivos idénticos (%d)",
    "🧹  Remove the earlier copies, the last stays":
        "🧹  Quitar las copias anteriores, la última se queda",
    "✏  %d pads selected — what you set here (colour, volume, fade, 🔁, 🔈, 🎶, S) applies to all of them. A half-ticked box or “< keep >” leaves each pad its own.\nLabel and shortcut stay with this pad.":
        "✏  %d pads seleccionados — lo que ajustes aquí (color, volumen, fundido, 🔁, 🔈, 🎶, S) se aplica a todos. Una casilla a medio marcar o «< mantener >» deja a cada pad lo suyo.\nLa etiqueta y el atajo se quedan con este pad.",
    "Empty = this slot's default (%s)":
        "Vacío = valor predeterminado de este slot (%s)",
    "Empty = no key (this slot has no default)":
        "Vacío = sin tecla (este slot no tiene valor predeterminado)",
    "%s (wall)": "%s (Cartwall)",
    "⚠ already used by %s": "⚠ ya usado por %s",
    "%d key claimed twice — the marked ones will not fire. Pad keys win over slot keys.":
        "%d tecla asignada dos veces — las marcadas no se dispararán. Las teclas de pad tienen prioridad sobre las de slot.",
    "%d keys claimed twice — the marked ones will not fire. Pad keys win over slot keys.":
        "%d teclas asignadas dos veces — las marcadas no se dispararán. Las teclas de pad tienen prioridad sobre las de slot.",
    "Page %d": "Página %d",
    "page %d": "página %d",
    "%d pads need %d pages at %d × %d; the wall keeps at most %d.\n"
    "Clear some pads or pick a bigger layout.":
        "%d pads necesitan %d páginas en %d × %d; la Cartwall admite como máximo %d.\n"
        "Vacía algunos pads o elige una cuadrícula mayor.",
    "Remove %s and the %d pads on it?\n"
    "The sample files are left alone — only the pads go.":
        "¿Quitar %s y los %d pads que contiene?\n"
        "Los archivos de muestra no se tocan — solo se van los pads.",
    "%d pads do not fit one %d × %d page.\n"
    "Pick a bigger layout first.":
        "%d pads no caben en una página de %d × %d.\n"
        "Elige primero una cuadrícula mayor.",
    "Could not write the wall:\n"
    "%s":
        "No se pudo escribir la Cartwall:\n"
        "%s",
    "%d pads written to\n"
    "%s\n"
    "\n"
    "The sample files themselves are not copied — the wall stores their paths.":
        "%d pads escritos en\n"
        "%s\n"
        "\n"
        "Los archivos de muestra no se copian — la Cartwall guarda sus rutas.",
    "Replace the current wall with %d pads from\n"
    "%s?":
        "¿Reemplazar la Cartwall actual por %d pads de\n"
        "%s?",
    "The wall is full: %d of %d tracks were placed.\n"
    "Clear some pads or pick a bigger layout for the rest.":
        "La Cartwall está llena: se colocaron %d de %d temas.\n"
        "Vacía algunos pads o elige una cuadrícula mayor para el resto.",
    "🔇 Only stillness left from %s — song ended.":
        "🔇 Solo silencio a partir de %s — tema terminado.",
    "Stop the analysis of the new titles; the title in work still ends":
        "Detener el análisis de los títulos nuevos; el título en curso termina",
    "🔬 Analyzing new title: %s":
        "🔬 Analizando título nuevo: %s",
    "🔬 Analyzing new titles…":
        "🔬 Analizando títulos nuevos…",
    "📊 Measuring loudness…":
        "📊 Midiendo el volumen…",
    "🔇 Skipped %ss of leading silence.":
        "🔇 Omitidos %s s de silencio inicial.",
    "⚠️ Sample not found: %s": "⚠️ Muestra no encontrada: %s",
    "\n▶ Queue: place %d — Ctrl+click takes it out":
        "\n▶ Cola: puesto %d — Ctrl+clic la saca",
    "\n🔇 Cartwall is muted: this pad is not heard":
        "\n🔇 El cartwall está silenciado: este pad no se oye",
    "\n↓ Muted, so it does not duck the music":
        "\n↓ Silenciado, por eso no baja la música",
    "\nCtrl+click: into the ▶ queue":
        "\nCtrl+clic: a la cola ▶",
    "⚠️ Sample not found, skipped: %s":
        "⚠️ Muestra no encontrada, omitida: %s",
    "⚠️ Queue stopped: none of its samples were found":
        "⚠️ Cola detenida: no se encontró ninguna de sus muestras",
    "⏱ Auto-advance pause extended by %ss.":
        "⏱ Pausa de avance automático alargada %s s.",
    "🎯 Highlight at %s — %d mark(s). ✔ Done editing arms the stop.":
        "🎯 Momento culminante en %s — %d marca(s). ✔ Terminar edición activa la parada.",
    "🎯 PD highlight %d marked at %s (stop set to #%s)":
        "🎯 Momento culminante PD %d marcado en %s (parada en #%s)",
    "🏁  %s finished": "🏁  %s terminado",
    "🏁 %s finished — auto-advance stopped.":
        "🏁 %s terminado — avance automático detenido.",
    "Can't cue — file not found: %s":
        "No se puede preparar — archivo no encontrado: %s",
    "⏸ Cued %s — press ⏯ to play. — ⏭ walks the playlist":
        "⏸ %s preparado — pulsa ⏯ para reproducir. — ⏭ recorre la lista",
    "⏸ Cued %s — press ⏯ to play.":
        "⏸ %s preparado — pulsa ⏯ para reproducir.",
    "the %s %s of this round": "el %s %s de esta ronda",
    "this %s": "este %s",
    "🎚 TSO tempo: %s %s → T%s (target T%s from %s)":
        "🎚 Tempo TSO: %s %s → T%s (objetivo T%s de %s)",
    "⏸  cued: %s": "⏸  preparado: %s",
    "↩ Picked up at %s.": "↩ Retomado en %s.",
    "⏸  editing: %s": "⏸  editando: %s",
    "⏸  editing": "⏸  editando",
    "Play length per song: each song is stopped after this time,\n"
    "ramping down over the fade time first. Steps of %s s\n"
    "up to %s; one step further is\n"
    "'full' — no cut, every title plays to its own end.\n"
    "\n"
    "Double-click to type an exact length (e.g. 1:37).":
        "Duración por tema: cada tema se detiene tras este tiempo,\n"
        "bajando antes durante el tiempo de fundido. Pasos de %s s\n"
        "hasta %s; un paso más es\n"
        "«completo» — sin corte, cada título suena hasta su final.\n"
        "\n"
        "Doble clic para escribir una duración exacta (p. ej. 1:37).",
    "Move this highlight 0.1 s earlier": "Adelantar este momento culminante 0,1 s",
    "Move this highlight 0.1 s later": "Retrasar este momento culminante 0,1 s",
    "〰  The waveform shows:": "〰  La forma de onda muestra:",
    "Average level": "Nivel medio",
    "Loudest moments": "Momentos más fuertes",
    "Average level: how loud each stretch is on the whole.\nLoudest moments: the highest peak in each stretch.": "Nivel medio: el volumen general de cada tramo.\nMomentos más fuertes: el pico más alto de cada tramo.",
    "⏱  Titles over an hour read:": "⏱  Títulos de más de una hora:",
    "1:04:00 (hours)": "1:04:00 (horas)",
    "64:00 (minutes)": "64:00 (minutos)",
    "How the player and the mini player show the times of a title\nlonger than 59 minutes, such as a long mix.": "Cómo muestran el reproductor y el minirreproductor los tiempos\nde un título de más de 59 minutos, como un mix largo.",
    "🐞 Bugs & ideas": "🐞 Errores e ideas",
    "Report a bug or suggest a feature as a GitHub issue: %s": "Informa de un error o propón una función como issue en GitHub: %s",
    "open a new issue": "abrir un nuevo issue",
    "No GitHub account? Write to %s": "¿Sin cuenta de GitHub? Escribe a %s",
    "🔌 Drive %s is gone: USB stick unplugged? %d titles can't play until it is back.": "🔌 La unidad %s ha desaparecido: ¿se desconectó la memoria USB? %d títulos no pueden sonar hasta que vuelva.",
    "⚠️ %d titles are gone from disk: moved, renamed or deleted?": "⚠️ %d títulos ya no están en el disco: ¿movidos, renombrados o borrados?",
    "🔌 %d titles are back and can play again.": "🔌 %d títulos han vuelto y pueden sonar de nuevo.",
    "🐂  Keep the pad down while a Paso Doble waits to start":
        "🐂  Mantener el pad bajo mientras un Paso Doble espera para empezar",
    "With 'Start after' set for the Paso Doble, the deck stands still\nbetween the call and the first bar while the couples walk on.\nOn, a 🎶 Background pad stays down through that wait as if the\nmusic already played. Off, it comes back in the wait like after\nany other title.":
        "Con 'Empezar tras' para el Paso Doble, el deck se queda quieto\nentre el anuncio y el primer compás mientras entran las parejas.\nActivado, un pad de 🎶 Fondo se queda bajo durante esa espera,\ncomo si la música ya sonara. Desactivado, vuelve en la espera\ncomo tras cualquier otro título.",
    "Off, a title waits until a 🎛 cartwall pad set to 🎶 Background\nhas faded out completely, then starts into silence. The wait is\nthe fade-out time above, or less if the bed is already going down.\nOn, the title starts at once and plays over the fade-out.":
        "Desactivado, un título espera a que un pad del 🎛 cartwall con\n🎶 Fondo se haya desvanecido del todo, y empieza en silencio. La\nespera es el tiempo de desvanecimiento de arriba, o menos si ya baja.\nActivado, el título empieza enseguida y suena sobre el desvanecimiento.",
    '🔉↓ 🛑  Fading out by button takes:':
        '🔉↓ 🛑  Fundir con el botón dura:',
    "📊  Equalize volume to:": "📊  Igualar volumen a:",
    "The loudness 🔊 Equalize volume brings every title to.\n−14 LUFS is the streaming level: most dance tracks are louder\nand are turned down to it. If the evening is too quiet with the\namplifier at its top, a louder target turns them down less.\nA quiet title is never lifted past −1 dB under full scale,\nwhere its peak is measured. Takes effect from the next title.":
        "La sonoridad a la que 🔊 Igualar volumen lleva cada título.\n−14 LUFS es el nivel del streaming: la mayoría de los temas de baile\nson más fuertes y se bajan hasta él. Si la velada suena demasiado\nbaja con el amplificador al máximo, un objetivo más alto los baja menos.\nUn título suave nunca se sube por encima de −1 dB bajo la escala completa,\ncuando su pico está medido. Se aplica desde el siguiente título.",
    "as the list's fade-out":
        "como el desvanecimiento de la lista",
    "How long these fades take:\n  • 🔉↓ Fade out now\n  • 🛑 Fade out and hold\n  • ⏹ a stop at a set time\n  • closing the app while music plays\nNot the fade at the end of the play length:\nthat one keeps the playlist's own fade-out time.\n0 = these use the playlist's fade-out time as well.":
        'Cuánto duran estos fundidos:\n  • 🔉↓ Fundir ahora\n  • 🛑 Fundir y mantener\n  • ⏹ una parada a una hora fija\n  • cerrar la aplicación mientras suena música\nNo el fundido al final de la duración de reproducción:\nese mantiene el tiempo de fundido de la propia lista.\n0 = estos también usan el tiempo de fundido de la lista.',
    "✂️  Fade a title that ends abruptly over:":
        "✂️  Desvanecer un título que termina de golpe durante:",
    "A title whose file stops in full sound (cut off, no decay) is\ntaken down over this long, ending just before its last moment,\nso the hall hears a fade instead of a cut. Titles that end on\ntheir own decay, like a gong, are left alone.\nOff = no fade: the title plays to the end of its file.":
        "Un título cuyo archivo se corta a pleno volumen (sin cola) se baja\ndurante este tiempo y desaparece justo antes de su último instante, así\nla sala oye un desvanecimiento y no un corte. Los títulos que terminan\ncon su propio decaimiento, como un gong, no se tocan.\nDesactivado = sin desvanecimiento: el título suena hasta el final de su archivo.",
    "🔇  Fade the duck and mute buttons over:":
        "🔇  Desvanecer los botones de atenuar y silenciar durante:",
    "The 🔉 duck and 🔇 mute buttons on the player, and the cartwall's 🔊,\ntake this long to go down and to come back, so the hall hears a\nshort fade instead of a cut. 0 = switch at once.":
        "Los botones 🔉 de atenuar y 🔇 de silenciar del reproductor, y el 🔊 del\ncartwall, tardan este tiempo en bajar y en volver, así la sala oye un\ndesvanecimiento corto y no un corte. 0 = cambiar al instante.",
    "🔈  Duck under a voice or pad over:":
        "🔈  Bajar bajo una voz o pad durante:",
    "back up over:":
        "volver a subir durante:",
    "How fast the music gets out of the way when the announcer speaks\nor a 🎛 cartwall pad plays, and how fast it comes back after.\nShort down keeps a pad's first beat clear; a slow way up keeps\nthe return from being an event of its own. The 🔉 Duck button\nis not ramped: it is immediate.":
        "Qué tan rápido se aparta la música cuando habla el locutor o suena\nun pad del 🎛 cartwall, y qué tan rápido vuelve después. Bajar\nrápido deja libre el primer golpe del pad; subir despacio evita que\nla vuelta sea un evento en sí. El botón 🔉 Bajar no tiene rampa:\nactúa al instante.",
    "🥇  Final: the music plays on":
        "🥇  Final: la música sigue sonando",
    "After the play length has faded a title of the final out, it comes back up as background while the couples celebrate — until 🔉↓ fades it, the next title starts or the file ends. Only under ✋ Manual: with ⏭ Auto the ⏸ pause and its music follow each title, and a title of the final ends as always.":
        "Cuando la duración ha fundido un título de la final, vuelve a subir como música de fondo mientras las parejas celebran — hasta que 🔉↓ lo funde, empieza el título siguiente o termina el archivo. Solo en ✋ Manual: con ⏭ Auto cada título va seguido de la ⏸ pausa y su música, y un título de la final termina como siempre.",
    "Off":
        "Desactivado",
    "After the last dance of the final":
        "Tras el último baile de la final",
    "After every dance of the final":
        "Tras cada baile de la final",
    "Which titles of the final come back up after the play\nlength has faded them out. A round is the final when it\nis named Finale, Final or Endrunde.":
        "Qué títulos de la final vuelven a subir después de que la\nduración los haya fundido. Una ronda es la final si se\nllama Finale, Final o Endrunde.",
    "Level:":
        "Nivel:",
    "How loud it comes back, in % of the music's level.":
        "Con qué volumen vuelve, en % del nivel de la música.",
    "Up over:":
        "Subir en:",
    "How long it takes to come back up. 0 = at once.":
        "Cuánto tarda en volver a subir. 0 = al instante.",
    "Down over:":
        "Bajar en:",
    "How long it takes to go down when 🔉↓ fades it.":
        "Cuánto tarda en bajar cuando 🔉↓ lo funde.",
    "quieter":
        "más bajo",
    "louder":
        "más alto",
    "The pause music is a cartwall pad: it plays at its\nown tempo. Back with the next title.":
        "La música de pausa es un pad del cartwall: suena a su\npropio tempo. Vuelve con el siguiente título.",
    "Ducks the pause music too.":
        "Baja también la música de pausa.",
    "Volume %s %s — hold to glide":
        "Volumen %s %s — mantén pulsado para deslizar",
    "Duck to %d %%, again to mute, again back to full":
        "Bajar al %d %%, otra vez silenciar, otra vez volver al máximo",
    "🎶 Pause music: the cartwall's ▶ queue plays its 🎶 Background pads.":
        "🎶 Música de pausa: la cola ▶ de la cartwall toca sus pads 🎶 Fondo.",
    "🎶 Pause music: off for a wishlist, its pauses stay silent.":
        "🎶 Música de pausa: desactivada en una lista de deseos, sus pausas quedan en silencio.",
    "mute":
        "silencio",
    "🌙  Then:":
        "🌙  Después:",
    "A closing song that plays once the stop has ended the music —\n\"Who moved the clock today\". It plays at the music's volume to\nits end (🔉↓ fades it); then the next title waits for ⏯.\nOnly after the planned stop, never after ⏹ by hand.":
        "Una canción de cierre que suena cuando la parada ha terminado la música —\n\"Who moved the clock today\". Suena al volumen de la música\nhasta su final (🔉↓ la desvanece); después el siguiente título espera a ⏯.\nSolo tras la parada planificada, nunca tras ⏹ a mano.",
    "No closing song":
        "Sin canción de cierre",
    "⏹ Stopped as planned — 🌙 the closing song plays, then ⏯ the next title.":
        "⏹ Parado según lo previsto — 🌙 suena la canción de cierre, luego ⏯ el siguiente título.",
    "🌙 Closing song not found: %s":
        "🌙 Canción de cierre no encontrada: %s",
    "📄  Move to page":
        "📄  Mover a la página",
    "“%s” is full: %d of %d pads were moved.":
        "«%s» está llena: se movieron %d de %d pads.",
    "🔠  Text size:":
        "🔠  Tamaño del texto:",
    "🏅 Background: entrance & awards":
        "🏅 Fondo: entrada y premios",
    "<b>🏅 Background: entrance & awards</b> — a title with one of these words in its file or folder name, title or comment, comma-separated:":
        "<b>🏅 Fondo: entrada y premios</b> — un título con una de estas palabras en el nombre del archivo o carpeta, el título o el comentario, separadas por comas:",
    "Upper or lower case does not matter, and a part of a word is\nenough: 'Award' also finds '(Background Award)'. Shown under\n🏅 in the library's category filter and kept out of generated\nplaylists. Leave it empty to go by the folders below only.":
        "Da igual mayúsculas o minúsculas, y basta con parte de una\npalabra: 'Award' también encuentra '(Background Award)'. Se ve\nbajo 🏅 en el filtro de categorías de la biblioteca y queda fuera\nde las listas generadas. Déjalo vacío para usar solo las carpetas.",
    "…and every title in these folders and below, one folder per line:":
        "…y cada título en estas carpetas y debajo, una carpeta por línea:",
    "Entrance and award music folder":
        "Carpeta de música de entrada y premios",
    "Delete the highlight at %s s": "Borrar el momento culminante en %s s",
    "⚡ Tempo: measured ~%s vs label %s bpm (off %s%%)":
        "⚡ Tempo: medido ~%s frente a %s bpm indicado (desvío %s%%)",
    "label": "indicado",
    "measured": "medido",
    "🐢 Too slow: T%s (%s), TSO %s-%s":
        "🐢 Demasiado lento: T%s (%s), TSO %s-%s",
    "🐇 Too fast: T%s (%s), TSO %s-%s":
        "🐇 Demasiado rápido: T%s (%s), TSO %s-%s",
    "⏱ Short: real play %s — %s file minus %ss silence (≤ %s)":
        "⏱ Corto: duración real %s — archivo de %s menos %s s de silencio (≤ %s)",
    "⏱ Short: %s (≤ %s play length)": "⏱ Corto: %s (≤ %s de duración)",
    "⏳ Long: %s (> %s)": "⏳ Largo: %s (> %s)",
    "🔇 Hiss: never quieter than %s dB (> %s dB)":
        "🔇 Ruido: nunca por debajo de %s dB (> %s dB)",
    "“%s”: uneven dance counts — ": "«%s»: número de bailes desigual — ",
    "%s %d/%d (missing in heat ": "%s %d/%d (falta en el grupo ",
    "“%s”": "«%s»",
    " has %d heats, expected 1.": " tiene %d grupos, se esperaba 1.",
    " has %d heats, expected 2.": " tiene %d grupos, se esperaban 2.",
    "“%s”: %s heats differ by %d takte (allowed: 1) — ":
        "«%s»: los grupos de %s difieren en %d compases (permitido: 1) — ",
    "heat %d: T%s “%s”": "grupo %d: T%s «%s»",
    "“%s” — %s": "«%s» — %s",
    "🧩 “%s” %s heats differ by %d takte (allowed: 1)":
        "🧩 «%s»: los grupos de %s difieren en %d compases (permitido: 1)",
    "title": "título",
    "dance": "baile",
    "takt": "compás",
    "year": "año",
    "genre": "género",
    "classes": "clases",
    "christmas": "Navidad",
    "ID3 title": "título ID3",
    "artist": "intérprete",
    "length": "duración",
    "album": "álbum",
    "markers": "marcas",
    "🧒 %d title(s) not for kids left out.":
        "🧒 %d título(s) no aptos para niños omitidos.",
    "⚠ %s: only %d proven song(s) — finals need %d; expect fresh fill-ins.":
        "⚠ %s: solo %d tema(s) probado(s) — las finales necesitan %d; cuenta con relleno nuevo.",
    "♪ %s: no track near the ideal %s bpm.":
        "♪ %s: ningún tema cerca del tempo ideal de %s bpm.",
    "✦ %d/%d songs are fresh (%d%% new).":
        "✦ %d/%d temas son nuevos (%d%% nuevos).",
    "⚠ %s could not fill %d of %d slots (%s) — park more tracks there or switch the source back to the Favorites library.":
        "⚠ %s no pudo llenar %d de %d huecos (%s) — aparca más temas ahí o vuelve a poner como fuente la biblioteca de favoritos.",
    "⭐ the open wishlists": "⭐ las listas de deseos abiertas",
    "📅 Day plan: %d competition(s) generated — %d songs locked for the day (Paso Doble may repeat)":
        "📅 Plan del día: %d competición(es) generada(s) — %d temas bloqueados para el día (el Paso Doble puede repetirse)",
    "🕑 Seeded from %d past “%s” list(s) — round pool sizes: %s":
        "🕑 Sembrado a partir de %d lista(s) anterior(es) de «%s» — tamaño del repertorio por ronda: %s",
    "⚠️ No past “%s” lists found — used the whole favorites library instead":
        "⚠️ No se encontraron listas anteriores de «%s» — se usó en su lugar toda la biblioteca de favoritos",
    "🎯 %s: %d tracks  (%s)": "🎯 %s: %d temas  (%s)",
    "↺ swaps with a title from the end, drag-drop replaces":
        "↺ intercambia con un título del final, arrastrar y soltar reemplaza",
    "↺ / drag-drop to replace by timbre":
        "↺ / arrastrar y soltar reemplaza por timbre",
    "🤸 %s: %d tracks  (%s)  — %s": "🤸 %s: %d temas  (%s)  — %s",
    "📂 Importing %s…": "📂 Importando %s…",
    "%d tracks are on the table, %d of them already in an open deck.":
        "Hay %d temas para elegir, %d de ellos ya en un deck abierto.",
    "%d tracks are on the table.": "Hay %d temas para elegir.",
    "💾 Saving %s…": "💾 Guardando %s…",
    "➕  Adding %s tracks…": "➕  Añadiendo %s temas…",
    "🐂  PD in": "🐂  PD en",
    "🐂  PD %s in": "🐂  PD %s en",
    "🐂  Paso Doble in %d s": "🐂  Paso Doble en %d s",
    "⚠ Could not play: %s": "⚠ No se pudo reproducir: %s",
    "the audio engine cannot read the file":
        "el motor de audio no puede leer el archivo",
    "\nTry ⚙ Settings ▸ Sound ▸ 🔊 Audio backend ▸ Windows.":
        "\nPrueba ⚙ Ajustes ▸ Sonido ▸ 🔊 Motor de audio ▸ Windows.",
    "⚠ “%s” could not be played — the audio engine cannot read the file.":
        "⚠ «%s» no se pudo reproducir — el motor de audio no puede leer el archivo.",
    "⚠ The audio engine cannot read these titles: %s":
        "⚠ El motor de audio no puede leer estos títulos: %s",
    "⚠ Playback failed: %s": "⚠ Falló la reproducción: %s",
    "unknown error": "error desconocido",
    "did not start": "no arrancó",
    "⚠ “%s” would not play — skipped to the next title.":
        "⚠ «%s» no se pudo reproducir — se pasó al siguiente título.",
    "⚠ Playback stalled — “%s” reloaded at %s.":
        "⚠ La reproducción se atascó — «%s» recargado en %s.",
    "stalled": "se atascó",
    "Pick up after a crash?":
        "¿Continuar tras un cierre inesperado?",
    "The last session ended while “%s” was playing.\n\nCue it again?":
        "La última sesión terminó mientras sonaba “%s”.\n\n¿Prepararla de nuevo?",
    "🔇 would not play: %s": "🔇 no se pudo reproducir: %s",
    "▴  fold back": "▴  plegar de nuevo",
    "⏹  Stop": "⏹  Detener",
    "Stop the run. A model that is still thinking is cut off and nothing is changed.":
        "Detener la ejecución. Un modelo que aún está pensando se interrumpe y no se cambia nada.",
    "Waiting for the model…": "Esperando al modelo…",
    "Working…": "Trabajando…",
    "Stopping…": "Deteniendo…",
    "Check cancelled — drop or ➕ add files to run it again.":
        "Comprobación cancelada — suelta archivos o añádelos con ➕ para ejecutarla de nuevo.",
    "🧳  Export": "🧳  Exportar",
    "✅ No gaps — every dance × class pool is healthy":
        "✅ Sin huecos — cada repertorio de baile × clase está bien surtido",
    "Unfold the library pane": "Desplegar el panel de la biblioteca",
    "📚 Library browser shown": "📚 Explorador de la biblioteca visible",
    "📚 Library browser hidden": "📚 Explorador de la biblioteca oculto",
    "💾 Saving all playlists…": "💾 Guardando todas las listas…",
    "🧳 Exporting venue bundle…": "🧳 Exportando el paquete del local…",
    "💾 Saving tournament-day playlists…":
        "💾 Guardando las listas del día de torneo…",
    "This list is empty.": "Esta lista está vacía.",
    "This wishlist is empty.": "Esta lista de deseos está vacía.",
    "💾 Saving playlist…": "💾 Guardando la lista…",
    "💾 Saving wishlist…": "💾 Guardando la lista de deseos…",
    "▴ All playlists folded to tabs — click a tab to open one":
        "▴ Todas las listas plegadas en pestañas — haz clic en una pestaña para abrirla",
    "▾ All playlists unfolded": "▾ Todas las listas desplegadas",
    "Open the library pane back up":
        "Volver a abrir el panel de la biblioteca",
    "Collapse the whole pane —\n"
    "📚 Library and 🏆 Tournaments together":
        "Plegar todo el panel —\n"
        "📚 Biblioteca y 🏆 Torneos juntos",
    "📚 Library pane collapsed — the arrow in the tab bar opens it":
        "📚 Panel de la biblioteca plegado — la flecha de la barra de pestañas lo abre",
    "📚 Library pane open": "📚 Panel de la biblioteca abierto",
    "It failed": "Ha fallado",
    "Stopped — nothing was changed.": "Detenido — no se cambió nada.",
    "AI playlist stopped.": "Lista IA detenida.",
    "Why these tracks": "Por qué estos temas",
    "📅 Planning tournament day…": "📅 Planificando el día de torneo…",
    "Playlist not read": "Lista no leída",
    "🎵 Checking music…": "🎵 Comprobando la música…",
    "✅  No tempo / length issues in the current tracks.":
        "✅  Sin problemas de tempo / duración en los temas actuales.",
    "No tracks in any open playlist — drag playlists into the 📂 tab to check loose files.":
        "No hay temas en ninguna lista abierta — arrastra listas a la pestaña 📂 para comprobar archivos sueltos.",
    "Method <span style='color:#b00'>(not used in playlist mode)</span>:":
        "Método <span style='color:#b00'>(no se usa en el modo lista)</span>:",
    "📁 Reading the dropped folder…": "📁 Leyendo la carpeta soltada…",
    "Drop one or more audio files here, or click to browse":
        "Suelta aquí uno o varios archivos de audio, o haz clic para buscar",
    "Empty — switch ✏ Edit on to fill it":
        "Vacío — activa ✏ Editar para llenarlo",
    "Editing ON — drop, drag, recolour and reshape the wall.\n"
    "Switch off before the tournament so nothing moves by accident.":
        "Edición ACTIVADA — suelta, arrastra, cambia colores y remodela la pared.\n"
        "Desactívala antes del torneo para que nada se mueva por accidente.",
    "Locked: pads only fire. Click to edit the wall.":
        "Bloqueada: los pads solo se disparan. Haz clic para editar la pared.",
    "🎛 Cartwall shown": "🎛 Cartwall visible",
    "🎛 Cartwall hidden": "🎛 Cartwall oculta",
    "✏️ Editing highlights — playback paused; scrub to a crash, ⏯ to listen, 🎯 sets a mark at the playhead.":
        "✏️ Editando momentos culminantes — reproducción en pausa; desplázate hasta un golpe, ⏯ para escuchar, 🎯 pone una marca en la posición actual.",
    "✔ Highlights armed — playback pauses at the stop once so you can check it.":
        "✔ Momentos culminantes activados — la reproducción se detiene una vez en la parada para que la compruebes.",
    "🖥 The presenter's screen was disconnected — it opens again when the screen is back.":
        "🖥 Se desconectó la pantalla del presentador — se vuelve a abrir cuando la pantalla vuelve.",
    "⏹ The next title was removed during the pause — nothing was started.":
        "⏹ El siguiente título se quitó durante la pausa — no se inició nada.",
    "✔  Done editing": "✔  Terminar edición",
    "duck": "atenuar",
    "instrumental (🎙️ Demucs-measured)": "instrumental (🎙️ medido con Demucs)",
    "instrumental (🎙️ audio-detected)":
        "instrumental (🎙️ detectado en el audio)",
    "🎄 Christmas": "🎄 Navidad",
    "Similarity": "Similitud",
    "Match": "Coincidencia",
    "Played together": "Tocados juntos",
    "Classes: %s": "Clases: %s",
    "In these matching past lists:":
        "En estas listas anteriores que coinciden:",
    "… +%d more": "… +%d más",
    "In %d of your playlists": "En %d de tus listas",
    "Played in: %s": "Tocado en: %s",
    "▶ This list is playing: this switch decides what follows the title.":
        "▶ Esta lista está sonando: este interruptor decide qué sigue al título.",
    "in the archive since %s": "en el archivo desde %s",
    "%s, sounds like %s (%d%%)": "%s, suena como %s (%d%%)",
    "%s, sounds like %s (%s)": "%s, suena como %s (%s)",
    "sounds like '%s' of the first heat (%s)":
        "suena como «%s» del primer grupo (%s)",
    "sounds like '%s' of the first heat": "suena como «%s» del primer grupo",
    "melody top %d %%": "melodía top %d %%",
    "played %d× at the class": "tocado %d× en la clase",
    "never played at the class": "nunca tocado en la clase",
    "a version of %s, played %d× at the class":
        "una versión de %s — el original sonó %d× en la clase",
    "a version of %s, never played at the class":
        "una versión de %s — el original nunca sonó en la clase",
    "Titles to choose from": "Títulos para elegir",
    "%d from this event's past years, %d from other events' lists of the class, %d new in the archive, %d rarely played at the class (new ones included)":
        "%d de años anteriores de este evento, %d de listas de la clase en otros eventos, %d nuevos en el archivo, %d poco tocados en la clase (nuevos incluidos)",
    "🏆  Event — a whole day of competitions, planned from its history":
        "🏆  Evento — un día entero de competiciones, planificado a partir de su historia",
    "Paste the event's schedule. Every competition gets up to three\n"
    "variants, drawn from the event's earlier editions, the class's\n"
    "lists at other events and titles that sound like those.":
        "Pega el horario del evento. Cada competición recibe hasta tres\n"
        "variantes, sacadas de ediciones anteriores del evento, de las listas\n"
        "de la clase en otros eventos y de títulos que suenan parecido.",
    "Paste the event's schedule, one competition per line:\n"
    "\n"
    "Sa: 10:00 HGR S STD 3-2-1\n"
    "So: 14:00 SEN I S STD (24) 2-1\n"
    "J & J (LW; TG; CC; RB) VR ZR ER 24 - 12 - 6":
        "Pega el horario del evento, una competición por línea:\n"
        "\n"
        "Sa: 10:00 HGR S STD 3-2-1\n"
        "So: 14:00 SEN I S STD (24) 2-1\n"
        "J & J (LW; TG; CC; RB) VR ZR ER 24 - 12 - 6",
    "Competition": "Competición",
    "Dances": "Bailes",
    "Heats per round": "Grupos por ronda",
    "What was read from the schedule. Double-click a cell to correct\n"
    "it — the class (S, A … D), the dance codes, the heats per round.":
        "Lo que se leyó del horario. Doble clic en una celda para corregirla\n"
        "— la clase (S, A … D), los códigos de baile, los grupos por ronda.",
    "Event:": "Evento:",
    "%d editions": "%d ediciones",
    "The event whose earlier editions are its history — the folders\n"
    "of that name in the playlist folder, whatever the year.":
        "El evento cuyas ediciones anteriores son su historia — las carpetas\n"
        "con ese nombre en la carpeta de listas, sea cual sea el año.",
    "Year planned:": "Año planificado:",
    "Editions of this year and later are not used as history.":
        "Las ediciones de este año y posteriores no se usan como historia.",
    "Earlier editions of the event": "Ediciones anteriores del evento",
    "Lists of the same class from other events":
        "Listas de la misma clase en otros eventos",
    "New titles:": "Títulos nuevos:",
    "How much of a variant may be titles that came into the archive in\n"
    "the last 24 months and were never played at the class. \"Like last\n"
    "year\" takes none — it offers them as replacements instead.":
        "Cuánto de una variante pueden ser títulos que entraron en el archivo en\n"
        "los últimos 24 meses y nunca se tocaron en la clase. «Como el año\n"
        "pasado» no toma ninguno — en su lugar los ofrece como sustitutos.",
    "Rarely played:": "Poco tocados:",
    "How much of a variant may be titles played at most twice at the\n"
    "class so far, new ones included, the ones that sound like the\n"
    "played ones first. \"Like last year\" takes none.":
        "Cuánto de una variante pueden ser títulos tocados como mucho dos veces\n"
        "en la clase hasta ahora, nuevos incluidos — primero los que suenan como\n"
        "los tocados. «Como el año pasado» no toma ninguno.",
    "Variants:": "Variantes:",
    "Like last year": "Como el año pasado",
    "Last year, renewed": "El año pasado, renovado",
    "Proven + fresh": "Probados + frescos",
    "Variety": "Variedad",
    "🤖  Let the AI check the drafts": "🤖  Que la IA revise los borradores",
    "The model reads every draft and proposes swaps; each one is\n"
    "checked against the day before it goes in. Without it the\n"
    "computed plan is shown as it is.":
        "El modelo lee cada borrador y propone cambios; cada uno se\n"
        "comprueba contra el día antes de entrar. Sin ella el plan\n"
        "calculado se muestra tal cual.",
    "Event plan": "Plan del evento",
    "No competition could be read from the schedule. Each line\n"
    "needs a class, a style (STD/LAT) or its dances in brackets,\n"
    "and the heats per round, e.g.  'HGR S STD 3-2-1'.":
        "No se pudo leer ninguna competición del horario. Cada línea\n"
        "necesita una clase, un estilo (STD/LAT) o sus bailes entre paréntesis,\n"
        "y los grupos por ronda, p. ej.  «HGR S STD 3-2-1».",
    "Tick at least one variant to plan.":
        "Marca al menos una variante para planificar.",
    "no earlier edition found — the class lists carry the plan":
        "no se encontró ninguna edición anterior — las listas de la clase sostienen el plan",
    "not used": "no usado",
    "%d competitions. Earlier editions: %s":
        "%d competiciones. Ediciones anteriores: %s",
    "Asking again about: %s": "Preguntando de nuevo por: %s",
    "Event": "Evento",
    "The plan": "El plan",
    "🏆 Planning the event…": "🏆 Planificando el evento…",
    "🏆 %d competitions planned in %d variants":
        "🏆 %d competiciones planificadas en %d variantes",
    "The AI's limit held back: %s\n"
    "\n"
    "%s\n"
    "\n"
    "Wait and ask again by itself in %d minutes?":
        "El límite de la IA retuvo: %s\n"
        "\n"
        "%s\n"
        "\n"
        "¿Esperar y volver a preguntar solo dentro de %d minutos?",
    "🏆 Asking the AI again at %s": "🏆 Se vuelve a preguntar a la IA a las %s",
    "1 swap not applied, kept for your choice":
        "1 cambio no aplicado, guardado para que elijas",
    "%d swaps not applied, kept for your choice":
        "%d cambios no aplicados, guardados para que elijas",
    "the AI could not check it — the plan stands":
        "la IA no pudo revisarlo — el plan se mantiene",
    "held back by the AI's limit — ask again later":
        "retenido por el límite de la IA — vuelve a preguntar más tarde",
    "🏆 Event plan": "🏆 Plan del evento",
    "🟦 This event's lists": "🟦 Listas de este evento",
    "🟩 The class lists": "🟩 Listas de la clase",
    "🟨 New titles": "🟨 Títulos nuevos",
    "🟧 Rarely played": "🟧 Poco tocados",
    "⬜ Library": "⬜ Biblioteca",
    "AI: %s": "IA: %s",
    "↺ Replaces '%s' of last year — %s":
        "↺ Reemplaza «%s» del año pasado — %s",
    "↻ Suggested instead: %s — %s": "↻ Propuesto en su lugar: %s — %s",
    "✋ The AI wanted '%s': %s": "✋ La IA quería «%s»: %s",
    "⏳ Ask about the held back now": "⏳ Preguntar ahora por lo retenido",
    "🔁 Second round": "🔁 Segunda ronda",
    "Ask the AI again where a swap was lost, to fill or improve those slots.":
        "Volver a preguntar a la IA donde se perdió un cambio, para llenar o mejorar esos huecos.",
    "Variant:": "Variante:",
    "The earlier editions had no list of this competition — 'like similar competitions' fills it from the class lists 🟩":
        "Las ediciones anteriores no tenían lista de esta competición — «Como competiciones similares» la llena con las listas de la clase 🟩",
    "Like similar competitions": "Como competiciones similares",
    "The variant of the competition in front — each tab keeps its own, ✔ in its header; a click on a column header chooses it too":
        "La variante de la competición de delante — cada pestaña guarda la suya, ✔ en su cabecera; un clic en una cabecera de columna también la elige",
    "Drag a title onto the same dance in another variant to take it over there, within its variant to swap the two":
        "Arrastra un título sobre el mismo baile en otra variante para llevarlo allí, o dentro de su variante para intercambiar los dos",
    "'%s' ⇄ '%s': %s.\n"
    "\n"
    "Swap anyway?":
        "«%s» ⇄ «%s»: %s.\n"
        "\n"
        "¿Intercambiar de todos modos?",
    "▶ A title's ▶ or Space plays it, again stops it; Ctrl+click in the menu one to choose from":
        "▶ El ▶ de un título o Espacio lo reproduce, otra vez lo detiene; Ctrl+clic en el menú, uno para elegir",
    "📅 Into the tournament-day decks": "📅 A los decks del día de torneo",
    "🏆  Open the last plan": "🏆  Abrir el último plan",
    "Show the last event plan side by side again, as you left it —\n"
    "nothing is planned or asked anew.":
        "Muestra de nuevo el último plan del evento lado a lado, tal como lo dejaste —\n"
        "no se planifica ni se pregunta nada de nuevo.",
    "⏳ Held back by the AI's limit: %s":
        "⏳ Retenido por el límite de la IA: %s",
    "⚠ The AI could not check: %s — the plan stands":
        "⚠ La IA no pudo revisar: %s — el plan se mantiene",
    "🔁 A swap was lost at: %s — a second round can fill or improve those slots":
        "🔁 Se perdió un cambio en: %s — una segunda ronda puede llenar o mejorar esos huecos",
    "Double-click or right-click a title for what else fits there.  🟦 event  🟩 class lists  🟨 new  🟧 rarely played  ⬜ library  ↺ replaces last year's title  ↻ a replacement is offered  ✋ the AI wanted another":
        "Doble clic o clic derecho en un título para ver qué más encaja ahí.  🟦 evento  🟩 listas de la clase  🟨 nuevo  🟧 poco tocado  ⬜ biblioteca  ↺ reemplaza el título del año pasado  ↻ se ofrece un sustituto  ✋ la IA quería otro",
    "'Last year, renewed' found no sound-alike to swap here — the same as 'Like last year'":
        "«El año pasado, renovado» no encontró aquí nada que suene parecido para cambiar — igual que «Como el año pasado»",
    "↺ Back to last year: %s": "↺ Volver al año pasado: %s",
    "↻ Take the suggestion: %s": "↻ Aceptar la propuesta: %s",
    "✋ The AI wanted: %s (%s)": "✋ La IA quería: %s (%s)",
    "'%s' %s.\n"
    "\n"
    "Put it in anyway?":
        "«%s» %s.\n"
        "\n"
        "¿Ponerlo de todos modos?",
    "🏆  %s: %d competitions into %d deck(s)":
        "🏆  %s: %d competiciones en %d deck(s)",
    "already plays that day": "ya suena ese día",
    "already plays in that round": "ya suena en esa ronda",
    "is offered for another slot": "se propone para otro hueco",
    "too many swaps": "demasiados cambios",
    "that slot is swapped already": "ese hueco ya está cambiado",
    "belongs to another competition's history": "pertenece al historial de otro torneo",
    "nothing there to offer a replacement for": "ahí no hay nada que reemplazar",
    "📦 Venue pack": "📦 Paquete de sala",
    "Take this desk to another PC in one file: the settings, every deck "
    "and wishlist, the 🎛 cartwall with its pads and keys — and, if you "
    "want, the music they use. Folder settings stay with each PC.":
        "Llevar esta mesa a otro PC en un solo archivo: los ajustes, cada deck "
        "y lista de deseos, el 🎛 Cartwall con sus pads y teclas — y, si "
        "quieres, la música que usan. Los ajustes de carpetas se quedan en cada PC.",
    "📦  Export venue pack…": "📦  Exportar paquete de sala…",
    "📥  Import venue pack…": "📥  Importar paquete de sala…",
    "Save this desk to one file to take to another PC: the settings,\n"
    "every deck and wishlist, the 🎛 cartwall with its pads and keys —\n"
    "and, if you want, the music they use. Folder settings stay with\n"
    "each PC.":
        "Guarda esta mesa en un archivo para llevarla a otro PC: los ajustes,\n"
        "cada deck y lista de deseos, la 🎛 Cartwall con sus pads y teclas —\n"
        "y, si quieres, la música que usan. Los ajustes de carpetas se quedan\n"
        "en cada PC.",
    "Load a venue pack made on another PC. It replaces this PC's\n"
    "settings, decks and cartwall at the next start; what it replaces\n"
    "is kept in a before-venue-import folder next to them.":
        "Carga un paquete de sala hecho en otro PC. Reemplaza los ajustes,\n"
        "los decks y la Cartwall de este PC en el próximo inicio; lo que reemplaza\n"
        "se guarda en una carpeta before-venue-import junto a ellos.",
    "Export venue pack": "Exportar paquete de sala",
    "Import venue pack": "Importar paquete de sala",
    "Include the music files?\n"
    "\n"
    "Yes: the %d track(s) the decks and the cartwall use go into the pack too (%s MB) — the other PC needs nothing else.\n"
    "No: settings, decks and cartwall only — the other PC has the music already.":
        "¿Incluir los archivos de música?\n"
        "\n"
        "Sí: los %d tema(s) que usan los decks y la Cartwall también van al paquete (%s MB) — el otro PC no necesita nada más.\n"
        "No: solo ajustes, decks y Cartwall — el otro PC ya tiene la música.",
    "Venue packs": "Paquetes de sala",
    "📦 Writing the venue pack…": "📦 Escribiendo el paquete de sala…",
    "📥 Unpacking the venue pack…": "📥 Desempaquetando el paquete de sala…",
    "All files": "Todos los archivos",
    "📦 Venue pack cancelled — nothing was written.":
        "📦 Paquete de sala cancelado — no se escribió nada.",
    "📦 Venue pack saved to:\n"
    "%s":
        "📦 Paquete de sala guardado en:\n"
        "%s",
    "%d track(s) included.": "%d tema(s) incluido(s).",
    "⚠ %d track(s) were missing on disk and are not in the pack.":
        "⚠ Faltaban %d tema(s) en el disco y no están en el paquete.",
    "⚠ %d track(s) of the pack were not unpacked: this PC cannot take their file names. They keep the path of the other PC.":
        "⚠ No se han extraído %d tema(s) del paquete: este PC no admite sus nombres de archivo. Conservan la ruta del otro PC.",
    "This is no venue pack:": "Esto no es un paquete de sala:",
    "The pack carries %d music file(s).\n"
    "\n"
    "Yes: unpack them into a folder of this PC — the decks and the cartwall then play them from there.\n"
    "No: leave them in the pack — this PC has the music already (🧭 Fix paths finds it if it lives elsewhere).":
        "El paquete trae %d archivo(s) de música.\n"
        "\n"
        "Sí: desempaquétalos en una carpeta de este PC — los decks y la Cartwall los reproducen desde ahí.\n"
        "No: déjalos en el paquete — este PC ya tiene la música (🧭 Corregir rutas la encuentra si está en otro sitio).",
    "Folder for the venue pack's music":
        "Carpeta para la música del paquete de sala",
    "📥 Venue pack import cancelled.":
        "📥 Importación del paquete de sala cancelada.",
    "The import did not run:": "La importación no se ejecutó:",
    "The venue pack takes over at the next start: settings, decks and cartwall are replaced then, and what they replace is kept in a before-venue-import folder.\n"
    "\n"
    "Anything you change before that is lost.\n"
    "\n"
    "Restart now?":
        "El paquete de sala toma el control en el próximo inicio: entonces se reemplazan los ajustes, los decks y la Cartwall, y lo reemplazado se guarda en una carpeta before-venue-import.\n"
        "\n"
        "Lo que cambies antes se pierde.\n"
        "\n"
        "¿Reiniciar ahora?",
    "Play, skip, fade and fire pads from a phone's browser on this network — no app to install. The server's window shows the address, a QR code that logs the phone in, and the PIN.":
        "Reproducir, saltar, fundir y disparar pads desde el navegador de un móvil en esta red — sin instalar ninguna app. La ventana del servidor muestra la dirección, un código QR que inicia sesión en el móvil y el PIN.",
    "📱  Start Server": "📱  Iniciar servidor",
    "📱  Stop Server": "📱  Detener servidor",
    "Stops the phone remote's server — connected phones lose the remote.":
        "Detiene el servidor del mando del móvil — los móviles conectados pierden el mando.",
    "The phone remote's server is running — click to open or close its window.":
        "El servidor del mando del móvil está en marcha — haz clic para abrir o cerrar su ventana.",
    "The hardware controller is connected — click for its window.":
        "El controlador de hardware está conectado — haz clic para ver su ventana.",
    "Starts the server and opens its window — stop it there again.\n"
    "\n"
    "Only phones on the same network get in, and only with the PIN;\n"
    "wrong PINs lock the phone out for a while.\n"
    "Windows may ask once whether the app may use the network —\n"
    "allow it for private networks.":
        "Inicia el servidor y abre su ventana — se detiene allí mismo.\n"
        "\n"
        "Solo entran móviles de la misma red, y solo con el PIN;\n"
        "los PIN incorrectos bloquean el móvil un rato.\n"
        "Windows puede preguntar una vez si la app puede usar la red —\n"
        "permítelo para redes privadas.",
    "New PIN": "Nuevo PIN",
    "Make up a new PIN — phones that know the old one have to enter it again.":
        "Inventar un PIN nuevo — los móviles que conocen el anterior tienen que introducirlo de nuevo.",
    "📱 Remote":
        "📱 Mando",
    "📱 The phone remote could not start: %s":
        "📱 El mando del móvil no pudo arrancar: %s",
    "📱 Phone remote on — open %s on the phone, PIN %s":
        "📱 Mando del móvil activo — abre %s en el móvil, PIN %s",
    "📱  Phone remote": "📱  Mando del móvil",
    "Scan the code with the phone's camera — it opens the remote, logged in. Or type the address:":
        "Escanea el código con la cámara del móvil — abre el mando con la sesión ya iniciada. O escribe la dirección:",
    "This PC is on more than one network. The first one is the way to\n"
    "the internet, usually the Wi-Fi the phone is on as well.":
        "Este PC está en más de una red. La primera es la salida a\n"
        "internet, normalmente la wifi en la que también está el móvil.",
    "Opens the remote in this PC's browser — a quick test that the server answers.":
        "Abre el mando en el navegador de este PC — una prueba rápida de que el servidor responde.",
    "Nothing turns up in the log when the phone tries? Then a firewall on this PC drops it: allow the program below for private networks (Windows Defender Firewall, or your security suite's own, e.g. Norton → Firewall → Program Control). The phone must be on the same Wi-Fi.%s":
        "¿No aparece nada en el registro cuando el móvil lo intenta? Entonces un cortafuegos de este PC lo descarta: permite el programa de abajo para redes privadas (Firewall de Windows Defender, o el de tu suite de seguridad, p. ej. Norton → Firewall → Control de programas). El móvil debe estar en la misma wifi.%s",
    "Log": "Registro",
    "● Running — port %d": "● En marcha — puerto %d",
    "○ Stopped": "○ Detenido",
    "■  Stop": "■  Detener",
    "▶  Start": "▶  Iniciar",
    "No network found — is this PC on the Wi-Fi?":
        "No se encontró ninguna red — ¿está este PC en la wifi?",
    "Press Start — the code to scan shows up here.":
        "Pulsa Iniciar — aquí aparecerá el código para escanear.",
    "Connecting… the code to scan shows up as soon as guests can reach the page.":
        "Conectando… el código para escanear aparece en cuanto los invitados puedan llegar a la página.",
    "No QR code: the segno package is missing. Type the address instead.":
        "Sin código QR: falta el paquete segno. Escribe la dirección.",
    "▶ Server started on port %(detail)s":
        "▶ Servidor iniciado en el puerto %(detail)s",
    "■ Server stopped": "■ Servidor detenido",
    "%(ip)s opened the page": "%(ip)s abrió la página",
    "✔ %(ip)s logged in with the PIN": "✔ %(ip)s inició sesión con el PIN",
    "✖ %(ip)s sent a wrong PIN": "✖ %(ip)s envió un PIN incorrecto",
    "⛔ %(ip)s locked out for %(detail)s s — too many wrong PINs":
        "⛔ %(ip)s bloqueado durante %(detail)s s — demasiados PIN incorrectos",
    "⛔ New phones refused until a new PIN — too many wrong PINs from the network":
        "⛔ Nuevos móviles rechazados hasta un PIN nuevo — demasiados PIN incorrectos desde la red",
    "⛔ %(ip)s refused — not on the local network":
        "⛔ %(ip)s rechazado — no está en la red local",
    "⚠ Could not start: %(detail)s": "⚠ No se pudo iniciar: %(detail)s",
    "DanceSport Player remote": "Mando de DanceSport Player",
    "Connect": "Conectar",
    "Wrong PIN": "PIN incorrecto",
    "Too many wrong PINs — wait, or ask the desk for a new PIN":
        "Demasiados PIN incorrectos — espera o pide un PIN nuevo en la mesa",
    "No connection to the desk": "Sin conexión con la mesa",
    "Nothing is playing": "No suena nada",
    "Play \"%s\" now? The playing title fades out.":
        "¿Poner \"%s\" ahora? El tema que suena se desvanece.",
    "Stop all pads": "Detener todos los pads",
    "Next": "Siguiente",
    "Fade & hold": "Fundir y mantener",
    "Announce next dance": "Anunciar el siguiente baile",
    "Crossfade": "Fundido cruzado",
    "Menus, buttons and dialogs are in Spanish. Dances and rounds keep their international English names; track names and anything read from your files stay as they are.":
        "Menús, botones y diálogos en español. Los bailes y las rondas conservan sus nombres internacionales en inglés; los títulos y todo lo que se lee de tus archivos se quedan como están.",
    "Menus, buttons and dialogs are in Dutch. Dances and rounds keep their international English names; track names and anything read from your files stay as they are.":
        "Menús, botones y diálogos en neerlandés. Los bailes y las rondas conservan sus nombres internacionales en inglés; los títulos y todo lo que se lee de tus archivos se quedan como están.",
    "Menus, buttons and dialogs are in Russian. Dances and rounds keep their international English names; track names and anything read from your files stay as they are.":
        "Menús, botones y diálogos en ruso. Los bailes y las rondas conservan sus nombres internacionales en inglés; los títulos y todo lo que se lee de tus archivos se quedan como están.",
    '🎛  Controller':
        '🎛  Controlador',
    'Play, skip, fade, set the volume and fire cartwall pads from a USB MIDI controller (e.g. Korg nanoKONTROL2) or a HID one (e.g. a Traktor controller in its native mode). Pick the device, load a profile or click Learn and press the button that should do it.':
        'Reproduce, salta, funde, ajusta el volumen y dispara pads de la cartwall desde un controlador MIDI USB (p. ej. Korg nanoKONTROL2) o uno HID (p. ej. un controlador Traktor en su modo nativo). Elige el dispositivo, carga un perfil o pulsa Aprender y luego el botón que debe hacerlo.',
    '— none —':
        '— ninguno —',
    'Device:':
        'Dispositivo:',
    'Look for devices again':
        'Buscar dispositivos de nuevo',
    'Show all HID devices, not only DJ controllers':
        'Mostrar todos los dispositivos HID, no solo controladores DJ',
    'Presets ▾':
        'Preajustes ▾',
    '📂  Load profile…':
        '📂  Cargar perfil…',
    '💾  Save profile…':
        '💾  Guardar perfil…',
    'Learn':
        'Aprender',
    'Unbind this action':
        'Quitar la asignación',
    '%s — not plugged in':
        '%s — no conectado',
    '● Connected — %s':
        '● Conectado — %s',
    '○ Not connected — %s':
        '○ No conectado — %s',
    'No controller chosen.':
        'Ningún controlador elegido.',
    'Profile: %s':
        'Perfil: %s',
    'own':
        'propio',
    'Press or move a control…':
        'Pulsa o mueve un control…',
    'on the fader — %s':
        'con el fader — %s',
    'Load controller profile':
        'Cargar perfil del controlador',
    'Controller profiles (*.json)':
        'Perfiles de controlador (*.json)',
    'This file is not a controller profile:\n%s':
        'Este archivo no es un perfil de controlador:\n%s',
    'Save controller profile':
        'Guardar perfil del controlador',
    'Could not save the profile:\n%s':
        'No se pudo guardar el perfil:\n%s',
    'not bound':
        'sin asignar',
    'Last: %(control)s = %(value)d%% → %(action)s':
        'Último: %(control)s = %(value)d%% → %(action)s',
    '🎛  Cartwall pad %d':
        '🎛  Pad %d de la cartwall',
    '⏯  Play / pause':
        '⏯  Reproducir / pausa',
    '⏭  Next title':
        '⏭  Siguiente tema',
    '⏮  Previous title':
        '⏮  Tema anterior',
    '⇤  Back to the start (0:00)':
        '⇤  Volver al inicio (0:00)',
    '⏪  Back 10 s':
        '⏪  Retroceder 10 s',
    '⏩  Forward 10 s':
        '⏩  Avanzar 10 s',
    '🔁  Repeat this title on / off':
        '🔁  Repetir este tema sí / no',
    '🔉↓  Fade out now':
        '🔉↓  Fundir ahora',
    '🛑  Fade out and hold':
        '🛑  Fundir y mantener',
    '☕  Fade out, then the pause music':
        '☕  Fundido de salida y luego la música de pausa',
    '🔀  Crossfade into the next title now':
        '🔀  Fundir ahora con el siguiente título',
    '⏱➕  Extend the pause':
        '⏱➕  Alargar la pausa',
    '⏭/✋  Auto-advance / manual':
        '⏭/✋  Avance automático / manual',
    '⏱  Play length shorter':
        '⏱  Duración más corta',
    '⏱  Play length longer':
        '⏱  Duración más larga',
    '🛋  Relaxed on / off':
        '🛋  Gemütlich sí / no',
    '🔉  Duck, mute, back to full':
        '🔉  Bajar, silenciar, volumen completo',
    '🔈  Announce the next dance on / off':
        '🔈  Anunciar el siguiente baile sí / no',
    '🔊  Music volume (fader or knob)':
        '🔊  Volumen de la música (fader o potenciómetro)',
    '⏹  Stop all pads':
        '⏹  Detener todos los pads',
    '⏹  Stop all music at once, without a fade':
        '⏹  Parar toda la música al instante, sin fundido',
    'Play, skip, fade, set the volume and fire cartwall pads from a USB MIDI or HID controller — a profile for the Korg nanoKONTROL2 is built in, any other is learned by pressing its buttons.':
        'Reproduce, salta, funde, ajusta el volumen y dispara pads de la cartwall desde un controlador MIDI o HID USB — el perfil del Korg nanoKONTROL2 viene incluido, cualquier otro se aprende pulsando sus botones.',
    '🎛  Set up…':
        '🎛  Configurar…',
    # 🤸 the practice panel's own name
    "Practice": "Práctica",
    "Practice / Party": "Práctica / Fiesta",
    "🤸  Practice / Party": "🤸  Práctica / Fiesta",
    "🤸  Practice / Party ▾": "🤸  Práctica / Fiesta ▾",
    "Tempo from the file name": "Tempo del nombre de archivo",
    "Tempo from the BPM tag (%s bpm)": "Tempo de la etiqueta BPM (%s bpm)",
    "Tempo from the title tag": "Tempo de la etiqueta de título",
    "🔈  Sound outputs":
        "🔈  Salidas de audio",
    "%s %s is not connected — it plays on the system default.":
        "%s %s no está conectado — suena en el predeterminado del sistema.",
    "🎧 Pre-listen is on the music's own output — every preview is refused.":
        "🎧 La preescucha está en la salida de la música — se rechaza cada preescucha.",
    "🎧 Pre-listen is on the same output as the music — the hall hears every preview.":
        "🎧 La preescucha está en la misma salida que la música — la sala oye cada preescucha.",
    "Every chosen output is plugged in.":
        "Cada salida elegida está conectada.",
    "%s is connected.":
        "%s está conectado.",
    "%s is not connected — plug it in if tonight needs it.":
        "%s no está conectado — conéctalo si esta noche lo necesita.",
    "☀  Screen and sleep":
        "☀  Pantalla y suspensión",
    "While music plays or the presenter screen is up, the screen, the beamer and the computer stay awake.":
        "Mientras suena música o la pantalla del presentador está abierta, la pantalla, el proyector y el ordenador siguen despiertos.",
    "☀ Keep the screen awake is off — an hour nobody touches the desk blanks the screen and the beamer, and may put the computer to sleep.":
        "☀ Mantener la pantalla encendida está desactivado — una hora sin tocar la mesa apaga la pantalla y el proyector, y puede suspender el ordenador.",
    "🧒  Kids' rounds":
        "🧒  Rondas infantiles",
    "No title in the kids' rounds is flagged as not for kids.":
        "Ningún título de las rondas infantiles está marcado como no apto para niños.",
    "%d titles not for kids: %s":
        "%d títulos no aptos para niños: %s",
    "%d titles maybe not for kids: %s":
        "%d títulos quizá no aptos para niños: %s",
    "%d of %d titles have no transcript — run 📝 Analyze lyrics.":
        "%d de %d títulos no tienen transcripción — usa 📝 Analizar letra.",
    "🔋  Power":
        "🔋  Alimentación",
    "🔌 On mains power":
        "🔌 Conectado a la red eléctrica",
    "🔋 On battery: plug in the charger":
        "🔋 Con batería: conecta el cargador",
    "🔋 On battery, %d %%: plug in the charger":
        "🔋 Con batería, %d %%: conecta el cargador",
    "🔴  Not ready — a sound output is not connected.":
        "🔴  No está listo — una salida de audio no está conectada.",
    "⚙  Choose outputs…":
        "⚙  Elegir salidas…",
    "🎛  Open the controller…":
        "🎛  Abrir el controlador…",
    "☀  Keep it awake":
        "☀  Mantener despierto",
    "🔀  Crossfade:":
        "🔀  Fundido cruzado:",
    "crossfade → %s s":
        "fundido cruzado → %s s",
    "crossfade → off":
        "fundido cruzado → desactivado",
    "🔀 The last %s s of a title and the first %s s of the next play together:\nred the one going out, green the one coming in.":
        "🔀 Los últimos %s s de un título y los primeros %s s del siguiente suenan juntos:\nrojo el que sale, verde el que entra.",
    "🔀 No crossfade: one title ends, then the next starts.":
        "🔀 Sin fundido cruzado: un título termina y luego empieza el siguiente.",
    "The next title comes in under the end of the\nlast one — only where the list walks on with\nno pause. Off: one ends, the next starts.":
        "El siguiente título entra bajo el final del\nanterior — solo donde la lista sigue sin\npausa. Desactivado: uno termina, empieza el siguiente.",
    "The last seconds of a title and the first of the next play\ntogether: the old one fades out while the new one fades in,\nso the floor never hears a gap. Only where the list walks on\nby itself with no pause — a heat keeps its gap. Not after a\n🏁 round, a 🔁 title or a 🐂 Paso Doble run to its highlight.\n\nOff: one title ends, then the next starts. Every playlist\nkeeps its own answer.":
        "Los últimos segundos de un título y los primeros del siguiente\nsuenan juntos: el viejo se desvanece mientras entra el nuevo,\nasí la pista nunca oye un hueco. Solo donde la lista sigue\nsola sin pausa — una ronda de competición conserva su hueco.\nNo tras una 🏁 ronda, un título 🔁 ni un 🐂 Paso Doble hasta su clímax.\n\nDesactivado: un título termina y luego empieza el siguiente.\nCada lista conserva su propia respuesta.",
    "How long the two titles play together — half-second steps":
        "Cuánto tiempo suenan juntos los dos títulos — en medios segundos",
    "crossfade curve → %s":
        "curva del fundido → %s",
    "equal power":
        "potencia constante",
    "linear":
        "lineal",
    "S-curve":
        "curva en S",
    "🔀 Equal power: the two titles add up to one steady level\nall the way across — right for two unrelated songs.":
        "🔀 Potencia constante: los dos títulos suman un nivel estable\nde principio a fin — lo adecuado para dos canciones distintas.",
    "🔀 Linear: two straight lines, the way a plain mixer fader\ndoes it — a little quieter in the middle.":
        "🔀 Lineal: dos líneas rectas, como lo hace un fader de mezclador\nsencillo — un poco más bajo en el medio.",
    "🔀 S-curve: steady like equal power, but slow off both ends —\nthe new title is barely there at first, the old one lingers.":
        "🔀 Curva en S: estable como la potencia constante, pero lenta en ambos extremos —\nel título nuevo apenas se oye al principio, el viejo se queda un poco.",
    # ── 📨 Guest requests ──
    "📨  Guest requests":
        "📨  Peticiones de invitados",
    "📨  Guest requests…":
        "📨  Peticiones de invitados…",
    "Guests search the library on their phones and ask for a title, or\nleave a few words — it lands in an inbox, and you put it on the\nwishlist or dismiss it. Nothing a guest sends is played on its own.":
        "Los invitados buscan en la biblioteca desde el móvil y piden un título, o\ndejan unas palabras — llega a una bandeja de entrada, y tú lo pones en la\nlista de deseos o lo descartas. Nada de lo que envía un invitado suena solo.",
    "Guests scan the code with their phone's camera — it opens the request page. Or show them the address:":
        "Los invitados escanean el código con la cámara del móvil — abre la página de peticiones. O enséñales la dirección:",
    "This PC is on more than one network. The first one is the way to\nthe internet, usually the Wi-Fi the guests are on as well.":
        "Este PC está en más de una red. La primera es la salida a\ninternet, normalmente la wifi en la que están también los invitados.",
    "Opens the request page in this PC's browser — a quick test that the server answers.":
        "Abre la página de peticiones en el navegador de este PC — una prueba rápida de que el servidor responde.",
    "New code":
        "Código nuevo",
    "Make up a new event code — older links and photos of the QR code stop working.":
        "Inventar un código de evento nuevo — los enlaces y fotos anteriores del código QR dejan de funcionar.",
    "⭐  To wishlist":
        "⭐  A la lista de deseos",
    "Put the requested title on the first ⭐ wishlist.":
        "Poner el título pedido en la primera ⭐ lista de deseos.",
    "✕  Dismiss":
        "✕  Descartar",
    "Take the request out of the inbox. The guest who asked reads the\nreason picked under \"Your requests\".":
        "Quitar la petición de la bandeja de entrada. Quien la pidió lee el\nmotivo elegido en «Tus peticiones».",
    "Other…":
        "Otro motivo…",
    "No reason":
        "Sin motivo",
    "Dismiss":
        "Descartar",
    "What the guest reads:":
        "Lo que lee el invitado:",
    "Not suitable for this event":
        "No encaja en este evento",
    "Wrong dance or tempo for now":
        "Ahora no toca este baile o este tempo",
    "Already played tonight":
        "Ya ha sonado esta noche",
    "Not in the library":
        "No está en la biblioteca",
    "Inbox":
        "Bandeja de entrada",
    "○ Closed":
        "○ Cerrado",
    "● Open — port %d":
        "● Abierto — puerto %d",
    "Event code: %s":
        "Código del evento: %s",
    "▶ Guest requests open on port %(detail)s":
        "▶ Peticiones de invitados abiertas en el puerto %(detail)s",
    "■ Guest requests closed":
        "■ Peticiones de invitados cerradas",
    "📨 %(ip)s asks for %(detail)s":
        "📨 %(ip)s pide %(detail)s",
    "📨 %(ip)s wishes: %(detail)s":
        "📨 %(ip)s desea: %(detail)s",
    "✖ %(ip)s came with an old code":
        "✖ %(ip)s llegó con un código antiguo",
    "⛔ %(ip)s sent too many requests":
        "⛔ %(ip)s envió demasiadas peticiones",
    "Guest requests — click to open or close the inbox.":
        "Peticiones de invitados — haz clic para abrir o cerrar la bandeja de entrada.",
    "⭐ On the wishlist: %s":
        "⭐ En la lista de deseos: %s",
    "⭐ Already on the wishlist: %s":
        "⭐ Ya está en la lista de deseos: %s",
    "📨 Guest request: %s": "📨 Petición de invitado: %s",
    "📨 Guest wish: %s": "📨 Deseo de invitado: %s",
    "📨 Guest requests could not start: %s":
        "📨 Las peticiones de invitados no pudieron arrancar: %s",
    "Song requests":
        "Peticiones de canciones",
    "Now playing":
        "Suena ahora",
    "Request a song":
        "Pedir una canción",
    "Up next":
        "A continuación",
    "Nothing lined up yet":
        "Todavía no hay nada previsto",
    "Search a title or artist":
        "Busca un título o artista",
    "Loading the titles…":
        "Cargando los títulos…",
    "No matching title — write it as a wish below":
        "Ningún título coincide — escríbelo abajo como deseo",
    "Request":
        "Pedir",
    "Not in the list? Write your wish:":
        "¿No está en la lista? Escribe tu deseo:",
    "Send":
        "Enviar",
    "Thank you — the DJ has your request":
        "Gracias — el DJ tiene tu petición",
    "That was a lot of requests — please wait a few minutes":
        "Han sido muchas peticiones — espera unos minutos, por favor",
    "Requests are closed right now":
        "Las peticiones están cerradas ahora mismo",
    "This link is out of date — scan the current QR code":
        "Este enlace está caducado — escanea el código QR actual",
    "No connection to the DJ — try again in a moment":
        "Sin conexión con el DJ — inténtalo de nuevo en un momento",
    "Guests must be on the same Wi-Fi as this PC — or on its hotspot.":
        "Los invitados deben estar en la misma Wi-Fi que este PC — o en su punto de acceso.",
    "Nothing turns up in the log when a phone on the Wi-Fi tries? Then a firewall on this PC drops it: allow the program below for private networks.%s":
        "¿No aparece nada en el registro cuando lo intenta un móvil en la Wi-Fi? Entonces un cortafuegos de este PC lo bloquea: permite el programa de abajo en redes privadas.%s",
    "The https address works on mobile data too, and on any Wi-Fi. It is new on every start — show the fresh QR code.":
        "La dirección https funciona también con datos móviles y en cualquier Wi-Fi. Cambia en cada inicio — muestra el código QR nuevo.",
    "Guests reach the page:":
        "Los invitados llegan a la página:",
    "Wi-Fi only":
        "Solo Wi-Fi",
    "Wi-Fi and mobile data (Cloudflare tunnel)":
        "Wi-Fi y datos móviles (túnel de Cloudflare)",
    "Wi-Fi only: guests must be on the same Wi-Fi as this PC, or on its hotspot.\nCloudflare tunnel: a public https address leads to this PC as well —\nno account and no router setup; it changes with every start.\nNeeds the free cloudflared program (asked for on the first start).":
        "Solo Wi-Fi: los invitados deben estar en la misma Wi-Fi que este PC o en su punto de acceso.\nTúnel de Cloudflare: una dirección https pública también lleva a este PC —\nsin cuenta y sin configurar el router; cambia en cada inicio.\nNecesita el programa gratuito cloudflared (se pregunta en el primer inicio).",
    "The tunnel needs Cloudflare's free cloudflared program (about 55 MB). Download it now from Cloudflare's releases on GitHub?\n\nIt goes to: %s":
        "El túnel necesita el programa gratuito cloudflared de Cloudflare (unos 55 MB). ¿Descargarlo ahora desde las versiones de Cloudflare en GitHub?\n\nSe guarda en: %s",
    "Then download cloudflared yourself from\n%s\nand put it next to the program, as %s in:\n%s\n\nUntil then choose Wi-Fi only.":
        "Entonces descarga cloudflared tú mismo desde\n%s\ny ponlo junto al programa, como %s en:\n%s\n\nHasta entonces elige «Solo Wi-Fi».",
    "Downloading cloudflared…":
        "Descargando cloudflared…",
    "Download it yourself instead from <a href=\"%s\">Cloudflare's releases on GitHub</a>:":
        "Descárgalo tú mismo desde <a href=\"%s\">las versiones de Cloudflare en GitHub</a>:",
    "Take <b>%s</b>, double-click it to unpack it, and put the <b>cloudflared</b> inside into:":
        "Toma <b>%s</b>, haz doble clic para descomprimirlo y pon el <b>cloudflared</b> que contiene en:",
    "Take <b>%s</b> and save it as <b>%s</b> in:":
        "Toma <b>%s</b> y guárdalo como <b>%s</b> en:",
    "Then make it runnable: <code>chmod +x %s</code>":
        "Después hazlo ejecutable: <code>chmod +x %s</code>",
    "Or, with Homebrew: <code>brew install cloudflared</code>":
        "O con Homebrew: <code>brew install cloudflared</code>",
    "Then start again. Until then choose Wi-Fi only.":
        "Después inicia de nuevo. Hasta entonces elige «Solo Wi-Fi».",
    "The download failed: %s":
        "La descarga ha fallado: %s",
    "● Open — port %d, waiting for Cloudflare…":
        "● Abierto — puerto %d, esperando a Cloudflare…",
    "🌐 Connecting to Cloudflare…":
        "🌐 Conectando con Cloudflare…",
    "🌐 Public address: %(detail)s":
        "🌐 Dirección pública: %(detail)s",
    "⚠ The tunnel ended (exit code %(detail)s) — guests on mobile data are cut off":
        "⚠ El túnel se ha cerrado (código de salida %(detail)s) — los invitados con datos móviles quedan fuera",
    "⚠ cloudflared not found — guests reach the page on the Wi-Fi only":
        "⚠ No se encontró cloudflared — los invitados solo llegan a la página por Wi-Fi",
    "⚠ The tunnel could not start: %(detail)s":
        "⚠ El túnel no pudo iniciarse: %(detail)s",
    "The phone reaches the desk:":
        "El móvil llega a la mesa:",
    "Wi-Fi only: the phone must be on the same Wi-Fi as this PC, or on its hotspot.\nCloudflare tunnel: a public https address leads to this PC as well —\nno account and no router setup; it changes with every start, and\nthe PIN grows to 8 digits. Needs the free cloudflared program.":
        "Solo Wi-Fi: el móvil debe estar en la misma Wi-Fi que este PC o en su punto de acceso.\nTúnel de Cloudflare: una dirección https pública también lleva a este PC —\nsin cuenta y sin configurar el router; cambia en cada inicio, y\nel PIN pasa a 8 cifras. Necesita el programa gratuito cloudflared.",
    "The https address works on mobile data too, and on any Wi-Fi. It is new on every start — scan the fresh QR code. Whoever has the address still needs the PIN.":
        "La dirección https funciona también con datos móviles y en cualquier Wi-Fi. Es nueva en cada inicio: escanea el código QR nuevo. Quien tenga la dirección sigue necesitando el PIN.",
    "On Wi-Fi the PIN travels unencrypted: anyone on the same network can read it. On a network you do not trust, use the Cloudflare tunnel.":
        "En la Wi-Fi el PIN viaja sin cifrar: cualquiera en la misma red puede leerlo. En una red de la que no te fíes, usa el túnel de Cloudflare.",
    "● Running — port %d, waiting for Cloudflare…":
        "● En marcha — puerto %d, esperando a Cloudflare…",
    "Connecting… the code to scan shows up as soon as the phone can reach the desk.":
        "Conectando… el código para escanear aparece en cuanto el móvil pueda llegar a la mesa.",
    "⚠ The tunnel ended (exit code %(detail)s) — the phone reaches the desk on the Wi-Fi only":
        "⚠ El túnel terminó (código de salida %(detail)s) — el móvil llega a la mesa solo por Wi-Fi",
    "⚠ cloudflared not found — the phone reaches the desk on the Wi-Fi only":
        "⚠ cloudflared no encontrado — el móvil llega a la mesa solo por Wi-Fi",
    "Song request?":
        "¿Peticiones?",
    "🖥  Show the QR code on the presenter screen":
        "🖥  Mostrar el código QR en la pantalla del presentador",
    "While guest requests are open, the presenter screen shows the code in\nits corner — guests scan it from the floor.":
        "Mientras las peticiones están abiertas, la pantalla del presentador\nmuestra el código en su esquina — los invitados lo escanean desde la pista.",
    "🎉  Put requested titles into the party list by themselves":
        "🎉  Poner los temas pedidos en la lista de fiesta automáticamente",
    "A requested title takes the place of a planned title of its dance in the\nnext round that has one (a social dance: the next social round), one\nrequest per round, guests in turn. ↶ Undo takes it back.\nEach guest's phone can ask for %d titles; New code or ↺ Reset counts\nstarts again. One network address gets three phones' worth at most,\nwith the tunnel thirty.\nWishes in words, and titles the list has no place for, stay in the inbox.":
        "Un tema pedido ocupa el lugar de un tema previsto de su baile en la\nsiguiente ronda que lo tenga (un baile social: la siguiente ronda social),\nuna petición por ronda, los invitados por turnos. ↶ Deshacer lo revierte.\nEl móvil de cada invitado puede pedir %d temas; «Código nuevo» o ↺ «Reiniciar contadores»\nempiezan de nuevo. Una dirección de red recibe como máximo lo de tres móviles,\ncon el túnel lo de treinta.\nLos deseos escritos y los temas sin sitio en la lista se quedan en la bandeja de entrada.",
    "Set aside for guest requests": "Apartado por peticiones de invitados",
    "🎉 Guest request into the party list: %s":
        "🎉 Petición de invitado en la lista de fiesta: %s",
    "⛔ %(ip)s asked for more titles than one guest may tonight":
        "⛔ %(ip)s pidió más temas de los que un invitado puede pedir esta noche",
    "↺  Reset counts":
        "↺  Reiniciar contadores",
    "Every guest may ask for titles again — the code stays, so the QR code\nand its photos keep working.":
        "Cada invitado puede volver a pedir temas; el código no cambia, así que el código QR\ny sus fotos siguen funcionando.",
    "↺ Every guest's count starts again":
        "↺ El recuento de cada invitado empieza de nuevo",
    "🎉 %(detail)s — into the party list":
        "🎉 %(detail)s — a la lista de fiesta",
    "🎉 %(detail)s — in the party list already":
        "🎉 %(detail)s — ya está en la lista de fiesta",
    "🎉 %(detail)s — waits for a free round":
        "🎉 %(detail)s — espera una ronda libre",
    "That is all the songs one guest can request tonight":
        "Un invitado no puede pedir más temas esta noche",
    "Your requests":
        "Tus peticiones",
    "Your name (optional) — the DJ sees it with your requests":
        "Tu nombre (opcional): el DJ lo ve junto a tus peticiones",
    "Coming up in about {n} songs":
        "Suena dentro de unos {n} temas",
    "Already planned — in about {n} songs":
        "Ya previsto — dentro de unos {n} temas",
    "Waiting for a free spot":
        "Esperando un hueco libre",
    "Sent to the DJ":
        "Enviada al DJ",
    "Show more ({n} left)":
        "Ver más (quedan {n})",
    "You have requested {n} titles tonight, the most one phone can. A wish written below still reaches the DJ.":
        "Esta noche ya has pedido {n} canciones, el máximo por teléfono. Un deseo que escribas abajo sí le llega al DJ.",
    "The phones on this network have used their titles for tonight ({n} each). A wish written below still reaches the DJ.":
        "Los teléfonos de esta red ya han usado sus canciones de esta noche ({n} cada uno). Un deseo que escribas abajo sí le llega al DJ.",
    "Take back":
        "Retirar",
    "Taken back":
        "Retirada",
    "Too late — the DJ has placed or answered it already":
        "Demasiado tarde: el DJ ya la ha programado o respondido",
    "↩ %(ip)s took back %(detail)s":
        "↩ %(ip)s retira %(detail)s",
    "With the DJ":
        "Con el DJ",
    "On the DJ's wishlist":
        "En la lista de deseos del DJ",
    "On the DJ's playlist":
        "En la lista de reproducción del DJ",
    "On the DJ's playlist — in about {n} songs":
        "En la lista de reproducción del DJ — dentro de unas {n} canciones",
    "Not this time":
        "Esta vez no",
    "Playing now":
        "Sonando ahora",
    "Played":
        "Ya sonó",
    "refused":
        "rechazado",
    "Music folder":
        "Carpeta de música",
    "Where is your dance music?":
        "¿Dónde está tu música de baile?",
    "Use this folder":
        "Usar esta carpeta",
    "Choose another folder…":
        "Elegir otra carpeta…",
    "Every start reads the MP3 files in this folder and in all\n"
    "folders below it. The first start reads each file once,\n"
    "which takes long on a whole drive or an external disk,\n"
    "so pick the folder that holds your dance music.\n\n"
    "Found: %s\n\n"
    "You can change it at any time under ⚙ Settings → 📚 Library.":
        "Cada inicio lee los archivos MP3 de esta carpeta y de todas\n"
        "las carpetas que contiene. El primer inicio lee cada archivo una vez,\n"
        "lo que tarda mucho en una unidad entera o un disco externo,\n"
        "así que elige la carpeta que contiene tu música de baile.\n\n"
        "Encontrada: %s\n\n"
        "Puedes cambiarlo en cualquier momento en ⚙ Ajustes → 📚 Biblioteca.",
    "Name the folder for the bundle on “%s”:":
        "Nombre de la carpeta del paquete en «%s»:",
    "Make a folder named after the tournament in “%s”?":
        "¿Crear una carpeta con el nombre del torneo en «%s»?",
    "📁  Create folder":
        "📁  Crear carpeta",
    "Straight into “%s”":
        "Directamente en «%s»",
    "📦 Venue pack: this desk for another PC…":
        "📦 Paquete de sala: esta mesa para otro PC…",
    "⭐ Include wishlists (%d)":
        "⭐ Incluir listas de deseos (%d)",
    "Each ⭐ wishlist with titles in it gets its own numbered\n"
    "folder in the bundle, beside the playlists.":
        "Cada ⭐ lista de deseos con temas tiene su propia carpeta\n"
        "numerada en el paquete, junto a las listas.",
    "One file with the settings, every deck and wishlist and the\n"
    "cartwall, the music they use if you want: the same as\n"
    "⚙ Settings → 📦 Venue pack → Export venue pack….":
        "Un archivo con los ajustes, cada deck y lista de deseos y la\n"
        "Cartwall, con la música que usan si quieres: lo mismo que\n"
        "⚙ Ajustes → 📦 Paquete de sala → Exportar paquete de sala….",
    "📚 Listing the library folder…":
        "📚 Leyendo la carpeta de música…",
    "📚 Library: %s / %s files":
        "📚 Biblioteca: %s / %s archivos",
    "📚 The library is still loading — this works once it is done.":
        "📚 La biblioteca aún se está cargando; esto funciona cuando termine.",
    "🎯  Focus playlist 1":
        "🎯  Enfocar la lista de reproducción 1",
    "🎯  Focus playlist 2":
        "🎯  Enfocar la lista de reproducción 2",
    "🎯  Focus playlist 3":
        "🎯  Enfocar la lista de reproducción 3",
    "🎯  Focus playlist 4":
        "🎯  Enfocar la lista de reproducción 4",
    "🎯  Focus playlist 5":
        "🎯  Enfocar la lista de reproducción 5",
    "🎯  Focus playlist 6":
        "🎯  Enfocar la lista de reproducción 6",
    "🎯  Focus playlist 7":
        "🎯  Enfocar la lista de reproducción 7",
    "🎯  Focus playlist 8":
        "🎯  Enfocar la lista de reproducción 8",
    "🎯  Focus wishlist 1":
        "🎯  Enfocar la lista de deseos 1",
    "🎯  Focus wishlist 2":
        "🎯  Enfocar la lista de deseos 2",
    "🎯  Focus wishlist 3":
        "🎯  Enfocar la lista de deseos 3",
    "🎯  Focus wishlist 4":
        "🎯  Enfocar la lista de deseos 4",
    "📚  Focus the library":
        "📚  Enfocar la biblioteca",
    "🔄  Browse the list (endless knob)":
        "🔄  Recorrer la lista (mando sin fin)",
    "🔄  Browse the cartwall pads (endless knob)":
        "🔄  Recorrer los pads del cartwall (mando sin fin)",
    "◀  Previous cartwall pad":
        "◀  Pad anterior del cartwall",
    "▶  Next cartwall pad":
        "▶  Pad siguiente del cartwall",
    "▶  Play the cartwall pad under the cursor":
        "▶  Reproducir el pad del cartwall bajo el cursor",
    "Ctrl + Alt + Return":
        "Ctrl + Alt + Intro",
    "⬆  Browse up":
        "⬆  Subir en la lista",
    "⬇  Browse down":
        "⬇  Bajar en la lista",
    "▶  Play the selected title":
        "▶  Reproducir el título seleccionado",
    "➕  Selected title to the playlist":
        "➕  Título seleccionado a la lista de reproducción",
    "⭐  Selected title to the wishlist":
        "⭐  Título seleccionado a la lista de deseos",
    "➕  This playlist takes a title only dragged onto a slot.":
        "➕  Esta lista solo acepta un título arrastrado a una posición.",
    "Warm-up list: swap the two selected titles of one dance":
        "Lista de calentamiento: intercambiar los dos títulos seleccionados de un baile",
    "Enter":
        "Intro",
    "Play / stop the selected song — in Playing mode also in the list playing, where Space pauses the player":
        "Reproducir / detener el tema seleccionado — en modo Reproducción también en la lista que suena, donde Espacio pausa el reproductor",
    "⏸ Library scan paused: %s / %s files":
        "⏸ Escaneo de la biblioteca en pausa: %s / %s archivos",
    "⏹ Stopping the library scan…":
        "⏹ Deteniendo el escaneo de la biblioteca…",
    "Pause the library scan":
        "Pausar el escaneo de la biblioteca",
    "Go on with the library scan":
        "Continuar el escaneo de la biblioteca",
    "Stop the library scan and use the titles read so far; the next start scans the rest":
        "Detener el escaneo de la biblioteca y usar los temas leídos hasta ahora; el próximo inicio escanea el resto",
    "⭐ Favorites":
        "⭐ Favoritos",
    "🌐 Whole library":
        "🌐 Toda la biblioteca",
    "⏳ Whole library…":
        "⏳ Toda la biblioteca…",
    "The whole library is still loading in the background.\nIt is listed here when it is there; keep working meanwhile.":
        "Toda la biblioteca aún se está cargando en segundo plano.\nAparecerá aquí en cuanto esté lista; mientras tanto puedes seguir trabajando.",
    "🌐 The whole library is still loading — it is listed when it is there.":
        "🌐 Toda la biblioteca aún se está cargando — aparecerá en cuanto esté lista.",
    "🌐 Loading the whole library…":
        "🌐 Cargando toda la biblioteca…",
    "🌐 Listing the whole library: %s / %s titles":
        "🌐 Listando toda la biblioteca: %s / %s títulos",
    "📚 Listing the library: %s / %s titles":
        "📚 Listando la biblioteca: %s / %s títulos",
    "Listing the whole music repository.\nClick to go back to the favorites library.":
        "Muestra todo el repositorio de música.\nHaz clic para volver a la biblioteca de favoritos.",
    "Listing the favorites library.\nClick to list the whole music repository instead.":
        "Muestra la biblioteca de favoritos.\nHaz clic para mostrar todo el repositorio de música.",
    '🔄  Scan repository for new titles':
        '🔄  Buscar títulos nuevos en el repositorio',
    'Walk the whole music repository folder and read the tags of new and\nchanged files, so 🌐 Whole library in the library pane and the global\nsearch know every title. No audio analysis; the scan runs in the\nbackground, its progress in the status bar.':
        'Recorrer toda la carpeta del repositorio musical y leer las etiquetas de los\narchivos nuevos y modificados, para que 🌐 Toda la biblioteca en el panel de\nla biblioteca y la búsqueda global conozcan todos los títulos. Sin análisis\nde audio; el escaneo se ejecuta en segundo plano, su progreso en la barra de estado.',
    'Scan the whole music repository again for new and changed titles.\nReads the tags only, no audio analysis; the progress shows in the\nstatus bar.':
        'Volver a escanear todo el repositorio musical en busca de títulos nuevos y modificados.\nSolo lee las etiquetas, sin análisis de audio; el progreso aparece en la\nbarra de estado.',
    '🌐 Repository: %s / %s files':
        '🌐 Repositorio: %s / %s archivos',
    'Go on with the repository scan':
        'Continuar el escaneo del repositorio',
    'Pause the repository scan':
        'Pausar el escaneo del repositorio',
    'Stop the repository scan and use the titles read so far; the next scan reads the rest':
        'Detener el escaneo del repositorio y usar los títulos leídos hasta ahora; el próximo escaneo lee el resto',
    '⏹ Stopping the repository scan…':
        '⏹ Deteniendo el escaneo del repositorio…',
    '⏸ Repository scan paused: %s / %s files':
        '⏸ Escaneo del repositorio en pausa: %s / %s archivos',
    '🌐 Listing the repository folder…':
        '🌐 Listando la carpeta del repositorio…',
    '🌐 The repository is being scanned already.':
        '🌐 El repositorio ya se está escaneando.',
    'Scan repository':
        'Escanear repositorio',
    'Another task (a library scan or an analysis) is writing to the database. Let it finish, then try again.':
        'Otra tarea (un escaneo de la biblioteca o un análisis) está escribiendo en la base de datos. Deja que termine y vuelve a intentarlo.',
    "The Paso Doble pick for %s in ⚙ Settings → 🎛 Playsets\n(played in full reads as the 3rd highlight). A change here\nholds for this list only.":
        "La elección de Paso Doble para %s en ⚙ Ajustes → 🎛 Sets de reproducción\n(completo cuenta como el 3.er highlight). Un cambio aquí\nvale solo para esta lista.",
    "🐂 Paso Doble → each round's own pick":
        "🐂 Paso Doble → la elección propia de cada ronda",
    "Advanced: duck, fades and celebration":
        "Avanzado: atenuación, fundidos y celebración",
    "🔉  Duck and mute":
        "🔉  Atenuar y silenciar",
    "🌅  Fading titles in and out":
        "🌅  Fundido de entrada y salida de los títulos",
    "How far the duck goes and how fast, the fade times of every\nkind of fade and how a final's music plays on.\nThe defaults suit most evenings.":
        "Cuánto y con qué rapidez se atenúa, los tiempos de cada tipo\nde fundido y cómo sigue sonando la música de una final.\nLos valores por defecto sirven para casi todas las veladas.",
    "\n🔁 Loop is off in the queue: it plays once":
        "\n🔁 El bucle está desactivado en la cola: suena una vez",
    "➕  − / + buttons beside the volume and tempo sliders":
        "➕  Botones − / + junto a los controles de volumen y tempo",
    "Step the music or the cartwall volume by 2 % a click, the tempo by 0.1 %;\nheld, they glide. Double-click the % readout to type a level instead.":
        "Cambia el volumen de la música o de la cartwall un 2 % por clic, el tempo un 0,1 %;\nmantenidos, se deslizan. Haz doble clic en el valor % para escribir un nivel.",
    "Mute the cartwall, again to bring it back":
        "Silenciar la cartwall; otro clic la recupera",
    "🔌 %d titles are no longer on %s: found on %s, they play from there.":
        "🔌 %d títulos ya no están en %s: encontrados en %s, suenan desde allí.",
    "Every text in the app, menus and tables included.\nAbove 115 % the buttons grow with it.\nRead when the app starts, like the theme.":
        "Todos los textos de la app, también menús y tablas.\nPor encima del 115 % los botones crecen con ellos.\nSe lee al arrancar, como el tema.",
    "< filename >":
        "< nombre de archivo >",
    "How many titles, the one playing now included —\nthe count beside it runs down as they end.":
        "Cuántos títulos, incluido el que suena —\nla cuenta de al lado baja con cada final.",
    "Titles still to end, the one playing now included.":
        "Títulos que aún han de terminar, incluido el que suena.",
    "%d left":
        "quedan %d",
    "🎚  Start the main player's title while the background is still fading out":
        "🎚  Empezar el título del reproductor principal mientras el fondo aún se desvanece",
    "%s — its own length, then plays on":
        "%s — duración propia, luego sigue",
    "Plays on after its length":
        "Sigue sonando tras su duración",
    "These settings are not the ones of the list playing now":
        "Estos ajustes no son los de la lista que suena ahora",
    "These settings are for the picked title, not the one playing now":
        "Estos ajustes son los del título elegido, no los del que suena ahora",
    "Hold:":
        "Mantener:",
    "How long it stays at its dip before it comes back up.\n0 = it comes up at once.":
        "Cuánto tiempo se queda en la bajada antes de volver a subir.\n0 = sube al instante.",
    "Dip to:":
        "Bajar a:",
    "How low the play-length fade takes it before it comes\nback up, in % of the music's level. 0 = all the way down.\nAt most the level it comes back at.":
        "Hasta dónde lo baja el fundido de la duración antes de que\nvuelva a subir, en % del nivel de la música. 0 = hasta el silencio.\nComo mucho el nivel al que vuelve.",
    "Already in this list":
        "Ya está en esta lista",
    "Same recording found":
        "Misma grabación encontrada",
    "These titles you just added are the same recording as titles already in the list. What should happen to each?":
        "Estos títulos que acabas de añadir son la misma grabación que títulos que ya están en la lista. ¿Qué debe pasar con cada uno?",
    "Tab moves through the titles · K = keep both · N = remove the new one · L = remove the one in the list":
        "Tab pasa de un título a otro · K = conservar ambos · N = quitar el nuevo · L = quitar el de la lista",
    "Remove the new one":
        "Quitar el nuevo",
    "Remove the one in the list":
        "Quitar el de la lista",
    "🗑  Removed %d title of the same recording":
        "🗑  Quitado %d título de la misma grabación",
    "🗑  Removed %d titles of the same recording":
        "🗑  Quitados %d títulos de la misma grabación",
    "“%s” is already in this list.":
        "«%s» ya está en esta lista.",
    "Replace: it moves here and “%s” leaves the list.":
        "Reemplazar: el título viene aquí y «%s» sale de la lista.",
    "Replace: it moves here from its old place.":
        "Reemplazar: el título viene aquí desde su sitio anterior.",
    "Swap: it changes places with “%s”.":
        "Intercambiar: cambia de sitio con «%s».",
    "Move it to this slot?":
        "¿Mover a esta posición?",
    "Add here too":
        "Añadir aquí también",
    "Add here too: it plays here and stays at its old place as well.":
        "Añadir también: suena aquí y sigue también en su sitio anterior.",
    "🗑  Remove this title and its slot":
        "🗑  Quitar este título y su posición",
    "🗑  Remove %d selected titles and their slots":
        "🗑  Quitar %d títulos seleccionados y sus posiciones",
    "Remove this song and its slot?":
        "¿Quitar esta canción y su hueco?",
    "Remove %d songs and their slots?":
        "¿Quitar %d canciones y sus huecos?",
    "⬇  Move to the end of the list": "⬇  Mover al final de la lista",
    "⬇  Move %d selected titles to the end":
        "⬇  Mover %d títulos seleccionados al final",
    "⤴  Move up: play next": "⤴  Subir: reproducir a continuación",
    "⤴  Move %d selected titles up: play next":
        "⤴  Subir %d títulos seleccionados: reproducir a continuación",
    "⤵  Move down: play next": "⤵  Bajar: reproducir a continuación",
    "⤵  Move %d selected titles down: play next":
        "⤵  Bajar %d títulos seleccionados: reproducir a continuación",
    "At 100 %%: each click takes back %g dB of the cut 🔊 Equalize volume put on this title, up to its full level":
        "Al 100 %%: cada clic devuelve %g dB del recorte que 🔊 Igualar volumen aplicó a este título, hasta su nivel completo",
    "Right after the playing title; with nothing playing, after the last one played":
        "Justo después del título que suena; si no suena nada, después del último reproducido",
    "Reset the played titles (grey)":
        "Restablecer los títulos reproducidos (grises)",
    "Drag to change the width. Double-click for the automatic width.":
        "Arrastra para cambiar el ancho. Doble clic para el ancho automático.",
    "↔  Expand this wishlist\tCtrl+Shift+E":
        "↔  Ampliar esta lista de deseos\tCtrl+Mayús+E",
    "↔  Show all wishlists again\tCtrl+Shift+E":
        "↔  Mostrar de nuevo todas las listas de deseos\tCtrl+Mayús+E",
    "Ctrl + Shift + E":
        "Ctrl + Mayús + E",
    "Ctrl + Shift + N":
        "Ctrl + Mayús + N",
    "Your notes: opens the sheet with the keyboard in it; from inside the sheet, closes it":
        "Tus notas: abre la hoja con el teclado dentro; desde la hoja, la cierra",
    "The focused wishlist gets the whole area, the others fold to tabs; again: all open":
        "La lista de deseos activa ocupa toda el área, las demás se pliegan en pestañas; otra vez: todas abiertas",
    "Find a title or a genre in the focused list. Enter steps to the next match, Shift + Enter back; Esc closes the bar":
        "Buscar un título o un género en la lista activa. Enter salta a la siguiente coincidencia, Mayús + Enter atrás; Esc cierra la barra",
    "Find title (Ctrl+F)":
        "Buscar título (Ctrl+F)",
    "Genre / dance":
        "Género / baile",
    "Previous match (Shift+Enter)":
        "Coincidencia anterior (Mayús+Enter)",
    "Next match (Enter)":
        "Coincidencia siguiente (Enter)",
    "A word of the title, the tag title or the file name":
        "Una palabra del título, del título de la etiqueta o del nombre de archivo",
    "Highlights every row of the list whose dance or genre matches -\nleave empty to search titles only.":
        "Resalta todas las filas de la lista cuyo baile o género coincide:\ndéjalo vacío para buscar solo títulos.",
    "📅 Tournament day (%d playlist)":
        "📅 Día de torneo (%d lista)",
    "📅 Tournament day (%d playlists)":
        "📅 Día de torneo (%d listas)",
    "🎉 Practice / party list (%d title)":
        "🎉 Lista de práctica / fiesta (%d título)",
    "🎉 Practice / party list (%d titles)":
        "🎉 Lista de práctica / fiesta (%d títulos)",
    "🤖 AI":
        "🤖 IA",
    "Every AI button asks two ways: a CLI on this PC (claude, codex, opencode or a command of your own) and an OpenRouter connection, any model in its list on your own key. The other one steps in when the first fails.":
        "Cada botón de IA pregunta por dos vías: una CLI en este PC (claude, codex, opencode o un comando propio) y una conexión con OpenRouter, cualquier modelo de su lista con tu propia clave. Si la primera falla, entra la otra.",
    "🖥  Which AI answers":
        "🖥  Qué IA responde",
    "Order:":
        "Orden:",
    "CLI first, OpenRouter as fallback":
        "Primero la CLI, OpenRouter como reserva",
    "OpenRouter first, CLI as fallback":
        "Primero OpenRouter, la CLI como reserva",
    "Not found on this PC.":
        "No se encuentra en este PC.",
    "Not a model name this CLI accepts, the old one stays:":
        "Esta CLI no acepta ese nombre de modelo; se queda el anterior:",
    "API key:":
        "Clave API:",
    "From openrouter.ai/keys. Kept on this PC only, never in a venue pack.":
        "De openrouter.ai/keys. Se queda solo en este PC, nunca en un paquete de sede.",
    "The exact model ID. Load models fills this list from the host;\ntype any part of a name to find it.":
        "El ID exacto del modelo. Cargar modelos llena esta lista desde el proveedor;\nescribe parte de un nombre para encontrarlo.",
    "Check transcribed lyrics for kids with Jev (OpenRouter keys only)":
        "Comprobar con Jev si las letras transcritas son aptas para niños (solo claves de OpenRouter)",
    "The lyrics analysis sends each transcript's text and title to\nOpenRouter, where TypeSafe's Jev model judges whether it suits\nchildren. Only those leave this PC, never a folder path.":
        "El análisis de letras envía el texto y el título de cada transcripción a\nOpenRouter, donde el modelo Jev de TypeSafe juzga si es apto para niños.\nSolo eso sale de este PC, nunca una ruta de carpeta.",
    "OpenRouter key for Jev:":
        "Clave de OpenRouter para Jev:",
    "Jev runs on OpenRouter only. Put an OpenRouter key here when the\nAPI key above belongs to another host. Empty: the key above is used\nif it is OpenRouter's. Kept on this PC only.":
        "Jev solo funciona con OpenRouter. Pon aquí una clave de OpenRouter si la\nclave de API de arriba es de otro proveedor. Vacío: se usa la clave de arriba\nsi es de OpenRouter. Solo se guarda en este PC.",
    "maybe not for kids (a mild or sexual word)":
        "quizá no apto para niños (una palabrota suave o una palabra sexual)",
    "AI: not for kids (%s)":
        "IA: no apto para niños (%s)",
    "swearing":
        "palabrotas",
    "drugs":
        "drogas",
    "violence":
        "violencia",
    "Could not fetch the model list: %s":
        "No se pudo obtener la lista de modelos: %s",
    "AI settings":
        "Ajustes de IA",
    "The AI settings could not be saved completely: the file could not be written, or the old API key is still in the credential store. Check the session log.":
        "Los ajustes de IA no se pudieron guardar por completo: no se pudo escribir el archivo, o la clave de API anterior sigue en el almacén de credenciales. Consulta el registro de la sesión.",
    "Session not saved":
        "Sesión sin guardar",
    "The session could not be saved: the autosave file could not be written. Quit anyway and lose the latest changes?":
        "No se pudo guardar la sesión: no se pudo escribir el archivo de autoguardado. ¿Salir de todos modos y perder los últimos cambios?",
    "Asks %s on %s first, the %s CLI after that. ⚙ Settings → 🤖 AI changes it.":
        "Pregunta primero a %s en %s y después a la CLI de %s. Se cambia en ⚙ Ajustes → 🤖 IA.",
    "Runs through the %s CLI set in ⚙ Settings → 🤖 AI, OpenRouter after that. The model and login here only apply to claude.":
        "Funciona con la CLI de %s elegida en ⚙ Ajustes → 🤖 IA y después con OpenRouter. El modelo y el inicio de sesión de aquí solo valen para claude.",
    "🎉  Party list":
        "🎉  Lista de fiesta",
    "🤸  Warm-up list":
        "🤸  Lista de calentamiento",
    "Each kind asks the model for something else: a party list for a\nfull floor, a warm-up list for couples before their competition.":
        "Cada tipo le pide otra cosa al modelo: una lista de fiesta para una\npista llena, una de calentamiento para parejas antes de competir.",
    '🤖  OpenRouter connection':
        '🤖  Conexión con OpenRouter',
    '📁 Folders':
        '📁 Carpetas',
    "Search the transcribed lyrics too: the search box then also finds\n"
    "the titles that sing the typed words, in that order. Only tracks\n"
    "whose lyrics were analysed (⚙ Settings → Analysis) can match.":
        "Buscar también en las letras transcritas: el cuadro de búsqueda\n"
        "encuentra además los temas que cantan las palabras escritas, en ese\n"
        "orden. Solo coinciden los temas con la letra analizada\n"
        "(⚙ Ajustes → Análisis).",
    '📁 All folders':
        '📁 Todas las carpetas',
    'Show the folders beside the list: choosing one lists only the titles\ndirectly in it. Here 🆕 Unplanned hides the planned file itself, and\nthe same music in another folder stays, marked with ♊.':
        'Muestra las carpetas junto a la lista: al elegir una se listan solo\nlos temas que están directamente en ella. Aquí 🆕 Sin planificar oculta\nel archivo planificado, y la misma música en otra carpeta se queda,\nmarcada con ♊.',
    '♊ The same music is planned from another folder':
        '♊ La misma música está planificada desde otra carpeta',
    '🎼 Same recording': '🎼 Misma grabación',
    'A title is playing. Stop it and cue “%s”?':
        'Suena un tema. ¿Detenerlo y preparar “%s”?',
    'A title is playing. Stop it and start “%s”?':
        'Suena un tema. ¿Detenerlo e iniciar “%s”?',
    'Clear highlights':
        'Borrar clímax',
    'Copy the file path of the selected title':
        'Copiar la ruta de archivo del título seleccionado',
    'Edit the tags of the selected title(s)':
        'Editar las etiquetas de los títulos seleccionados',
    'Find a folder…':
        'Buscar una carpeta…',
    'Forget the highlights of this title?\n\nManual marks are lost; 🐂 auto-detection runs again.':
        '¿Olvidar los clímax de este tema?\n\nSe pierden las marcas manuales; la 🐂 detección automática vuelve a ejecutarse.',
    'How the pasted wishes are read and when a wish may be answered with\nsomething else. The search steps are added automatically, because\nthe code depends on them.':
        'Cómo se leen los deseos pegados y cuándo un deseo puede responderse con\notra cosa. Los pasos de búsqueda se añaden automáticamente, porque\nel código depende de ellos.',
    'Keep slot':
        'Conservar el hueco',
    'Remove with slot':
        'Quitar con el hueco',
    'On: a double-click on another title while one is playing\nasks first — No keeps the music on the floor.\nOff: the new title takes over at once.':
        'Encendido: un doble clic en otro título mientras suena uno\npregunta antes — No deja la música en la pista.\nApagado: el nuevo título toma el relevo al instante.',
    'Remove %d songs?':
        '¿Quitar %d temas?',
    'Remove this song?':
        '¿Quitar este tema?',
    'Show the selected title in Explorer':
        'Mostrar el título seleccionado en el Explorador',
    'Sort by name':
        'Ordenar por nombre',
    'Sort by size':
        'Ordenar por tamaño',
    'Sort the folders':
        'Ordenar las carpetas',
    'Stop the playing title?':
        '¿Detener el tema en reproducción?',
    'The list changed meanwhile — nothing done':
        'La lista cambió mientras tanto — no se hizo nada',
    '“%s” is playing now — nothing replaced':
        '«%s» está sonando ahora — no se reemplazó nada',
    '“%s” is playing or comes next — it stays in the list':
        '«%s» está sonando o es el siguiente — se queda en la lista',
    'What a party list is for. It is sent with the task, after the rules,\nand says which of the rules do not apply. Each mode keeps its own text.':
        'Para qué sirve una lista de fiesta. Se envía con la tarea, después de las reglas,\ny dice qué reglas no se aplican. Cada modo conserva su propio texto.',
    'What a warm-up list is for. It is sent with the task, after the\nrules, and says which of the rules do not apply. Each mode keeps\nits own text.':
        'Para qué sirve una lista de calentamiento. Se envía con la tarea, después de\nlas reglas, y dice qué reglas no se aplican. Cada modo conserva\nsu propio texto.',
    'Which tracks suit a higher-class event. It is sent with the task,\nafter the rules, for the B, A and S classes; the lower classes get\nnone. The rounds, heats, dances and tempos are added automatically.':
        'Qué temas encajan en un torneo de las clases superiores. Se envía con la tarea,\ndespués de las reglas, para las clases B, A y S; las clases inferiores\nno lo reciben. Las rondas, grupos, bailes y tempos se añaden automáticamente.',
    'change a value by hand, or press the other set':
        'cambia un valor a mano o pulsa el otro set',
    'double-click → asks before it stops a title':
        'doble clic → pregunta antes de detener un tema',
    'double-click → stops a title without asking':
        'doble clic → detiene un tema sin preguntar',
    '↩  Reset time marker':
        '↩  Restablecer la marca de tiempo',
    '❓  Ask before a double-click stops the title':
        '❓  Preguntar antes de que un doble clic detenga el tema',
    '🎉  Party set off — earlier values back':
        '🎉  Set de fiesta desactivado — vuelven los valores anteriores',
    '🎉  Party set stays on — no earlier values to go back to':
        '🎉  El set de fiesta sigue activo — no hay valores anteriores a los que volver',
    '🏆  Tournament set off — earlier values back':
        '🏆  Set de torneo desactivado — vuelven los valores anteriores',
    '🏆  Tournament set stays on — no earlier values to go back to':
        '🏆  El set de torneo sigue activo — no hay valores anteriores a los que volver',
    '🎉 Party-list prompt (added to the rules):':
        '🎉 Prompt de la lista de fiesta (se añade a las reglas):',
    '🏆 Competition prompt (added to the rules, sent for the B, A and S classes only):':
        '🏆 Prompt de torneo (se añade a las reglas, solo se envía para las clases B, A y S):',
    '📝 Wish-list prompt (added to the rules):':
        '📝 Prompt de la lista de deseos (se añade a las reglas):',
    '🤸 Warm-up-list prompt (added to the rules):':
        '🤸 Prompt de la lista de calentamiento (se añade a las reglas):',
    '🔍  Find a title or genre in this list…\tCtrl+F':
        '🔍  Buscar un título o género en esta lista…\tCtrl+F',
    '🔍  No title of “%s” in this list':
        '🔍  Ningún título de “%s” en esta lista',
    'Not a round pattern — fix it (e.g. 6-3-2-1).':
        'No es un patrón de rondas — corrígelo (p. ej. 6-3-2-1).',
    'Also find the same recording under different file names?\n\nThat reads the sound of %s track(s), about 0.2 s each. You can cancel anytime; results so far are kept.':
        '¿Buscar también la misma grabación con otros nombres de archivo?\n\nPara ello se lee el sonido de %s tema(s), unos 0,2 s cada uno. Puedes cancelar en cualquier momento; los resultados obtenidos se conservan.',
    'The heats of a dance in a round sound alike: the first track is the\nanchor, the others are its nearest by timbre. The final and semifinal\nprefer the titles you played there before.':
        'Las tandas de un baile en una ronda suenan parecido: el primer tema es el\nancla, los demás son sus más cercanos por timbre. La final y la semifinal\nprefieren los temas que ya pusiste allí.',
    'Fresh titles in the early rounds:':
        'Temas nuevos en las primeras rondas:',
    'Share of the heats in the rounds before the semifinal that go to fresh titles. The semifinal and the final keep to the titles you know.':
        'Parte de las tandas de las rondas anteriores a la semifinal que van a temas nuevos. La semifinal y la final se quedan con los temas que conoces.',
    'New (at most 2 years in the library)':
        'Nuevos (como máximo 2 años en la biblioteca)',
    'Rarely played (any age)':
        'Poco puestos (de cualquier antigüedad)',
    'Which titles count as fresh: new ones, or any title that was hardly ever played.':
        'Qué temas cuentan como nuevos: los recientes, o cualquier tema que casi nunca se ha puesto.',
    'Reading Chromaprints…':
        'Leyendo Chromaprints…',
    'Skip greyed titles':
        'Omitir títulos en gris',
    'Leave out the titles another deck already holds — planned or\nplayed (played ones stay in their deck, greyed). The deck this\nrun fills does not count: its content is being replaced.':
        'Omite los títulos que otro deck ya contiene (planificados o\njugados; los jugados siguen en su deck, en gris). El deck que\nrellena esta ejecución no cuenta: su contenido se sustituye.',
    '📁  Chosen library folders':
        '📁  Carpetas de la biblioteca elegidas',
    'Choose…':
        'Elegir…',
    '%d folders chosen':
        '%d carpetas elegidas',
    'No folder chosen':
        'Ninguna carpeta elegida',
    'Draw from these folders':
        'Elegir de estas carpetas',
    'Each folder counts for the titles directly in it,\nnot for the folders below it.':
        'Cada carpeta cuenta por los títulos que contiene directamente,\nno por las carpetas de debajo.',
    '(main folder)':
        '(carpeta principal)',
    '📁 %s — %d titles':
        '📁 %s — %d títulos',
    'Manual — every row can be dragged anywhere, like a playlist.\nClick to get the automatic party list back.':
        'Manual: cada fila se puede arrastrar a cualquier sitio, como en una lista.\nPulsa para recuperar la lista de fiesta automática.',
    'Manual — keep the list as it is and edit it by hand:\nevery row can be dragged anywhere, like a playlist.\nClick again to get the automatic list back.':
        'Manual: deja la lista como está y edítala a mano:\ncada fila se puede arrastrar a cualquier sitio, como en una lista.\nPulsa de nuevo para recuperar la lista automática.',
    '✋ Automatic — the party list is grouped by its rules again':
        '✋ Automático: la lista de fiesta vuelve a agruparse según sus reglas',
    '✋ Manual — every row can be dragged anywhere':
        '✋ Manual: cualquier fila se puede arrastrar a cualquier sitio',
    '📁 the chosen folders':
        '📁 las carpetas elegidas',
    'One button for all sets, named for the one that is on':
        'Un solo botón para todos los sets, con el nombre del que está activo',
    'The play set the panel stands on — 🏆 tournament (gold),\n🎉 party (purple) or 🏃 training (green). A click goes on to the\nnext one in that order, from training back to tournament; with\nnone on, to the tournament set. What each sets is yours to\nchange: ⚙ Settings → 🎛 Playsets.':
        'El set de reproducción en el que está el panel: 🏆 torneo (dorado),\n🎉 fiesta (morado) o 🏃 entrenamiento (verde). Un clic pasa al\nsiguiente en ese orden, del entrenamiento de vuelta al torneo; sin\nninguno activo, al set de torneo. Lo que fija cada uno se cambia en\n⚙ Ajustes → 🎛 Sets de reproducción.',
    '🏆 / 🎉 / 🏃  Play set':
        '🏆 / 🎉 / 🏃  Set de reproducción',
    'pause → %s s':
        'pausa → %s s',
    '🏃  Training set':
        '🏃  Set de entrenamiento',
    'Play a training: every title to its end, one after the other,\nwith a pause of 25 s in between to talk and take position, and\nthe Paso Doble starting 2 s after it is called. What exactly it\nsets is yours to change: ⚙ Settings → 🎛 Playsets.\n\nClicked while lit, it switches itself off: the list goes back to\nthe values it had before the set was pressed.':
        'Reproducir un entrenamiento: cada tema hasta su final, uno tras otro,\ncon una pausa de 25 s entre ellos para hablar y colocarse, y el Paso\nDoble empieza 2 s después de anunciarlo. Lo que fija exactamente se\ncambia en ⚙ Ajustes → 🎛 Sets de reproducción.\n\nSi se pulsa encendido, se apaga: la lista vuelve a los valores de antes.',
    '🏃  Training set — %s':
        '🏃  Set de entrenamiento — %s',
    '🏃  Training set stays on — no earlier values to go back to':
        '🏃  El set de entrenamiento sigue activo — no hay valores anteriores',
    '🏃  Training set off — earlier values back':
        '🏃  Set de entrenamiento apagado — valores anteriores restaurados',
    '🏃  Training set applied':
        '🏃  Set de entrenamiento aplicado',
    "A party's way of playing with a pause between the titles to talk and take position, and a short wait before a Paso Doble.":
        'La forma de reproducir de una fiesta con una pausa entre los temas para hablar y colocarse, y una breve espera antes de un Paso Doble.',
    "Every title of this list plays on after the play length: the\nmusic comes back up while the couples celebrate.\nWorks only with a play length set, not with 'full',\nand only in ✋ Manual, not with ⏭ auto-advance.":
        "Cada tema de esta lista sigue sonando tras el tiempo de reproducción: la\nmúsica vuelve a subir mientras las parejas celebran.\nSolo funciona con un tiempo de reproducción fijado, no con 'completo',\ny solo en ✋ Manual, no con ⏭ avance automático.",
    '↺ Reset to defaults':
        '↺ Restablecer valores por defecto',
    'Puts everything on this tab back on the values the program\nships with. Nothing is saved until you press OK.':
        'Devuelve todo lo de esta pestaña a los valores con los que se\nentrega el programa. No se guarda nada hasta pulsar OK.',
    'Reset to defaults':
        'Restablecer valores por defecto',
    'Put every value on the 🎛 Playsets tab back on the default? Nothing is saved until you press OK.':
        '¿Devolver todos los valores de la pestaña 🎛 Sets de reproducción a los valores por defecto? No se guarda nada hasta pulsar OK.',
    "<b style='color:#d32f2f; font-size:16px'>⚠ LOUD MUSIC ON A HEADSET</b><br><br>The music is set to <b>%d %%</b> on <b>%s</b> (system volume %d %%). That can damage your hearing. Playback waits for your choice.":
        "<b style='color:#d32f2f; font-size:16px'>⚠ MÚSICA ALTA EN AURICULARES</b><br><br>La música está al <b>%d %%</b> en <b>%s</b> (volumen del sistema %d %%). Eso puede dañar tu oído. La reproducción espera tu decisión.",
    'You are asked again only if it gets louder than what you choose now.':
        'Solo se te vuelve a preguntar si sube más de lo que elijas ahora.',
    'Reduce to %d %%':
        'Bajar a %d %%',
    'Keep %d %%':
        'Mantener %d %%',
    '⚠ Loud music on a headset (%d %%): can damage your hearing':
        '⚠ Música alta en auriculares (%d %%): puede dañar el oído',
    "Level, dip and times: ▶ Player → ▸ Advanced.":
        "Nivel, descenso y tiempos: ▶ Reproductor → ▸ Avanzado.",
    "🥇  Celebration — the music plays on":
        "🥇  Celebración — la música sigue",
    "🥇  Celebration: music plays on":
        "🥇  Celebración: la música sigue",
    "After the play length has faded a title out, it can come back up\nas background while the couples celebrate. Which titles do:\nthe 🥇 switch on the ▶ panel, and for the 🏆 tournament set's\nfinals ⚙ Settings → 🎛 Playsets.":
        "Tras el fundido de la duración de juego, un título puede volver\ncomo fondo mientras las parejas celebran. Cuáles lo hacen:\nel interruptor 🥇 del panel ▶ y, para las finales del\nconjunto 🏆 de torneo, ⚙ Ajustes → 🎛 Sets de reproducción.",
    "Clear":
        "Vaciar",
    "Which lists should be emptied? This can't be undone.":
        "¿Qué listas se deben vaciar? Esto no se puede deshacer.",
    "🎚  Playlists (%d)":
        "🎚  Listas (%d)",
    "⭐  Wishlists (%d)":
        "⭐  Listas de deseos (%d)",
    "📅  Tournament day (%d)":
        "📅  Día de torneo (%d)",
    "🤸  Party / competition list (%d titles)":
        "🤸  Lista de fiesta / competición (%d títulos)",
    "Put every value on the 🎛 Cartwall tab back on the default? Nothing is saved until you press OK.":
        "¿Restablecer todos los valores de la pestaña 🎛 Cartwall a los predeterminados? No se guarda nada hasta que pulses OK.",
    "Put the fade times, the duck, the pre-roll, the celebration and the player position back on the default? Nothing is saved until you press OK.":
        "¿Restablecer los tiempos de fundido, el descenso, la pre-escucha, la celebración y la posición del reproductor a los predeterminados? No se guarda nada hasta que pulses OK.",
    "Every title of that source is already in a deck.":
        "Todos los títulos de esa fuente ya están en un deck.",
    "The chosen folders hold no titles.":
        "Las carpetas elegidas no contienen títulos.",
    "Choose at least one library folder first.":
        "Elige primero al menos una carpeta de la biblioteca.",
    "Puts everything on this tab back on the values the program\nships with. Pads keep their own settings. Nothing is saved\nuntil you press OK.":
        "Restablece todo lo de esta pestaña a los valores con los que se\nentrega el programa. Los pads conservan sus propios ajustes. No se\nguarda nada hasta que pulses OK.",
    "Puts the fade times, the duck, the pre-roll, the celebration and the player position back on the values the program ships with. Nothing is saved until you press OK.":
        "Restablece los tiempos de fundido, el descenso, la pre-escucha, la celebración y la posición del reproductor a los valores con los que se entrega el programa. No se guarda nada hasta que pulses OK.",
    "Draw only from the titles in the library folders you tick. A folder counts for the titles directly in it, not below it.":
        "Sacar solo de los títulos de las carpetas de la biblioteca que marques. Una carpeta cuenta por los títulos que contiene directamente, no por los de debajo.",
    "Leave out the titles another deck already holds — planned or played (played ones stay in their deck, greyed).":
        "Omitir los títulos que otro deck ya tiene — previstos o ya sonados (los ya sonados siguen en su deck, en gris).",
    "Ask which lists to empty: every playlist, wishlist and the party /\ncompetition list that has titles, all ticked; untick what to keep.\nTip: Del on a deck's title clears just that one playlist;\nDel on a wishlist's title clears that wishlist.":
        "Pregunta qué listas vaciar: cada lista, lista de deseos y la lista de fiesta /\ncompetición que tenga títulos, todas marcadas; desmarca lo que quieras conservar.\nConsejo: Supr sobre el título de un deck vacía solo esa lista;\nSupr sobre el título de una lista de deseos vacía esa lista de deseos.",
    "Nothing to clear — all lists are empty.":
        "Nada que vaciar — todas las listas están vacías.",
    "🧹 Cleared the chosen lists.":
        "🧹 Listas elegidas vaciadas.",
    "%s already exists.\n\nReplace it?":
        "%s ya existe.\n\n¿Reemplazarlo?",
    "The settings could not be saved.\n\nThey apply until the app is closed. Is the settings folder writable and the disk not full?":
        "No se pudieron guardar los ajustes.\n\nSe aplican hasta que se cierre la aplicación. ¿Se puede escribir en la carpeta de ajustes y el disco no está lleno?",
    "“%s” already exists and holds files.\nReplace writes the playlists over the files of the same name; other files in it stay.\nKeep both saves into a new folder.":
        "«%s» ya existe y contiene archivos.\nReemplazar escribe las listas sobre los archivos del mismo nombre; los demás archivos se conservan.\nConservar ambos guarda en una carpeta nueva.",
    "Already running": "Ya se está ejecutando",
    "DanceSport Planner & Player is already running.\nSwitch to its window; a second copy would overwrite its playlist.":
        "DanceSport Planner & Player ya se está ejecutando.\nCambia a su ventana; una segunda copia sobrescribiría su lista.",
    "Check failed — %s":
        "La comprobación falló — %s",
    "Relaxed (toggle):\nwhile on, a title recorded faster than the top tempo set for its\ndance (⚙ Settings → 🎛 Playsets) is slowed down to it — a Jive at\nT43 plays at T41. Slower titles are left alone.":
        "Tranquilo (interruptor):\nmientras esté activo, un título grabado más rápido que el tempo máximo\nfijado para su baile (⚙ Ajustes → 🎛 Sets de reproducción) se frena\nhasta ese tempo: un Jive a T43 suena a T41. Los títulos más lentos\nno se tocan.",
    "🛋  Relaxed: hold each dance to its top tempo":
        "🛋  Tranquilo: limitar cada baile a su tempo máximo",
    "Takes the TSO button's place on the party list: a title\nrecorded faster than the top tempo set below for its\ndance is slowed down to it. Slower titles are left alone.":
        "Ocupa el lugar del botón TSO en la lista de fiesta: un título grabado\nmás rápido que el tempo máximo fijado abajo para su baile se frena\nhasta ese tempo. Los títulos más lentos no se tocan.",
    "<b>🛋 Relaxed top tempo</b> — what the 🛋 button holds a dance to at a party: a title recorded faster is slowed down to it (Jive T41 instead of T43), a slower one is left alone. <i>No limit</i> leaves the dance as it was recorded.":
        "<b>🛋 Tempo máximo tranquilo</b> — a qué tempo limita el botón 🛋 un baile en una fiesta: un título grabado más rápido se frena hasta él (Jive T41 en lugar de T43), uno más lento no se toca. <i>Sin límite</i> deja el baile como se grabó.",
    "No limit":
        "Sin límite",
    "🛋 Relaxed: %s T%s → T%s":
        "🛋 Tranquilo: %s T%s → T%s",
    "⚠ %s measured at T%s, far over the T%s limit: probably a wrong measure, not slowed":
        "⚠ %s medido en T%s, muy por encima del límite T%s: probablemente mal medido, no se ralentiza",
    "⚠ %s measured at T%s, outside the TSO band T%s–T%s: probably a wrong measure, not pitched":
        "⚠ %s medido en T%s, fuera del rango TSO T%s–T%s: probablemente mal medido, no se ajusta",
    "🔄  Refresh from disk":
        "🔄  Releer desde el disco",
    "What should this pack replace on this PC?":
        "¿Qué debe sustituir este paquete en este PC?",
    "⚙ Settings":
        "⚙ Ajustes",
    "🎼 Decks and playlists":
        "🎼 Decks y listas de reproducción",
    "🎛 Cartwall — pads and keys":
        "🎛 Cartwall — pads y teclas",
    "📝 Notes":
        "📝 Notas",
    "Zip archive (*.zip)":
        "Archivo zip (*.zip)",
    "All lists":
        "Todas las listas",
    "Show only the titles of one list. Save as CSV then writes just those.":
        "Muestra solo los títulos de una lista. «Guardar como CSV» escribe entonces solo esos.",
    "Party list / wishlist: send the selected titles to the end":
        "Lista de calentamiento / lista de deseos: enviar los títulos seleccionados al final",
    "Comparing recordings":
        "Comparando grabaciones",
    "🔭  Find this title…":
        "🔭  Buscar este título…",
    "🔭  No other file with this title found":
        "🔭  No se encontró otro archivo con este título",
    "🔭  Replaced by “%s”":
        "🔭  Reemplazado por «%s»",
    "Find this title":
        "Buscar este título",
    "These files hold the same title. Take which one?":
        "Estos archivos contienen el mismo título. ¿Cuál usar?",
    "“%s” is already planned in another open playlist.\n\nTake it anyway?":
        "«%s» ya está planificado en otra lista abierta.\n\n¿Usarlo de todos modos?",
    "“%s” has a time marker at %s.\nStart it from where?":
        "«%s» tiene una marca de tiempo en %s.\n¿Empezar desde dónde?",
    "↺  Swap with a %s from the end of the list":
        "↺  Cambiar por un %s del final de la lista",
    "↺  Swap with a %s further up…":
        "↺  Cambiar por un %s más arriba…",
    "↺  Swap further up":
        "↺  Cambiar hacia arriba",
    "Swap “%s” with a %s further up: ▶ to hear it first, double-click or ⇅ Swap to take it.":
        "Cambiar «%s» por un %s más arriba: ▶ para escucharlo antes, doble clic o ⇅ Cambiar para tomarlo.",
    "⇅  Swap":
        "⇅  Cambiar",
    "🎧  Profile:":
        "🎧  Perfil:",
    "A profile is a saved set of the outputs below. Main is the hall\n(music on the PA); Rehearsal is everything on the headphones and\nthe hall hears nothing of it. Both always exist; you can add more\nof your own. Switch here, or from the status bar at the bottom\nwhile the app runs.":
        "Un perfil es un conjunto guardado de las salidas de abajo. Main es la sala\n(música en la PA); Rehearsal es todo en los auriculares y la sala no oye\nnada de él. Ambos existen siempre; puedes añadir los tuyos. Cámbialo aquí,\no desde la barra de estado de abajo mientras la app está en marcha.",
    "💾 Save as…":
        "💾 Guardar como…",
    "🗑 Delete":
        "🗑 Eliminar",
    "Main and Rehearsal cannot be deleted.":
        "Main y Rehearsal no se pueden eliminar.",
    "🎧 Save audio profile":
        "🎧 Guardar perfil de audio",
    "Profile name:":
        "Nombre del perfil:",
    "🎧 Delete audio profile":
        "🎧 Eliminar perfil de audio",
    "A profile called %s exists. Replace it?":
        "Ya existe un perfil llamado %s. ¿Reemplazarlo?",
    "Delete the profile %s? Main takes over.":
        "¿Eliminar el perfil %s? Main toma su lugar.",
    "🎧 (no profile)":
        "🎧 (sin perfil)",
    "No audio profile is active — click to choose one.":
        "No hay ningún perfil de audio activo — haz clic para elegir uno.",
    "🎧 Audio profile: %s":
        "🎧 Perfil de audio: %s",
    "Rehearsal profile %s — the hall hears nothing. Click to switch or to stop all music.":
        "Perfil de ensayo %s — la sala no oye nada. Haz clic para cambiar o para parar toda la música.",
    "Audio profile %s — click to switch or to stop all music.":
        "Perfil de audio %s — haz clic para cambiar o para parar toda la música.",
    "🔇 Rehearsal profile %s is on — the hall hears nothing.":
        "🔇 El perfil de ensayo %s está activo — la sala no oye nada.",
    "Collapse every folder — click again to open them all\n(a whole season of weekends is a long tree)":
        "Contraer todas las carpetas — otro clic las abre todas\n(una temporada entera de fines de semana es un árbol largo)",
    "📥  Load into…":
        "📥  Cargar en…",
    "🔎  Checking %s tracks for duplicates…":
        "🔎  Buscando duplicados en %s pistas…",
    "⋯ Filters":
        "⋯ Filtros",
    "⋯ Filters (%d)":
        "⋯ Filtros (%d)",
    "Show the vocal, play-history, added-date, language and kid filters.":
        "Muestra los filtros de voz, historial de uso, fecha de incorporación, idioma y niños.",
    "🧹 Clear filters":
        "🧹 Borrar filtros",
    "Reset every library filter: the search text, the lists, the ticks and the 📁 folder.":
        "Restablece todos los filtros de la biblioteca: el texto de búsqueda, las listas, las casillas y la 📁 carpeta.",
    "Only tracks whose lyrics are sung in this language. Known for the\ntracks whose lyrics were analysed (⚙ Settings → Analysis).":
        "Solo pistas cuya letra se canta en este idioma. Se sabe para las\npistas cuya letra se analizó (⚙ Ajustes → Análisis).",
    "🗣 Any language":
        "🗣 Cualquier idioma",
    "🗣 English":
        "🗣 Inglés",
    "🗣 German":
        "🗣 Alemán",
    "🗣 Spanish":
        "🗣 Español",
    "🗣 Russian":
        "🗣 Ruso",
    "🗣 Other language":
        "🗣 Otro idioma",
    "📐  Screen:":
        "📐  Pantalla:",
    "Auto":
        "Automático",
    "Normal":
        "Vista normal",
    "Compact":
        "Vista compacta",
    "Compact: the hints fold to one line, an empty wishlist starts\nfolded and the rows sit tighter — for a 13″ laptop.\nAuto: Compact when the screen is less than 800 px high.\nRead when the app starts, like the theme.":
        "Compacta: las indicaciones se pliegan en una línea, una lista de deseos\nvacía empieza plegada y las filas se juntan más — para un portátil de 13″.\nAutomático: compacta cuando la pantalla mide menos de 800 px de alto.\nSe lee al iniciar la aplicación, como el tema.",
    "+%d more ▾":
        "+%d más ▾",
    "Auto (Compact on this screen)":
        "Automático (compacto en esta pantalla)",
    "Auto (Normal on this screen)":
        "Automático (normal en esta pantalla)",
    "Compact fits more rows on a 12-13″ laptop. ⚙ Settings → 🎨 Look changes it later.":
        "La vista compacta muestra más filas en un portátil de 12-13″. Se cambia más tarde en ⚙ Ajustes → 🎨 Aspecto.",
    '<b>⏩ Tempo</b> — how the music keeps its pitch when the tempo fader moves:':
        '<b>⏩ Tempo</b> — cómo la música mantiene su tono cuando se mueve el control de tempo:',
    '🎼  Rubber Band — through ffmpeg, crisp beats, more CPU':
        '🎼  Rubber Band — a través de ffmpeg, golpes nítidos, más CPU',
    "▶  Qt (standard) — Qt's own stretch, stutters briefly when the tempo changes (default)":
        '▶  Qt (estándar) — el estiramiento propio de Qt, se entrecorta un momento al cambiar el tempo (predeterminado)',
    "〰  Signalsmith — the app's own, a tempo change without a gap":
        '〰  Signalsmith — el propio de la app, un cambio de tempo sin pausa',
    "All three keep the pitch when the tempo fader moves, for every title.\nQt (standard): Qt's own stretch; every tempo change leaves a short gap.\nWhile the 🎚 equalizer is on, Signalsmith stands in, the same stretch.\nSignalsmith: the app makes the tempo itself, light on the CPU, a\nchange without a gap. Rubber Band keeps drum hits crisper but costs\nclearly more CPU; it runs inside ffmpeg (shipped with the app on\nWindows; Homebrew or the package manager elsewhere).":
        'Los tres mantienen el tono cuando se mueve el control de tempo, en cada título.\nQt (estándar): el estiramiento propio de Qt; cada cambio de tempo deja una breve pausa.\nMientras el 🎚 ecualizador está activado, lo sustituye Signalsmith, el mismo estiramiento.\nSignalsmith: la app hace el tempo ella misma, ligero para la CPU, un\ncambio sin pausa. Rubber Band mantiene los golpes más nítidos pero usa\nclaramente más CPU; funciona dentro de ffmpeg (incluido con la app en\nWindows; Homebrew o el gestor de paquetes en otros).',
    'Applies from the next title. A title ffmpeg is not ready for goes through Signalsmith.':
        'Se aplica desde el siguiente título. Un título para el que ffmpeg no está listo pasa por Signalsmith.',
    'This ffmpeg has no Rubber Band filter: Signalsmith makes the tempo.':
        'Este ffmpeg no tiene el filtro Rubber Band: Signalsmith hace el tempo.',
    'Music equalizer':
        'Ecualizador de la música',
    "Turn the music's equalizer on?":
        '¿Activar el ecualizador de la música?',
    "With the EQ on, the app makes the music's tempo itself, with the stretch chosen under ⚙ Settings → ⏩ Tempo (now: %s). The pitch stays when the tempo fader moves, at a little more CPU; Rubber Band takes clearly more.\n\nIt starts at once, after a short gap.":
        'Con el EQ activado, la aplicación hace el tempo de la música por sí misma, con el estiramiento elegido en ⚙ Ajustes → ⏩ Tempo (ahora: %s). El tono se mantiene cuando se mueve el control de tempo, con un poco más de CPU; Rubber Band usa claramente más.\n\nEmpieza al instante, tras una breve pausa.',
    "Don't ask again":
        'No volver a preguntar',
    'Turn it on':
        'Activarlo',
    'Leave it off':
        'Dejarlo apagado',
    '⚙ Advanced: frequencies and widths':
        '⚙ Avanzado: frecuencias y anchos',
    'On':
        'Activado',
    'Off: the player plays as without an EQ. On and off are heard at\nonce, after a short gap; Bypass compares without one.':
        'Apagado: el reproductor suena como sin ecualizador. Activar y apagar\nse oyen al instante, tras una breve pausa; Sin EQ compara sin ella.',
    'Bypass':
        'Sin EQ',
    'Hear it without the EQ for a moment, at once.':
        'Oírlo un momento sin el ecualizador, al instante.',
    'A starting point for a room; the sliders fine-tune it.':
        'Un punto de partida para una sala; los controles lo ajustan.',
    'This band on or off':
        'Esta banda activada o apagada',
    'Double-click: back to 0 dB':
        'Doble clic: vuelve a 0 dB',
    'Custom':
        'Personalizado',
    'Low cut':
        'Corte de graves',
    'Bass':
        'Graves',
    'Low mid':
        'Medios graves',
    'Presence':
        'Presencia',
    'Treble':
        'Agudos',
    'Flat':
        'Plano',
    'Boomy hall':
        'Sala retumbante',
    'Small room':
        'Sala pequeña',
    'Weak speakers':
        'Altavoces débiles',
    'Speech clarity':
        'Claridad de voz',
    'Equalizer':
        'Ecualizador',
    '🎵 Music':
        '🎵 Música',
    '🔈 Voice':
        '🔈 Voz',
    '🎧 Cue':
        '🎧 Preescucha',
    'The pre-listen plays on the music\'s output ("Same as the music"):\nthe music\'s EQ is what is heard there.':
        'La preescucha suena en la salida de la música ("Igual que la música"):\nallí se oye el ecualizador de la música.',
    "Only with the FFmpeg engine: ⚙ Settings → 🔊 Sound → Audio backend.":
        "Solo con el motor FFmpeg: ⚙ Ajustes → 🔊 Sonido → Motor de audio.",
    'Tempo check':
        'Control de tempo',
    '♪ Tempo check  ·  🎚 Equalizer':
        '♪ Control de tempo  ·  🎚 Ecualizador',
    '🎚 Equalizer: fit the music, the announcements and the pre-listen\nto the room and its speakers.':
        '🎚 Ecualizador: adaptar la música, los anuncios y la preescucha\na la sala y sus altavoces.',
    "🎚 The pre-listen's equalizer":
        '🎚 El ecualizador de la preescucha',
    '<b>🎚 Equalizer</b> — fit the music, the announcements and the pre-listen to the room and its speakers:':
        '<b>🎚 Ecualizador</b> — adaptar la música, los anuncios y la preescucha a la sala y sus altavoces:',
    'Keep these four gains as a preset of your own, for every tab.':
        'Guardar estas cuatro ganancias como un preajuste propio, para todas las pestañas.',
    'Delete this preset of your own.':
        'Eliminar este preajuste propio.',
    'Save preset':
        'Guardar preajuste',
    'Name of the preset:':
        'Nombre del preajuste:',
    'A built-in preset has that name. Please choose another one.':
        'Un preajuste incorporado ya tiene ese nombre. Elige otro.',
    'Replace your preset "%s"?':
        '¿Reemplazar tu preajuste "%s"?',
    'Delete preset':
        'Eliminar preajuste',
    'Delete your preset "%s"?':
        '¿Eliminar tu preajuste "%s"?',
    'Takes away everything below this frequency: rumble, stage\nthumps, hum. Off lets the deepest bass through.':
        'Quita todo lo que está por debajo de esta frecuencia: retumbos,\ngolpes del escenario, zumbidos. Desactivado deja pasar el bajo más profundo.',
    '%d titles, rate them?':
        '%d títulos, ¿valorarlos?',
    'The model could not answer: %s':
        'El modelo no pudo responder: %s',
    '💾 %d titles saved to %s':
        '💾 %d títulos guardados en %s',
    '📄 %d titles copied':
        '📄 %d títulos copiados',
    '⭐ %d of %d added to the wishlist':
        '⭐ %d de %d añadidos a la lista de deseos',
    '📋 %d of %d added to the active deck':
        '📋 %d de %d añadidos al deck activo',
    '📋 %d titles loaded as a new list':
        '📋 %d títulos cargados como lista nueva',
    'AI hint':
        'Nota de la IA',
    'Last year':
        'Año pasado',
    '✨  Ask AI':
        '✨  Preguntar a la IA',
    '✨  Ask AI…':
        '✨  Preguntar a la IA…',
    "Ask anything about your music, e.g. new favorites for a dance\nthat suit kids, or what last year's list lacks. The model plans,\nthe library is searched here, and the result can be rated.":
        'Pregunta lo que quieras sobre tu música, p. ej. favoritos nuevos para un baile\nque vayan bien con niños, o qué le falta a la lista del año pasado. El modelo planifica,\nla búsqueda se hace aquí en la biblioteca y el resultado se puede valorar.',
    "Type a request about your music, e.g. “new favorites for LW CC RB JV that suit kids, mark last year's Kinder list”.":
        'Escribe una pregunta sobre tu música, p. ej. «favoritos nuevos para LW CC RB JV que vayan bien con niños, marcar la lista Kinder del año pasado».',
    'What are you looking for?':
        '¿Qué buscas?',
    '✨  Ask':
        '✨  Preguntar',
    '📂  Reference…':
        '📂  Referencia…',
    'Pick one or more playlists to compare with, instead\nof the one found by year and age class.':
        'Elige una o varias listas para comparar, en lugar de la\nque se encuentra por año y categoría de edad.',
    '✨  Rate':
        '✨  Valorar',
    '➕  Add checked to…':
        '➕  Añadir los marcados a…',
    '⭐  Wishlist':
        '⭐  Lista de deseos',
    '📋  Active deck':
        '📋  Deck activo',
    '🆕  New flat list':
        '🆕  Nueva lista plana',
    '💾  Save M3U…':
        '💾  Guardar como M3U…',
    '📄  Copy as text':
        '📄  Copiar como texto',
    'Follow-up, e.g. “only the Cha Chas”':
        'Pregunta de seguimiento, p. ej. «solo los Cha Chas»',
    '↪  Ask':
        '↪  Preguntar',
    '↩  Back':
        '↩  Atrás',
    'Show the result before the last question again':
        'Volver a mostrar el resultado anterior a la última pregunta',
    '📜  My rules':
        '📜  Mis reglas',
    '💬  Conversation with the model':
        '💬  Conversación con el modelo',
    'Your answer…':
        'Tu respuesta…',
    'Your last questions':
        'Tus últimas preguntas',
    'Rules for every question, e.g. “no titles under 2:30”, “no remixes”.':
        'Reglas para cada pregunta, p. ej. «ningún tema de menos de 2:30», «sin remixes».',
    'Loading the whole repository…':
        'Cargando todo el repositorio…',
    'Tick the titles first (the ✔ column).':
        'Marca primero los temas (columna ✔).',
    'How it read the request':
        'Cómo entendió la pregunta',
    'Rating…':
        'Valorando…',
    'Every deck already holds a list — clear one first.':
        'Todos los decks ya tienen una lista — vacía uno primero.',
    'The active deck is a round/heat draw — pick a flat list, a wishlist or a new list.':
        'El deck activo es un sorteo por rondas y grupos — elige una lista plana, una lista de deseos o una lista nueva.',
    'Whole repository':
        'Todo el repositorio',
    'Previous result':
        'Resultado anterior',
    'Result':
        'Resultado',
    'added since %s':
        'añadido desde %s',
    'created since %s':
        'creado desde %s',
    '%s → %d titles':
        '%s → %d temas',
    'on %s → %d titles':
        'en %s → %d temas',
    'not on %s → %d titles':
        'no en %s → %d temas',
    'AI rated':
        'valorado por la IA',
    'not rated':
        'sin valorar',
    'No reference playlist found for %s. Pick one with 📂 Reference…, or name the year and age class.':
        'No se encontró ninguna lista de referencia para %s. Elige una con 📂 Referencia… o indica el año y la categoría de edad.',
    'reference %s → %d marked':
        'referencia %s → %d marcados',
    'reference %s → %d left out':
        'referencia %s → %d excluidos',
    'Playlists':
        'Listas de reproducción',
    'Which playlists do you mean? Name the event or the playlist.':
        '¿Qué listas de reproducción quieres decir? Nombra el evento o la lista.',
    ' · %d not in the library':
        ' · %d no están en la biblioteca',
    '%s (%d playlists)':
        '%s (%d listas)',
    'Playlists read':
        'Listas leídas',
    'compare skipped: no reference list':
        'comparación omitida: no hay lista de referencia',
    'sorted by %s':
        'ordenado por %s',
    'first %d':
        'los primeros %d',
    'Which time frame do you mean? This one I cannot read: %s':
        '¿Qué periodo quieres decir? Este no lo puedo leer: %s',
    'duplicates → %d left out':
        'duplicados → %d excluidos',
    'duplicates → %d marked':
        'duplicados → %d marcados',
    '%d titles match; the first %d are rated. Narrow the request to rate the rest.':
        '%d temas coinciden; se valoran los primeros %d. Acota la pregunta para valorar el resto.',
    'added %s':
        'añadido %s',
    'created %s':
        'creado %s',
    '📂  %d playlists':
        '📂  %d listas',
    'Reference playlists':
        'Listas de referencia',
    "🧱  Build all caches for %d tracks…": "🧱  Crear todas las cachés de %d temas…",
    "🧱  Build all caches for this track…": "🧱  Crear todas las cachés de este tema…",
    "the selected tracks": "los temas seleccionados",
    '📝  Analyze lyrics…':
        '📝  Analizar letra…',
    "Transcribe the lyrics of every track of the music library on this\n"
    "computer (Whisper; already-transcribed tracks are skipped). Slow:\n"
    "about 40 s per track. Can be cancelled, results so far are kept.\n"
    "Feeds the lyrics search and the kid flag of 🤖 Ask AI.":
        "Transcribir la letra de cada pista de la biblioteca musical en este\n"
        "equipo (Whisper; las pistas ya transcritas se omiten). Lento:\n"
        "unos 40 s por pista. Se puede cancelar; lo obtenido se conserva.\n"
        "Alimenta la búsqueda de letras y la marca infantil de 🤖 Ask AI.",
    "📝  Lyrics transcribed": "📝  Letras transcritas",
    "📝 Lyrics: %s": "📝 Letras: %s",
    "📝  Show lyrics…":
        "📝  Mostrar letra…",
    "No transcript of this title yet: 📝 Analyze lyrics in ⚙ Settings makes one.":
        "Este título aún no tiene transcripción: 📝 Analizar letra en ⚙ Ajustes crea una.",
    "📝  Lyrics — %s":
        "📝  Letra — %s",
    "Language: %s":
        "Idioma: %s",
    "🚫 Not for kids (set by hand)":
        "🚫 No apto para niños (puesto a mano)",
    "✅ Fine for kids (set by hand)":
        "✅ Apto para niños (puesto a mano)",
    "✅ Fine for kids (lyrics analysis)":
        "✅ Apto para niños (según el análisis de la letra)",
    "🚫 Not for kids: the marked words":
        "🚫 No apto para niños: las palabras marcadas",
    "🚫 Not for kids: a word in its title":
        "🚫 No apto para niños: una palabra del título",
    "🟡 Maybe for kids: a word in its title":
        "🟡 Quizá para niños: una palabra del título",
    "No swear word heard. Whisper can mishear one: no hit is no proof.":
        "No se oyó ninguna palabrota. Whisper puede oír mal: sin coincidencia no hay prueba.",
    "⚠ The transcriber got stuck in a loop: this is what it heard until then.":
        "⚠ El transcriptor se quedó en un bucle: esto es lo que oyó hasta entonces.",
    "⚠ The transcriber could not read this file.":
        "⚠ El transcriptor no pudo leer este archivo.",
    "Skipped by its name (instrumental or karaoke).":
        "Omitido por su nombre (instrumental o karaoke).",
    "%d tracks could not be transcribed:\n%s\n\nLeave them out of later lyrics runs? Otherwise every run tries them again. A repaired file is transcribed afresh either way.":
        "%d pistas no se pudieron transcribir:\n%s\n\n¿Omitirlas en las próximas pasadas de letras? Si no, cada pasada lo vuelve a intentar. Un archivo reparado se transcribe de nuevo en cualquier caso.",
    "⚠ The transcriber failed on this file, and it was left out of later lyrics runs by hand.":
        "⚠ El transcriptor falló con este archivo, y se excluyó a mano de las próximas pasadas de letras.",
    "📝 %s transcripts (%s KB) are kept: Clean up does not remove lyrics.":
        "📝 Se conservan %s transcripciones (%s KB): la limpieza no borra letras.",
    "🧑 Jugend: %d title(s) in this list are flagged not for kids — check whether they fit.":
        "🧑 Jugend: %d títulos de esta lista están marcados como no aptos para niños — comprueba si encajan.",
    "🧑  Jugend rounds":
        "🧑  Rondas Jugend",
    "No title in the Jugend rounds is flagged as not for kids.":
        "Ningún título de las rondas Jugend está marcado como no apto para niños.",
    "%d titles flagged not for kids — check whether they fit: %s":
        "%d títulos marcados como no aptos para niños — comprueba si encajan: %s",
    "%d titles maybe not for kids — check whether they fit: %s":
        "%d títulos quizá no aptos para niños — comprueba si encajan: %s",
    '🚫  Not for kids':
        '🚫  No apto para niños',
    '✅  Fine for kids':
        '✅  Apto para niños',
    '↺  As the lyrics analysis says':
        '↺  Según el análisis de la letra',
    'Analyze lyrics':
        'Analizar letras',
    'The lyrics analysis is not available in this build.\nIt needs the faster-whisper add-on.':
        'El análisis de letras no está disponible en esta versión.\nNecesita el complemento faster-whisper.',
    'The lyrics analysis needs a speech model first: %s MB from\nhuggingface.co, downloaded once into the app\'s data folder.\n\nDownload it now?':
        'El análisis de letras necesita primero un modelo de voz: %s MB de\nhuggingface.co, descargado una sola vez en la carpeta de datos de la app.\n\n¿Descargarlo ahora?',
    'Downloading the speech model…':
        'Descargando el modelo de voz…',
    'The speech model could not be downloaded:\n%s':
        'No se pudo descargar el modelo de voz:\n%s',
    'The speech model is downloaded first: %s MB from huggingface.co.':
        'Primero se descarga el modelo de voz: %s MB de huggingface.co.',
    'lyrics':
        'letras',
    'All %s tracks already have their lyrics.':
        'Los %s temas ya tienen su letra.',
    'Transcribing lyrics…':
        'Transcribiendo letras…',
    'Lyrics analysis':
        'Análisis de letras',
    'tracks transcribed':
        'temas transcritos',
    ' · lyrics known for %d of %d':
        ' · letra conocida en %d de %d',
    "Kids":
        "Niños",
    "Kids — 🚫 not for kids, ✅ fine, ✋ set by hand (right-click a\n"
    "title → 📝 Show lyrics). Empty: nobody has analysed the lyrics.":
        "Niños — 🚫 no apto para niños, ✅ apto, ✋ marcado a mano (clic derecho en un\n"
        "título → 📝 Mostrar letra). Vacío: nadie ha analizado la letra.",
    '🔀 Merge database':
        '🔀 Combinar base de datos',
    '🔀  Merge another database…':
        '🔀  Combinar otra base de datos…',
    'Bring in what another PC has (e.g. a Mac): its analysis, PD marks and\nkid flags set by hand, tag edits and play log; you tick which. Tracks\nare matched by the music itself, not the path. What this PC measured\nis kept; where both hold a different value of your own, you are asked.':
        'Trae lo que tiene otro PC (p. ej. un Mac): su análisis, las marcas PD y\nmarcas infantiles puestas a mano, las ediciones de etiquetas y el registro\nde reproducción; tú eliges qué. Los temas se reconocen por la música, no por\nla ruta. Lo que midió este PC se mantiene; donde ambos tienen un valor propio\ndistinto, se te pregunta.',
    'Write the whole database (analysis and your own data) to one file,\ne.g. into Dropbox. On another PC, 🔀 Merge another database brings it in.':
        'Escribe toda la base de datos (análisis y tus propios datos) en un archivo,\np. ej. en Dropbox. En otro PC, 🔀 Combinar otra base de datos la trae.',
    'The database is in %s.\n\nOn the other PC, ⚙ Settings → Analysis → 🔀 Merge another database… brings it in.':
        'La base de datos está en %s.\n\nEn el otro PC, ⚙ Ajustes → Análisis → 🔀 Combinar otra base de datos… la trae.',
    '⚗ Analysis (tempo, loudness, AI embeddings, lyrics …)':
        '⚗ Análisis (tempo, sonoridad, embeddings de IA, letras …)',
    '🐂 Paso Doble highlights set by hand':
        '🐂 Momentos destacados de Paso Doble puestos a mano',
    '🧒 Kid flags set by hand':
        '🧒 Marcas infantiles puestas a mano',
    '🏷 Tag edits':
        '🏷 Ediciones de etiquetas',
    '📜 Play log':
        '📜 Registro de reproducción',
    'Paso Doble highlights':
        'momentos destacados de Paso Doble',
    'kid flag':
        'marca infantil',
    'tag edits':
        'ediciones de etiquetas',
    '★ Rating':
        '★ Valoración',
    'Classes':
        'Clases',
    'Comment tags':
        'Etiquetas de comentario',
    '%s — %s MB, %s tables':
        '%s — %s MB, %s tablas',
    'What should come into this database?':
        '¿Qué debe pasar a esta base de datos?',
    'Table':
        'Tabla',
    'Columns':
        'Columnas',
    'Rows':
        'Filas',
    'Both databases hold different %s for “%s”.':
        'Ambas bases de datos tienen valores distintos de %s para «%s».',
    'This PC: %s':
        'Este PC: %s',
    'The other database: %s':
        'La otra base de datos: %s',
    'Do this for the next %d of the same kind':
        'Hacer lo mismo con los próximos %d del mismo tipo',
    "Take the other database's":
        'Tomar el de la otra base de datos',
    "Keep this PC's":
        'Mantener el de este PC',
    'Reading the other database…':
        'Leyendo la otra base de datos…',
    'Merging the database…':
        'Combinando la base de datos…',
    'Nothing to add: this database already has all of that.':
        'Nada que añadir: esta base de datos ya lo tiene todo.',
    'Not merged, the other database is too old for it:':
        'No se ha fusionado, la otra base de datos es demasiado antigua para ello:',
    'hand-set PD highlights':
        'momentos destacados PD puestos a mano',
    'kid flags':
        'marcas infantiles',
    'plays':
        'reproducciones',
    '(%s titles, %s rows)':
        '(%s temas, %s filas)',
    '(%s rows)':
        '(%s filas)',
    'Library: show the lyrics of the selected title':
        'Biblioteca: mostrar la letra del título seleccionado',
    'maybe not for kids (a swear word heard, the AI check disagrees)':
        'quizá no apto para niños (se oyó una palabrota, la comprobación de IA no está de acuerdo)',
    '🟡 Maybe for kids: a mild or sexual word':
        '🟡 Quizá para niños: una palabra suave o sexual',
    '🟡 Maybe for kids: a swear word heard, the AI check disagrees':
        '🟡 Quizá para niños: se oyó una palabrota, la comprobación de IA no está de acuerdo',
    '🟡 Maybe for kids: the AI check marks it, the word lists heard nothing':
        '🟡 Quizá para niños: la comprobación de IA lo marca, las listas de palabras no encontraron nada',
    '🤖 AI check (Jev): %s':
        '🤖 Comprobación de IA (Jev): %s',
    '🤖 AI check (Jev): no answer':
        '🤖 Comprobación de IA (Jev): sin respuesta',
    '🤖  Ask Jev':
        '🤖  Preguntar a Jev',
    '🤖  Asking Jev…':
        '🤖  Preguntando a Jev…',
    'Ask Jev':
        'Preguntar a Jev',
    'Ask Jev whether this title suits children? Its name and its lyrics text go to OpenRouter (Jev), never its folder path.':
        '¿Preguntar a Jev si este título es apto para niños? Su nombre y su letra se envían a OpenRouter (Jev), nunca su ruta de carpeta.',
    'Jev did not answer:\n%s':
        'Jev no respondió:\n%s',
    'Analyze the lyrics of %s tracks?':
        '¿Analizar la letra de %s títulos?',
    'Also analyze the lyrics of %s tracks?':
        '¿Analizar también la letra de %s títulos?',
    '🎙 Whisper transcribes %s tracks on this computer (~%s min), below the priority of playback.':
        '🎙 Whisper transcribe %s títulos en este ordenador (~%s min), con menor prioridad que la reproducción.',
    '🤖 Jev then reads the new transcripts: their text and title go to OpenRouter (Jev).':
        '🤖 Después Jev lee las nuevas transcripciones: su texto y título se envían a OpenRouter (Jev).',
    '🤖 Jev only reads %s tracks transcribed before: their text and title go to OpenRouter (Jev).':
        '🤖 Jev solo lee %s títulos ya transcritos: su texto y título se envían a OpenRouter (Jev).',
    '🤖 Jev is off (⚙ Settings → 🤖 AI): no AI kid check.':
        '🤖 Jev está desactivado (⚙ Ajustes → 🤖 IA): sin comprobación de IA para niños.',
    'The library search then finds what a title sings too.':
        'Así la búsqueda de la biblioteca también encuentra lo que se canta en un título.',
    'Asking Jev…':
        'Preguntando a Jev…',
    'Lyrics AI check':
        'Comprobación de IA de las letras',
    'tracks checked':
        'títulos comprobados',
    'You can cancel anytime; results so far are kept.':
        'Puedes cancelar en cualquier momento; lo hecho hasta entonces se conserva.',
    '🌐  Online translate → EN':
        '🌐  Traducir en línea → EN',
    '🌐  Translating…':
        '🌐  Traduciendo…',
    '📝  Show original':
        '📝  Mostrar original',
    'Online translate':
        'Traducir en línea',
    'The online translators are refusing requests from this computer for now. Try again later.':
        'Los traductores en línea rechazan por ahora las solicitudes de este ordenador. Inténtalo más tarde.',
    'No connection to the online translators. Check the internet connection.':
        'No hay conexión con los traductores en línea. Comprueba la conexión a internet.',
    'The online translators took too long. Try again later.':
        'Los traductores en línea han tardado demasiado. Inténtalo de nuevo más tarde.',
    'The online translators answered with an error. Try again later.':
        'Los traductores en línea respondieron con un error. Inténtalo más tarde.',
    'The online translators sent no translation back.':
        'Los traductores en línea no devolvieron ninguna traducción.',
    'Shows the lyrics in English, translated online for free by Google\nTranslate, or by MyMemory when Google refuses. Only the lyrics text is\nsent, never the title or path; the translation is kept for the next\ntime. A second click shows the original.':
        'Muestra la letra en inglés, traducida en línea gratis por Google\nTranslate, o por MyMemory si Google la rechaza. Solo se envía el texto de\nla letra, nunca el título ni la ruta; la traducción se guarda para la\npróxima vez. Un segundo clic muestra el original.',
    '🌐  Show English':
        '🌐  Mostrar en inglés',
    '🎙  Transcribe again':
        '🎙  Transcribir de nuevo',
    '🎙  Transcribing…':
        '🎙  Transcribiendo…',
    "Lets Whisper listen to this title again, on this computer. The same\nengine hears the same text again; a transcript made on the Mac gets\nthis computer's engine, which may hear more. Jev's answer on the old\ntext is dropped.":
        'Whisper vuelve a escuchar este título en este ordenador. El mismo motor\noye otra vez el mismo texto; una transcripción hecha en el Mac recibe el\nmotor de este ordenador, que puede oír más. Se descarta la respuesta de\nJev sobre el texto anterior.',
    # 📝 the notepad (gui.notepad, gui.window.main_notepad)
    "📝  Notes":
        "📝  Notas",
    "Show / hide your notes (Ctrl+Shift+N)":
        "Mostrar / ocultar tus notas (Ctrl+Mayús+N)",
    "📝 Notes shown":
        "📝 Notas visibles",
    "📝 Notes hidden":
        "📝 Notas ocultas",
    "Your own notes — Ctrl+B bold, Ctrl+I italic, Esc back to the list.":
        "Tus propias notas — Ctrl+B negrita, Ctrl+I cursiva, Esc vuelve a la lista.",
    "Bold (Ctrl+B)":
        "Negrita (Ctrl+B)",
    "Italic (Ctrl+I)":
        "Cursiva (Ctrl+I)",
    '<b>🔈 The music is set to %d %%.</b><br><br>Is that intended?':
        '<b>🔈 La música está al %d %%.</b><br><br>¿Es intencionado?',
    'Playback waits for your choice. If you keep it, you are asked again only after the fader has been at 100 %.':
        'La reproducción espera tu elección. Si la mantienes, solo se te vuelve a preguntar después de que el regulador haya estado al 100 %.',
    '📄  Cartwall page 1':
        '📄  Página 1 del cartwall',
    '📄  Cartwall page 2':
        '📄  Página 2 del cartwall',
    '📄  Cartwall page 3':
        '📄  Página 3 del cartwall',
    '📄  Cartwall page 4':
        '📄  Página 4 del cartwall',
    "🎧  Pre-listen":
        "🎧  Preescuchar",
    "🎧  Stop pre-listening":
        "🎧  Detener la preescucha",
    "Not for kids":
        "No apto para niños",
    "Maybe not for kids":
        "Quizá no apto para niños",
    "No transcript":
        "Sin transcripción",
    "Fine":
        "Apto",
    "🧒  Show the titles…":
        "🧒  Mostrar los títulos…",
    "🧑  Show the titles…":
        "🧑  Mostrar los títulos…",
    "🧒  Titles on the kids' decks":
        "🧒  Títulos de las rondas infantiles",
    "🧑  Titles on the Jugend decks":
        "🧑  Títulos de las rondas juveniles",
    "Target deck: %s":
        "Deck de destino: %s",
    "Index details (analyzed / total)":
        "Detalles de los índices (analizados / total)",
    "analysis incomplete":
        "análisis incompleto",
    "all analysed ✓":
        "todo analizado ✓",
    "Rounds":
        "Rondas",
    "Music source":
        "Origen de la música",
    "∅ orange tab: the earlier editions had no list of this competition":
        "∅ pestaña naranja: las ediciones anteriores no tenían lista de esta competición",
    "On: a double-click in a deck puts the title on the speakers at\nonce — what a party wants.\nOff: it is only CUED on the player (loaded, shown, silent) and ⏯\nstarts it — what a heat wants, where the music begins when the\ncouples are on the floor and not a moment earlier.":
        "Encendido: un doble clic en un deck pone el título en los altavoces\nal instante — lo que pide una fiesta.\nApagado: solo se PREPARA en el reproductor (cargado, visible, en silencio) y ⏯\nlo inicia — lo que pide un grupo, donde la música empieza cuando las\nparejas están en la pista y ni un momento antes.",
    "🔎  Similar to a file…":
        "🔎  Pistas similares a un archivo…",
    '🤖 Colours and font chosen.':
        '🤖 Colores y fuente elegidos.',
    '🖼 Landscape painted.':
        '🖼 Paisaje pintado.',
    'The picture and the question':
        'La imagen y la pregunta',
    'The picture to paint again':
        'La imagen para pintar de nuevo',
    'Requested':
        'Pedido',
    "On the DJ's playlist — up next":
        'En la lista de reproducción del DJ — la siguiente',
    'You have already asked for this title':
        'Ya has pedido esta canción',
    '⛔ %(ip)s asked a second time for the same title':
        '⛔ %(ip)s pidió la misma canción por segunda vez',
    "At 100 %%: each click takes back %g dB of the cut 🔊 Equalize volume put on a 🎶 background pad":
        "Al 100 %%: cada clic devuelve %g dB del recorte que 🔊 Igualar volumen aplicó a un pad de fondo 🎶",
    '↺  Reset window layout':
        '↺  Restablecer la disposición de la ventana',
    "Puts every divider back where it was on the first start: the\nplayer panel, the playlist columns, the wishlists and the 🎛\ncartwall's width. It happens at once; Cancel does not undo it.":
        'Devuelve cada divisor a donde estaba en el primer inicio: el panel\ndel reproductor, las columnas de listas, las listas de deseos y el\nancho de la 🎛 cartwall. Ocurre al instante; Cancelar no lo deshace.',
    'Reset window layout':
        'Restablecer la disposición de la ventana',
    'Put every divider of the window back where it was on the first start? This happens at once.':
        '¿Devolver cada divisor de la ventana a donde estaba en el primer inicio? Ocurre al instante.',
    '📐 Window layout reset to the default':
        '📐 Disposición de la ventana restablecida a la predeterminada',
    'Show the panel on the left again':
        'Mostrar de nuevo el panel de la izquierda',
    'Fold the panel on the left away,\nfor more room for the playlists':
        'Plegar el panel de la izquierda,\npara dar más espacio a las listas',
    '◂ Panel folded away — the ▸ at the bottom left brings it back':
        '◂ Panel plegado — el ▸ abajo a la izquierda lo trae de vuelta',
    '▸ Panel back':
        '▸ Panel de vuelta',
}
