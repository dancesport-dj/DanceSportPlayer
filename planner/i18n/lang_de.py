"""German chrome, keyed by the English string as it stands in the code.

Rules this catalog follows, so that adding to it stays mechanical:

* **The key is copied from the source, character for character** — leading
  spaces, double spaces after an emoji, the `&&` that Qt renders as one
  ampersand, and the tab that separates a menu caption from its shortcut hint
  are all part of the key. `tests/gui/test_i18n.py` checks the ones that carry
  meaning.
* **The emoji stays put.** It is the icon, not the text; a German label with a
  different pictogram reads as a different button.
* **Only chrome.** Anything the app reads out of the user's files — track
  titles, artists, folder names, dance codes — never passes through here, and
  a string not listed simply stays English.

Dancesport vocabulary follows what a German tournament actually says:
Turnier, Runde, Gruppe, Startgruppe, Eintanzen. "Playlist", "Deck",
"Cartwall" and "Pad" are left as they are — they are the words used in German
practice too, and translating them would make the app harder to read, not
easier.
"""

CATALOG = {
    # ── Buttons and words that turn up everywhere ────────────────────────────
    "Cancel": "Abbrechen",
    "Nb.": "Nr.",
    "none": "keine",
    "e.g. 6-3-2-1": "z. B. 6-3-2-1",
    "Group A–D": "Gruppe A–D",
    "Group E–H": "Gruppe E–H",
    "Preview-player options": "Optionen des Vorschau-Players",
    "Fade every running pad out (Esc)": "Alle laufenden Pads ausblenden (Esc)",
    "Fade between music and timetable every":
        "Zwischen Musik und Zeitplan wechseln alle",
    "Select all":
        "Alle auswählen",
    "Close": "Schließen",
    "Replace": "Ersetzen",
    "Reset": "Zurücksetzen",
    "Generate": "Erzeugen",
    "Colour": "Farbe",
    "Label": "Beschriftung",
    "Heading": "Überschrift",
    "A new line at the end": "Eine neue Zeile am Ende",
    "Take the selected line out": "Die ausgewählte Zeile herausnehmen",
    "Move the selected line up": "Die ausgewählte Zeile nach oben schieben",
    "Move the selected line down": "Die ausgewählte Zeile nach unten schieben",
    "Shortcut": "Tastenkürzel",
    "Class": "Klasse",
    "Class:": "Klasse:",
    "Style:": "Sektion:",
    "Method:": "Verfahren:",
    "Model:": "Modell:",
    "Count:": "Anzahl:",
    "Context:": "Kontext:",
    "Volume": "Lautstärke",
    "Master volume": "Gesamtlautstärke",
    "Fade out": "Ausblenden",
    "within the length":
        "in der Spieldauer",
    "Ticked: the fade-out ends at the play length.\n"
    "Unticked: the title plays its full length, then fades out.":
        "Angehakt: Das Ausblenden endet mit der Spieldauer.\n"
        "Nicht angehakt: Der Titel läuft die volle Spieldauer und wird danach ausgeblendet.",
    "fade-out → within the length":
        "Ausblenden → in der Spieldauer",
    "fade-out → after the length": "Ausblenden → nach der Spieldauer",
    "Fade-out:": "Ausblenden:",
    "Own colour": "Eigene Farbe",
    "Own fade-out": "Eigenes Ausblenden",
    "Play length:": "Spieldauer:",
    "Start after:": "Start nach:",
    "Stop after highlight:": "Stopp nach Highlight:",
    "Max tracks:": "Maximale Titel:",
    "🏁  Competition training list (heats per dance, then the final)": "🏁  Turnier-Trainingsliste (Runden pro Tanz, dann das Finale)",
    "Dances (untick the ones you do not need):": "Tänze (nicht benötigte abwählen):",
    "Heats per round:": "Heats pro Runde:",
    "Rounds:": "Runden:",
    "Final heats:": "Finalheats:",
    "Every dance gets this many tracks in a round, one per heat.": "Jeder Tanz bekommt in einer Runde so viele Titel, einen pro Heat.",
    "The last round is the final.": "Die letzte Runde ist das Finale.",
    "Heats per dance in the final.": "Heats pro Tanz im Finale.",
    "%d tracks: %d dances x %d heats": "%d Titel: %d Tänze x %d Heats",
    "Competition Training": "Wettkampf-Training",
    "Tick at least one dance.": "Hake mindestens einen Tanz an.",
    "Proven": "Bewährt",
    "Top Proven": "Top bewährt",
    "Fresh": "Frisch",
    "Rarely played": "Selten",
    # Five of these combos stack in a panel laid out around the English
    # captions, so the German ones have to stay inside the widest of them.
    # What each strategy actually does is in its tooltip.
    "Mostly Proven": "Meist bewährt",
    "Even Mix": "Ausgewogen",
    "Songs you have played before (fresh as fallback).":
        "Titel, die du schon gespielt hast (frische als Ersatz).",
    "Only your most-played songs.": "Nur deine meistgespielten Titel.",
    "New songs first, at most 2 years in the library (proven as fallback).":
        "Neue Titel zuerst, höchstens 2 Jahre in der Bibliothek (bewährte als Ersatz).",
    "Rarely or never played songs first, whatever their age (proven as fallback).":
        "Selten oder nie gespielte Titel zuerst, egal wie alt (bewährte als Ersatz).",
    "Proven + fresh together, but favors songs you have played before.":
        "Bewährte und frische zusammen, bevorzugt aber Titel, die du schon gespielt hast.",
    "Proven + fresh with no preference — equal chance, maximum variety.":
        "Bewährte und frische ohne Vorzug — gleiche Chance, größte Abwechslung.",
    "🌐  Search mode: Global — whole repository":
        "🌐  Suchmodus: Global — gesamtes Repository",
    "🎯  Search mode: Favorites library only":
        "🎯  Suchmodus: nur Favoriten-Bibliothek",
    "Library: %d files": "Bibliothek: %d Dateien",
    "Favorites: %d": "Favoriten: %d",
    "Library loaded — %s MP3 files, %s favorites songs, %s audio cached.":
        "Bibliothek geladen — %s MP3-Dateien, %s Favoriten-Titel, "
        "%s im Audio-Cache.",
    "📁 This folder is not there — no playlist history is learned.":
        "📁 Diesen Ordner gibt es nicht — es wird kein Playlist-Verlauf gelernt.",
    "— Indexes (analyzed / total) —":
        "— Indizes (analysiert / gesamt) —",
    "🔗 Fingerprints: %s": "🔗 Fingerabdrücke: %s",
    "📊 Loudness: %s": "📊 Lautheit: %s",
    "🔇 Silences: %s": "🔇 Stille: %s",
    "🐂 PD highlights: %s": "🐂 PD-Höhepunkte: %s",
    "🎙️ Demucs vocals: %s measured":
        "🎙️ Demucs-Gesang: %s gemessen",
    "🌐 Global index: %s files, %s analyzed":
        "🌐 Globaler Index: %s Dateien, %s analysiert",
    "🌐 The repository changed while it loaded — please try again.":
        "🌐 Das Repository hat sich beim Laden geändert — bitte noch einmal versuchen.",
    "🌐 Global index: %s files built "
    "(loads on first global search)":
        "🌐 Globaler Index: %s Dateien gebaut "
        "(lädt bei der ersten globalen Suche)",
    "🌐 Global index: not built (⚙ Settings to build)":
        "🌐 Globaler Index: nicht gebaut (⚙ Einstellungen zum Bauen)",
    "(MERT not available)": "(MERT nicht verfügbar)",
    "(chroma not available)": "(Chroma nicht verfügbar)",
    "no Paso Doble in the library": "kein Paso Doble in der Bibliothek",
    "%s file(s) in the favorites library have no\n"
    "analysis yet":
        "%s Datei(en) der Favoriten-Bibliothek sind noch nicht\n"
        "analysiert",
    "an index of the favorites library is not complete yet":
        "ein Index der Favoriten-Bibliothek ist noch nicht vollständig",
    "🧱 Build ALL caches — %s. Asks for the scope\n"
    "first; reuses everything already cached and can be cancelled.":
        "🧱 ALLE Caches aufbauen — %s. Fragt zuerst nach dem Umfang;\n"
        "nutzt alles bereits Zwischengespeicherte und kann abgebrochen werden.",
    "audio fingerprints": "Audio-Fingerabdrücke",
    "loudness": "Lautheit",
    "silences": "Stille",
    "PD highlights": "PD-Höhepunkte",
    "librosa audio analysis (no working audio decoder)":
        "librosa-Audioanalyse (kein funktionierender Decoder)",
    "loudness + silences (no ffmpeg)": "Lautheit + Stille (kein ffmpeg)",
    "%s (not installed)": "%s (nicht installiert)",
    "\n\nSkipped: %s": "\n\nÜbersprungen: %s",
    "Nothing can be built on this machine right now.":
        "Auf diesem Rechner kann gerade nichts gebaut werden.",
    "Build every index over %s tracks from %s?":
        "Jeden Index über %s Titel aufbauen?\nUmfang: %s",
    "Runs %s back-to-back. Each is slow the first time, then "
    "cached; reuses anything already built. You can cancel "
    "between or within steps.":
        "Läuft: %s nacheinander. Jeder ist beim ersten Mal langsam, "
        "danach zwischengespeichert; nutzt alles bereits Gebaute. Du "
        "kannst zwischen den Schritten oder mitten darin abbrechen.",
    "Read-only — your audio files are never modified.":
        "Nur lesend — deine Audiodateien werden nie verändert.",
    "the favorites library": "die Favoriten-Bibliothek",
    "the whole repository": "das gesamte Repository",
    "the whole repository + favorites library":
        "das gesamte Repository + die Favoriten-Bibliothek",
    # The librosa index build, end to end: the two questions before it, the
    # progress line, and the three ways it can finish. The scope label above
    # is what fills the "%s in" slot in several of them.
    "All %s files in %s are already analyzed.":
        "Alle %s Dateien in %s sind bereits analysiert.",
    "%s of %s files in %s need analysis (~%s min).\n\n"
    "Analysis only reads your files — never modifies them. "
    "Results are cached.\n\nRun now?":
        "%s von %s Dateien in %s brauchen eine Analyse (~%s Min.).\n\n"
        "Die Analyse liest deine Dateien nur — sie verändert sie nie. "
        "Ergebnisse werden zwischengespeichert.\n\nJetzt starten?",
    "Audio index: analyzing %s files…":
        "Audio-Index: %s Dateien werden analysiert…",
    "Building audio index (%s)…": "Audio-Index wird gebaut (%s)…",
    "Global index: %s/%s%s": "Globaler Index: %s/%s%s",
    "  (%s errors)": "  (%s Fehler)",
    " (%s errors)": " (%s Fehler)",
    "Audio index built — %s files analyzed":
        "Audio-Index gebaut — %s Dateien analysiert",
    "Analyzed %s files in %s": "%s Dateien in %s analysiert",
    ".\nSimilarity search will now match across them.":
        ".\nDie Ähnlichkeitssuche findet jetzt über sie hinweg.",
    "Audio index cancelled — %s files analyzed so far "
    "(progress is cached).":
        "Audio-Index abgebrochen — bisher %s Dateien analysiert "
        "(der Fortschritt bleibt gespeichert).",
    "🧹  Comparing titles with the other playlists…":
        "🧹  Titel werden mit den anderen Playlists verglichen…",
    "🧹  Checking which files are still on disk…":
        "🧹  Prüfen, welche Dateien noch auf der Platte sind…",
    "🧱  Looking for ffmpeg and the AI backends…":
        "🧱  Suche nach ffmpeg und den KI-Backends…",
    "🧱  Checking what this machine can build…":
        "🧱  Prüfen, was dieser Rechner bauen kann…",
    "🔬  Checking that audio can be decoded…":
        "🔬  Prüfen, ob sich Audio dekodieren lässt…",
    "🎵  Measuring the tempo…":
        "🎵  Tempo wird gemessen…",
    "librosa is not installed, so tempo and timbre cannot be "
    "measured and similar-track search stays unavailable.\n\n"
    "Install it, then restart the app:\n"
    "    pip install librosa":
        "librosa ist nicht installiert, daher können Tempo und Timbre "
        "nicht gemessen werden und die Suche nach ähnlichen Titeln "
        "bleibt nicht verfügbar.\n\n"
        "Installiere es und starte die App neu:\n"
        "    pip install librosa",
    "Nothing on this computer can decode an MP3, so tempo and "
    "timbre cannot be measured and similar-track search stays "
    "unavailable.\n\nInstall ffmpeg and make sure it is on PATH "
    "(not just next to the app), then restart.":
        "Nichts auf diesem Rechner kann eine MP3 dekodieren, daher "
        "können Tempo und Timbre nicht gemessen werden und die Suche "
        "nach ähnlichen Titeln bleibt nicht verfügbar.\n\n"
        "Installiere ffmpeg und sorge dafür, dass es im PATH steht "
        "(nicht nur neben der App), dann neu starten.",
    "The audio decoder could not read %s, so the analysis "
    "would fail for every file. See the log for the error.":
        "Der Audio-Decoder konnte %s nicht lesen, die Analyse würde "
        "also bei jeder Datei fehlschlagen. Der Fehler steht im Log.",
    "Nothing could be built for these, and nothing will be:":
        "Dafür konnte nichts gebaut werden, und daran ändert sich nichts:",
    "Caches built for %s — with problems, see the log.":
        "Caches gebaut für %s — mit Problemen, siehe Log.",
    "Finished for %s, but not everything worked:":
        "Fertig für %s, aber nicht alles hat geklappt:",
    "Ran: %s.": "Gelaufen: %s.",
    "All caches built for %s.": "Alle Caches gebaut für %s.",
    "All caches are built for %s.": "Alle Caches sind gebaut für %s.",
    "Build all caches — librosa: analyzing %s files…":
        "Alle Caches aufbauen — librosa: %s Dateien werden analysiert…",
    "Build all caches — %s…": "Alle Caches aufbauen — %s…",
    "Build all caches — step %s of %s: %s…": "Alle Caches aufbauen — Schritt %s von %s: %s…",
    "🔁 Endless repeat: plays over and over until tapped again or ⏹": "🔁 Endlos wiederholen: spielt immer wieder, bis erneut angetippt oder ⏹",
    "🔁 Own crossover: %s s": "🔁 Eigene Überblendung: %s s",
    "🎶 Background: steps aside while a title plays, back in the pauses": "🎶 Hintergrund: tritt zurück, solange ein Titel läuft, und kommt in den Pausen wieder",
    "↓ Pulls the main music down while it plays": "↓ Senkt die Hauptmusik ab, solange es läuft",
    "↓ Pulls the other pads down while it plays": "↓ Senkt die anderen Pads ab, solange es läuft",
    "🅂 Stops the other pads when it starts": "🅂 Stoppt beim Start die anderen Pads",
    "🔇 Starts where the music does and ends where it stops": "🔇 Beginnt, wo die Musik einsetzt, und endet, wo sie aufhört",
    "🔉 Plays at %d %% of its level": "🔉 Spielt mit %d %% seiner Lautstärke",
    "⏱ Own fade-out: hard cut": "⏱ Eigenes Ausblenden: harter Schnitt",
    "⏱ Own fade-out: %s s": "⏱ Eigenes Ausblenden: %s s",
    "🎶 Only background pads can join the queue.\nTick 🎶 Background in the pad's settings first.":
        "🎶 Nur Hintergrund-Pads können in die Warteschlange.\nSetz zuerst in den Einstellungen des Pads den Haken bei 🎶 Hintergrund.",
    "🔎 Checking what is already built…": "🔎 Prüfe, was schon aufgebaut ist…",
    "Build all caches — %s embeddings…":
        "Alle Caches aufbauen — %s-Embeddings…",
    "mostly: %s": "meist: %s",
    "%s: %s file(s) failed": "%s: %s Datei(en) fehlgeschlagen",
    ", %s cached": ", %s zwischengespeichert",
    "%s: %s file(s) skipped — not on disk any more":
        "%s: %s Datei(en) übersprungen — nicht mehr auf der Platte",
    "Build all caches cancelled during %s — %s done so far "
    "(cached).":
        "Alle Caches aufbauen — abgebrochen bei %s, %s bisher fertig "
        "(zwischengespeichert).",
    "🎛  Both — plan and play":
        "🎛  Beides — planen und abspielen",
    "The full app: build playlists at home, run them at the tournament.":
        "Die volle App: Wiedergabelisten zu Hause bauen, sie auf dem Turnier "
        "abspielen.",
    "📝  Planner only": "📝  Nur Planer",
    "Build and curate playlists. The tournament floor's playing panel, "
    "its timed play / announcements and the 🎛 cartwall stay hidden.":
        "Wiedergabelisten bauen und pflegen. Der Abspielbereich für die "
        "Turnierfläche, sein zeitgesteuertes Abspielen / die Ansagen "
        "und die 🎛 Cartwall bleiben ausgeblendet.",
    "▶  Player only": "▶  Nur Player",
    "Run prepared playlists at the venue. Everything that generates or "
    "checks a playlist stays hidden.":
        "Vorbereitete Wiedergabelisten in der Halle abspielen. Alles, was eine "
        "Wiedergabeliste erzeugt oder prüft, bleibt ausgeblendet.",
    "◧  Beside the playlists — at the head of the ▶ Playing panel":
        "◧  Neben den Wiedergabelisten — am Kopf des Bereichs ▶ "
        "Abspielen",
    "The player card stands in the left panel, above the timed-play "
    "controls.":
        "Die Player-Karte steht im linken Bereich, über den "
        "Bedienelementen für zeitgesteuertes Abspielen.",
    "▤  Above the playlists — one wide strip over the decks":
        "▤  Über den Wiedergabelisten — ein breiter Streifen über den Decks",
    "The same player, laid out along the width above the decks — the "
    "shape a DJ desk uses. It shows in ▶ Playing mode.":
        "Derselbe Player, über die ganze Breite über den Decks "
        "ausgelegt — die Form, die ein DJ-Pult benutzt. Er zeigt sich "
        "im Modus ▶ Abspielen.",
    "🎬  FFmpeg — Qt's own engine (default)":
        "🎬  FFmpeg — Qts eigene Maschine (Standard)",
    "🎬  FFmpeg — Qt's own engine":
        "🎬  FFmpeg — Qts eigene Maschine",
    "🪟  Windows Media Foundation — the OS's own":
        "🪟  Windows Media Foundation — die des Betriebssystems",
    "🔊  Automatic — whatever this system uses (default)":
        "🔊  Automatisch — was dieses System benutzt (Standard)",
    "☀  Light (default)": "☀  Hell (Standard)",
    "White decks, dark text: the look every colour in the app was picked "
    "for.":
        "Weiße Decks, dunkler Text: das Aussehen, für das jede "
        "Farbe der App ausgesucht wurde.",
    "🌙  Dark": "🌙  Dunkel",
    # ── 🎨 The looks (shared/appearance/looks.py): sections, captions, blurbs ──
    "Platform looks": "Plattform-Looks",
    "Desk looks": "Pult-Looks",
    "Modern looks": "Modern Looks",
    "No preview picture for this theme.":
        "Kein Vorschaubild für dieses Erscheinungsbild.",
    "A look brings its own accent colour — this one is for Light and Dark.":
        "Ein Look bringt seine eigene Akzentfarbe mit — diese hier gilt für "
        "Hell und Dunkel.",
    "Windows 11 · Light": "Windows 11 · Hell",
    "Fluent: 4 px corners, Segoe UI Variable, the Windows blue and an "
    "accent line under the active field.":
        "Fluent: 4-px-Ecken, Segoe UI Variable, das Windows-Blau und eine "
        "Akzentlinie unter dem aktiven Feld.",
    "Windows 11 · Dark": "Windows 11 · Dunkel",
    "Fluent in dark: the Windows 11 dark greys with the light blue accent.":
        "Fluent in dunkel: die dunklen Grautöne von Windows 11 mit dem "
        "hellblauen Akzent.",
    "macOS · Light": "macOS · Hell",
    "Aqua as of Sonoma: 6 px corners, a solid blue selection with white "
    "text and an accent ring around the active field.":
        "Aqua wie in Sonoma: 6-px-Ecken, eine kräftig blaue Auswahl mit weißer "
        "Schrift und ein Akzentring um das aktive Feld.",
    "macOS · Dark": "macOS · Dunkel",
    "Aqua in dark mode: charcoal panes, grey keys, the bright system blue.":
        "Aqua im Dunkelmodus: anthrazitfarbene Flächen, graue Tasten, das "
        "helle Systemblau.",
    "Linux GNOME · Light": "Linux GNOME · Hell",
    "Adwaita: 6 px corners, flat grey buttons without a frame, the GNOME blue.":
        "Adwaita: 6-px-Ecken, flache graue Knöpfe ohne Rahmen, das GNOME-Blau.",
    "Linux GNOME · Dark": "Linux GNOME · Dunkel",
    "Adwaita dark: soft charcoal, flat buttons, the GNOME blue.":
        "Adwaita dunkel: weiches Anthrazit, flache Knöpfe, das GNOME-Blau.",
    "Console": "Konsole",
    "Graphite, keys lit from above like a mixing desk, a pressed key "
    "glows blue. Lettering in Bahnschrift.":
        "Graphit, Tasten mit Licht von oben wie am Mischpult, eine gedrückte "
        "Taste leuchtet blau. Schrift Bahnschrift.",
    "Jet black with metal gradients and orange as the light: harder and "
    "higher in contrast, like a hardware controller in a dark hall.":
        "Tiefschwarz mit Metall-Verläufen und Orange als Leuchtfarbe: härter "
        "und kontrastreicher, wie ein Hardware-Controller im dunklen Saal.",
    "Flat night blue with cyan as the light: whatever is on gets a "
    "glowing rim instead of a fill. Rounder corners.":
        "Flaches Nachtblau mit Cyan als Leuchtfarbe: Was eingeschaltet ist, "
        "bekommt einen leuchtenden Rand statt einer Füllung. Rundere Ecken.",
    "The bright desk: brushed aluminium, keys lit from above, orange as "
    "the accent. For daylight and bright halls.":
        "Das helle Pult: gebürstetes Aluminium, Tasten mit Licht von oben, "
        "Orange als Akzent. Für Tageslicht und helle Hallen.",
    "Graphite": "Graphit",
    "Calm neutral dark: near-white text on graphite, soft filled buttons "
    "with round corners, a clear blue. Easy on the eyes for a long evening.":
        "Ruhiges, neutrales Dunkel: fast weiße Schrift auf Graphit, weich "
        "gefüllte Knöpfe mit runden Ecken, ein klares Blau. Schont die Augen "
        "an einem langen Abend.",
    "Midnight": "Mitternacht",
    "Deep navy with a teal accent and pill-shaped buttons: modern and "
    "quiet, the text stays crisp against the dark blue.":
        "Tiefes Marineblau mit Petrol als Akzent und pillenförmigen Knöpfen: "
        "modern und ruhig, die Schrift bleibt scharf vor dem dunklen Blau.",
    "Dark with a violet accent: soft filled buttons, warm dark greys, "
    "light lavender for links and focus.":
        "Dunkel mit violettem Akzent: weich gefüllte Knöpfe, warme dunkle "
        "Grautöne, helles Lavendel für Links und Fokus.",
    "Paper": "Papier",
    "Clean and bright: white panes, nearly black text, soft grey buttons "
    "with round corners and a strong blue. Crisp in daylight.":
        "Klar und hell: weiße Flächen, fast schwarze Schrift, weiche graue "
        "Knöpfe mit runden Ecken und ein kräftiges Blau. Scharf bei Tageslicht.",
    "High contrast · Dark": "Hoher Kontrast · Dunkel",
    "Black and white with a yellow accent, 2 px frames and a yellow "
    "selection: readable from across the hall and in bright stage light.":
        "Schwarz und Weiß mit gelbem Akzent, 2-px-Rahmen und gelber Auswahl: "
        "lesbar quer durch die Halle und im hellen Bühnenlicht.",
    "High contrast · Light": "Hoher Kontrast · Hell",
    "Black on white with a deep blue accent and 2 px frames: the most "
    "readable light look, also on a weak projector or laptop screen.":
        "Schwarz auf Weiß mit tiefblauem Akzent und 2-px-Rahmen: der am "
        "besten lesbare helle Look, auch auf einem schwachen Beamer oder "
        "Laptop-Bildschirm.",
    "The same colours put through a lightness flip, so a warning stays "
    "red and the ▶ player panel — dark already — is left as it is.":
        "Dieselben Farben durch eine Helligkeitsumkehr geschickt, damit "
        "eine Warnung rot bleibt und der ▶ Player-Bereich — "
        "ohnehin dunkel — so bleibt, wie er ist.",
    "  %s  —  pick a colour…": "  %s  —  Farbe wählen…",
    "Accent colour": "Akzentfarbe",
    "  ~%s left": "  ~%s übrig",
    "(%s errors)": "(%s Fehler)",
    ", %s errors": ", %s Fehler",
    "%s done — %s %s": "%s fertig — %s %s",
    " (all were already cached)":
        " (alles war schon zwischengespeichert)",
    "%s cancelled — %s %s so far.":
        "%s abgebrochen — %s %s bisher.",
    "%s failed:\n%s": "%s fehlgeschlagen:\n%s",
    "files cached": "Dateien zwischengespeichert",
    "tracks measured": "Titel gemessen",
    "tracks probed": "Titel geprüft",
    "tracks analyzed": "Titel analysiert",
    "All %s files are already cached.\n\n"
    "Re-analyze the whole library anyway to refresh the measured tempo "
    "with the current method?":
        "Alle %s Dateien sind bereits zwischengespeichert.\n\n"
        "Die ganze Bibliothek trotzdem neu analysieren, um das gemessene "
        "Tempo mit der aktuellen Methode aufzufrischen?",
    "%s files will be re-analyzed (~%s min, cached afterwards).\n\n"
    "Run now?":
        "%s Dateien werden neu analysiert (~%s Min., danach "
        "zwischengespeichert).\n\nJetzt starten?",
    "%s files need librosa analysis (~%s min, cached afterwards).\n\n"
    "Run now?":
        "%s Dateien brauchen eine librosa-Analyse (~%s Min., danach "
        "zwischengespeichert).\n\nJetzt starten?",
    "Audio analysis started — %s files…":
        "Audio-Analyse gestartet — %s Dateien…",
    "Analyze Audio (Timbre)": "Audio analysieren (Timbre)",
    "Re-analyze All Audio": "Alles Audio neu analysieren",
    "Measure the loudness of the whole library (%s tracks)?\n\n"
    "Already-measured tracks are skipped — only new ones are\n"
    "decoded (≈1 s each). You can cancel anytime; results so far\n"
    "are kept.":
        "Die Lautheit der ganzen Bibliothek über %s Titel messen?\n\n"
        "Bereits gemessene Titel werden übersprungen — nur neue\n"
        "werden dekodiert (≈1 s je Titel). Du kannst jederzeit\n"
        "abbrechen; bisherige Ergebnisse bleiben erhalten.",
    "Probe the silent stretches of the whole library (%s tracks, %s not "
    "probed yet)?\n\n"
    "Already-probed tracks are skipped — only new ones are\n"
    "decoded (≈0.3 s each). You can cancel anytime; results so far\n"
    "are kept.":
        "Die stillen Stellen der ganzen Bibliothek prüfen (%s Titel, "
        "%s noch nicht geprüft)?\n\n"
        "Bereits geprüfte Titel werden übersprungen — nur neue\n"
        "werden dekodiert (≈0,3 s je Titel). Du kannst jederzeit\n"
        "abbrechen; bisherige Ergebnisse bleiben erhalten.",
    "All %s tracks already have a measured vocal share.":
        "Alle %s Titel haben bereits einen gemessenen Gesangsanteil.",
    "Separate the vocals of %s not-yet-measured tracks (~%s min)?\n\n"
    "Demucs actually extracts the singing from each track — slow\n"
    "(~7 s per track) but far more reliable than the heuristics.\n"
    "You can cancel anytime; results so far are kept.":
        "Den Gesang von %s noch nicht gemessenen Titeln trennen (~%s Min.)?\n\n"
        "Demucs holt den Gesang wirklich aus jedem Titel heraus —\n"
        "langsam (~7 s je Titel), aber weit verlässlicher als die\n"
        "Heuristiken. Du kannst jederzeit abbrechen; bisherige\n"
        "Ergebnisse bleiben erhalten.",
    "Detect the highlights of every Paso Doble in the library (%s tracks)?\n\n"
    "Already-analyzed tracks are skipped — only new ones are\n"
    "decoded (a few seconds each). You can cancel anytime;\n"
    "results so far are kept.":
        "Die Höhepunkte jedes Paso Doble der Bibliothek erkennen (%s Titel)?\n\n"
        "Bereits analysierte Titel werden übersprungen — nur neue\n"
        "werden dekodiert (ein paar Sekunden je Titel). Du kannst\n"
        "jederzeit abbrechen; bisherige Ergebnisse bleiben erhalten.",
    "Fresh mix:": "Frische-Mischung:",
    "Set clock to": "Uhr stellen auf",
    "Draw tracks from": "Titel auswählen aus",
    "Songs needed for:": "Titel benötigt für:",
    "What to build": "Was erzeugt werden soll",
    "Round Strategy": "Rundenstrategie",
    "Middle of the round": "Mittelwert der Runde",
    "Lower — T%s": "Unten — T%s",
    "Middle — T%s": "Mitte — T%s",
    "Upper — T%s": "Oben — T%s",
    "Please wait": "Bitte warten",
    "Failed.": "Fehlgeschlagen.",
    "Add a page": "Seite hinzufügen",
    "Next page": "Nächste Seite",
    "Previous page": "Vorherige Seite",
    "Keep all": "Alle behalten",
    "Keep both": "Beide behalten",
    "Replace all": "Alle ersetzen",
    "Keep it": "Behalten",
    "🔈 Music volume": "🔈 Musiklautstärke",
    "Keep existing": "Vorhandenen behalten",
    "No key": "Keine Taste",
    "Print / Export": "Drucken / Exportieren",
    "USB export": "USB-Export",
    "Duplicate titles": "Doppelte Titel",
    "Possible duplicate": "Möglicherweise doppelt",
    "Check duplicates": "Auf Doppelte prüfen",
    "Pad settings": "Pad-Einstellungen",
    "Clear this pad": "Dieses Pad leeren",
    "Columns in the library": "Spalten der Bibliothek",
    "Columns in the track list": "Spalten der Titelliste",
    "Open wishlists": "Offene Wunschlisten",
    "Analyze PD highlights": "PD-Highlights analysieren",
    "Vocal + instr.": "Gesang + Instr.",
    "Use Timbre Similarity": "Timbre-Ähnlichkeit nutzen",
    "Load models": "Modelle laden",
    "Copy to clipboard": "In die Zwischenablage",
    "Press the keys you want": "Gewünschte Tasten drücken",
    "Click, then press the key that should do it": "Klicken, dann die Taste drücken, die es tun soll",
    "Restore slot defaults": "Standardbelegung wiederherstellen",
    # Its tooltip. The two %s are the first and last slot key, which are keys
    # on the keyboard and are shown as they are pressed.
    "Back to %s…%s, leaving the pad keys alone":
        "Zurück auf %s…%s, die Pad-Tasten bleiben unberührt",
    # A pad's own tooltip is built up in pieces: the title and the path lead,
    # and these two are glued on behind them. The %s is the slot key, which is
    # a key on the keyboard and is shown as it is pressed.
    "\nKey: %s": "\nTaste: %s",
    "\n⚠️ File not found": "\n⚠️ Datei nicht gefunden",
    "Remove this page": "Diese Seite entfernen",
    "Remove this competition": "Dieses Turnier entfernen",
    "Save all playlists": "Alle Wiedergabelisten speichern",
    "Save tournament day": "Turniertag speichern",
    "Clear all tournament-day playlists": "Alle Turniertag-Wiedergabelisten leeren",
    "All dances": "Alle Tänze",
    "All classes": "Alle Klassen",
    "All categories": "Alle Kategorien",
    "Added: all": "Hinzugefügt: alle",
    "Plays: all": "Gespielt: alle",
    "Parse schedule": "Zeitplan einlesen",
    "Filter by the instrumental tag": "Nach Instrumental-Kennzeichen filtern",
    "Short dance names  (LW, SB)": "Kurze Tanznamen  (LW, SB)",
    "Date only (no hour)": "Nur Datum (ohne Uhrzeit)",
    "🔢  Numbers (place in the list)": "🔢  Nummern (Platz in der Liste)",
    "Auto re-roll round on strategy change":
        "Runde bei Strategiewechsel neu würfeln",
    "Re-analyze tracks that already have highlights":
        "Titel mit vorhandenen Highlights neu analysieren",
    "An .m3u playlist file": "Eine .m3u-Wiedergabelisten-Datei",
    "Focused playlist (current deck)": "Aktive Wiedergabeliste (aktuelles Deck)",
    "Number of titles in this wishlist": "Anzahl Titel in dieser Wunschliste",

    # ── 🎨 Looks of your own: ⚙ Settings › Look and the editor (gui/dialogs/look_editor.py) ──
    "Own looks": "Eigene Looks",
    "none yet — ＋ New look…": "noch keine — ＋ Neuer Look…",
    "＋  New look…": "＋  Neuer Look…",
    "A look of your own, starting as a copy of the selected one.":
        "Ein eigener Look, zunächst eine Kopie des ausgewählten.",
    "✎  Edit…": "✎  Bearbeiten…",
    "🗑  Delete": "🗑  Löschen",
    "Import…": "Importieren…",
    "Add a look someone exported.":
        "Einen Look hinzufügen, den jemand exportiert hat.",
    "Export…": "Exportieren…",
    "Save the selected look of your own as a file, to pass it on.":
        "Den ausgewählten eigenen Look als Datei speichern, um ihn "
        "weiterzugeben.",
    "A look of your own, kept on this computer. ✎ Edit changes it, Export "
    "passes it on.":
        "Ein eigener Look, auf diesem Computer gespeichert. ✎ Bearbeiten "
        "ändert ihn, Exportieren gibt ihn weiter.",
    "%s (own)": "%s (eigen)",
    "Look not saved": "Look nicht gespeichert",
    "The looks file could not be written. The log names the reason.":
        "Die Look-Datei ließ sich nicht schreiben. Das Protokoll nennt den "
        "Grund.",
    "Delete look": "Look löschen",
    "Delete the look “%s”? This cannot be undone; an exported file "
    "of it stays.":
        "Den Look „%s“ löschen? Das lässt sich nicht rückgängig "
        "machen; eine exportierte Datei davon bleibt erhalten.",
    "Import a look": "Einen Look importieren",
    "Look not imported": "Look nicht importiert",
    "This file holds no look the app can use:\n%s":
        "Diese Datei enthält keinen Look, den die App verwenden kann:\n%s",
    "Export the look": "Den Look exportieren",
    "Look not exported": "Look nicht exportiert",
    "The file could not be written:\n%s":
        "Die Datei ließ sich nicht schreiben:\n%s",
    "🎨  Edit look": "🎨  Look bearbeiten",
    "Family: %s. The details it shares with the built-in looks of that "
    "group stay: faders, checkboxes, headers.":
        "Familie: %s. Was er mit den eingebauten Looks dieser Gruppe teilt, "
        "bleibt: Fader, Kontrollkästchen, Kopfzeilen.",
    "Grounds": "Flächen",
    "Window": "Fenster",
    "The ground of the main window and the dialogs.":
        "Der Grund des Hauptfensters und der Dialoge.",
    "Lists and fields": "Listen und Felder",
    "Tables, lists and text fields.": "Tabellen, Listen und Textfelder.",
    "Every other row": "Jede zweite Zeile",
    "The second row colour of a table.": "Die zweite Zeilenfarbe einer Tabelle.",
    "Headers": "Kopfzeilen",
    "Table headers and the menu bar.": "Tabellenköpfe und die Menüleiste.",
    "The ground of a tooltip.": "Der Grund eines Tooltips.",
    "Buttons": "Schaltflächen",
    "Button face": "Schaltfläche",
    "A button at rest.": "Eine Schaltfläche in Ruhe.",
    "Under the mouse": "Unter der Maus",
    "A button the mouse is over.": "Eine Schaltfläche unter dem Mauszeiger.",
    "Pressed": "Gedrückt",
    "A button held down.": "Eine gedrückt gehaltene Schaltfläche.",
    "Light from above": "Licht von oben",
    "Set, a button fades from this colour down to its face, like a key on a "
    "mixing desk. Off, the face is flat.":
        "Gesetzt, verläuft eine Schaltfläche von dieser Farbe nach unten in "
        "ihre Fläche, wie eine Taste an einem Mischpult. Aus, ist die Fläche "
        "eben.",
    "Header light from above": "Kopfzeilen-Licht von oben",
    "The same fade for the table headers and the deck title strips.":
        "Derselbe Verlauf für die Tabellenköpfe und die Titelleisten der Decks.",
    "Lines": "Linien",
    "Hairlines": "Haarlinien",
    "Frames, the table grid and separators.":
        "Rahmen, das Tabellengitter und Trennlinien.",
    "Outlines": "Umrisse",
    "A control's frame and the scrollbar handle.":
        "Der Rahmen eines Bedienelements und der Griff der Bildlaufleiste.",
    "All ordinary text.": "Aller gewöhnliche Text.",
    "Dim text": "Blasser Text",
    "Disabled text, placeholders and side notes.":
        "Deaktivierter Text, Platzhalter und Randnotizen.",
    "Accent": "Akzent",
    "The default button and a switched-on toggle.":
        "Die Standardschaltfläche und ein eingeschalteter Schalter.",
    "Text on the accent": "Text auf dem Akzent",
    "The caption on an accent fill.": "Die Beschriftung auf einer Akzentfläche.",
    "Accent as text": "Akzent als Text",
    "Links, focus rings and the round bands' lettering.":
        "Links, Fokusringe und die Schrift der Rundenbänder.",
    "Selection": "Auswahl",
    "Selected row": "Ausgewählte Zeile",
    "The band of the selected row.": "Das Band der ausgewählten Zeile.",
    "Text on the selection": "Text auf der Auswahl",
    "The text in that band.": "Der Text in diesem Band.",
    "Fade": "Verlauf",
    "off": "aus",
    "Shape and lettering": "Form und Schrift",
    "Corners:": "Ecken:",
    "Buttons:": "Schaltflächen:",
    "Tabs:": "Reiter:",
    "Focus:": "Fokus:",
    "Font:": "Schrift:",
    "Outlined": "Umrandet",
    "Flat, no frame": "Flach, ohne Rahmen",
    "Desk key, lit from above": "Pult-Taste, von oben beleuchtet",
    "Dark, glowing rim when on": "Dunkel, leuchtender Rand wenn an",
    "Soft filled": "Sanft gefüllt",
    "Pill, fully rounded": "Pille, ganz gerundet",
    "2 px frame, high contrast": "2-px-Rahmen, hoher Kontrast",
    "Underlined": "Unterstrichen",
    "Segmented": "Segmentiert",
    "Desk keys": "Pult-Tasten",
    "Pills": "Pillen",
    "Ring around the field": "Ring um das Feld",
    "Line under the field": "Linie unter dem Feld",
    "Saved looks are kept on this computer. The app takes a changed look on "
    "its next start.":
        "Gespeicherte Looks bleiben auf diesem Computer. Die App übernimmt "
        "einen geänderten Look beim nächsten Start.",
    "⚠ Hard to read:": "⚠ Schwer lesbar:",
    "✓ Every text reads clearly against its ground.":
        "✓ Jeder Text hebt sich deutlich von seinem Grund ab.",
    "%s: %.1f : 1, should be at least %.1f":
        "%s: %.1f : 1, sollte mindestens %.1f sein",
    "Text on lists": "Text auf Listen",
    "Text on every other row": "Text auf jeder zweiten Zeile",
    "Text on the window": "Text auf dem Fenster",
    "Text on buttons": "Text auf Schaltflächen",
    "Dim text on lists": "Blasser Text auf Listen",
    "Planning": "Planung",
    "Playing": "Wiedergabe",
    "Group": "Gruppe",
    "Heat %d": "Gruppe %d",
    "▼  PRELIMINARY ROUND  (2 heats)": "▼  VORRUNDE  (2 Gruppen)",
    "▼  Slow Waltz": "▼  Langsamer Walzer",
    "Button": "Schaltfläche",
    "Switched on": "Eingeschaltet",
    "Disabled": "Deaktiviert",
    "Search…": "Suchen…",
    "Ticked": "Angehakt",
    "Dim text: a hint, a placeholder.": "Blasser Text: ein Hinweis, ein Platzhalter.",

    # ── Window and dialog titles ─────────────────────────────────────────────
    "Welcome to DanceSport Planner & Player": "Willkommen bei DanceSport Planner & Player",
    "AI Song Suggestions": "KI-Titelvorschläge",
    "Previous session crashed": "Letzte Sitzung ist abgestürzt",
    "Previous session logged an error": "Letzte Sitzung hat einen Fehler protokolliert",
    "⚠  Last session hit an error it did not handle; the app may have kept running.\n"
    "\n"
    "The error is under 'Show Details…' (it is overwritten on every start).":
        "⚠  Die letzte Sitzung hatte einen nicht abgefangenen Fehler; die App lief danach womöglich weiter.\n"
        "\n"
        "Der Fehler steht unter „Details anzeigen…“ (er wird bei jedem Start überschrieben).",
    "Settings — app mode, library paths & analysis":
        "Einstellungen — Modus, Bibliothekspfade & Analyse",
    "Settings — library paths, global search & analysis":
        "Einstellungen — Bibliothekspfade, globale Suche & Analyse",
    "⌨  Keyboard shortcuts  (F1)": "⌨  Tastenkürzel  (F1)",
    "⛶  Fullscreen  (F11)": "⛶  Vollbild  (F11)",
    "⛶  Exit Fullscreen  (F11)": "⛶  Vollbild beenden  (F11)",
    "⛶  Fullscreen clock:":
        "⛶  Uhr im Vollbild:",
    "Date and time (Sat, 10.10.2026 20:45:12)":
        "Datum und Uhrzeit (Sa, 10.10.2026 20:45:12)",
    "Only the time (20:45:12)":
        "Nur die Uhrzeit (20:45:12)",
    "Shortcuts (F1), manual and about this app":
        "Tastenkürzel (F1), Handbuch und Über diese App",
    "📖  Manual": "📖  Handbuch",
    "ℹ  About…": "ℹ  Über…",
    "About": "Über",
    "Project": "Projekt",
    "Closing": "Wird beendet",
    "🔉 Fading out the music…\nThe app closes in a moment.":
        "🔉 Die Musik wird ausgeblendet…\nDie App schließt gleich.",
    "Music is playing": "Musik läuft",
    "Music is playing. Quit anyway and stop it?":
        "Es läuft Musik. Trotzdem beenden und sie anhalten?",
    "Author": "Autor",
    "License": "Lizenz",
    "App icon": "App-Icon",
    "Icons": "Symbole",
    "Voices": "Stimmen",
    "AI-generated, non-commercial use": "KI-generiert, nur nicht-kommerzielle Nutzung",
    "Model": "Modell",
    "Libraries": "Bibliotheken",
    "Word lists: %s": "Wortlisten: %s",
    "all licences": "alle Lizenzen",
    "Which library should this index cover?":
        "Welche Bibliothek soll dieser Index abdecken?",
    "What should be exported?":
        "Was soll in das Hallen-Paket?",

    # ── Status messages ──────────────────────────────────────────────────────
    "Settings saved.": "Einstellungen gespeichert.",
    "Database cleanup done.": "Datenbank-Aufräumen abgeschlossen.",
    "Loading library…": "Bibliothek wird geladen…",
    "Loading music library…": "Musikbibliothek wird geladen…",
    "Library: loading…": "Bibliothek: wird geladen…",
    "Generating playlist…": "Wiedergabeliste wird erzeugt…",
    "Matching against your library…": "Abgleich mit deiner Bibliothek…",
    "Dance music for kids from the last 18 months": "Tanzmusik für Kinder aus den letzten 18 Monaten",
    "🤖  The model is thinking": "🤖  Das Modell denkt nach",
    "Asking the model…": "Modell wird gefragt…",
    "Asking the model for a playlist…": "Modell wird nach einer Wiedergabeliste gefragt…",
    "Fetching the model list…": "Modellliste wird geholt…",
    "Cancelling…": "Wird abgebrochen…",
    "Analysis failed.": "Analyse fehlgeschlagen.",
    "AI playlist failed.": "KI-Wiedergabeliste fehlgeschlagen.",
    "AI playlist: nothing usable.": "KI-Wiedergabeliste: nichts Verwertbares.",
    "Practice failed.": "Eintanzen fehlgeschlagen.",
    "Practice: no matching tracks.": "Eintanzen: keine passenden Titel.",
    "Global index failed.": "Globaler Index fehlgeschlagen.",
    "Similar-track analysis failed.": "Ähnlichkeitsanalyse fehlgeschlagen.",
    "Repository scan cancelled.": "Durchsuchen des Repositorys abgebrochen.",
    "Import: no tracks detected": "Import: keine Titel erkannt",
    "No parseable suggestions returned.":
        "Keine auswertbaren Vorschläge erhalten.",
    "Could not fetch models (using fallback list).":
        "Modelle konnten nicht geladen werden (Ersatzliste wird genutzt).",
    "Load the music library first.": "Bitte zuerst die Musikbibliothek laden.",
    "Nothing to export — all playlists are empty.":
        "Nichts zu exportieren — alle Wiedergabelisten sind leer.",
    "Nothing to save — all playlists are empty.":
        "Nichts zu speichern — alle Wiedergabelisten sind leer.",
    "Nothing to save — the day decks are empty.":
        "Nichts zu speichern — die Tagesdecks sind leer.",
    "Nothing to save yet.": "Noch nichts zu speichern.",
    "Nothing to undo yet": "Noch nichts rückgängig zu machen",
    "Nothing to redo": "Nichts zu wiederholen",
    # The %s is what the step did, from describe_change_from below.
    "Undo: %s\n%s step(s) available  ·  Ctrl+Z":
        "Rückgängig: %s\n%s Schritt(e) verfügbar  ·  Strg+Z",
    "Redo: %s\n%s step(s) available  ·  Ctrl+Y":
        "Wiederholen: %s\n%s Schritt(e) verfügbar  ·  Strg+Y",
    "↶  Undo — %s": "↶  Rückgängig — %s",
    "↷  Redo — %s": "↷  Wiederholen — %s",
    # What an undo/redo step did, in words — the ↶/↷ tooltip and its toast are
    # built around these, so they have to travel together. Track names inside
    # the %s stay as they are.
    "restored %s": "%s wiederhergestellt",
    "removed %s": "%s entfernt",
    "replaced %s → %s": "%s ersetzt → %s",
    "moved %s": "%s verschoben",
    "playlist rename": "Wiedergabeliste umbenannt",
    "deck layout change": "Deck-Aufteilung geändert",
    "view / settings change": "Ansicht / Einstellungen geändert",
    "“%s” and “%s”": "„%s“ und „%s“",
    "%s tracks (“%s”, “%s”, …)": "%s Titel („%s“, „%s“, …)",
    "No files added yet.": "Noch keine Dateien hinzugefügt.",
    "No song selected": "Kein Titel ausgewählt",
    "No playing row found.": "Keine spielende Zeile gefunden.",
    "No dances for this class.": "Keine Tänze für diese Klasse.",
    "No similar tracks found.": "Keine ähnlichen Titel gefunden.",
    "No similar tracks found for that file.":
        "Keine ähnlichen Titel zu dieser Datei gefunden.",
    "No reference playlist yet.": "Noch keine Referenz-Wiedergabeliste.",
    "No auto-advance pause is running to extend.":
        "Es läuft keine Auto-Weiter-Pause, die verlängert werden könnte.",
    "The cartwall's page, cursor and volume keys are on the ⌨  Desk keys tab.":
        "Die Seiten-, Cursor- und Lautstärke-Tasten der Cartwall stehen im Tab ⌨  Pult-Tasten.",
    "This wall has no pads yet.": "Diese Cartwall hat noch keine Pads.",
    "Your wishlist is empty — add tracks to a wishlist first.":
        "Die Wunschliste ist leer — bitte zuerst Titel aufnehmen.",
    "Saved — it takes effect the next time you start the app.":
        "Gespeichert — wirksam beim nächsten Start der App.",
    "Then restart the app — nothing else to configure.":
        "Dann die App neu starten — sonst ist nichts einzustellen.",
    "ffmpeg not found": "ffmpeg nicht gefunden",
    "In a terminal:":
        "Im Terminal:",
    "…no Homebrew yet? That line first:":
        "…noch kein Homebrew? Dann zuerst diese Zeile:",
    "…or with Homebrew, on any distro:":
        "…oder mit Homebrew, auf jeder Distribution:",
    "…or download a build from <a href='https://www.gyan.dev/ffmpeg/builds/'>gyan.dev/ffmpeg/builds</a> and drop <code>ffmpeg.exe</code> into this app's folder.":
        "…oder einen Build von <a href='https://www.gyan.dev/ffmpeg/builds/'>gyan.dev/ffmpeg/builds</a> laden und <code>ffmpeg.exe</code> in den Ordner dieser App legen.",
    "(multimedia unavailable)": "(Multimedia nicht verfügbar)",
    "Play a title first — then TSO sets its heat tempo.":
        "Erst einen Titel abspielen — dann setzt TSO das Tempo der Gruppe.",
    "This title has no detected tempo — can't equalize.":
        "Für diesen Titel wurde kein Tempo erkannt — kein Angleichen möglich.",
    "The fader can't reach that tempo for this title.":
        "Der Fader erreicht dieses Tempo für diesen Titel nicht.",
    "Preview player disabled — re-enable it in ⚙ Settings.":
        "Vorschau-Player deaktiviert — in ⚙ Einstellungen wieder einschalten.",
    "Pick a playlist again to choose a different track":
        "Erneut eine Wiedergabeliste wählen, um einen anderen Titel zu nehmen",
    "Pick “Replace…” again to choose a different track":
        "Erneut „Ersetzen…“ wählen, um einen anderen Titel zu nehmen",
    # The round name comes from the config and stays as the user typed it; the
    # strategy is a catalog key of its own (STRATEGY_LABELS, translated at the
    # combo), so it arrives here already German.
    "%s: strategy set to %s — ↺ a song or dance to apply":
        "%s: Strategie auf %s gesetzt — ↺ an einem Titel oder Tanz wendet sie an",
    "%s: %s · %s — ↺ a song or dance to apply":
        "%s: %s · %s — ↺ an einem Titel oder Tanz wendet sie an",
    "↻ %s re-rolled — %s": "↻ %s neu gewürfelt — %s",
    "↻ %s re-rolled — %s · %s": "↻ %s neu gewürfelt — %s · %s",
    "Re-roll failed: %s": "Neu würfeln fehlgeschlagen: %s",
    "this comp": "dieses Turnier",
    "all playlists": "alle Wiedergabelisten",

    # ── Tooltips and hints on the desk ───────────────────────────────────────
    "Listen to this track": "Diesen Titel anhören",
    "Play / stop this track": "Diesen Titel abspielen / stoppen",
    "Play / stop this file": "Diese Datei abspielen / stoppen",
    "Play / stop the base track these results are based on":
        "Ausgangstitel dieser Ergebnisse abspielen / stoppen",
    "Listen to this pad while you set its level":
        "Dieses Pad anhören, während der Pegel eingestellt wird",
    "Jump back to the start (0:00) of this track":
        "Zurück an den Anfang (0:00) dieses Titels",
    "Click to collapse / expand": "Klicken zum Ein- / Ausklappen",
    "Click to focus · right-click or double-click to rename":
        "Klicken zum Aktivieren · Rechtsklick oder Doppelklick zum Umbenennen",
    "Double-click to rename this page": "Doppelklick benennt diese Seite um",
    "Double-click to type a value": "Doppelklick, um einen Wert einzugeben",
    "Drag here to move": "Zum Verschieben hier ziehen",
    "Drag here to move the preview player":
        "Vorschau-Player zum Verschieben hier ziehen",
    "Unfold this playlist": "Diese Wiedergabeliste aufklappen",
    "Fold the library pane to its header":
        "Bibliotheksbereich auf die Kopfzeile einklappen",
    # %s is a deck's or the 🤸 panel's own name, which stays as it is.
    "%s — folded.  Click to unfold.": "%s — eingeklappt.  Klicken zum Aufklappen.",
    "%s — folded.  Click to open.": "%s — eingeklappt.  Klicken zum Öffnen.",
    "Open the %s panel.": "Den %s-Bereich öffnen.",
    # %s is the 🤸 panel's own name (Eintanzen), which stays as it is.
    "Compact the %s panel to its header tab —\n"
    "click the tab (or this arrow) to open it again.":
        "Den %s-Bereich auf seinen Kopf-Reiter einklappen —\n"
        "auf den Reiter (oder diesen Pfeil) klicken öffnet ihn wieder.",
    "Close the preview and stop playback  (Ctrl+X / Esc)":
        "Vorschau schließen und Wiedergabe stoppen  (Strg+X / Esc)",
    "Close the tournament day — clears all 📅 day decks":
        "Turniertag schließen — leert alle 📅 Tagesdecks",
    "Back to this slot's default key": "Zurück zur Standardtaste dieses Platzes",
    "Export or import this wall": "Diese Cartwall exportieren oder importieren",
    "🔉  Duck to:": "🔉  Absenken auf:",
    "How loud everything stays while 🔉 Duck is pressed on the player\ncard, the mini player or the presenter screen: low enough to talk\nover, loud enough to keep the floor moving. 0 % is silence.":
        "Wie laut alles bleibt, während 🔉 Absenken auf der Player-Karte,\ndem Mini-Player oder dem Präsentationsbildschirm gedrückt ist: leise\ngenug zum Drüberreden, laut genug, dass die Fläche weitertanzt. 0 % ist Stille.",
    "🎵  When the main player starts a title:":
        "🎵  Wenn der Hauptplayer einen Titel startet:",
    "<b>🎛 Cartwall</b> — what the pads do to the music, and what every pad follows unless it was given its own.":
        "<b>🎛 Cartwall</b> — was die Pads mit der Musik machen, und was jedes Pad übernimmt, solange es keine eigene Einstellung hat.",
    "🎛  All pads":
        "🎛  Alle Pads",
    "🎶  Pads set to 🎶 Background":
        "🎶  Pads mit 🎶 Hintergrund",
    "Tapped again or ⏹, a background pad fades out like every other pad (⏱ above).":
        "Erneut angetippt oder mit ⏹ blendet ein Hintergrund-Pad aus wie jedes andere Pad (⏱ oben).",
    "⏱  Tapped again or ⏹ — fade the pad out over:":
        "⏱  Erneut angetippt oder ⏹ — Pad ausblenden über:",
    "How long a pad takes to let go when it is tapped again or ⏹\nstops the wall. A pad can override this in its own settings.":
        "Wie lange ein Pad zum Ausblenden braucht, wenn es erneut angetippt wird\noder ⏹ die Cartwall stoppt. Ein Pad kann das in seinen eigenen Einstellungen überschreiben.",
    "🔉  Ticking 🎶 Background sets the pad's volume to:":
        "🔉  🎶 Hintergrund ankreuzen setzt die Lautstärke des Pads auf:",
    "A bed at full volume is as loud as the dance music it fills in\nfor. Pads already set to 🎶 Background keep their own volume.":
        "Ein Hintergrund in voller Lautstärke ist so laut wie die Tanzmusik,\nderen Pause er füllt. Pads, die schon 🎶 Hintergrund sind, behalten ihre Lautstärke.",
    "▶  When fired — fade the pad in over:":
        "▶  Beim Abfeuern — Pad einblenden über:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to come\nup from silence when it is fired. 0 s starts it at full volume.":
        "Wie lange ein 🎛 Cartwall-Pad mit 🎶 Hintergrund braucht, um\nbeim Abfeuern aus der Stille hochzukommen. 0 s startet es mit voller Lautstärke.",
    "🌙  …fading the pad out over:":
        "🌙  …Pad dabei ausblenden über:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to go\nsilent once a title starts.":
        "Wie lange ein 🎛 Cartwall-Pad mit 🎶 Hintergrund braucht, um\nstumm zu werden, sobald ein Titel startet.",
    "⏳  When the main player stops — wait:":
        "⏳  Wenn der Hauptplayer stoppt — warten:",
    "How long the main player has to stay stopped before a 🎛 cartwall\npad set to 🎶 Background fades back in.\n\nBetween two titles the deck stops for a moment. Without a wait,\nthe bed would swell up in every such gap and dip again as soon as\nthe next title starts. A title starting during the wait keeps the\nbed down.\n\nThere is no wait when a title starts: the bed gets out of the way\nat once, so it never plays over the first notes.\n\n0 s brings it back the moment the music stops, gaps included.\nStandard 0.3 s; much longer feels as if the bed lags behind.":
        "Wie lange der Hauptplayer gestoppt sein muss, bevor ein 🎛 Cartwall-Pad\nmit 🎶 Hintergrund wieder einblendet.\n\nZwischen zwei Titeln stoppt das Deck kurz. Ohne Wartezeit würde der\nTeppich in jeder solchen Lücke anschwellen und beim nächsten Titel\ngleich wieder abtauchen. Startet während der Wartezeit ein Titel,\nbleibt der Teppich unten.\n\nBeim Start eines Titels gibt es keine Wartezeit: Der Teppich macht\nsofort Platz und spielt nie über die ersten Töne.\n\n0 s holt ihn zurück, sobald die Musik stoppt, auch in den Lücken.\nStandard 0,3 s; viel länger wirkt, als hinke der Teppich hinterher.",
    "🌅  …then fade the pad back in over:":
        "🌅  …dann Pad wieder einblenden über:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to come\nback up to its full volume once the music stops.":
        "Wie lange ein 🎛 Cartwall-Pad mit 🎶 Hintergrund braucht, um\nwieder auf volle Lautstärke zu kommen, wenn die Musik aufhört.",
    "🖌  Default wall colour:":
        "🖌  Standardfarbe der Cartwall:",
    "The wall's default colour: every pad without a colour of its own\n(🎨 Colour ▸ Wall default) shows it. A pad given its own keeps it.":
        "Die Standardfarbe der Cartwall: jedes Pad ohne eigene Farbe\n(🎨 Farbe ▸ Cartwall-Standard) zeigt sie. Ein Pad mit eigener Farbe behält sie.",
    "Mute and keep playing":
        "Stumm weiterlaufen",
    "What a 🎛 cartwall pad set to 🎶 Background does once the music\nstarts.\n\nMute and keep playing: it runs on silently under the title and\nfades back in when the music stops.\nPause: it holds where it was and carries on from there when\nthe music stops.":
        "Was ein 🎛 Cartwall-Pad mit 🎶 Hintergrund tut, sobald die Musik\nstartet.\n\nStumm weiterlaufen: Es läuft unter dem Titel lautlos weiter und\nblendet wieder ein, wenn die Musik aufhört.\nPausieren: Es hält an, wo es gerade ist, und spielt von dort weiter,\nwenn die Musik aufhört.",
    "🎶  Background: pause while a title plays":
        "🎶  Hintergrund: pausieren, solange ein Titel läuft",
    "The other way round from 🔈: a title starting on the main\nplayer pauses this pad, and it carries on from where it was\nwhen the music stops.\n(⚙ Settings → 🎛 Cartwall → 🎶 Background pads)":
        "Andersherum als 🔈: Startet ein Titel im Hauptplayer, pausiert\ndieses Pad und spielt dort weiter, wo es war,\nwenn die Musik aufhört.\n(⚙ Einstellungen → 🎛 Cartwall → 🎶 Hintergrund-Pads)",
    "🔈  While a pad plays, the main music ducks to:":
        "🔈  Während ein Pad spielt, wird die Hauptmusik abgesenkt auf:",
    "How loud the music stays while a 🎛 cartwall pad set to 🔈 pull\nthe music down plays, in percent of its volume like 🔉 Duck to.\n10 % is about −20 dB: a fanfare cuts through. 30 % (about −10 dB)\nonly sits the music back. 0 % is silence.":
        "Wie laut die Musik bleibt, während ein 🎛 Cartwall-Pad mit 🔈 Musik\nabsenken spielt, in Prozent ihrer Lautstärke wie bei 🔉 Absenken auf.\n10 % sind etwa −20 dB: eine Fanfare setzt sich durch. 30 % (etwa −10 dB)\nnimmt die Musik nur zurück. 0 % ist Stille.",
    "A duck, here or a pad's on the 🎛 Cartwall tab, is a percentage of the music's volume, not of its loudness: 50 % ≈ −6 dB, 30 % ≈ −10 dB (sounds about half as loud), 20 % ≈ −14 dB, 10 % ≈ −20 dB.":
        "Eine Absenkung, hier oder die eines Pads im Reiter 🎛 Cartwall, ist ein Prozentsatz der Lautstärke der Musik, nicht ihrer empfundenen Lautheit: 50 % ≈ −6 dB, 30 % ≈ −10 dB (klingt etwa halb so laut), 20 % ≈ −14 dB, 10 % ≈ −20 dB.",
    "↩  Fade in at a time marker over:":
        "↩  An einer Zeitmarke einblenden über:",
    "A title picked up at its ↩ time marker lands in the middle of the\n"
    "music, so the big player brings it up over these seconds. A Paso\n"
    "Doble always starts abruptly: the couples stand and go on the beat.\n"
    "0 = off.":
        "Ein Titel, der an seiner ↩ Zeitmarke weiterläuft, setzt mitten in der\nMusik ein, also blendet ihn der große Player über diese Sekunden auf.\nEin Paso Doble setzt immer abrupt ein: Die Paare stehen und gehen auf\nden Schlag los. 0 = aus.",
    "🌅  Fade each title in over:":
        "🌅  Jeden Titel einblenden über:",
    "The big player starts every title at silence and brings it up\nover these seconds of music. Not a title a 🔀 crossfade brings in,\nwhich has its own ramp. Couples start on the first downbeat, so\nleave it off for a competition. 0 = off.":
        "Der große Player startet jeden Titel in Stille und blendet ihn\nüber diese Sekunden Musik auf. Nicht einen Titel, den eine\n🔀 Überblendung hereinholt – die hat ihre eigene Rampe. Paare\nbeginnen auf dem ersten Schlag, also bei einem Turnier aus\nlassen. 0 = aus.",
    "⏩  Start each title this far in:":
        "⏩  Jeden Titel so weit drin starten:",
    "The big player skips the first seconds of every title. They do\nnot count against the play length. A title picked up where it\nwas left starts there instead, and a silent intro is still\nskipped on top. Cuts the same seconds from every title. 0 = off.":
        "Der große Player überspringt die ersten Sekunden jedes Titels.\nSie zählen nicht zur Spiellänge. Ein Titel, der dort\naufgenommen wird, wo er verlassen wurde, startet stattdessen\ndort, und ein stilles Intro wird zusätzlich übersprungen.\nSchneidet bei jedem Titel dieselben Sekunden ab. 0 = aus.",
    "Reset the tempo to ±0 % (or double-click the fader)":
        "Tempo auf ±0 % zurücksetzen (oder Doppelklick auf den Fader)",
    "Volume adjustment of this track by Equalize volume (R128)":
        "Lautstärkeanpassung dieses Titels durch Lautstärke angleichen (R128)",
    "When the library first saw the file (the date it was imported)":
        "Wann die Bibliothek die Datei zum ersten Mal gesehen hat (das Importdatum)",
    "When the file was created on disk (a copied file gets a new creation time)":
        "Wann die Datei auf dem Datenträger erstellt wurde (eine kopierte Datei bekommt ein neues Erstelldatum)",
    "When the file was last written, tag edits included":
        "Wann die Datei zuletzt geschrieben wurde, Tag-Änderungen eingeschlossen",
    "Year from the MP3 tag; the file name only when the tag has none":
        "Jahr aus dem MP3-Tag; der Dateiname nur, wenn der Tag keins hat",
    "Created": "Erstellt",
    "Modified": "Geändert",
    "Replace via the similar-tracks picker":
        "Über die Auswahl ähnlicher Titel ersetzen",
    "Put the shipped rule set back.": "Mitgeliefertes Regelwerk wiederherstellen.",
    "Put the whole transcript on the clipboard.":
        "Den gesamten Verlauf in die Zwischenablage legen.",
    "Pick a length or type one: m:ss, seconds, or 'full'":
        "Länge wählen oder eingeben: m:ss, Sekunden oder 'komplett'",
    "%s — its own length":
        "%s — eigene Länge",
    "This dance has its own play length in the 🏆 tournament set\n(⚙ Settings → 🎛 Playsets). − / + and typing change it there.":
        "Dieser Tanz hat im 🏆 Turnier-Set eine eigene Spiellänge\n(⚙ Einstellungen → 🎛 Spiel-Sets). − / + und Eintippen ändern sie dort.",
    "<b>⏱ Per dance</b> — a dance given a length of its own is cut there instead, as long as a list plays this set's length and is not on ⏭ Auto with no pause. The ▶ Playing panel names the dance under its length.":
        "<b>⏱ Pro Tanz</b> — ein Tanz mit eigener Länge wird stattdessen dort geschnitten, solange eine Liste die Länge dieses Sets spielt und nicht ohne Pause auf ⏭ Auto läuft. Der Bereich ▶ Abspielen nennt den Tanz unter seiner Länge.",
    "— the set's length":
        "— Länge des Sets",
    "<b>💃 Per dance</b> — pick a dance: its length, its rounds, its pitch target and its relaxed top tempo. The list names what differs from the default.":
        "<b>💃 Pro Tanz</b> — einen Tanz wählen: seine Länge, seine Runden, seinen Zieltakt und sein gemütliches Höchsttempo. Die Liste nennt, was vom Standard abweicht.",
    "🎉 Party dances":
        "🎉 Partytänze",
    "⏱  Length:":
        "⏱  Länge:",
    "🎚  Pitch to:":
        "🎚  Ziehen auf:",
    "🛋  Top tempo:":
        "🛋  Höchsttempo:",
    "<b>⏱ Per round</b> — the lengths of one kind of round, every heat of it alike, on top of the per-dance ones. Left on “— the dance's length”, a dance runs its per-dance length in that round. One setting covers every intermediate round.":
        "<b>⏱ Pro Runde</b> — die Längen einer Art von Runde, in jeder ihrer Gruppen gleich, zusätzlich zu denen pro Tanz. Auf „— Länge des Tanzes“ belassen, läuft ein Tanz in dieser Runde mit seiner Länge pro Tanz. Eine Einstellung gilt für jede Zwischenrunde.",
    "after highlight %d":
        "nach Highlight %d",
    "Full, or stop after a highlight — the same as 🐂 Paso Doble: stop after highlight above.":
        "Komplett oder Stopp nach einem Highlight — dasselbe wie 🐂 Paso Doble: Stopp nach Highlight oben.",
    "Full, or stop after a highlight in this kind of round — a final in full, a Vorrunde after the 2nd.":
        "Komplett oder Stopp nach einem Highlight in dieser Art Runde — ein Finale komplett, eine Vorrunde nach dem 2.",
    "— the dance's length":
        "— Länge des Tanzes",
    "m:ss, seconds, or 'full' — Enter to keep, Esc to abandon":
        "m:ss, Sekunden oder 'komplett' — Enter übernimmt, Esc verwirft",
    "full — to each title's own end": "komplett — bis zum eigenen Ende jedes Titels",
    # The play-length readout in its off position; typed back, it parses to 0.
    "full": "komplett",
    "🎯  no marks — scrub to a crash and mark it":
        "🎯  keine Marken — zu einem Schlag spulen und markieren",
    "“Proven” = songs in any of your playlists · “New” = in none.":
        "„Bewährt“ = Titel aus einer deiner Wiedergabelisten · „Neu“ = aus keiner.",
    "e.g. a song title, mood, or leave blank":
        "z. B. ein Titel, eine Stimmung — oder leer lassen",
    "API base URL:": "API-Basis-URL:",
    "API key  (free OpenRouter key from openrouter.ai/keys):":
        "API-Schlüssel  (kostenloser OpenRouter-Schlüssel auf openrouter.ai/keys):",

    # ── Drop zones ───────────────────────────────────────────────────────────
    "Drag in playlists / files…": "Wiedergabelisten / Dateien hineinziehen…",
    "Drop .m3u playlists or audio files here, or click to browse":
        "*.m3u-Wiedergabelisten oder Audiodateien hierher ziehen oder klicken zum Suchen",
    "Drop an audio file here, or click to browse":
        "Audiodatei hierher ziehen oder klicken zum Suchen",
    "Drop saved .m3u playlists here, or click to browse":
        "Gespeicherte .m3u-Wiedergabelisten hierher ziehen oder klicken zum Suchen",
    "Drop playlists above to check them.":
        "Wiedergabelisten oben ablegen, um sie zu prüfen.",
    "Saved playlists dragged in (.m3u)…":
        "Hineingezogene gespeicherte Wiedergabelisten (.m3u)…",
    "Choose an .m3u file…": "Eine .m3u-Datei wählen…",
    "Browse…": "Durchsuchen…",
    "Add…": "Hinzufügen…",
    "Build / refresh…": "Erstellen / auffrischen…",
    "  Pick a colour…": "  Farbe wählen…",
    "↑ resolved above": "↑ oben gelöst",
    "— Latin —": "— Latein —",

    # ── The menus, buttons and tabs with an emoji in front ────────────────────
    "⚙  Settings": "⚙  Einstellungen",
    "⚗ Analysis": "⚗ Analyse",
    "Default: %s": "Standard: %s",
    "<span style=\"color:%s\">Blue</span>: changed from the default":
        "<span style=\"color:%s\">Blau</span>: anders als der Standard",
    "🔎 Find a setting…": "🔎 Einstellung finden…",
    "Enter: the next match. Esc: empty the field.": "Enter: der nächste Treffer. Esc: das Feld leeren.",
    "No match": "Kein Treffer",
    "🗄 Database": "🗄 Datenbank",
    "💾 Daily backup": "💾 Tägliche Sicherung",
    "🔀 Between PCs": "🔀 Zwischen PCs",
    "🧹 Upkeep": "🧹 Pflege",
    "🎨 Look": "🎨 Aussehen",
    "🖥 Presenter": "🖥 Präsentation",
    "⚙ General": "⚙ Allgemein",
    "📁 Paths": "📁 Pfade",
    "🔊 Sound": "🔊 Ton",
    "📁  New folder…": "📁  Neuer Ordner…",
    "⌨  Shortcuts…": "⌨  Tastenkürzel…",
    "⚙  Cartwall settings…": "⚙  Cartwall-Einstellungen…",
    "❔  Shortcuts": "❔  Tastenkürzel",
    "▶  Playing": "▶  Wiedergabe",
    "▶  Playing mode": "▶  Wiedergabe-Modus",
    "▶  Load onto the focused deck": "▶  Auf das aktive Deck laden",
    "▴  Fold decks": "▴  Decks",
    "⊟  Collapse all": "⊟  Einklappen",
    "⏹  Stop all": "⏹  Alles stoppen",
    "⏸  Auto-advance…": "⏸  Auto-Weiter…",
    "⏱ calculating…": "⏱ wird berechnet…",
    "⏳  Comparing…": "⏳  Vergleiche…",
    "⚡  Generate Playlist": "⚡  Wiedergabeliste erzeugen",
    "✅  Apply": "✅  Übernehmen",
    "✅  Keep": "✅  Behalten",
    "✅  Keep all": "✅  Alle behalten",
    "✅  Use this track as replacement": "✅  Diesen Titel als Ersatz nehmen",
    "✅  No duplicate songs across your open playlist(s).":
        "✅  Keine doppelten Titel in den offenen Wiedergabelisten.",
    "✎  Rename…": "✎  Umbenennen…",
    "✏  Rename": "✏  Umbenennen",
    "📅  New tournament day…": "📅  Neuer Turniertag…",
    "✏️  Rename tab…": "✏️  Reiter umbenennen…",
    "✏️  Edit highlights": "✏️  Highlights bearbeiten",
    "✏  Editing — pads do not play. Ctrl+click picks several, right-click ⚙ Settings… sets them together.":
        "✏  Bearbeiten — Pads spielen nicht. Strg+Klick wählt mehrere, Rechtsklick ⚙ Einstellungen… stellt sie gemeinsam ein.",
    "✕  Close tournament day": "✕  Turniertag schließen",
    "✦  Only never played": "✦  Nur nie gespielte",
    "✦ Never played": "✦ Nie gespielt",
    "➕  Add": "➕  Hinzufügen",
    "➕  Add a heat to this round": "➕  Gruppe zu dieser Runde",
    "➕  Add files…": "➕  Dateien hinzufügen…",
    "➕  Both": "➕  Beide",
    "➕ Add competition": "➕ Turnier hinzufügen",
    "➖  Remove selected": "➖  Auswahl entfernen",
    "＋  Add playlists…": "＋  Wiedergabelisten hinzufügen…",
    "⬆  Move backup up into this empty slot":
        "⬆  Reserve in diesen freien Platz hochziehen",
    "⇅  Swap these two titles\tAlt+S": "⇅  Diese beiden Titel tauschen\tAlt+S",
    "♊  Remove duplicate titles in this list":
        "♊  Doppelte Titel in dieser Liste entfernen",
    "⭐  Favorites": "⭐  Favoriten",
    "⭐  Favorites library": "⭐  Favoriten-Bibliothek",
    "🎯  Favorites library": "🎯  Favoriten-Bibliothek",
    "⭐  Open wishlists": "⭐  Offene Wunschlisten",
    "⭐  Only tracks in my wishlist(s)": "⭐  Nur Titel aus meinen Wunschlisten",
    "⭐  Find similar (in my wishlist only)":
        "⭐  Ähnliche finden (nur in der Wunschliste)",
    "⭐  Find similar in wishlist (run Audio Analysis first)":
        "⭐  Ähnliche in der Wunschliste (erst Audio-Analyse ausführen)",
    "⭐  Find similar in wishlist (wishlist is empty)":
        "⭐  Ähnliche in der Wunschliste (Wunschliste ist leer)",
    "🌱  Find similar (never played)": "🌱  Ähnliche finden (nie gespielt)",
    "🌱  Find similar, never played (run Audio Analysis first)":
        "🌱  Ähnliche, nie gespielt (erst Audio-Analyse ausführen)",
    "🌱  Freshness: all tracks": "🌱  Frische: alle Titel",
    "🔎  Find similar tracks": "🔎  Ähnliche Titel finden",
    "🔎  Find similar (run Audio Analysis first)":
        "🔎  Ähnliche finden (erst Audio-Analyse ausführen)",
    "🔍  Compare": "🔍  Vergleichen",
    "🔍  Filter title / artist / comment tag…":
        "🔍  Titel / Interpret / Kommentar filtern…",
    "🔍  Find a title or genre in this list…\tCtrl+F":
        "🔍  Titel oder Genre in dieser Liste suchen…\tStrg+F",
    "🆕 Last 30 days": "🆕 Letzte 30 Tage",
    "🆕 Last 90 days": "🆕 Letzte 90 Tage",
    "🆕 Last 12 months": "🆕 Letzte 12 Monate",
    "🆕 Last 18 months": "🆕 Letzte 18 Monate",
    '🆕 Last 24 months': '🆕 Letzte 24 Monate',
    "🆕 Unplanned": "🆕 Ungeplant",
    "📅  Only not since 1 y": "📅  Nur seit 1 J. nicht gespielt",
    "📅 Not since 1 y": "📅 Seit 1 J. nicht",
    "📅  Day plan": "📅  Tagesplan",
    "📅 Plan tournament day": "📅 Turniertag planen",
    "📅 Tournament day": "📅 Turniertag",
    "📅 Tournament day closed.": "📅 Turniertag geschlossen.",
    "📜  Find planned before": "📜  Früher geplante finden",
    "📜  Find planned before (load library first)":
        "📜  Früher geplante finden (erst Bibliothek laden)",
    "📜  Re-learn playlist popularity…": "📜  Wiedergabelisten-Beliebtheit neu lernen…",
    "📚  Library": "📚  Bibliothek",
    "📚  Show never-played tracks": "📚  Nie gespielte Titel zeigen",
    "📋  Copy": "📋  Kopieren",
    "📋  Copy file path": "📋  Dateipfad kopieren",
    "📋  Copy file path (unavailable)": "📋  Dateipfad kopieren (nicht verfügbar)",
    "📋  Copy file path (not in your library)":
        "📋  Dateipfad kopieren (nicht in deiner Bibliothek)",
    "📋  Based on my playlist history (tracks I play together)":
        "📋  Nach meiner Wiedergabelisten-Historie (Titel, die ich zusammen spiele)",
    "📝  Copy details": "📝  Details kopieren",
    "📝  Planning": "📝  Planung",
    "📝  Wish list — the titles below, in that order":
        "📝  Wunschliste — die Titel unten, in dieser Reihenfolge",
    "📂  Open folder": "📂  Ordner öffnen",
    "📂  Show in Explorer": "📂  Im Explorer zeigen",
    "📂  Show in Explorer (unavailable)": "📂  Im Explorer zeigen (nicht verfügbar)",
    "📂  Import M3U…": "📂  M3U importieren…",
    "📂  Add a folder of playlists…": "📂  Ordner mit Wiedergabelisten hinzufügen…",
    "📂  Import — track paths": "📂  Import — Titelpfade",
    "📂  Drag files in": "📂  Dateien hineinziehen",
    "📂  Assign files…": "📂  Dateien zuordnen…",
    "📂  An .m3u playlist file": "📂  Eine .m3u-Wiedergabelisten-Datei",
    "📂  Drop saved .m3u playlists here, or click to browse":
        "📂  Gespeicherte .m3u-Wiedergabelisten hierher ziehen oder klicken",
    "📄  All pads on one page": "📄  Alle Pads auf einer Seite",
    "📊  Analyze loudness (R128)…": "📊  Lautheit analysieren (R128)…",
    "📊  Library gaps…": "📊  Lücken der Bibliothek…",
    "📊 Library gaps": "📊 Lücken der Bibliothek",
    "📤  Export wall…": "📤  Cartwall exportieren…",
    "📥  Import wall…": "📥  Cartwall importieren…",
    "📌  Save state": "📌  Zustand",
    "📌 Cartwall docked": "📌 Cartwall angedockt",
    "💾  Save M3U": "💾  M3U speichern",
    "💾  Save as M3U…": "💾  Speichern als M3U…",
    "💾  Save all": "💾  Speichern",
    "💾  Save all competition M3Us": "💾  Alle Turnier-M3Us speichern",
    "💾  Save all playlists as M3U": "💾  Alle Wiedergabelisten als M3U speichern",
    "🏆  Save all and add to Tournaments":
        "🏆  Alle speichern und in „Turniere“ eintragen",
    "🏆  Save and add to Tournaments…": "🏆  Speichern und in „Turniere“ eintragen…",
    "🏆 Saved and added %d playlist to Tournaments":
        "🏆 Gespeichert und %d Wiedergabeliste in „Turniere“ eingetragen",
    "🏆 Saved and added %d playlists to Tournaments":
        "🏆 Gespeichert und %d Wiedergabelisten in „Turniere“ eingetragen",
    "🏆 Saved — already in Tournaments": "🏆 Gespeichert — steht schon in „Turniere“",
    "🔁  Check duplicates": "🔁  Doppelte prüfen",
    "🔁  Endless repeat": "🔁  Endlos wiederholen",
    "🔁  Replace…": "🔁  Ersetzen…",
    "🔁  Reset all replacement marks": "🔁  Alle Ersetzungsmarken zurücksetzen",
    "🔇  Probe silences…": "🔇  Stille prüfen…",
    "🔇 No audio backend — the cartwall cannot play here.":
        "🔇 Kein Audio-Backend — die Cartwall kann hier nicht abspielen.",
    "🔈  Pull the main music down while this pad plays":
        "🔈  Hauptmusik absenken, solange dieses Pad läuft",
    "🔈  While a pad pulling the other pads down plays, they duck to:":
        "🔈  Während ein Pad spielt, das die anderen Pads absenkt, werden sie abgesenkt auf:",
    "How loud a title running on another pad stays while a pad set to\npull the other pads down plays, in percent of that pad's own\nvolume. It comes back to its volume when the pad is over.\nApart from the music duck above. 10 % is about −20 dB, 0 % is silence.":
        "Wie laut ein Titel auf einem anderen Pad bleibt, während ein Pad spielt,\ndas die anderen Pads absenkt, in Prozent der eigenen Lautstärke dieses\nTitels. Danach kommt er auf seine Lautstärke zurück.\nUnabhängig vom Musik-Duck oben. 10 % sind etwa −20 dB, 0 % ist Stille.",
    "🔈  Pull the other pads down while this pad plays":
        "🔈  Andere Pads absenken, solange dieses Pad läuft",
    "A title running on another pad goes down while this pad plays\nand comes back to its own volume afterwards.\nIndependent of the box above: tick one, the other or both.":
        "Ein Titel auf einem anderen Pad wird leiser, solange dieses Pad spielt,\nund kommt danach auf seine eigene Lautstärke zurück.\nUnabhängig vom Feld darüber: eins, das andere oder beide ankreuzen.",
    "🔁  At a pad's loop point:":
        "🔁  Am Loop-Punkt eines Pads:",
    "Crossover: the next round starts on a second voice shortly before the\nfile ends; the old round fades out while the new one fades in.\nFade out and restart: the pad fades itself out, then starts again\nfrom the top at full level.\nHard stop and restart: the pad jumps straight back to the start.\nHow long that takes is set below.":
        "Überblenden: Die nächste Runde startet kurz vor dem Dateiende auf einer\nzweiten Stimme; die alte Runde blendet aus, während die neue einblendet.\nAusblenden und neu starten: Das Pad blendet sich aus und startet dann\nvon vorn mit voller Lautstärke.\nHart stoppen und neu starten: Das Pad springt sofort an den Anfang zurück.\nDie Dauer steht darunter.",
    "🔁  …blend or dip over:":
        "🔁  …überblenden oder ausblenden über:",
    "How long the crossover, or the dip before the restart, lasts,\ncounted back from the end of the file (never more than a third\nof it). 0 restarts at once. A pad can override this in its own\nsettings.":
        "Wie lange die Überblendung bzw. das Ausblenden vor dem Neustart dauert,\nvom Dateiende zurückgerechnet (nie mehr als ein Drittel der Datei).\n0 startet sofort neu. Ein Pad kann das in seinen eigenen\nEinstellungen überschreiben.",
    "Own crossover":
        "Eigene Überblendung",
    "How long this pad takes to blend into its next round when it\nloops. Unticked it follows ⚙ Settings → 🎛 Cartwall.":
        "Wie lange dieses Pad braucht, um beim Loopen in die nächste Runde\nüberzublenden. Ohne Haken folgt es ⚙ Einstellungen → 🎛 Cartwall.",
    "Crossover":
        "Überblenden",
    "Fade out and restart":
        "Ausblenden und neu starten",
    "Hard stop and restart":
        "Hart stoppen und neu starten",
    "🔇  Skip the silence at the start and end of the file":
        "🔇  Stille am Anfang und Ende der Datei überspringen",
    "The pad starts where the music does and ends where it stops: a\njingle that opens with a moment of dead air sounds on the tap, not\na beat later, and the next pad in a queue follows without a gap.":
        "Das Pad startet dort, wo die Musik beginnt, und endet, wo sie aufhört: Ein\nJingle, der mit einem Moment Stille anfängt, erklingt beim Tippen, nicht\neinen Takt später, und das nächste Pad einer Warteschlange folgt ohne Lücke.",
    "S  Stop the other pads when this one starts":
        "S  Die anderen Pads stoppen, wenn dieses startet",
    "Every other running pad fades out as this one starts —\n"
    "for an anthem or a winners' fanfare that needs the room.":
        "Alle anderen laufenden Pads blenden aus, sobald dieses startet —\n"
        "für eine Hymne oder eine Siegerfanfare, die den Raum braucht.",
    "🎶  Background: dip under the music while a title plays":
        "🎶  Hintergrund: unter die Musik abtauchen, solange ein Titel läuft",
    "The other way round from 🔈: this pad goes silent while the\n"
    "main player plays and comes back up in the pauses.":
        "Andersherum als 🔈: Dieses Pad verstummt, solange der\n"
        "Hauptplayer spielt, und kommt in den Pausen wieder hoch.",
    "🔈 No announcement recordings found for this voice.":
        "🔈 Für diese Stimme wurden keine Ansage-Aufnahmen gefunden.",
    "🖥  Presenter": "🖥  Präsentation",
    "🖥  Presenter — DanceSport Player": "🖥  Präsentation — DanceSport Player",
    "🕒 Timetable — presenter screen": "🕒 Zeitplan — Präsentationsbildschirm",
    "✖  Remove": "✖  Entfernen",
    "🖨  Print": "🖨  Drucken",
    "🖨  Export PDF": "🖨  PDF exportieren",
    "🗑  Clear": "🗑  Leeren",
    "🗑  Remove": "🗑  Entfernen",
    "🗑  Remove this title (keep slot)":
        "🗑  Diesen Titel entfernen (Platz bleibt frei)",
    "🗑  Remove %d selected titles (keep slots)":
        "🗑  %d ausgewählte Titel entfernen (Plätze bleiben frei)",
    "🗑  Remove this title": "🗑  Diesen Titel entfernen",
    "🗑  Remove %d selected titles": "🗑  %d ausgewählte Titel entfernen",
    "🗑  Remove from tree": "🗑  Aus dem Baum entfernen",
    "🗑  Remove from wishlist": "🗑  Aus der Wunschliste entfernen",
    "🗑  Remove this backup\tCtrl+Del": "🗑  Diese Reserve entfernen\tStrg+Entf",
    "🗑  Remove this empty slot": "🗑  Diesen leeren Platz entfernen",
    "🗑  Remove this heat (all dances)\tCtrl+Del":
        "🗑  Diese Gruppe entfernen (alle Tänze)\tStrg+Entf",
    "🗑  Remove this round (all heats)":
        "🗑  Diese Runde entfernen (alle Gruppen)",
    "🗜  Compact": "🗜  Kompakt",
    "🚫  No groups": "🚫  Keine Gruppen",
    "🔢  Numbers": "🔢  Nummern",
    "Full headers": "Alle Überschriften",
    "Split 50:50": "50:50 teilen",
    "Click picks the header view, the mouse wheel steps through them.": "Klick wählt die Überschriften-Ansicht, das Mausrad schaltet sie durch.",
    "🧹  Clear": "🧹  Leeren",
    "🧹  Clear all playlists": "🧹  Alle Wiedergabelisten leeren",
    "🧹  Empty this playlist": "🧹  Diese Wiedergabeliste leeren",
    "🧹  Clean up database…": "🧹  Datenbank aufräumen…",
    "🧹  Export unused": "🧹  Unbenutzte exportieren",
    "🧹  Reference base": "🧹  Referenz-Basis",
    "🧹  Remove": "🧹  Entfernen",
    "🧹  Remove tracks already in a playlist":
        "🧹  Titel entfernen, die schon in einer Wiedergabeliste sind",
    "🧹 Tournament-day playlists cleared.": "🧹 Turniertag-Wiedergabelisten geleert.",
    "🧳  USB export": "🧳  USB-Export",
    "🧳 USB export": "🧳 USB-Export",
    "🧳 USB export aborted — incomplete bundle removed.":
        "🧳 USB-Export abgebrochen — unvollständiges Paket entfernt.",
    "🧭  Fix paths": "🧭  Pfade reparieren",
    "🧭  Fix (overwrite)": "🧭  Reparieren (überschreiben)",
    "🧭  Fix (swap in playlists)": "🧭  Reparieren (in Wiedergabelisten tauschen)",
    "🧱  Build ALL caches…": "🧱  ALLE Caches aufbauen…",
    "🤖  AI Playlist…": "🤖  KI-Wiedergabeliste…",
    "🤖  AI playlist": "🤖  KI-Wiedergabeliste",
    "🤖  Build": "🤖  Erzeugen",
    "🤖  Get Suggestions": "🤖  Vorschläge holen",
    "🤖  Conversation with the model": "🤖  Unterhaltung mit dem Modell",
    "🤸  Practice / party playlist": "🤸  Eintanzen- / Party-Wiedergabeliste",
    "🎉  Party set": "🎉  Party-Set",
    "🎉  Party playlist (alternating 3-dance rounds, all dances)":
        "🎉  Party-Wiedergabeliste (abwechselnde 3-Tanz-Runden, alle Tänze)",
    "🏆  Tournaments": "🏆  Turniere",
    "🏆  Tournament set": "🏆  Turnier-Set",
    "🏆 Tournament only": "🏆 Nur Turnier",
    "🏷  Re-read MP3 tags": "🏷  MP3-Tags neu einlesen",
    "↩  Reset time marker": "↩  Zeitmarke zurücksetzen",
    "🏷  Re-read MP3 tags (unavailable)":
        "🏷  MP3-Tags neu einlesen (nicht verfügbar)",
    "🐂  Analyze PD highlights…": "🐂  PD-Highlights analysieren…",
    "🎯  Mark highlight now":
        "🎯  Highlight markieren",
    "Clear highlights": "Highlights löschen",
    "Show the selected title in Explorer": "Den gewählten Titel im Explorer zeigen",
    "Edit the tags of the selected title(s)": "Die Tags der gewählten Titel bearbeiten",
    "Copy the file path of the selected title": "Den Dateipfad des gewählten Titels kopieren",
    "Remove %d songs?": "%d Titel entfernen?",
    "Remove this song?": "Diesen Titel entfernen?",
    "Remove with slot": "Mit Slot entfernen",
    "Keep slot": "Slot behalten",
    "Forget the highlights of this title?\n\n"
    "Manual marks are lost; 🐂 auto-detection runs again.":
        "Die Highlights dieses Titels vergessen?\n\n"
        "Manuelle Marken gehen verloren; 🐂 die Automatik läuft wieder.",
    "🎯 Highlights cleared — 🐂 auto-detection will run again.":
        "🎯 Highlights gelöscht — 🐂 die Automatik läuft wieder.",
    "🎯 Last mark deleted — 🐂 auto-detection takes over again.":
        "🎯 Letzte Marke gelöscht — 🐂 die Automatik übernimmt wieder.",
    "🎯 Play a Paso Doble first, then click when a highlight hits.":
        "🎯 Erst einen Paso Doble abspielen, dann beim Höhepunkt klicken.",
    "🎵  Check music": "🎵  Musik prüfen",
    "🎵  Check music speed": "🎵  Musiktempo prüfen",
    "🎵  Check music speed (unavailable)":
        "🎵  Musiktempo prüfen (nicht verfügbar)",
    "🎵  Music check": "🎵  Musikprüfung",
    "🎵 Checks": "🎵 Prüfungen",
    "🎵 Music speed": "🎵 Musiktempo",
    "🎵 Music check aborted.": "🎵 Musikprüfung abgebrochen.",
    "🎵  One flat list of": "🎵  Eine flache Liste mit",
    "🎵  Show its tracks": "🎵  Seine Titel zeigen",
    "🎵 0 titles": "🎵 0 Titel",
    "🎵 %d title": "🎵 %d Titel",
    "🎵 %d titles": "🎵 %d Titel",
    "  ·  ✦ %d new": "  ·  ✦ %d neu",
    "🎼  Build chroma cover / remix index…":
        "🎼  Chroma-Cover- / Remix-Index aufbauen…",
    "🎚️  Open playlists": "🎚️  Offene Wiedergabelisten",
    "🎚️  Timbre + Rhythm (librosa)": "🎚️  Timbre + Rhythmus (librosa)",
    "🎛 Playsets": "🎛 Spiel-Sets",
    "🎛 No free pad voice — every voice holds a looping pad.":
        "🎛 Keine freie Pad-Stimme — jede Stimme hält ein laufendes Pad.",
    "🎤 Vocal": "🎤 Gesang",
    "🎙️  Only instrumental tracks (no vocals)":
        "🎙️  Nur instrumentale Titel (ohne Gesang)",
    "🎧  Open in external player": "🎧  In externem Player öffnen",
    "🌐  Whole repository": "🌐  Gesamtes Repository",
    "🌐  Build librosa index (needs librosa)":
        "🌐  Librosa-Index aufbauen (benötigt librosa)",
    "🌐  Build / refresh librosa audio index (whole repo)…":
        "🌐  Librosa-Audio-Index aufbauen / auffrischen (ganzes Repo)…",
    "🔬  Timbre Gaussian / KL (Mandel-Ellis)":
        "🔬  Timbre Gauß / KL (Mandel-Ellis)",
    "⚠  That spot is no longer in an open deck.":
        "⚠  Diese Stelle liegt in keinem offenen Deck mehr.",
    "↺  Default blue": "↺  Standardblau",
    "↺  Default rules": "↺  Standardregeln",
    # ── The chrome that was still English ─────────────────────────────────────
    # The deck counter says "Liste": "Wiedergabeliste" is too wide for the toolbar.
    "1 playlist": "1 Liste",
    # The three counting buttons on the right of the toolbar. The deck
    # count asks for itself as a template (any number of decks fits);
    # the wishlist captions are a fixed tuple and are keyed whole.
    "%d playlist": "%d Liste",
    "%d playlists": "%d Listen",
    "No playlist": "Keine Liste",
    "No wishlist": "Keine Wunschliste",
    "1 wishlist": "1 Wunschliste",
    "2 wishlists": "2 Wunschlisten",
    "3 wishlists": "3 Wunschlisten",
    "4 wishlists": "4 Wunschlisten",
    "4 wishlists (2×2)": "4 Wunschlisten (2×2)",
    "Build a practice playlist into the focused deck:\n"
    "• Practice for a tournament class — the class's dances round-robin\n"
    "  (e.g. Latin S: SA, CC, RB, PD, JI …), TSO-conform, popular + fresh.\n"
    "• Party — alternating 3-dance rounds across all dances.\n"
    "Draw from your ⭐ Favorites (unused tracks), the open wishlists\n"
    "or a chosen .m3u file.":
        "Eine Übungs-Wiedergabeliste in das fokussierte Deck bauen:\n"
        "• Eintanzen für eine Startgruppe — die Tänze der Gruppe im\n"
        "  Rundlauf (z. B. Latein S: SA, CC, RB, PD, JI …), TSO-konform,\n"
        "  beliebt + frisch.\n"
        "• Party — abwechselnde 3-Tanz-Runden über alle Tänze.\n"
        "Quelle: deine ⭐ Favoriten (ungenutzte Titel), die offenen\n"
        "Wunschlisten oder eine gewählte .m3u-Datei.",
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
        "Jeden Titel in den Decks auf Turnierprobleme prüfen:\n"
        "• Tempo: Angabe im Dateinamen (T51 = Takte pro Minute, über die\n"
        "  Taktart des Tanzes) gegen das von librosa gemessene Tempo —\n"
        "  findet falsch beschriftete Dateien.\n"
        "• TSO-Bereich: liegt das Tempo im offiziellen Taktbereich des Tanzes.\n"
        "• Länge: warnt, wenn ein Titel kürzer als die Spielzeit von\n"
        "  1:30–1:45 oder länger als 4:00 ist.\n"
        "• Rundenaufbau: ungleiche Tanzanzahl in einer Runde und\n"
        "  Abweichungen bei der Gruppenzahl in Finale/Semifinale.\n"
        "Verdächtige Titel lassen sich aus dem Bericht anhören, entfernen\n"
        "oder ersetzen.\n"
        "Tempo- und Bereichsprüfung brauchen 🔬 Audio-Analyse für das\n"
        "gemessene Tempo.",
    "Collapse every round and dance header of every playlist —\n"
    "click again to open them all.":
        "Alle Runden- und Tanzüberschriften aller Wiedergabelisten zuklappen —\n"
        "nochmal klicken öffnet sie wieder.",
    "The playlist headers: full → 🗜 Compact (per-dance header rows\n"
    "hidden, each round lists its songs directly) → 🚫 No groups (round and\n"
    "─── section headers dropped too, so the list — a Practice / party\n"
    "list above all — is one flat run of songs) → 🔢 Numbers (no groups,\n"
    "plus an Nb. column up front counting the titles).":
        "Die Wiedergabelisten-Überschriften: voll → 🗜 Kompakt\n"
        "(Tanz-Überschriften ausgeblendet, jede Runde listet ihre Titel\n"
        "direkt) → 🚫 Ohne Gruppen (auch Runden- und ───-Überschriften\n"
        "fallen weg, die Liste — vor allem eine Eintanz- / Partyliste —\n"
        "ist ein durchgehender Lauf) → 🔢 Nummern (ohne Gruppen, dazu\n"
        "vorne eine Nr.-Spalte, die die Titel zählt).",
    "Pick the wishlist area: off, 1, 2, 3, 4 or 4 stacked 2×2.\n"
    "The mouse wheel steps through them, a right click steps back.\n"
    "Off hides it entirely, even with multiple decks.\n"
    "Double-click any deck/wishlist title to rename it.":
        "Den Wunschlisten-Bereich wählen: aus, 1, 2, 3, 4 oder 4 gestapelt 2×2.\n"
        "Das Mausrad schaltet sie durch, ein Rechtsklick einen Schritt zurück.\n"
        "Aus blendet ihn ganz aus, auch bei mehreren Decks.\n"
        "Doppelklick auf einen Deck-/Wunschlistentitel benennt ihn um.",
    "Export the playlist decks, the party list and the wishlists,\n"
    "each to its own .m3u named after it. Asks first which ones,\n"
    "and where: the playlist folder or a folder of your own.":
        "Die Wiedergabelisten-Decks, die Partyliste und die Wunschlisten\n"
        "jeweils als eigene .m3u mit ihrem Namen exportieren. Fragt vorher, welche\n"
        "und wohin: in den Wiedergabelisten-Ordner oder einen eigenen Ordner.",
    "💾 Save all playlists": "💾 Alle Wiedergabelisten speichern",
    "What should be saved?": "Was soll gespeichert werden?",
    "Where?": "Wohin?",
    "The playlist folder: %s": "In den Wiedergabelisten-Ordner: %s",
    "A folder of your own:": "In einen eigenen Ordner:",
    "📂  Choose…": "📂  Auswählen…",
    "💾  Save": "💾  Speichern",
    "Put the notes back into the main window.\n"
    "They return to the edge they were last docked at.":
        "Die Notizen zurück in das Hauptfenster holen.\n"
        "Sie kehren an den Rand zurück, an dem sie zuletzt angedockt waren.",
    "Import notes from a Markdown or text file, at the cursor.\n"
    "Dropping the file onto the sheet does the same.":
        "Notizen aus einer Markdown- oder Textdatei an der Schreibmarke einfügen.\n"
        "Oder die Datei einfach auf das Blatt ziehen.",
    "Export the notes as a Markdown file (Ctrl+S).": "Die Notizen als Markdown-Datei exportieren (Strg+S).",
    "Empty the whole sheet, no selection needed.\nCtrl+Z brings the notes back.":
        "Das ganze Blatt leeren, ohne etwas zu markieren.\nStrg+Z holt die Notizen zurück.",
    "Import notes": "Notizen importieren",
    "Export notes": "Notizen exportieren",
    "Notes (*.md *.markdown *.txt);;All files (*)": "Notizen (*.md *.markdown *.txt);;Alle Dateien (*)",
    "Could not read file:\n%s": "Datei konnte nicht gelesen werden:\n%s",
    "Export playlists as a self-contained venue bundle — asks first\n"
    "what to take: open decks, the 📅 tournament day, the party list,\n"
    "⭐ wishlists or saved .m3u files, in any combination.\n"
    "One sub-folder per playlist holding its tracks copied in numbered\n"
    "play order (0_0_1 - Title WW29.mp3) plus the playlist's .m3u — each\n"
    "folder plays in order even without the M3U, from any drive,\n"
    "laptop or UltraMixer at the venue (no path fixing needed there).\n"
    "Also offers the 📦 venue pack: this desk in one file for another PC.":
        "Wiedergabelisten als eigenständiges Turnierpaket exportieren — fragt\n"
        "zuerst, was mit soll: offene Decks, der 📅 Turniertag, die Partyliste,\n"
        "⭐ Wunschlisten oder gespeicherte .m3u-Dateien, in jeder Kombination.\n"
        "Ein Unterordner je Wiedergabeliste mit ihren Titeln, kopiert in\n"
        "nummerierter Spielreihenfolge (0_0_1 - Titel WW29.mp3), dazu die\n"
        ".m3u der Wiedergabeliste — jeder Ordner spielt auch ohne die M3U in der\n"
        "richtigen Reihenfolge, von jedem Laufwerk, Laptop oder UltraMixer\n"
        "vor Ort (dort ist keine Pfadkorrektur nötig).\n"
        "Bietet auch das 📦 Hallenpaket an: dieses Pult in einer Datei für einen anderen PC.",
    "Export the focused playlist as a printable PDF\n"
    "(rounds, heats, titles, lengths) into the playlist folder.":
        "Die fokussierte Wiedergabeliste als druckbares PDF\n"
        "(Runden, Gruppen, Titel, Längen) in den Wiedergabelisten-Ordner exportieren.",
    "Fold every visible playlist deck and wishlist to its header tab —\n"
    "click again to open them all.\n"
    "Click a single tab (or its arrow) to open just that one.":
        "Alle sichtbaren Wiedergabelisten-Decks und Wunschlisten auf ihren\n"
        "Kopfreiter einklappen — nochmal klicken öffnet sie wieder.\n"
        "Ein Klick auf einen einzelnen Reiter (oder seinen Pfeil) öffnet\n"
        "nur diesen.",
    "Plan a whole tournament day: define the day's competitions\n"
    "(style, age, class, round pattern) and generate them all at once\n"
    "into the 📅 Tournament-day tab — eight dedicated day decks in two\n"
    "sub-tabs, separate from the normal playlists; more than 8\n"
    "competitions stack several per deck. All share one no-repeat\n"
    "pool, so a song never appears in two of the day's competitions\n"
    "(Paso excepted). Exports write one M3U per competition.":
        "Einen ganzen Turniertag planen: die Turniere des Tages festlegen\n"
        "(Sektion, Altersgruppe, Startklasse, Rundenschema) und alle auf\n"
        "einmal in den Reiter 📅 Turniertag erzeugen — acht eigene\n"
        "Tagesdecks in zwei Unterreitern, getrennt von den normalen\n"
        "Wiedergabelisten; bei mehr als 8 Turnieren liegen mehrere je Deck.\n"
        "Alle teilen sich einen Pool ohne Wiederholung, damit ein Titel\n"
        "nie in zwei Turnieren des Tages auftaucht (Paso ausgenommen).\n"
        "Der Export schreibt eine M3U je Turnier.",
    "Relocate broken track references in the visible deck(s) to matching\n"
    "real files in the library — fixes moved folders / changed drive\n"
    "letters after an import. Anything still unresolved is reported.":
        "Kaputte Titelverweise in den sichtbaren Decks auf passende echte\n"
        "Dateien in der Bibliothek umbiegen — behebt verschobene Ordner /\n"
        "geänderte Laufwerksbuchstaben nach einem Import. Was danach noch\n"
        "offen ist, wird gemeldet.",
    "Save the whole working session right now — every deck, wishlist and the\n"
    "window layout — so it comes back exactly on the next launch.  "
    "(Ctrl+Shift+S)\n"
    "(This also happens automatically on every edit and on close.)":
        "Die ganze Arbeitssitzung jetzt sichern — jedes Deck, jede\n"
        "Wunschliste und die Fensteraufteilung — damit sie beim nächsten\n"
        "Start genau so wiederkommt.  (Strg+Umschalt+S)\n"
        "(Das passiert ohnehin bei jeder Änderung und beim Schließen.)",
    "Scan the visible playlist deck(s) for songs that appear more than once,\n"
    "then resolve each: keep the ones you want and replace the rest with a\n"
    "similar track (chosen from the Similar-Tracks picker).":
        "Die sichtbaren Wiedergabelisten-Decks nach mehrfach vorkommenden Titeln\n"
        "durchsuchen und jeden Fall auflösen: die gewünschten behalten und\n"
        "den Rest durch einen ähnlichen Titel ersetzen (aus der Auswahl\n"
        "ähnlicher Titel).",
    "Show / hide the library browser under the wishlists:\n"
    "filter the whole competition library and drag tracks\n"
    "straight into a deck or wishlist.":
        "Den Bibliotheksbrowser unter den Wunschlisten ein- / ausblenden:\n"
        "die ganze Turnierbibliothek filtern und Titel direkt in ein Deck\n"
        "oder eine Wunschliste ziehen.",
    "Show / hide the 🎛 sample-pad wall:\n"
    "drop Tusch, applause or a background bed onto a pad and tap it —\n"
    "it plays on top of the running music instead of replacing it.\n"
    "Drag its title bar to dock it left / right / below, or float it.":
        "Die 🎛 Sample-Pad-Wand ein- / ausblenden:\n"
        "Tusch, Applaus oder einen Klangteppich auf ein Pad ziehen und\n"
        "antippen — es läuft über der laufenden Musik, statt sie zu\n"
        "ersetzen.\n"
        "Die Titelleiste ziehen, um sie links / rechts / unten anzudocken\n"
        "oder frei schweben zu lassen.",
    "Space: play / stop the selected song\n"
    "Ctrl + ← / → : seek 30 s back / forward\n"
    "Click a round / dance header to collapse or expand it":
        "Leertaste: den gewählten Titel abspielen / stoppen\n"
        "Strg + ← / → : 30 s zurück / vor springen\n"
        "Klick auf eine Runden- / Tanzüberschrift klappt sie zu oder auf",
    "💥  The app did not shut down cleanly last time.\n"
    "\n"
    "The crash log of that session is under 'Show Details…' (it is overwritten "
    "on every start).":
        "💥  Die App wurde beim letzten Mal nicht sauber beendet.\n"
        "\n"
        "Das Absturzprotokoll dieser Sitzung steht unter „Details anzeigen…“ (es "
        "wird bei jedem Start überschrieben).",
    "AI Error": "KI-Fehler",
    "CLAUDE_CONFIG_DIR — which claude login the CLI uses.\n"
    "Empty leaves it to the CLI (~/.claude).":
        "CLAUDE_CONFIG_DIR — welche claude-Anmeldung die CLI benutzt.\n"
        "Leer überlässt das der CLI (~/.claude).",
    "Free text. The tempo table, the track catalog and the answer\n"
    "format are added automatically — describe only what makes a\n"
    "playlist good in your eyes.":
        "Freier Text. Die Tempotabelle, der Titelkatalog und das\n"
        "Antwortformat kommen automatisch dazu — beschreibe nur, was für\n"
        "dich eine gute Wiedergabeliste ausmacht.",
    "How much text this run moves.\n"
    "\n"
    "Sent is everything the model was given (the rules, the library summary, "
    "the catalog rows), back is what it answered. The biggest turn is the one "
    "that has to fit the model's context window: one prompt plus its reply.\n"
    "\n"
    "Token counts are estimated at ~4 characters each — no backend here "
    "reports its real usage.":
        "Wie viel Text dieser Lauf bewegt.\n"
        "\n"
        "Gesendet ist alles, was das Modell bekommen hat (die Regeln, die "
        "Zusammenfassung der Bibliothek, die Katalogzeilen), zurück ist seine "
        "Antwort. Der größte Zug ist der, der in das Kontextfenster des Modells "
        "passen muss: eine Anfrage samt Antwort.\n"
        "\n"
        "Die Token werden mit ~4 Zeichen je Token geschätzt — kein Backend hier "
        "meldet seinen echten Verbrauch.",
    "Name the tracks yourself. The model does the looking up: it finds\n"
    "the library title behind every shortened or mistyped wish.":
        "Die Titel selbst benennen. Das Nachschlagen übernimmt das Modell:\n"
        "es findet zu jedem abgekürzten oder vertippten Wunsch den Titel\n"
        "aus der Bibliothek.",
    "Style, age, start class, dances and the round pattern come from\n"
    "the panel on the left. The model only picks and orders the music.":
        "Sektion, Altersgruppe, Startklasse, Tänze und Rundenschema kommen\n"
        "aus dem Bereich links. Das Modell wählt und ordnet nur die Musik.",
    "Write the wishes however you like — one per line, a sentence, or a whole "
    "sheet pasted in with a column per dance:\n"
    "\n"
    "lw            t               ww        qs\n"
    "White wings   a new life      Willow    quit playing games !!\n"
    "melancolia !  Dance of love   Kiss me   youre so fine\n"
    "\n"
    "Short names and typos are fine. A two-letter code beside a title names "
    "its dance, ! or !! marks the ones you really want, and anything else you "
    "write here is read as an instruction.":
        "Schreib die Wünsche, wie du magst — einen je Zeile, als Satz oder als "
        "ganze Tabelle, hineinkopiert mit einer Spalte je Tanz:\n"
        "\n"
        "lw            t               ww        qs\n"
        "White wings   a new life      Willow    quit playing games !!\n"
        "melancolia !  Dance of love   Kiss me   youre so fine\n"
        "\n"
        "Kurze Namen und Tippfehler sind kein Problem. Ein Zwei-Buchstaben-Kürzel "
        "neben einem Titel nennt seinen Tanz, ! oder !! markiert die, die du "
        "wirklich willst, und alles andere, was du hier schreibst, wird als "
        "Anweisung gelesen.",
    "e.g. 'club evening, keep it modern', 'no covers in the final',\n"
    "'the wishes are for a show — put the two marked ones last'":
        "z. B. „Vereinsabend, eher modern“, „keine Coverversionen im Finale“,\n"
        "„die Wünsche sind für eine Show — die zwei markierten zum Schluss“",
    "🏆  Competition playlist — rounds and heats from the left panel":
        "🏆  Turnier-Wiedergabeliste — Runden und Gruppen aus dem Bereich links",
    "Drag .m3u playlists or audio files here; drag a title out (e.g. to the "
    "reference field) to remove it":
        "Ziehe .m3u-Wiedergabelisten oder Audiodateien hierher; einen Titel herausziehen "
        "(z. B. in das Referenzfeld) entfernt ihn",
    "Open file": "Datei öffnen",
    "Open folder": "Ordner öffnen",
    "Show in Explorer": "Im Explorer anzeigen",
    "📂  Drop .m3u playlists (or audio files) here, or click to browse":
        "📂  .m3u-Wiedergabelisten (oder Audiodateien) hierher ziehen oder klicken zum "
        "Auswählen",
    "Could not parse any competition lines from the pasted text.\n"
    "Each line needs a class label, a style (STD/LAT) and the\n"
    "heat counts, e.g.  'U21 STD (50) 4 - 4 - 3 - 2 - 1'.":
        "Aus dem eingefügten Text ließ sich keine Turnierzeile lesen.\n"
        "Jede Zeile braucht eine Startklasse, eine Sektion (STD/LAT) und\n"
        "die Gruppenzahlen, z. B.  „U21 STD (50) 4 - 4 - 3 - 2 - 1“.",
    "Let a model build the playlist instead of the scoring algorithm.\n"
    "You give it the rules (a default set is filled in), it picks and\n"
    "orders the music — either into the rounds/heats configured above\n"
    "or as one flat list.\n"
    "Runs on your Claude subscription via the claude CLI, with\n"
    "OpenRouter as fallback.":
        "Die Wiedergabeliste von einem Modell bauen lassen statt vom\n"
        "Bewertungsalgorithmus. Du gibst die Regeln vor (ein Standardsatz\n"
        "ist vorausgefüllt), es wählt und ordnet die Musik — entweder in\n"
        "die oben eingestellten Runden/Gruppen oder als eine flache\n"
        "Liste.\n"
        "Läuft über dein Claude-Abo mittels der claude-CLI, mit\n"
        "OpenRouter als Rückfallweg.",
    # The AI dialog's login hint reaches its label through a variable.
    "Runs through the claude CLI on your Claude subscription — no API key. "
    "Falls back to OpenRouter if that fails.":
        "Läuft über die claude-CLI mit deinem Claude-Abo — ohne API-Schlüssel. "
        "Klappt das nicht, springt OpenRouter ein.",
    "⚠ claude CLI not found — OpenRouter will be used. Set the "
    "CLAUDE_BIN environment variable to use your subscription.":
        "⚠ claude-CLI nicht gefunden — OpenRouter wird benutzt. Setze die "
        "Umgebungsvariable CLAUDE_BIN, um dein Abo zu nutzen.",
    "Load an existing .m3u into the focused deck or wishlist.\n"
    "Decks detect rounds, dances and heats automatically — a final\n"
    "with extra backup variants (e.g. two Sambas) is handled too.\n"
    "A focused wishlist appends the tracks flat.":
        "Eine vorhandene .m3u in das fokussierte Deck oder die fokussierte\n"
        "Wunschliste laden. Decks erkennen Runden, Tänze und Gruppen\n"
        "automatisch — auch ein Finale mit zusätzlichen Ersatzvarianten\n"
        "(z. B. zwei Sambas). Eine fokussierte Wunschliste hängt die Titel\n"
        "flach an.",
    "No competitions parsed": "Keine Turniere erkannt",
    "On: changing a round's strategy re-rolls that whole round.\n"
    "Off: keep the current grid and change only the songs you want\n"
    "via the ↺ buttons (they use the newly selected strategy).":
        "An: die Strategie einer Runde zu ändern würfelt die ganze Runde\n"
        "neu.\n"
        "Aus: das bestehende Raster bleibt, und nur die gewünschten Titel\n"
        "werden über die ↺-Knöpfe getauscht (sie benutzen die neu\n"
        "gewählte Strategie).",
    "Open the last conversation with the model again.\n"
    "It is kept until the next AI run starts.":
        "Das letzte Gespräch mit dem Modell wieder öffnen.\n"
        "Es bleibt erhalten, bis der nächste KI-Lauf startet.",
    "When enabled, songs within a round are scored for\n"
    "timbral similarity to the round's first song.\n"
    "Disable for more varied song choices.":
        "Wenn aktiv, werden die Titel einer Runde nach ihrer Timbre-Ähnlichkeit\n"
        "zum ersten Titel der Runde bewertet.\n"
        "Ausschalten für abwechslungsreichere Titelauswahl.",
    "Which titles ⚡ Generate may pick from.\n"
    "Favorites library — everything scanned from your library folder.\n"
    "Open wishlists — only what you parked in the ⭐ wishlists.\n"
    "An .m3u file — only the tracks in that one playlist.\n"
    "With the last two, a dance the pool cannot cover stays blank.":
        "Aus welchen Titeln ⚡ Erzeugen wählen darf.\n"
        "Favoriten-Bibliothek — alles, was aus deinem Bibliotheksordner\n"
        "eingelesen wurde.\n"
        "Offene Wunschlisten — nur das, was in den ⭐ Wunschlisten liegt.\n"
        "Eine .m3u-Datei — nur die Titel dieser einen Wiedergabeliste.\n"
        "Bei den letzten beiden bleibt ein Tanz leer, den der Pool nicht\n"
        "abdecken kann.",
    "“Proven” = songs you played in THIS competition's past lists · “New” = "
    "never played.  🎯 keeps a round to this competition; untick it to draw "
    "that round from ALL your playlists.":
        "„Bewährt“ = Titel, die du in früheren Listen DIESES Turniers gespielt "
        "hast · „Neu“ = nie gespielt.  🎯 hält eine Runde bei diesem Turnier; "
        "abwählen zieht diese Runde aus ALLEN deinen Wiedergabelisten.",
    "🎯 ticked: draw this round's songs from THIS competition's past lists "
    "only.\n"
    "Unticked: draw from ALL your playlists.":
        "🎯 gesetzt: die Titel dieser Runde nur aus den früheren Listen DIESES "
        "Turniers ziehen.\n"
        "Nicht gesetzt: aus ALLEN deinen Wiedergabelisten ziehen.",
    "<b>App mode</b> — which side of the app is shown:":
        "<b>App-Modus</b> — welche Seite der App gezeigt wird:",
    "<b>Favorites library</b> — scanned on start (your tanzcds folder):":
        "<b>Favoriten-Bibliothek</b> — wird beim Start eingelesen (dein "
        "tanzcds-Ordner):",
    "<b>Reference path</b> — base folder the playlist files live in on THIS PC; "
    "🧭 Fix paths re-roots broken references here (e.g. C:\\Users\\…\\my "
    "music\\tanzcds):":
        "<b>Referenzpfad</b> — Basisordner, in dem die Wiedergabelisten-Dateien auf DIESEM "
        "PC liegen; 🧭 Pfade korrigieren hängt kaputte Verweise hier wieder ein (z. "
        "B. C:\\Users\\…\\my music\\tanzcds):",
    "<b>Save-as folder</b> — where 'Save as M3U…' starts (e.g. "
    "D:\\Playlists):":
        "<b>Speichern-unter-Ordner</b> — wo „Als M3U speichern…“ beginnt (z. B. "
        "D:\\Wiedergabelisten):",
    "<b>Playlist file format</b> — what 'Save as M3U' and the exports write:":
        "<b>Wiedergabelisten-Dateiformat</b> — was „Als M3U speichern“ und die Exporte schreiben:",
    "UTF-8 (.m3u) — default":
        "UTF-8 (.m3u) — Standard",
    "UTF-8 with BOM (.m3u) — for Windows tools that guess ANSI":
        "UTF-8 mit BOM (.m3u) — für Windows-Programme, die sonst ANSI raten",
    "UTF-8 (.m3u8) — the encoding named in the extension":
        "UTF-8 (.m3u8) — die Kodierung steht in der Endung",
    "UTF-8 keeps every umlaut and is what current players read.\n"
    "Pick the BOM variant only if an older Windows tool shows 'Ã¼' instead\n"
    "of 'ü'; .m3u8 is the same UTF-8 under the extension some players expect.":
        "UTF-8 behält jeden Umlaut und wird von aktuellen Playern gelesen.\n"
        "Die BOM-Variante nur wählen, wenn ein älteres Windows-Programm „Ã¼“ statt\n"
        "„ü“ zeigt; .m3u8 ist dasselbe UTF-8 unter der Endung, die manche Player erwarten.",
    "<b>Search folders</b> — where else to look for a track when a playlist "
    "was written on another PC, one folder per line (e.g. F:\\my music and "
    "C:\\Users\\…\\Documents\\datein\\my music):":
        "<b>Suchordner</b> — wo sonst nach einem Titel gesucht wird, wenn eine "
        "Wiedergabeliste auf einem anderen PC geschrieben wurde, ein Ordner je Zeile (z. "
        "B. F:\\my music und C:\\Users\\…\\Documents\\datein\\my music):",
    "<b>Tournament playlists</b> — learned for popularity: .m3u files and/or "
    "tournament folders with copied music (e.g. H:\\DM Latein 2026):":
        "<b>Turnier-Wiedergabelisten</b> — für die Beliebtheit gelernt: .m3u-Dateien "
        "und/oder Turnierordner mit kopierter Musik (z. B. H:\\DM Latein 2026):",
    "<b>What do you want to use this app for?</b>":
        "<b>Wofür willst du diese App benutzen?</b>",
    "<b>Whole music repository</b> — used by global search (e.g. F:\\my music):":
        "<b>Gesamter Musikbestand</b> — von der globalen Suche benutzt (z. B. "
        "F:\\my music):",
    "<b>▶ Player position</b> — where the master player stands in ▶ Playing "
    "mode:":
        "<b>▶ Player-Position</b> — wo der Hauptplayer im Modus ▶ Abspielen steht:",
    "<b>🌐 Language</b> — menus, buttons and dialogs:":
        "<b>🌐 Sprache</b> — Menüs, Knöpfe und Dialoge:",
    # The 🌐 combo under that heading. Each row NAMES its language in that
    # language and keeps that name — a picker one cannot read is no picker —
    # so only the explanation after the dash is translated. There is
    # deliberately no entry for "🇩🇪  Deutsch — Menüs, Knöpfe und Dialoge auf
    # Deutsch": it is already German, and an entry mapping it to itself is
    # the one thing test_no_entry_translates_to_itself forbids. It therefore
    # also stays German on an English desk, which is the same rule seen from
    # the other side.
    "🇬🇧  English — the language the app is written in (default)":
        "🇬🇧  English — die Sprache, in der die App geschrieben ist (Standard)",
    "Every label exactly as the app ships it.":
        "Jede Beschriftung genau so, wie die App sie ausliefert.",
    "Menus, buttons and dialogs are translated. Track names, dance names and "
    "anything read from your files stay as they are.":
        "Menüs, Knöpfe und Dialoge werden übersetzt. Titelnamen, Tanznamen und "
        "alles, was aus deinen Dateien gelesen wird, bleiben wie sie sind.",
    "<b>🖥 Presenter screen</b> — the colours it wears:":
        "<b>🖥 Präsentation</b> — die Farben, die sie trägt:",
    "🖼 From a picture": "🖼 Aus einem Bild",
    "🖼 Choose picture…": "🖼 Bild wählen…",
    "A picture behind the presenter screen: a flyer, a screenshot or a\n"
    "photo (JPEG, PNG, JFIF). It fills the screen under a veil, and the\n"
    "text takes colours that read on it. A copy is kept with the app.":
        "Ein Bild hinter der Präsentation: ein Flyer, ein Screenshot oder ein\n"
        "Foto (JPEG, PNG, JFIF). Es füllt den Bildschirm unter einem Schleier, und\n"
        "die Schrift nimmt Farben an, die darauf gut zu lesen sind. Die App behält eine Kopie.",
    "No picture chosen": "Kein Bild gewählt",
    "Picture for the presenter screen": "Bild für die Präsentation",
    "🤖 Colours and font by AI":
        "🤖 Farben und Schrift von der KI",
    "Shows the picture to the AI of ⚙ Settings → 🤖 AI (the chosen CLI\nand the host, in the order set there) and takes its colours and font\nfor the presenter screen. The model must be able to see pictures.\nThe veil stays, so the text reads.":
        "Zeigt das Bild der KI aus ⚙ Einstellungen → 🤖 KI (dem gewählten CLI\nund dem Anbieter, in der dort eingestellten Reihenfolge) und übernimmt\nFarben und Schrift für die Präsentation. Das Modell muss Bilder erkennen\nkönnen. Der Schleier bleibt, so ist der Text gut lesbar.",
    "🤖 Asking…":
        "🤖 Frage läuft…",
    "Colours and font by AI":
        "Farben und Schrift von der KI",
    "The picture could not be copied:\n%s":
        "Das Bild ließ sich nicht kopieren:\n%s",
    "The picture cannot be read.":
        "Das Bild lässt sich nicht lesen.",
    "The AI sent no colours:":
        "Die KI hat keine Farben geschickt:",
    "The AI did not answer:":
        "Die KI hat nicht geantwortet:",
    "🤖 Landscape without text by AI":
        "🤖 Landschaft ohne Text von der KI",
    "Makes the picture a wide background for the beamer, without its\ntext (date, prices), in the order of ⚙ Settings → 🤖 AI: the chosen\nCLI edits a copy with a script, an image model on OpenRouter paints\nit anew for a few cents. The result becomes the picture; every try\nturns out differently.":
        "Macht aus dem Bild einen breiten Hintergrund für den Beamer, ohne\nseinen Text (Datum, Preise), in der Reihenfolge aus ⚙ Einstellungen → 🤖 KI:\ndas gewählte CLI bearbeitet eine Kopie mit einem Skript, ein Bildmodell bei\nOpenRouter malt es für ein paar Cent neu. Das Ergebnis wird das Bild;\njeder Versuch fällt anders aus.",
    "🤖 Painting…":
        "🤖 Wird gemalt…",
    "Landscape without text by AI":
        "Landschaft ohne Text von der KI",
    "＋  Save as new theme…":
        "＋  Als neues Design speichern…",
    "Keeps the theme picked above under a name of your own: with a\npicture, the picture and its colours and font too. Its colours\ncan be changed by hand before saving.":
        "Behält das oben gewählte Design unter einem eigenen Namen: mit einem\nBild auch das Bild mit seinen Farben und seiner Schrift. Die Farben\nlassen sich vor dem Speichern von Hand ändern.",
    "✎  Edit colours…":
        "✎  Farben bearbeiten…",
    "Change the colours and the font of a theme of your own by hand.":
        "Farben und Schrift eines eigenen Designs von Hand ändern.",
    "Only a theme of your own can be edited. Pick one in the list,\nor first keep this one with ＋ Save as new theme…":
        "Nur ein eigenes Design lässt sich bearbeiten. Wähle eines in der Liste\noder behalte dieses zuerst mit ＋ Als neues Design speichern…",
    "Delete presenter theme":
        "Präsentationsdesign löschen",
    "Delete the presenter theme “%s”? This cannot be undone.":
        "Das Präsentationsdesign „%s“ löschen? Das lässt sich nicht rückgängig machen.",
    "Presenter theme not saved":
        "Präsentationsdesign nicht gespeichert",
    "The presenter themes file could not be written. The log names the reason.":
        "Die Datei mit den Präsentationsdesigns ließ sich nicht schreiben. Das Protokoll nennt den Grund.",
    "🖥  Presenter theme":
        "🖥  Präsentationsdesign",
    "Ground":
        "Hintergrund",
    "Dance now":
        "Tanz jetzt",
    "Titles":
        "Titel",
    "Time left":
        "Restzeit",
    "Last seconds":
        "Letzte Sekunden",
    "Bar track":
        "Balken, noch offen",
    "Bar fill":
        "Balken, gespielt",
    "The dance":
        "Der Tanz",
    "Font of the dance:":
        "Schrift des Tanzes:",
    "✓ Every line reads clearly against its ground.":
        "✓ Jede Zeile ist auf ihrem Hintergrund gut lesbar.",
    "Saved themes are kept on this computer. An open presenter screen takes the change when ⚙ Settings is saved.":
        "Gespeicherte Designs bleiben auf diesem Computer. Eine offene Präsentation übernimmt die Änderung, wenn die ⚙ Einstellungen gespeichert werden.",
    "The whole screen.":
        "Der ganze Bildschirm.",
    "The running dance, and the queue rows behind the next.":
        "Der laufende Tanz und die Zeilen der Warteschlange hinter dem nächsten.",
    "Song titles, headers and the elapsed time.":
        "Songtitel, Überschriften und die gelaufene Zeit.",
    "The dance that comes next: the accent.":
        "Der Tanz, der als Nächstes kommt: die Akzentfarbe.",
    "The remaining time.":
        "Die verbleibende Zeit.",
    "The time left blinks in this over the last seconds.":
        "In dieser Farbe blinkt die Restzeit in den letzten Sekunden.",
    "The title the evening has already spent.":
        "Der Titel, den der Abend schon hinter sich hat.",
    "The lines between the queue rows, and the foot hint.":
        "Die Linien zwischen den Zeilen der Warteschlange und der Hinweis unten.",
    "The part of the progress bar still to come.":
        "Der Teil des Fortschrittsbalkens, der noch kommt.",
    "The part of the progress bar already played.":
        "Der Teil des Fortschrittsbalkens, der schon gespielt ist.",
    "How the presenter screen looks in this theme.":
        "So sieht der Präsentationsbildschirm in diesem Design aus.",
    'Command:':
        'Befehl:',
    'Run with:':
        'Starten mit:',
    'e.g. ollama run llama3':
        'z. B. ollama run llama3',
    "Claude login":
        'Claude-Anmeldung',
    "Fills in the line for another Claude Code login on this PC (a\n~/.claude-… folder): claude then answers with that login's account.":
        'Trägt die Zeile für eine andere Claude-Code-Anmeldung auf diesem PC ein (einen\nOrdner ~/.claude-…): claude antwortet dann mit dem Konto dieser Anmeldung.',
    'own command':
        'eigener Befehl',
    'Program directly':
        'Programm direkt',
    'A program of your own that answers: the question goes in on its\ninput (stdin), the answer is what it prints. It runs with your\nrights. Kept on this PC only, never in a venue pack.':
        'Ein eigenes Programm, das antwortet: Die Frage geht über seine\nEingabe (stdin) hinein, die Antwort ist, was es ausgibt. Es läuft mit\ndeinen Rechten. Nur auf diesem PC gespeichert, nie im Venue-Paket.',
    "How the line is started: as a program, or read by a shell. A\nPowerShell script that reads $input gets umlauts in the console's\ncode page; a program it starts gets them unchanged.":
        'Wie die Zeile gestartet wird: als Programm oder über eine Shell. Ein\nPowerShell-Skript, das $input liest, bekommt Umlaute in der Codepage\nder Konsole; ein Programm, das es startet, bekommt sie unverändert.',
    "Add a presenter theme someone exported.":
        "Ein Präsentationsdesign hinzufügen, das jemand exportiert hat.",
    "Save the selected theme of your own as a file, its picture\ninside, to give it to another PC or person.":
        "Das gewählte eigene Design als Datei speichern, mit dem Bild\ndarin, um es an einen anderen PC oder Menschen weiterzugeben.",
    "Import a presenter theme":
        "Ein Präsentationsdesign importieren",
    "Presenter themes (*.json)":
        "Präsentationsdesigns (*.json)",
    "Presenter theme not imported":
        "Präsentationsdesign nicht importiert",
    "This file holds no presenter theme the app can use:\n%s":
        "Diese Datei enthält kein Präsentationsdesign, das die App nutzen kann:\n%s",
    "Export the presenter theme":
        "Das Präsentationsdesign exportieren",
    "Presenter theme not exported":
        "Präsentationsdesign nicht exportiert",
    "<b>🎚 Accent colour</b> — the blue the buttons, sliders and the ▶ player "
    "panel are built around:":
        "<b>🎚 Akzentfarbe</b> — das Blau, um das herum Knöpfe, Regler und der ▶ "
        "Player-Bereich gebaut sind:",
    "<b>🎚 TSO pitch target</b> — which takt the 🎚 button pitches a heat to. "
    "<i>Middle of the round</i> puts the round on one takt: the takt most of "
    "its titles are on where a step of one gets the rest there cheaply "
    "(T30+T31+T31 Cha-Chas → 31), the middle of its takte where it does not "
    "(T24+T25+T25 Rumbas → 24.5, T50+T52+T52 Quicksteps → 51). Nothing moves "
    "more than a takt. A fixed takt puts every title of that dance on the same "
    "tempo instead — worth setting on the slow dances, where one takt out of "
    "24 is twice the pitch shift one takt out of 50 is.":
        "<b>🎚 TSO-Zieltakt</b> — auf welchen Takt der 🎚 Knopf eine Gruppe "
        "zieht. <i>Mittelwert der Runde</i> bringt die Runde auf einen Takt: auf den "
        "Takt, auf dem die meisten ihrer Titel liegen, wenn ein Schritt von einem "
        "Takt den Rest günstig dorthin bringt (T30+T31+T31 Cha-Chas → 31), sonst "
        "auf die Mitte ihrer Takte (T24+T25+T25 Rumben → 24,5, T50+T52+T52 "
        "Quicksteps → 51). Nichts wird um mehr als einen Takt verschoben. Ein "
        "fester Takt bringt stattdessen jeden Titel dieses Tanzes auf dasselbe "
        "Tempo — lohnt sich bei den langsamen Tänzen, wo ein Takt von 24 doppelt "
        "so viel Tonhöhenänderung ist wie ein Takt von 50.",
    "<b>🎛 Playsets</b> — the set buttons on the ▶ Playing panel put the "
    "controls on these values in one press:":
        "<b>🎛 Abspiel-Sets</b> — die Set-Knöpfe im Bereich ▶ Abspielen stellen "
        "die Bedienelemente mit einem Druck auf diese Werte:",
    "<b>🎨 Theme</b> — the classic light or dark, or one of the looks:":
        "<b>🎨 Erscheinungsbild</b> — das klassische Hell oder Dunkel oder "
        "einer der Looks:",
    "<b>🎵 Check music</b> — thresholds used by the tournament checks (open "
    "decks and dragged-in files):":
        "<b>🎵 Musik prüfen</b> — Schwellenwerte der Turnierprüfungen (offene Decks "
        "und hineingezogene Dateien):",
    "<b>🔊 Audio backend</b> — the engine every title is played through:":
        "<b>🔊 Audio-Backend</b> — die Maschine, über die jeder Titel abgespielt "
        "wird:",
    "Build everything on this tab in one go for a chosen library, in turn:\n"
    "🎚 librosa → 📊 loudness → 🔇 silences → 🐂 PD highlights → 🧠 MERT →\n"
    "🎼 Chroma. Reuses anything already cached and can be cancelled\n"
    "between/within steps. Read-only; your audio files are never modified.\n"
    "Skips models that aren't installed — and 🎙 Demucs vocals, which are far\n"
    "slower than the rest and stay a deliberate choice.":
        "Alles auf diesem Reiter in einem Durchlauf für eine gewählte\n"
        "Bibliothek bauen, der Reihe nach:\n"
        "🎚 librosa → 📊 Lautheit → 🔇 Stille → 🐂 PD-Höhepunkte → 🧠 MERT →\n"
        "🎼 Chroma. Nutzt bereits Zwischengespeichertes weiter und lässt sich\n"
        "zwischen und innerhalb der Schritte abbrechen. Nur lesend; deine\n"
        "Audiodateien werden nie verändert.\n"
        "Überspringt nicht installierte Modelle — und 🎙 Demucs-Gesang, der\n"
        "weit langsamer ist als der Rest und bewusst eine eigene\n"
        "Entscheidung bleibt.",
    "Chroma vectors match melody/harmony instead of sound, so the\n"
    "Similar-Tracks window can find remixes & covers of the same tune.\n"
    "librosa-only; reuses anything already cached.":
        "Chroma-Vektoren vergleichen Melodie/Harmonie statt Klang, damit\n"
        "das Fenster für ähnliche Titel Remixe und Coverversionen desselben\n"
        "Stücks findet.\n"
        "Nur mit librosa; nutzt bereits Zwischengespeichertes weiter.",
    "Close this and filter the library pane to the selected\n"
    "row's dance + class, showing only tracks you have never played.":
        "Dieses Fenster schließen und den Bibliotheksbereich auf Tanz und\n"
        "Startklasse der gewählten Zeile filtern — gezeigt werden nur nie\n"
        "gespielte Titel.",
    "Compute the selected similarity index over the library (global repo\n"
    "when global search is on, else the favorites library). Reuses anything\n"
    "already cached; only missing vectors are added.":
        "Den gewählten Ähnlichkeitsindex über die Bibliothek berechnen (den\n"
        "globalen Bestand, wenn die globale Suche an ist, sonst die\n"
        "Favoriten-Bibliothek). Nutzt bereits Zwischengespeichertes weiter;\n"
        "nur fehlende Vektoren kommen dazu.",
    "Detect the highlights of every Paso Doble in the music library\n"
    "and store them in the local database, so the highlight stop is\n"
    "armed instantly on playback (already-analyzed tracks are skipped).":
        "Die Höhepunkte jedes Paso Doble in der Musikbibliothek erkennen\n"
        "und in der lokalen Datenbank ablegen, damit der Höhepunkt-Stopp\n"
        "beim Abspielen sofort scharf ist (bereits analysierte Titel\n"
        "werden übersprungen).",
    "Find the silent stretches of every track of the music library\n"
    "(via ffmpeg; already-probed tracks are skipped, results are\n"
    "cached). Playback probes each new title itself — doing it up\n"
    "front keeps that decode off the disk during a tournament.":
        "Die stillen Abschnitte jedes Titels der Musikbibliothek finden\n"
        "(über ffmpeg; bereits geprüfte Titel werden übersprungen, die\n"
        "Ergebnisse werden zwischengespeichert). Beim Abspielen prüft\n"
        "jeder neue Titel das selbst — vorab erledigt, hält das die\n"
        "Dekodierung während eines Turniers von der Platte fern.",
    "Global search needs the repo's audio analyzed once (⚗ Analysis tab). "
    "Analysis only <i>reads</i> your files — it never modifies them. Results "
    "are cached, so repeat searches are fast.":
        "Die globale Suche braucht den Bestand einmal analysiert (Reiter ⚗ "
        "Analyse). Die Analyse <i>liest</i> deine Dateien nur — sie verändert sie "
        "nie. Die Ergebnisse werden zwischengespeichert, wiederholte Suchen sind "
        "also schnell.",
    # The − / + beside the play-length display. The %s are the step in seconds
    # and the m:ss the length stops cutting at — numbers, not words.
    "Shorter by %s s": "%s s kürzer",
    "Longer by %s s — past %s the title plays to its end":
        "%s s länger — ab %s spielt der Titel bis zum Ende",
    # The − / + beside the tempo fader. The first %s is the step with its
    # percent sign, the second is the direction below.
    "Tempo %s %s — hold to glide": "Tempo %s %s — zum Gleiten halten",
    "slower": "langsamer",
    "faster": "schneller",
    "How long the volume takes to ramp down to 0 when\n"
    "the play length cuts a title — half-second steps":
        "Wie lange die Lautstärke braucht, um auf 0 abzufallen, wenn\n"
        "die Spielzeit einen Titel abschneidet — in halben Sekunden",
    "Invalid rounds": "Ungültige Runden",
    "Library gap dashboard: per dance × class — pool size, tournament-\n"
    "tempo compliance, proven/fresh split and staleness. Thin pools\n"
    "are marked red.":
        "Lückenübersicht der Bibliothek: je Tanz × Startklasse — Poolgröße,\n"
        "Einhaltung des Turniertempos, Verhältnis bewährt/frisch und\n"
        "Überalterung. Dünne Pools sind rot markiert.",
    "Measure each track's vocal share by actually separating the vocals\n"
    "from the music (Demucs source separation) — far more reliable than\n"
    "the tag/filename heuristics for the Vocal/Instrumental filter.\n"
    "~7 s per track, cached; already-measured tracks are skipped.":
        "Den Gesangsanteil jedes Titels messen, indem der Gesang wirklich\n"
        "von der Musik getrennt wird (Demucs-Quellentrennung) — für den\n"
        "Filter Gesang/Instrumental weit verlässlicher als die Heuristik\n"
        "über Tags und Dateinamen.\n"
        "~7 s je Titel, zwischengespeichert; bereits gemessene Titel\n"
        "werden übersprungen.",
    "Measure the EBU R128 loudness of every track of the music\n"
    "library (via ffmpeg; already-measured tracks are skipped,\n"
    "results are cached). Enables 🔊 Equalize volume in Playing mode.":
        "Die EBU-R128-Lautheit jedes Titels der Musikbibliothek messen\n"
        "(über ffmpeg; bereits gemessene Titel werden übersprungen, die\n"
        "Ergebnisse werden zwischengespeichert). Schaltet 🔊 Lautstärke\n"
        "angleichen im Abspielmodus frei.",
    "One row per competition, each in its own 📅 day deck. No title plays twice that day (Paso Doble may).":
        "Eine Zeile je Turnier, jedes in seinem eigenen 📅 Tagesdeck. Kein Titel läuft an dem Tag zweimal (Paso Doble darf).",
    "More than 8 competitions share decks, with labeled round headers.":
        "Mehr als 8 Turniere teilen sich Decks, mit beschrifteten Rundenüberschriften.",
    "↶ Undo remove":
        "↶ Wiederherstellen",
    "Bring back the competition removed last":
        "Holt das zuletzt entfernte Turnier zurück",
    "Only change this if the sound gives you trouble: a title that\n"
    "won't play, or the short gap a pitch change costs — the two\n"
    "engines handle that differently. Takes effect on the next start.":
        "Ändere das nur, wenn der Ton Ärger macht: ein Titel, der nicht\n"
        "spielt, oder die kurze Lücke, die eine Tonhöhenänderung kostet —\n"
        "die beiden Maschinen gehen damit unterschiedlich um. Wirkt ab\n"
        "dem nächsten Start.",
    "Only the accent's own family of tints follows this colour.\n"
    "A red warning, a green proven mark and the popularity amber mean\n"
    "something, so they keep their hue.":
        "Nur die Tönungen der Akzentfarbe selbst folgen dieser Farbe.\n"
        "Eine rote Warnung, ein grünes Bewährt-Zeichen und das Bernstein\n"
        "der Beliebtheit bedeuten etwas und behalten deshalb ihren Ton.",
    "Planner only hides the tournament floor's playing panel;\n"
    "Player only hides everything that generates or checks a playlist.\n"
    "Nothing is removed — switching back brings it all straight back.":
        "Planer blendet nur den Abspielbereich für die Turnierfläche aus;\n"
        "Player blendet nur alles aus, was eine Wiedergabeliste erzeugt oder\n"
        "prüft.\n"
        "Es wird nichts entfernt — ein Zurückschalten bringt alles sofort\n"
        "wieder.",
    "Playlists still build and play without it. These need it and stay "
    "unavailable:<ul><li>analysing the library — tempo, similar "
    "tracks</li><li>🔊 loudness levelling (EBU R128)</li><li>🔇 silence "
    "detection at the start and end of a track</li></ul>":
        "Wiedergabelisten lassen sich auch ohne ffmpeg bauen und abspielen. Dies hier "
        "braucht es und bleibt nicht verfügbar:<ul><li>die Bibliothek analysieren "
        "— Tempo, ähnliche Titel</li><li>🔊 Lautheitsangleich (EBU R128)</li><li>🔇 "
        "Stilleerkennung am Anfang und Ende eines Titels</li></ul>",
    "Re-read every M3U and tournament music folder in the tournament\n"
    "playlist folder and rebuild the popularity / co-occurrence index from\n"
    "it — WITHOUT rescanning files or audio. Use after exporting a played\n"
    "tournament so it counts right away.":
        "Jede M3U und jeden Turnier-Musikordner im Turnier-Wiedergabelisten-Ordner\n"
        "neu einlesen und den Index für Beliebtheit / gemeinsames Auftreten\n"
        "daraus neu aufbauen — OHNE Dateien oder Audio neu einzulesen.\n"
        "Nach dem Export eines gespielten Turniers benutzen, damit es\n"
        "sofort mitzählt.",
    "Remove cached rows for music files that no longer exist (features,\n"
    "embeddings, loudness, …) and compact the database file (VACUUM).\n"
    "Slow on a big library; refuses to run when the music drive looks\n"
    "unmounted so cached analysis can't be wiped by accident.":
        "Zwischengespeicherte Zeilen zu nicht mehr vorhandenen Musikdateien\n"
        "entfernen (Merkmale, Embeddings, Lautheit, …) und die Datenbank\n"
        "verdichten (VACUUM).\n"
        "Bei einer großen Bibliothek langsam; verweigert den Lauf, wenn das\n"
        "Musiklaufwerk nicht eingebunden scheint, damit die gespeicherte\n"
        "Analyse nicht versehentlich gelöscht wird.",
    "Run librosa on the favorites library's MP3 files not yet cached.\n"
    "Required for timbral similarity scoring; when everything is cached\n"
    "a click offers a full re-analysis (e.g. after a tempo-method change).":
        "librosa über die noch nicht zwischengespeicherten MP3-Dateien der\n"
        "Favoriten-Bibliothek laufen lassen.\n"
        "Nötig für die Bewertung der Timbre-Ähnlichkeit; ist alles\n"
        "gespeichert, bietet ein Klick eine vollständige Neuanalyse an\n"
        "(z. B. nach einem Wechsel der Tempomethode).",
    "Scan the whole repository and analyze any files not yet cached, using the\n"
    "fast librosa timbre+rhythm features (the default similarity method).\n"
    "Read-only; runs in the background and can be left to finish.":
        "Den gesamten Bestand einlesen und alle noch nicht gespeicherten Dateien "
        "analysieren, mit den\n"
        "schnellen librosa-Merkmalen für Timbre und Rhythmus (die Standardmethode "
        "für Ähnlichkeit).\n"
        "Nur lesend; läuft im Hintergrund und kann durchlaufen.",
    "Takes effect after restarting the app. If the sound stays away "
    "afterwards, switch back here — the setting is only read at start, so "
    "nothing else in the app depends on it.":
        "Wirkt nach einem Neustart der App. Bleibt der Ton danach weg, hier wieder "
        "zurückschalten — die Einstellung wird nur beim Start gelesen, sonst hängt "
        "nichts in der App daran.",
    "🐂 Each set carries its own Paso Doble values. Under 🏆 the highlight stop is <i>off</i> by default: the detection is not good enough yet to cut a competition Paso Doble on, and a heat stopped in the wrong bar is danced twice. Under 🎉 it stops after the 2nd highlight and waits 1 s, under 🏃 2 s, so the couples can take their position.":
        "Jedes Set hat seine eigenen 🐂 Paso-Doble-Werte. Unter 🏆 ist der Höhepunkt-Stopp von Haus aus <i>aus</i>: die Erkennung ist noch nicht gut genug, um einen Turnier-Paso darauf zu schneiden, und eine im falschen Takt gestoppte Gruppe wird zweimal getanzt. Unter 🎉 stoppt er nach dem 2. Höhepunkt und wartet 1 s, unter 🏃 2 s, damit die Paare ihre Ausgangsposition einnehmen können.",
    "Shut the music off at the chosen highlight instead of\nthe play length. On by default: at a party the\nPaso Doble ends on its 2nd highlight.":
        "Die Musik am gewählten Höhepunkt abschalten statt an der\nSpiellänge. Von Haus aus an: auf einer Party endet der\nPaso Doble an seinem 2. Höhepunkt.",
    "Hold a Paso Doble back this long before the music\nstarts, so the couples can take their position.":
        "Einen Paso Doble so lange zurückhalten, bevor die Musik\nstartet, damit die Paare ihre Ausgangsposition einnehmen können.",
    "🐂  Paso Doble: stop after highlight":
        "🐂  Paso Doble: Stopp nach Highlight",
    "Shut the music off at the chosen highlight instead of\nthe play length. Off by default: a highlight detected\nin the wrong bar cuts the heat short.":
        "Die Musik am gewählten Höhepunkt abschalten statt an der\nSpiellänge. Von Haus aus aus: ein im falschen Takt erkannter\nHöhepunkt schneidet die Gruppe zu früh ab.",
    "Hold a Paso Doble back this long before the music\nstarts. 0 s = at once: at a competition the couples\nstand before the music, the chairman's call is the wait.":
        "Einen Paso Doble so lange zurückhalten, bevor die Musik\nstartet. 0 s = sofort: im Turnier stehen die Paare vor der\nMusik, der Aufruf des Turnierleiters ist die Wartezeit.",
    "Theme, accent and language are read when the app starts, so a change "
    "takes effect after a restart — you are asked once you save.":
        "Erscheinungsbild, Akzentfarbe und Sprache werden beim Start der App "
        "gelesen, eine Änderung wirkt also nach einem Neustart — du wirst nach dem "
        "Speichern gefragt.",
    "Keep the German dance and round names on a screen in another language (Langsamer Walzer, Vorrunde, Standardrunde 1, Eintanzen …)":
        "Deutsche Tanz- und Rundennamen auch in einer anderssprachigen Oberfläche (Langsamer Walzer, Vorrunde, Standardrunde 1, Eintanzen …)",
    "On: the presenter screen and the recorded announcements are German too, a 🤸 practice list is called Eintanzen, also in its saved file, and the tempo rules are named TSO (off: WDSF CR).\n"
    "Off: Slow Waltz, Round 1, Standard round 1, Practice … — the playlists and exports keep the German dance and round names either way.":
        "An: Auch der Moderations-Bildschirm und die aufgenommenen Ansagen sind deutsch, eine 🤸 Übungsliste heißt Eintanzen, auch in ihrer Datei, und die Tempo-Regeln heißen TSO.\n"
        "Aus: Slow Waltz, Round 1, Standard round 1, Practice … — Wiedergabelisten und Exporte behalten die deutschen Tanz- und Rundennamen in jedem Fall.",
    "You can change this later under ⚙ Settings → ⚙ General.":
        "Das lässt sich später unter ⚙ Einstellungen → ⚙ Allgemein ändern.",
    "lower": "unten",
    "middle": "mittig",
    "upper": "oben",
    "⚠️  <b>ffmpeg is not installed on this computer.</b>":
        "⚠️  <b>ffmpeg ist auf diesem Rechner nicht installiert.</b>",
    "🌐  Global search — match dropped files against the whole repository "
    "(default: favorites library only)":
        "🌐  Globale Suche — hineingezogene Dateien gegen den gesamten Bestand "
        "abgleichen (Standard: nur die Favoriten-Bibliothek)",
    "🎧  Preview player":
        "🎧  Vorhör-Player",
    "Floats a mini player (seek / skip / volume) over the deck when a ▶ button is clicked.":
        "Blendet beim Klick auf ▶ einen Mini-Player (Spulen / Springen / Lautstärke) über dem Deck ein.",
    "🐘 Heavy — AI models, needs the FULL build (or the requirements-full.txt "
    "extras)":
        "🐘 Schwer — KI-Modelle, braucht den VOLLEN Build (oder die Extras aus "
        "requirements-full.txt)",
    "🔇  Release the sound card between titles":
        "🔇  Die Soundkarte zwischen den Titeln freigeben",
    "Takes away the hiss an onboard output puts on the PA while the app holds it open.":
        "Nimmt das Rauschen weg, das ein Onboard-Ausgang auf die Anlage legt, solange die App ihn offen hält.",
    "🔕  Mute system sounds while the evening runs":
        "🔕  Systemklänge stummschalten, solange der Abend läuft",
    "No error ding or notification chime over the speakers.":
        "Kein Fehler- und kein Benachrichtigungston über die Lautsprecher.",
    "⚠️ The settings could not be saved — is the settings folder writable and the disk not full?":
        "⚠️ Die Einstellungen konnten nicht gespeichert werden — ist der Einstellungsordner beschreibbar und die Festplatte nicht voll?",
    "🔧 “%s” is damaged and plays from a repaired copy — replace the file at its source.":
        "🔧 „%s“ ist beschädigt und spielt aus einer reparierten Kopie — ersetze die Datei an ihrer Quelle.",
    "🐞  Send error reports — when the app hits an error, send its "
    "technical details to the developer":
        "🐞  Fehlerberichte senden — wenn in der App ein Fehler auftritt, "
        "gehen seine technischen Details an den Entwickler",
    "Goes to the developer's GlitchTip project (app.glitchtip.com),\n"
    "which also sees the IP address a report comes from.\n\n"
    "Sent: the error and where in the program it happened, the last\n"
    "log lines before it (they can name the title that was playing),\n"
    "the operating system and the app version.\n\n"
    "Not sent: your music, your playlists, your computer's name.\n"
    "Your user folder is cut out of every path.\n\n"
    "Off by default. Applies as soon as you save.":
        "Geht an das GlitchTip-Projekt des Entwicklers (app.glitchtip.com),\n"
        "das dabei auch die IP-Adresse sieht, von der ein Bericht kommt.\n\n"
        "Gesendet: der Fehler und wo im Programm er passiert ist, die letzten\n"
        "Logzeilen davor (sie können den laufenden Titel nennen),\n"
        "das Betriebssystem und die App-Version.\n\n"
        "Nicht gesendet: deine Musik, deine Wiedergabelisten, der Name deines Computers.\n"
        "Dein Benutzerordner wird aus jedem Pfad herausgeschnitten.\n\n"
        "Standardmäßig aus. Gilt, sobald du speicherst.",
    "Error reports": "Fehlerberichte",
    "Send error reports to the developer?":
        "Fehlerberichte an den Entwickler senden?",
    "When the app hits an error, it can send the technical details\n"
    "to the developer's GlitchTip project (app.glitchtip.com),\n"
    "so the error gets fixed. GlitchTip also sees the IP address\n"
    "a report comes from.\n\n"
    "Responsible: marcelkb, the developer. Questions about your data\n"
    "or deleting reports: github.com/dancesport-dj/DanceSportPlayer/issues\n\n"
    "Sent: the error and where in the program it happened, the last\n"
    "log lines before it (they can name the title that was playing),\n"
    "the operating system and the app version.\n\n"
    "Not sent: your music, your playlists, your computer's name.\n"
    "Your user folder is cut out of every path.\n\n"
    "You can change this at any time under ⚙ Settings → ⚙ General.":
        "Wenn in der App ein Fehler auftritt, kann sie die technischen Details\n"
        "an das GlitchTip-Projekt des Entwicklers (app.glitchtip.com) senden,\n"
        "damit der Fehler behoben wird. GlitchTip sieht dabei auch die\n"
        "IP-Adresse, von der ein Bericht kommt.\n\n"
        "Verantwortlich: marcelkb, der Entwickler. Fragen zu deinen Daten\n"
        "oder Löschen von Berichten: github.com/dancesport-dj/DanceSportPlayer/issues\n\n"
        "Gesendet: der Fehler und wo im Programm er passiert ist, die letzten\n"
        "Logzeilen davor (sie können den laufenden Titel nennen),\n"
        "das Betriebssystem und die App-Version.\n\n"
        "Nicht gesendet: deine Musik, deine Wiedergabelisten, der Name deines Computers.\n"
        "Dein Benutzerordner wird aus jedem Pfad herausgeschnitten.\n\n"
        "Das kannst du jederzeit unter ⚙ Einstellungen → ⚙ Allgemein ändern.",
    "Send reports": "Berichte senden",
    "Don't send": "Nicht senden",
    "Once per start, the app asks GitHub (api.github.com) for the latest\n"
    "release. The request carries nothing about you or your music; GitHub\n"
    "sees the IP address it comes from. A newer version is announced once,\n"
    "with a link to its download page. Nothing is downloaded or installed unless you ask.\n"
    "\n"
    "You can change this at any time under ⚙ Settings → ⚙ General.":
        "Einmal pro Start fragt die App bei GitHub (api.github.com) nach dem\n"
        "neuesten Release. Die Anfrage enthält nichts über dich oder deine Musik;\n"
        "GitHub sieht die IP-Adresse, von der sie kommt. Eine neuere Version wird\n"
        "einmal angekündigt, mit einem Link zu ihrer Downloadseite. Es wird nichts\n"
        "heruntergeladen oder installiert, ohne dass du es willst.\n"
        "\n"
        "Das kannst du jederzeit unter ⚙ Einstellungen → ⚙ Allgemein ändern.",
    "New versions": "Neue Versionen",
    "Tell you when a new version is out?":
        "Dir Bescheid sagen, wenn eine neue Version erscheint?",
    "Check for new versions": "Nach neuen Versionen suchen",
    "Don't check": "Nicht suchen",
    "🔔  Check for new versions — once per start, ask GitHub whether a newer release is out":
        "🔔  Nach neuen Versionen suchen — einmal pro Start bei GitHub fragen, ob ein neueres Release erschienen ist",
    "Asks api.github.com for the latest release. The request carries\n"
    "nothing about you or your music; GitHub sees the IP address it\n"
    "comes from. A newer version is announced once, with a link to\n"
    "its download page. Nothing is downloaded or installed unless you ask.\n"
    "\n"
    "Off by default. Applies from the next start.":
        "Fragt api.github.com nach dem neuesten Release. Die Anfrage enthält\n"
        "nichts über dich oder deine Musik; GitHub sieht die IP-Adresse, von der\n"
        "sie kommt. Eine neuere Version wird einmal angekündigt, mit einem Link\n"
        "zu ihrer Downloadseite. Es wird nichts heruntergeladen oder installiert, ohne dass du es willst.\n"
        "\n"
        "Standardmäßig aus. Gilt ab dem nächsten Start.",
    "New version": "Neue Version",
    "Version %s is out.": "Version %s ist erschienen.",
    "You are running %s. The download page lists what changed.":
        "Du nutzt %s. Die Downloadseite nennt, was sich geändert hat.",
    "🔔  Check for updates":
        "🔔  Nach Updates suchen",
    "Only a release build with internet access can check.":
        "Nur ein Release-Build mit Internetzugang kann suchen.",
    "Asking GitHub…":
        "Frage bei GitHub nach …",
    "GitHub could not be reached. Try again later.":
        "GitHub war nicht erreichbar. Versuch es später noch einmal.",
    "You have the latest version (%s).":
        "Du hast die neueste Version (%s).",
    "Open download page": "Downloadseite öffnen",
    "Download and install":
        "Herunterladen und installieren",
    "Downloading version %s …":
        "Version %s wird heruntergeladen …",
    "Preparing version %s for the install …":
        "Version %s wird für die Installation vorbereitet …",
    "The update could not be downloaded:\n%s\n\nOpen the download page instead?":
        "Das Update ließ sich nicht herunterladen:\n%s\n\nStattdessen die Downloadseite öffnen?",
    "Version %s is downloaded. The app closes, installs it and starts again.\n\nInstall now?":
        "Version %s ist heruntergeladen. Das Programm schließt sich, installiert sie und startet neu.\n\nJetzt installieren?",
    "Could not start the setup — please start the app again yourself.":
        "Das Setup ließ sich nicht starten — bitte starte das Programm selbst neu.",
    "Later": "Später",
    "The music and the computer share the one sound card, so every\n"
    "sound the system makes goes out over the PA too.\n\n"
    "Muted all through Playing mode and whenever something plays,\n"
    "put back when you return to planning or close the app.\n"
    "Windows: the System Sounds slider of the volume mixer.\n"
    "macOS: the alert volume. Linux (GNOME): event sounds.":
        "Musik und Computer teilen sich die eine Soundkarte, also geht\n"
        "jeder Klang des Systems ebenfalls über die Anlage.\n\n"
        "Stumm im ganzen Spielmodus und immer, wenn etwas läuft,\n"
        "zurückgestellt beim Wechsel ins Planen oder beim Schließen.\n"
        "Windows: der Regler „Systemsounds“ im Lautstärkemixer.\n"
        "macOS: die Warntonlautstärke. Linux (GNOME): Ereignisklänge.",
    "🧭 Fix paths tries the Reference path first and then these folders,\n"
    "in order, cutting the foreign path down until what is left lands on a\n"
    "real file underneath one of them. A path is only ever rewritten to a\n"
    "file that is actually there.":
        "🧭 Pfade korrigieren versucht zuerst den Referenzpfad und dann\n"
        "diese Ordner der Reihe nach, wobei der fremde Pfad gekürzt wird,\n"
        "bis der Rest unter einem von ihnen auf einer echten Datei landet.\n"
        "Ein Pfad wird nur je auf eine Datei umgeschrieben, die wirklich\n"
        "da ist.",
    "Drag <b>.m3u playlists</b> here (audio files work too) to check whether "
    "any of their tracks are duplicates of <b>each other</b> — across the "
    "dropped playlists, by audio content, else title.":
        "Ziehe <b>.m3u-Wiedergabelisten</b> hierher (Audiodateien gehen auch), um zu "
        "prüfen, ob sich Titel <b>untereinander</b> doppeln — über die "
        "hineingezogenen Wiedergabelisten hinweg, nach Audioinhalt, sonst nach Titel.",
    "Drop a <b>reference playlist</b> (.m3u) and the <b>tournament files</b> "
    "(.m3u playlists or audio) below. The reference is compared against the "
    "tournament tracks and every <b>hard duplicate</b> (byte-identical audio) "
    "is removed; the leftover <b>unused</b> tracks are exported to a new .m3u. "
    "<span style='color:#666'>Paso Doble is excluded from the comparison and "
    "always kept.</span>":
        "Lege unten eine <b>Referenz-Wiedergabeliste</b> (.m3u) und die "
        "<b>Turnierdateien</b> (.m3u-Wiedergabelisten oder Audio) ab. Die Referenz wird "
        "mit den Turniertiteln verglichen und jedes <b>harte Duplikat</b> "
        "(byteweise identisches Audio) entfernt; die übrigen <b>ungenutzten</b> "
        "Titel werden in eine neue .m3u exportiert. <span style='color:#666'>Paso "
        "Doble bleibt vom Vergleich ausgenommen und immer erhalten.</span>",
    "Duplicate songs across your open playlist(s), in playlist order.<br><span "
    "style='color:#666'>🟰 <b>Exact</b> = identical audio. ≈ <b>Similar</b> = "
    "same title, a different recording. Keep the ones you want; switch the "
    "others to <b>Replace</b> and pick a track for each, or to <b>Remove</b>.</span>":
        "Doppelte Titel über deine offenen Wiedergabelisten hinweg, in der Reihenfolge "
        "der Wiedergabeliste.<br><span style='color:#666'>🟰 <b>Exakt</b> = identisches "
        "Audio. ≈ <b>Ähnlich</b> = derselbe Titel, eine andere Aufnahme. Behalte "
        "die gewünschten; stelle die übrigen auf <b>Ersetzen</b> und wähle je "
        "einen Titel dafür, oder auf <b>Entfernen</b>.</span>",
    "Every copy of this song is already controlled by the within-playlist\n"
    "section above, so there is nothing left to resolve on this row.":
        "Jede Kopie dieses Titels wird bereits vom Abschnitt innerhalb der\n"
        "Wiedergabeliste weiter oben gesteuert, in dieser Zeile bleibt also nichts\n"
        "mehr aufzulösen.",
    "Export unused tracks": "Ungenutzte Titel exportieren",
    "No hard duplicates of the tournament files were found in the reference — "
    "nothing to remove.":
        "In der Referenz wurden keine harten Duplikate der Turnierdateien gefunden "
        "— es gibt nichts zu entfernen.",
    "Nothing to change — no occurrence is set to Replace or Remove.":
        "Nichts zu ändern — kein Vorkommen steht auf Ersetzen oder Entfernen.",
    "Reference base": "Referenzgrundlage",
    "Resolve duplicates": "Duplikate auflösen",
    "Sort the exported tracks by dance?\n"
    "\n"
    "(%s)":
        "Die exportierten Titel nach Tanz sortieren?\n"
        "\n"
        "(%s)",
    "The reference base must be a single .m3u playlist.":
        "Die Referenzgrundlage muss eine einzelne .m3u-Wiedergabeliste sein.",
    "This list holds some titles more than once.<br><span "
    "style='color:#666'>For each title, pick the file to keep — the others are "
    "removed. <b>Keep all</b> leaves that title alone.</span>":
        "Diese Liste enthält manche Titel mehrfach.<br><span "
        "style='color:#666'>Wähle je Titel die Datei, die bleiben soll — die "
        "anderen werden entfernt. <b>Alle behalten</b> lässt diesen Titel "
        "unangetastet.</span>",
    "Browse by library category — 🏆 Tournament hides the non-tournament\n"
    "folders (anthems, background, wrong-tempo, duplicates, seasonal);\n"
    "pick a category to look only at those (handy for parties).":
        "Nach Bibliothekskategorie stöbern — 🏆 Turnier blendet die\n"
        "turnierfremden Ordner aus (Hymnen, Hintergrund, falsches Tempo,\n"
        "Duplikate, Saisonales); wähle eine Kategorie, um nur diese zu\n"
        "sehen (praktisch für Partys).",
    "Drag a track onto a deck or wishlist to use it.\n"
    "▶ to preview · right-click for more · a double-click opens it in\n"
    "the system's music player if ⚙ Settings say so.":
        "Ziehe einen Titel auf ein Deck oder eine Wunschliste, um ihn zu\n"
        "benutzen.\n"
        "▶ zum Vorhören · Rechtsklick für mehr · ein Doppelklick öffnet ihn im\n"
        "Musikprogramm des Systems, wenn die ⚙ Einstellungen es so wollen.",
    "Only tracks suited for one of the ticked starting classes\n(tick several; tracks without a class tag show only with all classes)":
        "Nur Titel, die zu einer der angehakten Startklassen passen\n(mehrere möglich; Titel ohne Klassenangabe nur bei allen Klassen)",
    "Only tracks whose file was created in the library that\n"
    "recently. Combine with ✦ Never played to see what you\n"
    "copied in but have never actually used.":
        "Nur Titel, deren Datei so kurz zuvor in der Bibliothek angelegt\n"
        "wurde. Zusammen mit ✦ Nie gespielt zeigt das, was du\n"
        "hineinkopiert, aber nie wirklich benutzt hast.",
    "Show only tracks not already used in any open playlist deck —\n"
    "handy for finding fresh music while building rounds.":
        "Nur Titel zeigen, die in keinem offenen Wiedergabelisten-Deck schon\n"
        "benutzt werden — praktisch, um beim Rundenbau frische Musik zu\n"
        "finden.",
    "Substring of the title, the artist, or a comment marker\n"
    "(vocal_f, classic, eintanzen, …)":
        "Teil des Titels, des Interpreten oder einer Kommentarmarkierung\n"
        "(vocal_f, classic, eintanzen, …)",
    "proven": "bewährt",
    "rare": "selten",
    "Audio analysis unavailable": "Audio-Analyse nicht verfügbar",
    "Audio cache not ready yet — try again shortly.":
        "Der Audio-Zwischenspeicher ist noch nicht bereit — gleich noch einmal "
        "versuchen.",
    "Build ALL caches": "ALLE Caches aufbauen",
    "Build all caches": "Alle Caches aufbauen",
    "Analyze loudness": "Lautheit analysieren",
    "Analyze vocals (Demucs)": "Gesang analysieren (Demucs)",
    "No Paso Doble tracks in the library.":
        "Keine Paso-Doble-Titel in der Bibliothek.",
    "Probe silences": "Stille prüfen",
    "Re-analyze Audio": "Audio neu analysieren",
    "Redo the 🐂 auto-detection for the whole library — for after the\n"
    "detector changed. Hand-set 🎯 marks are kept untouched.":
        "Die 🐂 automatische Erkennung für die ganze Bibliothek neu laufen\n"
        "lassen — für den Fall, dass sich der Erkenner geändert hat. Von\n"
        "Hand gesetzte 🎯 Marken bleiben unangetastet.",
    "The music library is not loaded yet.":
        "Die Musikbibliothek ist noch nicht geladen.",
    "ffmpeg was not found (neither on PATH nor the copy bundled\n"
    "with the project) — loudness cannot be measured.":
        "ffmpeg wurde nicht gefunden (weder im PATH noch die mit dem\n"
        "Projekt gelieferte Kopie) — die Lautheit lässt sich nicht messen.",
    "ffmpeg was not found (neither on PATH nor the copy bundled\n"
    "with the project) — silences cannot be probed.":
        "ffmpeg wurde nicht gefunden (weder im PATH noch die mit dem\n"
        "Projekt gelieferte Kopie) — die Stille lässt sich nicht prüfen.",
    "Clear playlists": "Wiedergabelisten leeren",
    "Clear tournament day": "Turniertag leeren",
    "Close tournament day": "Turniertag schließen",
    "Competition name (empty = default):": "Turniername (leer = Standard):",
    "Competition name:": "Turniername:",
    "Free order": "Freie Reihenfolge",
    "None of these tracks says which dance it is, so there is no grid to build "
    "from them — the list stays a free running order.":
        "Keiner dieser Titel sagt, welcher Tanz er ist, also lässt sich daraus "
        "kein Raster bauen — die Liste bleibt eine freie Reihenfolge.",
    "New tournament day": "Neuer Turniertag",
    "Rename tournament day": "Turniertag umbenennen",
    "Rename tab": "Reiter umbenennen",
    "Name (empty = default):": "Name (leer = Standard):",
    "Shuffle — the whole list at random, or refresh the proven\nstart with titles from further down (asks how).":
        "Mischen — die ganze Liste zufällig, oder den bewährten\nAnfang mit Titeln von weiter unten auffrischen (fragt nach).",
    "🔀  Shuffle the party list":
        "🔀  Partyliste mischen",
    "🎲  Random — the whole list in a fresh order":
        "🎲  Zufällig — die ganze Liste in neuer Reihenfolge",
    "♻  Refresh — keep the proven start, bring in titles from below":
        "♻  Auffrischen — den bewährten Anfang behalten, Titel von unten hereinholen",
    "Refresh":
        "Auffrischen",
    "Proven start: the first":
        "Bewährter Anfang: die ersten",
    "titles, of them keep":
        "Titel, davon behalten",
    "Keep the order — a title makes room for one of the same dance\nin its place (otherwise the start is shuffled again)":
        "Reihenfolge behalten — ein Titel macht Platz für einen desselben Tanzes\nan seiner Stelle (sonst wird der Anfang neu gemischt)",
    "→ %d of the first %d titles come from further down the list,\nthe never played first, then the longest unheard":
        "→ %d der ersten %d Titel kommen von weiter unten aus der Liste,\nnie gespielte zuerst, dann die am längsten nicht gehörten",
    "♻ %s refreshed — %d of the first %d titles came from below, %d of them not played on the ticked evenings":
        "♻ %s aufgefrischt — %d der ersten %d Titel kamen von unten, %d davon an den angehakten Abenden nicht gespielt",
    "Heard by these guests on (📜 play log)":
        "Diese Gäste haben schon gehört am (📜 Spielprotokoll)",
    "No evening in the play log yet — every title counts as fresh.":
        "Noch kein Abend im Spielprotokoll — jeder Titel gilt als frisch.",
    "%d titles":
        "%d Titel",
    "Total play time of this playlist\n"
    "(↳ backup rows not counted — they only play as stand-ins)\n"
    "Click ▸ for the songs per dance":
        "Gesamte Spielzeit dieser Wiedergabeliste\n"
        "(↳ Ersatzzeilen zählen nicht mit — sie spielen nur als Vertretung)\n"
        "Klick auf ▸ zeigt die Titel je Tanz",
    "Every similar track is already in an open playlist.":
        "Jeder ähnliche Titel steht schon in einer offenen Wiedergabeliste.",
    "No similar tracks found — the song may not be audio-analyzed yet.":
        "Keine ähnlichen Titel gefunden — der Titel ist vielleicht noch nicht "
        "audio-analysiert.",
    "Replace duplicate": "Duplikat ersetzen",
    "Audio index": "Audio-Index",
    "Audio index ready": "Audio-Index fertig",
    "Build audio index": "Audio-Index bauen",
    "Embedding index error": "Fehler im Embedding-Index",
    "Favorites library isn't loaded yet.":
        "Die Favoriten-Bibliothek ist noch nicht geladen.",
    "The whole-repository library isn't loaded yet. Drop a file (or build the "
    "librosa index over the repository) once to load it, then retry.":
        "Die Bibliothek des Gesamtbestands ist noch nicht geladen. Ziehe einmal "
        "eine Datei hinein (oder baue den librosa-Index über den Bestand), um sie "
        "zu laden, und versuche es dann erneut.",
    "Titles saved with their own path": "Titel mit eigenem Pfad gespeichert",
    "Save Error": "Speicherfehler",
    "Save as M3U": "Als M3U speichern",
    "This deck is empty.": "Dieses Deck ist leer.",
    "Fold this playlist to a tab —\n"
    "the other open playlists get its space.":
        "Diese Wiedergabeliste auf einen Reiter einklappen —\n"
        "ihren Platz bekommen die anderen offenen Wiedergabelisten.",
    "AI playlist": "KI-Wiedergabeliste",
    "AI playlist failed": "KI-Wiedergabeliste fehlgeschlagen",
    "All picks are TSO-conform (T24 Rumba / T58-59 Paso allowed, like the "
    "normal playlist).":
        "Alle Titel sind TSO-konform (T24 Rumba / T58-59 Paso erlaubt, wie bei der "
        "normalen Wiedergabeliste).",
    "Cap the party-list length — handy when drawing from the whole library.\n"
    "The round it lands in is played out, so the list can run a title or two "
    "over.\n"
    "0 = No limit (use every eligible track).":
        "Die Länge der Partyliste begrenzen — praktisch, wenn aus der ganzen "
        "Bibliothek gezogen wird.\n"
        "Die Runde, in die sie fällt, wird zu Ende gespielt — die Liste kann "
        "also ein, zwei Titel darüber hinausgehen.\n"
        "0 = Keine Grenze (jeden geeigneten Titel benutzen).",
    "Choose an .m3u file first.": "Wähle zuerst eine .m3u-Datei.",
    "Day plan": "Tagesplan",
    "Draw from your library, exactly like the left panel's Favorites mode.":
        "Aus deiner Bibliothek ziehen, genau wie im Favoriten-Modus des linken "
        "Bereichs.",
    "Draw only from the tracks currently parked in your open ⭐ wishlists.":
        "Nur aus den Titeln ziehen, die gerade in deinen offenen ⭐ Wunschlisten "
        "liegen.",
    "Practice Error": "Eintanzen-Fehler",
    "Enter a valid round pattern (e.g. 6-3-2-1).":
        "Gib ein gültiges Rundenschema ein (z. B. 6-3-2-1).",
    "Generate Error": "Fehler beim Erzeugen",
    "History Error": "Verlaufsfehler",
    "Library gaps": "Lücken der Bibliothek",
    "No Competition": "Kein Turnier",
    "No Dances": "Keine Tänze",
    "No Matches": "Keine Treffer",
    "No Rounds": "Keine Runden",
    "No Theme": "Kein Thema",
    "No candidate tracks for those settings — check the dances, the\n"
    "start class and that the library actually holds those tempos.":
        "Keine Titel für diese Einstellungen — prüfe die Tänze, die\n"
        "Startklasse und ob die Bibliothek diese Tempi überhaupt hat.",
    "No matching tracks for the chosen options — check the class, the source "
    "and that the library / .m3u actually has those dances.":
        "Keine passenden Titel für die gewählten Optionen — prüfe die Startklasse, "
        "die Quelle und ob die Bibliothek / .m3u diese Tänze überhaupt hat.",
    "No resolvable tracks in %s.":
        "In %s ließ sich kein Titel auflösen.",
    "Error loading library:\n%s":
        "Fehler beim Laden der Bibliothek:\n%s",
    "🧭  1 track in %s named a folder this machine does not have. It was found under the search folders and the deck points at that file now.":
        "🧭  1 Titel aus %s lag in einem Ordner, den es auf diesem Rechner nicht gibt. Er wurde in den Suchordnern gefunden, die Playlist verweist jetzt auf diese Datei.",
    "🧭  %d tracks in %s named a folder this machine does not have. They were found under the search folders and the deck points at those files now.":
        "🧭  %d Titel aus %s lagen in einem Ordner, den es auf diesem Rechner nicht gibt. Sie wurden in den Suchordnern gefunden, die Playlist verweist jetzt auf diese Dateien.",
    "⚠  1 track could not be found at all — that slot stays in the deck but has no file.\nAdd the folder your music is in under Settings → search folders, then import again.":
        "⚠  1 Titel wurde nirgends gefunden. Sein Platz bleibt in der Playlist, hat aber keine Datei.\nTrage den Ordner mit deiner Musik unter Einstellungen → Suchordner ein und importiere noch einmal.",
    "⚠  %d tracks could not be found at all — those slots stay in the deck but have no file.\nAdd the folder your music is in under Settings → search folders, then import again.":
        "⚠  %d Titel wurden nirgends gefunden. Ihre Plätze bleiben in der Playlist, haben aber keine Datei.\nTrage den Ordner mit deiner Musik unter Einstellungen → Suchordner ein und importiere noch einmal.",
    "No resolvable tracks in that .m3u file.":
        "In dieser .m3u-Datei ließ sich kein Titel auflösen.",
    "Paste a schedule and click 'Parse schedule', then pick a competition.":
        "Füge einen Zeitplan ein, klicke „Zeitplan lesen“ und wähle dann ein "
        "Turnier.",
    "Pick at least Standard or Latin dances.":
        "Wähle mindestens Standard- oder Lateintänze.",
    "Please select a theme.": "Bitte wähle ein Thema.",
    "Please select at least one dance.": "Bitte wähle mindestens einen Tanz.",
    "Replace day plan": "Tagesplan ersetzen",
    "Share of slots that lean FRESH (least-played) instead of proven "
    "favourites.\n"
    "Higher = more never/barely-played tracks — at 100 % the list is\n"
    "built from the least-played tracks upward (not just the few with zero "
    "plays).":
        "Anteil der Plätze, die zu FRISCH (am wenigsten gespielt) neigen statt zu "
        "bewährten Favoriten.\n"
        "Höher = mehr nie oder kaum gespielte Titel — bei 100 % wird die Liste\n"
        "von den am wenigsten gespielten Titeln aufwärts gebaut (nicht nur aus den "
        "wenigen ohne jedes Spiel).",
    "The Tournament-day tab still holds an earlier day plan.\n"
    "\n"
    "Replace it with the new one?":
        "Im Reiter Turniertag liegt noch ein früherer Tagesplan.\n"
        "\n"
        "Durch den neuen ersetzen?",
    "The library is still loading — try again in a moment.":
        "Die Bibliothek lädt noch — versuche es gleich noch einmal.",
    "The model answered, but none of its picks matched the\n"
    "catalog. Try again — or lower the round count.":
        "Das Modell hat geantwortet, aber keiner seiner Titel passte zum\n"
        "Katalog. Versuche es erneut — oder senke die Rundenzahl.",
    "The model answered, but none of its picks matched the catalog.":
        "Das Modell hat geantwortet, aber keiner seiner Titel passte zum Katalog.",
    "The selected competition has no valid heat counts.":
        "Das gewählte Turnier hat keine gültigen Gruppenzahlen.",
    "The wish list is empty — write the titles you want, one\n"
    "per line or a column per dance.":
        "Die Wunschliste ist leer — schreibe die gewünschten Titel hinein,\n"
        "einen je Zeile oder eine Spalte je Tanz.",
    "Theme Error": "Themenfehler",
    "Upper limit. The list stops here or when the TSO-conform pool runs dry — "
    "whichever comes first.":
        "Obergrenze. Die Liste endet hier oder wenn der TSO-konforme Pool leer ist "
        "— was zuerst eintritt.",
    "Your open wishlists are empty — park some tracks there first.":
        "Deine offenen Wunschlisten sind leer — lege dort zuerst ein paar Titel ab.",
    "🆕 This competition has no saved work yet — press ⚡ Generate from History "
    "to seed it":
        "🆕 Zu diesem Turnier ist noch nichts gespeichert — drücke ⚡ Aus Verlauf "
        "erzeugen, um es anzulegen",
    "🏆  Practice for a tournament class (round-robin through the class's "
    "dances)":
        "🏆  Eintanzen für eine Startgruppe (Rundlauf durch die Tänze der Gruppe)",
    "Analysis Error": "Analysefehler",
    "Build librosa index": "librosa-Index bauen",
    "Clean up database": "Datenbank aufräumen",
    "Could not start a new instance — please start the app again yourself.":
        "Es ließ sich keine neue Instanz starten — bitte starte die App selbst "
        "noch einmal.",
    "Finding similar tracks for a file needs librosa + ffmpeg.\n"
    "Install them, then retry.":
        "Ähnliche Titel zu einer Datei zu finden braucht librosa + ffmpeg.\n"
        "Installiere beides und versuche es dann erneut.",
    "Global Index Error": "Fehler im globalen Index",
    "Global search": "Globale Suche",
    "Library Load Error": "Fehler beim Laden der Bibliothek",
    "Re-learn playlists": "Wiedergabelisten neu lernen",
    "Set a valid music repository folder first.":
        "Lege zuerst einen gültigen Ordner für den Musikbestand fest.",
    "Set a valid music repository folder in ⚙ Settings first.":
        "Lege zuerst unter ⚙ Einstellungen einen gültigen Ordner für den "
        "Musikbestand fest.",
    "Settings saved": "Einstellungen gespeichert",
    "Similar Tracks": "Ähnliche Titel",
    "The favorites library path changed.\n"
    "Restart the app to load the new library.":
        "Der Pfad der Favoriten-Bibliothek hat sich geändert.\n"
        "Starte die App neu, um die neue Bibliothek zu laden.",
    "Couldn't detect any danceable tracks in that playlist.":
        "In dieser Wiedergabeliste ließ sich kein tanzbarer Titel erkennen.",
    "Import Error": "Importfehler",
    "Import M3U": "M3U importieren",
    "Not enough free playlists": "Nicht genug freie Wiedergabelisten",
    "Nothing imported": "Nichts importiert",
    "Remove from the playlist(s) — the slot stays empty (Ctrl+Z undoes)":
        "Aus den Wiedergabelisten entfernen — der Platz bleibt leer (Strg+Z macht es "
        "rückgängig)",
    "Drop <b>.m3u playlists</b> here — only playlists carry track paths to fix.":
        "Lege hier <b>.m3u-Wiedergabelisten</b> ab — nur Wiedergabelisten tragen Titelpfade, die "
        "sich korrigieren lassen.",
    "Fix & overwrite": "Korrigieren & überschreiben",
    "Fix paths": "Pfade korrigieren",
    "No track paths that can be re-rooted under the search folders.":
        "Keine Titelpfade, die sich unter den Suchordnern neu einhängen lassen.",
    "Set a Reference path or a search folder in Settings before fixing dropped "
    "playlists.":
        "Lege in den Einstellungen einen Referenzpfad oder einen Suchordner fest, "
        "bevor du hineingezogene Wiedergabelisten korrigierst.",
    "⚠  No <b>search folder</b> set — open Settings and name the base "
    "folder(s) the music lives in on this PC.":
        "⚠  Kein <b>Suchordner</b> gesetzt — öffne die Einstellungen und nenne die "
        "Basisordner, in denen die Musik auf diesem PC liegt.",
    "Nothing to print — no songs found.":
        "Nichts zu drucken — keine Titel gefunden.",
    "Print playlist": "Wiedergabeliste drucken",
    "Add folder": "Ordner hinzufügen",
    "No alternative Practice track found.":
        "Kein anderer Eintanz-Titel gefunden.",
    "No alternative song found.": "Kein anderer Titel gefunden.",
    "Re-roll this song — best timbre match first  (Ctrl+R / Ctrl+N)":
        "Diesen Titel neu würfeln — die beste Timbre-Übereinstimmung zuerst  (Strg+R "
        "/ Strg+N)",
    # The ↺ button's other three states, and the ⚠ a dead file shows in the
    # title cell as well. The dance name filling %s stays as it is — it is a
    # dance, not chrome.
    "Swap with a %s from the end of the list — a "
    "leftover that fits no round first; clicked again, "
    "one from the bottom 30%% as well  (Ctrl+R / Ctrl+N)":
        "Gegen einen %s vom Ende der Liste tauschen — zuerst einen Rest, der "
        "in keine Runde passt; erneut geklickt, auch einen aus den unteren "
        "30%%  (Strg+R / Strg+N)",
    "↺ click to swap it with a %s from the end "
    "of the list":
        "↺ klicken, um ihn gegen einen %s vom Ende der Liste zu tauschen",
    "↺ click to re-roll a replacement":
        "↺ klicken, um einen Ersatz neu zu würfeln",
    "🔁 Marked for potential replace  "
    "(Ctrl+M to toggle)":
        "🔁 Zum möglichen Austausch markiert  (Strg+M schaltet um)",
    "⚠ File not found on disk:\n%s":
        "⚠ Datei nicht auf der Platte gefunden:\n%s",
    "Is the drive unplugged, or was the file moved or renamed? It cannot play until it is back.":
        "Ist das Laufwerk ausgesteckt, oder wurde die Datei verschoben oder umbenannt? Sie kann erst wieder spielen, wenn sie zurück ist.",
    "Regenerate": "Neu erzeugen",
    "Regenerate Error": "Fehler beim Neuerzeugen",
    "Track length (m:ss)\n"
    "orange = shorter than the configured play length, or 5 s or more\n"
    "of stillness at an edge that the player skips (the cell's own\n"
    "tooltip says which, and how long it really plays)":
        "Titellänge (m:ss)\n"
        "orange = kürzer als die eingestellte Spielzeit, oder 5 s und mehr\n"
        "Stille an einem Rand, die der Player überspringt (der Tooltip der\n"
        "Zelle sagt, was davon, und wie lange er wirklich spielt)",
    "Playlist": "Wiedergabeliste",
    "Wishlist": "Wunschliste",
    "Rating — click a star to set it, the last lit one again to clear it.\n"
    "Kept in the app's database; the MP3 itself is not changed.":
        "Bewertung — ein Klick auf einen Stern setzt sie, ein erneuter Klick\n"
        "auf den letzten leuchtenden löscht sie.\n"
        "Gespeichert in der Datenbank der App; die MP3 selbst bleibt unverändert.",
    "≈  timbral similarity to round anchor\n"
    "    (only shown after running Audio Analysis)\n"
    "[D,C,…]  class tags from MP3 COMM field":
        "≈  Timbre-Ähnlichkeit zum Anker der Runde\n"
        "    (erst nach einer Audio-Analyse sichtbar)\n"
        "[D,C,…]  Klassenangaben aus dem COMM-Feld der MP3",
    "Audio cache/library not available for this search.":
        "Audio-Zwischenspeicher / Bibliothek stehen für diese Suche nicht zur "
        "Verfügung.",
    "Embedding error": "Embedding-Fehler",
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
        "Gauß/KL: die MFCC-Verteilung je Titel (Mittelwert +\n"
        "Kovarianz), verglichen über symmetrisches KL — das Mandel-Ellis-Modell,\n"
        "wie in der alten Java-App. Die sauberste Rangfolge für Klangzwillinge;\n"
        "echte Treffer liegen bei ≳ 80 %.\n"
        "Librosa: schneller, von Hand gebauter Vektor aus Timbre und Rhythmus\n"
        "(Kosinus).\n"
        "MERT: ein vortrainiertes neuronales Musik-Embedding — oft näher am\n"
        "empfundenen „klingt ähnlich“. Braucht:  pip install torch transformers\n"
        "Chroma Cover/Remix: vergleicht MELODIE und Harmonie statt Timbre —\n"
        "findet Remixe und Coverversionen desselben Stücks auch bei anderem\n"
        "Klang, anderer Tonart oder anderem Tempo. Nur mit librosa; den Index\n"
        "einmal bauen wie bei den anderen.\n"
        "Kombiniert (Standard): der Mittelwert, wie weit oben ein Titel bei Gauß/KL,\n"
        "librosa und Chroma steht — die, die alle drei hoch einstufen, kommen\n"
        "zuerst.\n"
        "Kombiniert + MERT: dasselbe, mit MERT als vierter Sicht.",
    "Off: sound-alike tracks (audio timbre).\n"
    "On: tracks that keep appearing in the same old playlists as this one.":
        "Aus: klanglich ähnliche Titel (Audio-Timbre).\n"
        "An: Titel, die immer wieder in denselben alten Wiedergabelisten auftauchen\n"
        "wie dieser.",
    "Replace the duplicate with the selected track (Enter, or double-click a "
    "row)":
        "Das Duplikat durch den gewählten Titel ersetzen (Eingabe oder Doppelklick "
        "auf eine Zeile)",
    "Several copies of a song often exist under slightly different names\n"
    "(e.g. '… DJ Ice', 'jive(43) - Bim Bam', '16 Bim Bam'). When on, only the\n"
    "first copy of each song title is shown.":
        "Oft gibt es von einem Titel mehrere Kopien unter leicht abweichenden\n"
        "Namen (z. B. „… DJ Ice“, „jive(43) - Bim Bam“, „16 Bim Bam“). Wenn an,\n"
        "wird je Titelname nur die erste Kopie gezeigt.",
    "Show only tracks considered instrumental: an explicit 'instr' tag /\n"
    "'(Instr.)' filename marker, a Demucs-measured vocal share (🎙️ Analyze\n"
    "vocals), or the learned audio probability. Unknown tracks count as\n"
    "vocal, so they are hidden while this is on.":
        "Nur Titel zeigen, die als instrumental gelten: ein ausdrückliches\n"
        "„instr“-Tag / die Markierung „(Instr.)“ im Dateinamen, ein von Demucs\n"
        "gemessener Gesangsanteil (🎙️ Gesang analysieren) oder die\n"
        "gelernte Audio-Wahrscheinlichkeit. Unbekannte Titel zählen als\n"
        "gesungen und bleiben deshalb ausgeblendet, solange das an ist.",
    "Space: play / stop the selected track\n"
    "Ctrl + ← / → : seek 30 s back / forward":
        "Leertaste: den gewählten Titel abspielen / stoppen\n"
        "Strg + ← / → : 30 s zurück / vor springen",
    "This track isn't in any of your old playlists yet — nothing to learn "
    "from. Switch the toggle off for sound-alike tracks.":
        "Dieser Titel steht in keiner deiner alten Wiedergabelisten — daraus lässt sich "
        "nichts lernen. Schalte den Schalter aus, um klanglich ähnliche Titel zu "
        "sehen.",
    "🧹  Hide duplicate copies (same song, ignoring DJ / dance / BPM tags)":
        "🧹  Doppelte Kopien ausblenden (derselbe Titel, ohne Rücksicht auf DJ- / "
        "Tanz- / BPM-Angaben)",
    "Clear playlist": "Wiedergabeliste leeren",
    "Clear wishlist": "Wunschliste leeren",
    "Find planned before": "Frühere Planungen finden",
    "A word of the title, the tag title or the file name":
        "Ein Wort aus dem Titel, dem Tag-Titel oder dem Dateinamen",
    "Highlights every row of the list whose dance or genre matches -\n"
    "leave empty to search titles only.":
        "Hebt alle Zeilen der Liste hervor, deren Tanz oder Genre passt –\n"
        "leer lassen, um nur Titel zu suchen.",
    "🔍  No title of “%s” in this list": "🔍  Kein Titel zu „%s“ in dieser Liste",
    "No similar tracks found (audio features may be missing).":
        "Keine ähnlichen Titel gefunden (vielleicht fehlen die Audio-Merkmale).",
    "Select exactly two titles of the same dance to swap them.":
        "Wähle genau zwei Titel desselben Tanzes, um sie zu tauschen.",
    "Swap titles": "Titel tauschen",
    "Already planned": "Schon geplant",
    "Different dance": "Anderer Tanz",
    "Move Error": "Fehler beim Verschieben",
    "Move track": "Titel verschieben",
    "Replace Error": "Fehler beim Ersetzen",
    "Different style": "Andere Sektion",
    "Load playlist": "Wiedergabeliste laden",
    "Name (competition, day, tournament):":
        "Name (Turnier, Tag, Veranstaltung):",
    "New folder": "Neuer Ordner",
    "Remove": "Entfernen",
    "Remove this song from its slot? The slot stays empty.":
        "Diesen Titel von seinem Platz entfernen? Der Platz bleibt frei.",
    "Remove %d songs from their slots? The slots stay empty.":
        "%d Titel von ihren Plätzen entfernen? Die Plätze bleiben frei.",
    "Remove this song from the running order?":
        "Diesen Titel aus dem Ablauf entfernen?",
    "Remove %d songs from the running order?":
        "%d Titel aus dem Ablauf entfernen?",
    "Rename": "Umbenennen",
    "Songs and total play time of the selected playlist\n"
    "(tracks this library doesn't know count, but add no time)":
        "Titel und gesamte Spielzeit der gewählten Wiedergabeliste\n"
        "(Titel, die diese Bibliothek nicht kennt, zählen mit, bringen aber\n"
        "keine Zeit ein)",
    "The playlists filed in the selected folder, one slot each.\n"
    "Drag a slot onto a deck to load that round · double-click it to\n"
    "load it onto the focused deck · right-click to rename, remove or\n"
    "read its tracks.":
        "Die im gewählten Ordner abgelegten Wiedergabelisten, je ein Platz.\n"
        "Ziehe einen Platz auf ein Deck, um diese Runde zu laden · Doppelklick\n"
        "lädt sie auf das fokussierte Deck · Rechtsklick zum Umbenennen,\n"
        "Entfernen oder Einlesen ihrer Titel.",
    "The tracks of the selected playlist, in playing order.\n"
    "▶ or Space previews · drag them onto a deck or the player list ·\n"
    "a double-click opens or 🏷 edits them as ⚙ Settings say.":
        "Die Titel der gewählten Wiedergabeliste, in Spielreihenfolge.\n"
        "▶ oder Leertaste hört vor · ziehe sie auf ein Deck oder die Playerliste ·\n"
        "ein Doppelklick öffnet oder 🏷 bearbeitet sie, wie die ⚙ Einstellungen es sagen.",
    "Your competitions, days and tournaments — folders are labels,\n"
    "the 🎵 entries point at .m3u files wherever they lie.\n"
    "\n"
    "Drop .m3u files or a whole folder in from Explorer · pick a folder\n"
    "to lay its playlists out as slots on the right · drag a slot onto\n"
    "a deck to load the round · double-click it to load it onto the\n"
    "focused deck.":
        "Deine Turniere, Tage und Veranstaltungen — Ordner sind nur Etiketten,\n"
        "die 🎵 Einträge zeigen auf .m3u-Dateien, wo immer sie liegen.\n"
        "\n"
        "Ziehe .m3u-Dateien oder einen ganzen Ordner aus dem Explorer herein ·\n"
        "wähle einen Ordner, um seine Wiedergabelisten rechts als Plätze auszulegen ·\n"
        "ziehe einen Platz auf ein Deck, um die Runde zu laden · Doppelklick\n"
        "lädt sie auf das fokussierte Deck.",
    "📂  (not in a folder)": "📂  (in keinem Ordner)",
    "Party play time, songs at full length with no pause.\n"
    "The count simulates the party generator with your library's\n"
    "track lengths per dance (3.5 min where none are known).":
        "Spielzeit der Party, Titel in voller Länge ohne Pause.\n"
        "Die Zahl bildet den Party-Generator mit den Titellängen deiner\n"
        "Bibliothek je Tanz nach (3,5 min, wo keine bekannt sind).",
    "Per dance: songs to have ready — enough for 9 of 10 generated lists.":
        "Je Tanz: Titel, die bereitliegen sollten — genug für 9 von 10 erzeugten "
        "Listen.",
    "A key given to a pad follows it wherever it is moved and works\n"
    "from any page. Empty = that pad answers to its slot's key.":
        "Eine Taste, die einem Pad gegeben wird, folgt ihm, wohin es auch\n"
        "verschoben wird, und wirkt von jeder Seite aus. Leer = das Pad\n"
        "hört auf die Taste seines Platzes.",
    "Export cartwall": "Cartwall exportieren",
    "Import cartwall": "Cartwall importieren",
    "Pads per page. Making the grid smaller never loses a pad —\n"
    "whatever no longer fits moves to the first free slot.":
        "Pads je Seite. Ein kleineres Raster verliert nie ein Pad —\n"
        "was nicht mehr passt, rückt auf den ersten freien Platz.",
    "Page name:": "Seitenname:",
    "Play this pad over and over until it is stopped —\n"
    "for a background bed under a ceremony.":
        "Dieses Pad immer wieder abspielen, bis es gestoppt wird —\n"
        "für einen Klangteppich unter einer Zeremonie.",
    "Remove page": "Seite entfernen",
    "Rename page": "Seite umbenennen",
    "Snap the wall back into the main window.\n"
    "It returns to the edge it was last docked at.":
        "Die Wand zurück in das Hauptfenster holen.\n"
        "Sie kehrt an den Rand zurück, an dem sie zuletzt angedockt war.",
    "That file is not a cartwall this version can read.":
        "Diese Datei ist keine Cartwall, die diese Version lesen kann.",
    "The key fires whichever pad sits in that slot on the page you are\n"
    "looking at, so the same finger hits the same corner on every page.":
        "Die Taste löst das Pad aus, das auf der gerade sichtbaren Seite\n"
        "an diesem Platz liegt — derselbe Finger trifft so auf jeder Seite\n"
        "dieselbe Ecke.",
    "No pause started — enable auto-advance and have a next song queued.":
        "Keine Pause gestartet — schalte den Autovorlauf ein und sorge für einen "
        "nächsten Titel in der Warteschlange.",
    "⏹ The playing title is no longer in its deck — the music was stopped.":
        "⏹ Der laufende Titel ist nicht mehr in seinem Deck — die Musik wurde "
        "gestoppt.",
    "✏️ Title ended — still loaded for editing; scrub back and ⏯ to listen.":
        "✏️ Titel zu Ende — für das Bearbeiten noch geladen; zurückspulen und ⏯ "
        "zum Anhören.",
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
        "Ein Paso Doble unter diesem Schalter wird nie ausgeblendet und\n"
        "ignoriert die Spielzeit — er wird auf seine choreografierten\n"
        "Höhepunkte getanzt.\n"
        "Die Höhepunkte (Crescendo → dramatischer Einbruch) werden im\n"
        "Hintergrund automatisch erkannt, und die Musik bricht sofort ab,\n"
        "wenn der gewählte (sein abschließender Gong) kommt. Ein Höhepunkt,\n"
        "den die Erkennung nicht festmachen kann, fällt auf die\n"
        "Standardphrasierung zurück (1. ≈ 0:45, 2. ≈ 1:15).\n"
        "\n"
        "Aus ist ein Paso Doble ein gewöhnlicher Titel: die Spielzeit\n"
        "schneidet ihn und die Blende nimmt ihn heraus, wie bei jedem\n"
        "anderen Tanz.",
    "Append the heat number (\"…, Heat 3\") — the couples hear which\n"
    "heat they are about to dance.\n"
    "\n"
    "Only a round grid has heats: a theme list, the warm-up and a free\n"
    "running order are announced without one. Recorded for heats 1-8;\n"
    "beyond that the number is left out.":
        "Die Gruppennummer anhängen („…, Gruppe 3“) — die Paare hören,\n"
        "in welcher Gruppe sie gleich tanzen.\n"
        "\n"
        "Nur ein Rundenraster hat Gruppen: eine Themenliste, das\n"
        "Eintanzen und eine freie Reihenfolge werden ohne angesagt.\n"
        "Aufgenommen für die Gruppen 1-8; darüber hinaus entfällt die\n"
        "Nummer.",
    "Compensate loudness differences between tracks on playback:\n"
    "each song's measured EBU R128 loudness is pulled towards a common\n"
    "target, so quiet old recordings and loud modern masters play at\n"
    "a similar level. Needs 📊 Analyze loudness (⚙ Settings) first.":
        "Lautheitsunterschiede zwischen den Titeln beim Abspielen ausgleichen:\n"
        "die gemessene EBU-R128-Lautheit jedes Titels wird auf ein gemeinsames\n"
        "Ziel gezogen, damit leise alte Aufnahmen und laute moderne Master\n"
        "ähnlich laut spielen. Braucht vorher 📊 Lautheit analysieren\n"
        "(⚙ Einstellungen).",
    "Forget this title's highlights and let 🐂 auto-detection\n"
    "find them again now. Your own marks are lost.":
        "Die Höhepunkte dieses Titels vergessen und die 🐂 automatische\n"
        "Erkennung sie jetzt neu finden lassen. Deine eigenen Marken gehen verloren.",
    "Hold a Paso Doble back this long before the music starts, so the\n"
    "couples reach their position after the dance is called. Applies\n"
    "to every way a PD is started — ▶, a double-click, auto-advance.\n"
    "0 s = start at once, like every other dance.\n"
    "\n"
    "With 🔈 Announce next dance on, the app makes the call and the\n"
    "seconds run from it; off, the hall's announcer does and the wait\n"
    "runs silently — counted down on this panel either way.":
        "Einen Paso Doble so lange zurückhalten, bevor die Musik einsetzt,\n"
        "damit die Paare nach dem Aufruf ihre Position erreichen. Gilt für\n"
        "jeden Weg, einen PD zu starten — ▶, Doppelklick, Autovorlauf.\n"
        "0 s = sofort starten, wie bei jedem anderen Tanz.\n"
        "\n"
        "Mit 🔈 Nächsten Tanz ansagen macht die App den Aufruf und die\n"
        "Sekunden laufen ab ihm; aus macht ihn der Ansager im Saal und die\n"
        "Wartezeit läuft still — heruntergezählt wird sie in beiden Fällen\n"
        "in diesem Bereich.",
    "Keep the screensaver and the display timeout off while music is\n"
    "playing or the presenter screen is open.\n"
    "\n"
    "The system counts idle time from the mouse and the keyboard,\n"
    "never from the speakers — so an hour of music with nobody touching\n"
    "the desk blanks the screen mid-heat, the beamer included. It goes\n"
    "back to its normal timeouts ten minutes after both have ended.":
        "Bildschirmschoner und Display-Abschaltung aushebeln, solange Musik\n"
        "läuft oder der Moderationsbildschirm offen ist.\n"
        "\n"
        "Das System zählt die Leerlaufzeit an Maus und Tastatur, nie an den\n"
        "Lautsprechern — eine Stunde Musik, ohne dass jemand das Pult\n"
        "anfasst, macht also mitten in der Gruppe den Bildschirm dunkel, den\n"
        "Beamer eingeschlossen. Zehn Minuten nachdem beides geendet hat, gelten\n"
        "wieder die normalen Zeiten.",
    "Off: the next song starts the moment the current one ends, with\n"
    "no pause music. The configured time is kept\n"
    "for switching back.\n"
    "\n"
    "Needs ⏭ auto-advance — without it the next song waits for the\n"
    "operator anyway, so there is no gap to fill.":
        "Aus: der nächste Titel beginnt in dem Moment, in dem der laufende\n"
        "endet, ohne Pausenmusik. Die eingestellte Zeit bleibt\n"
        "für das Zurückschalten erhalten.\n"
        "\n"
        "Braucht den ⏭ Autovorlauf — ohne ihn wartet der nächste Titel\n"
        "ohnehin auf den Operator, es gibt also keine Lücke zu füllen.",
    "🔈 The pause is off because the next dance is announced: the\n"
    "call comes with the title and needs no gap. Switch the pause\n"
    "back on to have both.":
        "🔈 Die Pause ist aus, weil der nächste Tanz angesagt wird: Die\n"
        "Ansage kommt mit dem Titel und braucht keine Lücke. Die Pause\n"
        "lässt sich wieder einschalten, dann gilt beides.",
    "Pitch every title to the mean tempo of its dance in the\n"
    "current round, kept inside the TSO range — what a heat is\n"
    "danced to. Wrong for a party, where the next song is a\n"
    "different dance at whatever tempo it was recorded at.":
        "Jeden Titel auf das mittlere Tempo seines Tanzes in der\n"
        "laufenden Runde ziehen, innerhalb des TSO-Bereichs gehalten —\n"
        "so wird eine Gruppe getanzt. Falsch für eine Party, wo der\n"
        "nächste Titel ein anderer Tanz in dem Tempo ist, in dem er\n"
        "aufgenommen wurde.",
    "Open a second, full-screen window showing only the running title\n"
    "with its dance and the next three songs — big and plain, for a\n"
    "beamer or a monitor turned towards the floor. Pick the screen\n"
    "next to it; Esc (or this button) closes it again.":
        "Ein zweites, bildschirmfüllendes Fenster öffnen, das nur den\n"
        "laufenden Titel mit seinem Tanz und die nächsten drei Titel zeigt —\n"
        "groß und schlicht, für einen Beamer oder einen zur Fläche gedrehten\n"
        "Monitor. Den Bildschirm dafür wählst du daneben; Esc (oder dieser\n"
        "Knopf) schließt es wieder.",
    "Pause the music and suspend the highlight stop, so the whole Paso\n"
    "Doble is reachable while you set its marks: scrub to a crash, ⏯ to\n"
    "listen, hit 🎯, delete a wrong mark with its ✕. Marking within 3 s\n"
    "of an existing mark moves that one instead of adding a fourth.\n"
    "\n"
    "Leaving edit mode arms the stop again and PAUSES at it the next\n"
    "time it's reached, so you can hear whether the mark sits right.":
        "Die Musik anhalten und den Höhepunkt-Stopp aussetzen, damit der\n"
        "ganze Paso Doble erreichbar ist, während du seine Marken setzt:\n"
        "zu einem Schlag spulen, ⏯ zum Anhören, 🎯 drücken, eine falsche\n"
        "Marke mit ihrem ✕ löschen. Eine Marke innerhalb von 3 s zu einer\n"
        "bestehenden verschiebt diese, statt eine vierte anzulegen.\n"
        "\n"
        "Das Verlassen des Bearbeitungsmodus schärft den Stopp wieder und\n"
        "HÄLT beim nächsten Erreichen dort an, damit du hören kannst, ob die\n"
        "Marke richtig sitzt.",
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
        "Den Bereich mit einem Griff zurück auf die Turnierwerte stellen:\n"
        "die eingestellte Spielzeit, keine Pause zwischen den Titeln, kein\n"
        "Autovorlauf und keine gesprochene Ansage — die Einstellungen, mit\n"
        "denen eine Gruppe gefahren wird.\n"
        "\n"
        "Leuchtet golden, solange der Bereich auf diesen Werten steht, so wie\n"
        "🎉 während einer Party violett leuchtet. Schaltet das Set 🎉 Party\n"
        "aus. Was es genau setzt, kannst du ändern: ⚙ Einstellungen →\n"
        "🎛 Abspiel-Sets.\n"
        "\n"
        "Leuchtet es, schaltet ein Klick es wieder aus: die Liste kehrt\n"
        "zu den Werten zurück, die sie vor dem Set hatte.",
    "Say the next dance out loud shortly before the pause ends\n"
    "(\"Nächster Tanz: Langsamer Walzer\"). Without a pause the dance\n"
    "is named as the title starts instead (\"Langsamer Walzer\") —\n"
    "over the first bars or before them, as ⚙ Settings → ▶ Player\n"
    "has it.":
        "Den nächsten Tanz kurz vor Ende der Pause ansagen\n"
        "(„Nächster Tanz: Langsamer Walzer“). Ohne Pause wird der Tanz\n"
        "stattdessen beim Start des Titels genannt („Langsamer Walzer“) —\n"
        "über den ersten Takten oder davor, wie es unter ⚙ Einstellungen →\n"
        "▶ Player eingestellt ist.",
    "The dance is named while the music is already running, ducked\n"
    "under the voice — the hall hears both at once and the title\n"
    "loses none of its first bars.\n\n"
    "Applies where a title names its dance as it starts: 🔈 Announce\n"
    "next dance on, and no pause between songs (a pause has a gap of\n"
    "its own for the call).":
        "Der Tanz wird genannt, während die Musik schon läuft — sie wird\n"
        "unter der Stimme leiser. Der Saal hört beides zugleich, und dem\n"
        "Titel fehlt kein einziger Takt.\n\n"
        "Gilt, wo ein Titel seinen Tanz beim Start nennt: 🔈 Nächsten Tanz\n"
        "ansagen an und keine Pause zwischen den Titeln (eine Pause hat\n"
        "ihre eigene Lücke für die Ansage).",
    "The dance is called into silence and the music follows when the\n"
    "voice is done — the hall hears WHICH dance before it starts, at\n"
    "the cost of a second or two of quiet.\n\n"
    "Applies where a title names its dance as it starts: 🔈 Announce\n"
    "next dance on, and no pause between songs (a pause has a gap of\n"
    "its own for the call).":
        "Der Tanz wird in die Stille angesagt, die Musik folgt, sobald die\n"
        "Stimme fertig ist — der Saal hört, WELCHER Tanz kommt, bevor er\n"
        "beginnt, um den Preis von ein, zwei Sekunden Ruhe.\n\n"
        "Gilt, wo ein Titel seinen Tanz beim Start nennt: 🔈 Nächsten Tanz\n"
        "ansagen an und keine Pause zwischen den Titeln (eine Pause hat\n"
        "ihre eigene Lücke für die Ansage).",
    "Show a cover picture next to the title on the player.\n"
    "The playlist's own image is used when it has one (an #EXTIMG line\n"
    "in the .m3u or a cover file beside it), otherwise the track's\n"
    "embedded artwork, otherwise a plain ♪ tile.":
        "Ein Coverbild neben dem Titel auf dem Player zeigen.\n"
        "Benutzt wird das eigene Bild der Wiedergabeliste, wenn sie eines hat\n"
        "(eine #EXTIMG-Zeile in der .m3u oder eine Cover-Datei daneben),\n"
        "sonst das im Titel eingebettete Bild, sonst eine schlichte\n"
        "♪-Kachel.",
    "Speak a sample announcement now — check voice and level\n"
    "before the round, not during it.":
        "Jetzt eine Beispielansage sprechen — Stimme und Pegel vor der\n"
        "Runde prüfen, nicht währenddessen.",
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
        "Die Turniereinstellungen mit einem Griff auf Party-Betrieb umstellen:\n"
        "jeden Titel in voller Länge, Autovorlauf zum nächsten, keine Pause\n"
        "(also keine Pausenmusik) dazwischen und keine gesprochene Ansage.\n"
        "\n"
        "Wird von selbst angewandt, sobald du aus der Liste 🤸 Eintanzen /\n"
        "Party spielst, und zurückgeschaltet, wenn ein Turnierdeck übernimmt —\n"
        "ein Hinweis sagt in beiden Fällen, was sich geändert hat. Was es genau\n"
        "setzt, kannst du ändern: ⚙ Einstellungen → 🎛 Abspiel-Sets.\n"
        "\n"
        "Leuchtet es, schaltet ein Klick es wieder aus: die Liste kehrt\n"
        "zu den Werten zurück, die sie vor dem Set hatte.",
    "Default (black)": "Default (schwarz)",
    "The colours of the presenter screen. 'Default' is the black hall\n"
    "display; 'Light' is creme paper with warm brown type and rose\n"
    "gold for the next dance — made for a lit room, where black on a\n"
    "beamer is just a grey rectangle. Applies straight away.":
        "Die Farben des Moderationsbildschirms. „Default“ ist die schwarze\n"
        "Saalanzeige; „Light“ ist cremefarbenes Papier mit warmbrauner\n"
        "Schrift und Roségold für den nächsten Tanz — gemacht für einen\n"
        "beleuchteten Raum, in dem Schwarz auf einem Beamer nur ein graues\n"
        "Rechteck ist. Wirkt sofort.",
    "The evening's running order — when dinner is, when the opening\n"
    "dance is — as a second page on the presenter screen.\n"
    "\n"
    "Type it here; on the screen itself, T (or its 🕒 button) switches\n"
    "to it, and it can fade between the two pages by itself.":
        "Der Ablauf des Abends — wann das Essen ist, wann der Eröffnungstanz\n"
        "ist — als zweite Seite auf dem Moderationsbildschirm.\n"
        "\n"
        "Hier wird er eingetippt; auf dem Bildschirm selbst schaltet T (oder\n"
        "sein 🕒 Knopf) dorthin um, und er kann auch von allein zwischen den\n"
        "beiden Seiten überblenden.",
    "There is one player for every deck, so leaving a title to hear\n"
    "another one loses your place in it. On: the spot a title stopped\n"
    "at is kept and it starts there again — marked by a tick on the\n"
    "seek bar and by ↩ mm:ss on its row.\n"
    "\n"
    "A title played to its end keeps no mark, and the marks are\n"
    "forgotten when the app closes.":
        "Es gibt einen Player je Deck, wer einen Titel verlässt, um einen\n"
        "anderen zu hören, verliert also seine Stelle darin. An: die Stelle,\n"
        "an der ein Titel gestoppt wurde, bleibt erhalten und er beginnt dort\n"
        "wieder — markiert durch einen Strich auf dem Spulbalken und durch\n"
        "↩ mm:ss in seiner Zeile.\n"
        "\n"
        "Ein bis zum Ende gespielter Titel behält keine Marke, und die Marken\n"
        "gehen verloren, wenn die App schließt.",
    "Time for the couples to change / catch breath before the next song":
        "Zeit für die Paare zum Wechseln / Durchatmen vor dem nächsten Titel",
    "Volume ramps to 0 over the last N seconds,\n"
    "in steps of half a second":
        "Die Lautstärke fällt über die letzten N Sekunden auf 0,\n"
        "in Schritten von einer halben Sekunde",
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
        "Wenn ein Titel endet (Ausblende oder natürliches Ende), die\n"
        "eingestellte Zeit pausieren und dann die nächste Titelzeile des\n"
        "Decks spielen — so läuft eine ganze Runde ohne Zutun durch. Hält\n"
        "am Ende der Runde (🏁) an — die nächste Runde wird von Hand\n"
        "gestartet.\n"
        "\n"
        "Beim Ausschalten hält auch 🔈 Nächsten Tanz ansagen an: Es soll\n"
        "kein Tanz angesagt werden, den dann nichts spielt. Beim Wieder-\n"
        "einschalten kehrt die vorherige Ansage zurück.\n"
        "\n"
        "Jede Wiedergabeliste behält ihre eigene Antwort: Dies ist die der\n"
        "zuletzt angeklickten Liste, dieselbe wie ⏭/✋ unter dem Deck.",
    # No entry for "⏭  Auto": Auto is the German word here too, and the
    # toggle sits on a deck header where "Automatik" was simply longer.
    # A "⏭  Auto": "⏭  Auto" line would be the obvious way to say that and
    # is the one thing forbidden — test_no_entry_translates_to_itself. An
    # absent key falls through to the English, which is what is wanted.
    "✋  Manual": "✋  Manuell",
    "Auto: a finished song is followed by the next row of the deck, so\n"
    "a whole round runs hands-free.\n"
    "Manual: every song is started by the operator, and 🔈 Announce\n"
    "next dance stops with it — back on Auto it returns.\n"
    "\n"
    "This playlist's own answer, remembered for it: the party list can\n"
    "run hands-free while the round next to it is started by hand.\n"
    "⏭ Auto-advance on the play panel is the same answer while this\n"
    "list is the one last clicked.":
        "Automatik: Auf einen fertigen Titel folgt die nächste Zeile des\n"
        "Decks, so läuft eine ganze Runde ohne Zutun.\n"
        "Manuell: Jeder Titel wird von Hand gestartet, und 🔈 Nächsten\n"
        "Tanz ansagen hält mit an — zurück auf Automatik kommt es wieder.\n"
        "\n"
        "Die eigene Antwort dieser Wiedergabeliste, für sie gemerkt: Die\n"
        "Party-Liste kann ohne Zutun laufen, während die Runde daneben\n"
        "von Hand gestartet wird. ⏭ Automatisch zum nächsten Titel auf\n"
        "dem Spiel-Panel ist dieselbe Antwort, solange diese Liste die\n"
        "zuletzt angeklickte ist.",
    "Manual: every song is started by the operator, and 🔈 Announce\n"
    "next dance is off with it.\n"
    "Auto: a finished song is followed by the next row of the deck, so\n"
    "a whole round runs hands-free — and the announcement returns.\n"
    "\n"
    "This playlist's own answer, remembered for it: the party list can\n"
    "run hands-free while the round next to it is started by hand.\n"
    "⏭ Auto-advance on the play panel is the same answer while this\n"
    "list is the one last clicked.":
        "Manuell: Jeder Titel wird von Hand gestartet, und 🔈 Nächsten\n"
        "Tanz ansagen ist mit aus.\n"
        "Automatik: Auf einen fertigen Titel folgt die nächste Zeile des\n"
        "Decks, so läuft eine ganze Runde ohne Zutun — und die Ansage\n"
        "kommt wieder.\n"
        "\n"
        "Die eigene Antwort dieser Wiedergabeliste, für sie gemerkt: Die\n"
        "Party-Liste kann ohne Zutun laufen, während die Runde daneben\n"
        "von Hand gestartet wird. ⏭ Automatisch zum nächsten Titel auf\n"
        "dem Spiel-Panel ist dieselbe Antwort, solange diese Liste die\n"
        "zuletzt angeklickte ist.",
    "When the LAST title of the list has finished, carry on with its\n"
    "first one instead of stopping — so a party keeps its music going\n"
    "without anybody at the desk.\n"
    "\n"
    "The 🏁 end of a round is untouched: that one happens between\n"
    "rounds, and still waits for the operator.\n"
    "\n"
    "Needs ⏭ auto-advance.":
        "Wenn der LETZTE Titel der Liste zu Ende ist, mit ihrem ersten\n"
        "weitermachen, statt zu stoppen — so bleibt auf einer Party die\n"
        "Musik in Gang, ohne dass jemand am Pult steht.\n"
        "\n"
        "Das 🏁 Ende einer Runde bleibt unangetastet: das liegt zwischen\n"
        "den Runden und wartet weiterhin auf den Operator.\n"
        "\n"
        "Braucht den ⏭ Autovorlauf.",
    "Which highlight ends the Paso Doble — usually the 2nd,\n"
    "in rare cases the 3rd.":
        "Welcher Höhepunkt den Paso Doble beendet — meist der 2.,\n"
        "in seltenen Fällen der 3.",
    "Which monitor the presenter screen fills. Same screen as the app\n"
    "is fine too — double-click the presenter window to shrink it back\n"
    "out of full screen.":
        "Welchen Monitor der Moderationsbildschirm füllt. Derselbe Bildschirm\n"
        "wie die App geht auch — ein Doppelklick auf das Moderationsfenster\n"
        "holt es wieder aus dem Vollbild heraus.",
    "Which recorded voice announces the dance. “Mixed” alternates them\n"
    "— she, he, she, he — so an evening doesn't run on a single voice.\n"
    "\n"
    "A dance that was never recorded is not announced.":
        "Welche aufgenommene Stimme den Tanz ansagt. „Gemischt“ wechselt sie\n"
        "ab — sie, er, sie, er — damit ein Abend nicht auf einer einzigen\n"
        "Stimme läuft.\n"
        "\n"
        "Ein Tanz, der nie aufgenommen wurde, wird nicht angesagt.",
    "While a Paso Doble plays, click exactly when a highlight (the\n"
    "dramatic gong / drop) hits to teach its position. Click again at\n"
    "the 2nd / 3rd highlight. Manually learned highlights are flagged\n"
    "in the database and are never overwritten by 🐂 auto-detection.":
        "Klicke, während ein Paso Doble läuft, genau dann, wenn ein Höhepunkt\n"
        "(der dramatische Gong / Einbruch) kommt, um seine Position zu lernen.\n"
        "Beim 2. / 3. Höhepunkt erneut klicken. Von Hand gelernte Höhepunkte\n"
        "werden in der Datenbank markiert und nie von der 🐂 automatischen\n"
        "Erkennung überschrieben.",
    "Adjusted play length (timed play / Paso Doble highlight stop)\n"
    "next to the track's full length":
        "Angepasste Spielzeit (getaktetes Spielen / Höhepunkt-Stopp beim\n"
        "Paso Doble) neben der vollen Länge des Titels",
    "Auto-equalize the heat tempo (toggle):\n"
    "while on, every title is pitched to the average tempo of its\n"
    "dance in this round, kept inside the TSO range (e.g. a Rumba\n"
    "at 23 → T24, a Paso Doble at 57 → T58).":
        "Das Tempo der Gruppe automatisch angleichen (Schalter):\n"
        "solange an, wird jeder Titel auf das mittlere Tempo seines Tanzes\n"
        "in dieser Runde gezogen, innerhalb des TSO-Bereichs gehalten\n"
        "(z. B. eine Rumba bei 23 → T24, ein Paso Doble bei 57 → T58).",
    "Disable preview player  (re-enable in Settings)":
        "Vorhör-Player abschalten  (in den Einstellungen wieder einschaltbar)",
    "Endless repeat of THIS title (toggle):\n"
    "while on, the running title starts again every time it ends —\n"
    "for the moment the floor is still full or the speech runs long.\n"
    "\n"
    "It holds the evening on one title, so it beats the 🏁 end of a\n"
    "round and works with ⏭ auto-advance off too. Switch it off and\n"
    "the list carries on where it stands.":
        "Endlose Wiederholung DIESES Titels (Schalter):\n"
        "solange an, beginnt der laufende Titel jedes Mal neu, wenn er endet —\n"
        "für den Moment, in dem die Fläche noch voll ist oder die Rede länger\n"
        "dauert.\n"
        "\n"
        "Er hält den Abend auf einem Titel, schlägt damit das 🏁 Ende einer\n"
        "Runde und wirkt auch bei ausgeschaltetem ⏭ Autovorlauf. Schalte ihn\n"
        "aus, und die Liste läuft weiter, wo sie steht.",
    "Next dance": "Nächster Tanz",
    "Cut the pause short and go to the next dance. Its announcement\n"
    "still plays first; the pause music fades out, like ⏭.":
        "Die Pause abkürzen und zum nächsten Tanz. Seine Ansage kommt\n"
        "trotzdem vorher; die Pausenmusik wird ausgeblendet, wie bei ⏭.",
    "Extend the auto-advance pause (add another pause length) —\n"
    "use it when the heat change is taking longer than planned.":
        "Die Pause des Autovorlaufs verlängern (eine weitere Pausenlänge\n"
        "anhängen) — für den Fall, dass der Gruppenwechsel länger dauert\n"
        "als geplant.",
    "Fade the music out and HOLD it there (over the fade time).\n"
    "Nothing ends and nothing advances — ⏯ resumes at exactly the\n"
    "spot it went quiet. For an announcement or an incident on the floor.\n"
    "The 🎶 background pads come back up meanwhile.":
        "Die Musik ausblenden und dort HALTEN (über die Blendzeit).\n"
        "Nichts endet und nichts rückt vor — ⏯ setzt genau an der Stelle\n"
        "wieder ein, an der es still wurde. Für eine Durchsage oder einen\n"
        "Zwischenfall auf der Fläche.\n"
        "Die 🎶 Hintergrund-Pads kommen währenddessen wieder hoch.",
    "Fade this song out now (over the configured fade time), then end it\n"
    "— for a quick, clean finish on the floor.":
        "Diesen Titel jetzt ausblenden (über die eingestellte Blendzeit) und\n"
        "dann beenden — für einen schnellen, sauberen Schluss auf der\n"
        "Fläche.",
    "Go to the pause music — fade this song out (over the configured\n"
    "fade time), then start the between-songs pause (e.g. the dancers\n"
    "are already leaving).":
        "Zur Pausenmusik — diesen Titel ausblenden (über die eingestellte\n"
        "Blendzeit) und dann die Pause zwischen den Titeln starten (z. B.\n"
        "weil die Tänzer die Fläche schon verlassen).",
    "Tap along to the beat to measure this track's live tempo by hand,\n"
    "against a target for its dance (Sollwert) — display only, does not\n"
    "touch the fader.":
        "Im Takt mitklicken, um das Tempo dieses Titels von Hand zu messen,\n"
        "gegen einen Sollwert für seinen Tanz — nur Anzeige, der Fader wird\n"
        "nicht angefasst.",
    "Tempo −16 % … +16 % without changing the pitch (time stretch) —\n"
    "e.g. to pull a track onto the takt the tournament needs.\n"
    "Stays set across tracks; a double-click on the fader (or the\n"
    "button below) resets it.":
        "Tempo −16 % … +16 % ohne Änderung der Tonhöhe (Zeitdehnung) —\n"
        "z. B. um einen Titel auf den Takt zu ziehen, den das Turnier braucht.\n"
        "Bleibt über die Titel hinweg gesetzt; ein Doppelklick auf den Fader\n"
        "(oder der Knopf darunter) stellt ihn zurück.",
    "📌 Pin the tempo: the fader stays where you left it when the next\n"
    "title starts.\n"
    "Off: every new title begins at ±0 %.\n"
    "Switching TSO on takes the pin off — TSO pitches each title itself.":
        "📌 Das Tempo festnageln: der Fader bleibt, wo du ihn gelassen hast,\n"
        "wenn der nächste Titel beginnt.\n"
        "Aus: jeder neue Titel beginnt bei ±0 %.\n"
        "TSO einzuschalten nimmt die Nadel heraus — TSO zieht jeden Titel\n"
        "selbst.",
    "Off, the running order goes by this machine's clock.\n"
    "\n"
    "On, it goes by the time you set here — from the moment you save,\n"
    "and running on from there. An evening half an hour behind stays\n"
    "half an hour behind; the screen does not stand still.\n"
    "\n"
    "This is not saved with the programme: the next start of the app\n"
    "is back on the machine's clock.":
        "Aus richtet sich der Ablauf nach der Uhr dieses Rechners.\n"
        "\n"
        "An richtet er sich nach der Zeit, die du hier setzt — ab dem\n"
        "Moment des Speicherns, und von dort weiterlaufend. Ein Abend, der\n"
        "eine halbe Stunde hinterherhinkt, bleibt eine halbe Stunde hinten;\n"
        "der Bildschirm steht nicht still.\n"
        "\n"
        "Das wird nicht mit dem Programm gespeichert: beim nächsten Start\n"
        "der App gilt wieder die Uhr des Rechners.",
    "Off, the screen stays on whichever page you picked (T on the\n"
    "presenter screen, or its 🕒 button, switches by hand).\n"
    "\n"
    "On, it fades from one to the other by itself — so the hall sees\n"
    "both without anybody at the desk touching anything.":
        "Aus bleibt der Bildschirm auf der Seite, die du gewählt hast\n"
        "(T auf dem Moderationsbildschirm oder sein 🕒 Knopf schaltet von\n"
        "Hand um).\n"
        "\n"
        "An blendet er von selbst von der einen zur anderen — so sieht der\n"
        "Saal beide, ohne dass jemand am Pult etwas anfasst.",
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
        "Was der Moderationsbildschirm auf seiner zweiten Seite zeigt — den\n"
        "Ablauf des Abends. Die Zeile, die die Uhr erreicht hat, wird\n"
        "hervorgehoben, die davor werden ausgegraut.\n"
        "\n"
        "Eine Zeit darf alles sein, was du auf ein Programm schreiben würdest;\n"
        "nur echte Uhrzeiten (20:30, 20.30) nehmen an der Hervorhebung teil.\n"
        "\n"
        "„Bis“ ist freiwillig und lässt einen Punkt einen anderen umschließen:\n"
        "gib der Party 19:00–01:00 und dem Eröffnungstanz 19:30–19:50, und\n"
        "wenn der Tanz vorbei ist, springt die Hervorhebung zurück auf die\n"
        "Party. Entweder eine Endzeit (01:00) oder eine Länge in Minuten (20).",
    # ── The chrome the hook could not reach before ───────────────────────────
    "Dance": "Tanz",
    "Title": "Titel",
    "📋  Path copied to clipboard": "📋  Pfad in die Zwischenablage kopiert",
    "Artist": "Interpret",
    "🏷 MP3 tag": "🏷 MP3-Tag",
    "🔬 Measured": "🔬 Gemessen",
    "🔀  Shared between playlists": "🔀  In mehreren Wiedergabelisten",
    "Action": "Aktion",
    "“%s” is playing or was changed while the model was working, and "
    "no deck is free.\n\nReplace its list with the new one?":
        "„%s“ läuft oder wurde geändert, während das Modell gearbeitet hat, und "
        "kein Deck ist frei.\n\nDie Liste durch die neue ersetzen?",
    "The list was not used — the decks were left alone.":
        "Die Liste wurde nicht verwendet — die Decks blieben unverändert.",
    "Nothing usable — the decks were left alone.":
        "Nichts Verwertbares — die Decks blieben unverändert.",
    "Issue(s)": "Probleme",
    "Remove song": "Titel entfernen",
    "Remove dance": "Tanz entfernen",
    " tracks": " Titel",
    "In your own words — what this list is for (optional):":
        "In eigenen Worten — wofür diese Liste gedacht ist (optional):",
    "Rules the model has to follow:":
        "Regeln, an die sich das Modell halten muss:",
    "Claude login:": "Claude-Anmeldung:",
    "📝  Details copied to clipboard":
        "📝  Details in die Zwischenablage kopiert",
    "Mode:": "Modus:",
    "Favorites": "Favoriten",
    "Theme": "Thema",
    "Past Competitions": "Frühere Turniere",
    "Draw tracks from:": "Titel nehmen aus:",
    "Dance Style:": "Tanzart:",
    "Age Class:": "Altersgruppe:",
    "Start Class:": "Startklasse:",
    "Dances:": "Tänze:",
    "Heats per round  (e.g. 6-3-2-1):": "Gruppen pro Runde  (z. B. 6-3-2-1):",
    "Paste competition schedule:": "Turnierplan einfügen:",
    "Competition:": "Turnier:",
    "Seeds the grid from songs you played at this\n"
    "class before (matching per-class M3U files).":
        "Füllt das Raster mit Titeln, die du in dieser\n"
        "Klasse schon gespielt hast (passende M3U-Dateien je Klasse).",
    "Theme:": "Thema:",
    "Number of tracks:": "Anzahl Titel:",
    "Themes use ID3 year tags + themes.json overrides.\n"
    "Decade themes need year data in your MP3s.":
        "Themen nutzen ID3-Jahresangaben und Überschreibungen in themes.json.\n"
        "Jahrzehnt-Themen brauchen Jahresangaben in deinen MP3s.",
    "⏱  Too short — at or below:": "⏱  Zu kurz — bei oder unter:",
    "The cut must cover the 1:30–1:45 TSO play time; default 1:45.":
        "Der Schnitt muss die TSO-Spielzeit von 1:30–1:45 abdecken; Standard 1:45.",
    "⏳  Too long — above:": "⏳  Zu lang — über:",
    "Only flagged when the ⏳ checkbox in the Music-check window is on "
    "(Practice playlists); default 4:00.":
        "Wird nur gemeldet, wenn im Musik-Check-Fenster das Häkchen ⏳ gesetzt ist "
        "(Eintanzen-Wiedergabelisten); Standard 4:00.",
    "⚡  Tempo mismatch — deviation above:":
        "⚡  Tempo weicht ab — Abweichung über:",
    "Measured tempo vs the filename label (detector ×2, ×3, ×1.5 … slips are "
    "excused first); default 10 %.":
        "Gemessenes Tempo gegen die Angabe im Dateinamen (Ausrutscher des "
        "Detektors um ×2, ×3, ×1,5 … werden vorher verziehen); Standard 10 %.",
    "🔇  Hiss — noise floor above:": "🔇  Rauschen — Grundrauschen über:",
    "How quiet a track must get somewhere. A clean file reaches its lead-in "
    "silence, a tape rip never gets below its own hiss; default −50 dB. Only "
    "flagged when the 🔇 checkbox in the Music-check window is on.":
        "Wie leise ein Titel irgendwo werden muss. Eine saubere Datei erreicht "
        "ihre Stille vor dem Einsatz, ein Bandmitschnitt kommt nie unter sein "
        "eigenes Rauschen; Standard −50 dB. Wird nur gemeldet, wenn im "
        "Musik-Check-Fenster das Häkchen 🔇 gesetzt ist.",
    "📄 File name": "📄 Dateiname",
    "Source": "Quelle",
    "Speed": "Tempo",
    "— (no BPM tag)": "— (kein BPM-Tag)",
    "— (not measured)": "— (nicht gemessen)",
    "🔁  Doubled inside one playlist": "🔁  Doppelt in einer Wiedergabeliste",
    "File": "Datei",
    "📌  Reference base (single .m3u)": "📌  Referenz-Basis (eine .m3u)",
    "🎯  Tournament files (compared against)":
        "🎯  Turnierdateien (dagegen wird verglichen)",
    "🔁  Doubled inside a playlist": "🔁  Doppelt in einer Wiedergabeliste",
    "Added": "Hinzugefügt",
    "Last": "Zuletzt",
    "Build all caches — librosa…": "Alle Caches aufbauen — librosa…",
    "Analyzing audio (timbre)…": "Audio wird analysiert (Timbre)…",
    "Audio analysis": "Audio-Analyse",
    "Measuring loudness (EBU R128)…": "Lautheit wird gemessen (EBU R128)…",
    "Loudness analysis": "Lautheits-Analyse",
    "Probing silent stretches…": "Stille Passagen werden geprüft…",
    "Silence probe": "Stille-Prüfung",
    "Separating vocals (Demucs)…": "Gesang wird getrennt (Demucs)…",
    "Vocal separation": "Gesangstrennung",
    "Detecting Paso Doble highlights…":
        "Paso-Doble-Höhepunkte werden erkannt…",
    "PD highlight detection": "PD-Höhepunkt-Erkennung",
    "✅  No other open playlist to compare against":
        "✅  Keine andere offene Wiedergabeliste zum Vergleichen",
    "✅  Nothing here is in another open playlist":
        "✅  Nichts davon steht in einer anderen offenen Wiedergabeliste",
    "Remove duplicates": "Doppelte entfernen",
    "🌐  Whole repository — every file under your music repo (global search).\n"
    "🎯  Favorites library — just your tanzcds folder.\n"
    "➕  Both — the repository and the favorites library.":
        "🌐  Ganzes Repository — jede Datei unter deinem Musik-Repo (globale "
        "Suche).\n"
        "🎯  Favoriten-Bibliothek — nur dein tanzcds-Ordner.\n"
        "➕  Beides — das Repository und die Favoriten-Bibliothek.",
    "Standard dances": "Standardtänze",
    "Latin dances": "Lateintänze",
    "Interleave short social-dance rounds — needs those tracks in your library.":
        "Kurze Modetanz-Runden dazwischenschieben — braucht diese Titel in deiner "
        "Bibliothek.",
    "No Paso Doble": "Kein Paso Doble",
    # 🤸 party round order
    "Dances come in rounds; the round order below sets which and how long (not competition rounds).":
        "Die Tänze kommen in Runden; die Rundenfolge unten legt fest, welche und wie lang (keine Turnierrunden).",
    "Round order:":
        "Rundenfolge:",
    "Latin %s":
        "Latein %s",
    "Social %s":
        "Modetanz %s",
    "%s Latin":
        "%s Latein",
    "%s social":
        "%s Modetänze",
    "Latin":
        "Latein",
    "Social":
        "Modetanz",
    "+ Add round":
        "+ Runde hinzufügen",
    "Add a round at the end; drag it where it belongs.":
        "Fügt am Ende eine Runde an; zieh sie dorthin, wo sie hingehört.",
    "Drag to move this round.":
        "Ziehen, um diese Runde zu verschieben.",
    "Titles in this round.":
        "Titel in dieser Runde.",
    "Remove this round.":
        "Diese Runde entfernen.",
    "A ready-made order; it sets the rounds below.":
        "Eine fertige Folge; sie stellt die Runden darunter ein.",
    "The rounds, repeated to the end of the list (drag a round to move it):":
        "Die Runden, wiederholt bis zum Ende der Liste (zum Verschieben eine Runde ziehen):",
    "Save as preset":
        "Als Vorgabe speichern",
    "Keep the rounds below in the list.":
        "Behält die Runden darunter in der Liste.",
    "Take your own preset out of the list.":
        "Nimmt deine eigene Vorgabe aus der Liste.",
    "🧒 Kids: all":
        "🧒 Kinder: alle",
    "✅ Fine for kids":
        "✅ Für Kinder geeignet",
    "🚫 Not for kids":
        "🚫 Nicht für Kinder",
    'By the kid flag: your own flag first, else the lyrics analysis.\nFine needs your ✅ or the whole song heard without a hit;\nmaybe is a mild word, or the word lists and the AI check disagree;\na title nobody analysed shows only under 🧒 Kids: all.':
        'Nach dem Kinder-Kennzeichen: zuerst dein eigenes, sonst die Liedtext-Analyse.\n„Für Kinder geeignet“ zeigt nur Titel mit deinem ✅ oder ganz ohne Treffer gehörte;\n„Vielleicht“ heißt ein mildes Wort, oder Wortlisten und KI-Prüfung sind sich uneins;\nein nie analysierter Titel erscheint nur unter 🧒 Kinder: alle.',
    '🟡 Maybe for kids':
        '🟡 Vielleicht für Kinder',
    "1 social":
        "1 Modetanz",
    "📤  Export database…":
        "📤  Datenbank exportieren…",
    "📤 Export database":
        "📤 Datenbank exportieren",
    "Exporting the database…":
        "Datenbank wird exportiert…",
    "The export did not run:":
        "Der Export ist nicht gelaufen:",
    "again from the start":
        "wieder von vorn",
    "Round order: %s":
        "Rundenfolge: %s",
    "“%s” is not a block like S3, L3 or M1-2":
        "„%s“ ist kein Block wie S3, L3 oder M1-2",
    "“%s”: only a social block may be 1-2":
        "„%s“: nur ein Modetanz-Block darf 1-2 sein",
    "“%s”: 1 to %d titles":
        "„%s“: 1 bis %d Titel",
    "needs at least one Standard (S) or Latin (L) block":
        "braucht mindestens einen Standard- (S) oder Latein-Block (L)",
    "all Standard rounds hold the same number of titles, and so do all Latin rounds":
        "alle Standardrunden haben gleich viele Titel, ebenso alle Lateinrunden",
    "Standard and Latin rounds take turns":
        "Standard- und Lateinrunden wechseln sich ab",
    "Late Wiener Walzer (hold back early / not back-to-back)":
        "Wiener Walzer spät (früh zurückhalten / nicht direkt hintereinander)",
    "Late Paso Doble (not in the first ~40 songs)":
        "Paso Doble spät (nicht in den ersten ~40 Titeln)",
    "Failed — nothing was changed.":
        "Fehlgeschlagen — es wurde nichts geändert.",
    "♻️  Restoring your last session…":
        "♻️  Letzte Sitzung wird wiederhergestellt…",
    "Indexing whole repository…": "Ganzes Repository wird indiziert…",
    "Build / refresh librosa audio index":
        "librosa-Audioindex aufbauen / auffrischen",
    "Scanning repository…": "Repository wird durchsucht…",
    "Cleaning up database…": "Datenbank wird aufgeräumt…",
    "Re-learning playlist popularity…":
        "Wiedergabelisten-Beliebtheit wird neu gelernt…",
    "Loading repository from cache…": "Repository wird aus dem Cache geladen…",
    "🔊 Audio backend": "🔊 Audio-Backend",
    "The audio backend is chosen when the app starts, so the new one takes "
    "over after a restart.\n"
    "\n"
    "Restart now?":
        "Das Audio-Backend wird beim Start der App gewählt, das neue greift also "
        "erst nach einem Neustart.\n"
        "\n"
        "Jetzt neu starten?",
    "The theme, the accent colour and the language are applied while the app "
    "starts, so they take over after a restart.\n"
    "\n"
    "Restart now?":
        "Das Erscheinungsbild, die Akzentfarbe und die Sprache werden beim Start "
        "der App angewendet, sie greifen also erst nach einem Neustart.\n"
        "\n"
        "Jetzt neu starten?",
    "📂  Nothing new — all tracks already in the wishlist":
        "📂  Nichts Neues — alle Titel stehen schon auf der Wunschliste",
    "Length": "Länge",
    "Drag <b>.m3u playlists</b> (or audio files) here to check their tracks "
    "for the same issues — tempo label vs measured, TSO takt range, play "
    "length — plus the playlists' round structure (heat tempo spread).":
        "Ziehe <b>.m3u-Wiedergabelisten</b> (oder Audiodateien) hierher, um ihre Titel "
        "auf dieselben Probleme zu prüfen — Tempoangabe gegen Messung, "
        "TSO-Taktbereich, Spiellänge — dazu den Rundenaufbau der Wiedergabelisten "
        "(Tempospanne je Gruppe).",
    "Drag <b>.m3u playlists</b> here to check their track paths against the "
    "<b>search folders</b> (Settings). Broken references <b>and valid paths on "
    "a different root</b> (e.g. C:) that can be re-rooted there are listed per "
    "playlist; <b>🧭 Fix &amp; overwrite</b> rewrites those path lines <b>in "
    "place</b> — only the file path changes, every #EXTINF / comment line is "
    "kept exactly as-is.":
        "Ziehe <b>.m3u-Wiedergabelisten</b> hierher, um ihre Titelpfade gegen die "
        "<b>Suchordner</b> (Einstellungen) zu prüfen. Kaputte Verweise <b>und "
        "gültige Pfade auf einem anderen Laufwerk</b> (z. B. C:), die sich dorthin "
        "umbiegen lassen, werden je Wiedergabeliste aufgelistet; <b>🧭 Reparieren &amp; "
        "überschreiben</b> schreibt diese Pfadzeilen <b>an Ort und Stelle</b> um — "
        "nur der Dateipfad ändert sich, jede #EXTINF-/Kommentarzeile bleibt exakt "
        "erhalten.",
    "↶  Nothing to undo": "↶  Nichts rückgängig zu machen",
    "↷  Nothing to redo": "↷  Nichts zu wiederholen",
    "✅  No wishlist tracks are in an open playlist":
        "✅  Keine Wunschlisten-Titel stehen in einer offenen Wiedergabeliste",
    "Heat": "Gruppe",
    "🔁  Cleared all replacement marks":
        "🔁  Alle Austausch-Markierungen gelöscht",
    "✅  Kept all titles": "✅  Alle Titel behalten",
    "✅  No duplicate titles in this list":
        "✅  Keine doppelten Titel in dieser Liste",
    "Already in the list — nothing added":
        "Steht schon in der Liste — nichts hinzugefügt",
    "⭐  Already in the wishlist — nothing added":
        "⭐  Steht schon auf der Wunschliste — nichts hinzugefügt",
    "Replace the existing track with this one?":
        "Den vorhandenen Titel durch diesen ersetzen?",
    "Remove heat": "Gruppe entfernen",
    "Remove round": "Runde entfernen",
    "Remove backup": "Ersatztitel entfernen",
    "Remove this backup song?": "Diesen Ersatztitel entfernen?",
    "⬆  Backup moved up into the empty slot":
        "⬆  Ersatztitel ist in den freien Platz nachgerückt",
    "Couldn't read the dropped track(s).":
        "Die abgelegten Titel konnten nicht gelesen werden.",
    "📊 Loudness probe failed": "📊 Lautheits-Messung fehlgeschlagen",
    "🔇 Silence probe failed": "🔇 Stille-Prüfung fehlgeschlagen",
    "Slot defaults — apply to every page":
        "Slot-Vorgaben — gelten für jede Seite",
    "Pad keys — travel with the pad": "Pad-Tasten — wandern mit dem Pad",
    "🔈  announcing…": "🔈  Ansage läuft…",
    "🛑  held": "🛑  angehalten",
    "🐂  detecting highlights…": "🐂  Höhepunkte werden erkannt…",
    "🐂  plays to the end": "🐂  spielt bis zum Ende",
    "🎯  stop reached — ⏯ to go on": "🎯  Stopp erreicht — ⏯ zum Weiterspielen",
    "🐂  Stop Paso Doble after highlight": "🐂  Paso: Stopp am Höhepunkt",
    "⏭  Auto-advance to next song":
        "⏭  Automatisch weiter",
    # Kept short: the pair sits in a panel 250px wide at its narrowest, and
    # what each one actually does is in the tooltip.
    "over the first bars": "über den ersten Takten",
    "before the music starts": "vor dem Musikstart",
    "⏸  No pause between songs": "⏸  Keine Pause zwischen den Titeln",
    "🔁  Start again at the end":
        "🔁  Am Ende von vorn",
    "🗑  Remove played titles from the list":
        "🗑  Gespielte Titel aus der Liste entfernen",
    "A title that ran to its end leaves its list, so the list only\nholds what is still to come. ⏭ or starting another title does\nnot count as played. ↶ Undo brings a title back.\n\nWhile it is on, 🔁 Start again at the end is off: an emptied\nlist has nothing to start again with.":
        "Ein Titel, der bis zu seinem Ende lief, verlässt seine Liste;\ndort steht nur noch, was noch kommt. ⏭ oder der Start eines\nanderen Titels zählt nicht als gespielt. ↶ Rückgängig holt\neinen Titel zurück.\n\nSolange das an ist, ist 🔁 Am Ende von vorn aus: eine geleerte\nListe hat nichts mehr, womit sie von vorn beginnen könnte.",
    "⏹  Stop:":
        "⏹  Stopp:",
    "Never":
        "Nie",
    "After this title":
        "Nach diesem Titel",
    "After … titles":
        "Nach … Titeln",
    "At …":
        "Um …",
    "Let the music stop by itself: after the title playing now,\nafter a number of titles (the one playing now is the first),\nor with the first title that ends at or after a time of day.\n\nA title is not cut: it plays to its end, then the next one\nwaits on the player for ⏯ — unless an \"At …\" time is set to\nfade it. A ⏭ skip does not count as an end.\n\nSet for this evening only. After a crash or a restart\nthe app offers to set a time again.\n\nNeeds ⏭ auto-advance.":
        "Die Musik von selbst anhalten lassen: nach dem laufenden Titel,\nnach einer Anzahl Titel (der laufende ist der erste)\noder mit dem ersten Titel, der um oder nach einer Uhrzeit endet.\n\nEin Titel wird nicht abgeschnitten: Er spielt zu Ende, dann wartet\nder nächste im Player auf ⏯ — außer eine „Um …“-Zeit ist auf\nAusblenden gestellt. Ein ⏭ Überspringen zählt nicht als Ende.\n\nGilt nur für diesen Abend. Nach einem Absturz oder Neustart\nbietet die App an, eine Uhrzeit wieder zu setzen.\n\nBraucht den ⏭ Autovorlauf.",
    "play it to its end":
        "zu Ende spielen",
    "fade out at the time":
        "um die Zeit ausblenden",
    "hybrid: fade if ≥ 1:30 played":
        "hybrid: ab 1:30 ausblenden",
    "What the title playing at the time does:\n\nPlay it to its end — the first title that ends at or after the\ntime is the last.\nFade out at the time — it fades out the moment the time comes.\nHybrid — it fades if it had played 1:30 by then, a younger\none plays to its end.\n\nA title that starts after the time always plays to its end.\nThis choice is remembered.":
        "Was der Titel tut, der zu der Zeit läuft:\n\nZu Ende spielen — der erste Titel, der um oder nach der\nUhrzeit endet, ist der letzte.\nUm die Zeit ausblenden — er wird ausgeblendet, sobald die Zeit da ist.\nHybrid — er wird ausgeblendet, wenn er bis dahin 1:30 lief, ein\nkürzer gelaufener spielt zu Ende.\n\nEin Titel, der nach der Uhrzeit beginnt, spielt immer zu Ende.\nDiese Auswahl wird gespeichert.",
    "The first title that ends at or after this time is the last.\nOnly times still to come are offered, on through midnight to about 2.\nDouble-click the time to type any other.":
        "Der erste Titel, der um oder nach dieser Uhrzeit endet, ist der letzte.\nNur noch kommende Uhrzeiten stehen zur Wahl, über Mitternacht bis etwa 2 Uhr.\nDoppelklick auf die Uhrzeit, um eine andere einzutippen.",
    "The list changed meanwhile — nothing done":
        "Die Liste hat sich inzwischen geändert — nichts getan.",
    "“%s” is playing now — nothing replaced":
        "„%s“ läuft gerade — nichts ersetzt.",
    "“%s” is playing or comes next — it stays in the list":
        "„%s“ läuft gerade oder kommt als Nächstes — der Titel bleibt in der Liste.",
    "Find a folder…":
        "Ordner suchen…",
    "Sort the folders":
        "Ordner sortieren",
    "Sort by name":
        "Nach Name sortieren",
    "Sort by size":
        "Nach Größe sortieren",
    "🏆 Competition prompt (added to the rules, sent for the B, A and S classes only):":
        "🏆 Prompt für Turniere (zu den Regeln hinzugefügt, nur für die Klassen B, A und S):",
    "📝 Wish-list prompt (added to the rules):":
        "📝 Prompt für die Wunschliste (zu den Regeln hinzugefügt):",
    "🎉 Party-list prompt (added to the rules):":
        "🎉 Prompt für die Partyliste (zu den Regeln hinzugefügt):",
    "🤸 Warm-up-list prompt (added to the rules):":
        "🤸 Prompt für die Eintanzliste (zu den Regeln hinzugefügt):",
    "Which tracks suit a higher-class event. It is sent with the task,\nafter the rules, for the B, A and S classes; the lower classes get\nnone. The rounds, heats, dances and tempos are added automatically.":
        "Welche Titel zu einem Turnier der höheren Klassen passen. Er wird mit der Aufgabe\nnach den Regeln gesendet, für die Klassen B, A und S; die unteren Klassen\nbekommen keinen. Runden, Heats, Tänze und Tempi kommen automatisch dazu.",
    "How the pasted wishes are read and when a wish may be answered with\nsomething else. The search steps are added automatically, because\nthe code depends on them.":
        "Wie die eingefügten Wünsche gelesen werden und wann ein Wunsch durch\netwas anderes beantwortet werden darf. Die Suchschritte kommen automatisch\ndazu, denn der Code hängt von ihnen ab.",
    "What a party list is for. It is sent with the task, after the rules,\nand says which of the rules do not apply. Each mode keeps its own text.":
        "Wofür eine Partyliste da ist. Er wird mit der Aufgabe nach den Regeln\ngesendet und sagt, welche Regeln nicht gelten. Jeder Modus behält seinen Text.",
    "What a warm-up list is for. It is sent with the task, after the\nrules, and says which of the rules do not apply. Each mode keeps\nits own text.":
        "Wofür eine Eintanzliste da ist. Er wird mit der Aufgabe nach den\nRegeln gesendet und sagt, welche Regeln nicht gelten. Jeder Modus\nbehält seinen Text.",
    "⏹  Stops after this title":
        "⏹  Stoppt nach diesem Titel",
    "⏹  Stops after %d titles":
        "⏹  Stoppt nach %d Titeln",
    "⏹  Stops at %s":
        "⏹  Stoppt um %s",
    "⏹  Stopped as planned":
        "⏹  Wie geplant gestoppt",
    "⏹ Stopped as planned — ⏯ plays the next title.":
        "⏹ Wie geplant gestoppt — ⏯ spielt den nächsten Titel.",
    "The evening stopped %d min ago, with %d titles played.":
        "Der Abend brach vor %d Min. ab, %d Titel waren gespielt.",
    "Grey them out again? Nothing starts by itself.":
        "Wieder grau markieren? Nichts startet von selbst.",
    "The music was set to stop at %s.":
        "Die Musik sollte um %s stoppen.",
    "Set this time again? Nothing starts by itself.":
        "Diese Uhrzeit wieder setzen? Nichts startet von selbst.",
    "The music stops at %s again.":
        "Die Musik stoppt wieder um %s.",
    "The %d titles played this evening grey out again.":
        "Die %d heute Abend gespielten Titel werden wieder grau.",
    "▶ Pick up the evening?":
        "▶ Den Abend fortsetzen?",
    "▶  Pick up":
        "▶  Fortsetzen",
    "Start fresh":
        "Neu beginnen",
    "▶ Evening picked up — %d titles played.":
        "▶ Abend fortgesetzt — %d Titel gespielt.",
    "Pause between songs:":
        "Pause zwischen Titeln:",
    "🔈  Announce next dance": "🔈  Nächsten Tanz ansagen",
    "…with heat": "…mit Gruppe",
    "Endless repeat":
        "Endlose Wiederholung",
    "🔁 This title has a play length of %s, so it would fade out there and start again.\n\nRepeat it at its full length instead?":
        "🔁 Dieser Titel hat eine Spieldauer von %s, würde dort also ausgeblendet und neu gestartet.\n\nStattdessen in voller Länge wiederholen?",
    "Full length":
        "Volle Länge",
    "Play length %s":
        "Spieldauer %s",
    "Endless repeat is on":
        "Endlose Wiederholung ist an",
    "🔁 This title starts again every time it ends, so the list\n"
    "will not move on to the next one.\n\n"
    "Switch endless repeat off?":
        "🔁 Dieser Titel beginnt jedes Mal neu, wenn er endet, die Liste\n"
        "geht also nicht zum nächsten weiter.\n\n"
        "Endlose Wiederholung ausschalten?",
    "🔊  Equalize volume":
        "🔊  Pegel angleichen",
    "🖼  Show artwork":
        "🖼  Cover anzeigen",
    "A cover next to the title on the player card.":
        "Ein Bild neben dem Titel auf der Player-Karte.",
    "〰  Show waveform":
        "〰  Wellenform anzeigen",
    "The title's waveform in place of the player card's seek bar.":
        "Die Wellenform des Titels anstelle des Suchbalkens der Player-Karte.",
    "Draw the playing title's waveform in place of the seek bar: quiet\n"
    "passages, the skipped silence, the Paso Doble highlights and\n"
    "where the fade-out of a timed cut begins. Click it to jump.":
        "Die Wellenform des laufenden Titels anstelle des Suchbalkens zeigen:\n"
        "leise Stellen, die übersprungene Stille, die Paso-Doble-Höhepunkte\n"
        "und wo das Ausblenden einer Zeitbegrenzung beginnt. Klick springt hin.",
    "The waveform of the title — what has played is blue, all of it\n"
    "red in the final seconds. The broad orange bar is where it plays.\n"
    "Shaded: silence the player skips · thin orange: Paso Doble\n"
    "highlights · red-tinted: the fade-out of a timed cut · gold: the\n"
    "fade-in · green line: where the title starts · golden line: where\n"
    "a final's title faded out into the celebration.\n"
    "Click to jump there.":
        "Die Wellenform des Titels — was schon lief, ist blau, in den letzten\n"
        "Sekunden alles rot. Der breite orange Balken zeigt, wo er gerade läuft.\n"
        "Schattiert: Stille, die der Player überspringt · dünn orange: Paso-Doble-\n"
        "Höhepunkte · rötlich: das Ausblenden einer Zeitbegrenzung · gold: das\n"
        "Einblenden · grüne Linie: wo der Titel beginnt · goldene Linie: wo ein\n"
        "Finaltitel in die Feier hinein ausgeblendet wurde.\n"
        "Klick springt dorthin.",
    "▶️  Double-click starts the title": "▶️  Doppelklick startet den Titel",
    "Reset the time marker?": "Zeitmarke zurücksetzen?",
    "A title is playing. “%s” has a time marker at %s.\n"
    "Stop the playing title and start it from where?":
        "Ein Titel läuft. „%s“ hat eine Zeitmarke bei %s.\n"
        "Laufenden Titel anhalten und ab wo starten?",
    "At the marker": "An der Zeitmarke",
    "From the beginning": "Von vorn",
    "Start from where?": "Von wo starten?",
    "You moved the playhead of “%s” to %s.\nStart it from where?": "Du hast den Abspielpunkt von „%s“ auf %s gesetzt.\nVon wo soll er starten?",
    "At %s": "Bei %s",
    "❓  Ask before a double-click stops the title":
        "❓  Fragen, bevor ein Doppelklick den Titel anhält",
    "On: a double-click on another title while one is playing\n"
    "asks first — No keeps the music on the floor.\n"
    "Off: the new title takes over at once.":
        "An: ein Doppelklick auf einen anderen Titel, während einer läuft,\n"
        "fragt erst — Nein lässt die Musik auf der Fläche.\n"
        "Aus: der neue Titel übernimmt sofort.",
    "Stop the playing title?": "Laufenden Titel anhalten?",
    "A title is playing. Stop it and start “%s”?":
        "Ein Titel läuft. Anhalten und „%s“ starten?",
    "A title is playing. Stop it and cue “%s”?":
        "Ein Titel läuft. Anhalten und „%s“ vorbereiten?",
    "🎚  TSO pitch to the heat tempo": "🎚  TSO: auf den Takt der Gruppe ziehen",
    "↩  Remember where a title stopped":
        "↩  Titelposition merken",
    "☀  Keep the screen awake": "☀  Bildschirm wach halten",
    "Show the transport on this screen":
        "Die Steuerung auf diesem Bildschirm zeigen",
    "Show the title played before this one": "Den Titel davor anzeigen",
    "Show the timetable  ·  T\n"
    "Right-click to edit it":
        "Den Zeitplan anzeigen  ·  T\n"
        "Rechtsklick zum Bearbeiten",
    "Close the presenter screen": "Den Moderations-Bildschirm schließen",
    "Pause / resume\nWhile paused, the 🎶 background pads stay down.":
        "Pause / weiter\nIn der Pause bleiben die 🎶 Hintergrund-Pads unten.",
    "Previous title": "Vorheriger Titel",
    "Play / pause": "Wiedergabe / Pause",
    "Next title": "Nächster Titel",
    "Position in the title": "Position im Titel",
    "Over to the break music": "Hinüber zur Pausenmusik",
    "Back 10 s": "10 s zurück",
    "Forward 10 s": "10 s vor",
    "Extend the pause": "Pause verlängern",
    "Fade out and hold": "Ausblenden und anhalten",
    "Duck the music": "Musik absenken",
    "Waveform": "Wellenform",
    "Pin the tempo": "Tempo festhalten",
    "Number of titles": "Anzahl der Titel",
    "Time of the stop": "Uhrzeit für den Stopp",
    "How the last title ends": "Wie der letzte Titel endet",
    "Shape of the crossfade": "Verlauf der Überblendung",
    "Screen for the presenter": "Bildschirm für die Präsentation",
    "Time": "Zeit",
    "Until": "Bis",
    "What": "Was",
    "Note": "Notiz",
    # ── The two widgets that were written in German ──────────────────────────
    "♪ Takt meter": "♪ Takt-Messung",
    "Takt count:": "Taktzahl:",
    "Target:": "Sollwert:",
    " Takt/min": " Takte/Min",
    "Correction needed:": "Notwendige Taktkorrektur:",
    "Apply": "Übernehmen",
    "Apply this correction to the tempo fader.":
        "Diese Korrektur auf den Tempo-Fader anwenden.",
    "Next dances": "Nächste Tänze",
    # ── ❔ F1, the cheat sheet — glued into HTML, so every row asks for itself ──
    "⌨  Keyboard": "⌨  Tastatur",
    "Space": "Leertaste",
    "Play / stop the selected song":
        "Den gewählten Titel abspielen / stoppen",
    "Ctrl + ← / →": "Strg + ← / →",
    "Seek 30 s back / forward while playing":
        "Während der Wiedergabe 30 s zurück / vor springen",
    "Ctrl + R  or  Ctrl + N": "Strg + R  oder  Strg + N",
    "Re-roll (regenerate) the selected song":
        "Den gewählten Titel neu würfeln",
    "Ctrl + S": "Strg + S",
    "Save the focused playlist / wishlist as M3U":
        "Die aktive Wiedergabeliste / Wunschliste als M3U speichern",
    "Ctrl + Shift + S": "Strg + Umschalt + S",
    "Save the whole session state (decks, wishlists, layout)":
        "Den ganzen Sitzungsstand speichern (Decks, Wunschlisten, Anordnung)",
    "Ctrl + Z  /  Ctrl + Y": "Strg + Z  /  Strg + Y",
    "Undo / redo (also Ctrl + Shift + Z)":
        "Rückgängig / Wiederholen (auch Strg + Umschalt + Z)",
    "Ctrl + X  or  Ctrl + W": "Strg + X  oder  Strg + W",
    "Close the active dialog or the preview mini player":
        "Den aktiven Dialog oder den Vorhör-Miniplayer schließen",
    "Del": "Entf",
    "Remove the selected rows (wishlist) / empty the selected heat slots "
    "(deck)":
        "Die gewählten Zeilen entfernen (Wunschliste) / die gewählten "
        "Gruppenplätze leeren (Deck)",
    "Del  with nothing selected": "Entf  ohne Auswahl",
    "Clear that whole playlist / wishlist (confirmed) — same when every "
    "song is selected at once":
        "Diese ganze Wiedergabeliste / Wunschliste leeren (mit Rückfrage) — genauso, "
        "wenn alle Titel auf einmal gewählt sind",
    "Clear the focused playlist / wishlist (confirmed), wherever the cursor is":
        "Die gewählte Wiedergabeliste / Wunschliste leeren (mit Rückfrage), egal wo "
        "der Cursor steht",
    "Ctrl + Shift + Del": "Strg + Umschalt + Entf",
    "Ctrl + Del": "Strg + Entf",
    "Dynamic deck: remove the whole heat under the cursor (on a ↳ backup "
    "row: just that backup)":
        "Dynamisches Deck: die ganze Gruppe unter dem Zeiger entfernen (auf "
        "einer ↳ Reserve-Zeile: nur diese Reserve)",
    "Ctrl + M": "Strg + M",
    "Dynamic deck or free running order: mark / unmark the selected "
    "song(s) for potential replace (❗ orange). Ctrl + 1 does the same, "
    "but only while the 🎛 cartwall is hidden — the wall claims that key "
    "for its first pad":
        "Dynamisches Deck oder freier Ablauf: die gewählten Titel zum "
        "möglichen Austausch markieren (❗ orange) oder die Markierung wieder "
        "wegnehmen. Strg + 1 macht dasselbe, aber nur solange die 🎛 Cartwall "
        "ausgeblendet ist — die Wall nimmt diese Taste für ihr erstes Pad",
    "F2  in the 📅 tournament tree": "F2  im 📅 Turnierbaum",
    "Rename the entry under the cursor (Del removes it)":
        "Den Eintrag unter dem Zeiger umbenennen (Entf entfernt ihn)",
    "Ctrl + A  in 🏆 Tournaments": "Strg + A  in 🏆 Turniere",
    "Mark every slot of the folder, or every entry of the tree — Del and a "
    "drag then take them all":
        "Alle Slots des Ordners markieren, oder alle Einträge des Baums — Entf "
        "und Ziehen nehmen dann alle mit",
    "Click a star in the ★ column": "Klick auf einen Stern in ★",
    "Rate the title; click the star the rating ends on to clear it":
        "Den Titel bewerten; ein Klick auf den letzten vergebenen Stern löscht "
        "die Bewertung",
    "Ctrl + F": "Strg + F",
    "Ctrl + E": "Strg + E",
    "Ctrl + T": "Strg + T",
    "Ctrl + Shift + C": "Strg + Umschalt + C",
    "Esc  in the 🖥 presenter window": "Esc  im 🖥 Moderations-Fenster",
    "This cheat sheet": "Diese Übersicht",
    "Nothing found": "Nichts gefunden",
    "🔍  Find a key or an action…": "🔍  Taste oder Aktion suchen…",
    "⚙  Settings…  (F12 / Ctrl+Alt+S)": "⚙  Einstellungen…  (F12 / Strg+Alt+S)",
    "Open ⚙ Settings": "⚙ Einstellungen öffnen",
    "F12  /  Ctrl + Alt + S": "F12  /  Strg + Alt + S",
    "Fullscreen on / off — with date and time in the status bar":
        "Vollbild an / aus — mit Datum und Uhrzeit in der Statusleiste",
    "🖱  Mouse": "🖱  Maus",
    "Click a round / dance header":
        "Klick auf eine Überschrift",
    "Collapse or expand that section":
        "Diesen Abschnitt ein- oder ausklappen",
    "Double-click a deck title": "Doppelklick auf Deck-Namen",
    "Rename the playlist / wishlist": "Die Wiedergabeliste / Wunschliste umbenennen",
    "▾ / ▸ arrow in a deck header": "▾ / ▸ in einer Deck-Kopfzeile",
    "Fold the deck to a header tab (click the tab to reopen)":
        "Das Deck auf einen Kopfzeilen-Reiter einklappen (Klick auf den "
        "Reiter öffnet es wieder)",
    "Drag a row": "Eine Zeile ziehen",
    "Move a song to another slot, deck, wishlist — or drop it into "
    "Explorer / UltraMixer":
        "Einen Titel auf einen anderen Platz, in ein anderes Deck oder eine "
        "Wunschliste ziehen — oder in den Explorer / UltraMixer ablegen",
    "Drag a dance header": "Eine Tanz-Überschrift ziehen",
    "Reorder the dance columns of a static deck":
        "Die Tanzspalten eines statischen Decks umsortieren",
    "Right-click ▸ 🔍 Find a genre":
        "Rechtsklick ▸ 🔍 Genre suchen",
    "Jump to a song by name; or highlight every row of a genre at once":
        "Zu einem Titel per Name springen; oder alle Zeilen eines Genres "
        "auf einmal hervorheben",
    "Ctrl + drag onto a filled slot":
        "Strg + Ziehen auf einen Platz",
    "Dynamic deck: replace the song in that slot with the dragged one":
        "Dynamisches Deck: den Titel auf diesem Platz durch den gezogenen "
        "ersetzen",
    "Drop a file from outside": "Eine Datei von außen ablegen",
    "Replace a slot / add to a wishlist (.m3u on a deck imports it)":
        "Einen Platz ersetzen / zu einer Wunschliste hinzufügen (eine .m3u "
        "auf einem Deck wird importiert)",
    "▶ or Space on a 📚 library row":
        "▶ / Leertaste in 📚 Bibliothek",
    "Preview that track in the mini player":
        "Diesen Titel im Miniplayer vorhören",
    "Double-click a 📚 library row":
        "Doppelklick in 📚 Bibliothek",
    "Open the track in your external audio player — when ⚙ Settings → ▶ Player allows it":
        "Den Titel im externen Audioplayer öffnen — wenn ⚙ Einstellungen → ▶ Player es erlaubt",
    "📂  Double-click on a title in 📚 the library:":
        "📂  Doppelklick auf einen Titel in 📚 der Bibliothek:",
    "📚 Library":
        "📚 Bibliothek",
    "Only for 📚 the library and the 🏆 lists while planning. In ▶ Playing mode a double-click always plays or cues the title.":
        "Nur für 📚 die Bibliothek und die 🏆 Listen beim Planen. Im Modus ▶ Abspielen spielt oder cuet ein Doppelklick den Titel immer.",
    "Nothing":
        "Nichts",
    "Open external player":
        "In externem Player öffnen",
    "What a double-click on a title does in 📚 the library and the 🏆\ntournament lists.\n\nNothing: the title stays as it is; ▶ plays it.\nOpen external player: the program your system plays music with\n(on a Mac, Music) — in the decks and the dialogs too.\nEdit tags: the 🏷 Tags editor, where you choose what Save\nwrites into the file and what stays in the app.\n\nRight-click still offers all of it, and in Playing mode a\ndouble-click always plays or cues the title.":
        "Was ein Doppelklick auf einen Titel in 📚 der Bibliothek und den 🏆\nTurnierlisten tut.\n\nNichts: Der Titel bleibt, wie er ist; ▶ spielt ihn.\nIn externem Player öffnen: das Programm, mit dem dein System Musik\nabspielt (auf dem Mac: Musik) — auch in den Decks und den Dialogen.\nTags bearbeiten: der 🏷 Tags-Editor, in dem du wählst, was Speichern\nin die Datei schreibt und was in der App bleibt.\n\nRechtsklick bietet weiterhin alles an, und im Abspielmodus\nspielt oder lädt ein Doppelklick den Titel immer.",
    "Edit tags":
        "Tags bearbeiten",
    "▶ / ■ in a row": "▶ / ■ in einer Zeile",
    "Play / stop exactly that song": "Genau diesen Titel abspielen / stoppen",
    "↺ in a row / header": "↺ in einer Zeile / Überschrift",
    "Re-roll that song / every song of the dance or round":
        "Diesen Titel neu würfeln / alle Titel des Tanzes oder der Runde",
    "Drop files on a pad": "Dateien auf ein Pad ablegen",
    "Assign that sample — a multi-select fills the free pads after it (an "
    "empty pad can also be clicked to browse)":
        "Dieses Sample zuweisen — eine Mehrfachauswahl füllt die freien Pads "
        "dahinter (ein leeres Pad lässt sich auch anklicken, um zu suchen)",
    "Click a pad": "Klick auf ein Pad",
    "Fire it over the running music; click again to fade it out":
        "Es über die laufende Musik starten; nochmal klicken blendet es aus",
    "Ctrl+1 … Ctrl+9": "Strg+1 … Strg+9",
    "Fire the first nine pads of the page on screen (works from anywhere "
    "while the wall is shown, and takes Ctrl + 1 away from the mark "
    "shortcut above)":
        "Die ersten neun Pads der angezeigten Seite starten (funktioniert von "
        "überall, solange die Wall zu sehen ist, und nimmt Strg + 1 dem "
        "Markieren-Kürzel oben weg)",
    "Right-click a pad": "Rechtsklick auf ein Pad",
    "🎨 colour straight away, or Settings… for label, volume, its own key, "
    "🔁 endless repeat and whether it ducks the music":
        "🎨 Farbe direkt, oder Einstellungen… für Beschriftung, Lautstärke, "
        "eigene Taste, 🔁 Endlosschleife und ob es die Musik absenkt",
    "Drag a pad onto another": "Ein Pad auf ein anderes ziehen",
    "Swap the two pads": "Die beiden Pads tauschen",
    "Stop every pad (same as ⏹ Stop all)":
        "Alle Pads stoppen (dasselbe wie ⏹ Alle stoppen)",
    # ── 🎛 the right-click on a pad: three captions, a count, eight swatches ──
    "⚙  Settings…": "⚙  Einstellungen…",
    "🎨  Colour": "🎨  Farbe",
    "🗑  Clear pad": "🗑  Pad leeren",
    "  (%s pads)": "  (%s Pads)",
    # Display only — the signal carries the colour value, not the name.
    "Wall default": "Cartwall-Standard",
    "Grey": "Grau",
    "Green": "Grün",
    "Red": "Rot",
    "Olive": "Oliv",
    "Purple": "Violett",
    "Amber": "Bernstein",
    "White": "Weiß",
    # ── menu captions that only show in one state, so they hid in a ternary ──
    "📂  Show in Explorer (not saved as a file yet)":
        "📂  Im Explorer zeigen (noch nicht als Datei gespeichert)",
    # "Unfold this playlist" is up there already — the fold tab's own tooltip.
    "Unfold this wishlist": "Diese Wunschliste aufklappen",
    "Fold to a tab": "Auf einen Reiter einklappen",
    "🔁  Mark for potential replace\tCtrl+M":
        "🔁  Für möglichen Austausch markieren\tStrg+M",
    "🔁  Unmark (potential replace)\tCtrl+M":
        "🔁  Markierung wegnehmen (möglicher Austausch)\tStrg+M",
    "➕  Create new round": "➕  Neue Runde anlegen",
    # The round the new one goes behind — a name, so it stays as it is.
    "➕  Insert new round after %s": "➕  Neue Runde nach %s einfügen",
    "🗑  Remove %s from this round (keep other dances)":
        "🗑  %s aus dieser Runde entfernen (andere Tänze bleiben)",
    "🗑  Remove %s from all rounds and heats":
        "🗑  %s aus allen Runden und Gruppen entfernen",
    "🔒  Back to a planned grid": "🔒  Zurück zum geplanten Raster",
    "🔒  Switch to static mode": "🔒  In den statischen Modus wechseln",
    "🔓  Switch to dynamic mode": "🔓  In den dynamischen Modus wechseln",
    "🧹  Empty this wishlist": "🧹  Diese Wunschliste leeren",
    "Columns in every playlist": "Spalten in jeder Wiedergabeliste",
    "Columns in every wishlist": "Spalten in jeder Wunschliste",
    "Columns in every party list": "Spalten in jeder Partyliste",
    # ── the Σ bar under a deck ──
    "Σ  %d song": "Σ  %d Lied",
    "Σ  %d songs": "Σ  %d Lieder",
    # The second line of the same badge: a track of no known dance.
    "other": "andere",
    # ── the Pop column, where a track nobody has played yet says a word ──
    # Spelled like the ✦ filter that hides everything else ("  ·  ✦ %d neu").
    "✦new": "✦neu",
    "new": "neu",
    # ── 🏆 the tournament pane's track list ──
    # This one used to BE "Runde", in a row of otherwise English headers.
    "Round": "Runde",
    # ── 🔈 which recorded voice announces the dance ──
    # The combo is read back by data ('female'/'male'/'random'), never by
    # text, so the captions are free to translate.
    "Female": "Weiblich",
    "Male": "Männlich",
    "Mixed": "Gemischt",
    # ── 🎙 the voice line under 🔈 Announce next dance ──
    "🎙  Announcement voice:": "🎙  Ansagestimme:",
    "The voice, the heat number and whether the dance is\nnamed over the music or before it are set in\n⚙ Settings → ▶ Player.":
        "Stimme, Gruppennummer und ob der Tanz über der Musik oder davor\nangesagt wird, werden unter\n⚙ Einstellungen → ▶ Player eingestellt.",
    "Female voice": "Weibliche Stimme",
    "Male voice": "Männliche Stimme",
    "Mixed voices": "Gemischte Stimmen",
    "with heat": "mit Gruppe",
    "heat only": "nur die Gruppe",
    "Only the heat is announced": "Nur die Gruppe wird angesagt",
    "The announcement is set to say only the heat (“Heat 1”),\nnot the dance.\n\nWhat should it say?": "Die Ansage ist auf nur die Gruppe („Gruppe 1“) eingestellt,\nnicht auf den Tanz.\n\nWas soll angesagt werden?",
    "Only the dance": "Nur der Tanz",
    "Dance with heat": "Tanz mit Gruppe",
    "Only the heat": "Nur die Gruppe",
    "🔢  Only the heat, not the dance (practice)": "🔢  Nur die Gruppe, nicht den Tanz (Training)",
    "On: every call says just “Heat 1”, without “Next dance” and\n"
    "without the dance, whatever the two boxes above say.\n"
    "Where there is no heat to call (or one past 8, which was never\n"
    "recorded), the dance is called as usual.":
        "An: Jede Ansage sagt nur „Gruppe 1“, ohne „Nächster Tanz“ und\n"
        "ohne den Tanz, egal was die beiden Kästchen darüber sagen.\n"
        "Wo es keine Gruppe anzusagen gibt (oder eine über 8, die nie\n"
        "aufgenommen wurde), wird der Tanz wie gewohnt angesagt.",
    "📣  Say “Next dance” before the dance": "📣  „Nächster Tanz“ vor dem Tanz sagen",
    "On: the pause announces “Next dance: Rumba”.\n"
    "Off: just “Rumba” (with the heat number, if that is on).\n"
    "\n"
    "A dance named as its music starts is always said without it.":
        "An: die Pause sagt „Nächster Tanz: Rumba“ an.\n"
        "Aus: nur „Rumba“ (mit der Gruppennummer, wenn sie an ist).\n"
        "\n"
        "Ein Tanz, der beim Start seiner Musik genannt wird, kommt immer ohne.",
    "🗣  Dance is named:": "🗣  Tanz wird angesagt:",
    "over the music": "über der Musik",
    "before the music": "vor der Musik",
    # ── 🎉 the party check: the report, and every sentence in it ──
    # Built by `%` in planner/playlist/party_check.py, so none of them is a key the
    # hook could have found on its own — they ask for themselves.
    #
    # No article in front of a dance: `der` Tango, `die` Rumba and `der`
    # Langsame Walzer all differ and the name arrives through a %s, so a
    # template that carried one would be wrong for half the catalogue.
    "🎉  Party check": "🎉  Party-Check",
    "Check the party list — rounds, the late WW / PD rules,\n"
    "duplicates, takt and over-long titles.":
        "Die Partyliste prüfen — Runden, die Regeln „Wiener Walzer spät“ /\n"
        "„Paso Doble spät“, Doppelte, Takt und zu lange Titel.",
    "Party list": "Partyliste",
    "Undo": "Rückgängig",
    "Redo": "Wiederholen",
    "Search the transcribed lyrics too": "Auch in den erkannten Liedtexten suchen",
    "Collapse every folder": "Alle Ordner einklappen",
    "Open every folder": "Alle Ordner öffnen",
    "Shuffle the party list": "Partyliste mischen",
    "Check the party list": "Partyliste prüfen",
    "Fold the panel to its header": "Den Bereich auf seine Kopfzeile einklappen",
    "Back to the automatic party list": "Zurück zur automatischen Partyliste",
    "Edit the party list by hand": "Partyliste von Hand bearbeiten",
    "Fold this playlist to a tab": "Diese Wiedergabeliste auf einen Reiter einklappen",
    "Fold the library and the tournaments away": "Bibliothek und Turniere einklappen",
    "Fold the panel on the left away": "Den linken Bereich einklappen",
    "Forget this title's highlights": "Höhepunkte dieses Titels vergessen",
    "Pick the closing song": "Rausschmeißer auswählen",
    "The evening's running order": "Ablauf des Abends",
    "Guest requests": "Gästewünsche",
    "Relaxed": "Gemütlich",
    "Reset the tempo": "Tempo zurücksetzen",
    "Tempo check and equalizer": "Taktmessung und Equalizer",
    "🎉 <b>%s</b> — %d titles, 1 finding":
        "🎉 <b>%s</b> — %d Titel, 1 Befund",
    "🎉 <b>%s</b> — %d titles, %d findings":
        "🎉 <b>%s</b> — %d Titel, %d Befunde",
    "✅  Nothing to report — the list reads like one the "
    "party builder would have made.":
        "✅  Nichts zu melden — die Liste liest sich wie eine, die der "
        "Party-Generator gebaut hätte.",
    "↻  Check again": "↻  Nochmal prüfen",
    # The group each finding is filed under. The Takt heading is the same
    # word in both languages and has no entry, the way a key that equals
    # its value never does.
    "🔁 Rounds": "🔁 Runden",
    "⏳ Spacing": "⏳ Abstände",
    "👯 Duplicates": "👯 Doppelte",
    "⏱ Length": "⏱ Länge",
    # The jump link every finding ends on.
    "row %d": "Zeile %d",
    # The rounds of a section, as a whole phrase. The bare word "Latin" is the
    # style name the combos are read back by — translating THAT would break
    # style selection, which is why the sentences substitute this instead.
    "Standard rounds": "Standardrunden",
    "Latin rounds": "Lateinrunden",
    "Social rounds": "Socialrunden",
    # 🔁 Runden
    "“%s” is %d title long, not %d — from ":
        "„%s“ ist nur %d Titel lang statt %d — ab ",
    "“%s” is %d titles long, not %d — from ":
        "„%s“ ist nur %d Titel lang statt %d — ab ",
    "a round": "eine Runde",
    "the Samba plays two %s running, the second at ":
        "die Samba läuft in zwei %s hintereinander, die zweite bei ",
    "“%s” opens the section with %s, not %s — from ":
        "„%s“ eröffnet die Sektion mit %s statt mit %s — ab ",
    "nothing": "nichts",
    "two %s run back to back — “%s” starts at ":
        "zwei %s laufen direkt hintereinander — „%s“ beginnt bei ",
    ", with no round of the other section between them.":
        ", ohne eine Runde der anderen Sektion dazwischen.",
    "the %s never plays — %d %s and not one of them.":
        "%s kommt nie vor — in %d %s kein einziges Mal.",
    "the %s sits out %d %s running, from ":
        "%s setzt %d %s hintereinander aus, ab ",
    # ⏳ Abstände. The two option names are spelled the way their check
    # boxes are ("„Wiener Walzer spät“", "„Paso Doble spät“).
    "the Wiener Walzer opens the evening at ":
        "der Wiener Walzer eröffnet den Abend bei ",
    " — “late WW” holds it back until %d titles have played.":
        " — „Wiener Walzer spät“ hält ihn zurück, bis %d Titel "
        "gelaufen sind.",
    "a Paso Doble plays at ": "ein Paso Doble läuft bei ",
    " — “late PD” holds the first one back until %d titles have played.":
        " — „Paso Doble spät“ hält den ersten zurück, bis %d Titel "
        "gelaufen sind.",
    "two Paso Dobles sit %d Latin round apart, the second at ":
        "zwischen zwei Paso Dobles liegt nur %d Lateinrunde, der zweite bei ",
    "two Paso Dobles sit %d Latin rounds apart, the second at ":
        "zwischen zwei Paso Dobles liegen nur %d Lateinrunden, der zweite "
        "bei ",
    " — the rule is %d.": " — die Regel sagt %d.",
    # The doubles, the takt and the length
    "“%s” plays %d times, at ": "„%s“ läuft %d mal, bei ",
    "“%s” and “%s” look like the same song, at ":
        "„%s“ und „%s“ sehen nach demselben Lied aus, bei ",
    "“%s” is a %s at T%d, outside T%d–T%d — ":
        "„%s“ ist ein %s mit T%d, außerhalb von T%d–T%d — ",
    "“%s” runs %d:%02d, past %d:%02d — ":
        "„%s“ läuft %d:%02d, länger als %d:%02d — ",
    # ── 📚 the library pane ──
    # The filter captions that a number goes into are built by `%` at the
    # site, so the template is the key. "— Standard —" is the same word in
    # both languages and gets NO entry, the way a key equal to its value
    # never does.
    "Class %s": "Klasse %s",
    "★ Rarely (1–%d)": "★ Selten (1–%d)",
    "★ Proven (≥%d)": "★ Bewährt (≥%d)",
    "Filter by how the track was used so far:\n"
    "✦ never — in none of your playlists\n"
    "★ rarely / proven — in 1–%d vs. %d+ of them\n"
    "📅 not since — played, but the newest playlist\n"
    "carrying it is that old (the year comes from the\n"
    "playlist's path; undated lists don't count as old).":
        "Filtern danach, wie der Titel bisher benutzt wurde:\n"
        "✦ nie — in keiner deiner Wiedergabelisten\n"
        "★ selten / bewährt — in 1–%d gegenüber %d+ davon\n"
        "📅 seit — gelaufen, aber die neueste Wiedergabeliste\n"
        "damit ist so alt (das Jahr kommt aus dem Pfad der\n"
        "Wiedergabeliste; undatierte Listen zählen nicht als alt).",
    # The non-tournament categories (planner/models.py LIBRARY_CATEGORIES).
    # The combo is read back by `currentData()` everywhere, so the caption is
    # free to change.
    "🎄 Seasonal / Christmas": "🎄 Saison / Weihnachten",
    "🎺 Anthems": "🎺 Hymnen",
    "🎶 Background / non-dance": "🎶 Hintergrund / kein Tanz",
    "⏱️ Wrong tempo / not tournament":
        "⏱️ Falsches Tempo / kein Turnier",
    "👥 Duplicates / raw versions":
        "👥 Doppelte / Rohfassungen",
    # The deck/library column with the cleaned-up file name.
    "Filename": "Dateiname",
    # ⚙ Settings → 🔊 Sound: an output per source.
    "<b>🔈 Outputs</b> — where each part of the evening is heard:":
        "<b>🔈 Ausgänge</b> — wo welcher Teil des Abends zu hören ist:",
    "🎵  Music:":
        "🎵  Musik:",
    "🔈  Announcements:":
        "🔈  Ansagen:",
    "🔈 Announcements": "🔈 Ansagen",
    "System default (follows the OS)":
        "Systemstandard (folgt dem System)",
    "Same as the music":
        "Wie die Musik",
    'Every output the operating system lists can be chosen. On a sound card\nwith several outputs, each pair that shows up as a device of its own\n("Out 3/4" next to "Out 1/2") can take a source of its own. A card\nlisted as ONE multichannel device offers its further pairs as\n"— Out 3/4" entries. There the app makes the music\'s tempo\nitself (⏩ Tempo): the pitch stays.\n\nA card that is not plugged in plays on the system default until it is back.':
        'Jeder Ausgang, den das Betriebssystem anzeigt, ist wählbar. Bei einer\nSoundkarte mit mehreren Ausgängen kann jedes Paar, das als eigenes Gerät\nerscheint ("Out 3/4" neben "Out 1/2"), eine eigene Quelle bekommen. Eine\nKarte, die als EIN Mehrkanalgerät erscheint, bietet ihre weiteren Paare als\nEinträge "— Out 3/4" an. Dort macht die App das Tempo der Musik\nselbst (⏩ Tempo): Die Tonhöhe bleibt.\n\nEine nicht angeschlossene Karte spielt auf dem Systemstandard, bis sie wieder da ist.',
    '🔀 A card listed as one multichannel device offers its further outputs ("— Out 3/4") to every source. There the app makes the music\'s tempo itself, with the stretch chosen under ⏩ Tempo: the pitch stays, at a little more CPU than on a whole output.':
        '🔀 Eine Karte, die als ein Mehrkanalgerät erscheint, bietet ihre weiteren Ausgänge ("— Out 3/4") jeder Quelle an. Dort macht die App das Tempo der Musik selbst, mit der unter ⏩ Tempo gewählten Dehnung: Die Tonhöhe bleibt, bei etwas mehr CPU als auf einem ganzen Ausgang.',
    "Music on a channel pair":
        "Musik auf einem Kanalpaar",
    'On %s the app makes the tempo itself, with the stretch chosen under ⏩ Tempo: the pitch stays, at a little more CPU than on a whole output.\n\nPlay the music on this pair anyway?':
        'Auf %s macht die App das Tempo selbst, mit der unter ⏩ Tempo gewählten Dehnung: Die Tonhöhe bleibt, bei etwas mehr CPU als auf einem ganzen Ausgang.\n\nDie Musik trotzdem auf diesem Paar spielen?',
    "⚠  %s (not connected)":
        "⚠  %s (nicht angeschlossen)",
    "The music plays on %s — click for the sound settings.":
        "Die Musik läuft auf %s — klicken für die Sound-Einstellungen.",
    "⏹ Stop all music":
        "⏹ Alle Musik stoppen",
    "Cuts the music, every pad and the pre-listen at once, without a fade.":
        "Schneidet die Musik, jedes Pad und das Vorhören sofort ab, ohne Ausblenden.",
    "🔈 %s is not connected — playing on the system default until it is back.":
        "🔈 %s ist nicht angeschlossen — es läuft auf dem Systemstandard, bis es wieder da ist.",
    "🔈 %s was unplugged — the music has stopped. ▶ plays on the system default until it is back.":
        "🔈 %s wurde ausgesteckt — die Musik wurde angehalten. ▶ spielt auf dem Systemstandard, bis es wieder da ist.",
    "🔈 %s refused the channel pair or the equalizer — playing on the whole device without them.":
        "🔈 %s hat das Kanalpaar oder den Equalizer abgelehnt — es läuft ohne beides auf dem ganzen Gerät.",
    # ⚙ Settings → 🔊 Sound: 🎧 pre-listen.
    "🎧  Pre-listen:":
        "🎧  Vorhören:",
    "▶ in the library pane, the 🏆 pane, the Similar window and the\n"
    "event plan plays here, with a mini player of its own, and the\n"
    "music keeps running. Refused while it is the output the music\n"
    "plays on, unless it is the only output. \"Same as the music\": they\n"
    "play on the music's player.":
        "▶ im Bibliotheksbereich, im 🏆-Bereich, im Fenster Ähnliche Titel und\n"
        "im Veranstaltungsplan spielt hier, mit einem eigenen Mini-Player, und die\n"
        "Musik läuft weiter. Abgelehnt, solange es der Ausgang der Musik ist,\n"
        "außer es ist der einzige.\n"
        "„Wie die Musik“: sie spielen auf dem Player der Musik.",
    "🎧 The pre-listen output is not connected, and the system default is the music's own output.":
        "🎧 Der Vorhör-Ausgang ist nicht angeschlossen, und der Systemstandard ist der Ausgang der Musik.",
    "🎧 Pre-listen refused — its output is the one the music plays on. Choose another in ⚙ Settings.":
        "🎧 Vorhören abgelehnt — sein Ausgang ist der, auf dem die Musik läuft. Wähle in ⚙ Einstellungen einen anderen.",
    # ⌨ Desk keys: the dialog, the volume steps and the F1 sheet.
    "🔼  Music volume up":
        "🔼  Musik lauter",
    "🔽  Music volume down":
        "🔽  Musik leiser",
    "🎛  Cartwall volume (fader or knob)":
        "🎛  Cartwall-Lautstärke (Fader oder Regler)",
    "🔼  Cartwall volume up":
        "🔼  Cartwall lauter",
    "🔽  Cartwall volume down":
        "🔽  Cartwall leiser",
    "◀  Previous cartwall page":
        "◀  Vorherige Cartwall-Seite",
    "▶  Next cartwall page":
        "▶  Nächste Cartwall-Seite",
    "Ctrl + Alt + ↑":
        "Strg + Alt + ↑",
    "Ctrl + Alt + ↓":
        "Strg + Alt + ↓",
    "Ctrl + Alt + ←":
        "Strg + Alt + ←",
    "Ctrl + Alt + →":
        "Strg + Alt + →",
    "Cartwall volume — every pad, apart from the music volume.\n"
    "Also on a controller fader and the desk keys (⌨).":
        "Cartwall-Lautstärke — alle Pads, getrennt von der Musiklautstärke.\n"
        "Auch über einen Controller-Fader und die Pult-Tasten (⌨).",
    "🎚  Tempo / pitch (fader or knob)":
        "🎚  Tempo / Pitch (Fader oder Drehregler)",
    "⏫  Tempo up":
        "⏫  Tempo schneller",
    "⏬  Tempo down":
        "⏬  Tempo langsamer",
    "🎯  Tempo back to ±0 %":
        "🎯  Tempo zurück auf ±0 %",
    '📌  Pin the tempo on / off':
        '📌  Tempo festnageln an / aus',
    'TSO  Equalize the heat tempo on / off':
        'TSO  Tempo der Gruppe angleichen an / aus',
    "🎚  Music EQ: bass (knob)":
        "🎚  Musik-EQ: Bässe (Regler)",
    "🎚  Music EQ: low mid (knob)":
        "🎚  Musik-EQ: Untere Mitten (Regler)",
    "🎚  Music EQ: presence (knob)":
        "🎚  Musik-EQ: Präsenz (Regler)",
    "🎚  Music EQ: treble (knob)":
        "🎚  Musik-EQ: Höhen (Regler)",
    "🎚  The music EQ is off: switch it on in the 🎚 card first.":
        "🎚  Der Musik-EQ ist aus: erst in der 🎚-Karte einschalten.",
    "⌨  Keys":
        "⌨  Tasten",
    "Keys: the pads' and the desk's, in one window":
        "Tasten: die der Pads und die des Pults, in einem Fenster",
    "⌨  Desk keys":
        "⌨  Pult-Tasten",
    "⌨  Keys…":
        "⌨  Tasten…",
    "The player's actions on the keyboard, from anywhere in the window — the same ones the 📱 phone and a 🎛 controller run.":
        "Die Aktionen des Players auf der Tastatur, von überall im Fenster — dieselben, die das 📱 Handy und ein 🎛 Controller auslösen.",
    "💡 A Stream Deck or a macro keypad can send F13–F24: no keyboard has them, so they never clash. A MIDI pad goes through 🎛 Controller instead (on Windows via loopMIDI).":
        "💡 Ein Stream Deck oder ein Makro-Keypad kann F13–F24 senden: Keine Tastatur hat sie, also kollidieren sie nie. Ein MIDI-Pad läuft stattdessen über 🎛 Controller (unter Windows über loopMIDI).",
    "↺  Restore defaults":
        "↺  Standard wiederherstellen",
    "⚠ moved to %s": "⚠ verschoben auf %s",
    "⚠ The app uses this key":
        "⚠ Die App nutzt diese Taste",
    "Remove this key": "Diese Taste entfernen",
    "Another key for this action": "Eine weitere Taste für diese Aktion",
    "⚠ Also on %s — that one keeps it":
        "⚠ Auch auf %s — dort bleibt sie",
    "Ctrl + Shift + →":
        "Strg + Umschalt + →",
    "Ctrl + Shift + ←":
        "Strg + Umschalt + ←",
    "Ctrl + Shift + P":
        "Strg + Umschalt + P",
    "Ctrl + Shift + F":
        "Strg + Umschalt + F",
    "Ctrl + Shift + H":
        "Strg + Umschalt + H",
    "Ctrl + Shift + D":
        "Strg + Umschalt + D",
    "Ctrl + Shift + A":
        "Strg + Umschalt + A",
    "Ctrl + Shift + G":
        "Strg + Umschalt + G",
    "Alt + PgUp":
        "Alt + Bild ↑",
    "Alt + PgDown":
        "Alt + Bild ↓",
    "Ctrl + Shift + K":
        "Strg + Umschalt + K",
    "Ctrl + Shift + B":
        "Strg + Umschalt + B",
    "Ctrl + Shift + J":
        "Strg + Umschalt + J",
    "Ctrl + Shift + L":
        "Strg + Umschalt + L",
    "Ctrl + Shift + O":
        "Strg + Umschalt + O",
    "Ctrl + Shift + U":
        "Strg + Umschalt + U",
    "Ctrl + Shift + V":
        "Strg + Umschalt + V",
    "Ctrl + Shift + I":
        "Strg + Umschalt + I",
    "Ctrl + Shift + T":
        "Strg + Umschalt + T",
    "Ctrl + Shift + W":
        "Strg + Umschalt + W",
    "Ctrl + Shift + ↑":
        "Strg + Umschalt + ↑",
    "Ctrl + Shift + ↓":
        "Strg + Umschalt + ↓",
    "Ctrl + Shift + PgUp":
        "Strg + Umschalt + Bild ↑",
    "Ctrl + Shift + PgDown":
        "Strg + Umschalt + Bild ↓",
    "Ctrl + Shift + Home":
        "Strg + Umschalt + Pos1",
    "Ctrl + Shift + X":
        "Strg + Umschalt + X",
    "Shift + Esc":
        "Umschalt + Esc",
    "Ctrl":
        "Strg",
    "Shift":
        "Umschalt",
    "🏷 No class": "🏷 Kein Klassen-Tag",
    "🏷  Leave titles without a class out of generated playlists":
        "🏷  Titel ohne Klasse aus erzeugten Wiedergabelisten heraushalten",
    "Competition titles whose comment carries no class tag are listed\n"
    "under the '🏷 No class' library category either way. Ticked, they\n"
    "also stay out of the generated playlists, the warm-up and the AI search.":
        "Turniertitel ohne Klassen-Tag im Kommentar stehen so oder so in der\n"
        "Bibliothekskategorie '🏷 Kein Klassen-Tag'. Angehakt bleiben sie auch aus\n"
        "den erzeugten Wiedergabelisten, dem Warm-up und der KI-Suche heraus.",
    "🏷 Only with a class": "🏷 Nur mit Klasse",
    "Hide competition titles without a class tag — the class filter\n"
    "shows those for every class.":
        "Turniertitel ohne Klassen-Tag ausblenden — der Klassenfilter\n"
        "zeigt diese bei jeder Klasse.",
    # The count beside the 📚 header.
    "(%d/%d tracks)": "(%d/%d Titel)",
    # The header's tick list: the columns whose caption is a glyph.
    "▶  Play": "▶  Abspielen",
    "⏱  Length": "⏱  Länge",
    "★  Rating": "★  Bewertung",
    # Cell tooltips. QTableWidgetItem is neither a QWidget nor a patched
    # constructor, so these needed an explicit t() at the site before the
    # entry could do anything — two of them were already here and unused.
    "Class tags from the MP3 comment field":
        "Klassen-Tags aus dem MP3-Kommentarfeld",
    "Newest playlist carrying this track":
        "Neueste Wiedergabeliste mit diesem Titel",
    "Never played": "Nie gelaufen",
    "Played, but none of those playlists is dated":
        "Gelaufen, aber keine dieser Wiedergabelisten ist datiert",
    # ── ⚗ the analysis tab of ⚙ Settings ──
    # Its 🐘 Heavy sibling was German already; what stayed English here is
    # everything a count or an availability check goes into, because that
    # makes the finished string unique and no catalog can hold it.
    "⚡ Light — librosa/ffmpeg, works in every install (lite build)":
        "⚡ Leicht — librosa/ffmpeg, läuft in jeder Installation "
        "(Lite-Build)",
    "⚡ Light — ffmpeg, works in every install (player build)":
        "⚡ Leicht — ffmpeg, läuft in jeder Installation (Player-Build)",
    "🔬  Analyze audio (timbre) — %d files to do":
        "🔬  Audio analysieren (Timbre) — %d Dateien offen",
    "🔬  Re-analyze audio (timbre)  ✓ all cached":
        "🔬  Audio neu analysieren (Timbre)  ✓ alles im Cache",
    # The six grey coverage captions. `_index_label` glues the prefix to the
    # coverage, so the PREFIX is the key and the coverage stays data.
    "🎚️  librosa indexed": "🎚️  librosa indiziert",
    "🎼  Chroma indexed": "🎼  Chroma indiziert",
    "📊  Loudness measured": "📊  Lautheit gemessen",
    "🐂  PD highlights detected": "🐂  PD-Höhepunkte erkannt",
    "🔇  Silences probed": "🔇  Stille geprüft",
    "🧠  MERT indexed": "🧠  MERT indiziert",
    # A model that is not there says so — glued on, in both places, so the
    # suffix is its own key.
    "🧠  MERT 'sounds-alike' index":
        "🧠  MERT-Index „klingt ähnlich“",
    "🎙️  Analyze vocals (Demucs)…":
        "🎙️  Gesang analysieren (Demucs)…",
    "  – not installed": "  – nicht installiert",
    # 🎛 The two grey lines under the play sets.
    "The values a heat is run with — pressed to get back to them "
    "after a party list has pulled the panel somewhere else.":
        "Die Werte, mit denen eine Runde läuft — gedrückt, um sie "
        "zurückzuholen, nachdem eine Partyliste das Panel woandershin "
        "gezogen hat.",
    "Applied by itself as soon as you play from the 🤸 Practice / "
    "party list, and switched back when a tournament deck takes over.":
        "Wird von selbst angewandt, sobald du aus der 🤸 Eintanzen-/"
        "Partyliste abspielst, und zurückgeschaltet, wenn ein Turnier-Deck "
        "übernimmt.",
    # 🔇 The sound-card tooltip. The idle seconds went in through an
    # f-string, which is why the caption above it was German and this was not.
    "An onboard sound card un-mutes its output stage the moment an app\n"
    "opens it, and the amplifier carries that hiss across the hall — you\n"
    "hear it start with the app and stop when it closes, whether or not\n"
    "anything is playing.\n\n"
    "Handing the device back after %.0f s of silence takes it "
    "away. The cost is the soft click the card makes re-opening it\n"
    "for the next title, so only switch this on if you hear the hiss.":
        "Eine Onboard-Soundkarte hebt die Stummschaltung ihrer Ausgangsstufe\n"
        "in dem Moment auf, in dem eine App sie öffnet, und der Verstärker\n"
        "trägt dieses Rauschen durch den ganzen Saal — du hörst es mit der\n"
        "App anfangen und mit ihr aufhören, ob gerade etwas läuft oder nicht.\n\n"
        "Das Gerät nach %.0f s Stille zurückzugeben nimmt es weg. Der Preis "
        "ist das leise Klacken der Karte beim erneuten Öffnen\n"
        "für den nächsten Titel, schalte das also nur ein, wenn du das "
        "Rauschen hörst.",
    # ── Toasts built at runtime (i18n.t + %) ──────────────────────────────
    "⚠️  Not read — %s":
        "⚠️  Nicht gelesen — %s",
    "🧹  Removed %d title already in another playlist":
        "🧹  %d Titel entfernt — stand schon in einer anderen Wiedergabeliste",
    "🧹  Removed %d titles already in another playlist":
        "🧹  %d Titel entfernt — standen schon in einer anderen Wiedergabeliste",
    "🔁  Replaced %d duplicate":
        "🔁  %d Duplikat ersetzt",
    "🔁  Replaced %d duplicates":
        "🔁  %d Duplikate ersetzt",
    "⚠  %d duplicate was no longer in its playlist — left as it is":
        "⚠  %d Duplikat stand nicht mehr in seiner Wiedergabeliste — nicht geändert",
    "⚠  %d duplicates were no longer in their playlist — left as they are":
        "⚠  %d Duplikate standen nicht mehr in ihrer Wiedergabeliste — nicht geändert",
    "💾  Saved → %s":
        "💾  Gespeichert → %s",
    "💾  Saved %d competition playlist(s)":
        "💾  %d Turnier-Wiedergabeliste(n) gespeichert",
    "📅  Planned %d competition(s) into %d deck(s)":
        "📅  %d Turnier(e) in %d Deck(s) geplant",
    "📂  Added %d track(s) from %d file(s)":
        "📂  %d Titel aus %d Datei(en) hinzugefügt",
    "📂  Imported %d playlists into %d free slot(s)":
        "📂  %d Wiedergabelisten in %d freie Plätze importiert",
    "this playlist":
        "diese Wiedergabeliste",
    "You picked %d playlist files.\n\nYes: %s goes into %s and the others into the playlists after it, one each. A playlist that holds tracks asks before it is replaced; kept, it passes its file on to the next one.\n\nNo: only %s is imported, into %s.":
        "Du hast %d Playlist-Dateien gewählt.\n\nJa: %s kommt in %s, die anderen in die Wiedergabelisten danach, je eine. Eine Wiedergabeliste mit Titeln fragt, bevor sie ersetzt wird; behältst du sie, gibt sie ihre Datei an die nächste weiter.\n\nNein: Nur %s wird importiert, in %s.",
    "No playlist left for %d file(s), not imported:\n\n%s":
        "Keine Wiedergabeliste mehr frei für %d Datei(en), nicht importiert:\n\n%s",
    "📂  Imported %d playlist file(s)":
        "📂  %d Playlist-Datei(en) importiert",
    "%d extra final-round track(s) kept as backups (stacked under their dance)":
        "%d zusätzliche Finaltitel als Reserve behalten (unter ihrem Tanz gestapelt)",
    "%s line(s) name a file the list already had (imported again, not skipped)":
        "%s Zeile(n) nennen eine Datei, die schon in der Liste war (erneut importiert, nicht übersprungen)",
    "%s file(s) not found on disk":
        "%s Datei(en) nicht auf dem Datenträger gefunden",
    "%s track(s) with no recognizable dance (skipped)":
        "%s Titel ohne erkennbaren Tanz (übersprungen)",
    "%s track(s) left out — no round/dance column to put them in":
        "%s Titel weggelassen — keine Runden-/Tanzspalte, in die sie passen",
    "%s of %s songs":
        "%s von %s Titeln",
    "%s songs":
        "%s Titel",
    "📂 Imported %s · %d round(s) · %d dance(s) (markers)":
        "📂 %s importiert · %d Runde(n) · %d Tanz/Tänze (Marker)",
    "📂 Imported %s · %d round(s) · %d dance(s) (auto-detected)":
        "📂 %s importiert · %d Runde(n) · %d Tanz/Tänze (automatisch erkannt)",
    "📂 Imported %s · %d round(s)":
        "📂 %s importiert · %d Runde(n)",
    "⚠ %d row(s) marked red — play-length / takt issues (hover a red title for details)":
        "⚠ %d Zeile(n) rot markiert — Probleme mit Spieldauer / Takt (Maus auf einen roten Titel zeigt die Details)",
    "🏷  %s is not on disk any more":
        "🏷  %s ist nicht mehr auf dem Datenträger",
    "🏷  Couldn't re-read %s: %s":
        "🏷  %s konnte nicht neu gelesen werden: %s",
    "★  Couldn't store the rating: %s":
        "★  Die Bewertung konnte nicht gespeichert werden: %s",
    "🏷  Couldn't store the tags: %s":
        "🏷  Die Tags konnten nicht gespeichert werden: %s",
    "🏷  Custom was not mapped — the tags are still being read. Try again in a moment.":
        "🏷  Custom wurde nicht zugeordnet — die Tags werden noch gelesen. Versuch es gleich noch einmal.",
    "🏷  Edit tags…": "🏷  Tags bearbeiten…",
    "🏷  Edit tags of %d tracks…": "🏷  Tags von %d Titeln bearbeiten…",
    "%d tracks — a field they differ in is kept per track until you change it.":
        "%d Titel — ein Feld, in dem sie sich unterscheiden, bleibt je Titel "
        "erhalten, bis du es änderst.",
    "keep (differs per track)": "beibehalten (je Titel verschieden)",
    "no stars": "keine Sterne",
    "Stars:": "Sterne:",
    "Classes:": "Klassen:",
    "None ticked = suits every class.": "Keine angehakt = passt zu jeder Klasse.",
    "Instrumental (no vocals)": "Instrumental (ohne Gesang)",
    "differs per track — typing here replaces them all":
        "je Titel verschieden — eine Eingabe hier ersetzt sie bei allen",
    "e.g. classic, vocal_f": "z. B. classic, vocal_f",
    "Markers:": "Marker:",
    "Add this marker, or take it out again":
        "Diesen Marker hinzufügen oder wieder herausnehmen",
    "↺  Back to the file's tags": "↺  Zurück zu den Tags der Datei",
    "Forget every change made here in the app — stars, classes,\n"
    "instrumental, markers and Custom read from the MP3 again.":
        "Alle hier in der App gemachten Änderungen vergessen — Sterne, Klassen,\n"
        "Instrumental, Marker und Custom werden wieder aus der MP3 gelesen.",
    "Filled from the MP3 tag %s. What is typed here wins over it.":
        "Gefüllt aus dem MP3-Tag %s. Was hier eingegeben wird, hat Vorrang.",
    "Kept in the app only. Right-click a column header to fill it from an MP3 tag.":
        "Nur in der App gespeichert. Ein Rechtsklick auf einen Spaltenkopf füllt "
        "es aus einem MP3-Tag.",
    "Changed in the Custom field on the first tab":
        "Wird im Feld Custom auf dem ersten Reiter geändert",
    "Map Custom to an MP3 tag…": "Custom einem MP3-Tag zuordnen…",
    "🏷  Custom field": "🏷  Feld Custom",
    "🏷  Fill Custom from this tag": "🏷  Custom aus diesem Tag füllen",
    "In none of the %d sampled MP3s": "In keiner der %d geprüften MP3s",
    "The old tag's comment is read only: a value typed in the app stays in the app.":
        "Der Kommentar des alten Tags kann nur gelesen werden: ein in der App eingetippter Wert bleibt in der App.",
    "In %d of %d sampled MP3s, e.g. “%s”": "In %d von %d geprüften MP3s, z. B. „%s“",
    "The Custom column shows this tag of each MP3. A value typed in the "
    "🏷 editor wins over it, and on Save it can be written into it.":
        "Die Spalte Custom zeigt diesen Tag jeder MP3. Ein im 🏷-Editor "
        "eingegebener Wert hat Vorrang und kann beim Speichern hineingeschrieben werden.",
    "In the app only": "Nur in der App",
    "Frame:": "Feld:",
    "Description:": "Beschreibung:",
    "e.g. ultramixer_last_played": "z. B. ultramixer_last_played",
    "Custom — a free field per track, typed in the 🏷 editor.\n"
    "Right-click the header to fill it from an MP3 tag.":
        "Custom — ein freies Feld je Titel, eingegeben im 🏷-Editor.\n"
        "Rechtsklick auf den Spaltenkopf füllt es aus einem MP3-Tag.",
    "Custom goes into the tag it is mapped to.":
        "Custom kommt in den Tag, dem es zugeordnet ist.",
    "Extended tags": "Erweiterte Tags",
    "Every frame of the MP3, written straight into the file on Save. "
    "The fields of the form on the first tab are changed there.":
        "Jedes Feld der MP3, beim Speichern direkt in die Datei geschrieben. "
        "Die Felder des Formulars auf dem ersten Reiter werden dort geändert.",
    "Changed in the form on the first tab": "Wird im Formular auf dem ersten Reiter geändert",
    "In the MP3 file": "In der MP3-Datei",
    "In the app": "In der App",
    "In the app's database": "In der Datenbank der App",
    "Kept in the app only — the file itself is not changed.":
        "Nur in der App gespeichert — die Datei selbst bleibt unverändert.",
    "Only for MP3 files on disk": "Nur für MP3-Dateien auf dem Datenträger",
    "Covers differ": "Cover unterschiedlich",
    "Cover can't be shown": "Cover lässt sich nicht anzeigen",
    "No cover": "Kein Cover",
    "< keep >": "< beibehalten >",
    "< blank >": "< leer >",
    # The form's labels (gui.dialogs.tag_edit_dialog._FORM_ROWS); Album:, Track:,
    # Genre: and Replay Gain: are the same in German.
    "Title:": "Titel:",
    "Artist:": "Interpret:",
    "Year:": "Jahr:",
    "Track:": "Titelnr.:",
    "Comment:": "Kommentar:",
    "Album artist:": "Album-Interpret:",
    "Composer:": "Komponist:",
    "Disc number:": "CD-Nummer:",
    "Description": "Beschreibung",
    "Value": "Wert",
    "➕  Add field": "➕  Feld hinzufügen",
    "Only for an MP3 file on disk": "Nur für eine MP3-Datei auf dem Datenträger",
    "Couldn't read the MP3 tags: %s": "Die MP3-Tags konnten nicht gelesen werden: %s",
    "🏷  Reading the tags of %d titles…": "🏷  Die Tags von %d Titeln werden gelesen…",
    "🏷  Writing the tags…": "🏷  Tags werden geschrieben…",
    "🏷  Stopped after %d of %d titles. The others are unchanged.":
        "🏷  Nach %d von %d Titeln angehalten. Die übrigen sind unverändert.",
    "Can only be removed, not edited here": "Lässt sich hier nur entfernen, nicht bearbeiten",
    "🏷  %s is in the player — stop it to write its MP3 tags":
        "🏷  %s ist im Player — erst stoppen, dann lassen sich die MP3-Tags schreiben",
    "🏷  Couldn't write the MP3 tags: %s":
        "🏷  Die MP3-Tags konnten nicht geschrieben werden: %s",
    "🏷  Tags of %d tracks":
        "🏷  Tags von %d Titeln",
    "Also write these into the MP3 file":
        "Diese auch in die MP3-Datei schreiben",
    "Stars go into the Windows rating; classes, instrumental and markers into the comment, where other programs see them too. Unticked, they stay in the app only.":
        "Sterne kommen in die Windows-Bewertung, Klassen, Instrumental und Marker in den Kommentar, wo auch andere Programme sie sehen. Ohne Haken bleiben sie nur in der App.",
    "stars": "Sterne",
    "custom": "Custom",
    # ID3 frame names (planner.music.id3_frames.FRAME_NAMES); Title/Artist exist above.
    "Custom text": "Eigener Text",
    "Comment": "Kommentar",
    "Plays": "Gespielt",
    "Reset the play counters": "Zähler für Gespielt zurücksetzen",
    "How often the title has played in the last 24 hours, in any list\n"
    "Right-click the header to reset the counters":
        "Wie oft der Titel in den letzten 24 Stunden gespielt wurde, aus jeder Liste\n"
        "Rechtsklick auf den Spaltenkopf setzt die Zähler zurück",
    "Custom link": "Eigener Link",
    "Rating": "Bewertung",
    "Picture": "Bild",
    "Private data": "Private Daten",
    "Embedded object": "Eingebettetes Objekt",
    "CD identifier": "CD-Kennung",
    "Unique file id": "Eindeutige Datei-ID",
    "Lyrics": "Liedtext",
    "Play count": "Wiedergabezähler",
    "Volume adjustment": "Lautstärkeanpassung",
    "Grouping": "Gruppierung",
    "Subtitle": "Untertitel",
    "Album artist": "Album-Interpret",
    "Conductor": "Dirigent",
    "Remixed by": "Remix von",
    "Key": "Tonart",
    "Composer": "Komponist",
    "Lyricist": "Texter",
    "Track number": "Titelnummer",
    "Disc number": "CD-Nummer",
    "Year": "Jahr",
    "Recording date": "Aufnahmedatum",
    "Publisher": "Verlag",
    "Language": "Sprache",
    "Length (ms)": "Länge (ms)",
    "Encoded by": "Kodiert von",
    "Encoder settings": "Encoder-Einstellungen",
    "Media type": "Medientyp",
    "Grouping (iTunes)": "Gruppierung (iTunes)",
    "Comment of the old tag": "Kommentar des alten Tags",
    "🏷  %s: tags unchanged":
        "🏷  %s: Tags unverändert",
    "⚠  Track no longer in any open deck":
        "⚠  Der Titel ist in keinem offenen Deck mehr",
    "🗑  Removed “%s” from 1 slot — Ctrl+Z undoes":
        "🗑  „%s“ aus 1 Platz entfernt — Strg+Z macht es rückgängig",
    "🗑  Removed “%s” from %d slots — Ctrl+Z undoes":
        "🗑  „%s“ aus %d Plätzen entfernt — Strg+Z macht es rückgängig",
    "↺  Replaced “%s” with “%s” in 1 slot — Ctrl+Z undoes":
        "↺  „%s“ durch „%s“ ersetzt, an 1 Platz — Strg+Z macht es rückgängig",
    "↺  Replaced “%s” with “%s” in %d slots — Ctrl+Z undoes":
        "↺  „%s“ durch „%s“ ersetzt, an %d Plätzen — Strg+Z macht es rückgängig",
    "🧭  Fixed %d track path":
        "🧭  %d Titelpfad repariert",
    "🧭  Fixed %d track paths":
        "🧭  %d Titelpfade repariert",
    "🧭  Moved %d track onto the Reference path":
        "🧭  %d Titel auf den Referenzpfad verschoben",
    "🧭  Moved %d tracks onto the Reference path":
        "🧭  %d Titel auf den Referenzpfad verschoben",
    "No tracks in the visible playlists or the wishlists.":
        "Keine Titel in den sichtbaren Wiedergabelisten oder den Wunschlisten.",
    "Checked %d tracks — %d already valid.":
        "%d Titel geprüft — %d bereits gültig.",
    "🧭  Relocated %d broken reference to their real files (Ctrl+Z undoes).":
        "🧭  %d defekter Verweis auf die echte Datei umgelenkt (Strg+Z macht es rückgängig).",
    "🧭  Relocated %d broken references to their real files (Ctrl+Z undoes).":
        "🧭  %d defekte Verweise auf die echten Dateien umgelenkt (Strg+Z macht es rückgängig).",
    "⚠  %d still unresolved — no matching file in the library:":
        "⚠  %d weiterhin ungelöst — keine passende Datei in der Bibliothek:",
    "⚠  %d valid track is not on the Reference path %s":
        "⚠  %d gültiger Titel liegt nicht im Referenzpfad %s",
    "⚠  %d valid tracks are not on the Reference path %s":
        "⚠  %d gültige Titel liegen nicht im Referenzpfad %s",
    "↪ %d has a copy there — 🧭 Fix swaps them in the playlists.":
        "↪ %d hat dort eine Kopie — 🧭 Reparieren tauscht sie in den Wiedergabelisten aus.",
    "↪ %d have a copy there — 🧭 Fix swaps them in the playlists.":
        "↪ %d haben dort eine Kopie — 🧭 Reparieren tauscht sie in den Wiedergabelisten aus.",
    "⚠ %d has no copy there:":
        "⚠ %d hat dort keine Kopie:",
    "⚠ %d have no copy there:":
        "⚠ %d haben dort keine Kopie:",
    "✅  All track paths are valid.":
        "✅  Alle Titelpfade sind gültig.",
    "🎛  Re-pointed %d cartwall pad at its real sample.":
        "🎛  %d Cartwall-Pad auf sein echtes Sample umgestellt.",
    "🎛  Re-pointed %d cartwall pads at their real samples.":
        "🎛  %d Cartwall-Pads auf ihre echten Samples umgestellt.",
    "🧭  Fixed 1 path in 1 file":
        "🧭  1 Pfad in 1 Datei repariert",
    "🧭  Fixed %d paths in 1 file":
        "🧭  %d Pfade in 1 Datei repariert",
    "🧭  Fixed %d paths in %d files":
        "🧭  %d Pfade in %d Dateien repariert",
    "🧹  Removed %d track(s) already in a playlist":
        "🧹  %d Titel entfernt — schon in einer Wiedergabeliste",
    "↺  This is the last %s in the list, nothing to swap with":
        "↺  Das ist der letzte Titel für %s in der Liste, kein Tausch möglich",
    "🔍  No title matching “%s”":
        "🔍  Kein Titel passt zu „%s“",
    "🔁  Marked %d track for replace":
        "🔁  %d Titel zum Ersetzen markiert",
    "🔁  Marked %d tracks for replace":
        "🔁  %d Titel zum Ersetzen markiert",
    "🔁  Unmarked %d track":
        "🔁  Markierung von %d Titel entfernt",
    "🔁  Unmarked %d tracks":
        "🔁  Markierung von %d Titeln entfernt",
    "📌  Pin — keep this title when the round is re-rolled":
        "📌  Anheften — Titel beim Neuwürfeln der Runde behalten",
    "📌  Unpin": "📌  Lösen",
    "📌  Pinned — unpin the title to re-roll it":
        "📌  Angeheftet — zum Neuwürfeln erst lösen",
    "📌  Pinned %d title — the round's ↻ keeps it":
        "📌  %d Titel angeheftet — das ↻ der Runde behält ihn",
    "📌  Pinned %d titles — the round's ↻ keeps them":
        "📌  %d Titel angeheftet — das ↻ der Runde behält sie",
    "📌  Unpinned %d title":
        "📌  %d Titel gelöst",
    "📌  Unpinned %d titles":
        "📌  %d Titel gelöst",
    # 🚦 Ready? — the event pre-flight (planner/event/readiness.py)
    "🚦  Check ▾": "🚦  Prüfen ▾",
    "🚦 Ready? — the pre-flight before the event, one traffic light per\n"
    "check: missing files, loudness, silence probe, Paso Doble highlights,\n"
    "duplicates and the music check, each with its fix.\n"
    "The menu also opens 🔁 Check duplicates, 🎵 Check music and\n"
    "🧭 Fix paths on their own.":
        "🚦 Bereit? — der Check vor der Veranstaltung, eine Ampel pro\n"
        "Prüfung: fehlende Dateien, Lautheit, Stille-Prüfung, Paso-Doble-\n"
        "Highlights, Doppelte und die Musikprüfung, jeweils mit der Behebung.\n"
        "Das Menü öffnet außerdem 🔁 Doppelte prüfen, 🎵 Musik prüfen und\n"
        "🧭 Pfade reparieren einzeln.",
    "🚦  Ready?": "🚦  Bereit?",
    "Pre-flight before the event, one traffic light per check — over every\n"
    "deck that holds titles and the Practice list, each with its fix.\n"
    "A heading in the report opens its full tool.":
        "Check vor der Veranstaltung, eine Ampel pro Prüfung — über jedes\n"
        "Deck mit Titeln und die Eintanzen-Liste, jeweils mit der Behebung.\n"
        "Eine Überschrift im Bericht öffnet das ganze Werkzeug.",
    "No tempo, length or round-structure problem in the decks.":
        "Kein Problem mit Tempo, Länge oder Rundenaufbau in den Decks.",
    "%d titles with a tempo or length problem: %s":
        "%d Titel mit einem Tempo- oder Längenproblem: %s",
    "%d playlists with uneven rounds or heats: %s":
        "%d Wiedergabelisten mit ungleichen Runden oder Gruppen: %s",
    "🎵  Show the report…": "🎵  Bericht zeigen…",
    "Click the heading to open the full tool.":
        "Ein Klick auf die Überschrift öffnet das ganze Werkzeug.",
    "🚦  Ready for the event?": "🚦  Bereit für die Veranstaltung?",
    "🟢  Ready — every check is green.": "🟢  Bereit — jede Prüfung ist grün.",
    "🟡  Playable, with loose ends.": "🟡  Spielbar, mit offenen Punkten.",
    "🔴  Not ready — some titles will not play.":
        "🔴  Nicht bereit — manche Titel werden nicht spielen.",
    "🧭  Fix paths…": "🧭  Pfade reparieren…",
    "📊  Measure loudness…": "📊  Lautheit messen…",
    "🐂  Find highlights…": "🐂  Highlights finden…",
    "🔁  Resolve duplicates…": "🔁  Doppelte auflösen…",
    "📁  Music files": "📁  Musikdateien",
    "Every title is where the list says.": "Jeder Titel liegt dort, wo die Liste sagt.",
    "%d titles are not on the Reference path.": "%d Titel liegen nicht auf dem Referenzpfad.",
    "%d have a copy there — 🧭 Fix paths swaps them in.":
        "%d haben dort eine Kopie — 🧭 Pfade reparieren tauscht sie ein.",
    "%d have no copy there: %s": "%d haben dort keine Kopie: %s",
    "Drive %s is not connected — %d titles live there.":
        "Laufwerk %s ist nicht angeschlossen — %d Titel liegen dort.",
    "%d titles not found: %s": "%d Titel nicht gefunden: %s",
    "🎶  Playlists": "🎶  Wiedergabelisten",
    "Nothing to play yet — load or build a playlist first.":
        "Noch nichts zu spielen — erst eine Wiedergabeliste laden oder erstellen.",
    "📊  Loudness": "📊  Lautheit",
    "Every title is measured — 🔊 Equalize volume can stay on.":
        "Jeder Titel ist gemessen — 🔊 Lautstärke angleichen kann an bleiben.",
    "%d of %d titles have no loudness measurement — 🔊 Equalize volume stays off.":
        "%d von %d Titeln haben keine Lautheitsmessung — 🔊 Lautstärke angleichen bleibt aus.",
    "🔇  Silence probe": "🔇  Stille-Prüfung",
    "Every title is probed — playback skips its silent edges.":
        "Jeder Titel ist geprüft — die Wiedergabe überspringt seine stillen Ränder.",
    "%d of %d titles are not probed — each is decoded when it starts.":
        "%d von %d Titeln sind nicht geprüft — jeder wird beim Start dekodiert.",
    "🐂  Paso Doble highlights": "🐂  Paso-Doble-Highlights",
    "Every Paso Doble knows its highlights.": "Jeder Paso Doble kennt seine Highlights.",
    "No Paso Doble in tonight's lists.": "Kein Paso Doble in den heutigen Listen.",
    "%d of %d Paso Dobles have no highlights — 🐂 cannot stop at one.":
        "%d von %d Paso Dobles haben keine Highlights — 🐂 kann an keinem stoppen.",
    "🔁  Duplicates": "🔁  Doppelte",
    "%d duplicates across the decks and the Practice list.":
        "%d Doppelte über die Decks und die Eintanzen-Liste.",
    "No title is planned twice.": "Kein Titel ist doppelt eingeplant.",
    "🧹  Removed %d duplicate title":
        "🧹  %d doppelten Titel entfernt",
    "🧹  Removed %d duplicate titles":
        "🧹  %d doppelte Titel entfernt",
    "⭐  Moved %d track(s) to the wishlist":
        "⭐  %d Titel auf die Wunschliste verschoben",
    "⭐  Added %d track(s) to the wishlist":
        "⭐  %d Titel zur Wunschliste hinzugefügt",
    "  ·  ⚠ %d already in a playlist (duplicate)":
        "  ·  ⚠ %d schon in einer Wiedergabeliste (Duplikat)",
    "➕  Added %d track(s)":
        "➕  %d Titel hinzugefügt",
    "➕  Added %d track(s) — rounds re-cut":
        "➕  %d Titel hinzugefügt — Runden neu aufgeteilt",
    "🎯  Placed %d track(s)":
        "🎯  %d Titel platziert",
    "  (%d skipped — no free slot)":
        "  (%d übersprungen — kein freier Platz)",
    "… plus %d more":
        "… und %d weitere",
    "🔁  Replaced “%s” with “%s”":
        "🔁  „%s“ durch „%s“ ersetzt",
    "⚠  “%s” is already in this playlist — not replaced":
        "⚠  „%s“ ist schon in dieser Wiedergabeliste — nicht ersetzt",
    "🔁  Replaced %d track(s)":
        "🔁  %d Titel ersetzt",
    "🔁  Replaced %d, ➕ added %d track(s)":
        "🔁  %d ersetzt, ➕ %d Titel hinzugefügt",
    "  (%s — skipped)":
        "  (%s — übersprungen)",
    "Duplicates in this list":
        "Duplikate in dieser Liste",
    "Duplicate songs in this list, in running order.<br><span style='color:#666'>🟰 <b>Exact</b> = identical audio. ≈ <b>Similar</b> = same title, a different recording. Keep the ones you want; switch the others to <b>Replace</b> and pick a track for each, or to <b>Remove</b>.</span>":
        "Doppelte Titel in dieser Liste, in Spielreihenfolge.<br><span style='color:#666'>🟰 <b>Exakt</b> = identisches Audio. ≈ <b>Ähnlich</b> = gleicher Titel, andere Aufnahme. Behalte die gewünschten; stelle die anderen auf <b>Ersetzen</b> und wähle je einen Titel, oder auf <b>Entfernen</b>.</span>",
    "Duplicate songs across your open playlist(s), in playlist order.":
        "Doppelte Titel in deinen offenen Playlists, in Playlist-Reihenfolge.",
    "🎼  Comparing recordings…":
        "🎼  Aufnahmen werden verglichen…",
    "These dropped titles are in the list already. What should happen to each?":
        "Diese abgelegten Titel sind schon in der Liste. Was soll mit jedem passieren?",
    "🟰  Same audio":
        "🟰  Gleiches Audio",
    "≈  Same title or recording":
        "≈  Gleicher Titel oder gleiche Aufnahme",
    "In the list: %s":
        "In der Liste: %s",
    "Dropped: %s":
        "Abgelegt: %s",
    "Skip":
        "Überspringen",
    "Tab moves through the titles · S = skip · R = replace · E / B = keep both": "Tab wechselt zwischen den Titeln · S = überspringen · R = ersetzen · E / B = beide behalten",
    "K = keep · R = replace · D / X = remove": "K = behalten · R = ersetzen · D / X = entfernen",
    "%d already planned":
        "%d schon eingeplant",
    "%d with no dance":
        "%d ohne Tanz",
    "⚠  Couldn't tell what dance “%s” is — nothing added":
        "⚠  Welcher Tanz „%s“ ist, war nicht zu erkennen — nichts hinzugefügt",
    "⚠  “%s” is already in this playlist — nothing added":
        "⚠  „%s“ ist schon in dieser Wiedergabeliste — nichts hinzugefügt",
    "Nothing added — %s":
        "Nichts hinzugefügt — %s",
    "TSO tempo equalize → on":
        "TSO-Tempoangleich → an",
    "TSO tempo equalize → off":
        "TSO-Tempoangleich → aus",
    "🎉  Party set — %s":
        "🎉  Party-Set — %s",
    "🏆  Tournament set — %s":
        "🏆  Turnier-Set — %s",
    "🎚  Own settings — %s":
        "🎚  Eigene Einstellungen — %s",
    "🎉  Party set applied":
        "🎉  Party-Set übernommen",
    "🎉  Party set off — earlier values back":
        "🎉  Party-Set aus — vorherige Werte zurück",
    "🏆  Tournament set off — earlier values back":
        "🏆  Turnier-Set aus — vorherige Werte zurück",
    "🎉  Party set stays on — no earlier values to go back to":
        "🎉  Party-Set bleibt an — keine vorherigen Werte zum Zurückkehren",
    "🏆  Tournament set stays on — no earlier values to go back to":
        "🏆  Turnier-Set bleibt an — keine vorherigen Werte zum Zurückkehren",
    "change a value by hand, or press the other set":
        "einen Wert von Hand ändern oder das andere Set drücken",
    "🏆  Tournament set applied":
        "🏆  Turnier-Set übernommen",
    "nothing to change":
        "nichts zu ändern",
    ", running at %s":
        ", Uhr steht auf %s",
    "🕒  Timetable saved — %d entries":
        "🕒  Zeitplan gespeichert — %d Einträge",
    ", fading every %ss":
        ", Überblendung alle %s s",
    "play length → %s":
        "Spieldauer → %s",
    "fade-out → %s s":
        "Ausblenden → %s s",
    "auto-advance → on":
        "Automatisch zum nächsten Titel → an",
    "auto-advance → off":
        "Automatisch zum nächsten Titel → aus",
    "pause between songs → on":
        "Pause zwischen den Titeln → an",
    "pause between songs → off (no break music)":
        "Pause zwischen den Titeln → aus (keine Pausenmusik)",
    "announce next dance → on":
        "Nächsten Tanz ansagen → an",
    "announce next dance → off":
        "Nächsten Tanz ansagen → aus",
    "double-click → asks before it stops a title":
        "Doppelklick → fragt, bevor er einen Titel anhält",
    "double-click → stops a title without asking":
        "Doppelklick → hält einen Titel ohne Nachfrage an",
    "🐂 Paso Doble highlight stop → on":
        "🐂 Paso Doble: Stopp am Höhepunkt → an",
    "🐂 Paso Doble highlight stop → off":
        "🐂 Paso Doble: Stopp am Höhepunkt → aus",
    "🐂 Paso Doble start after → %s s":
        "🐂 Paso Doble: Start nach → %s s",
    "🐂 Paso Doble stop after highlight → %d":
        "🐂 Paso Doble Stopp nach Highlight → %d",
    "📌 Session saved — decks, wishlists, 🎛 cartwall and layout.":
        "📌 Sitzung gespeichert — Decks, Wunschlisten, 🎛 Cartwall und Layout.",

    # ── Status bar and message boxes built at runtime (i18n.t + %) ───────────
    "Error generating playlist: %s":
        "Fehler beim Erzeugen der Wiedergabeliste: %s",
    "  (iteration %d)":
        "  (Iteration %d)",
    " — from %s":
        " — aus %s",
    "Generated %d songs — %s, %s, %s":
        "%d Titel erzeugt — %s, %s, %s",
    "Skipped competition(s):":
        "Übersprungene Turniere:",
    "📅 Day plan: %d generated, %d skipped":
        "📅 Tagesplan: %d erzeugt, %d übersprungen",
    "📅 Day plan: %d competition(s) generated":
        "📅 Tagesplan: %d Turnier(e) erzeugt",
    "Seeding '%s' from past playlists…":
        "Befülle „%s“ aus früheren Wiedergabelisten…",
    "Error reading past playlists: %s":
        "Fehler beim Lesen früherer Wiedergabelisten: %s",
    "Generated %d songs — %s":
        "%d Titel erzeugt — %s",
    "Timbre similarity on for ↺ regenerations":
        "Timbre-Ähnlichkeit an für ↺ Neuwürfeln",
    "Timbre similarity off for ↺ regenerations":
        "Timbre-Ähnlichkeit aus für ↺ Neuwürfeln",
    "Building '%s' playlist…":
        "Erzeuge Wiedergabeliste „%s“…",
    "No tracks matched theme '%s'.":
        "Kein Titel passt zum Thema „%s“.",
    "Decade themes require year tags in your MP3s; you can also map\nsongs to themes in themes.json (track_themes).":
        "Jahrzehnt-Themen brauchen Jahres-Tags in deinen MP3s; du kannst Titel\nauch in themes.json (track_themes) Themen zuordnen.",
    "No tracks matched '%s'.":
        "Kein Titel passt zu „%s“.",
    "Theme '%s' — %d tracks":
        "Thema „%s“ — %d Titel",
    "🤸 Building %s…":
        "🤸 Erzeuge %s…",
    "Building %s…":
        "Erzeuge %s…",
    "%s — %d tracks":
        "%s — %d Titel",
    "🔀 %s shuffled — %d tracks":
        "🔀 %s gemischt — %d Titel",
    "🤸 Practice: nothing loadable from %s":
        "🤸 Eintanzen: nichts Ladbares in %s",
    "🎧 Nothing loadable from %s":
        "🎧 Nichts Ladbares in %s",
    "🤖 %d/%d slots filled by %s":
        "🤖 %d/%d Plätze gefüllt von %s",
    "🤖 %d tracks by %s":
        "🤖 %d Titel von %s",
    "%s not installed":
        "%s ist nicht installiert",
    "Build %s index":
        "%s-Index aufbauen",
    "Build the %s index over %s tracks from %s?":
        "Den %s-Index über %s Titel aus %s aufbauen?",
    "Analyses the melody/harmony of each track once (slow the first time, then cached).":
        "Analysiert Melodie/Harmonie jedes Titels einmal (beim ersten Mal langsam, danach gespeichert).",
    "Loads a neural model and embeds each track once (slow the first time, then cached).":
        "Lädt ein neuronales Modell und bettet jeden Titel einmal ein (beim ersten Mal langsam, danach gespeichert).",
    "Reuses anything already computed.":
        "Bereits Berechnetes wird wiederverwendet.",
    "Building %s index…":
        "%s-Index wird aufgebaut…",
    "%s indexing failed":
        "%s-Indizierung fehlgeschlagen",
    "All %d file(s) failed to embed.\n\nFirst error:\n%s\n\nSee the console log for the full traceback.":
        "Keine der %d Datei(en) ließ sich einbetten.\n\nErster Fehler:\n%s\n\nDen vollständigen Traceback zeigt das Konsolen-Log.",
    "unknown":
        "unbekannt",
    "%s indexing failed.":
        "%s-Indizierung fehlgeschlagen.",
    "%s index built — %d embedded, %d failed.":
        "%s-Index aufgebaut — %d eingebettet, %d fehlgeschlagen.",
    "%s index built — %d embedded.":
        "%s-Index aufgebaut — %d eingebettet.",
    "%s index ready":
        "%s-Index bereit",
    "Embedded %d track(s) (%d failed — see log).":
        "%d Titel eingebettet (%d fehlgeschlagen — siehe Log).",
    "Embedded %d track(s).":
        "%d Titel eingebettet.",
    "The %s method is now ready in the Similar-Tracks window.":
        "Die Methode %s ist jetzt im Fenster „Ähnliche Titel“ verfügbar.",
    "%s indexing cancelled — %d embedded so far (cached).":
        "%s-Indizierung abgebrochen — bisher %d eingebettet (gespeichert).",
    "Library error: %s":
        "Bibliotheksfehler: %s",
    "Analyzing %s …":
        "Analysiere %s …",
    "⏳ Still busy with the last job — try again when it is done.":
        "⏳ Der letzte Auftrag läuft noch — versuch es, wenn er fertig ist.",
    "Only %s of %s tracks are analyzed so far (analysis is still running). Let analysis finish and try again.":
        "Erst %s von %s Titeln sind analysiert (die Analyse läuft noch). Lass die Analyse fertig laufen und versuch es dann noch einmal.",
    "Only %s of %s tracks are analyzed so far. Let analysis finish and try again.":
        "Erst %s von %s Titeln sind analysiert. Lass die Analyse fertig laufen und versuch es dann noch einmal.",
    "Global search is on but the repository isn't analyzed yet — open ⚙ Settings → “Build / refresh global audio index”.":
        "Die globale Suche ist an, aber das Repository ist noch nicht analysiert — öffne ⚙ Einstellungen → „Globalen Audio-Index aufbauen / auffrischen“.",
    "No tracks are analyzed yet — run 'Analyze Audio' first.":
        "Noch kein Titel ist analysiert — führe zuerst „Audio analysieren“ aus.",
    "All tracks are analyzed — this file just has no close match.":
        "Alle Titel sind analysiert — zu dieser Datei gibt es einfach keinen nahen Treffer.",
    "No similar tracks found in %s.":
        "Keine ähnlichen Titel gefunden (%s).",
    "Found %d similar to %s (%s)":
        "%d ähnliche Titel zu %s gefunden (%s)",
    "Global library ready from cache — %s files.":
        "Globale Bibliothek aus dem Cache geladen — %s Dateien.",
    "Global index: %s files, %s analyzed.":
        "Globaler Index: %s Dateien, %s analysiert.",
    "Scanning repository… %s/%s  (%s left)":
        "Repository wird gescannt… %s/%s  (%s übrig)",
    "Remove cached data of deleted music files and compact %s (%s MB)?":
        "Gespeicherte Daten gelöschter Musikdateien entfernen und %s (%s MB) verdichten?",
    "Feature vectors, embeddings and loudness of files that no longer exist on disk are removed for good (they would simply be re-analyzed if the files ever come back). Compacting can take a few minutes.":
        "Merkmalsvektoren, Embeddings und Lautheit von Dateien, die es auf der Platte nicht mehr gibt, werden endgültig entfernt (tauchen die Dateien wieder auf, werden sie einfach neu analysiert). Das Verdichten kann einige Minuten dauern.",
    "deleted tracks":
        "gelöschte Titel",
    "tag records":
        "Tag-Einträge",
    "feature vectors":
        "Merkmalsvektoren",
    "AI embeddings":
        "KI-Embeddings",
    "loudness values":
        "Lautheitswerte",
    "silence maps":
        "Stille-Karten",
    "vocal shares":
        "Gesangsanteile",
    "noise floors":
        "Grundrauschen",
    "playlist index entries":
        "Wiedergabelisten-Indexeinträge",
    "stale index markers":
        "veraltete Index-Marker",
    "🧹 Database compacted: %s MB → %s MB (%s MB freed).":
        "🧹 Datenbank verdichtet: %s MB → %s MB (%s MB frei geworden).",
    "Removed rows: %s.":
        "Entfernte Zeilen: %s.",
    "none — everything is still in use":
        "keine — alles wird noch gebraucht",
    "Cleanup did not run:":
        "Das Aufräumen ist nicht gelaufen:",
    "🗑  Reset database…":
        "🗑  Datenbank zurücksetzen…",
    "Empty chosen parts of the database: the tags read from the files,\nthe audio analysis, your own data. A dialog asks which; your own\ndata is backed up first, and the app restarts afterwards.":
        "Gewählte Teile der Datenbank leeren: die aus den Dateien gelesenen Tags,\ndie Audio-Analyse, deine eigenen Daten. Ein Dialog fragt, welche; deine\neigenen Daten werden vorher gesichert, danach startet die App neu.",
    "🗑  Reset database":
        "🗑  Datenbank zurücksetzen",
    "🗑 Reset database":
        "🗑 Datenbank zurücksetzen",
    "🏷  Tags read from the music files":
        "🏷  Aus den Musikdateien gelesene Tags",
    "🎚  Audio analysis":
        "🎚  Audio-Analyse",
    "✋  My own data":
        "✋  Meine eigenen Daten",
    "Dance, BPM, class and title of every file, the file list and the learned playlist index. The next library scan reads them again (minutes).":
        "Tanz, BPM, Klasse und Titel jeder Datei, die Dateiliste und der gelernte Wiedergabelisten-Index. Der nächste Bibliotheks-Scan liest sie neu (Minuten).",
    "Features, AI embeddings, loudness, silences, waveforms, vocal shares and detected PD highlights. ⚗ Analysis builds them again (hours).":
        "Features, KI-Embeddings, Lautheit, Pausen, Wellenformen, Gesangsanteile und erkannte PD-Highlights. ⚗ Analyse baut sie neu auf (Stunden).",
    "Your tag edits, hand-set PD marks and the 📜 play log. Nothing rebuilds them; only ♻ Restore user data backup brings them back.":
        "Deine Tag-Änderungen, von Hand gesetzte PD-Marken und das 📜 Abspielprotokoll. Nichts baut sie neu auf; nur ♻ Sicherung der eigenen Daten zurückholen bringt sie wieder.",
    "Empty the chosen parts of the database. Your own data is backed up first either way, and the app restarts afterwards.":
        "Die gewählten Teile der Datenbank leeren. Deine eigenen Daten werden in jedem Fall vorher gesichert, und die App startet danach neu.",
    "Reset and restart":
        "Zurücksetzen und neu starten",
    "Resetting database…":
        "Datenbank wird zurückgesetzt…",
    "The app still shows the old data until it restarts. Restart now?":
        "Die App zeigt die alten Daten, bis sie neu startet. Jetzt neu starten?",
    "Reset did not run:":
        "Das Zurücksetzen ist nicht gelaufen:",
    "<b>Excluded folders</b> — titles in these folders and below stay out of the library, one folder per line:":
        "<b>Ausgeschlossene Ordner</b> — Titel in diesen Ordnern und darunter bleiben aus der Bibliothek draußen, ein Ordner pro Zeile:",
    "Left out of ⭐ Favorites and 🌐 Whole library alike: not shown, not\nsearched, never suggested. Nothing on disk changes, and the tags\nread so far stay cached, so a folder taken off the list is back\nafter a restart.":
        "Fehlt in ⭐ Favoriten und 🌐 Ganze Bibliothek gleichermaßen: nicht angezeigt,\nnicht durchsucht, nie vorgeschlagen. Auf der Platte ändert sich nichts, und\ndie bisher gelesenen Tags bleiben gespeichert, ein Ordner, der von der Liste\nverschwindet, ist nach einem Neustart wieder da.",
    "Hide a folder from the library":
        "Einen Ordner in der Bibliothek ausblenden",
    "🙈 Excluded folders":
        "🙈 Ausgeschlossene Ordner",
    "The library is loaded when the app starts, so the excluded folders change with the next start.\n\nRestart now?":
        "Die Bibliothek wird beim Start der App geladen, die ausgeschlossenen Ordner ändern sich also mit dem nächsten Start.\n\nJetzt neu starten?",
    "📤  Export manual PD marks…": "📤  Manuelle PD-Marken exportieren…",
    "📥  Import manual PD marks…": "📥  Manuelle PD-Marken importieren…",
    "Export manual PD marks": "Manuelle PD-Marken exportieren",
    "Import manual PD marks": "Manuelle PD-Marken importieren",
    "Save the Paso Doble highlights you set by hand (🎯) to a file,\n"
    "to take them to another PC. Detected highlights are not included —\n"
    "🐂 finds those again by itself.":
        "Die von Hand gesetzten Paso-Doble-Highlights (🎯) in eine Datei speichern,\n"
        "um sie auf einen anderen PC mitzunehmen. Erkannte Highlights sind nicht dabei —\n"
        "die findet 🐂 von selbst wieder.",
    "Load hand-set Paso Doble highlights exported on another PC.\n"
    "They are matched by the music itself, not by the file path, and\n"
    "replace what this PC has for those tracks.":
        "Von Hand gesetzte Paso-Doble-Highlights laden, die auf einem anderen PC exportiert wurden.\n"
        "Zugeordnet wird über die Musik selbst, nicht über den Dateipfad, und\n"
        "sie ersetzen, was dieser PC für diese Titel hat.",
    "No Paso Doble highlight has been set by hand yet.":
        "Es wurde noch kein Paso-Doble-Highlight von Hand gesetzt.",
    "Could not write the file:":
        "Die Datei konnte nicht geschrieben werden:",
    "📤 %d hand-set Paso Doble highlight(s) saved to:\n%s":
        "📤 %d von Hand gesetzte(s) Paso-Doble-Highlight(s) gespeichert in:\n%s",
    "This is no manual-PD-marks file:":
        "Das ist keine Datei mit manuellen PD-Marken:",
    "📥 %d hand-set Paso Doble highlight(s) imported — %d of them belong to a track this PC already knows.\n\nThe others are kept and apply as soon as that music turns up here.":
        "📥 %d von Hand gesetzte(s) Paso-Doble-Highlight(s) importiert — %d davon gehören zu einem Titel, den dieser PC schon kennt.\n\nDie übrigen bleiben gespeichert und greifen, sobald diese Musik hier auftaucht.",
    "<b>Backup folder</b> — where the daily backup of your own data goes (e.g. a Dropbox folder). Empty: next to the database.":
        "<b>Sicherungsordner</b> — wohin die tägliche Sicherung der eigenen Daten geht (z. B. ein Dropbox-Ordner). Leer: neben der Datenbank.",
    "waveforms":
        "Wellenformen",
    "chroma fingerprints":
        "Chroma-Fingerabdrücke",
    "AI lyrics checks":
        "KI-Prüfungen der Liedtexte",
    "Added rows: %s.":
        "Hinzugefügte Zeilen: %s.",
    "The merge did not run:":
        "Das Zusammenführen ist nicht gelaufen:",
    "Merging analysis…":
        "Analyse wird übernommen…",
    "♻  Restore user data backup…": "♻  Sicherung der eigenen Daten zurückholen…",
    "Restore user data backup": "Sicherung der eigenen Daten zurückholen",
    "Merge a daily backup of your tag edits, hand-set Paso Doble\n"
    "highlights and play log back in. The app keeps one per day for the last 7 days.\n"
    "Everything else in the database is left as it is.":
        "Eine tägliche Sicherung deiner Tag-Änderungen, von Hand gesetzten\n"
        "Paso-Doble-Highlights und gespielten Titel zurückholen. Die App hebt eine pro Tag für die letzten 7 Tage auf.\n"
        "Alles andere in der Datenbank bleibt, wie es ist.",
    "Nothing was restored:\n%s": "Es wurde nichts zurückgeholt:\n%s",
    "This is no user data backup:":
        "Das ist keine Sicherung der eigenen Daten:",
    '♻ %d tag edit(s), %d hand-set Paso Doble highlight(s), %d kid flag(s) and %d title(s) left out of lyrics runs restored, %d played title(s) added to the play log.\n\nThey take effect after a restart of the app.':
        '♻ %d Tag-Änderung(en), %d von Hand gesetzte(s) Paso-Doble-Highlight(s), %d Kinder-Kennzeichen und %d aus Liedtext-Läufen herausgenommene(n) Titel zurückgeholt, %d gespielte(r) Titel ins Protokoll übernommen.\n\nSie wirken nach einem Neustart der App.',
    "Date": "Datum",
    "List": "Liste",
    "Duration": "Dauer",
    "📜 Played titles":
        "📜 Gespielte Titel",
    "📜  Played titles…":
        "📜  Gespielte Titel…",
    "📝  Export log…":
        "📝  Log exportieren…",
    "Export log — pick a folder":
        "Log exportieren — Ordner wählen",
    "Export log":
        "Log exportieren",
    "The log could not be exported:\n%s":
        "Das Log konnte nicht exportiert werden:\n%s",
    "There is no log to export yet.":
        "Es gibt noch kein Log zum Exportieren.",
    "Log exported to:\n%s":
        "Log exportiert nach:\n%s",
    "Nothing has been played yet. A title is logged in playing mode\nonce it has run for 10 seconds, the moment its row greys out.":
        "Noch nichts gespielt. Ein Titel wird im Spielmodus protokolliert,\nsobald er 10 Sekunden gelaufen ist – in dem Moment, in dem seine Zeile grau wird.",
    "💾  Save as CSV…":
        "💾  Als CSV speichern…",
    "Save this evening as a table for Excel: date, start, artist, title,\ncomposer, dance, list and how long each title ran — e.g. for a GEMA report.":
        "Speichert diesen Abend als Tabelle für Excel: Datum, Start, Interpret, Titel,\nKomponist, Tanz, Liste und wie lange jeder Titel lief – z. B. für eine GEMA-Meldung.",
    "🗑  Delete evening":
        "🗑  Abend löschen",
    "Delete evening":
        "Abend löschen",
    "Could not delete the evening:": "Der Abend konnte nicht gelöscht werden:",
    "%d title(s)":
        "%d Titel",
    "Save played titles":
        "Gespielte Titel speichern",
    "CSV files (*.csv);;All files (*)":
        "CSV-Dateien (*.csv);;Alle Dateien (*)",
    "Delete the evening of %s with its %d title(s) from the play log?\n\nIts daily backups still hold it for 7 days.":
        "Den Abend vom %s mit seinen %d Titel(n) aus dem Protokoll löschen?\n\nDie täglichen Sicherungen enthalten ihn noch 7 Tage lang.",
    "Playlist popularity re-learned from %s playlists.":
        "Wiedergabelisten-Beliebtheit aus %s Wiedergabelisten neu gelernt.",
    "📜 %s playlists analyzed (M3U files + tournament folders) — popularity and co-occurrence are up to date, so a just-exported tournament counts now.\n\nRows already in the grid keep their old Pop value until regenerated.":
        "📜 %s Wiedergabelisten analysiert (M3U-Dateien + Turnierordner) — Beliebtheit und gemeinsames Vorkommen sind aktuell, ein gerade exportiertes Turnier zählt also schon mit.\n\nZeilen, die schon im Raster stehen, behalten ihren alten Pop-Wert, bis sie neu gewürfelt werden.",
    "Re-learn failed:":
        "Neu lernen fehlgeschlagen:",
    "  … and %d more":
        "  … und %d weitere",
    "⚠ %d title(s) are not on the Reference path\n%s\nand were saved with their own path:":
        "⚠ %d Titel liegen nicht auf dem Referenzpfad\n%s\nund wurden mit ihrem eigenen Pfad gespeichert:",
    "⚠ %d title(s) are not on disk any more\n"
    "and were saved with their old path:":
        "⚠ %d Titel sind nicht mehr auf dem Datenträger\n"
        "und wurden mit ihrem alten Pfad gespeichert:",
    "💾 Saved %d playlist → %s":
        "💾 %d Wiedergabeliste gespeichert → %s",
    "💾 Saved %d playlists → %s":
        "💾 %d Wiedergabelisten gespeichert → %s",
    "Saved %d playlist(s) to:\n%s":
        "%d Wiedergabeliste(n) gespeichert in:\n%s",
    "Saved %d wishlist(s) to:\n%s":
        "%d Wunschliste(n) gespeichert in:\n%s",
    "Skipped (empty): %s":
        "Übersprungen (leer): %s",
    "Kept as they were: %s": "Unverändert gelassen: %s",
    "Errors:":
        "Fehler:",
    "“%s” already exists in the target folder.\nReplace it, or keep both?":
        "„%s“ gibt es im Zielordner schon.\nErsetzen oder beide behalten?",
    "“%s” already exists in the target folder and holds more than a USB export, "
    "so it cannot be replaced.\nKeep both?":
        "„%s“ gibt es im Zielordner schon, und er enthält mehr als einen "
        "USB-Export, lässt sich also nicht ersetzen.\nBeide behalten?",
    "“%s” already exists in the target folder, and this export reads tracks "
    "from it, so it cannot be replaced.\nKeep both?":
        "„%s“ gibt es im Zielordner schon, und dieser Export liest Titel daraus, "
        "er lässt sich also nicht ersetzen.\nBeide behalten?",
    "Could not remove “%s”:\n%s\n\nIt may be partly deleted; nothing was exported.":
        "„%s“ ließ sich nicht entfernen:\n%s\n\n"
        "Er ist womöglich teilweise gelöscht; exportiert wurde nichts.",
    "Could not create “%s”:\n%s":
        "„%s“ ließ sich nicht anlegen:\n%s",
    "🧳 Bundle: %d playlist folder(s), %d track(s), %s MB → %s":
        "🧳 Paket: %d Wiedergabelisten-Ordner, %d Titel, %s MB → %s",
    "Bundle written to:\n%s":
        "Paket geschrieben nach:\n%s",
    "%d playlist folder(s) · %d track(s) · %s MB — each folder holds the tracks numbered in play order plus the playlist's M3U, so it plays even without the M3U.":
        "%d Wiedergabelisten-Ordner · %d Titel · %s MB — jeder Ordner enthält die Titel in Spielreihenfolge nummeriert plus die M3U der Wiedergabeliste, er spielt also auch ohne die M3U.",
    "⚠ %d track(s) were missing on disk and kept their original absolute path.":
        "⚠ %d Titel fehlten auf der Platte und haben ihren ursprünglichen absoluten Pfad behalten.",
    "💾 Saved %d competition playlist → %s":
        "💾 %d Turnier-Wiedergabeliste gespeichert → %s",
    "💾 Saved %d competition playlists → %s":
        "💾 %d Turnier-Wiedergabelisten gespeichert → %s",
    "Saved %d competition playlist(s) to:\n%s":
        "%d Turnier-Wiedergabeliste(n) gespeichert in:\n%s",
    "Nothing to save.":
        "Nichts zu speichern.",
    "Saved → %s":
        "Gespeichert → %s",
    "Saved %d competition playlist(s) → %s":
        "%d Turnier-Wiedergabeliste(n) gespeichert → %s",
    "Close the tournament-day view? This clears %d day playlist.":
        "Die Turniertag-Ansicht schließen? Das leert %d Tages-Wiedergabeliste.",
    "Close the tournament-day view? This clears %d day playlists.":
        "Die Turniertag-Ansicht schließen? Das leert %d Tages-Wiedergabelisten.",
    "Clear the %d day playlist?":
        "Die %d Tages-Wiedergabeliste leeren?",
    "Clear all %d day playlists?":
        "Alle %d Tages-Wiedergabelisten leeren?",
    "Clear the %d playlist on “%s”?":
        "Die %d Wiedergabeliste auf „%s“ leeren?",
    "Clear all %d playlists on “%s”?":
        "Alle %d Wiedergabelisten auf „%s“ leeren?",
    "🧹 %s playlists cleared.":
        "🧹 Wiedergabelisten auf %s geleert.",
    " — %d track(s) of no known dance left out":
        " — %d Titel ohne bekannten Tanz weggelassen",
    "🔒 Static mode — a drop now replaces a single slot":
        "🔒 Statischer Modus — ein Ablegen ersetzt jetzt einen einzelnen Platz",
    "Show the tracks of one playlist instead of the slots —\n"
    "the whole tree on the left, the titles of whatever is\n"
    "picked on the right (click again for the slots)":
        "Die Titel einer Wiedergabeliste statt der Plätze zeigen —\n"
        "links der ganze Baum, rechts die Titel der gewählten Liste\n"
        "(nochmal klicken zeigt wieder die Plätze)",
    "Back to the slots —\n"
    "the folders on the left, their playlists as tiles\n"
    "to drag (click again for the tracks)":
        "Zurück zu den Plätzen —\n"
        "links die Ordner, rechts ihre Wiedergabelisten als Kacheln\n"
        "zum Ziehen (nochmal klicken zeigt wieder die Titel)",
    "Static deck — drops replace a single slot.\n"
    "Click to switch to Dynamic: drag songs in to\n"
    "build rounds & heats automatically.":
        "Statisches Deck — ein Ablegen ersetzt einen einzelnen Platz.\n"
        "Klicken schaltet auf Dynamisch: Titel hineinziehen\n"
        "baut Runden & Gruppen automatisch auf.",
    "Dynamic deck — drag songs in to build rounds & heats.\n"
    "Click to switch to Free order: one running order,\n"
    "every row draggable anywhere (like the party list).":
        "Dynamisches Deck — Titel hineinziehen baut Runden & Gruppen auf.\n"
        "Klicken schaltet auf Freie Reihenfolge: ein einziger Ablauf,\n"
        "jede Zeile lässt sich überallhin ziehen (wie in der Partyliste).",
    "Free order — one running order, drag any row anywhere\n"
    "and a dropped song lands where you drop it.\n"
    "Click to go back to a planned Static grid.":
        "Freie Reihenfolge — ein Ablauf, jede Zeile lässt sich überallhin ziehen,\n"
        "und ein abgelegter Titel landet genau dort.\n"
        "Klicken führt zurück zum geplanten statischen Raster.",
    "Remove the selected entry from the tree —\n"
    "the playlist file on disk is left alone (Del)":
        "Den gewählten Eintrag aus dem Baum entfernen —\n"
        "die Wiedergabelisten-Datei auf der Festplatte bleibt (Entf)",
    "New folder — a day, a venue, a competition":
        "Neuer Ordner — ein Tag, ein Ort, ein Turnier",
    "Add playlist files (.m3u) to the selected folder":
        "Wiedergabelisten-Dateien (.m3u) in den gewählten Ordner aufnehmen",
    "Rename the selected entry (F2)":
        "Den gewählten Eintrag umbenennen (F2)",
    "Regenerate every dance in this round":
        "Alle Tänze dieser Runde neu erzeugen",
    "Regenerate every heat of this dance (this round only)":
        "Alle Gruppen dieses Tanzes neu erzeugen (nur in dieser Runde)",
    "🔓 Dynamic mode — drag songs from the wishlist or another deck to build rounds & heats":
        "🔓 Dynamischer Modus — zieh Titel aus der Wunschliste oder einem anderen Deck, um Runden & Gruppen aufzubauen",
    "✋ Free order — every row can be dragged anywhere, and a dropped song lands where you drop it":
        "✋ Freie Reihenfolge — jede Zeile lässt sich überallhin ziehen, und ein abgelegter Titel landet genau dort",
    "%d of these %d tracks say nothing about which dance they are. A grid has no column to put them in, so building one leaves them out of the deck.\n\nBuild the grid without them?":
        "%d dieser %d Titel sagen nicht, welcher Tanz sie sind. Ein Raster hat keine Spalte für sie, beim Aufbau fallen sie also aus dem Deck.\n\nDas Raster ohne sie aufbauen?",
    "🤸 %s panel shown — drop an .m3u here or build one with 🤸 %s.":
        "🤸 %s-Bereich eingeblendet — leg hier eine .m3u ab oder erzeuge eine mit 🤸 %s.",
    "🤸 %s panel hidden":
        "🤸 %s-Bereich ausgeblendet",
    "📚 Library filtered: %s":
        "📚 Bibliothek gefiltert: %s",
    "all dances":
        "alle Tänze",
    " · class %s":
        " · Klasse %s",
    " · never played":
        " · nie gespielt",
    "<b>%d</b> of %d checked tracks have at least one issue.":
        "<b>%d</b> von %d geprüften Titeln haben mindestens ein Problem.",
    "Plus <b>%d</b> 🧩 round-structure issue — see the yellow box below.":
        "Dazu <b>%d</b> 🧩 Problem im Rundenaufbau — siehe gelber Kasten unten.",
    "Plus <b>%d</b> 🧩 round-structure issues — see the yellow box below.":
        "Dazu <b>%d</b> 🧩 Probleme im Rundenaufbau — siehe gelber Kasten unten.",
    "%d tracks skipped — no label/dance/length or not audio-analyzed.":
        "%d Titel übersprungen — ohne Angabe/Tanz/Länge oder nicht audio-analysiert.",
    "⚡ tempo label vs measured off > %.0f%% (×2, ×3, ×1.5 … slips excused) · 🐢/🐇 takt outside the official TSO range · ⏱ real play ≤ %s":
        "⚡ Tempoangabe weicht > %.0f%% von der Messung ab (×2, ×3, ×1,5 … werden toleriert) · 🐢/🐇 Takt außerhalb des offiziellen TSO-Bereichs · ⏱ echte Spielzeit ≤ %s",
    "⏳ longer than %s":
        "⏳ länger als %s",
    "🔇 noise floor above %.0f dB":
        "🔇 Grundrauschen über %.0f dB",
    "Thresholds: ⚙ Settings → 🎵 Checks.":
        "Schwellen: ⚙ Einstellungen → 🎵 Prüfungen.",
    "⏳  Also flag long tracks (> %s) — only relevant when building a Practice playlist":
        "⏳  Auch lange Titel markieren (> %s) — nur für eine Eintanzen-Wiedergabeliste wichtig",
    "🔇  Also flag hissy tracks (never quieter than %.0f dB) — measures each track once with ffmpeg, so the first run takes a moment":
        "🔇  Auch rauschende Titel markieren (nie leiser als %.0f dB) — misst jeden Titel einmal mit ffmpeg, der erste Lauf dauert daher etwas",
    "🧩 <b>Round structure</b> — click a spot to jump to it":
        "🧩 <b>Rundenaufbau</b> — klicke eine Stelle an, um dorthin zu springen",
    "In playlist: %s":
        "In Wiedergabeliste: %s",
    "⚠  “%s” is no longer in an open deck.":
        "⚠  „%s“ liegt in keinem offenen Deck mehr.",
    "<b>%d</b> of %d checked tracks have an issue.":
        "<b>%d</b> von %d geprüften Titeln haben ein Problem.",
    "%d skipped — not found / not audio-analyzed.":
        "%d übersprungen — nicht gefunden / nicht audio-analysiert.",
    "⚡ tempo label vs measured · 🐢/🐇 takt outside the TSO range · ⏱ short · ⏳ long · 🔇 hiss · 🧩 round structure (uneven dances, heat taper, heat tempo spread).":
        "⚡ Tempoangabe gegen Messung · 🐢/🐇 Takt außerhalb des TSO-Bereichs · ⏱ kurz · ⏳ lang · 🔇 Rauschen · 🧩 Rundenaufbau (ungleiche Tänze, schrumpfende Gruppen, Tempospanne je Gruppe).",
    "🧩 <b>Round structure</b>":
        "🧩 <b>Rundenaufbau</b>",
    "%d valid · %d unresolved across %d playlist.":
        "%d gültig · %d ungelöst in %d Wiedergabeliste.",
    "%d valid · %d unresolved across %d playlists.":
        "%d gültig · %d ungelöst in %d Wiedergabelisten.",
    "🔧 %d path line to fix":
        "🔧 %d Pfadzeile zu korrigieren",
    "🔧 %d path lines to fix":
        "🔧 %d Pfadzeilen zu korrigieren",
    "✅ Nothing to fix":
        "✅ Nichts zu korrigieren",
    "🔧 %d track can be moved onto the Reference path":
        "🔧 %d Titel kann auf den Referenzpfad verschoben werden",
    "🔧 %d tracks can be moved onto the Reference path":
        "🔧 %d Titel können auf den Referenzpfad verschoben werden",
    "%d tracks — <span style='color:#2a7a45;'>%d valid</span> · <b style='color:#e07b00; font-size:13px;'>🔧 %d to fix</b> · <span style='color:#a33;'>%d unresolved</span>":
        "%d Titel — <span style='color:#2a7a45;'>%d gültig</span> · <b style='color:#e07b00; font-size:13px;'>🔧 %d zu korrigieren</b> · <span style='color:#a33;'>%d ungelöst</span>",
    "⚠  unresolved (no match under the search folders):":
        "⚠  ungelöst (kein Treffer unter den Suchordnern):",
    "Rewrite %d path line(s) across %d playlist(s) in place?\n\nOnly the file-path lines change — #EXTINF and every other line stay exactly as-is. This overwrites the .m3u files on disk; each original is kept next to it as <name>.m3u.bak.":
        "%d Pfadzeile(n) in %d Wiedergabeliste(n) direkt umschreiben?\n\nNur die Dateipfad-Zeilen ändern sich — #EXTINF und alle anderen Zeilen bleiben genau erhalten. Die .m3u-Dateien auf der Platte werden überschrieben; jedes Original bleibt daneben als <name>.m3u.bak liegen.",
    "🧭  Rewrote %d path line(s) in %d playlist(s).":
        "🧭  %d Pfadzeile(n) in %d Wiedergabeliste(n) umgeschrieben.",
    "⚠  Left unchanged:":
        "⚠  Unverändert gelassen:",
    "… and %d more":
        "… und %d weitere",
    "Could not apply snapshot: %s":
        "Schnappschuss konnte nicht angewendet werden: %s",
    "Could not restore saved playlist: %s":
        "Gespeicherte Wiedergabeliste konnte nicht wiederhergestellt werden: %s",
    "⚠  %d saved track(s) not found.":
        "⚠  %d gespeicherte(r) Titel nicht gefunden.",
    "Is the music drive plugged in?":
        "Ist das Musiklaufwerk angeschlossen?",
    "The saved session is kept as %s.":
        "Die gespeicherte Sitzung bleibt als %s erhalten.",
    "↩  Restored your in-progress playlist — %d songs (%s, %s)":
        "↩  Deine angefangene Wiedergabeliste ist wiederhergestellt — %d Titel (%s, %s)",
    "↩  Restored your running order — %d tracks":
        "↩  Dein Ablauf ist wiederhergestellt — %d Titel",
    "↩  Restored your themed playlist — %d tracks":
        "↩  Deine Themenliste ist wiederhergestellt — %d Titel",
    "All %d playlists already hold tracks — there's no free slot to import into.\n\nClear a playlist first, or pick a single file to overwrite the focused deck.":
        "Alle %d Wiedergabelisten enthalten schon Titel — es gibt keinen freien Platz für den Import.\n\nLeere zuerst eine Wiedergabeliste oder wähle eine einzelne Datei, um das fokussierte Deck zu überschreiben.",
    "You picked %d files but only %d playlist slot(s) are free.\n\nImport the first %d into the free slots and skip the rest?":
        "Du hast %d Dateien gewählt, aber nur %d Wiedergabelisten-Plätze sind frei.\n\nDie ersten %d in die freien Plätze importieren und den Rest überspringen?",
    "Importing %s …":
        "Importiere %s …",
    "Import failed: %s":
        "Import fehlgeschlagen: %s",
    "Remove %d title from %s?\nIt is already planned in: %s":
        "%d Titel aus %s entfernen?\nEr ist schon eingeplant in: %s",
    "Remove %d titles from %s?\nThey are already planned in: %s":
        "%d Titel aus %s entfernen?\nSie sind schon eingeplant in: %s",
    "↩  Restored your worked playlist for “%s” — %d songs":
        "↩  Deine bearbeitete Wiedergabeliste für „%s“ ist wiederhergestellt — %d Titel",
    "this competition":
        "dieses Turnier",
    "⚠  Session not saved — the snapshot failed: %r":
        "⚠  Sitzung nicht gespeichert — der Schnappschuss ist fehlgeschlagen: %r",
    "⚠  Session NOT saved — the autosave file could not be written. Check the disk and try again.":
        "⚠  Sitzung NICHT gespeichert — die Autosave-Datei konnte nicht geschrieben werden. Prüfe den Datenträger und versuche es erneut.",
    "Could not write the PDF:\n%s":
        "Das PDF konnte nicht geschrieben werden:\n%s",
    "🖨 Playlist saved — %s":
        "🖨 Wiedergabeliste gespeichert — %s",
    "Playlist saved as\n%s\n\nOpen it now?":
        "Wiedergabeliste gespeichert als\n%s\n\nJetzt öffnen?",
    "Click picks 1, 2, 4 or 8 playlists, or none.":
        "Klick wählt 1, 2, 4 oder 8 Wiedergabelisten oder keine.",
    "Click picks 1, 2 or 4 playlists, or none.":
        "Klick wählt 1, 2 oder 4 Wiedergabelisten oder keine.",
    "The mouse wheel steps through them, a right click steps back.":
        "Das Mausrad schaltet sie durch, ein Rechtsklick einen Schritt zurück.",
    "8 splits into two tabs of four (Group A–D / Group E–H).":
        "8 teilt sich in zwei Reiter zu je vier (Gruppe A–D / Gruppe E–H).",
    "No-playlist hides every deck so the Practice / wishlist / library panes take over.":
        "„Keine Wiedergabeliste“ blendet alle Decks aus, sodass Eintanzen / Wunschliste / Bibliothek den Platz übernehmen.",
    "Two or more decks also reveal the wishlist below.":
        "Ab zwei Decks erscheint darunter auch die Wunschliste.",
    "Generate / Save / ↺ / play act on whichever deck has focus.":
        "Erzeugen / Speichern / ↺ / Abspielen wirken auf das Deck mit dem Fokus.",
    "Show / hide the %s panel.\nOpens an empty panel — drop an existing .m3u onto it, or build a fresh list with 🤸 %s.":
        "Bereich %s ein-/ausblenden.\nÖffnet einen leeren Bereich — zieh eine vorhandene .m3u darauf oder erstelle eine neue Liste mit 🤸 %s.",
    "⭐ Swapped %s ⇄ %s":
        "⭐ %s ⇄ %s getauscht",
    "Show only the %d track(s) currently in your wishlist(s),\nranked by how well they match this song — pick the best one to add.\nMatches by song (title / fingerprint), so a different copy still counts.":
        "Zeigt nur die %d Titel, die gerade in deinen Wunschlisten stehen,\nsortiert danach, wie gut sie zu diesem Titel passen — nimm den besten.\nVerglichen wird der Song (Titel / Fingerabdruck), eine andere Kopie zählt also mit.",
    "🎼  Chroma cover / remix (melody/harmony, same tune)":
        "🎼  Chroma Cover / Remix (Melodie/Harmonie, gleiche Melodie)",
    "🧠  MERT (deep embedding)":
        "🧠  MERT (Deep Embedding)",
    "🎧 Hear and choose — %s": "🎧 Anhören und auswählen — %s",
    "🎧 Hear and choose…": "🎧 Anhören und auswählen…",
    "Now: %s": "Jetzt: %s",
    "Now: —": "Jetzt: —",
    "Where from": "Woher",
    "Offered for this slot": "Für diesen Platz angeboten",
    "Play / stop this title": "Diesen Titel abspielen / stoppen",
    "▶ or Space plays a title, again stops it, Ctrl+←/→ seeks 30 s, "
    "Ctrl+Shift+←/→ plays the title before or after it; a double click or "
    "\"Take\" puts it into the slot.":
        "▶ oder Leertaste spielt einen Titel, noch einmal stoppt ihn, Strg+←/→ "
        "spult 30 s, Strg+Umschalt+←/→ spielt den Titel davor oder danach; ein "
        "Doppelklick oder „Übernehmen“ setzt ihn in den Platz.",
    "Take": "Übernehmen",
    "⚖️  Combined: timbre + groove + melody (mean)":
        "⚖️  Kombiniert: Timbre + Groove + Melodie (Mittelwert)",
    "⚖️  Combined + MERT: timbre + groove + melody + MERT (mean)":
        "⚖️  Kombiniert + MERT: Timbre + Groove + Melodie + MERT (Mittelwert)",
    "⚖️ Combined + MERT — the mean of where each title ranks by timbre, groove, melody and MERT.":
        "⚖️ Kombiniert + MERT — der Mittelwert, wie weit oben jeder Titel bei Timbre, Groove, Melodie und MERT steht.",
    "⚖️ Combined — the mean of where each title ranks by timbre, groove and melody.":
        "⚖️ Kombiniert — der Mittelwert, wie weit oben jeder Titel bei Timbre, "
        "Groove und Melodie steht.",
    "★  Only rarely played (1–%d playlists)":
        "★  Nur selten gespielte (1–%d Wiedergabelisten)",
    "The same three picks as 📚 the library's ★ Plays selector.\n'Never played': the track is in none of your old playlists.\n'Rarely played': in 1–%d of them — %d+ is a proven title.\n'Not since 1 y': it is played, but the newest playlist carrying\nit is from an earlier year — the year comes from the playlist's\npath, so lists without a date never count as old.":
        "Dieselben drei Filter wie der ★-Gespielt-Wähler der 📚 Bibliothek.\n„Nie gespielt“: der Titel steht in keiner deiner alten Wiedergabelisten.\n„Selten gespielt“: in 1–%d davon — ab %d ist er ein bewährter Titel.\n„Seit 1 J. nicht“: er wird gespielt, aber die neueste Wiedergabeliste mit ihm\nstammt aus einem früheren Jahr — das Jahr kommt aus dem Pfad der\nWiedergabeliste, Listen ohne Datum gelten also nie als alt.",
    "%d %s tracks most often played together with this one — ▶ to preview, double-click to open, drag rows into another app":
        "%d %s-Titel, die am häufigsten mit diesem zusammen gespielt wurden — ▶ zum Anhören, Doppelklick zum Öffnen, Zeilen in eine andere App ziehen",
    "%d %s tracks most similar (sound-alike) to this one — ▶ to preview, double-click to open, drag rows into another app":
        "%d %s-Titel, die diesem am ähnlichsten klingen — ▶ zum Anhören, Doppelklick zum Öffnen, Zeilen in eine andere App ziehen",
    "⭐ wishlist only":
        "⭐ nur Wunschliste",
    "📜 played in this round before":
        "📜 früher in dieser Runde gespielt",
    "📜  Only titles I played in this round before (%s)":
        "📜  Nur Titel, die ich früher in dieser Runde gespielt habe (%s)",
    "Show only titles your past competitions played in this round —\n"
    "any heat of it, from lists of a class and age category that fit\n"
    "this deck (the same history as 📜 Find planned before).\n"
    "Still ranked by how much they sound like this one.":
        "Nur Titel zeigen, die deine früheren Turniere in dieser Runde gespielt\n"
        "haben — in irgendeinem Heat, aus Listen einer Klasse und Altersgruppe,\n"
        "die zu diesem Deck passen (dieselbe Historie wie 📜 Früher geplante finden).\n"
        "Weiter danach sortiert, wie ähnlich sie diesem klingen.",
    "🎙 instrumental only (%d vocal hidden)":
        "🎙 nur instrumental (%d mit Gesang ausgeblendet)",
    "%s (%d hidden)":
        "%s (%d ausgeblendet)",
    "%d duplicate hidden":
        "%d Duplikat ausgeblendet",
    "%d duplicates hidden":
        "%d Duplikate ausgeblendet",
    "%d track(s) you planned for this dance &amp; round in past competitions — best competition match first (see Class) — ▶ to preview, drag a row onto the slot, double-click to open":
        "%d Titel, die du für diesen Tanz &amp; diese Runde bei früheren Turnieren eingeplant hast — bester Turniertreffer zuerst (siehe Klasse) — ▶ zum Anhören, Zeile auf den Platz ziehen, Doppelklick zum Öffnen",
    "Similar to: %s":
        "Ähnlich wie: %s",
    "📋 Learned from your playlists — %d often played together.":
        "📋 Aus deinen Wiedergabelisten gelernt — %d oft zusammen gespielt.",
    "%s vectors for these %d tracks haven't been built yet.\n\nBuilding analyses each track once (slow the first time, then cached).\nBuild now?":
        "%s-Vektoren für diese %d Titel sind noch nicht aufgebaut.\n\nDer Aufbau analysiert jeden Titel einmal (beim ersten Mal langsam, danach gespeichert).\nJetzt aufbauen?",
    "Building %s embedding index…":
        "%s-Embedding-Index wird aufgebaut…",
    "All %d file(s) failed to embed.\n\nFirst error:\n%s\n\nCommon causes: the neural model couldn't load, or the deps are mismatched. See the console log for the full traceback.":
        "Keine der %d Datei(en) ließ sich einbetten.\n\nErster Fehler:\n%s\n\nHäufige Ursachen: das neuronale Modell ließ sich nicht laden, oder die Abhängigkeiten passen nicht zusammen. Den vollständigen Traceback zeigt das Konsolen-Log.",
    "🧠 %s index ready (%d embedded, %d failed).":
        "🧠 %s-Index bereit (%d eingebettet, %d fehlgeschlagen).",
    "🧠 %s index ready (%d embedded).":
        "🧠 %s-Index bereit (%d eingebettet).",
    "%s indexing cancelled — showing librosa results.":
        "%s-Indizierung abgebrochen — zeige librosa-Ergebnisse.",
    "Ranking by %s embedding…":
        "Sortiere nach %s-Embedding…",
    "No %s matches yet — try building the index over more tracks.":
        "Noch keine %s-Treffer — baue den Index über mehr Titel auf.",
    "🧠 %s — %d deep-embedding matches.":
        "🧠 %s — %d Deep-Embedding-Treffer.",
    "Refreshed — %d similar to %s":
        "Aktualisiert — %d ähnlich wie %s",
    "%s / %s  (%s left)":
        "%s / %s  (%s übrig)",
    "~%s remaining":
        "noch ~%s",
    "Listing files…":
        "Dateien werden aufgelistet…",
    "⬇ Downloading the MERT model (once) — MB":
        "⬇ Das MERT-Modell wird geladen (einmalig) — MB",
    "This is not an audio file, so it won't be opened:\n%s":
        "Das ist keine Audiodatei, sie wird nicht geöffnet:\n%s",
    "File not found:\n%s":
        "Datei nicht gefunden:\n%s",
    "Couldn't open the file:\n%s":
        "Die Datei ließ sich nicht öffnen:\n%s",
    "Folder not found:\n%s":
        "Ordner nicht gefunden:\n%s",
    "Couldn't open the folder:\n%s":
        "Der Ordner ließ sich nicht öffnen:\n%s",
    "Couldn't reveal the file:\n%s":
        "Die Datei ließ sich nicht anzeigen:\n%s",
    "✅  No duplicates among the %d file added.":
        "✅  Keine Duplikate unter der %d hinzugefügten Datei.",
    "✅  No duplicates among the %d files added.":
        "✅  Keine Duplikate unter den %d hinzugefügten Dateien.",
    "Comparison failed:\n%s":
        "Vergleich fehlgeschlagen:\n%s",
    "✅  %d hard duplicate(s) to remove, %d unused track(s) to export (of %d; %d Paso Doble kept). Review below, then export.":
        "✅  %d harte(s) Duplikat(e) zu entfernen, %d ungenutzte(r) Titel zu exportieren (von %d; %d Paso Doble behalten). Unten prüfen, dann exportieren.",
    "Could not write file:\n%s":
        "Datei konnte nicht geschrieben werden:\n%s",
    "The reference playlist itself was overwritten with the cleaned list.":
        "Die Referenz-Wiedergabeliste selbst wurde mit der bereinigten Liste überschrieben.",
    "The reference playlist was left unchanged.":
        "Die Referenz-Wiedergabeliste blieb unverändert.",
    "📤  Exported %d track(s) (sorted by dance) → %s":
        "📤  %d Titel exportiert (nach Tanz sortiert) → %s",
    "📤  Exported %d track(s) → %s":
        "📤  %d Titel exportiert → %s",
    "Exported %d unused track(s) to:\n%s\n\n%d hard duplicate(s) removed. %s":
        "%d ungenutzte(n) Titel exportiert nach:\n%s\n\n%d harte(s) Duplikat(e) entfernt. %s",
    "🔁  Replace in %s":
        "🔁  Ersetzen in %s",
    "This song is in %d open playlists. Replacing it on one\nrow leaves the other copies — pick a copy on each of its rows to\nreplace them all (the choices are merged when you press Apply).":
        "Dieser Titel steht in %d offenen Wiedergabelisten. Ersetzt du ihn in einer\nZeile, bleiben die anderen Kopien — wähle in jeder seiner Zeilen eine\nKopie, um alle zu ersetzen (die Auswahl wird beim Übernehmen zusammengeführt).",
    "%d occurrence(s) are set to Replace but have no replacement track yet.\nPick a track for each, or switch them back to Keep.":
        "%d Vorkommen steht/stehen auf Ersetzen, haben aber noch keinen Ersatztitel.\nWähle für jedes einen Titel oder stelle es zurück auf Behalten.",
    "%d copy/copies are set to two different changes on different rows.\nChoose the same on each, or set one back to Keep all.":
        "%d Kopie(n) sollen in verschiedenen Zeilen unterschiedlich geändert werden.\nWähle überall dasselbe oder stelle eine zurück auf Alle behalten.",
    "🗑  Remove from %s":
        "🗑  Entfernen aus %s",
    "🗑  Removed %d duplicate":
        "🗑  %d Duplikat entfernt",
    "🗑  Removed %d duplicates":
        "🗑  %d Duplikate entfernt",
    "A track named “%s” is already in this playlist,\nbut it’s a different file.":
        "Ein Titel namens „%s“ ist schon in dieser Wiedergabeliste,\naber es ist eine andere Datei.",
    "“%s” is already in this playlist —\n“%s” looks like the same title in another file.":
        "„%s“ ist schon in dieser Wiedergabeliste —\n„%s“ scheint derselbe Titel in einer anderen Datei zu sein.",
    "“%s” is already in this playlist.\n\nRemove it from the wishlist anyway?":
        "„%s“ ist schon in dieser Wiedergabeliste.\n\nTrotzdem aus der Wunschliste entfernen?",
    "“%s” is already in this playlist.\n\nRemove it from the playlist anyway?":
        "„%s“ ist schon in dieser Wiedergabeliste.\n\nTrotzdem aus der Wiedergabeliste entfernen?",
    "%d dragged track(s) are already in this playlist.\n\nRemove them from the wishlist anyway?":
        "%d gezogene(r) Titel ist/sind schon in dieser Wiedergabeliste.\n\nTrotzdem aus der Wunschliste entfernen?",
    "%d dragged track(s) are already in this playlist.\n\nRemove them from the playlist anyway?":
        "%d gezogene(r) Titel ist/sind schon in dieser Wiedergabeliste.\n\nTrotzdem aus der Wiedergabeliste entfernen?",
    "“%s” looks like a %s track, but this slot is %s.\n\nReplace anyway?":
        "„%s“ sieht nach einem %s-Titel aus, aber dieser Platz ist %s.\n\nTrotzdem ersetzen?",
    "Remove this whole heat (all dances) from %s?":
        "Diese ganze Gruppe (alle Tänze) aus %s entfernen?",
    "Its backup titles (%d) go with it.":
        "Auch ihre Ersatztitel (%d) werden entfernt.",
    "⬆  %d song(s) moved up into empty slots":
        "⬆  %d Titel in freie Plätze nachgerückt",
    "Remove the entire round “%s” and all %d of its heats?":
        "Die ganze Runde „%s“ mit allen %d Gruppen entfernen?",
    "Remove %s from %s?\n%d song(s) in this round will be cleared.":
        "%s aus %s entfernen?\n%d Titel in dieser Runde werden geleert.",
    "Hide the empty %s from %s?":
        "%s (leer) in %s ausblenden?",
    "Remove %s from all rounds and heats?\n%d song(s) across the playlist will be cleared.":
        "%s aus allen Runden und Gruppen entfernen?\n%d Titel in der ganzen Wiedergabeliste werden geleert.",
    "Hide the empty %s from all rounds?":
        "%s (leer) in allen Runden ausblenden?",
    "%d dropped track(s) look like %s dances, but this is a %s list.\n\nAdd them anyway?":
        "%d abgelegte(r) Titel sieht/sehen nach %s-Tänzen aus, aber dies ist eine %s-Liste.\n\nTrotzdem hinzufügen?",
    "All open playlists (%d deck)":
        "Alle offenen Wiedergabelisten (%d Deck)",
    "All open playlists (%d decks)":
        "Alle offenen Wiedergabelisten (%d Decks)",
    "%d file added.":
        "%d Datei hinzugefügt.",
    "%d files added.":
        "%d Dateien hinzugefügt.",
    "Dance: %s":
        "Tanz: %s",
    "%s (%d beats/bar)":
        "%s (%d Schläge/Takt)",
    "'%s' is not a valid round pattern for %s %s — use heat counts like 6-3-2-1.":
        "„%s“ ist kein gültiges Rundenmuster für %s %s — nutze Gruppenzahlen wie 6-3-2-1.",
    "Red: the pool can't carry a competition (pool < %d or proven < %d — a 6-3-2-1 needs 12 per dance).  Orange: < 80 %% of the takt-labelled tracks are tournament tempo, or over half the pool is stale (no dateable playlist in ≥ 3 years; 'never played' always counts as stale).  Double-click a row to browse its never-played tracks in 📚 the library.":
        "Rot: der Pool trägt kein Turnier (Pool < %d oder bewährt < %d — ein 6-3-2-1 braucht 12 je Tanz).  Orange: < 80 %% der Titel mit Taktangabe haben Turniertempo, oder über die Hälfte des Pools ist veraltet (keine datierbare Wiedergabeliste in ≥ 3 Jahren; „nie gespielt“ zählt immer als veraltet).  Doppelklick auf eine Zeile zeigt ihre nie gespielten Titel in 📚 der Bibliothek.",
    "⚠️ %d gap(s) found":
        "⚠️ %d Lücke(n) gefunden",
    "(%d playlist)":
        "(%d Wiedergabeliste)",
    "(%d playlists)":
        "(%d Wiedergabelisten)",
    "%d song":
        "%d Titel",
    "%d songs":
        "%d Titel",
    "The playlist file is gone:\n\n%s":
        "Die Wiedergabelisten-Datei ist nicht mehr da:\n\n%s",
    "Folder name": "Ordnername",
    "There is already a folder “%s” on this level.":
        "Auf dieser Ebene gibt es bereits einen Ordner „%s“.",
    "No .m3u playlists found under “%s”.":
        "Keine .m3u-Wiedergabelisten unter „%s“ gefunden.",
    "Couldn't read the folder “%s”:\n%s":
        "Der Ordner „%s“ ließ sich nicht lesen:\n%s",
    "Remove “%s” from the tree?\n\n%d playlist file(s) are listed under it — they stay on disk, only this entry goes.":
        "„%s“ aus dem Baum entfernen?\n\nDarunter stehen %d Wiedergabelisten-Datei(en) — sie bleiben auf der Platte, nur dieser Eintrag verschwindet.",
    "Remove %d entries from the tree?\n\n%d playlist file(s) are listed under them — they stay on disk, only these entries go.":
        "%d Einträge aus dem Baum entfernen?\n\nDarunter stehen %d Wiedergabelisten-Datei(en) — sie bleiben auf der Platte, nur diese Einträge verschwinden.",
    "%s and %s are different dances.\n\nOnly titles of the same dance can swap places, so every round keeps its dances.":
        "%s und %s sind verschiedene Tänze.\n\nNur Titel desselben Tanzes können die Plätze tauschen, damit jede Runde ihre Tänze behält.",
    "No past competition plans found for %s in %s.":
        "Keine früheren Turnierplanungen für %s in %s gefunden.",
    "Remove all %d track(s) from wishlist%s?":
        "Alle %d Titel aus der Wunschliste%s entfernen?",
    "Remove the entire playlist%s? The table will be blank again.":
        "Die ganze Wiedergabeliste%s entfernen? Die Tabelle ist danach wieder leer.",
    "The title playing now stops.":
        "Der Titel, der gerade läuft, wird dabei gestoppt.",
    "Couldn't read as an audio track:":
        "Ließ sich nicht als Audiotitel lesen:",
    "This list":
        "Diese Liste",
    "%s holds %d title twice — the same audio, e.g. a copy of the file on another drive:\n\n%s\n\nRemove the earlier copy? The last one stays.":
        "%s enthält %d Titel doppelt — dieselbe Audiodatei, z. B. eine Kopie auf einem anderen Laufwerk:\n\n%s\n\nDie frühere Kopie entfernen? Die letzte bleibt.",
    "%s holds %d titles twice — the same audio, e.g. a copy of the file on another drive:\n\n%s\n\nRemove the earlier copies? The last one stays.":
        "%s enthält %d Titel doppelt — dieselbe Audiodatei, z. B. eine Kopie auf einem anderen Laufwerk:\n\n%s\n\nDie früheren Kopien entfernen? Die letzte bleibt.",
    "Any OpenAI-compatible /chat/completions host.":
        "Jeder OpenAI-kompatible /chat/completions-Host.",
    "%d models loaded.":
        "%d Modelle geladen.",
    "%d suggestions — %d in your library.":
        "%d Vorschläge — %d in deiner Bibliothek.",
    "▾  %d more lines":
        "▾  %d weitere Zeilen",
    "thinking…":
        "denkt nach…",
    "Couldn't read “%s” as an audio track.":
        "„%s“ ließ sich nicht als Audiotitel lesen.",
    "“%s” holds more than %d tracks (subfolders included).\n\nReading them all takes a moment — every file's tags are read on the way in.\n\nAdd them?":
        "„%s“ enthält mehr als %d Titel (Unterordner eingeschlossen).\n\nSie alle einzulesen dauert einen Moment — beim Einlesen werden die Tags jeder Datei gelesen.\n\nHinzufügen?",
    "↩ Left at %s — starts there again":
        "↩ Bei %s verlassen — startet dort wieder",
    "Plays %s — the stillness at the edges of the file is skipped":
        "Spielt %s — die Stille an den Rändern der Datei wird übersprungen",
    "Shorter than the configured play length (%s)":
        "Kürzer als die eingestellte Spiellänge (%s)",
    "%s already holds %d track(s).\n\nImporting %s REPLACES them — the list is loaded fresh from the file, the tracks in it now are dropped.\n\nImport anyway?":
        "%s enthält schon %d Titel.\n\n%s zu importieren ERSETZT sie — die Liste wird frisch aus der Datei geladen, die Titel darin jetzt fallen weg.\n\nTrotzdem importieren?",
    "“%s” is already used in this playlist.":
        "„%s“ ist in dieser Wiedergabeliste schon verwendet.",
    "A %s track can only move into another %s slot — not a %s slot.":
        "Ein %s-Titel kann nur auf einen anderen %s-Platz — nicht auf einen %s-Platz.",
    "Dances (%d): %s":
        "Tänze (%d): %s",
    "Order: %s, %s, …":
        "Reihenfolge: %s, %s, …",
    "🟰  Identical files (%d)": "🟰  Identische Dateien (%d)",
    "🧹  Remove the earlier copies, the last stays":
        "🧹  Die früheren Kopien entfernen, die letzte bleibt",
    "✏  %d pads selected — what you set here (colour, volume, fade, 🔁, 🔈, 🎶, S) applies to all of them. A half-ticked box or “< keep >” leaves each pad its own.\nLabel and shortcut stay with this pad.":
        "✏  %d Pads ausgewählt — was du hier einstellst (Farbe, Lautstärke, Ausblenden, 🔁, 🔈, 🎶, S), gilt für alle. Ein halb angehaktes Kästchen oder „< beibehalten >“ lässt jedem Pad seinen eigenen Wert.\nBeschriftung und Tastenkürzel bleiben bei diesem Pad.",
    "Empty = this slot's default (%s)":
        "Leer = Vorgabe dieses Slots (%s)",
    "Empty = no key (this slot has no default)":
        "Leer = keine Taste (dieser Slot hat keine Vorgabe)",
    "%s (wall)":
        "%s (Cartwall)",
    "⚠ already used by %s":
        "⚠ schon belegt von %s",
    "%d key claimed twice — the marked ones will not fire. Pad keys win over slot keys.":
        "%d Taste doppelt vergeben — die markierten lösen nicht aus. Pad-Tasten gehen vor Slot-Tasten.",
    "%d keys claimed twice — the marked ones will not fire. Pad keys win over slot keys.":
        "%d Tasten doppelt vergeben — die markierten lösen nicht aus. Pad-Tasten gehen vor Slot-Tasten.",
    "Page %d":
        "Seite %d",
    "page %d":
        "Seite %d",
    "%d pads need %d pages at %d × %d; the wall keeps at most %d.\nClear some pads or pick a bigger layout.":
        "%d Pads brauchen %d Seiten bei %d × %d; die Cartwall fasst höchstens %d.\nLeere einige Pads oder wähle ein größeres Raster.",
    "Remove %s and the %d pads on it?\nThe sample files are left alone — only the pads go.":
        "%s und die %d Pads darauf entfernen?\nDie Sample-Dateien bleiben unberührt — nur die Pads gehen.",
    "%d pads do not fit one %d × %d page.\nPick a bigger layout first.":
        "%d Pads passen nicht auf eine Seite mit %d × %d.\nWähle zuerst ein größeres Raster.",
    "Could not write the wall:\n%s":
        "Die Cartwall konnte nicht geschrieben werden:\n%s",
    "%d pads written to\n%s\n\nThe sample files themselves are not copied — the wall stores their paths.":
        "%d Pads geschrieben nach\n%s\n\nDie Sample-Dateien selbst werden nicht kopiert — die Cartwall speichert ihre Pfade.",
    "Replace the current wall with %d pads from\n%s?":
        "Die aktuelle Cartwall durch %d Pads ersetzen aus\n%s?",
    "The wall is full: %d of %d tracks were placed.\nClear some pads or pick a bigger layout for the rest.":
        "Die Cartwall ist voll: %d von %d Titeln wurden platziert.\nLeere einige Pads oder wähle ein größeres Raster für den Rest.",
    "🔇 Only stillness left from %s — song ended.":
        "🔇 Ab %s nur noch Stille — Titel beendet.",
    "Stop the analysis of the new titles; the title in work still ends":
        "Die Analyse der neuen Titel stoppen; der Titel in Arbeit wird noch fertig",
    "🔬 Analyzing new title: %s":
        "🔬 Neuer Titel wird analysiert: %s",
    "🔬 Analyzing new titles…":
        "🔬 Neue Titel werden analysiert…",
    "📊 Measuring loudness…":
        "📊 Lautstärke wird gemessen…",
    "🔇 Skipped %ss of leading silence.":
        "🔇 %s s Stille am Anfang übersprungen.",
    "⚠️ Sample not found: %s":
        "⚠️ Sample nicht gefunden: %s",
    "\n▶ Queue: place %d — Ctrl+click takes it out":
        "\n▶ Warteschlange: Platz %d — Strg+Klick nimmt es heraus",
    "\n🔇 Cartwall is muted: this pad is not heard":
        "\n🔇 Cartwall ist stummgeschaltet: dieser Pad ist nicht zu hören",
    "\n↓ Muted, so it does not duck the music":
        "\n↓ Stumm, darum senkt er die Musik nicht ab",
    "\nCtrl+click: into the ▶ queue":
        "\nStrg+Klick: in die ▶ Warteschlange",
    "⚠️ Sample not found, skipped: %s":
        "⚠️ Sample nicht gefunden, übersprungen: %s",
    "⚠️ Queue stopped: none of its samples were found":
        "⚠️ Warteschlange gestoppt: keines ihrer Samples wurde gefunden",
    "⏱ Auto-advance pause extended by %ss.":
        "⏱ Auto-Weiter-Pause um %s s verlängert.",
    "🎯 Highlight at %s — %d mark(s). ✔ Done editing arms the stop.":
        "🎯 Höhepunkt bei %s — %d Marke(n). ✔ Bearbeitung beenden schärft den Stopp.",
    "🎯 PD highlight %d marked at %s (stop set to #%s)":
        "🎯 PD-Höhepunkt %d bei %s markiert (Stopp auf #%s gesetzt)",
    "🏁  %s finished":
        "🏁  %s beendet",
    "🏁 %s finished — auto-advance stopped.":
        "🏁 %s beendet — Auto-Weiter angehalten.",
    "Can't cue — file not found: %s":
        "Kann nicht bereitstellen — Datei nicht gefunden: %s",
    "⏸ Cued %s — press ⏯ to play. — ⏭ walks the playlist":
        "⏸ %s bereitgestellt — ⏯ spielt ab. — ⏭ geht die Wiedergabeliste entlang",
    "⏸ Cued %s — press ⏯ to play.":
        "⏸ %s bereitgestellt — ⏯ spielt ab.",
    "the %s %s of this round":
        "den %s %s dieser Runde",
    "this %s":
        "diesem %s",
    "🎚 TSO tempo: %s %s → T%s (target T%s from %s)":
        "🎚 TSO-Tempo: %s %s → T%s (Ziel T%s aus %s)",
    "⏸  cued: %s":
        "⏸  bereit: %s",
    "↩ Picked up at %s.":
        "↩ Bei %s fortgesetzt.",
    "⏸  editing: %s":
        "⏸  Bearbeiten: %s",
    "⏸  editing":
        "⏸  Bearbeiten",
    "Play length per song: each song is stopped after this time,\n"
    "ramping down over the fade time first. Steps of %s s\n"
    "up to %s; one step further is\n"
    "'full' — no cut, every title plays to its own end.\n\n"
    "Double-click to type an exact length (e.g. 1:37).":
        "Spielzeit pro Titel: Jeder Titel wird nach dieser Zeit gestoppt\n"
        "und vorher über die Ausblendzeit leiser. In Schritten von %s s\n"
        "bis %s; ein Schritt weiter ist\n"
        "'komplett' — kein Schnitt, jeder Titel läuft bis zu seinem Ende.\n\n"
        "Doppelklick, um eine genaue Länge einzugeben (z. B. 1:37).",
    "Move this highlight 0.1 s earlier": "Den Höhepunkt 0,1 s früher setzen",
    "Move this highlight 0.1 s later": "Den Höhepunkt 0,1 s später setzen",
    "〰  The waveform shows:": "〰  Darstellung der Wellenform:",
    "Average level": "Mittlerer Pegel",
    "Loudest moments": "Lauteste Stellen",
    "Average level: how loud each stretch is on the whole.\nLoudest moments: the highest peak in each stretch.": "Mittlerer Pegel: wie laut jeder Abschnitt insgesamt ist.\nLauteste Stellen: die höchste Spitze in jedem Abschnitt.",
    "⏱  Titles over an hour read:": "⏱  Titel über einer Stunde:",
    "1:04:00 (hours)": "1:04:00 (Stunden)",
    "64:00 (minutes)": "64:00 (Minuten)",
    "How the player and the mini player show the times of a title\nlonger than 59 minutes, such as a long mix.": "Wie Player und Mini-Player die Zeiten eines Titels zeigen,\nder länger als 59 Minuten ist, etwa ein langer Mix.",
    "🐞 Bugs & ideas": "🐞 Fehler & Ideen",
    "Report a bug or suggest a feature as a GitHub issue: %s": "Melde einen Fehler oder schlage eine Funktion als GitHub-Issue vor: %s",
    "open a new issue": "neues Issue anlegen",
    "No GitHub account? Write to %s": "Kein GitHub-Konto? Schreib an %s",
    "🔌 Drive %s is gone: USB stick unplugged? %d titles can't play until it is back.": "🔌 Laufwerk %s ist weg: USB-Stick abgezogen? %d Titel können nicht spielen, bis es wieder da ist.",
    "⚠️ %d titles are gone from disk: moved, renamed or deleted?": "⚠️ %d Titel sind nicht mehr auf der Platte: verschoben, umbenannt oder gelöscht?",
    "🔌 %d titles are back and can play again.": "🔌 %d Titel sind wieder da und können spielen.",
    "🐂  Keep the pad down while a Paso Doble waits to start":
        "🐂  Pad unten lassen, solange ein Paso Doble auf den Start wartet",
    "With 'Start after' set for the Paso Doble, the deck stands still\nbetween the call and the first bar while the couples walk on.\nOn, a 🎶 Background pad stays down through that wait as if the\nmusic already played. Off, it comes back in the wait like after\nany other title.":
        "Mit 'Start nach' für den Paso Doble steht das Deck zwischen der\nAnsage und dem ersten Takt still, während die Paare einlaufen.\nAn: Ein 🎶 Hintergrund-Pad bleibt durch diese Wartezeit unten,\nals liefe die Musik schon. Aus: Es kommt in der Wartezeit zurück\nwie nach jedem anderen Titel.",
    "Off, a title waits until a 🎛 cartwall pad set to 🎶 Background\nhas faded out completely, then starts into silence. The wait is\nthe fade-out time above, or less if the bed is already going down.\nOn, the title starts at once and plays over the fade-out.":
        "Aus: Ein Titel wartet, bis ein 🎛 Cartwall-Pad mit 🎶 Hintergrund\nganz ausgeblendet ist, und beginnt dann in die Stille. Die Wartezeit\nist die Ausblendzeit oben, oder weniger, wenn der Teppich schon sinkt.\nAn: Der Titel startet sofort und spielt über das Ausblenden.",
    '🔉↓ 🛑  Fading out by button takes:':
        '🔉↓ 🛑  Ausblenden per Knopf dauert:',
    "📊  Equalize volume to:": "📊  Pegel angleichen auf:",
    "The loudness 🔊 Equalize volume brings every title to.\n−14 LUFS is the streaming level: most dance tracks are louder\nand are turned down to it. If the evening is too quiet with the\namplifier at its top, a louder target turns them down less.\nA quiet title is never lifted past −1 dB under full scale,\nwhere its peak is measured. Takes effect from the next title.":
        "Die Lautheit, auf die 🔊 Pegel angleichen jeden Titel bringt.\n−14 LUFS ist der Pegel der Streamingdienste: Die meisten Tanztitel\nsind lauter und werden darauf abgesenkt. Ist der Abend bei voll\naufgedrehtem Verstärker zu leise, senkt ein lauteres Ziel sie weniger ab.\nEin leiser Titel wird nie über −1 dB unter Vollaussteuerung angehoben,\nsofern sein Spitzenpegel gemessen ist. Gilt ab dem nächsten Titel.",
    "as the list's fade-out":
        "wie das Ausblenden der Liste",
    "How long these fades take:\n  • 🔉↓ Fade out now\n  • 🛑 Fade out and hold\n  • ⏹ a stop at a set time\n  • closing the app while music plays\nNot the fade at the end of the play length:\nthat one keeps the playlist's own fade-out time.\n0 = these use the playlist's fade-out time as well.":
        'Wie lange diese Ausblendungen dauern:\n  • 🔉↓ Jetzt ausblenden\n  • 🛑 Ausblenden und halten\n  • ⏹ ein Stopp zu einer festen Uhrzeit\n  • das Schließen der App, während Musik läuft\nNicht das Ausblenden am Ende der Spiellänge:\nEs behält die Ausblendzeit der Wiedergabeliste.\n0 = auch diese nehmen die Ausblendzeit der Wiedergabeliste.',
    "✂️  Fade a title that ends abruptly over:":
        "✂️  Abrupt endenden Titel ausblenden über:",
    "A title whose file stops in full sound (cut off, no decay) is\ntaken down over this long, ending just before its last moment,\nso the hall hears a fade instead of a cut. Titles that end on\ntheir own decay, like a gong, are left alone.\nOff = no fade: the title plays to the end of its file.":
        "Ein Titel, dessen Datei in voller Lautstärke abbricht (abgeschnitten,\nohne Ausklang), wird über diese Zeit heruntergeblendet und ist kurz vor\nseinem letzten Moment weg, sodass der Saal ein Ausblenden statt eines\nAbbruchs hört. Titel mit eigenem Ausklang, etwa ein Gong, bleiben unberührt.\nAus = kein Ausblenden: der Titel läuft bis zum Ende seiner Datei.",
    "🔇  Fade the duck and mute buttons over:":
        "🔇  Duck- und Stumm-Tasten ausblenden über:",
    "The 🔉 duck and 🔇 mute buttons on the player, and the cartwall's 🔊,\ntake this long to go down and to come back, so the hall hears a\nshort fade instead of a cut. 0 = switch at once.":
        "Die 🔉-Duck- und 🔇-Stumm-Tasten am Player und das 🔊 der Cartwall\nbrauchen so lange zum Absenken und Zurückkommen, sodass der Saal ein\nkurzes Ausblenden statt eines Abbruchs hört. 0 = sofort umschalten.",
    "🔈  Duck under a voice or pad over:":
        "🔈  Unter Ansage oder Pad absenken über:",
    "back up over:":
        "wieder hoch über:",
    "How fast the music gets out of the way when the announcer speaks\nor a 🎛 cartwall pad plays, and how fast it comes back after.\nShort down keeps a pad's first beat clear; a slow way up keeps\nthe return from being an event of its own. The 🔉 Duck button\nis not ramped: it is immediate.":
        "Wie schnell die Musik Platz macht, wenn der Ansager spricht oder\nein 🎛 Cartwall-Pad spielt, und wie schnell sie danach zurückkommt.\nKurz nach unten hält den ersten Schlag eines Pads frei; langsam nach\noben macht die Rückkehr nicht selbst zum Ereignis. Der 🔉 Absenken-\nKnopf hat keine Rampe: Er wirkt sofort.",
    "🥇  Final: the music plays on":
        "🥇  Finale: Die Musik spielt weiter",
    "After the play length has faded a title of the final out, it comes back up as background while the couples celebrate — until 🔉↓ fades it, the next title starts or the file ends. Only under ✋ Manual: with ⏭ Auto the ⏸ pause and its music follow each title, and a title of the final ends as always.":
        "Hat die Spiellänge einen Titel des Finales ausgeblendet, kommt er als Hintergrundmusik wieder hoch, während die Paare feiern — bis 🔉↓ ihn ausblendet, der nächste Titel startet oder die Datei endet. Nur bei ✋ Manuell: bei ⏭ Auto folgen jedem Titel die ⏸ Pause und ihre Musik, und ein Titel des Finales endet wie immer.",
    "Off":
        "Aus",
    "After the last dance of the final":
        "Nach dem letzten Tanz des Finales",
    "After every dance of the final":
        "Nach jedem Tanz des Finales",
    "Which titles of the final come back up after the play\nlength has faded them out. A round is the final when it\nis named Finale, Final or Endrunde.":
        "Welche Titel des Finales wieder hochkommen, nachdem die\nSpiellänge sie ausgeblendet hat. Eine Runde ist das Finale,\nwenn sie Finale, Final oder Endrunde heißt.",
    "Level:":
        "Lautstärke:",
    "How loud it comes back, in % of the music's level.":
        "Wie laut er wiederkommt, in % der Lautstärke der Musik.",
    "Up over:":
        "Einblenden über:",
    "How long it takes to come back up. 0 = at once.":
        "Wie lange er braucht, um wieder hochzukommen. 0 = sofort.",
    "Down over:":
        "Ausblenden über:",
    "How long it takes to go down when 🔉↓ fades it.":
        "Wie lange er zum Ausblenden braucht, wenn 🔉↓ ihn ausblendet.",
    "quieter":
        "leiser",
    "louder":
        "lauter",
    "The pause music is a cartwall pad: it plays at its\nown tempo. Back with the next title.":
        "Die Pausenmusik ist ein Cartwall-Pad: es spielt in seinem\neigenen Tempo. Zurück mit dem nächsten Titel.",
    "Ducks the pause music too.":
        "Senkt auch die Pausenmusik.",
    "Volume %s %s — hold to glide":
        "Lautstärke %s %s — zum Gleiten halten",
    "Duck to %d %%, again to mute, again back to full":
        "Auf %d %% absenken, nochmal stumm, nochmal zurück auf voll",
    "🎶 Pause music: the cartwall's ▶ queue plays its 🎶 Background pads.":
        "🎶 Pausenmusik: Die ▶ Warteschlange der Cartwall spielt ihre 🎶 Hintergrund-Pads.",
    "🎶 Pause music: off for a wishlist, its pauses stay silent.":
        "🎶 Pausenmusik: bei einer Wunschliste aus, ihre Pausen bleiben still.",
    "mute":
        "stumm",
    "🌙  Then:":
        "🌙  Danach:",
    "A closing song that plays once the stop has ended the music —\n\"Who moved the clock today\". It plays at the music's volume to\nits end (🔉↓ fades it); then the next title waits for ⏯.\nOnly after the planned stop, never after ⏹ by hand.":
        "Ein Rausschmeißer, der läuft, wenn der Stopp die Musik beendet hat —\n„Who moved the clock today“. Er spielt in der Lautstärke der Musik\nbis zu seinem Ende (🔉↓ blendet ihn aus); danach wartet der nächste Titel auf ⏯.\nNur nach dem geplanten Stopp, nie nach ⏹ von Hand.",
    "No closing song":
        "Kein Rausschmeißer",
    "⏹ Stopped as planned — 🌙 the closing song plays, then ⏯ the next title.":
        "⏹ Wie geplant gestoppt — 🌙 der Rausschmeißer läuft, dann startet ⏯ den nächsten Titel.",
    "🌙 Closing song not found: %s":
        "🌙 Rausschmeißer nicht gefunden: %s",
    "📄  Move to page":
        "📄  Auf Seite verschieben",
    "“%s” is full: %d of %d pads were moved.":
        "„%s“ ist voll: %d von %d Pads wurden verschoben.",
    "🔠  Text size:":
        "🔠  Schriftgröße:",
    "🏅 Background: entrance & awards":
        "🏅 Hintergrund: Einmarsch & Siegerehrung",
    "<b>🏅 Background: entrance & awards</b> — a title with one of these words in its file or folder name, title or comment, comma-separated:":
        "<b>🏅 Hintergrund: Einmarsch & Siegerehrung</b> — ein Titel mit einem dieser Wörter im Datei- oder Ordnernamen, Titel oder Kommentar, durch Komma getrennt:",
    "Upper or lower case does not matter, and a part of a word is\nenough: 'Award' also finds '(Background Award)'. Shown under\n🏅 in the library's category filter and kept out of generated\nplaylists. Leave it empty to go by the folders below only.":
        "Groß- und Kleinschreibung zählt nicht, ein Wortteil genügt:\n'Award' findet auch '(Background Award)'. Zu sehen unter 🏅\nim Kategorie-Filter der Bibliothek, und nie in erzeugten\nWiedergabelisten. Leer lassen, um nur nach den Ordnern unten zu gehen.",
    "…and every title in these folders and below, one folder per line:":
        "…und jeder Titel in diesen Ordnern und darunter, ein Ordner pro Zeile:",
    "Entrance and award music folder":
        "Ordner mit Einmarsch- und Siegerehrungsmusik",
    "Delete the highlight at %s s":
        "Den Höhepunkt bei %s s löschen",
    "⚡ Tempo: measured ~%s vs label %s bpm (off %s%%)":
        "⚡ Tempo: gemessen ~%s statt Label %s bpm (%s %% daneben)",
    "label":
        "Label",
    "measured":
        "gemessen",
    "🐢 Too slow: T%s (%s), TSO %s-%s":
        "🐢 Zu langsam: T%s (%s), TSO %s-%s",
    "🐇 Too fast: T%s (%s), TSO %s-%s":
        "🐇 Zu schnell: T%s (%s), TSO %s-%s",
    "⏱ Short: real play %s — %s file minus %ss silence (≤ %s)":
        "⏱ Kurz: echte Spielzeit %s — %s Datei minus %s s Stille (≤ %s)",
    "⏱ Short: %s (≤ %s play length)":
        "⏱ Kurz: %s (≤ %s Spiellänge)",
    "⏳ Long: %s (> %s)":
        "⏳ Lang: %s (> %s)",
    "🔇 Hiss: never quieter than %s dB (> %s dB)":
        "🔇 Rauschen: nie leiser als %s dB (> %s dB)",
    "“%s”: uneven dance counts — ":
        "„%s“: ungleiche Tanzanzahl — ",
    "%s %d/%d (missing in heat ":
        "%s %d/%d (fehlt in Gruppe ",
    "Final ":
        "Finale ",
    "Semifinal ":
        "Semifinale ",
    "“%s”":
        "„%s“",
    " has %d heats, expected 1.":
        " hat %d Gruppen, erwartet 1.",
    " has %d heats, expected 2.":
        " hat %d Gruppen, erwartet 2.",
    "“%s”: %s heats differ by %d takte (allowed: 1) — ":
        "„%s“: Die %s-Gruppen weichen um %d Takte ab (erlaubt: 1) — ",
    "heat %d: T%s “%s”":
        "Gruppe %d: T%s „%s“",
    "“%s” — %s":
        "„%s“ — %s",
    "🧩 “%s” %s heats differ by %d takte (allowed: 1)":
        "🧩 „%s“: Die %s-Gruppen weichen um %d Takte ab (erlaubt: 1)",
    "title":
        "Titel",
    "dance":
        "Tanz",
    "takt":
        "Takt",
    "year":
        "Jahr",
    "genre":
        "Genre",
    "classes":
        "Klassen",
    "instrumental":
        "Instrumental",
    "christmas":
        "Weihnachten",
    "ID3 title":
        "ID3-Titel",
    "artist":
        "Interpret",
    "length":
        "Länge",
    "album":
        "Album",
    "markers":
        "Marker",
    "🧒 %d title(s) not for kids left out.":
        "🧒 %d nicht kindgerechte(r) Titel ausgelassen.",
    "⚠ %s: only %d proven song(s) — finals need %d; expect fresh fill-ins.":
        "⚠ %s: nur %d bewährte(r) Titel — Finals brauchen %d; rechne mit neuen Lückenfüllern.",
    "♪ %s: no track near the ideal %s bpm.":
        "♪ %s: kein Titel nahe am idealen Tempo von %s bpm.",
    "✦ %d/%d songs are fresh (%d%% new).":
        "✦ %d/%d Titel sind neu (%d %%).",
    "⚠ %s could not fill %d of %d slots (%s) — park more tracks there or switch the source back to the Favorites library.":
        "⚠ Aus %s ließen sich %d von %d Slots nicht füllen (%s) — parke dort mehr Titel oder stell die Quelle zurück auf die Favoriten-Bibliothek.",
    "⭐ the open wishlists":
        "⭐ den offenen Wunschlisten",
    "📅 Day plan: %d competition(s) generated — %d songs locked for the day (Paso Doble may repeat)":
        "📅 Tagesplan: %d Turnier(e) erstellt — %d Titel für den Tag gesperrt (Paso Doble darf sich wiederholen)",
    "🕑 Seeded from %d past “%s” list(s) — round pool sizes: %s":
        "🕑 Aus %d früheren „%s“-Liste(n) befüllt — Pool-Größe je Runde: %s",
    "⚠️ No past “%s” lists found — used the whole favorites library instead":
        "⚠️ Keine früheren „%s“-Listen gefunden — stattdessen die ganze Favoriten-Bibliothek genutzt",
    "🎯 %s: %d tracks  (%s)":
        "🎯 %s: %d Titel  (%s)",
    "↺ swaps with a title from the end, drag-drop replaces":
        "↺ tauscht mit einem Titel vom Ende, Hineinziehen ersetzt",
    "↺ / drag-drop to replace by timbre":
        "↺ / Hineinziehen ersetzt nach Timbre",
    "🤸 %s: %d tracks  (%s)  — %s":
        "🤸 %s: %d Titel  (%s)  — %s",
    "📂 Importing %s…":
        "📂 Importiere %s…",
    "%d tracks are on the table, %d of them already in an open deck.":
        "%d Titel stehen zur Auswahl, %d davon schon in einem offenen Deck.",
    "%d tracks are on the table.":
        "%d Titel stehen zur Auswahl.",
    "💾 Saving %s…":
        "💾 Speichere %s…",
    "➕  Adding %s tracks…":
        "➕  Füge %s Titel hinzu…",
    "🐂  Paso Doble in %d s":
        "🐂  Paso Doble startet in %d s",
    "⚠ Could not play: %s":
        "⚠ Konnte nicht abspielen: %s",
    "the audio engine cannot read the file":
        "die Audio-Engine kann die Datei nicht lesen",
    "\nTry ⚙ Settings ▸ Sound ▸ 🔊 Audio backend ▸ Windows.":
        "\nVersuche ⚙ Einstellungen ▸ Ton ▸ 🔊 Audio-Backend ▸ Windows.",
    "⚠ “%s” could not be played — the audio engine cannot read the file.":
        "⚠ „%s“ konnte nicht abgespielt werden — die Audio-Engine kann die Datei nicht lesen.",
    "⚠ The audio engine cannot read these titles: %s":
        "⚠ Diese Titel kann die Audio-Engine nicht lesen: %s",
    "⚠ Playback failed: %s":
        "⚠ Wiedergabe fehlgeschlagen: %s",
    "unknown error":
        "unbekannter Fehler",
    "did not start":
        "startete nicht",
    "⚠ “%s” would not play — skipped to the next title.":
        "⚠ „%s“ ließ sich nicht abspielen — weiter mit dem nächsten Titel.",
    "⚠ Playback stalled — “%s” reloaded at %s.":
        "⚠ Wiedergabe hing — „%s“ bei %s neu geladen.",
    "stalled":
        "hing fest",
    "Pick up after a crash?":
        "Nach einem Absturz weitermachen?",
    "The last session ended while “%s” was playing.\n\nCue it again?":
        "Die letzte Sitzung endete, während „%s“ lief.\n\nWieder einreihen?",
    "🔇 would not play: %s":
        "🔇 ließ sich nicht abspielen: %s",
    "▴  fold back":
        "▴  wieder einklappen",
    "⏹  Stop":
        "⏹  Stopp",
    "Stop the run. A model that is still thinking is cut off and nothing is changed.":
        "Den Lauf abbrechen. Ein Modell, das noch nachdenkt, wird unterbrochen, und nichts wird geändert.",
    "Waiting for the model…":
        "Warte auf das Modell…",
    "Working…":
        "Arbeite…",
    "Stopping…":
        "Wird gestoppt…",
    "Check cancelled — drop or ➕ add files to run it again.":
        "Prüfung abgebrochen — zieh Dateien herein oder füge sie mit ➕ hinzu, um sie erneut zu starten.",
    "🧳  Export":
        "🧳  Exportieren",
    "✅ No gaps — every dance × class pool is healthy":
        "✅ Keine Lücken — jeder Pool aus Tanz × Klasse ist gut gefüllt",
    "Unfold the library pane":
        "Den Bibliotheksbereich aufklappen",
    "📚 Library browser shown":
        "📚 Bibliotheks-Browser eingeblendet",
    "📚 Library browser hidden":
        "📚 Bibliotheks-Browser ausgeblendet",
    "💾 Saving all playlists…":
        "💾 Speichere alle Wiedergabelisten…",
    "🧳 Exporting venue bundle…":
        "🧳 Exportiere das Hallen-Paket…",
    "💾 Saving tournament-day playlists…":
        "💾 Speichere die Wiedergabelisten des Turniertags…",
    "This list is empty.":
        "Diese Liste ist leer.",
    "This wishlist is empty.":
        "Diese Wunschliste ist leer.",
    "💾 Saving playlist…":
        "💾 Speichere die Wiedergabeliste…",
    "💾 Saving wishlist…":
        "💾 Speichere die Wunschliste…",
    "▴ All playlists folded to tabs — click a tab to open one":
        "▴ Alle Wiedergabelisten zu Reitern eingeklappt — klick auf einen Reiter, um eine zu öffnen",
    "▾ All playlists unfolded":
        "▾ Alle Wiedergabelisten aufgeklappt",
    "Open the library pane back up":
        "Den Bibliotheksbereich wieder öffnen",
    "Collapse the whole pane —\n📚 Library and 🏆 Tournaments together":
        "Den ganzen Bereich einklappen —\n📚 Bibliothek und 🏆 Turniere zusammen",
    "📚 Library pane collapsed — the arrow in the tab bar opens it":
        "📚 Bibliotheksbereich eingeklappt — der Pfeil in der Reiterleiste öffnet ihn",
    "📚 Library pane open":
        "📚 Bibliotheksbereich offen",
    "It failed":
        "Fehlgeschlagen",
    "Stopped — nothing was changed.":
        "Gestoppt — nichts wurde geändert.",
    "AI playlist stopped.":
        "KI-Wiedergabeliste gestoppt.",
    "Why these tracks":
        "Warum diese Titel",
    "📅 Planning tournament day…":
        "📅 Plane den Turniertag…",
    "Playlist not read":
        "Wiedergabeliste nicht gelesen",
    "🎵 Checking music…":
        "🎵 Prüfe die Musik…",
    "✅  No tempo / length issues in the current tracks.":
        "✅  Keine Tempo- oder Längenprobleme in den aktuellen Titeln.",
    "No tracks in any open playlist — drag playlists into the 📂 tab to check loose files.":
        "Keine Titel in einer offenen Wiedergabeliste — zieh Wiedergabelisten in den 📂-Reiter, um lose Dateien zu prüfen.",
    "Method <span style='color:#b00'>(not used in playlist mode)</span>:":
        "Verfahren <span style='color:#b00'>(im Wiedergabelisten-Modus nicht verwendet)</span>:",
    "📁 Reading the dropped folder…":
        "📁 Lese den hineingezogenen Ordner…",
    "Drop one or more audio files here, or click to browse":
        "Eine oder mehrere Audiodateien hier ablegen oder zum Auswählen klicken",
    "Empty — switch ✏ Edit on to fill it":
        "Leer — schalte ✏ Bearbeiten ein, um es zu füllen",
    "Editing ON — drop, drag, recolour and reshape the wall.\nSwitch off before the tournament so nothing moves by accident.":
        "Bearbeiten AN — Pads ablegen, verschieben, umfärben und die Wand umbauen.\nVor dem Turnier ausschalten, damit nichts versehentlich verrutscht.",
    "Locked: pads only fire. Click to edit the wall.":
        "Gesperrt: Pads spielen nur ab. Klicken, um die Wand zu bearbeiten.",
    "🎛 Cartwall shown":
        "🎛 Cartwall eingeblendet",
    "🎛 Cartwall hidden":
        "🎛 Cartwall ausgeblendet",
    "✏️ Editing highlights — playback paused; scrub to a crash, ⏯ to listen, 🎯 sets a mark at the playhead.":
        "✏️ Höhepunkte bearbeiten — Wiedergabe pausiert; spul zu einem Crash, ⏯ zum Anhören, 🎯 setzt eine Marke an der Abspielposition.",
    "✔ Highlights armed — playback pauses at the stop once so you can check it.":
        "✔ Höhepunkte scharf — die Wiedergabe hält einmal am Stopp, damit du ihn prüfen kannst.",
    "🖥 The presenter's screen was disconnected — it opens again when the screen is back.":
        "🖥 Der Bildschirm der Präsentation wurde getrennt — sie öffnet sich wieder, sobald er zurück ist.",
    "⏹ The next title was removed during the pause — nothing was started.":
        "⏹ Der nächste Titel wurde während der Pause entfernt — nichts wurde gestartet.",
    "✔  Done editing":
        "✔  Bearbeitung beenden",
    "duck":
        "leise",
    "instrumental (🎙️ Demucs-measured)":
        "Instrumental (🎙️ per Demucs gemessen)",
    "instrumental (🎙️ audio-detected)":
        "Instrumental (🎙️ am Audio erkannt)",
    "🎄 Christmas":
        "🎄 Weihnachten",
    "Similarity":
        "Ähnlichkeit",
    "Match":
        "Treffer",
    "Played together":
        "Zusammen gespielt",
    "Classes: %s":
        "Klassen: %s",
    "In these matching past lists:":
        "In diesen passenden früheren Listen:",
    "… +%d more":
        "… +%d weitere",
    "In %d of your playlists":
        "In %d deiner Wiedergabelisten",
    "Played in: %s":
        "Gespielt in: %s",
    "▶ This list is playing: this switch decides what follows the title.":
        "▶ Diese Liste spielt gerade: Dieser Schalter entscheidet, was nach dem Titel kommt.",
    "in the archive since %s":
        "im Archiv seit %s",
    "%s, sounds like %s (%d%%)":
        "%s, klingt wie %s (%d %%)",
    "%s, sounds like %s (%s)":
        "%s, klingt wie %s (%s)",
    "sounds like '%s' of the first heat (%s)":
        "klingt wie „%s“ aus der ersten Gruppe (%s)",
    "sounds like '%s' of the first heat":
        "klingt wie „%s“ aus der ersten Gruppe",
    "timbre top %d %%":
        "Timbre Top %d %%",
    "groove top %d %%":
        "Groove Top %d %%",
    "melody top %d %%":
        "Melodie Top %d %%",
    "MERT top %d %%": "MERT Top %d %%",
    "played %d× at the class":
        "%d× in der Startklasse gespielt",
    "never played at the class":
        "in der Startklasse nie gespielt",
    "a version of %s, played %d× at the class":
        "eine Version von %s — das Original lief %d× in der Startklasse",
    "a version of %s, never played at the class":
        "eine Version von %s — das Original lief nie in der Startklasse",
    # ── 🏆 the event plan's run ──
    "Titles to choose from":
        "Titel zur Auswahl",
    "%d from this event's past years, %d from other events' lists of the "
    "class, %d new in the archive, %d rarely played at the class (new ones "
    "included)":
        "%d aus früheren Jahren dieser Veranstaltung, %d von Listen anderer "
        "Turniere derselben Startklasse, %d neu im Archiv, %d selten in der "
        "Startklasse gespielt (neue eingeschlossen)",
    # ── 🏆 the event mode of the AI dialog ──
    "🏆  Event — a whole day of competitions, planned from its history":
        "🏆  Veranstaltung — ein ganzer Turniertag, geplant aus seiner Geschichte",
    "Paste the event's schedule. Every competition gets up to three\n"
    "variants, drawn from the event's earlier editions, the class's\n"
    "lists at other events and titles that sound like those.":
        "Füge den Zeitplan der Veranstaltung ein. Jedes Turnier bekommt bis zu drei\n"
        "Varianten, aus früheren Ausgaben der Veranstaltung, den Listen der Klasse\n"
        "bei anderen Veranstaltungen und Titeln, die ähnlich klingen.",
    "Paste the event's schedule, one competition per line:\n"
    "\n"
    "Sa: 10:00 HGR S STD 3-2-1\n"
    "So: 14:00 SEN I S STD (24) 2-1\n"
    "J & J (LW; TG; CC; RB) VR ZR ER 24 - 12 - 6":
        "Füge den Zeitplan der Veranstaltung ein, ein Turnier pro Zeile:\n"
        "\n"
        "Sa: 10:00 HGR S STD 3-2-1\n"
        "So: 14:00 SEN I S STD (24) 2-1\n"
        "J & J (LW; TG; CC; RB) VR ZR ER 24 - 12 - 6",
    "Competition":
        "Turnier",
    "Dances":
        "Tänze",
    "Heats per round":
        "Gruppen pro Runde",
    "What was read from the schedule. Double-click a cell to correct\n"
    "it — the class (S, A … D), the dance codes, the heats per round.":
        "Was aus dem Zeitplan gelesen wurde. Doppelklick auf eine Zelle, um sie zu\n"
        "korrigieren — die Klasse (S, A … D), die Tanzkürzel, die Gruppen pro Runde.",
    "Event:":
        "Veranstaltung:",
    "%d editions":
        "%d Ausgaben",
    "The event whose earlier editions are its history — the folders\n"
    "of that name in the playlist folder, whatever the year.":
        "Die Veranstaltung, deren frühere Ausgaben ihre Geschichte sind — die Ordner\n"
        "dieses Namens im Wiedergabelisten-Ordner, egal aus welchem Jahr.",
    "Year planned:":
        "Geplantes Jahr:",
    "Editions of this year and later are not used as history.":
        "Ausgaben aus diesem und späteren Jahren zählen nicht als Geschichte.",
    "Earlier editions of the event":
        "Frühere Ausgaben der Veranstaltung",
    "Lists of the same class from other events":
        "Listen derselben Klasse von anderen Veranstaltungen",
    "New titles:":
        "Neue Titel:",
    "How much of a variant may be titles that came into the archive in\n"
    "the last 24 months and were never played at the class. \"Like last\n"
    "year\" takes none — it offers them as replacements instead.":
        "Wie viel einer Variante Titel sein dürfen, die in den letzten 24 Monaten\n"
        "ins Archiv kamen und in der Startklasse nie gespielt wurden. „Wie letztes\n"
        "Jahr“ nimmt keine — es bietet sie stattdessen als Ersatz an.",
    "Rarely played:":
        "Selten gespielt:",
    "How much of a variant may be titles played at most twice at the\n"
    "class so far, new ones included, the ones that sound like the\n"
    "played ones first. \"Like last year\" takes none.":
        "Wie viel einer Variante Titel sein dürfen, die in der Startklasse bisher\n"
        "höchstens zweimal gespielt wurden, neue eingeschlossen — die, die wie\n"
        "die gespielten klingen, zuerst. „Wie letztes Jahr“ nimmt keine.",
    "Variants:":
        "Varianten:",
    "Like last year":
        "Wie letztes Jahr",
    "Last year, renewed":
        "Wie letztes Jahr, erneuert",
    "Proven + fresh":
        "Bewährt + frisch",
    "Variety":
        "Abwechslung",
    "🤖  Let the AI check the drafts":
        "🤖  Die KI die Entwürfe prüfen lassen",
    "The model reads every draft and proposes swaps; each one is\n"
    "checked against the day before it goes in. Without it the\n"
    "computed plan is shown as it is.":
        "Das Modell liest jeden Entwurf und schlägt Tausche vor; jeder wird gegen\n"
        "den Tag geprüft, bevor er übernommen wird. Ohne die KI wird der\n"
        "berechnete Plan so gezeigt, wie er ist.",

    # ── 🏆 the event plan in the main window ──
    "Event plan":
        "Veranstaltungsplan",
    "No competition could be read from the schedule. Each line\n"
    "needs a class, a style (STD/LAT) or its dances in brackets,\n"
    "and the heats per round, e.g.  'HGR S STD 3-2-1'.":
        "Aus dem Zeitplan ließ sich kein Turnier lesen. Jede Zeile\n"
        "braucht eine Startklasse, eine Sektion (STD/LAT) oder ihre Tänze in Klammern\n"
        "und die Gruppen pro Runde, z. B.  „HGR S STD 3-2-1“.",
    "Tick at least one variant to plan.":
        "Hake mindestens eine Variante zum Planen an.",
    "no earlier edition found — the class lists carry the plan":
        "keine frühere Ausgabe gefunden — die Klassenlisten tragen den Plan",
    "not used":
        "nicht genutzt",
    "%d competitions. Earlier editions: %s":
        "%d Turniere. Frühere Ausgaben: %s",
    "Asking again about: %s":
        "Erneut gefragt zu: %s",
    "Event":
        "Veranstaltung",
    "The plan":
        "Der Plan",
    "🏆 Planning the event…":
        "🏆 Plane die Veranstaltung…",
    "🏆 %d competitions planned in %d variants":
        "🏆 %d Turniere in %d Varianten geplant",
    "The AI's limit held back: %s\n\n%s\n\n"
    "Wait and ask again by itself in %d minutes?":
        "Das Limit der KI hat zurückgehalten: %s\n\n%s\n\n"
        "Warten und in %d Minuten selbst erneut fragen?",
    "🏆 Asking the AI again at %s":
        "🏆 Frage die KI um %s erneut",
    "1 swap not applied, kept for your choice":
        "1 Tausch nicht übernommen, für deine Wahl aufbewahrt",
    "%d swaps not applied, kept for your choice":
        "%d Tausche nicht übernommen, für deine Wahl aufbewahrt",
    "the AI could not check it — the plan stands":
        "die KI konnte es nicht prüfen — der Plan steht",
    "held back by the AI's limit — ask again later":
        "vom Limit der KI zurückgehalten — frag später erneut",

    # ── 🏆 the event plan side by side ──
    "🏆 Event plan":
        "🏆 Veranstaltungsplan",
    "🟦 This event's lists":
        "🟦 Listen dieser Veranstaltung",
    "🟩 The class lists":
        "🟩 Listen der Klasse",
    "🟨 New titles":
        "🟨 Neue Titel",
    "🟧 Rarely played":
        "🟧 Selten gespielt",
    "⬜ Library":
        "⬜ Bibliothek",
    "AI: %s":
        "KI: %s",
    "↺ Replaces '%s' of last year — %s":
        "↺ Ersetzt „%s“ vom letzten Jahr — %s",
    "↻ Suggested instead: %s — %s":
        "↻ Stattdessen vorgeschlagen: %s — %s",
    "✋ The AI wanted '%s': %s":
        "✋ Die KI wollte „%s“: %s",
    "⏳ Ask about the held back now":
        "⏳ Zurückgehaltene jetzt fragen",
    "🔁 Second round":
        "🔁 2. Runde",
    "Ask the AI again where a swap was lost, to fill or improve those slots.":
        "Die KI erneut fragen, wo ein Tausch verloren ging, um diese Plätze\n"
        "zu füllen oder zu verbessern.",
    "Variant:":
        "Variante:",
    "The earlier editions had no list of this competition — "
    "'like similar competitions' fills it from the class lists 🟩":
        "Die früheren Ausgaben hatten keine Liste dieses Turniers — "
        "„wie ähnliche Turniere“ füllt es aus den Listen der Startklasse 🟩",
    "Like similar competitions":
        "Wie ähnliche Turniere",
    "The variant of the competition in front — each tab keeps its own, ✔ in "
    "its header; a click on a column header chooses it too":
        "Die Variante des vorne liegenden Turniers — jeder Tab behält seine "
        "eigene, ✔ in ihrem Spaltenkopf; ein Klick auf einen Spaltenkopf wählt "
        "sie auch",
    "Drag a title onto the same dance in another variant to take it over "
    "there, within its variant to swap the two":
        "Zieh einen Titel auf denselben Tanz einer anderen Variante, um ihn dort "
        "zu übernehmen, innerhalb seiner Variante, um die beiden zu tauschen",
    "'%s' ⇄ '%s': %s.\n\nSwap anyway?":
        "„%s“ ⇄ „%s“: %s.\n\nTrotzdem tauschen?",
    "▶ A title's ▶ or Space plays it, again stops it; Ctrl+click in the menu "
    "one to choose from":
        "▶ Das ▶ eines Titels oder die Leertaste spielt ihn, noch einmal stoppt "
        "ihn; Strg+Klick im Menü einen zur Auswahl",
    "📅 Into the tournament-day decks":
        "📅 In die Turniertag-Decks übernehmen",
    "🏆  Open the last plan":
        "🏆  Letzten Plan öffnen",
    "Show the last event plan side by side again, as you left it —\n"
    "nothing is planned or asked anew.":
        "Zeigt den letzten Veranstaltungsplan wieder im Vergleich, so wie du\n"
        "ihn verlassen hast — nichts wird neu geplant oder gefragt.",
    "⏳ Held back by the AI's limit: %s":
        "⏳ Vom Limit der KI zurückgehalten: %s",
    "⚠ The AI could not check: %s — the plan stands":
        "⚠ Die KI konnte nicht prüfen: %s — der Plan steht",
    "🔁 A swap was lost at: %s — a second round can fill or improve those slots":
        "🔁 Ein Tausch ging verloren bei: %s — eine 2. Runde kann diese Plätze "
        "füllen oder verbessern",
    "Double-click or right-click a title for what else fits there.  🟦 event  "
    "🟩 class lists  🟨 new  🟧 rarely played  ⬜ library  "
    "↺ replaces last year's title  ↻ a replacement is offered  "
    "✋ the AI wanted another":
        "Doppel- oder Rechtsklick auf einen Titel zeigt, was sonst dorthin passt.  "
        "🟦 Veranstaltung  🟩 Klassenlisten  🟨 neu  🟧 selten gespielt  ⬜ Bibliothek  "
        "↺ ersetzt einen Titel vom letzten Jahr  "
        "↻ ein Ersatz wird angeboten  ✋ die KI wollte einen anderen",
    "'Last year, renewed' found no sound-alike to swap here — the same as 'Like last year'":
        "„Wie letztes Jahr, erneuert“ fand hier keinen Klangzwilling zum Tauschen — "
        "gleich wie „Wie letztes Jahr“",
    "↺ Back to last year: %s":
        "↺ Zurück zum letzten Jahr: %s",
    "↻ Take the suggestion: %s":
        "↻ Vorschlag übernehmen: %s",
    "✋ The AI wanted: %s (%s)":
        "✋ Die KI wollte: %s (%s)",
    "'%s' %s.\n\nPut it in anyway?":
        "„%s“ %s.\n\nTrotzdem einsetzen?",
    "🏆  %s: %d competitions into %d deck(s)":
        "🏆  %s: %d Turniere in %d Deck(s)",
    # why a title did not go in — the planner's reasons, shown in the window
    "already plays that day":
        "läuft an dem Tag schon",
    "already plays in that round":
        "läuft in der Runde schon",
    "is offered for another slot":
        "ist für einen anderen Platz vorgeschlagen",
    "too many swaps":
        "zu viele Tausche",
    "that slot is swapped already":
        "der Platz ist schon getauscht",
    "belongs to another competition's history":
        "gehört in die Geschichte eines anderen Turniers",
    "nothing there to offer a replacement for":
        "dort steht nichts, wofür es Ersatz geben könnte",
    # ── 📦 Venue pack ──
    "📦 Venue pack": "📦 Hallenpaket",
    "Take this desk to another PC in one file: the settings, every deck "
    "and wishlist, the 🎛 cartwall with its pads and keys — and, if you "
    "want, the music they use. Folder settings stay with each PC.":
        "Dieses Pult in einer Datei auf einen anderen PC mitnehmen: die "
        "Einstellungen, alle Decks und Wunschlisten, die 🎛 Cartwall mit Pads "
        "und Tasten — und auf Wunsch die Musik dazu. Ordner-Einstellungen "
        "bleiben bei jedem PC.",
    "📦  Export venue pack…": "📦  Hallenpaket exportieren…",
    "📥  Import venue pack…": "📥  Hallenpaket importieren…",
    "Save this desk to one file to take to another PC: the settings,\n"
    "every deck and wishlist, the 🎛 cartwall with its pads and keys —\n"
    "and, if you want, the music they use. Folder settings stay with\n"
    "each PC.":
        "Dieses Pult in eine Datei speichern, um es auf einen anderen PC\n"
        "mitzunehmen: die Einstellungen, alle Decks und Wunschlisten, die\n"
        "🎛 Cartwall mit Pads und Tasten — und auf Wunsch die Musik dazu.\n"
        "Ordner-Einstellungen bleiben bei jedem PC.",
    "Load a venue pack made on another PC. It replaces this PC's\n"
    "settings, decks and cartwall at the next start; what it replaces\n"
    "is kept in a before-venue-import folder next to them.":
        "Ein Hallenpaket von einem anderen PC laden. Es ersetzt beim\n"
        "nächsten Start Einstellungen, Decks und Cartwall dieses PCs; das\n"
        "Ersetzte bleibt in einem Ordner before-venue-import daneben erhalten.",
    "Export venue pack": "Hallenpaket exportieren",
    "Import venue pack": "Hallenpaket importieren",
    "Include the music files?\n\n"
    "Yes: the %d track(s) the decks and the cartwall use go into the pack too "
    "(%s MB) — the other PC needs nothing else.\n"
    "No: settings, decks and cartwall only — the other PC has the music already.":
        "Die Musikdateien mitnehmen?\n\n"
        "Ja: die %d Titel, die Decks und Cartwall verwenden, kommen mit ins Paket "
        "(%s MB) — der andere PC braucht sonst nichts.\n"
        "Nein: nur Einstellungen, Decks und Cartwall — der andere PC hat die "
        "Musik schon.",
    "Venue packs": "Hallenpakete",
    "📦 Writing the venue pack…": "📦 Hallenpaket wird geschrieben…",
    "📥 Unpacking the venue pack…": "📥 Hallenpaket wird ausgepackt…",
    "All files": "Alle Dateien",
    "📦 Venue pack cancelled — nothing was written.":
        "📦 Hallenpaket abgebrochen — es wurde nichts geschrieben.",
    "📦 Venue pack saved to:\n%s": "📦 Hallenpaket gespeichert unter:\n%s",
    "%d track(s) included.": "%d Titel sind enthalten.",
    "⚠ %d track(s) were missing on disk and are not in the pack.":
        "⚠ %d Titel fehlten auf der Platte und sind nicht im Paket.",
    "⚠ %d track(s) of the pack were not unpacked: this PC cannot take their file names. They keep the path of the other PC.":
        "⚠ %d Titel aus dem Paket wurden nicht entpackt: Dieser PC lässt ihre Dateinamen nicht zu. Sie behalten den Pfad des anderen PCs.",
    "This is no venue pack:": "Das ist kein Hallenpaket:",
    "The pack carries %d music file(s).\n\n"
    "Yes: unpack them into a folder of this PC — the decks and the cartwall "
    "then play them from there.\n"
    "No: leave them in the pack — this PC has the music already "
    "(🧭 Fix paths finds it if it lives elsewhere).":
        "Das Paket enthält %d Musikdatei(en).\n\n"
        "Ja: in einen Ordner dieses PCs auspacken — Decks und Cartwall spielen "
        "sie dann von dort.\n"
        "Nein: im Paket lassen — dieser PC hat die Musik schon "
        "(🧭 Pfade korrigieren findet sie, wenn sie woanders liegt).",
    "Folder for the venue pack's music": "Ordner für die Musik des Hallenpakets",
    "📥 Venue pack import cancelled.": "📥 Import des Hallenpakets abgebrochen.",
    "The import did not run:": "Der Import ist nicht gelaufen:",
    "The venue pack takes over at the next start: settings, decks and "
    "cartwall are replaced then, and what they replace is kept in a "
    "before-venue-import folder.\n\n"
    "Anything you change before that is lost.\n\n"
    "Restart now?":
        "Das Hallenpaket übernimmt beim nächsten Start: Einstellungen, Decks "
        "und Cartwall werden dann ersetzt, das Ersetzte bleibt in einem Ordner "
        "before-venue-import erhalten.\n\n"
        "Was du bis dahin änderst, geht verloren.\n\n"
        "Jetzt neu starten?",

    # ── 📱 Phone remote ──
    "Play, skip, fade and fire pads from a phone's browser on this "
    "network — no app to install. The server's window shows the "
    "address, a QR code that logs the phone in, and the PIN.":
        "Abspielen, weiterschalten, ausblenden und Pads auslösen — im "
        "Browser eines Handys in diesem Netzwerk, ohne App. Das Fenster des "
        "Servers zeigt die Adresse, einen QR-Code, der das Handy anmeldet, "
        "und die PIN.",
    "📱  Start Server": "📱  Server starten",
    "📱  Stop Server": "📱  Server stoppen",
    "Stops the phone remote's server — connected phones lose the remote.":
        "Stoppt den Server der Handy-Fernbedienung — verbundene Handys "
        "verlieren die Fernbedienung.",
    "The phone remote's server is running — click to open or close its window.":
        "Der Server der Handy-Fernbedienung läuft — Klick öffnet oder schließt sein Fenster.",
    "The hardware controller is connected — click for its window.":
        "Der Hardware-Controller ist verbunden — klicken für sein Fenster.",
    "Starts the server and opens its window — stop it there again.\n\n"
    "Only phones on the same network get in, and only with the PIN;\n"
    "wrong PINs lock the phone out for a while.\n"
    "Windows may ask once whether the app may use the network —\n"
    "allow it for private networks.":
        "Startet den Server und öffnet sein Fenster — dort auch wieder stoppen.\n\n"
        "Nur Handys im selben Netz kommen rein, und nur mit der PIN;\n"
        "falsche PINs sperren das Handy eine Weile aus.\n"
        "Windows fragt evtl. einmal, ob die App das Netzwerk nutzen darf —\n"
        "für private Netzwerke erlauben.",
    "New PIN": "Neue PIN",
    "Make up a new PIN — phones that know the old one have to enter it again.":
        "Neue PIN ausdenken — Handys mit der alten müssen sie neu eingeben.",
    "📱 Remote":
        "📱 Fernbedienung",
    "📱 The phone remote could not start: %s":
        "📱 Die Handy-Fernbedienung konnte nicht starten: %s",
    "📱 Phone remote on — open %s on the phone, PIN %s":
        "📱 Handy-Fernbedienung an — auf dem Handy %s öffnen, PIN %s",
    # 📱 The phone remote's window
    "📱  Phone remote": "📱  Handy-Fernbedienung",
    "Scan the code with the phone's camera — it opens the remote, logged in. "
    "Or type the address:":
        "Den Code mit der Handykamera scannen — er öffnet die Fernbedienung, "
        "schon angemeldet. Oder die Adresse eintippen:",
    "This PC is on more than one network. The first one is the way to\n"
    "the internet, usually the Wi-Fi the phone is on as well.":
        "Dieser PC hängt in mehr als einem Netzwerk. Das erste ist der Weg\n"
        "ins Internet, meist das WLAN, in dem auch das Handy ist.",
    "Opens the remote in this PC's browser — a quick test that the server answers.":
        "Öffnet die Fernbedienung im Browser dieses PCs — ein schneller Test, "
        "ob der Server antwortet.",
    "Nothing turns up in the log when the phone tries? Then a firewall on this PC "
    "drops it: allow the program below for private networks (Windows Defender "
    "Firewall, or your security suite's own, e.g. Norton → Firewall → Program "
    "Control). The phone must be on the same Wi-Fi.%s":
        "Im Protokoll erscheint nichts, wenn das Handy es versucht? Dann verwirft "
        "eine Firewall auf diesem PC die Anfrage: erlaube das Programm unten für "
        "private Netzwerke (Windows Defender Firewall oder die deiner Sicherheits-"
        "Suite, z. B. Norton → Firewall → Programmsteuerung). Das Handy muss im "
        "selben WLAN sein.%s",
    "Log": "Protokoll",
    "● Running — port %d": "● Läuft — Port %d",
    "○ Stopped": "○ Gestoppt",
    "■  Stop": "■  Stoppen",
    "▶  Start": "▶  Starten",
    "No network found — is this PC on the Wi-Fi?":
        "Kein Netzwerk gefunden — ist dieser PC im WLAN?",
    "Press Start — the code to scan shows up here.":
        "Auf Starten drücken — dann erscheint hier der Code zum Scannen.",
    "Connecting… the code to scan shows up as soon as guests can reach the page.":
        "Verbinde… der Code zum Scannen erscheint, sobald Gäste die Seite erreichen.",
    "No QR code: the segno package is missing. Type the address instead.":
        "Kein QR-Code: das Paket segno fehlt. Stattdessen die Adresse eintippen.",
    "▶ Server started on port %(detail)s": "▶ Server gestartet auf Port %(detail)s",
    "■ Server stopped": "■ Server gestoppt",
    "%(ip)s opened the page": "%(ip)s hat die Seite geöffnet",
    "✔ %(ip)s logged in with the PIN": "✔ %(ip)s hat sich mit der PIN angemeldet",
    "✖ %(ip)s sent a wrong PIN": "✖ %(ip)s hat eine falsche PIN geschickt",
    "⛔ %(ip)s locked out for %(detail)s s — too many wrong PINs":
        "⛔ %(ip)s für %(detail)s s gesperrt — zu viele falsche PINs",
    "⛔ New phones refused until a new PIN — too many wrong PINs from the network":
        "⛔ Neue Handys gesperrt bis zu einer neuen PIN — zu viele falsche PINs aus dem Netz",
    "⛔ %(ip)s refused — not on the local network":
        "⛔ %(ip)s abgewiesen — nicht im lokalen Netzwerk",
    "⚠ Could not start: %(detail)s": "⚠ Konnte nicht starten: %(detail)s",
    "DanceSport Player remote": "Fernbedienung — DanceSport Player",
    "Connect": "Verbinden",
    "Wrong PIN": "Falsche PIN",
    "Too many wrong PINs — wait, or ask the desk for a new PIN":
        "Zu viele falsche PINs — warten oder am Pult eine neue PIN holen",
    "No connection to the desk": "Keine Verbindung zum Pult",
    "Nothing is playing": "Es läuft nichts",
    "Play \"%s\" now? The playing title fades out.":
        "\"%s\" jetzt spielen? Der laufende Titel wird ausgeblendet.",
    "Stop all pads": "Alle Pads stoppen",
    "Next": "Weiter",
    "Fade & hold": "Ausblenden & halten",
    "Announce next dance": "Nächsten Tanz ansagen",
    "Crossfade": "Überblenden",
    "Manual": "Manuell",

    # ── 🌐 The other languages, in the ⚙ Settings combo ──
    "Menus, buttons and dialogs are in Spanish. Dances and rounds keep their "
    "international English names; track names and anything read from your "
    "files stay as they are.":
        "Menüs, Knöpfe und Dialoge auf Spanisch. Tänze und Runden tragen ihre "
        "internationalen englischen Namen; Titel und alles aus deinen Dateien "
        "bleibt, wie es ist.",
    "Menus, buttons and dialogs are in Dutch. Dances and rounds keep their "
    "international English names; track names and anything read from your "
    "files stay as they are.":
        "Menüs, Knöpfe und Dialoge auf Niederländisch. Tänze und Runden tragen "
        "ihre internationalen englischen Namen; Titel und alles aus deinen "
        "Dateien bleibt, wie es ist.",
    "Menus, buttons and dialogs are in Russian. Dances and rounds keep their "
    "international English names; track names and anything read from your "
    "files stay as they are.":
        "Menüs, Knöpfe und Dialoge auf Russisch. Tänze und Runden tragen ihre "
        "internationalen englischen Namen; Titel und alles aus deinen Dateien "
        "bleibt, wie es ist.",

    # ── 🎛 Hardware controller ──
    '🎛  Controller':
        '🎛  DJ-Controller',
    'Play, skip, fade, set the volume and fire cartwall pads from a USB MIDI controller (e.g. Korg nanoKONTROL2) or a HID one (e.g. a Traktor controller in its native mode). Pick the device, load a profile or click Learn and press the button that should do it.':
        'Abspielen, überspringen, ausblenden, die Lautstärke stellen und Cartwall-Pads auslösen – mit einem USB-MIDI-Controller (z. B. Korg nanoKONTROL2) oder einem HID-Controller (z. B. einem Traktor-Controller im nativen Modus). Gerät wählen, ein Profil laden oder auf Anlernen klicken und den Knopf drücken, der es tun soll.',
    '— none —':
        '— keiner —',
    'Device:':
        'Gerät:',
    'Look for devices again':
        'Erneut nach Geräten suchen',
    'Show all HID devices, not only DJ controllers':
        'Alle HID-Geräte zeigen, nicht nur DJ-Controller',
    'Presets ▾':
        'Vorlagen ▾',
    '📂  Load profile…':
        '📂  Profil laden…',
    '💾  Save profile…':
        '💾  Profil speichern…',
    'Control':
        'Bedienelement',
    'Learn':
        'Anlernen',
    'Unbind this action':
        'Zuordnung lösen',
    '%s — not plugged in':
        '%s — nicht angeschlossen',
    '● Connected — %s':
        '● Verbunden — %s',
    '○ Not connected — %s':
        '○ Nicht verbunden — %s',
    'No controller chosen.':
        'Kein Controller gewählt.',
    'Profile: %s':
        'Profil: %s',
    'own':
        'eigenes',
    'Press or move a control…':
        'Element drücken oder bewegen…',
    'on the fader — %s':
        'über den Fader — %s',
    'Load controller profile':
        'Controller-Profil laden',
    'Controller profiles (*.json)':
        'Controller-Profile (*.json)',
    'This file is not a controller profile:\n%s':
        'Diese Datei ist kein Controller-Profil:\n%s',
    'Save controller profile':
        'Controller-Profil speichern',
    'Could not save the profile:\n%s':
        'Profil konnte nicht gespeichert werden:\n%s',
    'not bound':
        'nicht zugeordnet',
    'Last: %(control)s = %(value)d%% → %(action)s':
        'Zuletzt: %(control)s = %(value)d%% → %(action)s',
    '🎛  Cartwall pad %d':
        '🎛  Cartwall-Pad %d',
    '⏯  Play / pause':
        '⏯  Abspielen / Pause',
    '⏭  Next title':
        '⏭  Nächster Titel',
    '⏮  Previous title':
        '⏮  Vorheriger Titel',
    '⇤  Back to the start (0:00)':
        '⇤  Zurück an den Anfang (0:00)',
    '⏪  Back 10 s':
        '⏪  10 s zurück',
    '⏩  Forward 10 s':
        '⏩  10 s vor',
    '🔁  Repeat this title on / off':
        '🔁  Diesen Titel wiederholen an / aus',
    '🔉↓  Fade out now':
        '🔉↓  Jetzt ausblenden',
    '🛑  Fade out and hold':
        '🛑  Ausblenden und halten',
    '☕  Fade out, then the pause music':
        '☕  Ausblenden, dann die Pausenmusik',
    '🔀  Crossfade into the next title now':
        '🔀  Jetzt in den nächsten Titel überblenden',
    '⏱➕  Extend the pause':
        '⏱➕  Pause verlängern',
    '⏭/✋  Auto-advance / manual':
        '⏭/✋  Automatisch weiter / manuell',
    '⏱  Play length shorter':
        '⏱  Spieldauer kürzer',
    '⏱  Play length longer':
        '⏱  Spieldauer länger',
    '🛋  Relaxed on / off':
        '🛋  Gemütlich an / aus',
    '🛋 Relaxed: %s T%s → T%s':
        '🛋 Gemütlich: %s T%s → T%s',
    '⚠ %s measured at T%s, far over the T%s limit: probably a wrong measure, not slowed':
        '⚠ %s mit T%s gemessen, weit über dem Limit T%s: vermutlich falsch gemessen, nicht verlangsamt',
    '⚠ %s measured at T%s, outside the TSO band T%s–T%s: probably a wrong measure, not pitched':
        '⚠ %s mit T%s gemessen, außerhalb des TSO-Bereichs T%s–T%s: vermutlich falsch gemessen, nicht angepasst',
    '🔉  Duck, mute, back to full':
        '🔉  Absenken, stumm, wieder voll',
    '🔈  Announce the next dance on / off':
        '🔈  Nächsten Tanz ansagen an / aus',
    '🔊  Music volume (fader or knob)':
        '🔊  Musiklautstärke (Fader oder Regler)',
    '⏹  Stop all pads':
        '⏹  Alle Pads stoppen',
    '⏹  Stop all music at once, without a fade':
        '⏹  Alle Musik sofort stoppen, ohne Ausblenden',
    'Play, skip, fade, set the volume and fire cartwall pads from a USB MIDI or HID controller — a profile for the Korg nanoKONTROL2 is built in, any other is learned by pressing its buttons.':
        'Abspielen, überspringen, ausblenden, die Lautstärke stellen und Cartwall-Pads auslösen – mit einem USB-MIDI- oder HID-Controller. Ein Profil für den Korg nanoKONTROL2 ist eingebaut, jeden anderen lernt man an, indem man seine Knöpfe drückt.',
    '🎛  Set up…':
        '🎛  Einrichten…',
    # 🤸 the practice panel's own name
    "Practice": "Eintanzen",
    "Practice / Party": "Eintanzen / Party",
    "🤸  Practice / Party": "🤸  Eintanzen / Party",
    "🤸  Practice / Party ▾": "🤸  Eintanzen / Party ▾",
    "Tempo from the file name": "Tempo aus dem Dateinamen",
    "Tempo from the BPM tag (%s bpm)": "Tempo aus dem BPM-Tag (%s bpm)",
    "Tempo from the title tag": "Tempo aus dem Titel-Tag",
    "🔈  Sound outputs":
        "🔈  Audioausgänge",
    "%s %s is not connected — it plays on the system default.":
        "%s %s ist nicht angeschlossen — es spielt auf dem Systemstandard.",
    "🎧 Pre-listen is on the music's own output — every preview is refused.":
        "🎧 Vorhören liegt auf dem Ausgang der Musik — jedes Vorhören wird abgelehnt.",
    "🎧 Pre-listen is on the same output as the music — the hall hears every preview.":
        "🎧 Vorhören liegt auf demselben Ausgang wie die Musik — der Saal hört jedes Vorhören.",
    "Every chosen output is plugged in.":
        "Jeder gewählte Ausgang ist angeschlossen.",
    "%s is connected.":
        "%s ist verbunden.",
    "%s is not connected — plug it in if tonight needs it.":
        "%s ist nicht verbunden — anschließen, wenn er heute gebraucht wird.",
    "☀  Screen and sleep":
        "☀  Bildschirm und Ruhezustand",
    "While music plays or the presenter screen is up, the screen, the beamer and the computer stay awake.":
        "Solange Musik läuft oder der Präsentationsbildschirm offen ist, bleiben Bildschirm, Beamer und Computer wach.",
    "☀ Keep the screen awake is off — an hour nobody touches the desk blanks the screen and the beamer, and may put the computer to sleep.":
        "☀ Bildschirm wach halten ist aus — eine Stunde ohne Griff zum Pult schaltet Bildschirm und Beamer dunkel und kann den Computer schlafen legen.",
    "🧒  Kids' rounds":
        "🧒  Kinderrunden",
    "No title in the kids' rounds is flagged as not for kids.":
        "Kein Titel in den Kinderrunden ist als nicht kindgerecht markiert.",
    "%d titles not for kids: %s":
        "%d nicht kindgerechte Titel: %s",
    "%d titles maybe not for kids: %s":
        "%d Titel vielleicht nicht kindgerecht: %s",
    "%d of %d titles have no transcript — run 📝 Analyze lyrics.":
        "%d von %d Titeln haben kein Transkript — mit 📝 Liedtext analysieren nachholen.",
    "🔋  Power":
        "🔋  Stromversorgung",
    "🔌 On mains power":
        "🔌 Am Stromnetz",
    "🔋 On battery: plug in the charger":
        "🔋 Im Akkubetrieb: Ladegerät anschließen",
    "🔋 On battery, %d %%: plug in the charger":
        "🔋 Im Akkubetrieb, %d %%: Ladegerät anschließen",
    "🔴  Not ready — a sound output is not connected.":
        "🔴  Nicht bereit — ein Audioausgang ist nicht angeschlossen.",
    "⚙  Choose outputs…":
        "⚙  Ausgänge wählen…",
    "🎛  Open the controller…":
        "🎛  Controller öffnen…",
    "☀  Keep it awake":
        "☀  Wach halten",
    "🔀  Crossfade:":
        "🔀  Überblenden:",
    "crossfade → %s s":
        "Überblenden → %s s",
    "crossfade → off":
        "Überblenden → aus",
    "🔀 The last %s s of a title and the first %s s of the next play together:\nred the one going out, green the one coming in.":
        "🔀 Die letzten %s s eines Titels und die ersten %s s des nächsten spielen zusammen:\nrot der ausgehende, grün der kommende.",
    "🔀 No crossfade: one title ends, then the next starts.":
        "🔀 Kein Überblenden: ein Titel endet, dann beginnt der nächste.",
    "The next title comes in under the end of the\nlast one — only where the list walks on with\nno pause. Off: one ends, the next starts.":
        "Der nächste Titel setzt unter dem Ende des\nletzten ein — nur wo die Liste ohne Pause\nweiterläuft. Aus: einer endet, der nächste beginnt.",
    "The last seconds of a title and the first of the next play\ntogether: the old one fades out while the new one fades in,\nso the floor never hears a gap. Only where the list walks on\nby itself with no pause — a heat keeps its gap. Not after a\n🏁 round, a 🔁 title or a 🐂 Paso Doble run to its highlight.\n\nOff: one title ends, then the next starts. Every playlist\nkeeps its own answer.":
        "Die letzten Sekunden eines Titels und die ersten des nächsten\nspielen zusammen: der alte blendet aus, während der neue einblendet,\nso hört die Fläche nie eine Lücke. Nur wo die Liste von selbst\nohne Pause weiterläuft — eine Runde im Turnier behält ihre Lücke.\nNicht nach einer 🏁 Runde, einem 🔁 Titel oder einem 🐂 Paso Doble bis zum Höhepunkt.\n\nAus: ein Titel endet, dann beginnt der nächste. Jede Wiedergabeliste\nbehält ihre eigene Antwort.",
    "How long the two titles play together — half-second steps":
        "Wie lange die beiden Titel zusammen spielen — in halben Sekunden",
    "crossfade curve → %s":
        "Überblendkurve → %s",
    "equal power":
        "gleiche Leistung",
    "linear":
        "geradlinig",
    "S-curve":
        "S-Kurve",
    "🔀 Equal power: the two titles add up to one steady level\nall the way across — right for two unrelated songs.":
        "🔀 Gleiche Leistung: die beiden Titel ergeben zusammen einen gleichmäßigen\nPegel über die ganze Strecke — richtig für zwei verschiedene Songs.",
    "🔀 Linear: two straight lines, the way a plain mixer fader\ndoes it — a little quieter in the middle.":
        "🔀 Linear: zwei gerade Linien, wie ein einfacher Mischpult-Fader\nes macht — in der Mitte etwas leiser.",
    "🔀 S-curve: steady like equal power, but slow off both ends —\nthe new title is barely there at first, the old one lingers.":
        "🔀 S-Kurve: gleichmäßig wie gleiche Leistung, aber an beiden Enden langsam —\nder neue Titel ist anfangs kaum da, der alte klingt noch nach.",
    # ── 📨 Guest requests ──
    "📨  Guest requests":
        "📨  Gästewünsche",
    "📨  Guest requests…":
        "📨  Gästewünsche…",
    "Guests search the library on their phones and ask for a title, or\nleave a few words — it lands in an inbox, and you put it on the\nwishlist or dismiss it. Nothing a guest sends is played on its own.":
        "Gäste durchsuchen die Bibliothek auf dem Handy und wünschen sich einen\nTitel oder schreiben ein paar Worte — das landet im Posteingang, und du\nsetzt es auf die Wunschliste oder verwirfst es. Nichts davon spielt von selbst.",
    "Guests scan the code with their phone's camera — it opens the request page. Or show them the address:":
        "Gäste scannen den Code mit der Handykamera — er öffnet die Wunschseite. Oder die Adresse zeigen:",
    "This PC is on more than one network. The first one is the way to\nthe internet, usually the Wi-Fi the guests are on as well.":
        "Dieser PC ist in mehr als einem Netzwerk. Das erste ist der Weg ins\nInternet, meist das WLAN, in dem auch die Gäste sind.",
    "Opens the request page in this PC's browser — a quick test that the server answers.":
        "Öffnet die Wunschseite im Browser dieses PCs — ein schneller Test, ob der Server antwortet.",
    "New code":
        "Neuer Code",
    "Make up a new event code — older links and photos of the QR code stop working.":
        "Neuen Veranstaltungscode ausdenken — ältere Links und Fotos des QR-Codes gehen dann nicht mehr.",
    "⭐  To wishlist":
        "⭐  Auf die Wunschliste",
    "Put the requested title on the first ⭐ wishlist.":
        "Den gewünschten Titel auf die erste ⭐ Wunschliste setzen.",
    "✕  Dismiss":
        "✕  Verwerfen",
    "Take the request out of the inbox. The guest who asked reads the\nreason picked under \"Your requests\".":
        "Den Wunsch aus dem Posteingang nehmen. Wer ihn geschickt hat, liest den\ngewählten Grund unter „Eigene Wünsche“.",
    "Other…":
        "Anderer Grund…",
    "No reason":
        "Ohne Grund",
    "Dismiss":
        "Verwerfen",
    "What the guest reads:":
        "Das liest der Gast:",
    "Not suitable for this event":
        "Passt nicht zu dieser Veranstaltung",
    "Wrong dance or tempo for now":
        "Gerade der falsche Tanz oder das falsche Tempo",
    "Already played tonight":
        "Lief heute schon",
    "Not in the library":
        "Nicht in der Bibliothek",
    "Inbox":
        "Posteingang",
    "○ Closed":
        "○ Geschlossen",
    "● Open — port %d":
        "● Offen — Port %d",
    "Event code: %s":
        "Veranstaltungscode: %s",
    "▶ Guest requests open on port %(detail)s":
        "▶ Gästewünsche offen auf Port %(detail)s",
    "■ Guest requests closed":
        "■ Gästewünsche geschlossen",
    "📨 %(ip)s asks for %(detail)s":
        "📨 %(ip)s wünscht sich %(detail)s",
    "📨 %(ip)s wishes: %(detail)s":
        "📨 %(ip)s schreibt: %(detail)s",
    "✖ %(ip)s came with an old code":
        "✖ %(ip)s kam mit einem alten Code",
    "⛔ %(ip)s sent too many requests":
        "⛔ %(ip)s hat zu viele Wünsche geschickt",
    "Guest requests — click to open or close the inbox.":
        "Gästewünsche — Klick öffnet oder schließt den Posteingang.",
    "⭐ On the wishlist: %s":
        "⭐ Auf der Wunschliste: %s",
    "⭐ Already on the wishlist: %s":
        "⭐ Schon auf der Wunschliste: %s",
    "📨 Guest request: %s": "📨 Gästewunsch: %s",
    "📨 Guest wish: %s": "📨 Gast wünscht sich: %s",
    "📨 Guest requests could not start: %s":
        "📨 Gästewünsche konnten nicht starten: %s",
    "Song requests":
        "Musikwünsche",
    "Now playing":
        "Läuft gerade",
    "Request a song":
        "Titel wünschen",
    "Up next":
        "Als Nächstes",
    "Nothing lined up yet":
        "Noch nichts geplant",
    "Search a title or artist":
        "Titel oder Interpret suchen",
    "Loading the titles…":
        "Titel werden geladen…",
    "No matching title — write it as a wish below":
        "Kein passender Titel — unten als Wunsch schreiben",
    "Request":
        "Wünschen",
    "Not in the list? Write your wish:":
        "Nicht in der Liste? Wunsch hier schreiben:",
    "Send":
        "Senden",
    "Thank you — the DJ has your request":
        "Danke — der DJ hat den Wunsch bekommen",
    "That was a lot of requests — please wait a few minutes":
        "Das waren viele Wünsche — bitte ein paar Minuten warten",
    "Requests are closed right now":
        "Wünsche sind gerade geschlossen",
    "This link is out of date — scan the current QR code":
        "Dieser Link ist veraltet — bitte den aktuellen QR-Code scannen",
    "No connection to the DJ — try again in a moment":
        "Keine Verbindung zum DJ — gleich noch einmal versuchen",
    "Guests must be on the same Wi-Fi as this PC — or on its hotspot.":
        "Gäste müssen im selben WLAN wie dieser PC sein — oder in seinem Hotspot.",
    "Nothing turns up in the log when a phone on the Wi-Fi tries? Then a firewall on this PC drops it: allow the program below for private networks.%s":
        "Nichts im Log, wenn ein Handy im WLAN es versucht? Dann verwirft eine Firewall auf diesem PC die Anfrage: das Programm unten für private Netzwerke zulassen.%s",
    "The https address works on mobile data too, and on any Wi-Fi. It is new on every start — show the fresh QR code.":
        "Die https-Adresse funktioniert auch über mobile Daten und in jedem WLAN. Sie ist bei jedem Start neu — den frischen QR-Code zeigen.",
    "Guests reach the page:":
        "Gäste erreichen die Seite:",
    "Wi-Fi only":
        "Nur WLAN",
    "Wi-Fi and mobile data (Cloudflare tunnel)":
        "WLAN und mobile Daten (Cloudflare-Tunnel)",
    "Wi-Fi only: guests must be on the same Wi-Fi as this PC, or on its hotspot.\nCloudflare tunnel: a public https address leads to this PC as well —\nno account and no router setup; it changes with every start.\nNeeds the free cloudflared program (asked for on the first start).":
        "Nur WLAN: Gäste müssen im selben WLAN wie dieser PC sein oder in seinem Hotspot.\nCloudflare-Tunnel: eine öffentliche https-Adresse führt ebenfalls zu diesem PC —\nohne Konto und ohne Router-Einstellung; sie ändert sich bei jedem Start.\nBraucht das kostenlose Programm cloudflared (beim ersten Start wird gefragt).",
    "The tunnel needs Cloudflare's free cloudflared program (about 55 MB). Download it now from Cloudflare's releases on GitHub?\n\nIt goes to: %s":
        "Der Tunnel braucht Cloudflares kostenloses Programm cloudflared (etwa 55 MB). Jetzt von Cloudflares Releases auf GitHub herunterladen?\n\nEs landet in: %s",
    "Then download cloudflared yourself from\n%s\nand put it next to the program, as %s in:\n%s\n\nUntil then choose Wi-Fi only.":
        "Dann cloudflared selbst herunterladen von\n%s\nund neben das Programm legen, als %s in:\n%s\n\nBis dahin „Nur WLAN“ wählen.",
    "Downloading cloudflared…":
        "cloudflared wird heruntergeladen…",
    "Download it yourself instead from <a href=\"%s\">Cloudflare's releases on GitHub</a>:":
        "Stattdessen selbst herunterladen von <a href=\"%s\">Cloudflares Releases auf GitHub</a>:",
    "Take <b>%s</b>, double-click it to unpack it, and put the <b>cloudflared</b> inside into:":
        "<b>%s</b> nehmen, per Doppelklick entpacken und das enthaltene <b>cloudflared</b> legen in:",
    "Take <b>%s</b> and save it as <b>%s</b> in:":
        "<b>%s</b> nehmen und als <b>%s</b> speichern in:",
    "Then make it runnable: <code>chmod +x %s</code>":
        "Dann ausführbar machen: <code>chmod +x %s</code>",
    "Or, with Homebrew: <code>brew install cloudflared</code>":
        "Oder mit Homebrew: <code>brew install cloudflared</code>",
    "Then start again. Until then choose Wi-Fi only.":
        "Dann erneut starten. Bis dahin „Nur WLAN“ wählen.",
    "The download failed: %s":
        "Der Download ist fehlgeschlagen: %s",
    "● Open — port %d, waiting for Cloudflare…":
        "● Offen — Port %d, warte auf Cloudflare…",
    "🌐 Connecting to Cloudflare…":
        "🌐 Verbinde mit Cloudflare…",
    "🌐 Public address: %(detail)s":
        "🌐 Öffentliche Adresse: %(detail)s",
    "⚠ The tunnel ended (exit code %(detail)s) — guests on mobile data are cut off":
        "⚠ Der Tunnel ist beendet (Exit-Code %(detail)s) — Gäste mit mobilen Daten sind abgeschnitten",
    "⚠ cloudflared not found — guests reach the page on the Wi-Fi only":
        "⚠ cloudflared nicht gefunden — Gäste erreichen die Seite nur im WLAN",
    "⚠ The tunnel could not start: %(detail)s":
        "⚠ Der Tunnel konnte nicht starten: %(detail)s",
    "The phone reaches the desk:":
        "Das Handy erreicht das Pult:",
    "Wi-Fi only: the phone must be on the same Wi-Fi as this PC, or on its hotspot.\nCloudflare tunnel: a public https address leads to this PC as well —\nno account and no router setup; it changes with every start, and\nthe PIN grows to 8 digits. Needs the free cloudflared program.":
        "Nur WLAN: Das Handy muss im selben WLAN wie dieser PC sein oder in seinem Hotspot.\nCloudflare-Tunnel: eine öffentliche https-Adresse führt ebenfalls zu diesem PC —\nohne Konto und ohne Router-Einstellung; sie ändert sich bei jedem Start, und\ndie PIN wächst auf 8 Stellen. Braucht das kostenlose Programm cloudflared.",
    "The https address works on mobile data too, and on any Wi-Fi. It is new on every start — scan the fresh QR code. Whoever has the address still needs the PIN.":
        "Die https-Adresse funktioniert auch mit mobilen Daten und in jedem WLAN. Sie ist bei jedem Start neu — scanne den frischen QR-Code. Wer die Adresse hat, braucht trotzdem die PIN.",
    "On Wi-Fi the PIN travels unencrypted: anyone on the same network can read it. On a network you do not trust, use the Cloudflare tunnel.":
        "Im WLAN wird die PIN unverschlüsselt übertragen: Jeder im selben Netz kann sie mitlesen. In einem Netz, dem du nicht traust, nimm den Cloudflare-Tunnel.",
    "● Running — port %d, waiting for Cloudflare…":
        "● Läuft — Port %d, warte auf Cloudflare…",
    "Connecting… the code to scan shows up as soon as the phone can reach the desk.":
        "Verbinde… der Code zum Scannen erscheint, sobald das Handy das Pult erreichen kann.",
    "⚠ The tunnel ended (exit code %(detail)s) — the phone reaches the desk on the Wi-Fi only":
        "⚠ Der Tunnel ist beendet (Exit-Code %(detail)s) — das Handy erreicht das Pult nur noch im WLAN",
    "⚠ cloudflared not found — the phone reaches the desk on the Wi-Fi only":
        "⚠ cloudflared nicht gefunden — das Handy erreicht das Pult nur im WLAN",
    "Song request?":
        "Musikwunsch?",
    "🖥  Show the QR code on the presenter screen":
        "🖥  QR-Code auf dem Präsentationsbildschirm zeigen",
    "While guest requests are open, the presenter screen shows the code in\nits corner — guests scan it from the floor.":
        "Solange Gästewünsche offen sind, zeigt der Präsentationsbildschirm\nden Code in seiner Ecke — die Gäste scannen ihn von der Fläche aus.",
    "🎉  Put requested titles into the party list by themselves":
        "🎉  Gewünschte Titel von selbst in die Partyliste setzen",
    "A requested title takes the place of a planned title of its dance in the\nnext round that has one (a social dance: the next social round), one\nrequest per round, guests in turn. ↶ Undo takes it back.\nEach guest's phone can ask for %d titles; New code or ↺ Reset counts\nstarts again. One network address gets three phones' worth at most,\nwith the tunnel thirty.\nWishes in words, and titles the list has no place for, stay in the inbox.":
        "Ein gewünschter Titel ersetzt einen geplanten Titel seines Tanzes in der\nnächsten Runde, die diesen Tanz hat (ein Socialtanz: die nächste Socialrunde),\nein Wunsch pro Runde, die Gäste abwechselnd. ↶ Rückgängig nimmt ihn zurück.\nJeder Gast darf sich pro Handy %d Titel wünschen; „Neuer Code“ oder ↺ „Zähler zurücksetzen“\nbeginnt von vorn. Eine Netzwerkadresse bekommt höchstens so viel wie drei Handys,\nmit dem Tunnel so viel wie dreißig.\nWünsche in Worten und Titel, für die die Liste keinen Platz hat, bleiben im Posteingang.",
    "Set aside for guest requests": "Für Gästewünsche zurückgestellt",
    "🎉 Guest request into the party list: %s":
        "🎉 Gästewunsch in der Partyliste: %s",
    "⛔ %(ip)s asked for more titles than one guest may tonight":
        "⛔ %(ip)s wollte mehr Titel, als ein Gast heute Abend wünschen darf",
    "↺  Reset counts":
        "↺  Zähler zurücksetzen",
    "Every guest may ask for titles again — the code stays, so the QR code\nand its photos keep working.":
        "Jeder Gast darf wieder Titel wünschen — der Code bleibt, der QR-Code\nund Fotos davon funktionieren weiter.",
    "↺ Every guest's count starts again":
        "↺ Die Zählung aller Gäste beginnt von vorn",
    "🎉 %(detail)s — into the party list":
        "🎉 %(detail)s — in die Partyliste gesetzt",
    "🎉 %(detail)s — in the party list already":
        "🎉 %(detail)s — steht schon in der Partyliste",
    "🎉 %(detail)s — waits for a free round":
        "🎉 %(detail)s — wartet auf eine freie Runde",
    "That is all the songs one guest can request tonight":
        "Mehr Titel kann ein Gast heute Abend nicht wünschen",
    "Your requests":
        "Eigene Wünsche",
    "Your name (optional) — the DJ sees it with your requests":
        "Dein Name (freiwillig) — der DJ sieht ihn bei deinen Wünschen",
    "Coming up in about {n} songs":
        "Kommt in etwa {n} Titeln",
    "Already planned — in about {n} songs":
        "Schon geplant — in etwa {n} Titeln",
    "Waiting for a free spot":
        "Wartet auf einen freien Platz",
    "Sent to the DJ":
        "An den DJ geschickt",
    "Show more ({n} left)":
        "Mehr zeigen (noch {n})",
    "You have requested {n} titles tonight, the most one phone can. A wish written below still reaches the DJ.":
        "Du hast heute Abend schon {n} Titel gewünscht, mehr geht pro Handy nicht. Ein Wunsch, den du unten aufschreibst, kommt trotzdem beim DJ an.",
    "The phones on this network have used their titles for tonight ({n} each). A wish written below still reaches the DJ.":
        "Die Handys in diesem Netz haben ihre Titel für heute Abend aufgebraucht (je {n}). Ein Wunsch, den du unten aufschreibst, kommt trotzdem beim DJ an.",
    "Take back":
        "Zurücknehmen",
    "Taken back":
        "Zurückgenommen",
    "Too late — the DJ has placed or answered it already":
        "Zu spät — der DJ hat ihn schon eingeplant oder beantwortet",
    "↩ %(ip)s took back %(detail)s":
        "↩ %(ip)s nimmt %(detail)s zurück",
    "With the DJ":
        "Liegt beim DJ",
    "On the DJ's wishlist":
        "Steht auf der Wunschliste des DJs",
    "On the DJ's playlist":
        "Steht in der Playlist des DJs",
    "On the DJ's playlist — in about {n} songs":
        "In der Playlist des DJs — kommt in etwa {n} Titeln",
    "Not this time":
        "Diesmal nicht",
    "Playing now":
        "Läuft gerade",
    "Played":
        "Gespielt",
    "refused":
        "abgelehnt",
    "Music folder":
        "Musikordner",
    "Where is your dance music?":
        "Wo liegt deine Tanzmusik?",
    "Use this folder":
        "Diesen Ordner verwenden",
    "Choose another folder…":
        "Anderen Ordner wählen…",
    "Every start reads the MP3 files in this folder and in all\n"
    "folders below it. The first start reads each file once,\n"
    "which takes long on a whole drive or an external disk,\n"
    "so pick the folder that holds your dance music.\n\n"
    "Found: %s\n\n"
    "You can change it at any time under ⚙ Settings → 📚 Library.":
        "Jeder Start liest die MP3-Dateien in diesem Ordner und in allen\n"
        "Ordnern darunter. Der erste Start liest jede Datei einmal; auf einem\n"
        "ganzen Laufwerk oder einer externen Platte dauert das lange,\n"
        "also wähle den Ordner mit deiner Tanzmusik.\n\n"
        "Gefunden: %s\n\n"
        "Das kannst du jederzeit unter ⚙ Einstellungen → 📚 Bibliothek ändern.",
    "Name the folder for the bundle on “%s”:":
        "Name des Ordners für das Paket auf „%s“:",
    "Make a folder named after the tournament in “%s”?":
        "Einen Ordner mit dem Namen des Turniers in „%s“ anlegen?",
    "📁  Create folder":
        "📁  Ordner anlegen",
    "Straight into “%s”":
        "Direkt in „%s“",
    "📦 Venue pack: this desk for another PC…":
        "📦 Hallenpaket: dieses Pult für einen anderen PC…",
    "⭐ Include wishlists (%d)":
        "⭐ Wunschlisten mitnehmen (%d)",
    "Each ⭐ wishlist with titles in it gets its own numbered\n"
    "folder in the bundle, beside the playlists.":
        "Jede ⭐ Wunschliste mit Titeln bekommt im Paket ihren eigenen\n"
        "nummerierten Ordner, neben den Wiedergabelisten.",
    "One file with the settings, every deck and wishlist and the\n"
    "cartwall, the music they use if you want: the same as\n"
    "⚙ Settings → 📦 Venue pack → Export venue pack….":
        "Eine Datei mit den Einstellungen, allen Decks und Wunschlisten und der\n"
        "Cartwall, auf Wunsch mit der Musik dazu: dasselbe wie\n"
        "⚙ Einstellungen → 📦 Hallenpaket → Hallenpaket exportieren….",
    "📚 Listing the library folder…":
        "📚 Musikordner wird gelesen…",
    "📚 Library: %s / %s files":
        "📚 Bibliothek: %s / %s Dateien",
    "📚 The library is still loading — this works once it is done.":
        "📚 Die Bibliothek lädt noch — das geht, sobald sie fertig ist.",
    "🎯  Focus playlist 1":
        "🎯  Wiedergabeliste 1 fokussieren",
    "🎯  Focus playlist 2":
        "🎯  Wiedergabeliste 2 fokussieren",
    "🎯  Focus playlist 3":
        "🎯  Wiedergabeliste 3 fokussieren",
    "🎯  Focus playlist 4":
        "🎯  Wiedergabeliste 4 fokussieren",
    "🎯  Focus playlist 5":
        "🎯  Wiedergabeliste 5 fokussieren",
    "🎯  Focus playlist 6":
        "🎯  Wiedergabeliste 6 fokussieren",
    "🎯  Focus playlist 7":
        "🎯  Wiedergabeliste 7 fokussieren",
    "🎯  Focus playlist 8":
        "🎯  Wiedergabeliste 8 fokussieren",
    "🎯  Focus wishlist 1":
        "🎯  Wunschliste 1 fokussieren",
    "🎯  Focus wishlist 2":
        "🎯  Wunschliste 2 fokussieren",
    "🎯  Focus wishlist 3":
        "🎯  Wunschliste 3 fokussieren",
    "🎯  Focus wishlist 4":
        "🎯  Wunschliste 4 fokussieren",
    "📚  Focus the library":
        "📚  Bibliothek fokussieren",
    "🔄  Browse the list (endless knob)":
        "🔄  Durch die Liste blättern (Endlosregler)",
    "🔄  Browse the cartwall pads (endless knob)":
        "🔄  Durch die Cartwall-Pads blättern (Endlosregler)",
    "◀  Previous cartwall pad":
        "◀  Vorheriges Cartwall-Pad",
    "▶  Next cartwall pad":
        "▶  Nächstes Cartwall-Pad",
    "▶  Play the cartwall pad under the cursor":
        "▶  Cartwall-Pad unter dem Cursor abspielen",
    "Ctrl + Alt + PgUp":
        "Strg + Alt + Bild ↑",
    "Ctrl + Alt + PgDown":
        "Strg + Alt + Bild ↓",
    "Ctrl + Alt + Return":
        "Strg + Alt + Eingabe",
    "⬆  Browse up":
        "⬆  Nach oben blättern",
    "⬇  Browse down":
        "⬇  Nach unten blättern",
    "▶  Play the selected title":
        "▶  Gewählten Titel abspielen",
    "➕  Selected title to the playlist":
        "➕  Gewählten Titel in die Wiedergabeliste",
    "⭐  Selected title to the wishlist":
        "⭐  Gewählten Titel in die Wunschliste",
    "➕  This playlist takes a title only dragged onto a slot.":
        "➕  Diese Wiedergabeliste nimmt einen Titel nur auf einen Platz gezogen.",
    "Warm-up list: swap the two selected titles of one dance":
        "Eintanzen: die zwei gewählten Titel eines Tanzes tauschen",
    "Enter":
        "Eingabe",
    "Play / stop the selected song — in Playing mode also in the list playing, where Space pauses the player":
        "Gewählten Titel abspielen / stoppen — im Abspielmodus auch in der laufenden Liste, wo die Leertaste den Player pausiert",
    "⏸ Library scan paused: %s / %s files":
        "⏸ Bibliotheks-Scan pausiert: %s / %s Dateien",
    "⏹ Stopping the library scan…":
        "⏹ Bibliotheks-Scan wird beendet…",
    "Pause the library scan":
        "Bibliotheks-Scan pausieren",
    "Go on with the library scan":
        "Bibliotheks-Scan fortsetzen",
    "Stop the library scan and use the titles read so far; the next start scans the rest":
        "Bibliotheks-Scan beenden und die bisher gelesenen Titel verwenden; der nächste Start liest den Rest",
    "⭐ Favorites":
        "⭐ Favoriten",
    "🌐 Whole library":
        "🌐 Ganze Bibliothek",
    "⏳ Whole library…":
        "⏳ Ganze Bibliothek…",
    "The whole library is still loading in the background.\nIt is listed here when it is there; keep working meanwhile.":
        "Die ganze Bibliothek lädt noch im Hintergrund.\nSie erscheint hier, sobald sie da ist; bis dahin einfach weiterarbeiten.",
    "🌐 The whole library is still loading — it is listed when it is there.":
        "🌐 Die ganze Bibliothek lädt noch — sie erscheint, sobald sie da ist.",
    "🌐 Loading the whole library…":
        "🌐 Die ganze Bibliothek wird geladen…",
    "🌐 Listing the whole library: %s / %s titles":
        "🌐 Die ganze Bibliothek wird aufgelistet: %s / %s Titel",
    "📚 Listing the library: %s / %s titles":
        "📚 Die Bibliothek wird aufgelistet: %s / %s Titel",
    "Listing the whole music repository.\nClick to go back to the favorites library.":
        "Zeigt den gesamten Musikbestand.\nKlicken, um zur Favoriten-Bibliothek zurückzukehren.",
    "Listing the favorites library.\nClick to list the whole music repository instead.":
        "Zeigt die Favoriten-Bibliothek.\nKlicken, um stattdessen den gesamten Musikbestand zu zeigen.",
    '🔄  Scan repository for new titles':
        '🔄  Musikbestand nach neuen Titeln durchsuchen',
    'Walk the whole music repository folder and read the tags of new and\nchanged files, so 🌐 Whole library in the library pane and the global\nsearch know every title. No audio analysis; the scan runs in the\nbackground, its progress in the status bar.':
        'Den ganzen Musikbestand-Ordner durchgehen und die Tags neuer und\ngeänderter Dateien lesen, damit 🌐 Ganze Bibliothek im Bibliotheksbereich\nund die globale Suche jeden Titel kennen. Keine Audio-Analyse; der Scan\nläuft im Hintergrund, sein Fortschritt in der Statusleiste.',
    'Scan the whole music repository again for new and changed titles.\nReads the tags only, no audio analysis; the progress shows in the\nstatus bar.':
        'Den ganzen Musikbestand erneut nach neuen und geänderten Titeln durchsuchen.\nLiest nur die Tags, keine Audio-Analyse; der Fortschritt steht in der\nStatusleiste.',
    '🌐 Repository: %s / %s files':
        '🌐 Musikbestand: %s / %s Dateien',
    'Go on with the repository scan':
        'Scan des Musikbestands fortsetzen',
    'Pause the repository scan':
        'Scan des Musikbestands anhalten',
    'Stop the repository scan and use the titles read so far; the next scan reads the rest':
        'Scan des Musikbestands beenden und die bisher gelesenen Titel verwenden; der nächste Scan liest den Rest',
    '⏹ Stopping the repository scan…':
        '⏹ Scan des Musikbestands wird beendet…',
    '⏸ Repository scan paused: %s / %s files':
        '⏸ Scan des Musikbestands angehalten: %s / %s Dateien',
    '🌐 Listing the repository folder…':
        '🌐 Ordner des Musikbestands wird aufgelistet…',
    '🌐 The repository is being scanned already.':
        '🌐 Der Musikbestand wird bereits durchsucht.',
    'Scan repository':
        'Musikbestand durchsuchen',
    'Another task (a library scan or an analysis) is writing to the database. Let it finish, then try again.':
        'Eine andere Aufgabe (ein Bibliotheks-Scan oder eine Analyse) schreibt gerade in die Datenbank. Lass sie fertig werden und versuch es dann noch einmal.',
    "The Paso Doble pick for %s in ⚙ Settings → 🎛 Playsets\n(played in full reads as the 3rd highlight). A change here\nholds for this list only.":
        "Der Paso-Doble-Wert für %s in ⚙ Einstellungen → 🎛 Spiel-Sets\n(ganz gespielt zählt als 3. Highlight). Eine Änderung hier\ngilt nur für diese Liste.",
    "🐂 Paso Doble → each round's own pick":
        "🐂 Paso Doble → wieder der Wert jeder Runde",
    "Advanced: duck, fades and celebration":
        "Erweitert: Absenken, Ausblenden und Feier",
    "🔉  Duck and mute":
        "🔉  Absenken und Stummschalten",
    "🌅  Fading titles in and out":
        "🌅  Titel ein- und ausblenden",
    "How far the duck goes and how fast, the fade times of every\nkind of fade and how a final's music plays on.\nThe defaults suit most evenings.":
        "Wie weit und wie schnell abgesenkt wird, die Zeiten jeder Art\nvon Ein- und Ausblenden und wie die Musik eines Finales weiterläuft.\nDie Vorgaben passen für die meisten Abende.",
    "\n🔁 Loop is off in the queue: it plays once":
        "\n🔁 Schleife ist in der Warteschlange aus: Es spielt einmal",
    "➕  − / + buttons beside the volume and tempo sliders":
        "➕  − / + neben den Reglern für Lautstärke und Tempo",
    "Step the music or the cartwall volume by 2 % a click, the tempo by 0.1 %;\nheld, they glide. Double-click the % readout to type a level instead.":
        "Ändert die Lautstärke der Musik oder der Cartwall um 2 % pro Klick, das Tempo um 0,1 %;\ngehalten gleiten sie. Doppelklicke auf die %-Anzeige, um einen Wert einzutippen.",
    "Mute the cartwall, again to bring it back":
        "Cartwall stummschalten, nochmal klicken holt sie zurück",
    "🔌 %d titles are no longer on %s: found on %s, they play from there.":
        "🔌 %d Titel sind nicht mehr auf %s: auf %s gefunden, sie spielen von dort.",
    "Every text in the app, menus and tables included.\nAbove 115 % the buttons grow with it.\nRead when the app starts, like the theme.":
        "Alle Texte der App, auch Menüs und Tabellen.\nÜber 115 % wachsen die Tasten mit.\nWird beim Start gelesen, wie das Design.",
    "< filename >":
        "< Dateiname >",
    "How many titles, the one playing now included —\nthe count beside it runs down as they end.":
        "Wie viele Titel, der laufende mitgezählt —\ndie Zahl daneben zählt mit jedem Ende herunter.",
    "Titles still to end, the one playing now included.":
        "Titel, die noch enden, der laufende mitgezählt.",
    "%d left":
        "noch %d",
    "🎚  Start the main player's title while the background is still fading out":
        "🎚  Hauptplayer-Titel schon starten, während der Hintergrund ausblendet",
    "%s — its own length, then plays on":
        "%s — eigene Länge, spielt dann weiter",
    "Plays on after its length":
        "Spielt nach der Länge weiter",
    "These settings are not the ones of the list playing now":
        "Diese Einstellungen gelten nicht für die Liste, die gerade läuft",
    "These settings are for the picked title, not the one playing now":
        "Diese Einstellungen gelten für den gewählten Titel, nicht für den, der gerade läuft",
    "Hold:":
        "Halten:",
    "How long it stays at its dip before it comes back up.\n0 = it comes up at once.":
        "Wie lange er auf der Absenkung bleibt, bevor er wieder hochkommt.\n0 = er kommt sofort wieder hoch.",
    "Dip to:":
        "Absenken auf:",
    "How low the play-length fade takes it before it comes\nback up, in % of the music's level. 0 = all the way down.\nAt most the level it comes back at.":
        "Wie weit die Ausblendung am Ende der Spieldauer ihn absenkt, bevor er\nwieder hochkommt, in % der Musiklautstärke. 0 = ganz herunter.\nHöchstens die Lautstärke, mit der er wiederkommt.",
    "Already in this list":
        "Bereits in dieser Liste",
    "Same recording found":
        "Gleiche Aufnahme gefunden",
    "These titles you just added are the same recording as titles already in the list. What should happen to each?":
        "Diese eben hinzugefügten Titel sind dieselbe Aufnahme wie Titel, die schon in der Liste stehen. Was soll mit jedem geschehen?",
    "Tab moves through the titles · K = keep both · N = remove the new one · L = remove the one in the list":
        "Tab wechselt zwischen den Titeln · K = beide behalten · N = den neuen entfernen · L = den in der Liste entfernen",
    "Remove the new one":
        "Den neuen entfernen",
    "Remove the one in the list":
        "Den in der Liste entfernen",
    "🗑  Removed %d title of the same recording":
        "🗑  %d Titel derselben Aufnahme entfernt",
    "🗑  Removed %d titles of the same recording":
        "🗑  %d Titel derselben Aufnahme entfernt",
    "“%s” is already in this list.":
        "„%s“ ist bereits in dieser Liste.",
    "Replace: it moves here and “%s” leaves the list.":
        "Ersetzen: Der Titel kommt hierher und „%s“ fällt aus der Liste.",
    "Replace: it moves here from its old place.":
        "Ersetzen: Der Titel kommt von seinem alten Platz hierher.",
    "Swap: it changes places with “%s”.":
        "Tauschen: Er wechselt den Platz mit „%s“.",
    "Move it to this slot?":
        "In diesen Platz verschieben?",
    "Add here too":
        "Hier zusätzlich einfügen",
    "Add here too: it plays here and stays at its old place as well.":
        "Zusätzlich: Er läuft hier und bleibt auch an seinem alten Platz.",
    "🗑  Remove this title and its slot":
        "🗑  Diesen Titel samt Platz entfernen",
    "🗑  Remove %d selected titles and their slots":
        "🗑  %d ausgewählte Titel samt Plätzen entfernen",
    "Remove this song and its slot?":
        "Diesen Titel samt Platz entfernen?",
    "Remove %d songs and their slots?":
        "%d Titel samt Plätzen entfernen?",
    "⬇  Move to the end of the list": "⬇  Ans Ende der Liste verschieben",
    "⬇  Move %d selected titles to the end":
        "⬇  %d gewählte Titel ans Ende verschieben",
    "⤴  Move up: play next": "⤴  Nach oben: als Nächstes spielen",
    "⤴  Move %d selected titles up: play next":
        "⤴  %d gewählte Titel nach oben: als Nächstes spielen",
    "⤵  Move down: play next": "⤵  Nach unten: als Nächstes spielen",
    "⤵  Move %d selected titles down: play next":
        "⤵  %d gewählte Titel nach unten: als Nächstes spielen",
    "At 100 %%: each click takes back %g dB of the cut 🔊 Equalize volume put on this title, up to its full level":
        "Bei 100 %%: jeder Klick nimmt %g dB der Absenkung durch 🔊 Pegel angleichen bei diesem Titel zurück, bis zu seinem vollen Pegel",
    "Right after the playing title; with nothing playing, after the last one played":
        "Direkt nach dem laufenden Titel; läuft keiner, nach dem zuletzt gespielten",
    "Reset the played titles (grey)":
        "Gespielte Titel zurücksetzen (grau)",
    "Drag to change the width. Double-click for the automatic width.":
        "Ziehen ändert die Breite. Doppelklick stellt die automatische Breite wieder her.",
    "↔  Expand this wishlist\tCtrl+Shift+E":
        "↔  Diese Wunschliste vergrößern\tStrg+Umschalt+E",
    "↔  Show all wishlists again\tCtrl+Shift+E":
        "↔  Wieder alle Wunschlisten zeigen\tStrg+Umschalt+E",
    "Ctrl + Shift + E":
        "Strg + Umschalt + E",
    "Ctrl + Shift + N":
        "Strg + Umschalt + N",
    "Your notes: opens the sheet with the keyboard in it; from inside the sheet, closes it":
        "Deine Notizen: öffnet das Blatt, die Tastatur schreibt hinein; im Blatt selbst schließt es",
    "The focused wishlist gets the whole area, the others fold to tabs; again: all open":
        "Die aktive Wunschliste bekommt den ganzen Bereich, die anderen klappen zu Reitern ein; noch einmal: alle offen",
    "Find a title or a genre in the focused list. Enter steps to the next match, Shift + Enter back; Esc closes the bar":
        "Einen Titel oder ein Genre in der aktiven Liste suchen. Enter springt zum nächsten Treffer, Umschalt + Enter zurück; Esc schließt die Leiste",
    "Find title (Ctrl+F)":
        "Titel suchen (Strg+F)",
    "Genre / dance":
        "Genre / Tanz",
    "Previous match (Shift+Enter)":
        "Voriger Treffer (Umschalt+Enter)",
    "Next match (Enter)":
        "Nächster Treffer (Enter)",
    "📅 Tournament day (%d playlist)":
        "📅 Turniertag (%d Wiedergabeliste)",
    "📅 Tournament day (%d playlists)":
        "📅 Turniertag (%d Wiedergabelisten)",
    "🎉 Practice / party list (%d title)":
        "🎉 Eintanzen- / Partyliste (%d Titel)",
    "🎉 Practice / party list (%d titles)":
        "🎉 Eintanzen- / Partyliste (%d Titel)",
    "🤖 AI":
        "🤖 KI",
    "Every AI button asks two ways: a CLI on this PC (claude, codex, opencode or a command of your own) and an OpenRouter connection, any model in its list on your own key. The other one steps in when the first fails.":
        "Jeder KI-Knopf fragt auf zwei Wegen: über eine CLI auf diesem PC (claude, codex, opencode oder ein eigener Befehl) und über eine OpenRouter-Verbindung, jedes Modell aus deren Liste mit deinem eigenen Schlüssel. Scheitert der erste Weg, springt der andere ein.",
    "🖥  Which AI answers":
        "🖥  Welche KI antwortet",
    "Order:":
        "Reihenfolge:",
    "CLI first, OpenRouter as fallback":
        "Erst die CLI, OpenRouter als Reserve",
    "OpenRouter first, CLI as fallback":
        "Erst OpenRouter, die CLI als Reserve",
    "Not found on this PC.":
        "Auf diesem PC nicht gefunden.",
    "Not a model name this CLI accepts, the old one stays:":
        "Diesen Modellnamen nimmt die CLI nicht an, der bisherige bleibt:",
    "API key:":
        "API-Schlüssel:",
    "From openrouter.ai/keys. Kept on this PC only, never in a venue pack.":
        "Von openrouter.ai/keys. Bleibt nur auf diesem PC, nie in einem Venue-Paket.",
    "The exact model ID. Load models fills this list from the host;\ntype any part of a name to find it.":
        "Die genaue Modell-ID. Modelle laden füllt diese Liste vom Anbieter;\ntippe einen Teil des Namens, um es zu finden.",
    "Check transcribed lyrics for kids with Jev (OpenRouter keys only)":
        "Erkannte Liedtexte mit Jev auf Kindertauglichkeit prüfen (nur OpenRouter-Schlüssel)",
    "The lyrics analysis sends each transcript's text and title to\nOpenRouter, where TypeSafe's Jev model judges whether it suits\nchildren. Only those leave this PC, never a folder path.":
        "Die Liedtext-Analyse schickt den erkannten Text und den Namen jedes Titels\nan OpenRouter, wo das Modell Jev von TypeSafe beurteilt, ob er für Kinder\ngeeignet ist. Nur diese verlassen den PC, nie ein Ordnerpfad.",
    "OpenRouter key for Jev:":
        "OpenRouter-Schlüssel für Jev:",
    "Jev runs on OpenRouter only. Put an OpenRouter key here when the\nAPI key above belongs to another host. Empty: the key above is used\nif it is OpenRouter's. Kept on this PC only.":
        "Jev läuft nur über OpenRouter. Tragen Sie hier einen OpenRouter-Schlüssel ein,\nwenn der API-Schlüssel oben zu einem anderen Anbieter gehört. Leer: Der Schlüssel\noben wird genutzt, wenn er von OpenRouter ist. Bleibt nur auf diesem PC.",
    "maybe not for kids (a mild or sexual word)":
        "vielleicht nicht für Kinder (ein mildes Schimpfwort oder ein sexuelles Wort)",
    "AI: not for kids (%s)":
        "KI: nicht für Kinder (%s)",
    "swearing":
        "Schimpfwörter",
    "sexual":
        "sexuell",
    "drugs":
        "Drogen",
    "violence":
        "Gewalt",
    "Could not fetch the model list: %s":
        "Modellliste konnte nicht geladen werden: %s",
    "AI settings":
        "KI-Einstellungen",
    "The AI settings could not be saved completely: the file could not be written, or the old API key is still in the credential store. Check the session log.":
        "Die KI-Einstellungen konnten nicht vollständig gespeichert werden: Die Datei ließ sich nicht schreiben, oder der alte API-Schlüssel liegt noch im Anmeldeinformationsspeicher. Siehe das Sitzungsprotokoll.",
    "Session not saved":
        "Sitzung nicht gespeichert",
    "The session could not be saved: the autosave file could not be written. Quit anyway and lose the latest changes?":
        "Die Sitzung konnte nicht gespeichert werden: Die Autosave-Datei ließ sich nicht schreiben. Trotzdem beenden und die letzten Änderungen verlieren?",
    "Asks %s on %s first, the %s CLI after that. ⚙ Settings → 🤖 AI changes it.":
        "Fragt zuerst %s auf %s, danach die %s-CLI. Änderbar unter ⚙ Einstellungen → 🤖 KI.",
    "Runs through the %s CLI set in ⚙ Settings → 🤖 AI, OpenRouter after that. The model and login here only apply to claude.":
        "Läuft über die %s-CLI aus ⚙ Einstellungen → 🤖 KI, danach über OpenRouter. Modell und Anmeldung hier gelten nur für claude.",
    "🎉  Party list":
        "🎉  Partyliste",
    "🤸  Warm-up list":
        "🤸  Eintanzliste",
    "Each kind asks the model for something else: a party list for a\nfull floor, a warm-up list for couples before their competition.":
        "Jede Art bittet das Modell um etwas anderes: eine Partyliste für eine\nvolle Fläche, eine Eintanzliste für Paare vor ihrem Turnier.",
    '🤖  OpenRouter connection':
        '🤖  OpenRouter-Verbindung',
    '📁 Folders':
        '📁 Ordner',
    "Search the transcribed lyrics too: the search box then also finds\n"
    "the titles that sing the typed words, in that order. Only tracks\n"
    "whose lyrics were analysed (⚙ Settings → Analysis) can match.":
        "Auch in den erkannten Liedtexten suchen: Das Suchfeld findet dann\n"
        "auch die Titel, die die eingegebenen Wörter in dieser Reihenfolge\n"
        "singen. Nur Titel mit analysiertem Liedtext (⚙ Einstellungen →\n"
        "Analyse) können passen.",
    '📁 All folders':
        '📁 Alle Ordner',
    'Show the folders beside the list: choosing one lists only the titles\ndirectly in it. Here 🆕 Unplanned hides the planned file itself, and\nthe same music in another folder stays, marked with ♊.':
        'Zeigt die Ordner neben der Liste: Ein gewählter Ordner listet nur die\nTitel direkt darin. Hier blendet 🆕 Ungeplant die geplante Datei selbst\naus, dieselbe Musik in einem anderen Ordner bleibt und bekommt ♊.',
    '♊ The same music is planned from another folder':
        '♊ Dieselbe Musik ist aus einem anderen Ordner verplant',
    '🎼 Same recording': '🎼 Gleiche Aufnahme',
    'Also find the same recording under different file names?\n\nThat reads the sound of %s track(s), about 0.2 s each. You can cancel anytime; results so far are kept.':
        'Auch dieselbe Aufnahme unter anderen Dateinamen finden?\n\nDafür wird der Klang von %s Titel(n) gelesen, etwa 0,2 s pro Titel. Du kannst jederzeit abbrechen; bisherige Ergebnisse bleiben erhalten.',
    'Not a round pattern — fix it (e.g. 6-3-2-1).':
        'Kein Rundenmuster — bitte korrigieren (z. B. 6-3-2-1).',
    'The heats of a dance in a round sound alike: the first track is the\nanchor, the others are its nearest by timbre. The final and semifinal\nprefer the titles you played there before.':
        'Die Läufe eines Tanzes in einer Runde klingen ähnlich: der erste Titel ist der\nAnker, die anderen sind seine nächsten Nachbarn im Klang. Finale und Semifinale\nbevorzugen die Titel, die du dort schon gespielt hast.',
    'Fresh titles in the early rounds:':
        'Frische Titel in den frühen Runden:',
    'Share of the heats in the rounds before the semifinal that go to fresh titles. The semifinal and the final keep to the titles you know.':
        'Anteil der Läufe in den Runden vor dem Semifinale, die an frische Titel gehen. Semifinale und Finale bleiben bei den Titeln, die du kennst.',
    'New (at most 2 years in the library)':
        'Neu (höchstens 2 Jahre in der Bibliothek)',
    'Rarely played (any age)':
        'Selten gespielt (jedes Alter)',
    'Which titles count as fresh: new ones, or any title that was hardly ever played.':
        'Welche Titel als frisch gelten: neue oder jeder Titel, der kaum je gespielt wurde.',
    'Reading Chromaprints…':
        'Chromaprints werden gelesen…',
    'Skip greyed titles':
        'Ausgegraute Titel überspringen',
    'Leave out the titles another deck already holds — planned or\n'
    'played (played ones stay in their deck, greyed). The deck this\n'
    'run fills does not count: its content is being replaced.':
        'Titel auslassen, die ein anderes Deck schon enthält – geplant oder\n'
        'gespielt (gespielte bleiben ausgegraut in ihrem Deck). Das Deck,\n'
        'das dieser Lauf füllt, zählt nicht: sein Inhalt wird ersetzt.',
    '📁  Chosen library folders':
        '📁  Gewählte Bibliotheksordner',
    'Choose…':
        'Wählen…',
    '%d folders chosen':
        '%d Ordner gewählt',
    'No folder chosen':
        'Kein Ordner gewählt',
    'Draw from these folders':
        'Aus diesen Ordnern ziehen',
    'Each folder counts for the titles directly in it,\nnot for the folders below it.':
        'Jeder Ordner zählt für die Titel direkt darin,\nnicht für die Ordner darunter.',
    '(main folder)':
        '(Hauptordner)',
    '📁 %s — %d titles':
        '📁 %s – %d Titel',
    'Manual — every row can be dragged anywhere, like a playlist.\nClick to get the automatic party list back.':
        'Manuell – jede Zeile lässt sich frei verschieben, wie in einer Playlist.\nKlicken, um die automatische Partyliste zurückzubekommen.',
    'Manual — keep the list as it is and edit it by hand:\nevery row can be dragged anywhere, like a playlist.\nClick again to get the automatic list back.':
        'Manuell – die Liste so lassen und von Hand bearbeiten:\njede Zeile lässt sich frei verschieben, wie in einer Playlist.\nNochmal klicken, um die automatische Liste zurückzubekommen.',
    '✋ Automatic — the party list is grouped by its rules again':
        '✋ Automatisch – die Partyliste ist wieder nach ihren Regeln gruppiert',
    '✋ Manual — every row can be dragged anywhere':
        '✋ Manuell – jede Zeile lässt sich frei verschieben',
    '📁 the chosen folders':
        '📁 die gewählten Ordner',
    'One button for all sets, named for the one that is on':
        'Ein Knopf für alle Sets, benannt nach dem aktiven',
    'The play set the panel stands on — 🏆 tournament (gold),\n🎉 party (purple) or 🏃 training (green). A click goes on to the\nnext one in that order, from training back to tournament; with\nnone on, to the tournament set. What each sets is yours to\nchange: ⚙ Settings → 🎛 Playsets.':
        'Das Play-Set, auf dem das Panel steht – 🏆 Turnier (Gold),\n🎉 Party (Lila) oder 🏃 Training (Grün). Ein Klick wechselt zum\nnächsten in dieser Reihenfolge, vom Training zurück zum Turnier;\nist keines an, zum Turnier-Set. Was jedes setzt, ändern Sie unter\n⚙ Einstellungen → 🎛 Play-Sets.',
    '🏆 / 🎉 / 🏃  Play set':
        '🏆 / 🎉 / 🏃  Play-Set',
    'pause → %s s':
        'Pause → %s s',
    '🏃  Training set':
        '🏃  Trainings-Set',
    'Play a training: every title to its end, one after the other,\nwith a pause of 25 s in between to talk and take position, and\nthe Paso Doble starting 2 s after it is called. What exactly it\nsets is yours to change: ⚙ Settings → 🎛 Playsets.\n\nClicked while lit, it switches itself off: the list goes back to\nthe values it had before the set was pressed.':
        'Ein Training spielen: jeder Titel bis zum Ende, einer nach dem anderen,\nmit 25 s Pause dazwischen zum Reden und Aufstellen, und der Paso Doble\nstartet 2 s nach dem Aufruf. Was genau es setzt, ändern Sie unter\n⚙ Einstellungen → 🎛 Play-Sets.\n\nBei Klick im leuchtenden Zustand schaltet es sich aus: die Liste geht\nzurück auf die Werte von vor dem Druck.',
    '🏃  Training set — %s':
        '🏃  Trainings-Set – %s',
    '🏃  Training set stays on — no earlier values to go back to':
        '🏃  Trainings-Set bleibt an – keine früheren Werte zum Zurückgehen',
    '🏃  Training set off — earlier values back':
        '🏃  Trainings-Set aus – frühere Werte zurück',
    '🏃  Training set applied':
        '🏃  Trainings-Set angewendet',
    "A party's way of playing with a pause between the titles to talk and take position, and a short wait before a Paso Doble.":
        'Spielweise einer Party mit Pause zwischen den Titeln zum Reden und Aufstellen und einer kurzen Wartezeit vor dem Paso Doble.',
    "Every title of this list plays on after the play length: the\nmusic comes back up while the couples celebrate.\nWorks only with a play length set, not with 'full',\nand only in ✋ Manual, not with ⏭ auto-advance.":
        "Jeder Titel dieser Liste läuft nach der Spielzeit weiter: die\nMusik kommt wieder hoch, während die Paare feiern.\nFunktioniert nur mit eingestellter Spielzeit, nicht mit 'komplett',\nund nur in ✋ Manuell, nicht mit ⏭ Automatisch weiter.",
    '↺ Reset to defaults':
        '↺ Auf Standard zurücksetzen',
    'Puts everything on this tab back on the values the program\nships with. Nothing is saved until you press OK.':
        'Setzt alles auf diesem Reiter auf die Werte zurück,\nmit denen das Programm ausgeliefert wird. Gespeichert wird erst mit OK.',
    'Reset to defaults':
        'Auf Standard zurücksetzen',
    'Put every value on the 🎛 Playsets tab back on the default? Nothing is saved until you press OK.':
        'Alle Werte auf dem Reiter 🎛 Play-Sets auf den Standard zurücksetzen? Gespeichert wird erst mit OK.',
    "<b style='color:#d32f2f; font-size:16px'>⚠ LOUD MUSIC ON A HEADSET</b><br><br>The music is set to <b>%d %%</b> on <b>%s</b> (system volume %d %%). That can damage your hearing. Playback waits for your choice.":
        "<b style='color:#d32f2f; font-size:16px'>⚠ LAUTE MUSIK AUF EINEM KOPFHÖRER</b><br><br>Die Musik steht auf <b>%d %%</b> an <b>%s</b> (Systemlautstärke %d %%). Das kann dein Gehör schädigen. Die Wiedergabe wartet auf deine Wahl.",
    "You are asked again only if it gets louder than what you choose now.":
        "Du wirst nur erneut gefragt, wenn es lauter wird als das, was du jetzt wählst.",
    "Reduce to %d %%": "Auf %d %% senken",
    "Keep %d %%": "%d %% beibehalten",
    "⚠ Loud music on a headset (%d %%): can damage your hearing":
        "⚠ Laute Musik auf einem Kopfhörer (%d %%): kann das Gehör schädigen",
    "Clear":
        "Leeren",
    "Which lists should be emptied? This can't be undone.":
        "Welche Listen sollen geleert werden? Das lässt sich nicht rückgängig machen.",
    "🎚  Playlists (%d)":
        "🎚  Wiedergabelisten (%d)",
    "⭐  Wishlists (%d)":
        "⭐  Wunschlisten (%d)",
    "📅  Tournament day (%d)":
        "📅  Turniertag (%d)",
    "🤸  Party / competition list (%d titles)":
        "🤸  Party-/Turnierliste (%d Titel)",
    "Put every value on the 🎛 Cartwall tab back on the default? Nothing is saved until you press OK.":
        "Alle Werte im Tab 🎛 Cartwall auf den Standard zurücksetzen? Gespeichert wird erst mit OK.",
    "Put the fade times, the duck, the pre-roll, the celebration and the player position back on the default? Nothing is saved until you press OK.":
        "Überblendzeiten, Ducking, Vorlauf, Feier und Player-Position auf den Standard zurücksetzen? Gespeichert wird erst mit OK.",
    "Every title of that source is already in a deck.":
        "Jeder Titel dieser Quelle liegt schon in einem Deck.",
    "The chosen folders hold no titles.":
        "Die gewählten Ordner enthalten keine Titel.",
    "Choose at least one library folder first.":
        "Wähle zuerst mindestens einen Bibliotheksordner.",
    "Level, dip and times: ▶ Player → ▸ Advanced.":
        "Lautstärke, Absenkung und Zeiten: ▶ Player → ▸ Erweitert.",
    "🥇  Celebration — the music plays on":
        "🥇  Feier — die Musik läuft weiter",
    "🥇  Celebration: music plays on":
        "🥇  Feier: Musik spielt weiter",
    "After the play length has faded a title out, it can come back up\nas background while the couples celebrate. Which titles do:\nthe 🥇 switch on the ▶ panel, and for the 🏆 tournament set's\nfinals ⚙ Settings → 🎛 Playsets.":
        "Nachdem die Spieldauer einen Titel ausgeblendet hat, kann er als\nHintergrund wieder hochkommen, während die Paare feiern. Welche Titel:\nder 🥇 Schalter im ▶ Bereich, und beim 🏆 Turnier-Set für\ndie Finals ⚙ Einstellungen → 🎛 Spiel-Sets.",
    "Puts everything on this tab back on the values the program\nships with. Pads keep their own settings. Nothing is saved\nuntil you press OK.":
        "Setzt alles auf diesem Reiter auf die Werte zurück, mit denen das\nProgramm ausgeliefert wird. Pads behalten ihre eigenen Einstellungen.\nGespeichert wird erst mit OK.",
    "Puts the fade times, the duck, the pre-roll, the celebration and the player position back on the values the program ships with. Nothing is saved until you press OK.":
        "Setzt Überblendzeiten, Ducking, Vorlauf, Feier und Player-Position auf die Werte zurück, mit denen das Programm ausgeliefert wird. Gespeichert wird erst mit OK.",
    "Draw only from the titles in the library folders you tick. A folder counts for the titles directly in it, not below it.":
        "Nur aus den Titeln der angehakten Bibliotheksordner ziehen. Ein Ordner zählt für die Titel direkt darin, nicht darunter.",
    "Leave out the titles another deck already holds — planned or played (played ones stay in their deck, greyed).":
        "Titel auslassen, die ein anderes Deck schon enthält – geplant oder gespielt (gespielte bleiben ausgegraut in ihrem Deck).",
    "Ask which lists to empty: every playlist, wishlist and the party /\ncompetition list that has titles, all ticked; untick what to keep.\nTip: Del on a deck's title clears just that one playlist;\nDel on a wishlist's title clears that wishlist.":
        "Fragt, welche Listen geleert werden sollen: jede Wiedergabeliste, Wunschliste und die\nParty-/Turnierliste mit Titeln, alle angehakt; was bleiben soll, einfach abwählen.\nTipp: Entf auf dem Titel eines Decks leert nur diese eine Wiedergabeliste,\nEntf auf dem Titel einer Wunschliste leert diese Wunschliste.",
    "Nothing to clear — all lists are empty.":
        "Nichts zu leeren — alle Listen sind leer.",
    "🧹 Cleared the chosen lists.":
        "🧹 Die gewählten Listen geleert.",
    "%s already exists.\n\nReplace it?":
        "%s existiert bereits.\n\nErsetzen?",
    "The settings could not be saved.\n\nThey apply until the app is closed. Is the settings folder writable and the disk not full?":
        "Die Einstellungen konnten nicht gespeichert werden.\n\nSie gelten, bis die App geschlossen wird. Ist der Einstellungsordner beschreibbar und die Platte nicht voll?",
    "“%s” already exists and holds files.\nReplace writes the playlists over the files of the same name; other files in it stay.\nKeep both saves into a new folder.":
        "„%s“ existiert bereits und enthält Dateien.\nErsetzen schreibt die Playlists über die Dateien gleichen Namens; andere Dateien darin bleiben.\nBeide behalten speichert in einen neuen Ordner.",
    "Already running": "Läuft bereits",
    "DanceSport Planner & Player is already running.\nSwitch to its window; a second copy would overwrite its playlist.":
        "DanceSport Planner & Player läuft bereits.\nWechsle zu diesem Fenster; eine zweite Kopie würde dessen Playlist überschreiben.",
    "Check failed — %s":
        "Prüfung fehlgeschlagen — %s",
    "Relaxed (toggle):\nwhile on, a title recorded faster than the top tempo set for its\ndance (⚙ Settings → 🎛 Playsets) is slowed down to it — a Jive at\nT43 plays at T41. Slower titles are left alone.":
        "Gemütlich (Umschalter):\nsolange es an ist, wird ein Titel, der schneller aufgenommen ist als\ndas für seinen Tanz eingestellte Höchsttempo (⚙ Einstellungen → 🎛 Spiel-Sets),\ndarauf heruntergebremst — ein Jive mit T43 spielt mit T41.\nLangsamere Titel bleiben unberührt.",
    "🛋  Relaxed: hold each dance to its top tempo":
        "🛋  Gemütlich: jeden Tanz auf sein Höchsttempo begrenzen",
    "Takes the TSO button's place on the party list: a title\nrecorded faster than the top tempo set below for its\ndance is slowed down to it. Slower titles are left alone.":
        "Ersetzt in der Party-Liste den TSO-Knopf: ein Titel, der schneller\naufgenommen ist als das unten für seinen Tanz eingestellte\nHöchsttempo, wird darauf heruntergebremst. Langsamere Titel\nbleiben unberührt.",
    "<b>🛋 Relaxed top tempo</b> — what the 🛋 button holds a dance to at a party: a title recorded faster is slowed down to it (Jive T41 instead of T43), a slower one is left alone. <i>No limit</i> leaves the dance as it was recorded.":
        "<b>🛋 Gemütlich-Höchsttempo</b> — worauf der 🛋-Knopf einen Tanz auf einer Party begrenzt: ein schneller aufgenommener Titel wird darauf heruntergebremst (Jive T41 statt T43), ein langsamerer bleibt unberührt. <i>Keine Grenze</i> lässt den Tanz so, wie er aufgenommen ist.",
    "No limit":
        "Keine Grenze",
    "🔄  Refresh from disk":
        "🔄  Vom Datenträger neu einlesen",
    "What should this pack replace on this PC?":
        "Was soll dieses Paket auf diesem PC ersetzen?",
    "⚙ Settings":
        "⚙ Einstellungen",
    "🎼 Decks and playlists":
        "🎼 Decks und Playlists",
    "🎛 Cartwall — pads and keys":
        "🎛 Cartwall — Pads und Tasten",
    "📝 Notes":
        "📝 Notizen",
    "Zip archive (*.zip)":
        "Zip-Archiv (*.zip)",
    "All lists":
        "Alle Listen",
    "Show only the titles of one list. Save as CSV then writes just those.":
        "Zeigt nur die Titel einer Liste. „Als CSV speichern“ schreibt dann nur diese.",
    "Party list / wishlist: send the selected titles to the end":
        "Eintanzen-Liste / Wunschliste: die markierten Titel ans Ende setzen",
    "Comparing recordings":
        "Aufnahmen vergleichen",
    "🔭  Find this title…":
        "🔭  Diesen Titel suchen…",
    "🔭  No other file with this title found":
        "🔭  Keine andere Datei mit diesem Titel gefunden",
    "🔭  Replaced by “%s”":
        "🔭  Ersetzt durch „%s“",
    "Find this title":
        "Diesen Titel suchen",
    "These files hold the same title. Take which one?":
        "Diese Dateien enthalten denselben Titel. Welche nehmen?",
    "“%s” is already planned in another open playlist.\n\nTake it anyway?":
        "„%s“ ist schon in einer anderen offenen Wiedergabeliste geplant.\n\nTrotzdem nehmen?",
    "“%s” has a time marker at %s.\nStart it from where?":
        "„%s“ hat eine Zeitmarke bei %s.\nAb wo starten?",
    "↺  Swap with a %s from the end of the list":
        "↺  Mit einem %s vom Listenende tauschen",
    "↺  Swap with a %s further up…":
        "↺  Mit einem %s weiter oben tauschen…",
    "↺  Swap further up":
        "↺  Nach oben tauschen",
    "Swap “%s” with a %s further up: ▶ to hear it first, double-click or ⇅ Swap to take it.":
        "„%s“ mit einem %s weiter oben tauschen: ▶ zum Vorhören, Doppelklick oder ⇅ Tauschen übernimmt ihn.",
    "⇅  Swap":
        "⇅  Tauschen",
    "🎧  Profile:":
        "🎧  Profil:",
    "A profile is a saved set of the outputs below. Main is the hall\n(music on the PA); Rehearsal is everything on the headphones and\nthe hall hears nothing of it. Both always exist; you can add more\nof your own. Switch here, or from the status bar at the bottom\nwhile the app runs.":
        "Ein Profil ist ein gespeicherter Satz der Ausgänge darunter. Main ist der\nSaal (Musik auf der PA); Rehearsal ist alles auf dem Kopfhörer, der Saal\nhört davon nichts. Beide gibt es immer, eigene lassen sich ergänzen.\nHier umschalten, oder in der Statusleiste unten, während die App läuft.",
    "💾 Save as…":
        "💾 Speichern unter…",
    "🗑 Delete":
        "🗑 Löschen",
    "Main and Rehearsal cannot be deleted.":
        "Main und Rehearsal lassen sich nicht löschen.",
    "🎧 Save audio profile":
        "🎧 Audio-Profil speichern",
    "Profile name:":
        "Profilname:",
    "🎧 Delete audio profile":
        "🎧 Audio-Profil löschen",
    "A profile called %s exists. Replace it?":
        "Ein Profil namens %s existiert. Ersetzen?",
    "Delete the profile %s? Main takes over.":
        "Das Profil %s löschen? Main übernimmt.",
    "🎧 (no profile)":
        "🎧 (kein Profil)",
    "No audio profile is active — click to choose one.":
        "Es ist kein Audio-Profil aktiv — klicken, um eines zu wählen.",
    "🎧 Audio profile: %s":
        "🎧 Audio-Profil: %s",
    "Rehearsal profile %s — the hall hears nothing. Click to switch or to stop all music.":
        "Übungsprofil %s — der Saal hört nichts. Klicken zum Umschalten oder um alle Musik zu stoppen.",
    "Audio profile %s — click to switch or to stop all music.":
        "Audio-Profil %s — klicken zum Umschalten oder um alle Musik zu stoppen.",
    "🔇 Rehearsal profile %s is on — the hall hears nothing.":
        "🔇 Übungsprofil %s ist an — der Saal hört nichts.",
    "Collapse every folder — click again to open them all\n(a whole season of weekends is a long tree)":
        "Jeden Ordner einklappen — noch einmal klicken öffnet alle wieder\n(eine ganze Saison voller Wochenenden ist ein langer Baum)",
    "📥  Load into…":
        "📥  Laden in…",
    "🔎  Checking %s tracks for duplicates…":
        "🔎  %s Titel auf Duplikate prüfen…",
    "⋯ Filters":
        "⋯ Filter",
    "⋯ Filters (%d)":
        "⋯ Filter (%d)",
    "Show the vocal, play-history, added-date, language and kid filters.":
        "Zeigt die Filter für Gesang, Einsätze, Hinzugefügt-Datum, Sprache und Kinder.",
    "🧹 Clear filters":
        "🧹 Filter zurücksetzen",
    "Reset every library filter: the search text, the lists, the ticks and the 📁 folder.":
        "Setzt alle Bibliotheksfilter zurück: Suchtext, Auswahllisten, Häkchen und den 📁 Ordner.",
    "Only tracks whose lyrics are sung in this language. Known for the\ntracks whose lyrics were analysed (⚙ Settings → Analysis).":
        "Nur Titel, deren Liedtext in dieser Sprache gesungen wird. Bekannt für die\nTitel, deren Liedtext analysiert wurde (⚙ Einstellungen → Analyse).",
    "🗣 Any language":
        "🗣 Jede Sprache",
    "🗣 English":
        "🗣 Englisch",
    "🗣 German":
        "🗣 Deutsch",
    "🗣 Spanish":
        "🗣 Spanisch",
    "🗣 Russian":
        "🗣 Russisch",
    "🗣 Other language":
        "🗣 Andere Sprache",
    "📐  Screen:":
        "📐  Bildschirm:",
    "Auto":
        "Automatisch",
    "Normal":
        "Normale Ansicht",
    "Compact":
        "Kompakte Ansicht",
    "Compact: the hints fold to one line, an empty wishlist starts\nfolded and the rows sit tighter — for a 13″ laptop.\nAuto: Compact when the screen is less than 800 px high.\nRead when the app starts, like the theme.":
        "Kompakt: Die Hinweise klappen auf eine Zeile zu, eine leere Wunschliste\nstartet zugeklappt und die Zeilen rücken enger — für ein 13″-Notebook.\nAutomatisch: Kompakt, wenn der Bildschirm weniger als 800 px hoch ist.\nWird beim Start gelesen, wie das Farbschema.",
    "+%d more ▾":
        "+%d weitere ▾",
    "Auto (Compact on this screen)":
        "Automatisch (auf diesem Bildschirm kompakt)",
    "Auto (Normal on this screen)":
        "Automatisch (auf diesem Bildschirm normal)",
    "Compact fits more rows on a 12-13″ laptop. ⚙ Settings → 🎨 Look changes it later.":
        "Kompakt zeigt auf einem 12-13″-Laptop mehr Zeilen. Unter ⚙ Einstellungen → 🎨 Aussehen lässt es sich später ändern.",
    '<b>⏩ Tempo</b> — how the music keeps its pitch when the tempo fader moves:':
        '<b>⏩ Tempo</b> — wie die Musik ihre Tonhöhe hält, wenn sich der Tempo-Regler bewegt:',
    '🎼  Rubber Band — through ffmpeg, crisp beats, more CPU':
        '🎼  Rubber Band — über ffmpeg, knackige Beats, mehr CPU',
    "▶  Qt (standard) — Qt's own stretch, stutters briefly when the tempo changes (default)":
        '▶  Qt (Standard) — Qts eigene Dehnung, stockt kurz bei einer Tempoänderung (Standard)',
    "〰  Signalsmith — the app's own, a tempo change without a gap":
        '〰  Signalsmith — die eigene der App, ein Tempowechsel ohne Lücke',
    "All three keep the pitch when the tempo fader moves, for every title.\nQt (standard): Qt's own stretch; every tempo change leaves a short gap.\nWhile the 🎚 equalizer is on, Signalsmith stands in, the same stretch.\nSignalsmith: the app makes the tempo itself, light on the CPU, a\nchange without a gap. Rubber Band keeps drum hits crisper but costs\nclearly more CPU; it runs inside ffmpeg (shipped with the app on\nWindows; Homebrew or the package manager elsewhere).":
        'Alle drei halten die Tonhöhe, wenn sich der Tempo-Regler bewegt, bei jedem Titel.\nQt (Standard): Qts eigene Dehnung; jeder Tempowechsel hinterlässt eine kurze Lücke.\nSolange der 🎚 Equalizer an ist, springt Signalsmith ein, dieselbe Dehnung.\nSignalsmith: Die App macht das Tempo selbst, schont die CPU, ein\nWechsel ohne Lücke. Rubber Band hält Schläge knackiger, braucht aber\ndeutlich mehr CPU; es läuft in ffmpeg (unter Windows mitgeliefert;\nsonst Homebrew oder Paketverwaltung).',
    'Applies from the next title. A title ffmpeg is not ready for goes through Signalsmith.':
        'Gilt ab dem nächsten Titel. Einen Titel, für den ffmpeg nicht bereit ist, übernimmt Signalsmith.',
    'This ffmpeg has no Rubber Band filter: Signalsmith makes the tempo.':
        'Dieses ffmpeg hat keinen Rubber-Band-Filter: Signalsmith macht das Tempo.',
    'Music equalizer':
        'Musik-Equalizer',
    "Turn the music's equalizer on?":
        'Den Equalizer der Musik einschalten?',
    "With the EQ on, the app makes the music's tempo itself, with the stretch chosen under ⚙ Settings → ⏩ Tempo (now: %s). The pitch stays when the tempo fader moves, at a little more CPU; Rubber Band takes clearly more.\n\nIt starts at once, after a short gap.":
        'Mit eingeschaltetem EQ macht die App das Tempo der Musik selbst, mit der unter ⚙ Einstellungen → ⏩ Tempo gewählten Dehnung (jetzt: %s). Die Tonhöhe bleibt, wenn sich der Tempo-Regler bewegt, bei etwas mehr CPU; Rubber Band braucht deutlich mehr.\n\nEs gilt sofort, nach einer kurzen Lücke.',
    "Don't ask again":
        'Nicht mehr fragen',
    'Turn it on':
        'Einschalten',
    'Leave it off':
        'Aus lassen',
    '⚙ Advanced: frequencies and widths':
        '⚙ Erweitert: Frequenzen und Breiten',
    'On':
        'An',
    'Off: the player plays as without an EQ. On and off are heard at\nonce, after a short gap; Bypass compares without one.':
        'Aus: Der Player spielt wie ohne EQ. An und Aus sind sofort\nzu hören, nach einer kurzen Lücke; Ohne EQ vergleicht ohne Lücke.',
    'Bypass':
        'Ohne EQ',
    'Hear it without the EQ for a moment, at once.':
        'Kurz ohne den EQ hören, sofort.',
    'A starting point for a room; the sliders fine-tune it.':
        'Ein Ausgangspunkt für einen Raum; die Regler stimmen ihn fein ab.',
    'This band on or off':
        'Dieses Band an oder aus',
    'Double-click: back to 0 dB':
        'Doppelklick: zurück auf 0 dB',
    'Custom':
        'Eigene',
    'Low cut':
        'Low-Cut',
    'Bass':
        'Bässe',
    'Low mid':
        'Untere Mitten',
    'Presence':
        'Präsenz',
    'Treble':
        'Höhen',
    'Flat':
        'Neutral',
    'Boomy hall':
        'Dröhnender Saal',
    'Small room':
        'Kleiner Raum',
    'Weak speakers':
        'Schwache Boxen',
    'Speech clarity':
        'Sprachverständlichkeit',
    '🎵 Music':
        '🎵 Musik',
    '🔈 Voice':
        '🔈 Stimme',
    '🎧 Cue':
        '🎧 Vorhören',
    'The pre-listen plays on the music\'s output ("Same as the music"):\nthe music\'s EQ is what is heard there.':
        'Das Vorhören spielt auf dem Ausgang der Musik ("Wie die Musik"):\ndort ist der EQ der Musik zu hören.',
    "Only with the FFmpeg engine: ⚙ Settings → 🔊 Sound → Audio backend.":
        "Nur mit der FFmpeg-Engine: ⚙ Einstellungen → 🔊 Ton → Audio-Backend.",
    'Tempo check':
        'Taktmessung',
    '♪ Tempo check  ·  🎚 Equalizer':
        '♪ Taktmessung  ·  🎚 Equalizer',
    '🎚 Equalizer: fit the music, the announcements and the pre-listen\nto the room and its speakers.':
        '🎚 Equalizer: Musik, Ansagen und Vorhören an den Raum und\nseine Boxen anpassen.',
    "🎚 The pre-listen's equalizer":
        '🎚 Equalizer des Vorhörens',
    '<b>🎚 Equalizer</b> — fit the music, the announcements and the pre-listen to the room and its speakers:':
        '<b>🎚 Equalizer</b> — Musik, Ansagen und Vorhören an den Raum und seine Boxen anpassen:',
    'Keep these four gains as a preset of your own, for every tab.':
        'Diese vier Verstärkungen als eigene Vorgabe behalten, für jeden Reiter.',
    'Delete this preset of your own.':
        'Diese eigene Vorgabe löschen.',
    'Save preset':
        'Vorgabe speichern',
    'Name of the preset:':
        'Name der Vorgabe:',
    'A built-in preset has that name. Please choose another one.':
        'Eine eingebaute Vorgabe heißt so. Bitte wähle einen anderen Namen.',
    'Replace your preset "%s"?':
        'Deine Vorgabe "%s" ersetzen?',
    'Delete preset':
        'Vorgabe löschen',
    'Delete your preset "%s"?':
        'Deine Vorgabe "%s" löschen?',
    'Takes away everything below this frequency: rumble, stage\nthumps, hum. Off lets the deepest bass through.':
        'Nimmt alles unter dieser Frequenz weg: Rumpeln, Bühnen-\npoltern, Brummen. Aus lässt auch den tiefsten Bass durch.',
    '%d titles, rate them?':
        '%d Titel – bewerten lassen?',
    'The model could not answer: %s':
        'Das Modell konnte nicht antworten: %s',
    '💾 %d titles saved to %s':
        '💾 %d Titel in %s gespeichert',
    '📄 %d titles copied':
        '📄 %d Titel kopiert',
    '⭐ %d of %d added to the wishlist':
        '⭐ %d von %d in die Wunschliste übernommen',
    '📋 %d of %d added to the active deck':
        '📋 %d von %d ins aktive Deck übernommen',
    '📋 %d titles loaded as a new list':
        '📋 %d Titel als neue Liste geladen',
    'AI hint':
        'KI-Hinweis',
    'Last year':
        'Letztes Jahr',
    '✨  Ask AI':
        '✨  KI fragen',
    '✨  Ask AI…':
        '✨  KI fragen…',
    "Ask anything about your music, e.g. new favorites for a dance\nthat suit kids, or what last year's list lacks. The model plans,\nthe library is searched here, and the result can be rated.":
        'Frag alles über deine Musik, z. B. neue Favoriten für einen Tanz,\ndie zu Kindern passen, oder was der Liste vom Vorjahr fehlt. Das Modell\nplant, gesucht wird hier in der Bibliothek, das Ergebnis lässt sich bewerten.',
    "Type a request about your music, e.g. “new favorites for LW CC RB JV that suit kids, mark last year's Kinder list”.":
        'Schreib eine Frage zu deiner Musik, z. B. „neue Favoriten für LW CC RB JV, die zu Kindern passen, Kinder-Liste vom Vorjahr markieren“.',
    'What are you looking for?':
        'Was suchst du?',
    '✨  Ask':
        '✨  Fragen',
    '📂  Reference…':
        '📂  Referenz…',
    'Pick one or more playlists to compare with, instead\nof the one found by year and age class.':
        'Eine oder mehrere Wiedergabelisten zum Vergleich wählen\nstatt der, die über Jahr und Altersklasse gefunden wird.',
    '✨  Rate':
        '✨  Bewerten',
    '➕  Add checked to…':
        '➕  Angehakte hinzufügen zu…',
    '⭐  Wishlist':
        '⭐  Wunschliste',
    '📋  Active deck':
        '📋  Aktives Deck',
    '🆕  New flat list':
        '🆕  Neue flache Liste',
    '💾  Save M3U…':
        '💾  Als M3U speichern…',
    '📄  Copy as text':
        '📄  Als Text kopieren',
    'Follow-up, e.g. “only the Cha Chas”':
        'Nachfrage, z. B. „nur die Cha Chas“',
    '↪  Ask':
        '↪  Fragen',
    '↩  Back':
        '↩  Zurück',
    'Show the result before the last question again':
        'Das Ergebnis vor der letzten Frage wieder anzeigen',
    '📜  My rules':
        '📜  Meine Regeln',
    '💬  Conversation with the model':
        '💬  Gespräch mit dem Modell',
    'Your answer…':
        'Deine Antwort…',
    'Your last questions':
        'Deine letzten Fragen',
    'Rules for every question, e.g. “no titles under 2:30”, “no remixes”.':
        'Regeln für jede Frage, z. B. „keine Titel unter 2:30“, „keine Remixe“.',
    'Loading the whole repository…':
        'Das gesamte Repository wird geladen…',
    'Tick the titles first (the ✔ column).':
        'Zuerst Titel anhaken (Spalte ✔).',
    'How it read the request':
        'So hat es die Frage verstanden',
    'Rating…':
        'Bewertung läuft…',
    'Every deck already holds a list — clear one first.':
        'Jedes Deck hat schon eine Liste — zuerst eines leeren.',
    'The active deck is a round/heat draw — pick a flat list, a wishlist or a new list.':
        'Das aktive Deck ist eine Auslosung nach Runden und Gruppen — eine flache Liste, eine Wunschliste oder eine neue Liste wählen.',
    'Whole repository':
        'Gesamtes Repository',
    'Previous result':
        'Letztes Ergebnis',
    'Result':
        'Ergebnis',
    'added since %s':
        'hinzugefügt seit %s',
    'created since %s':
        'angelegt seit %s',
    '%s → %d titles':
        '%s → %d Titel',
    'on %s → %d titles':
        'auf %s → %d Titel',
    'not on %s → %d titles':
        'nicht auf %s → %d Titel',
    'AI rated':
        'von der KI bewertet',
    'not rated':
        'nicht bewertet',
    'No reference playlist found for %s. Pick one with 📂 Reference…, or name the year and age class.':
        'Keine Referenz-Wiedergabeliste für %s gefunden. Eine mit 📂 Referenz… wählen oder Jahr und Altersklasse nennen.',
    'reference %s → %d marked':
        'Referenz %s → %d markiert',
    'reference %s → %d left out':
        'Referenz %s → %d weggelassen',
    'Playlists':
        'Wiedergabelisten',
    'Which playlists do you mean? Name the event or the playlist.':
        'Welche Wiedergabelisten sind gemeint? Bitte die Veranstaltung oder die Liste nennen.',
    ' · %d not in the library':
        ' · %d nicht in der Bibliothek',
    '%s (%d playlists)':
        '%s (%d Wiedergabelisten)',
    'Playlists read':
        'Gelesene Wiedergabelisten',
    'compare skipped: no reference list':
        'Vergleich übersprungen: keine Referenzliste',
    'sorted by %s':
        'sortiert nach %s',
    'first %d':
        'die ersten %d',
    'Which time frame do you mean? This one I cannot read: %s':
        'Welcher Zeitraum ist gemeint? Diesen kann ich nicht lesen: %s',
    'duplicates → %d left out':
        'Dubletten → %d weggelassen',
    'duplicates → %d marked':
        'Dubletten → %d markiert',
    '%d titles match; the first %d are rated. Narrow the request to rate the rest.':
        '%d Titel passen; die ersten %d werden bewertet. Für den Rest die Frage enger fassen.',
    'added %s':
        'hinzugefügt %s',
    'created %s':
        'angelegt %s',
    '📂  %d playlists':
        '📂  %d Wiedergabelisten',
    'Reference playlists':
        'Referenz-Wiedergabelisten',
    "🧱  Build all caches for %d tracks…": "🧱  Alle Caches für %d Titel aufbauen…",
    "🧱  Build all caches for this track…": "🧱  Alle Caches für diesen Titel aufbauen…",
    "the selected tracks": "die ausgewählten Titel",
    '📝  Analyze lyrics…':
        '📝  Liedtext analysieren…',
    "Transcribe the lyrics of every track of the music library on this\n"
    "computer (Whisper; already-transcribed tracks are skipped). Slow:\n"
    "about 40 s per track. Can be cancelled, results so far are kept.\n"
    "Feeds the lyrics search and the kid flag of 🤖 Ask AI.":
        "Die Liedtexte aller Titel der Musikbibliothek auf diesem Rechner\n"
        "erkennen (Whisper; bereits erkannte Titel werden übersprungen).\n"
        "Langsam: etwa 40 s pro Titel. Abbrechen ist jederzeit möglich, das\n"
        "bisher Erkannte bleibt. Grundlage der Liedtextsuche und der\n"
        "Kinder-Markierung in 🤖 Ask AI.",
    "📝  Lyrics transcribed": "📝  Liedtexte erkannt",
    "📝 Lyrics: %s": "📝 Liedtexte: %s",
    "📝  Show lyrics…":
        "📝  Liedtext anzeigen…",
    "No transcript of this title yet: 📝 Analyze lyrics in ⚙ Settings makes one.":
        "Von diesem Titel gibt es noch kein Transkript: 📝 Liedtext analysieren in ⚙ Einstellungen erstellt eines.",
    "📝  Lyrics — %s":
        "📝  Liedtext — %s",
    "Language: %s":
        "Sprache: %s",
    "🚫 Not for kids (set by hand)":
        "🚫 Nicht für Kinder (von Hand gesetzt)",
    "✅ Fine for kids (set by hand)":
        "✅ Für Kinder geeignet (von Hand gesetzt)",
    "✅ Fine for kids (lyrics analysis)":
        "✅ Für Kinder geeignet (laut Liedtextanalyse)",
    "🚫 Not for kids: the marked words":
        "🚫 Nicht für Kinder: die markierten Wörter",
    "🚫 Not for kids: a word in its title":
        "🚫 Nicht für Kinder: ein Wort im Titel",
    "🟡 Maybe for kids: a word in its title":
        "🟡 Vielleicht für Kinder: ein Wort im Titel",
    "No swear word heard. Whisper can mishear one: no hit is no proof.":
        "Kein Schimpfwort gehört. Whisper kann sich verhören: kein Treffer ist kein Beweis.",
    "⚠ The transcriber got stuck in a loop: this is what it heard until then.":
        "⚠ Die Erkennung hing in einer Schleife: das hier hat sie bis dahin gehört.",
    "⚠ The transcriber could not read this file.":
        "⚠ Die Erkennung konnte diese Datei nicht lesen.",
    "Skipped by its name (instrumental or karaoke).":
        "Wegen des Namens übersprungen (Instrumental oder Karaoke).",
    "%d tracks could not be transcribed:\n%s\n\nLeave them out of later lyrics runs? Otherwise every run tries them again. A repaired file is transcribed afresh either way.":
        "%d Titel konnten nicht transkribiert werden:\n%s\n\nBei späteren Liedtext-Läufen auslassen? Sonst versucht es jeder Lauf erneut. Eine reparierte Datei wird so oder so neu transkribiert.",
    "⚠ The transcriber failed on this file, and it was left out of later lyrics runs by hand.":
        "⚠ Die Erkennung ist an dieser Datei gescheitert; sie wurde von Hand aus späteren Liedtext-Läufen herausgenommen.",
    "📝 %s transcripts (%s KB) are kept: Clean up does not remove lyrics.":
        "📝 %s Transkripte (%s KB) bleiben erhalten: Aufräumen entfernt keine Liedtexte.",
    "🧑 Jugend: %d title(s) in this list are flagged not for kids — check whether they fit.":
        "🧑 Jugend: %d Titel dieser Liste sind als nicht kindgerecht markiert — bitte prüfen, ob sie passen.",
    "🧑  Jugend rounds":
        "🧑  Jugendrunden",
    "No title in the Jugend rounds is flagged as not for kids.":
        "Kein Titel in den Jugendrunden ist als nicht kindgerecht markiert.",
    "%d titles flagged not for kids — check whether they fit: %s":
        "%d Titel als nicht kindgerecht markiert — bitte prüfen, ob sie passen: %s",
    "%d titles maybe not for kids — check whether they fit: %s":
        "%d Titel vielleicht nicht kindgerecht — bitte prüfen, ob sie passen: %s",
    '🚫  Not for kids':
        '🚫  Nicht für Kinder',
    '✅  Fine for kids':
        '✅  Für Kinder geeignet',
    '↺  As the lyrics analysis says':
        '↺  Wie die Liedtext-Analyse sagt',
    'Analyze lyrics':
        'Liedtexte analysieren',
    'The lyrics analysis is not available in this build.\nIt needs the faster-whisper add-on.':
        'Die Liedtext-Analyse gibt es in dieser Version nicht.\nSie braucht das Zusatzmodul faster-whisper.',
    'The lyrics analysis needs a speech model first: %s MB from\nhuggingface.co, downloaded once into the app\'s data folder.\n\nDownload it now?':
        'Die Liedtext-Analyse braucht zuerst ein Sprachmodell: %s MB von\nhuggingface.co, einmal in den Datenordner der App geladen.\n\nJetzt herunterladen?',
    'Downloading the speech model…':
        'Sprachmodell wird heruntergeladen…',
    'The speech model could not be downloaded:\n%s':
        'Das Sprachmodell konnte nicht heruntergeladen werden:\n%s',
    'The speech model is downloaded first: %s MB from huggingface.co.':
        'Zuerst wird das Sprachmodell geladen: %s MB von huggingface.co.',
    'lyrics':
        'Liedtexte',
    'All %s tracks already have their lyrics.':
        'Alle %s Titel haben ihren Liedtext schon.',
    'Transcribing lyrics…':
        'Liedtexte werden erkannt…',
    'Lyrics analysis':
        'Liedtext-Analyse',
    'tracks transcribed':
        'Titel erkannt',
    ' · lyrics known for %d of %d':
        ' · Liedtext bekannt bei %d von %d',
    "Kids":
        "Kinder",
    "Kids — 🚫 not for kids, ✅ fine, ✋ set by hand (right-click a\n"
    "title → 📝 Show lyrics). Empty: nobody has analysed the lyrics.":
        "Kinder — 🚫 nicht für Kinder, ✅ unbedenklich, ✋ von Hand gesetzt (Rechtsklick auf\n"
        "einen Titel → 📝 Liedtext anzeigen). Leer: Liedtext noch nicht analysiert.",
    '🔀 Merge database':
        '🔀 Datenbank zusammenführen',
    '🔀  Merge another database…':
        '🔀  Andere Datenbank zusammenführen…',
    'Bring in what another PC has (e.g. a Mac): its analysis, PD marks and\nkid flags set by hand, tag edits and play log; you tick which. Tracks\nare matched by the music itself, not the path. What this PC measured\nis kept; where both hold a different value of your own, you are asked.':
        'Übernimmt, was ein anderer Rechner hat (z. B. ein Mac): seine Analyse, von Hand\ngesetzte PD-Marken und Kinder-Kennzeichen, Tag-Änderungen und das Spielprotokoll;\ndu wählst aus, was. Die Titel werden an der Musik selbst erkannt, nicht am Pfad.\nWas dieser Rechner gemessen hat, bleibt; wo beide einen anderen eigenen Wert\nhaben, wirst du gefragt.',
    'Write the whole database (analysis and your own data) to one file,\ne.g. into Dropbox. On another PC, 🔀 Merge another database brings it in.':
        'Schreibt die ganze Datenbank (Analyse und deine eigenen Daten) in eine Datei,\nz. B. in Dropbox. Auf einem anderen PC holt 🔀 Andere Datenbank zusammenführen sie herein.',
    'The database is in %s.\n\nOn the other PC, ⚙ Settings → Analysis → 🔀 Merge another database… brings it in.':
        'Die Datenbank liegt in %s.\n\nAuf dem anderen PC holt ⚙ Einstellungen → Analyse → 🔀 Andere Datenbank zusammenführen… sie herein.',
    '⚗ Analysis (tempo, loudness, AI embeddings, lyrics …)':
        '⚗ Analyse (Tempo, Lautheit, KI-Embeddings, Liedtexte …)',
    '🐂 Paso Doble highlights set by hand':
        '🐂 Von Hand gesetzte Paso-Doble-Highlights',
    '🧒 Kid flags set by hand':
        '🧒 Von Hand gesetzte Kinder-Kennzeichen',
    '🏷 Tag edits':
        '🏷 Tag-Änderungen',
    '📜 Play log':
        '📜 Spielprotokoll',
    'Paso Doble highlights':
        'Paso-Doble-Highlights',
    'kid flag':
        'Kinder-Kennzeichen',
    'tag edits':
        'Tag-Änderungen',
    '★ Rating':
        '★ Bewertung',
    'Classes':
        'Klassen',
    'Comment tags':
        'Kommentar-Tags',
    '%s — %s MB, %s tables':
        '%s — %s MB, %s Tabellen',
    'What should come into this database?':
        'Was soll in diese Datenbank übernommen werden?',
    'Table':
        'Tabelle',
    'Columns':
        'Spalten',
    'Rows':
        'Zeilen',
    'Both databases hold different %s for “%s”.':
        'Beide Datenbanken haben unterschiedliche %s für „%s“.',
    'This PC: %s':
        'Dieser PC: %s',
    'The other database: %s':
        'Die andere Datenbank: %s',
    'Do this for the next %d of the same kind':
        'Bei den nächsten %d dieser Art genauso entscheiden',
    "Take the other database's":
        'Wert der anderen Datenbank übernehmen',
    "Keep this PC's":
        'Wert dieses PCs behalten',
    'Reading the other database…':
        'Die andere Datenbank wird gelesen…',
    'Merging the database…':
        'Datenbank wird zusammengeführt…',
    'Nothing to add: this database already has all of that.':
        'Nichts hinzuzufügen: Diese Datenbank hat das alles schon.',
    'Not merged, the other database is too old for it:':
        'Nicht übernommen, dafür ist die andere Datenbank zu alt:',
    'hand-set PD highlights':
        'von Hand gesetzte PD-Highlights',
    'kid flags':
        'Kinder-Kennzeichen',
    'plays':
        'gespielte Titel',
    '(%s titles, %s rows)':
        '(%s Titel, %s Zeilen)',
    '(%s rows)':
        '(%s Zeilen)',
    'Library: show the lyrics of the selected title':
        'Bibliothek: den Liedtext des gewählten Titels zeigen',
    'maybe not for kids (a swear word heard, the AI check disagrees)':
        'vielleicht nicht für Kinder (Schimpfwort gehört, die KI-Prüfung sieht es anders)',
    '🟡 Maybe for kids: a mild or sexual word':
        '🟡 Vielleicht für Kinder: ein mildes oder sexuelles Wort',
    '🟡 Maybe for kids: a swear word heard, the AI check disagrees':
        '🟡 Vielleicht für Kinder: ein Schimpfwort gehört, die KI-Prüfung sieht es anders',
    '🟡 Maybe for kids: the AI check marks it, the word lists heard nothing':
        '🟡 Vielleicht für Kinder: die KI-Prüfung markiert den Titel, die Wortlisten fanden nichts',
    '🤖 AI check (Jev): %s':
        '🤖 KI-Prüfung (Jev): %s',
    '🤖 AI check (Jev): no answer':
        '🤖 KI-Prüfung (Jev): keine Antwort',
    '🤖  Ask Jev':
        '🤖  Jev fragen',
    '🤖  Asking Jev…':
        '🤖  Jev wird gefragt…',
    'Ask Jev':
        'Jev fragen',
    'Ask Jev whether this title suits children? Its name and its lyrics text go to OpenRouter (Jev), never its folder path.':
        'Jev fragen, ob dieser Titel für Kinder geeignet ist? Sein Name und sein Liedtext gehen an OpenRouter (Jev), nie sein Ordnerpfad.',
    'Jev did not answer:\n%s':
        'Jev hat nicht geantwortet:\n%s',
    'Analyze the lyrics of %s tracks?':
        'Liedtexte von %s Titeln analysieren?',
    'Also analyze the lyrics of %s tracks?':
        'Auch die Liedtexte von %s Titeln analysieren?',
    '🎙 Whisper transcribes %s tracks on this computer (~%s min), below the priority of playback.':
        '🎙 Whisper erkennt die Liedtexte von %s Titeln auf diesem Rechner (~%s min), mit niedrigerer Priorität als die Wiedergabe.',
    '🤖 Jev then reads the new transcripts: their text and title go to OpenRouter (Jev).':
        '🤖 Jev liest danach die neu erkannten Texte: Sie gehen mit dem Titelnamen an OpenRouter (Jev).',
    '🤖 Jev only reads %s tracks transcribed before: their text and title go to OpenRouter (Jev).':
        '🤖 Jev liest nur %s schon früher erkannte Titel: Ihr Text und Name gehen an OpenRouter (Jev).',
    '🤖 Jev is off (⚙ Settings → 🤖 AI): no AI kid check.':
        '🤖 Jev ist aus (⚙ Einstellungen → 🤖 KI): keine KI-Prüfung für Kinder.',
    'The library search then finds what a title sings too.':
        'Dann findet die Bibliothekssuche auch, was in einem Titel gesungen wird.',
    'Asking Jev…':
        'Jev wird gefragt…',
    'Lyrics AI check':
        'KI-Prüfung der Liedtexte',
    'tracks checked':
        'Titel geprüft',
    'You can cancel anytime; results so far are kept.':
        'Du kannst jederzeit abbrechen; was bis dahin fertig ist, bleibt erhalten.',
    '🌐  Online translate → EN':
        '🌐  Online übersetzen → EN',
    '🌐  Translating…':
        '🌐  Wird übersetzt…',
    '📝  Show original':
        '📝  Original zeigen',
    'Online translate':
        'Online übersetzen',
    'The online translators are refusing requests from this computer for now. Try again later.':
        'Die Online-Übersetzer nehmen von diesem Computer gerade keine Anfragen an. Versuche es später noch einmal.',
    'No connection to the online translators. Check the internet connection.':
        'Keine Verbindung zu den Online-Übersetzern. Prüfe die Internetverbindung.',
    'The online translators took too long. Try again later.':
        'Die Online-Übersetzer haben zu lange gebraucht. Versuche es später noch einmal.',
    'The online translators answered with an error. Try again later.':
        'Die Online-Übersetzer haben mit einem Fehler geantwortet. Versuche es später noch einmal.',
    'The online translators sent no translation back.':
        'Die Online-Übersetzer haben keine Übersetzung zurückgeschickt.',
    'Shows the lyrics in English, translated online for free by Google\nTranslate, or by MyMemory when Google refuses. Only the lyrics text is\nsent, never the title or path; the translation is kept for the next\ntime. A second click shows the original.':
        'Zeigt den Liedtext auf Englisch, kostenlos online übersetzt von Google\nTranslate oder von MyMemory, wenn Google ablehnt. Nur der Liedtext wird\ngesendet, nie Titel oder Pfad; die Übersetzung bleibt für das nächste\nMal gespeichert. Ein zweiter Klick zeigt das Original.',
    '🌐  Show English':
        '🌐  Englisch zeigen',
    '🎙  Transcribe again':
        '🎙  Neu transkribieren',
    '🎙  Transcribing…':
        '🎙  Wird transkribiert…',
    "Lets Whisper listen to this title again, on this computer. The same\nengine hears the same text again; a transcript made on the Mac gets\nthis computer's engine, which may hear more. Jev's answer on the old\ntext is dropped.":
        'Lässt Whisper diesen Titel auf diesem Rechner noch einmal anhören. Dieselbe\nErkennung hört wieder denselben Text; ein auf dem Mac erstelltes Transkript\nbekommt die Erkennung dieses Rechners, die mehr heraushören kann. Jevs Antwort\nauf den alten Text wird verworfen.',
    # 📝 the notepad (gui.notepad, gui.window.main_notepad)
    "📝  Notes":
        "📝  Notizen",
    "Show / hide your notes (Ctrl+Shift+N)":
        "Eigene Notizen ein-/ausblenden (Strg+Umschalt+N)",
    "📝 Notes shown":
        "📝 Notizen eingeblendet",
    "📝 Notes hidden":
        "📝 Notizen ausgeblendet",
    "Your own notes — Ctrl+B bold, Ctrl+I italic, Esc back to the list.":
        "Eigene Notizen — Strg+B fett, Strg+I kursiv, Esc zurück zur Liste.",
    "Bold (Ctrl+B)":
        "Fett (Strg+B)",
    "Italic (Ctrl+I)":
        "Kursiv (Strg+I)",
    '<b>🔈 The music is set to %d %%.</b><br><br>Is that intended?':
        '<b>🔈 Die Musik steht auf %d %%.</b><br><br>Ist das so gewollt?',
    'Playback waits for your choice. If you keep it, you are asked again only after the fader has been at 100 %.':
        'Die Wiedergabe wartet auf deine Wahl. Behältst du die Lautstärke bei, wirst du erst wieder gefragt, nachdem der Regler einmal auf 100 % stand.',
    "📄  Cartwall page 1":
        "📄  Cartwall-Seite 1",
    "📄  Cartwall page 2":
        "📄  Cartwall-Seite 2",
    "📄  Cartwall page 3":
        "📄  Cartwall-Seite 3",
    "📄  Cartwall page 4":
        "📄  Cartwall-Seite 4",
    "Ctrl + Alt + 1":
        "Strg + Alt + 1",
    "Ctrl + Alt + 2":
        "Strg + Alt + 2",
    "Ctrl + Alt + 3":
        "Strg + Alt + 3",
    "Ctrl + Alt + 4":
        "Strg + Alt + 4",
    "🎧  Pre-listen":
        "🎧  Vorhören",
    "🎧  Stop pre-listening":
        "🎧  Vorhören beenden",
    "Not for kids":
        "Nicht kindgerecht",
    "Maybe not for kids":
        "Vielleicht nicht kindgerecht",
    "No transcript":
        "Kein Transkript",
    "Fine":
        "Unbedenklich",
    "🧒  Show the titles…":
        "🧒  Titel anzeigen…",
    "🧑  Show the titles…":
        "🧑  Titel anzeigen…",
    "🧒  Titles on the kids' decks":
        "🧒  Titel der Kinderrunden",
    "🧑  Titles on the Jugend decks":
        "🧑  Titel der Jugendrunden",
    "Target deck: %s":
        "Zieldeck: %s",
    "Index details (analyzed / total)":
        "Index-Details (analysiert / gesamt)",
    "analysis incomplete":
        "Analyse unvollständig",
    "all analysed ✓":
        "alles analysiert ✓",
    "Rounds":
        "Runden",
    "Music source":
        "Musikquelle",
    "∅ orange tab: the earlier editions had no list of this competition":
        "∅ oranger Reiter: Aus früheren Jahren gibt es keine Liste dieses Turniers",
    "On: a double-click in a deck puts the title on the speakers at\nonce — what a party wants.\nOff: it is only CUED on the player (loaded, shown, silent) and ⏯\nstarts it — what a heat wants, where the music begins when the\ncouples are on the floor and not a moment earlier.":
        "An: ein Doppelklick in einem Deck legt den Titel sofort auf die\nLautsprecher — was eine Party will.\nAus: er wird nur auf dem Player VORBEREITET (geladen, angezeigt,\nstill) und ⏯ startet ihn — was eine Gruppe will, bei der die\nMusik beginnt, wenn die Paare auf der Fläche stehen, und keinen\nMoment früher.",
    "🔎  Similar to a file…":
        "🔎  Ähnliche Titel zu einer Datei…",
    '🤖 Colours and font chosen.':
        '🤖 Farben und Schrift gewählt.',
    '🖼 Landscape painted.':
        '🖼 Landschaft gemalt.',
    'The picture and the question':
        'Das Bild und die Frage',
    'The picture to paint again':
        'Das Bild zum Neumalen',
    'Requested':
        'Gewünscht',
    "On the DJ's playlist — up next":
        'In der Playlist des DJs — kommt als Nächstes',
    '≈ {m} min':
        '≈ {m} Min.',
    'You have already asked for this title':
        'Diesen Titel hast du dir schon gewünscht',
    '⛔ %(ip)s asked a second time for the same title':
        '⛔ %(ip)s hat denselben Titel ein zweites Mal gewünscht',
    "At 100 %%: each click takes back %g dB of the cut 🔊 Equalize volume put on a 🎶 background pad":
        "Bei 100 %%: jeder Klick nimmt %g dB der Absenkung durch 🔊 Pegel angleichen bei einem 🎶 Hintergrund-Pad zurück",
    '↺  Reset window layout':
        '↺  Fensteraufteilung zurücksetzen',
    "Puts every divider back where it was on the first start: the\nplayer panel, the playlist columns, the wishlists and the 🎛\ncartwall's width. It happens at once; Cancel does not undo it.":
        'Setzt jede Trennlinie dorthin zurück, wo sie beim ersten Start war: das\nSpieler-Panel, die Playlist-Spalten, die Wunschlisten und die Breite der\n🎛 Cartwall. Das geschieht sofort; Abbrechen macht es nicht rückgängig.',
    'Reset window layout':
        'Fensteraufteilung zurücksetzen',
    'Put every divider of the window back where it was on the first start? This happens at once.':
        'Jede Trennlinie im Fenster dorthin zurücksetzen, wo sie beim ersten Start war? Das geschieht sofort.',
    '📐 Window layout reset to the default':
        '📐 Fensteraufteilung auf den Standard zurückgesetzt',
    'Show the panel on the left again':
        'Das Panel links wieder zeigen',
    'Fold the panel on the left away,\nfor more room for the playlists':
        'Das Panel links einklappen,\nfür mehr Platz für die Playlists',
    '◂ Panel folded away — the ▸ at the bottom left brings it back':
        '◂ Panel eingeklappt — das ▸ unten links holt es zurück',
    '▸ Panel back':
        '▸ Panel wieder da',
}
