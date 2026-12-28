"""Dutch chrome, keyed by the English string as it stands in the code.

Built against planner/i18n/lang_de.py, which holds the full key set and the rules
(keys copied character for character, the emoji stays, only chrome). A key
missing here falls back to English on its own.

Vocabulary: je throughout. Heat = heat, Round = ronde, Playlist =
afspeellijst, Track = nummer (titel for a title), Settings = Instellingen,
Reference path = referentiepad, Practice = oefenen (oefen- in compounds).
Deck, Cartwall and Pad are left as they are; dances and rounds keep their
international English names.
"""

CATALOG = {
    "Cancel": "Annuleren",
    "Nb.": "Nr.",
    "none": "geen",
    "e.g. 6-3-2-1": "bijv. 6-3-2-1",
    "Group A–D": "Groep A–D",
    "Group E–H": "Groep E–H",
    "Preview-player options": "Opties van de voorbeeldspeler",
    "Fade every running pad out (Esc)": "Alle lopende pads uitfaden (Esc)",
    "Fade between music and timetable every":
        "Wisselen tussen muziek en tijdschema elke",
    "Select all":
        "Alles selecteren",
    "Close": "Sluiten",
    "Replace": "Vervangen",
    "Reset": "Herstellen",
    "Generate": "Genereren",
    "Colour": "Kleur",
    "Heading": "Kop",
    "A new line at the end": "Een nieuwe regel aan het eind",
    "Take the selected line out": "De geselecteerde regel verwijderen",
    "Move the selected line up": "De geselecteerde regel omhoog",
    "Move the selected line down": "De geselecteerde regel omlaag",
    "Shortcut": "Sneltoets",
    "Class": "Klasse",
    "Class:": "Klasse:",
    "Style:": "Stijl:",
    "Method:": "Methode:",
    "Count:": "Aantal:",
    "Master volume": "Hoofdvolume",
    "Fade out": "Uitfaden",
    "within the length": "binnen de speelduur",
    "Ticked: the fade-out ends at the play length.\n"
    "Unticked: the title plays its full length, then fades out.":
        "Aangevinkt: het uitfaden eindigt op de speelduur.\n"
        "Niet aangevinkt: de titel speelt de volle speelduur en faadt daarna uit.",
    "fade-out → within the length": "uitfaden → binnen de speelduur",
    "fade-out → after the length": "uitfaden → na de speelduur",
    "Fade-out:": "Uitfaden:",
    "Own colour": "Eigen kleur",
    "Own fade-out": "Eigen uitfade",
    "Play length:": "Speelduur:",
    "Start after:": "Start na:",
    "Stop after highlight:": "Stop na hoogtepunt:",
    "Max tracks:": "Max. nummers:",
    "🏁  Competition training list (heats per dance, then the final)": "🏁  Toernooi-trainingslijst (rondes per dans, dan de finale)",
    "Dances (untick the ones you do not need):": "Dansen (vink uit wat je niet nodig hebt):",
    "Heats per round:": "Heats per ronde:",
    "Rounds:": "Rondes:",
    "Final heats:": "Finaleheats:",
    "Every dance gets this many tracks in a round, one per heat.": "Elke dans krijgt per ronde zoveel nummers, één per heat.",
    "The last round is the final.": "De laatste ronde is de finale.",
    "Heats per dance in the final.": "Heats per dans in de finale.",
    "%d tracks: %d dances x %d heats": "%d nummers: %d dansen x %d heats",
    "Competition Training": "Wedstrijdtraining",
    "Tick at least one dance.": "Vink minstens één dans aan.",
    "Proven": "Beproefd",
    "Top Proven": "Top beproefd",
    "Fresh": "Nieuw",
    "Rarely played": "Zelden gespeeld",
    "Mostly Proven": "Vooral beproefd",
    "Even Mix": "Gelijke mix",
    "Songs you have played before (fresh as fallback).":
        "Nummers die je al eerder hebt gedraaid (nieuwe als reserve).",
    "Only your most-played songs.": "Alleen je meest gedraaide nummers.",
    "New songs first, at most 2 years in the library (proven as fallback).":
        "Nieuwe nummers eerst, hoogstens 2 jaar in de bibliotheek (beproefde als reserve).",
    "Rarely or never played songs first, whatever their age (proven as fallback).":
        "Zelden of nooit gedraaide nummers eerst, ongeacht hun leeftijd (beproefde als reserve).",
    "Proven + fresh together, but favors songs you have played before.":
        "Beproefd + nieuw samen, maar met voorkeur voor nummers die je al eerder hebt gedraaid.",
    "Proven + fresh with no preference — equal chance, maximum variety.":
        "Beproefd + nieuw zonder voorkeur — gelijke kans, maximale afwisseling.",
    "🌐  Search mode: Global — whole repository":
        "🌐  Zoekmodus: Globaal — de hele verzameling",
    "🎯  Search mode: Favorites library only":
        "🎯  Zoekmodus: alleen de favorietenbibliotheek",
    "Library: %d files": "Bibliotheek: %d bestanden",
    "Favorites: %d": "Favorieten: %d",
    "Library loaded — %s MP3 files, %s favorites songs, %s audio cached.":
        "Bibliotheek geladen — %s MP3-bestanden, %s favoriete nummers, %s in de audiocache.",
    "📁 This folder is not there — no playlist history is learned.":
        "📁 Deze map bestaat niet — er wordt geen afspeellijstgeschiedenis geleerd.",
    "— Indexes (analyzed / total) —": "— Indexen (geanalyseerd / totaal) —",
    "🔗 Fingerprints: %s": "🔗 Vingerafdrukken: %s",
    "📊 Loudness: %s": "📊 Luidheid: %s",
    "🔇 Silences: %s": "🔇 Stiltes: %s",
    "🐂 PD highlights: %s": "🐂 PD-hoogtepunten: %s",
    "🎙️ Demucs vocals: %s measured": "🎙️ Demucs-zang: %s gemeten",
    "🌐 Global index: %s files, %s analyzed":
        "🌐 Globale index: %s bestanden, %s geanalyseerd",
    "🌐 The repository changed while it loaded — please try again.":
        "🌐 De bibliotheek veranderde tijdens het laden — probeer het opnieuw.",
    "🌐 Global index: %s files built (loads on first global search)":
        "🌐 Globale index: %s bestanden gebouwd (laadt bij de eerste globale zoekopdracht)",
    "🌐 Global index: not built (⚙ Settings to build)":
        "🌐 Globale index: niet gebouwd (⚙ Instellingen om te bouwen)",
    "(MERT not available)": "(MERT niet beschikbaar)",
    "(chroma not available)": "(Chroma niet beschikbaar)",
    "no Paso Doble in the library": "geen Paso Doble in de bibliotheek",
    "%s file(s) in the favorites library have no\n"
    "analysis yet":
        "%s bestand(en) in de favorietenbibliotheek zijn nog niet\n"
        "geanalyseerd",
    "an index of the favorites library is not complete yet":
        "een index van de favorietenbibliotheek is nog niet compleet",
    "🧱 Build ALL caches — %s. Asks for the scope\n"
    "first; reuses everything already cached and can be cancelled.":
        "🧱 ALLE caches bouwen — %s. Vraagt eerst naar de\n"
        "omvang; hergebruikt alles wat al in de cache staat en kan worden geannuleerd.",
    "audio fingerprints": "audiovingerafdrukken",
    "loudness": "luidheid",
    "silences": "stiltes",
    "PD highlights": "PD-hoogtepunten",
    "librosa audio analysis (no working audio decoder)":
        "librosa-audioanalyse (geen werkende audiodecoder)",
    "loudness + silences (no ffmpeg)": "luidheid + stiltes (geen ffmpeg)",
    "%s (not installed)": "%s (niet geïnstalleerd)",
    "\n"
    "\n"
    "Skipped: %s":
        "\n"
        "\n"
        "Overgeslagen: %s",
    "Nothing can be built on this machine right now.":
        "Op deze computer kan nu niets worden gebouwd.",
    "Build every index over %s tracks from %s?":
        "Elke index bouwen over %s nummers uit %s?",
    "Runs %s back-to-back. Each is slow the first time, then cached; reuses anything already built. You can cancel between or within steps.":
        "Voert %s na elkaar uit. Elk is de eerste keer traag en daarna gecachet; hergebruikt alles wat al gebouwd is. Je kunt tussen of tijdens de stappen annuleren.",
    "Read-only — your audio files are never modified.":
        "Alleen lezen — je audiobestanden worden nooit gewijzigd.",
    "the favorites library": "de favorietenbibliotheek",
    "the whole repository": "de hele verzameling",
    "the whole repository + favorites library":
        "de hele verzameling + de favorietenbibliotheek",
    "All %s files in %s are already analyzed.":
        "Alle %s bestanden in %s zijn al geanalyseerd.",
    "%s of %s files in %s need analysis (~%s min).\n"
    "\n"
    "Analysis only reads your files — never modifies them. Results are cached.\n"
    "\n"
    "Run now?":
        "%s van %s bestanden in %s moeten worden geanalyseerd (~%s min).\n"
        "\n"
        "De analyse leest je bestanden alleen — wijzigt ze nooit. Resultaten worden gecachet.\n"
        "\n"
        "Nu starten?",
    "Audio index: analyzing %s files…":
        "Audio-index: %s bestanden analyseren…",
    "Building audio index (%s)…": "Audio-index bouwen (%s)…",
    "Global index: %s/%s%s": "Globale index: %s/%s%s",
    "  (%s errors)": "  (%s fouten)",
    " (%s errors)": " (%s fouten)",
    "Audio index built — %s files analyzed":
        "Audio-index gebouwd — %s bestanden geanalyseerd",
    "Analyzed %s files in %s": "%s bestanden geanalyseerd in %s",
    ".\n"
    "Similarity search will now match across them.":
        ".\n"
        "Zoeken naar vergelijkbare nummers werkt nu over al deze bestanden.",
    "Audio index cancelled — %s files analyzed so far (progress is cached).":
        "Audio-index geannuleerd — tot nu toe %s bestanden geanalyseerd (de voortgang blijft bewaard).",
    "🧹  Comparing titles with the other playlists…":
        "🧹  Titels worden met de andere playlists vergeleken…",
    "🧹  Checking which files are still on disk…":
        "🧹  Controleren welke bestanden nog op de schijf staan…",
    "🧱  Looking for ffmpeg and the AI backends…":
        "🧱  Zoeken naar ffmpeg en de AI-backends…",
    "🧱  Checking what this machine can build…":
        "🧱  Controleren wat deze computer kan bouwen…",
    "🔬  Checking that audio can be decoded…":
        "🔬  Controleren of audio kan worden gedecodeerd…",
    "🎵  Measuring the tempo…":
        "🎵  Tempo meten…",
    "librosa is not installed, so tempo and timbre cannot be measured and similar-track search stays unavailable.\n"
    "\n"
    "Install it, then restart the app:\n"
    "    pip install librosa":
        "librosa is niet geïnstalleerd, dus tempo en timbre kunnen niet worden gemeten en zoeken naar vergelijkbare nummers is niet beschikbaar.\n"
        "\n"
        "Installeer het en start de app opnieuw:\n"
        "    pip install librosa",
    "Nothing on this computer can decode an MP3, so tempo and timbre cannot be measured and similar-track search stays unavailable.\n"
    "\n"
    "Install ffmpeg and make sure it is on PATH (not just next to the app), then restart.":
        "Niets op deze computer kan een MP3 decoderen, dus tempo en timbre kunnen niet worden gemeten en zoeken naar vergelijkbare nummers is niet beschikbaar.\n"
        "\n"
        "Installeer ffmpeg en zorg dat het in het PATH staat (niet alleen naast de app), en start dan opnieuw.",
    "The audio decoder could not read %s, so the analysis would fail for every file. See the log for the error.":
        "De audiodecoder kon %s niet lezen, dus de analyse zou bij elk bestand mislukken. De fout staat in het logboek.",
    "Nothing could be built for these, and nothing will be:":
        "Hiervoor kon niets worden gebouwd, en dat blijft zo:",
    "Caches built for %s — with problems, see the log.":
        "Caches gebouwd voor %s — met problemen, zie het logboek.",
    "Finished for %s, but not everything worked:":
        "Klaar voor %s, maar niet alles is gelukt:",
    "Ran: %s.": "Uitgevoerd: %s.",
    "All caches built for %s.": "Alle caches gebouwd voor %s.",
    "All caches are built for %s.": "Alle caches zijn gebouwd voor %s.",
    "Build all caches — librosa: analyzing %s files…":
        "Alle caches bouwen — librosa: %s bestanden analyseren…",
    "Build all caches — %s…": "Alle caches bouwen — %s…",
    "Build all caches — step %s of %s: %s…": "Alle caches bouwen — stap %s van %s: %s…",
    "🔁 Endless repeat: plays over and over until tapped again or ⏹": "🔁 Eindeloos herhalen: speelt steeds opnieuw tot opnieuw getikt of ⏹",
    "🔁 Own crossover: %s s": "🔁 Eigen overgang: %s s",
    "🎶 Background: steps aside while a title plays, back in the pauses": "🎶 Achtergrond: gaat opzij zolang een titel speelt, terug in de pauzes",
    "↓ Pulls the main music down while it plays": "↓ Zet de hoofdmuziek zachter zolang hij speelt",
    "↓ Pulls the other pads down while it plays": "↓ Zet de andere pads zachter zolang hij speelt",
    "🅂 Stops the other pads when it starts": "🅂 Stopt de andere pads bij het starten",
    "🔇 Starts where the music does and ends where it stops": "🔇 Begint waar de muziek begint en eindigt waar ze stopt",
    "🔉 Plays at %d %% of its level": "🔉 Speelt op %d %% van zijn niveau",
    "⏱ Own fade-out: hard cut": "⏱ Eigen uitfaden: harde stop",
    "⏱ Own fade-out: %s s": "⏱ Eigen uitfaden: %s s",
    "🎶 Only background pads can join the queue.\nTick 🎶 Background in the pad's settings first.":
        "🎶 Alleen achtergrondpads kunnen in de wachtrij.\nVink eerst 🎶 Achtergrond aan in de instellingen van de pad.",
    "🔎 Checking what is already built…": "🔎 Controleren wat al gebouwd is…",
    "Build all caches — %s embeddings…": "Alle caches bouwen — %s-embeddings…",
    "mostly: %s": "meestal: %s",
    "%s: %s file(s) failed": "%s: %s bestand(en) mislukt",
    ", %s cached": ", %s gecachet",
    "%s: %s file(s) skipped — not on disk any more":
        "%s: %s bestand(en) overgeslagen — niet meer op de schijf",
    "Build all caches cancelled during %s — %s done so far (cached).":
        "Alle caches bouwen geannuleerd tijdens %s — %s tot nu toe klaar (gecachet).",
    "🎛  Both — plan and play": "🎛  Beide — plannen en afspelen",
    "The full app: build playlists at home, run them at the tournament.":
        "De volledige app: maak thuis afspeellijsten, speel ze af op het toernooi.",
    "📝  Planner only": "📝  Alleen planner",
    "Build and curate playlists. The tournament floor's playing panel, its timed play / announcements and the 🎛 cartwall stay hidden.":
        "Afspeellijsten bouwen en bijhouden. Het afspeelpaneel voor de toernooivloer, het getimed afspelen / de aankondigingen en de 🎛 Cartwall blijven verborgen.",
    "▶  Player only": "▶  Alleen speler",
    "Run prepared playlists at the venue. Everything that generates or checks a playlist stays hidden.":
        "Voorbereide afspeellijsten in de zaal afspelen. Alles wat een afspeellijst genereert of controleert blijft verborgen.",
    "◧  Beside the playlists — at the head of the ▶ Playing panel":
        "◧  Naast de afspeellijsten — bovenaan het paneel ▶ Afspelen",
    "The player card stands in the left panel, above the timed-play controls.":
        "De spelerkaart staat in het linkerpaneel, boven de bediening voor getimed afspelen.",
    "▤  Above the playlists — one wide strip over the decks":
        "▤  Boven de afspeellijsten — een brede strook over de decks",
    "The same player, laid out along the width above the decks — the shape a DJ desk uses. It shows in ▶ Playing mode.":
        "Dezelfde speler, over de volle breedte boven de decks — de vorm van een DJ-tafel. Hij verschijnt in de modus ▶ Afspelen.",
    "🎬  FFmpeg — Qt's own engine (default)":
        "🎬  FFmpeg — Qt's eigen engine (standaard)",
    "🎬  FFmpeg — Qt's own engine": "🎬  FFmpeg — Qt's eigen engine",
    "🪟  Windows Media Foundation — the OS's own":
        "🪟  Windows Media Foundation — die van het besturingssysteem",
    "🔊  Automatic — whatever this system uses (default)":
        "🔊  Automatisch — wat dit systeem gebruikt (standaard)",
    "☀  Light (default)": "☀  Licht (standaard)",
    "White decks, dark text: the look every colour in the app was picked for.":
        "Witte decks, donkere tekst: het uiterlijk waarvoor elke kleur van de app is gekozen.",
    "🌙  Dark": "🌙  Donker",
    "Platform looks": "Platformlooks",
    "Desk looks": "Tafellooks",
    "Modern looks": "Moderne looks",
    "No preview picture for this theme.":
        "Geen voorbeeldafbeelding voor dit thema.",
    "A look brings its own accent colour — this one is for Light and Dark.":
        "Een look brengt zijn eigen accentkleur mee — deze geldt voor Licht en Donker.",
    "Windows 11 · Light": "Windows 11 · Licht",
    "Fluent: 4 px corners, Segoe UI Variable, the Windows blue and an accent line under the active field.":
        "Fluent: hoeken van 4 px, Segoe UI Variable, het Windows-blauw en een accentlijn onder het actieve veld.",
    "Windows 11 · Dark": "Windows 11 · Donker",
    "Fluent in dark: the Windows 11 dark greys with the light blue accent.":
        "Fluent in donker: de donkergrijze tinten van Windows 11 met het lichtblauwe accent.",
    "macOS · Light": "macOS · Licht",
    "Aqua as of Sonoma: 6 px corners, a solid blue selection with white text and an accent ring around the active field.":
        "Aqua zoals in Sonoma: hoeken van 6 px, een fel blauwe selectie met witte tekst en een accentring rond het actieve veld.",
    "macOS · Dark": "macOS · Donker",
    "Aqua in dark mode: charcoal panes, grey keys, the bright system blue.":
        "Aqua in donkere modus: antraciet vlakken, grijze toetsen, het heldere systeemblauw.",
    "Linux GNOME · Light": "Linux GNOME · Licht",
    "Adwaita: 6 px corners, flat grey buttons without a frame, the GNOME blue.":
        "Adwaita: hoeken van 6 px, platte grijze knoppen zonder rand, het GNOME-blauw.",
    "Linux GNOME · Dark": "Linux GNOME · Donker",
    "Adwaita dark: soft charcoal, flat buttons, the GNOME blue.":
        "Adwaita donker: zacht antraciet, platte knoppen, het GNOME-blauw.",
    "Graphite, keys lit from above like a mixing desk, a pressed key glows blue. Lettering in Bahnschrift.":
        "Grafiet, toetsen van bovenaf verlicht zoals op een mengtafel, een ingedrukte toets licht blauw op. Letter Bahnschrift.",
    "Jet black with metal gradients and orange as the light: harder and higher in contrast, like a hardware controller in a dark hall.":
        "Gitzwart met metalen verlopen en oranje als licht: harder en met meer contrast, zoals een hardwarecontroller in een donkere zaal.",
    "Flat night blue with cyan as the light: whatever is on gets a glowing rim instead of a fill. Rounder corners.":
        "Plat nachtblauw met cyaan als licht: wat aan staat krijgt een gloeiende rand in plaats van een vulling. Rondere hoeken.",
    "The bright desk: brushed aluminium, keys lit from above, orange as the accent. For daylight and bright halls.":
        "De lichte tafel: geborsteld aluminium, toetsen van bovenaf verlicht, oranje als accent. Voor daglicht en lichte zalen.",
    "Graphite": "Grafiet",
    "Calm neutral dark: near-white text on graphite, soft filled buttons with round corners, a clear blue. Easy on the eyes for a long evening.":
        "Rustig neutraal donker: bijna witte tekst op grafiet, zacht gevulde knoppen met ronde hoeken, een helder blauw. Rustig voor de ogen op een lange avond.",
    "Midnight": "Middernacht",
    "Deep navy with a teal accent and pill-shaped buttons: modern and quiet, the text stays crisp against the dark blue.":
        "Diep marineblauw met een petrol accent en pilvormige knoppen: modern en rustig, de tekst blijft scherp tegen het donkerblauw.",
    "Dark with a violet accent: soft filled buttons, warm dark greys, light lavender for links and focus.":
        "Donker met een violet accent: zacht gevulde knoppen, warme donkergrijze tinten, licht lavendel voor links en focus.",
    "Paper": "Papier",
    "Clean and bright: white panes, nearly black text, soft grey buttons with round corners and a strong blue. Crisp in daylight.":
        "Strak en licht: witte vlakken, bijna zwarte tekst, zachte grijze knoppen met ronde hoeken en een krachtig blauw. Scherp bij daglicht.",
    "High contrast · Dark": "Hoog contrast · Donker",
    "Black and white with a yellow accent, 2 px frames and a yellow selection: readable from across the hall and in bright stage light.":
        "Zwart en wit met een geel accent, randen van 2 px en een gele selectie: leesbaar van de andere kant van de zaal en in fel podiumlicht.",
    "High contrast · Light": "Hoog contrast · Licht",
    "Black on white with a deep blue accent and 2 px frames: the most readable light look, also on a weak projector or laptop screen.":
        "Zwart op wit met een diepblauw accent en randen van 2 px: de best leesbare lichte look, ook op een zwakke beamer of laptopscherm.",
    "The same colours put through a lightness flip, so a warning stays red and the ▶ player panel — dark already — is left as it is.":
        "Dezelfde kleuren door een helderheidsomkering gehaald, zodat een waarschuwing rood blijft en het ▶ spelerpaneel — al donker — blijft zoals het is.",
    "  %s  —  pick a colour…": "  %s  —  kies een kleur…",
    "Accent colour": "Accentkleur",
    "  ~%s left": "  ~%s over",
    "(%s errors)": "(%s fouten)",
    ", %s errors": ", %s fouten",
    "%s done — %s %s": "%s klaar — %s %s",
    " (all were already cached)": " (alles stond al in de cache)",
    "%s cancelled — %s %s so far.": "%s geannuleerd — %s %s tot nu toe.",
    "%s failed:\n"
    "%s":
        "%s mislukt:\n"
        "%s",
    "files cached": "bestanden gecachet",
    "tracks measured": "nummers gemeten",
    "tracks probed": "nummers onderzocht",
    "tracks analyzed": "nummers geanalyseerd",
    "All %s files are already cached.\n"
    "\n"
    "Re-analyze the whole library anyway to refresh the measured tempo with the current method?":
        "Alle %s bestanden staan al in de cache.\n"
        "\n"
        "Toch de hele bibliotheek opnieuw analyseren om het gemeten tempo met de huidige methode te vernieuwen?",
    "%s files will be re-analyzed (~%s min, cached afterwards).\n"
    "\n"
    "Run now?":
        "%s bestanden worden opnieuw geanalyseerd (~%s min, daarna gecachet).\n"
        "\n"
        "Nu starten?",
    "%s files need librosa analysis (~%s min, cached afterwards).\n"
    "\n"
    "Run now?":
        "%s bestanden hebben een librosa-analyse nodig (~%s min, daarna gecachet).\n"
        "\n"
        "Nu starten?",
    "Audio analysis started — %s files…":
        "Audioanalyse gestart — %s bestanden…",
    "Analyze Audio (Timbre)": "Audio analyseren (timbre)",
    "Re-analyze All Audio": "Alle audio opnieuw analyseren",
    "Measure the loudness of the whole library (%s tracks)?\n"
    "\n"
    "Already-measured tracks are skipped — only new ones are\n"
    "decoded (≈1 s each). You can cancel anytime; results so far\n"
    "are kept.":
        "De luidheid van de hele bibliotheek meten (%s nummers)?\n"
        "\n"
        "Al gemeten nummers worden overgeslagen — alleen nieuwe\n"
        "worden gedecodeerd (≈1 s per nummer). Je kunt altijd annuleren;\n"
        "de resultaten tot dan blijven bewaard.",
    "Probe the silent stretches of the whole library (%s tracks, %s not probed yet)?\n"
    "\n"
    "Already-probed tracks are skipped — only new ones are\n"
    "decoded (≈0.3 s each). You can cancel anytime; results so far\n"
    "are kept.":
        "De stille stukken van de hele bibliotheek onderzoeken (%s nummers, %s nog niet onderzocht)?\n"
        "\n"
        "Al onderzochte nummers worden overgeslagen — alleen nieuwe\n"
        "worden gedecodeerd (≈0,3 s per nummer). Je kunt altijd annuleren;\n"
        "de resultaten tot dan blijven bewaard.",
    "All %s tracks already have a measured vocal share.":
        "Alle %s nummers hebben al een gemeten zangaandeel.",
    "Separate the vocals of %s not-yet-measured tracks (~%s min)?\n"
    "\n"
    "Demucs actually extracts the singing from each track — slow\n"
    "(~7 s per track) but far more reliable than the heuristics.\n"
    "You can cancel anytime; results so far are kept.":
        "De zang van %s nog niet gemeten nummers scheiden (~%s min)?\n"
        "\n"
        "Demucs haalt de zang echt uit elk nummer — traag\n"
        "(~7 s per nummer) maar veel betrouwbaarder dan de heuristieken.\n"
        "Je kunt altijd annuleren; de resultaten tot dan blijven bewaard.",
    "Detect the highlights of every Paso Doble in the library (%s tracks)?\n"
    "\n"
    "Already-analyzed tracks are skipped — only new ones are\n"
    "decoded (a few seconds each). You can cancel anytime;\n"
    "results so far are kept.":
        "De hoogtepunten van elke Paso Doble in de bibliotheek detecteren (%s nummers)?\n"
        "\n"
        "Al geanalyseerde nummers worden overgeslagen — alleen nieuwe\n"
        "worden gedecodeerd (een paar seconden per nummer). Je kunt altijd annuleren;\n"
        "de resultaten tot dan blijven bewaard.",
    "Fresh mix:": "Mix van nieuwe:",
    "Set clock to": "Klok zetten op",
    "Draw tracks from": "Nummers kiezen uit",
    "Songs needed for:": "Nummers nodig voor:",
    "What to build": "Wat er gemaakt wordt",
    "Round Strategy": "Rondestrategie",
    "Middle of the round": "Midden van de ronde",
    "Lower — T%s": "Laag — T%s",
    "Middle — T%s": "Midden — T%s",
    "Upper — T%s": "Hoog — T%s",
    "Please wait": "Even geduld",
    "Failed.": "Mislukt.",
    "Add a page": "Pagina toevoegen",
    "Next page": "Volgende pagina",
    "Previous page": "Vorige pagina",
    "Keep all": "Alles behouden",
    "Keep both": "Beide behouden",
    "Replace all": "Alles vervangen",
    "Keep it": "Behouden",
    "🔈 Music volume": "🔈 Muziekvolume",
    "Keep existing": "Bestaande behouden",
    "No key": "Geen toets",
    "Print / Export": "Afdrukken / Exporteren",
    "USB export": "USB-export",
    "Duplicate titles": "Dubbele titels",
    "Possible duplicate": "Mogelijk dubbel",
    "Check duplicates": "Op dubbelen controleren",
    "Pad settings": "Padinstellingen",
    "Clear this pad": "Deze pad leegmaken",
    "Columns in the library": "Kolommen in de bibliotheek",
    "Columns in the track list": "Kolommen in de nummerlijst",
    "Open wishlists": "Open wensenlijsten",
    "Analyze PD highlights": "PD-hoogtepunten analyseren",
    "Vocal + instr.": "Zang + instr.",
    "Use Timbre Similarity": "Timbre-overeenkomst gebruiken",
    "Load models": "Modellen laden",
    "Copy to clipboard": "Naar het klembord kopiëren",
    "Press the keys you want": "Druk op de gewenste toetsen",
    "Click, then press the key that should do it": "Klik en druk dan op de toets die het moet doen",
    "Restore slot defaults": "Standaardtoetsen herstellen",
    "Back to %s…%s, leaving the pad keys alone":
        "Terug naar %s…%s, de padtoetsen blijven ongemoeid",
    "\n"
    "Key: %s":
        "\n"
        "Toets: %s",
    "\n"
    "⚠️ File not found":
        "\n"
        "⚠️ Bestand niet gevonden",
    "Remove this page": "Deze pagina verwijderen",
    "Remove this competition": "Deze wedstrijd verwijderen",
    "Save all playlists": "Alle afspeellijsten opslaan",
    "Save tournament day": "Toernooidag opslaan",
    "Clear all tournament-day playlists":
        "Alle afspeellijsten van de toernooidag leegmaken",
    "All dances": "Alle dansen",
    "All classes": "Alle klassen",
    "All categories": "Alle categorieën",
    "Added: all": "Toegevoegd: alle",
    "Plays: all": "Gespeeld: alle",
    "Parse schedule": "Tijdschema inlezen",
    "Filter by the instrumental tag": "Filteren op het instrumentaal-kenmerk",
    "Short dance names  (LW, SB)": "Korte dansnamen  (LW, SB)",
    "Date only (no hour)": "Alleen datum (geen tijd)",
    "🔢  Numbers (place in the list)": "🔢  Nummers (plaats in de lijst)",
    "Auto re-roll round on strategy change":
        "Ronde opnieuw loten bij strategiewissel",
    "Re-analyze tracks that already have highlights":
        "Nummers met bestaande hoogtepunten opnieuw analyseren",
    "An .m3u playlist file": "Een .m3u-afspeellijstbestand",
    "Focused playlist (current deck)": "Actieve afspeellijst (huidige deck)",
    "Number of titles in this wishlist": "Aantal titels in deze wensenlijst",
    "Own looks": "Eigen looks",
    "none yet — ＋ New look…": "nog geen — ＋ Nieuwe look…",
    "＋  New look…": "＋  Nieuwe look…",
    "A look of your own, starting as a copy of the selected one.":
        "Een eigen look, eerst een kopie van de geselecteerde.",
    "✎  Edit…": "✎  Bewerken…",
    "🗑  Delete": "🗑  Verwijderen",
    "Import…": "Importeren…",
    "Add a look someone exported.":
        "Een look toevoegen die iemand heeft geëxporteerd.",
    "Export…": "Exporteren…",
    "Save the selected look of your own as a file, to pass it on.":
        "De geselecteerde eigen look als bestand opslaan, om hem door te geven.",
    "A look of your own, kept on this computer. ✎ Edit changes it, Export passes it on.":
        "Een eigen look, bewaard op deze computer. ✎ Bewerken wijzigt hem, Exporteren geeft hem door.",
    "%s (own)": "%s (eigen)",
    "Look not saved": "Look niet opgeslagen",
    "The looks file could not be written. The log names the reason.":
        "Het looksbestand kon niet worden geschreven. Het logboek noemt de reden.",
    "Delete look": "Look verwijderen",
    "Delete the look “%s”? This cannot be undone; an exported file of it stays.":
        "De look „%s” verwijderen? Dit kan niet ongedaan worden gemaakt; een geëxporteerd bestand ervan blijft bestaan.",
    "Import a look": "Een look importeren",
    "Look not imported": "Look niet geïmporteerd",
    "This file holds no look the app can use:\n"
    "%s":
        "Dit bestand bevat geen look die de app kan gebruiken:\n"
        "%s",
    "Export the look": "De look exporteren",
    "Look not exported": "Look niet geëxporteerd",
    "The file could not be written:\n"
    "%s":
        "Het bestand kon niet worden geschreven:\n"
        "%s",
    "🎨  Edit look": "🎨  Look bewerken",
    "Family: %s. The details it shares with the built-in looks of that group stay: faders, checkboxes, headers.":
        "Familie: %s. Wat hij deelt met de ingebouwde looks van die groep blijft: faders, selectievakjes, kopregels.",
    "Grounds": "Vlakken",
    "Window": "Venster",
    "The ground of the main window and the dialogs.":
        "De achtergrond van het hoofdvenster en de dialogen.",
    "Lists and fields": "Lijsten en velden",
    "Tables, lists and text fields.": "Tabellen, lijsten en tekstvelden.",
    "Every other row": "Elke tweede rij",
    "The second row colour of a table.": "De tweede rijkleur van een tabel.",
    "Headers": "Kopregels",
    "Table headers and the menu bar.": "Tabelkoppen en de menubalk.",
    "The ground of a tooltip.": "De achtergrond van een tooltip.",
    "Buttons": "Knoppen",
    "Button face": "Knopvlak",
    "A button at rest.": "Een knop in rust.",
    "Under the mouse": "Onder de muis",
    "A button the mouse is over.": "Een knop waar de muis boven hangt.",
    "Pressed": "Ingedrukt",
    "A button held down.": "Een ingedrukt gehouden knop.",
    "Light from above": "Licht van boven",
    "Set, a button fades from this colour down to its face, like a key on a mixing desk. Off, the face is flat.":
        "Aan: een knop verloopt van deze kleur omlaag naar zijn vlak, zoals een toets op een mengtafel. Uit: het vlak is egaal.",
    "Header light from above": "Kopregellicht van boven",
    "The same fade for the table headers and the deck title strips.":
        "Hetzelfde verloop voor de tabelkoppen en de titelbalken van de decks.",
    "Lines": "Lijnen",
    "Hairlines": "Haarlijnen",
    "Frames, the table grid and separators.":
        "Kaders, het tabelraster en scheidingslijnen.",
    "Outlines": "Omtrekken",
    "A control's frame and the scrollbar handle.":
        "Het kader van een bedieningselement en de greep van de schuifbalk.",
    "All ordinary text.": "Alle gewone tekst.",
    "Dim text": "Vage tekst",
    "Disabled text, placeholders and side notes.":
        "Uitgeschakelde tekst, plaatshouders en kanttekeningen.",
    "The default button and a switched-on toggle.":
        "De standaardknop en een ingeschakelde schakelaar.",
    "Text on the accent": "Tekst op het accent",
    "The caption on an accent fill.": "Het opschrift op een accentvlak.",
    "Accent as text": "Accent als tekst",
    "Links, focus rings and the round bands' lettering.":
        "Links, focusringen en de letters van de rondebanden.",
    "Selection": "Selectie",
    "Selected row": "Geselecteerde rij",
    "The band of the selected row.": "De band van de geselecteerde rij.",
    "Text on the selection": "Tekst op de selectie",
    "The text in that band.": "De tekst in die band.",
    "Fade": "Verloop",
    "off": "uit",
    "Shape and lettering": "Vorm en letter",
    "Corners:": "Hoeken:",
    "Buttons:": "Knoppen:",
    "Tabs:": "Tabbladen:",
    "Font:": "Lettertype:",
    "Outlined": "Omlijnd",
    "Flat, no frame": "Plat, zonder kader",
    "Desk key, lit from above": "Tafeltoets, van boven verlicht",
    "Dark, glowing rim when on": "Donker, gloeiende rand als hij aan staat",
    "Soft filled": "Zacht gevuld",
    "Pill, fully rounded": "Pil, helemaal afgerond",
    "2 px frame, high contrast": "Kader van 2 px, hoog contrast",
    "Underlined": "Onderstreept",
    "Segmented": "Gesegmenteerd",
    "Desk keys": "Tafeltoetsen",
    "Pills": "Pillen",
    "Ring around the field": "Ring rond het veld",
    "Line under the field": "Lijn onder het veld",
    "Saved looks are kept on this computer. The app takes a changed look on its next start.":
        "Opgeslagen looks blijven op deze computer. De app neemt een gewijzigde look over bij de volgende start.",
    "⚠ Hard to read:": "⚠ Moeilijk leesbaar:",
    "✓ Every text reads clearly against its ground.":
        "✓ Elke tekst steekt duidelijk af tegen zijn achtergrond.",
    "%s: %.1f : 1, should be at least %.1f":
        "%s: %.1f : 1, zou minstens %.1f moeten zijn",
    "Text on lists": "Tekst op lijsten",
    "Text on every other row": "Tekst op elke tweede rij",
    "Text on the window": "Tekst op het venster",
    "Text on buttons": "Tekst op knoppen",
    "Dim text on lists": "Vage tekst op lijsten",
    "Playing": "Afspelen",
    "Group": "Groep",
    "Button": "Knop",
    "Switched on": "Ingeschakeld",
    "Disabled": "Uitgeschakeld",
    "Search…": "Zoeken…",
    "Ticked": "Aangevinkt",
    "Dim text: a hint, a placeholder.":
        "Vage tekst: een hint, een plaatshouder.",
    "Welcome to DanceSport Planner & Player":
        "Welkom bij DanceSport Planner & Player",
    "AI Song Suggestions": "AI-suggesties voor nummers",
    "Previous session crashed": "Vorige sessie is vastgelopen",
    "Previous session logged an error": "Vorige sessie heeft een fout gelogd",
    "⚠  Last session hit an error it did not handle; the app may have kept running.\n"
    "\n"
    "The error is under 'Show Details…' (it is overwritten on every start).":
        "⚠  De vorige sessie had een onafgehandelde fout; de app is misschien gewoon doorgegaan.\n"
        "\n"
        "De fout staat onder 'Details weergeven…' (die wordt bij elke start overschreven).",
    "Settings — app mode, library paths & analysis":
        "Instellingen — modus, bibliotheekpaden en analyse",
    "Settings — library paths, global search & analysis":
        "Instellingen — bibliotheekpaden, globaal zoeken en analyse",
    "⌨  Keyboard shortcuts  (F1)": "⌨  Sneltoetsen  (F1)",
    "⛶  Fullscreen  (F11)": "⛶  Volledig scherm  (F11)",
    "⛶  Exit Fullscreen  (F11)": "⛶  Volledig scherm verlaten  (F11)",
    "⛶  Fullscreen clock:":
        "⛶  Klok op volledig scherm:",
    "Date and time (Sat, 10.10.2026 20:45:12)":
        "Datum en tijd (Za, 10.10.2026 20:45:12)",
    "Only the time (20:45:12)":
        "Alleen de tijd (20:45:12)",
    "Shortcuts (F1), manual and about this app":
        "Sneltoetsen (F1), handleiding en over deze app",
    "📖  Manual": "📖  Handleiding",
    "ℹ  About…": "ℹ  Over…",
    "About": "Over",
    "Closing": "Afsluiten",
    "🔉 Fading out the music…\nThe app closes in a moment.":
        "🔉 De muziek wordt uitgefaded…\nDe app sluit zo meteen.",
    "Music is playing": "Er speelt muziek",
    "Music is playing. Quit anyway and stop it?":
        "Er speelt muziek. Toch afsluiten en de muziek stoppen?",
    "Author": "Auteur",
    "License": "Licentie",
    "App icon": "App-pictogram",
    "Icons": "Pictogrammen",
    "Voices": "Stemmen",
    "AI-generated, non-commercial use":
        "AI-gegenereerd, alleen niet-commercieel gebruik",
    "Libraries": "Bibliotheken",
    "Word lists: %s": "Woordenlijsten: %s",
    "all licences": "alle licenties",
    "Which library should this index cover?":
        "Welke bibliotheek moet deze index omvatten?",
    "What should be exported?": "Wat moet er in het zaalpakket?",
    "Settings saved.": "Instellingen opgeslagen.",
    "Database cleanup done.": "Database opgeruimd.",
    "Loading library…": "Bibliotheek laden…",
    "Loading music library…": "Muziekbibliotheek laden…",
    "Library: loading…": "Bibliotheek: laden…",
    "Generating playlist…": "Afspeellijst maken…",
    "Matching against your library…": "Vergelijken met je bibliotheek…",
    "Dance music for kids from the last 18 months": "Dansmuziek voor kinderen uit de laatste 18 maanden",
    "🤖  The model is thinking": "🤖  Het model denkt na",
    "Asking the model…": "Het model vragen…",
    "Asking the model for a playlist…":
        "Het model om een afspeellijst vragen…",
    "Fetching the model list…": "Modellenlijst ophalen…",
    "Cancelling…": "Annuleren…",
    "Analysis failed.": "Analyse mislukt.",
    "AI playlist failed.": "AI-afspeellijst mislukt.",
    "AI playlist: nothing usable.": "AI-afspeellijst: niets bruikbaars.",
    "Practice failed.": "Oefenen mislukt.",
    "Practice: no matching tracks.": "Oefenen: geen passende nummers.",
    "Global index failed.": "Globale index mislukt.",
    "Similar-track analysis failed.":
        "Analyse van vergelijkbare nummers mislukt.",
    "Repository scan cancelled.": "Doorzoeken van de repository geannuleerd.",
    "Import: no tracks detected": "Import: geen nummers herkend",
    "No parseable suggestions returned.":
        "Geen bruikbare suggesties ontvangen.",
    "Could not fetch models (using fallback list).":
        "Modellen konden niet worden opgehaald (reservelijst wordt gebruikt).",
    "Load the music library first.": "Laad eerst de muziekbibliotheek.",
    "Nothing to export — all playlists are empty.":
        "Niets te exporteren — alle afspeellijsten zijn leeg.",
    "Nothing to save — all playlists are empty.":
        "Niets op te slaan — alle afspeellijsten zijn leeg.",
    "Nothing to save — the day decks are empty.":
        "Niets op te slaan — de dagdecks zijn leeg.",
    "Nothing to save yet.": "Nog niets op te slaan.",
    "Nothing to undo yet": "Nog niets ongedaan te maken",
    "Nothing to redo": "Niets opnieuw te doen",
    "Undo: %s\n"
    "%s step(s) available  ·  Ctrl+Z":
        "Ongedaan maken: %s\n"
        "%s stap(pen) beschikbaar  ·  Ctrl+Z",
    "Redo: %s\n"
    "%s step(s) available  ·  Ctrl+Y":
        "Opnieuw: %s\n"
        "%s stap(pen) beschikbaar  ·  Ctrl+Y",
    "↶  Undo — %s": "↶  Ongedaan maken — %s",
    "↷  Redo — %s": "↷  Opnieuw — %s",
    "restored %s": "%s hersteld",
    "removed %s": "%s verwijderd",
    "replaced %s → %s": "%s vervangen → %s",
    "moved %s": "%s verplaatst",
    "playlist rename": "afspeellijst hernoemd",
    "deck layout change": "deckindeling gewijzigd",
    "view / settings change": "weergave / instellingen gewijzigd",
    "“%s” and “%s”": "„%s” en „%s”",
    "%s tracks (“%s”, “%s”, …)": "%s nummers („%s”, „%s”, …)",
    "No files added yet.": "Nog geen bestanden toegevoegd.",
    "No song selected": "Geen nummer geselecteerd",
    "No playing row found.": "Geen spelende rij gevonden.",
    "No dances for this class.": "Geen dansen voor deze klasse.",
    "No similar tracks found.": "Geen vergelijkbare nummers gevonden.",
    "No similar tracks found for that file.":
        "Geen vergelijkbare nummers gevonden voor dat bestand.",
    "No reference playlist yet.": "Nog geen referentie-afspeellijst.",
    "No auto-advance pause is running to extend.":
        "Er loopt geen auto-door-pauze die verlengd kan worden.",
    "The cartwall's page, cursor and volume keys are on the ⌨  Desk keys tab.":
        "De pagina-, cursor- en volumetoetsen van de Cartwall staan op het tabblad ⌨  Bedieningstoetsen.",
    "This wall has no pads yet.": "Deze Cartwall heeft nog geen pads.",
    "Your wishlist is empty — add tracks to a wishlist first.":
        "Je wensenlijst is leeg — voeg eerst nummers toe aan een wensenlijst.",
    "Saved — it takes effect the next time you start the app.":
        "Opgeslagen — het werkt de volgende keer dat je de app start.",
    "Then restart the app — nothing else to configure.":
        "Start de app daarna opnieuw — verder hoef je niets in te stellen.",
    "ffmpeg not found": "ffmpeg niet gevonden",
    "In a terminal:":
        "In een terminal:",
    "…no Homebrew yet? That line first:":
        "…nog geen Homebrew? Eerst deze regel:",
    "…or with Homebrew, on any distro:":
        "…of met Homebrew, op elke distributie:",
    "…or download a build from <a href='https://www.gyan.dev/ffmpeg/builds/'>gyan.dev/ffmpeg/builds</a> and drop <code>ffmpeg.exe</code> into this app's folder.":
        "…of download een build van <a href='https://www.gyan.dev/ffmpeg/builds/'>gyan.dev/ffmpeg/builds</a> en zet <code>ffmpeg.exe</code> in de map van deze app.",
    "(multimedia unavailable)": "(multimedia niet beschikbaar)",
    "Play a title first — then TSO sets its heat tempo.":
        "Speel eerst een titel af — dan zet TSO het tempo van de heat.",
    "This title has no detected tempo — can't equalize.":
        "Voor deze titel is geen tempo herkend — gelijktrekken niet mogelijk.",
    "The fader can't reach that tempo for this title.":
        "De fader haalt dat tempo voor deze titel niet.",
    "Preview player disabled — re-enable it in ⚙ Settings.":
        "Voorbeeldspeler uitgeschakeld — zet hem weer aan in ⚙ Instellingen.",
    "Pick a playlist again to choose a different track":
        "Kies opnieuw een afspeellijst om een ander nummer te nemen",
    "Pick “Replace…” again to choose a different track":
        "Kies opnieuw „Vervangen…” om een ander nummer te nemen",
    "%s: strategy set to %s — ↺ a song or dance to apply":
        "%s: strategie ingesteld op %s — ↺ op een nummer of dans past hem toe",
    "%s: %s · %s — ↺ a song or dance to apply":
        "%s: %s · %s — ↺ op een nummer of dans past hem toe",
    "↻ %s re-rolled — %s": "↻ %s opnieuw geloot — %s",
    "↻ %s re-rolled — %s · %s": "↻ %s opnieuw geloot — %s · %s",
    "Re-roll failed: %s": "Opnieuw loten mislukt: %s",
    "this comp": "deze wedstrijd",
    "all playlists": "alle afspeellijsten",
    "Listen to this track": "Naar dit nummer luisteren",
    "Play / stop this track": "Dit nummer afspelen / stoppen",
    "Play / stop this file": "Dit bestand afspelen / stoppen",
    "Play / stop the base track these results are based on":
        "Het basisnummer van deze resultaten afspelen / stoppen",
    "Listen to this pad while you set its level":
        "Naar deze pad luisteren terwijl je het niveau instelt",
    "Jump back to the start (0:00) of this track":
        "Terug naar het begin (0:00) van dit nummer",
    "Click to collapse / expand": "Klik om in / uit te klappen",
    "Click to focus · right-click or double-click to rename":
        "Klik om te activeren · rechtsklik of dubbelklik om te hernoemen",
    "Double-click to rename this page":
        "Dubbelklik om deze pagina te hernoemen",
    "Double-click to type a value": "Dubbelklik om een waarde in te typen",
    "Drag here to move": "Hier slepen om te verplaatsen",
    "Drag here to move the preview player":
        "Hier slepen om de voorbeeldspeler te verplaatsen",
    "Unfold this playlist": "Deze afspeellijst uitklappen",
    "Fold the library pane to its header":
        "Het bibliotheekpaneel tot de kopregel inklappen",
    "%s — folded.  Click to unfold.":
        "%s — ingeklapt.  Klik om uit te klappen.",
    "%s — folded.  Click to open.": "%s — ingeklapt.  Klik om te openen.",
    "Open the %s panel.": "Het paneel %s openen.",
    "Compact the %s panel to its header tab —\n"
    "click the tab (or this arrow) to open it again.":
        "Het paneel %s inklappen tot zijn koptab —\n"
        "klik op de tab (of deze pijl) om het weer te openen.",
    "Close the preview and stop playback  (Ctrl+X / Esc)":
        "Voorbeeld sluiten en afspelen stoppen  (Ctrl+X / Esc)",
    "Close the tournament day — clears all 📅 day decks":
        "De toernooidag sluiten — leegt alle 📅 dagdecks",
    "Back to this slot's default key":
        "Terug naar de standaardtoets van deze plek",
    "Export or import this wall": "Deze Cartwall exporteren of importeren",
    "🔉  Duck to:": "🔉  Dempen naar:",
    "How loud everything stays while 🔉 Duck is pressed on the player\ncard, the mini player or the presenter screen: low enough to talk\nover, loud enough to keep the floor moving. 0 % is silence.":
        "Hoe luid alles blijft terwijl 🔉 Dempen is ingedrukt op de spelerkaart,\nde minispeler of het presentatiescherm: zacht genoeg om eroverheen te\npraten, luid genoeg om de vloer te laten dansen. 0 % is stilte.",
    "🎵  When the main player starts a title:":
        "🎵  Als de hoofdspeler een nummer start:",
    "<b>🎛 Cartwall</b> — what the pads do to the music, and what every pad follows unless it was given its own.":
        "<b>🎛 Cartwall</b> — wat de pads met de muziek doen, en wat elke pad volgt tenzij hij een eigen instelling heeft.",
    "🎛  All pads":
        "🎛  Alle pads",
    "🎶  Pads set to 🎶 Background":
        "🎶  Pads op 🎶 Achtergrond",
    "Tapped again or ⏹, a background pad fades out like every other pad (⏱ above).":
        "Opnieuw aangetikt of met ⏹ fadet een achtergrondpad uit zoals elk ander pad (⏱ hierboven).",
    "⏱  Tapped again or ⏹ — fade the pad out over:":
        "⏱  Opnieuw aangetikt of ⏹ — pad uitfaden in:",
    "How long a pad takes to let go when it is tapped again or ⏹\nstops the wall. A pad can override this in its own settings.":
        "Hoe lang een pad nodig heeft om los te laten als hij opnieuw wordt aangetikt of ⏹\nde cartwall stopt. Een pad kan dit in zijn eigen instellingen overschrijven.",
    "🔉  Ticking 🎶 Background sets the pad's volume to:":
        "🔉  🎶 Achtergrond aanvinken zet het volume van de pad op:",
    "A bed at full volume is as loud as the dance music it fills in\nfor. Pads already set to 🎶 Background keep their own volume.":
        "Een achtergrond op vol volume is even luid als de dansmuziek\nwaarvan hij de pauze vult. Pads die al 🎶 Achtergrond zijn, houden hun volume.",
    "▶  When fired — fade the pad in over:":
        "▶  Bij afvuren — pad infaden in:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to come\nup from silence when it is fired. 0 s starts it at full volume.":
        "Hoe lang een 🎛 cartwall-pad met 🎶 Achtergrond nodig heeft om\nbij afvuren uit de stilte op te komen. 0 s start hem op vol volume.",
    "🌙  …fading the pad out over:":
        "🌙  …pad daarbij uitfaden in:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to go\nsilent once a title starts.":
        "Hoe lang een 🎛 cartwall-pad met 🎶 Achtergrond nodig heeft om\nstil te worden zodra een nummer start.",
    "⏳  When the main player stops — wait:":
        "⏳  Als de hoofdspeler stopt — wachten:",
    "How long the main player has to stay stopped before a 🎛 cartwall\npad set to 🎶 Background fades back in.\n\nBetween two titles the deck stops for a moment. Without a wait,\nthe bed would swell up in every such gap and dip again as soon as\nthe next title starts. A title starting during the wait keeps the\nbed down.\n\nThere is no wait when a title starts: the bed gets out of the way\nat once, so it never plays over the first notes.\n\n0 s brings it back the moment the music stops, gaps included.\nStandard 0.3 s; much longer feels as if the bed lags behind.":
        "Hoe lang de hoofdspeler gestopt moet zijn voordat een 🎛 cartwall-pad\nmet 🎶 Achtergrond weer infadet.\n\nTussen twee nummers stopt het deck even. Zonder wachttijd zou de\nachtergrond in elk zo'n gat opzwellen en bij het volgende nummer\nmeteen weer wegzakken. Start er tijdens het wachten een nummer, dan\nblijft de achtergrond weg.\n\nBij de start van een nummer is er geen wachttijd: de achtergrond\nmaakt meteen plaats en speelt nooit over de eerste noten.\n\n0 s brengt hem terug zodra de muziek stopt, ook in de gaten.\nStandaard 0,3 s; veel langer voelt alsof de achtergrond achterloopt.",
    "🌅  …then fade the pad back in over:":
        "🌅  …dan pad weer infaden in:",
    "How long a 🎛 cartwall pad set to 🎶 Background takes to come\nback up to its full volume once the music stops.":
        "Hoe lang een 🎛 cartwall-pad met 🎶 Achtergrond nodig heeft om\nweer op vol volume te komen als de muziek stopt.",
    "🖌  Default wall colour:":
        "🖌  Standaardkleur van de cartwall:",
    "The wall's default colour: every pad without a colour of its own\n(🎨 Colour ▸ Wall default) shows it. A pad given its own keeps it.":
        "De standaardkleur van de cartwall: elke pad zonder eigen kleur\n(🎨 Kleur ▸ Standaard van de cartwall) toont hem. Een pad met een eigen kleur houdt die.",
    "Mute and keep playing":
        "Dempen en door laten spelen",
    "Pause":
        "Pauzeren",
    "What a 🎛 cartwall pad set to 🎶 Background does once the music\nstarts.\n\nMute and keep playing: it runs on silently under the title and\nfades back in when the music stops.\nPause: it holds where it was and carries on from there when\nthe music stops.":
        "Wat een 🎛 cartwall-pad met 🎶 Achtergrond doet zodra de muziek\nstart.\n\nDempen en door laten spelen: het speelt stil door onder het nummer en\nfaadt weer in als de muziek stopt.\nPauzeren: het blijft staan waar het was en speelt van daar verder\nals de muziek stopt.",
    "🎶  Background: pause while a title plays":
        "🎶  Achtergrond: pauzeren zolang een titel speelt",
    "The other way round from 🔈: a title starting on the main\nplayer pauses this pad, and it carries on from where it was\nwhen the music stops.\n(⚙ Settings → 🎛 Cartwall → 🎶 Background pads)":
        "Andersom dan 🔈: start er een nummer op de hoofdspeler, dan\npauzeert deze pad en speelt hij verder waar hij was\nals de muziek stopt.\n(⚙ Instellingen → 🎛 Cartwall → 🎶 Achtergrondpads)",
    "🔈  While a pad plays, the main music ducks to:":
        "🔈  Terwijl een pad speelt, dempt de hoofdmuziek naar:",
    "How loud the music stays while a 🎛 cartwall pad set to 🔈 pull\nthe music down plays, in percent of its volume like 🔉 Duck to.\n10 % is about −20 dB: a fanfare cuts through. 30 % (about −10 dB)\nonly sits the music back. 0 % is silence.":
        "Hoe luid de muziek blijft terwijl een 🎛 cartwall-pad met 🔈 muziek\ndempen speelt, in procent van haar volume zoals bij 🔉 Dempen naar.\n10 % is ongeveer −20 dB: een fanfare komt erdoor. 30 % (ongeveer −10 dB)\nzet de muziek alleen een stap terug. 0 % is stilte.",
    "A duck, here or a pad's on the 🎛 Cartwall tab, is a percentage of the music's volume, not of its loudness: 50 % ≈ −6 dB, 30 % ≈ −10 dB (sounds about half as loud), 20 % ≈ −14 dB, 10 % ≈ −20 dB.":
        "Een demping, hier of die van een pad op het tabblad 🎛 Cartwall, is een percentage van het volume van de muziek, niet van de luidheid: 50 % ≈ −6 dB, 30 % ≈ −10 dB (klinkt ongeveer half zo luid), 20 % ≈ −14 dB, 10 % ≈ −20 dB.",
    "↩  Fade in at a time marker over:":
        "↩  Infaden bij een tijdmarkering over:",
    "A title picked up at its ↩ time marker lands in the middle of the\n"
    "music, so the big player brings it up over these seconds. A Paso\n"
    "Doble always starts abruptly: the couples stand and go on the beat.\n"
    "0 = off.":
        "Een nummer dat bij zijn ↩ tijdmarkering verdergaat, valt midden in de\nmuziek, dus brengt de grote speler het over deze seconden omhoog. Een\nPaso Doble start altijd abrupt: de paren staan klaar en gaan op de tel.\n0 = uit.",
    "🌅  Fade each title in over:":
        "🌅  Elk nummer laten infaden over:",
    "The big player starts every title at silence and brings it up\nover these seconds of music. Not a title a 🔀 crossfade brings in,\nwhich has its own ramp. Couples start on the first downbeat, so\nleave it off for a competition. 0 = off.":
        "De grote speler start elk nummer in stilte en brengt het\nomhoog over deze seconden muziek. Niet een nummer dat een\n🔀 crossfade binnenhaalt, die heeft een eigen ramp. Paren\nbeginnen op de eerste tel, dus laat het uit bij een wedstrijd.\n0 = uit.",
    "⏩  Start each title this far in:":
        "⏩  Elk nummer zo ver erin starten:",
    "The big player skips the first seconds of every title. They do\nnot count against the play length. A title picked up where it\nwas left starts there instead, and a silent intro is still\nskipped on top. Cuts the same seconds from every title. 0 = off.":
        "De grote speler slaat de eerste seconden van elk nummer over.\nZe tellen niet mee voor de speelduur. Een nummer dat wordt\nhervat waar het bleef, start daar, en een stil intro wordt\ndaarbovenop overgeslagen. Knipt bij elk nummer dezelfde\nseconden weg. 0 = uit.",
    "Reset the tempo to ±0 % (or double-click the fader)":
        "Tempo terugzetten op ±0 % (of dubbelklik op de fader)",
    "Volume adjustment of this track by Equalize volume (R128)":
        "Volumeaanpassing van dit nummer door Volume gelijktrekken (R128)",
    "When the library first saw the file (the date it was imported)":
        "Wanneer de bibliotheek het bestand voor het eerst zag (de importdatum)",
    "When the file was created on disk (a copied file gets a new creation time)":
        "Wanneer het bestand op schijf is aangemaakt (een gekopieerd bestand krijgt een nieuwe aanmaakdatum)",
    "When the file was last written, tag edits included":
        "Wanneer het bestand voor het laatst is geschreven, inclusief tagwijzigingen",
    "Year from the MP3 tag; the file name only when the tag has none":
        "Jaar uit de MP3-tag; de bestandsnaam alleen als de tag geen jaar heeft",
    "Created": "Aangemaakt",
    "Modified": "Gewijzigd",
    "Replace via the similar-tracks picker":
        "Vervangen via de keuze van vergelijkbare nummers",
    "Put the shipped rule set back.":
        "Het meegeleverde reglement terugzetten.",
    "Put the whole transcript on the clipboard.":
        "Het hele gesprek naar het klembord kopiëren.",
    "Pick a length or type one: m:ss, seconds, or 'full'":
        "Kies een lengte of typ er een: m:ss, seconden of 'volledig'",
    "%s — its own length":
        "%s — eigen lengte",
    "This dance has its own play length in the 🏆 tournament set\n(⚙ Settings → 🎛 Playsets). − / + and typing change it there.":
        "Deze dans heeft een eigen speellengte in de 🏆 toernooiset\n(⚙ Instellingen → 🎛 Speelsets). − / + en typen wijzigen hem daar.",
    "<b>⏱ Per dance</b> — a dance given a length of its own is cut there instead, as long as a list plays this set's length and is not on ⏭ Auto with no pause. The ▶ Playing panel names the dance under its length.":
        "<b>⏱ Per dans</b> — een dans met een eigen lengte wordt daar afgekapt, zolang een lijst de lengte van deze set speelt en niet zonder pauze op ⏭ Auto loopt. Het ▶ Afspeelpaneel noemt de dans onder zijn lengte.",
    "— the set's length":
        "— de lengte van de set",
    "<b>💃 Per dance</b> — pick a dance: its length, its rounds, its pitch target and its relaxed top tempo. The list names what differs from the default.":
        "<b>💃 Per dans</b> — kies een dans: zijn lengte, zijn rondes, zijn doelmaatslag en zijn gezellige toptempo. De lijst noemt wat afwijkt van de standaard.",
    "🎉 Party dances":
        "🎉 Feestdansen",
    "⏱  Length:":
        "⏱  Lengte:",
    "🎚  Pitch to:":
        "🎚  Trekken naar:",
    "🛋  Top tempo:":
        "🛋  Toptempo:",
    "<b>⏱ Per round</b> — the lengths of one kind of round, every heat of it alike, on top of the per-dance ones. Left on “— the dance's length”, a dance runs its per-dance length in that round. One setting covers every intermediate round.":
        "<b>⏱ Per ronde</b> — de lengtes van één soort ronde, in elke heat ervan gelijk, bovenop die per dans. Op „— de lengte van de dans” gelaten, loopt een dans in die ronde op zijn lengte per dans. Eén instelling geldt voor elke tussenronde.",
    "after highlight %d":
        "na hoogtepunt %d",
    "Full, or stop after a highlight — the same as 🐂 Paso Doble: stop after highlight above.":
        "Volledig, of stoppen na een hoogtepunt — hetzelfde als 🐂 Paso Doble: stop na hoogtepunt hierboven.",
    "Full, or stop after a highlight in this kind of round — a final in full, a Vorrunde after the 2nd.":
        "Volledig of stoppen na een hoogtepunt in dit soort ronde — een finale volledig, een voorronde na het 2e.",
    "— the dance's length":
        "— de lengte van de dans",
    "m:ss, seconds, or 'full' — Enter to keep, Esc to abandon":
        "m:ss, seconden of 'volledig' — Enter bewaart, Esc verwerpt",
    "full — to each title's own end":
        "volledig — tot het eigen einde van elke titel",
    "full": "volledig",
    "🎯  no marks — scrub to a crash and mark it":
        "🎯  geen markeringen — spoel naar een klap en markeer hem",
    "“Proven” = songs in any of your playlists · “New” = in none.":
        "„Beproefd” = nummers uit een van je afspeellijsten · „Nieuw” = uit geen enkele.",
    "e.g. a song title, mood, or leave blank":
        "bijv. een titel, een sfeer, of leeg laten",
    "API base URL:": "API-basis-URL:",
    "API key  (free OpenRouter key from openrouter.ai/keys):":
        "API-sleutel  (gratis OpenRouter-sleutel op openrouter.ai/keys):",
    "Drag in playlists / files…":
        "Afspeellijsten / bestanden hierheen slepen…",
    "Drop .m3u playlists or audio files here, or click to browse":
        "Zet hier .m3u-afspeellijsten of audiobestanden neer, of klik om te bladeren",
    "Drop an audio file here, or click to browse":
        "Zet hier een audiobestand neer, of klik om te bladeren",
    "Drop saved .m3u playlists here, or click to browse":
        "Zet hier opgeslagen .m3u-afspeellijsten neer, of klik om te bladeren",
    "Drop playlists above to check them.":
        "Zet afspeellijsten hierboven neer om ze te controleren.",
    "Saved playlists dragged in (.m3u)…":
        "Binnengesleepte opgeslagen afspeellijsten (.m3u)…",
    "Choose an .m3u file…": "Een .m3u-bestand kiezen…",
    "Browse…": "Bladeren…",
    "Add…": "Toevoegen…",
    "Build / refresh…": "Maken / vernieuwen…",
    "  Pick a colour…": "  Kies een kleur…",
    "↑ resolved above": "↑ hierboven opgelost",
    "⚙  Settings": "⚙  Instellingen",
    "⚗ Analysis": "⚗ Analyse",
    "Default: %s": "Standaard: %s",
    "<span style=\"color:%s\">Blue</span>: changed from the default":
        "<span style=\"color:%s\">Blauw</span>: anders dan de standaard",
    "🔎 Find a setting…": "🔎 Instelling zoeken…",
    "Enter: the next match. Esc: empty the field.": "Enter: de volgende treffer. Esc: het veld leegmaken.",
    "No match": "Geen treffer",
    "💾 Daily backup": "💾 Dagelijkse back-up",
    "🔀 Between PCs": "🔀 Tussen pc's",
    "🧹 Upkeep": "🧹 Onderhoud",
    "🎨 Look": "🎨 Uiterlijk",
    "🖥 Presenter": "🖥 Presentatie",
    "⚙ General": "⚙ Algemeen",
    "📁 Paths": "📁 Paden",
    "🔊 Sound": "🔊 Geluid",
    "▶ Player": "▶ Speler",
    "📁  New folder…": "📁  Nieuwe map…",
    "⌨  Shortcuts…": "⌨  Sneltoetsen…",
    "⚙  Cartwall settings…": "⚙  Cartwall-instellingen…",
    "❔  Shortcuts": "❔  Sneltoetsen",
    "▶  Playing": "▶  Afspelen",
    "▶  Playing mode": "▶  Afspeelmodus",
    "▶  Load onto the focused deck": "▶  Op het actieve deck laden",
    "▴  Fold decks": "▴  Decks",
    "⊟  Collapse all": "⊟  Inklappen",
    "⏹  Stop all": "⏹  Alles stoppen",
    "⏸  Auto-advance…": "⏸  Automatisch door…",
    "⏱ calculating…": "⏱ berekenen…",
    "⏳  Comparing…": "⏳  Vergelijken…",
    "⚡  Generate Playlist": "⚡  Afspeellijst maken",
    "✅  Apply": "✅  Toepassen",
    "✅  Keep": "✅  Behouden",
    "✅  Keep all": "✅  Alles behouden",
    "✅  Use this track as replacement":
        "✅  Dit nummer als vervanging gebruiken",
    "✅  No duplicate songs across your open playlist(s).":
        "✅  Geen dubbele nummers in je open afspeellijst(en).",
    "✎  Rename…": "✎  Hernoemen…",
    "✏  Rename": "✏  Hernoemen",
    "📅  New tournament day…": "📅  Nieuwe toernooidag…",
    "✏️  Rename tab…": "✏️  Tab hernoemen…",
    "✏️  Edit highlights": "✏️  Hoogtepunten bewerken",
    "✏  Editing — pads do not play. Ctrl+click picks several, right-click ⚙ Settings… sets them together.":
        "✏  Bewerken — pads spelen niet. Ctrl+klik kiest er meerdere, rechtsklik ⚙ Instellingen… stelt ze samen in.",
    "✕  Close tournament day": "✕  Toernooidag sluiten",
    "✦  Only never played": "✦  Alleen nooit gespeelde",
    "✦ Never played": "✦ Nooit gespeeld",
    "➕  Add": "➕  Toevoegen",
    "➕  Add a heat to this round": "➕  Een heat aan deze ronde toevoegen",
    "➕  Add files…": "➕  Bestanden toevoegen…",
    "➕  Both": "➕  Beide",
    "➕ Add competition": "➕ Wedstrijd toevoegen",
    "➖  Remove selected": "➖  Selectie verwijderen",
    "＋  Add playlists…": "＋  Afspeellijsten toevoegen…",
    "⬆  Move backup up into this empty slot":
        "⬆  Reserve naar deze lege plek omhoog halen",
    "⇅  Swap these two titles\tAlt+S":
        "⇅  Deze twee titels verwisselen\tAlt+S",
    "♊  Remove duplicate titles in this list":
        "♊  Dubbele titels in deze lijst verwijderen",
    "⭐  Favorites": "⭐  Favorieten",
    "⭐  Favorites library": "⭐  Favorietenbibliotheek",
    "🎯  Favorites library": "🎯  Favorietenbibliotheek",
    "⭐  Open wishlists": "⭐  Open wensenlijsten",
    "⭐  Only tracks in my wishlist(s)":
        "⭐  Alleen nummers uit mijn wensenlijst(en)",
    "⭐  Find similar (in my wishlist only)":
        "⭐  Vergelijkbare zoeken (alleen in mijn wensenlijst)",
    "⭐  Find similar in wishlist (run Audio Analysis first)":
        "⭐  Vergelijkbare in de wensenlijst (eerst audioanalyse uitvoeren)",
    "⭐  Find similar in wishlist (wishlist is empty)":
        "⭐  Vergelijkbare in de wensenlijst (wensenlijst is leeg)",
    "🌱  Find similar (never played)":
        "🌱  Vergelijkbare zoeken (nooit gespeeld)",
    "🌱  Find similar, never played (run Audio Analysis first)":
        "🌱  Vergelijkbare, nooit gespeeld (eerst audioanalyse uitvoeren)",
    "🌱  Freshness: all tracks": "🌱  Versheid: alle nummers",
    "🔎  Find similar tracks": "🔎  Vergelijkbare nummers zoeken",
    "🔎  Find similar (run Audio Analysis first)":
        "🔎  Vergelijkbare zoeken (eerst audioanalyse uitvoeren)",
    "🔍  Compare": "🔍  Vergelijken",
    "🔍  Filter title / artist / comment tag…":
        "🔍  Titel / artiest / commentaar filteren…",
    "🆕 Last 30 days": "🆕 Laatste 30 dagen",
    "🆕 Last 90 days": "🆕 Laatste 90 dagen",
    "🆕 Last 12 months": "🆕 Laatste 12 maanden",
    "🆕 Last 18 months": "🆕 Laatste 18 maanden",
    '🆕 Last 24 months': '🆕 Laatste 24 maanden',
    "🆕 Unplanned": "🆕 Ongepland",
    "📅  Only not since 1 y": "📅  Alleen al 1 jaar niet gespeeld",
    "📅 Not since 1 y": "📅 Al 1 jaar niet",
    "📅  Day plan": "📅  Dagplan",
    "📅 Plan tournament day": "📅 Toernooidag plannen",
    "📅 Tournament day": "📅 Toernooidag",
    "📅 Tournament day closed.": "📅 Toernooidag gesloten.",
    "📜  Find planned before": "📜  Eerder geplande zoeken",
    "📜  Find planned before (load library first)":
        "📜  Eerder geplande zoeken (eerst bibliotheek laden)",
    "📜  Re-learn playlist popularity…":
        "📜  Populariteit van afspeellijsten opnieuw leren…",
    "📚  Library": "📚  Bibliotheek",
    "📚  Show never-played tracks": "📚  Nooit gespeelde nummers tonen",
    "📋  Copy": "📋  Kopiëren",
    "📋  Copy file path": "📋  Bestandspad kopiëren",
    "📋  Copy file path (unavailable)":
        "📋  Bestandspad kopiëren (niet beschikbaar)",
    "📋  Copy file path (not in your library)":
        "📋  Bestandspad kopiëren (niet in je bibliotheek)",
    "📋  Based on my playlist history (tracks I play together)":
        "📋  Op basis van mijn afspeellijstgeschiedenis (nummers die ik samen draai)",
    "📝  Copy details": "📝  Details kopiëren",
    "📝  Wish list — the titles below, in that order":
        "📝  Wensenlijst — de titels hieronder, in die volgorde",
    "📂  Open folder": "📂  Map openen",
    "📂  Show in Explorer": "📂  In Verkenner tonen",
    "📂  Show in Explorer (unavailable)":
        "📂  In Verkenner tonen (niet beschikbaar)",
    "📂  Import M3U…": "📂  M3U importeren…",
    "📂  Add a folder of playlists…":
        "📂  Een map met afspeellijsten toevoegen…",
    "📂  Import — track paths": "📂  Import — nummerpaden",
    "📂  Drag files in": "📂  Bestanden hierheen slepen",
    "📂  Assign files…": "📂  Bestanden toewijzen…",
    "📂  An .m3u playlist file": "📂  Een .m3u-afspeellijstbestand",
    "📂  Drop saved .m3u playlists here, or click to browse":
        "📂  Zet hier opgeslagen .m3u-afspeellijsten neer, of klik om te bladeren",
    "📄  All pads on one page": "📄  Alle pads op één pagina",
    "📊  Analyze loudness (R128)…": "📊  Luidheid analyseren (R128)…",
    "📊  Library gaps…": "📊  Gaten in de bibliotheek…",
    "📊 Library gaps": "📊 Gaten in de bibliotheek",
    "📤  Export wall…": "📤  Cartwall exporteren…",
    "📥  Import wall…": "📥  Cartwall importeren…",
    "📌  Save state": "📌  Status",
    "📌 Cartwall docked": "📌 Cartwall vastgezet",
    "💾  Save M3U": "💾  M3U opslaan",
    "💾  Save as M3U…": "💾  Opslaan als M3U…",
    "💾  Save all": "💾  Opslaan",
    "💾  Save all competition M3Us": "💾  Alle wedstrijd-M3U's opslaan",
    "💾  Save all playlists as M3U": "💾  Alle afspeellijsten als M3U opslaan",
    "🏆  Save all and add to Tournaments":
        "🏆  Alles opslaan en aan Toernooien toevoegen",
    "🏆  Save and add to Tournaments…":
        "🏆  Opslaan en aan Toernooien toevoegen…",
    "🏆 Saved and added %d playlist to Tournaments":
        "🏆 Opgeslagen en %d afspeellijst aan Toernooien toegevoegd",
    "🏆 Saved and added %d playlists to Tournaments":
        "🏆 Opgeslagen en %d afspeellijsten aan Toernooien toegevoegd",
    "🏆 Saved — already in Tournaments":
        "🏆 Opgeslagen — staat al in Toernooien",
    "🔁  Check duplicates": "🔁  Dubbelen controleren",
    "🔁  Endless repeat": "🔁  Eindeloos herhalen",
    "🔁  Replace…": "🔁  Vervangen…",
    "🔁  Reset all replacement marks":
        "🔁  Alle vervangingsmarkeringen resetten",
    "🔇  Probe silences…": "🔇  Stiltes onderzoeken…",
    "🔇 No audio backend — the cartwall cannot play here.":
        "🔇 Geen audio-backend — de Cartwall kan hier niet afspelen.",
    "🔈  Pull the main music down while this pad plays":
        "🔈  De hoofdmuziek dempen zolang deze pad speelt",
    "🔈  While a pad pulling the other pads down plays, they duck to:":
        "🔈  Terwijl een pad speelt dat de andere pads dempt, dempen die naar:",
    "How loud a title running on another pad stays while a pad set to\npull the other pads down plays, in percent of that pad's own\nvolume. It comes back to its volume when the pad is over.\nApart from the music duck above. 10 % is about −20 dB, 0 % is silence.":
        "Hoe luid een titel op een andere pad blijft terwijl een pad speelt dat\nde andere pads dempt, in procenten van het eigen volume van die titel.\nHij komt terug op zijn volume als de pad klaar is.\nLos van de muziekduck hierboven. 10 % is ongeveer −20 dB, 0 % is stilte.",
    "🔈  Pull the other pads down while this pad plays":
        "🔈  De andere pads dempen zolang deze pad speelt",
    "A title running on another pad goes down while this pad plays\nand comes back to its own volume afterwards.\nIndependent of the box above: tick one, the other or both.":
        "Een titel op een andere pad gaat omlaag zolang deze pad speelt\nen komt daarna terug op zijn eigen volume.\nLos van het vakje hierboven: vink het ene, het andere of beide aan.",
    "🔁  At a pad's loop point:":
        "🔁  Op het looppunt van een pad:",
    "Crossover: the next round starts on a second voice shortly before the\nfile ends; the old round fades out while the new one fades in.\nFade out and restart: the pad fades itself out, then starts again\nfrom the top at full level.\nHard stop and restart: the pad jumps straight back to the start.\nHow long that takes is set below.":
        "Overvloeien: de volgende ronde start kort voor het einde van het bestand op\neen tweede stem; de oude ronde fadet uit terwijl de nieuwe infadet.\nUitfaden en opnieuw starten: de pad fadet uit en begint dan\nweer vooraan op vol niveau.\nHard stoppen en opnieuw starten: de pad springt meteen terug naar het begin.\nHoe lang dat duurt, staat hieronder.",
    "🔁  …blend or dip over:":
        "🔁  …overvloeien of dippen over:",
    "How long the crossover, or the dip before the restart, lasts,\ncounted back from the end of the file (never more than a third\nof it). 0 restarts at once. A pad can override this in its own\nsettings.":
        "Hoe lang het overvloeien, of de dip voor de herstart, duurt,\nvanaf het einde van het bestand teruggerekend (nooit meer dan een derde\nervan). 0 start meteen opnieuw. Een pad kan dit in zijn eigen\ninstellingen overschrijven.",
    "Own crossover":
        "Eigen overvloeiing",
    "How long this pad takes to blend into its next round when it\nloops. Unticked it follows ⚙ Settings → 🎛 Cartwall.":
        "Hoe lang deze pad erover doet om in de volgende ronde over te vloeien\nals hij loopt. Zonder vinkje volgt hij ⚙ Instellingen → 🎛 Cartwall.",
    "Crossover":
        "Overvloeien",
    "Fade out and restart":
        "Uitfaden en opnieuw starten",
    "Hard stop and restart":
        "Hard stoppen en opnieuw starten",
    "🔇  Skip the silence at the start and end of the file":
        "🔇  De stilte aan het begin en einde van het bestand overslaan",
    "The pad starts where the music does and ends where it stops: a\njingle that opens with a moment of dead air sounds on the tap, not\na beat later, and the next pad in a queue follows without a gap.":
        "De pad start waar de muziek begint en stopt waar die ophoudt: een\njingle die opent met een moment stilte klinkt bij de tik, niet een\ntel later, en de volgende pad in een wachtrij volgt zonder gat.",
    "S  Stop the other pads when this one starts":
        "S  De andere pads stoppen wanneer deze start",
    "Every other running pad fades out as this one starts —\n"
    "for an anthem or a winners' fanfare that needs the room.":
        "Alle andere lopende pads faden uit zodra deze start —\n"
        "voor een volkslied of een winnaarsfanfare die de ruimte nodig heeft.",
    "🎶  Background: dip under the music while a title plays":
        "🎶  Achtergrond: onder de muziek wegzakken zolang een titel speelt",
    "The other way round from 🔈: this pad goes silent while the\n"
    "main player plays and comes back up in the pauses.":
        "Andersom dan 🔈: deze pad zwijgt zolang de\n"
        "hoofdspeler speelt en komt in de pauzes weer omhoog.",
    "🔈 No announcement recordings found for this voice.":
        "🔈 Geen aankondigingsopnames gevonden voor deze stem.",
    "🖥  Presenter": "🖥  Presentatie",
    "🖥  Presenter — DanceSport Player": "🖥  Presentatie — DanceSport Player",
    "🕒 Timetable — presenter screen": "🕒 Tijdschema — presentatiescherm",
    "✖  Remove": "✖  Verwijderen",
    "🖨  Print": "🖨  Afdrukken",
    "🖨  Export PDF": "🖨  PDF exporteren",
    "🗑  Clear": "🗑  Leegmaken",
    "🗑  Remove": "🗑  Verwijderen",
    "🗑  Remove this title (keep slot)":
        "🗑  Deze titel verwijderen (plek blijft)",
    "🗑  Remove %d selected titles (keep slots)":
        "🗑  %d geselecteerde titels verwijderen (plekken blijven)",
    "🗑  Remove this title": "🗑  Deze titel verwijderen",
    "🗑  Remove %d selected titles": "🗑  %d geselecteerde titels verwijderen",
    "🗑  Remove from tree": "🗑  Uit de boom verwijderen",
    "🗑  Remove from wishlist": "🗑  Uit de wensenlijst verwijderen",
    "🗑  Remove this backup\tCtrl+Del": "🗑  Deze reserve verwijderen\tCtrl+Del",
    "🗑  Remove this empty slot": "🗑  Deze lege plek verwijderen",
    "🗑  Remove this heat (all dances)\tCtrl+Del":
        "🗑  Deze heat verwijderen (alle dansen)\tCtrl+Del",
    "🗑  Remove this round (all heats)":
        "🗑  Deze ronde verwijderen (alle heats)",
    "🚫  No groups": "🚫  Geen groepen",
    "🔢  Numbers": "🔢  Nummers",
    "Full headers": "Alle koppen",
    "Split 50:50": "50:50 verdelen",
    "Click picks the header view, the mouse wheel steps through them.": "Een klik kiest de kopweergave, het muiswiel loopt ze door.",
    "🧹  Clear": "🧹  Wissen",
    "🧹  Clear all playlists": "🧹  Alle afspeellijsten leegmaken",
    "🧹  Empty this playlist": "🧹  Deze afspeellijst leegmaken",
    "🧹  Clean up database…": "🧹  Database opruimen…",
    "🧹  Export unused": "🧹  Ongebruikte exporteren",
    "🧹  Reference base": "🧹  Referentiebasis",
    "🧹  Remove": "🧹  Verwijderen",
    "🧹  Remove tracks already in a playlist":
        "🧹  Nummers verwijderen die al in een afspeellijst staan",
    "🧹 Tournament-day playlists cleared.":
        "🧹 Afspeellijsten van de toernooidag geleegd.",
    "🧳  USB export": "🧳  USB-export",
    "🧳 USB export": "🧳 USB-export",
    "🧳 USB export aborted — incomplete bundle removed.":
        "🧳 USB-export afgebroken — onvolledig pakket verwijderd.",
    "🧭  Fix paths": "🧭  Paden herstellen",
    "🧭  Fix (overwrite)": "🧭  Herstellen (overschrijven)",
    "🧭  Fix (swap in playlists)": "🧭  Herstellen (in afspeellijsten wisselen)",
    "🧱  Build ALL caches…": "🧱  ALLE caches opbouwen…",
    "🤖  AI Playlist…": "🤖  AI-afspeellijst…",
    "🤖  AI playlist": "🤖  AI-afspeellijst",
    "🤖  Build": "🤖  Maken",
    "🤖  Get Suggestions": "🤖  Suggesties ophalen",
    "🤖  Conversation with the model": "🤖  Gesprek met het model",
    "🤸  Practice / party playlist": "🤸  Oefen- / feestafspeellijst",
    "🎉  Party set": "🎉  Feestset",
    "🎉  Party playlist (alternating 3-dance rounds, all dances)":
        "🎉  Feestafspeellijst (afwisselende rondes van 3 dansen, alle dansen)",
    "🏆  Tournaments": "🏆  Toernooien",
    "🏆  Tournament set": "🏆  Toernooiset",
    "🏆 Tournament only": "🏆 Alleen toernooi",
    "🏷  Re-read MP3 tags": "🏷  MP3-tags opnieuw inlezen",
    "🏷  Re-read MP3 tags (unavailable)":
        "🏷  MP3-tags opnieuw inlezen (niet beschikbaar)",
    "🐂  Analyze PD highlights…": "🐂  PD-hoogtepunten analyseren…",
    "🎯  Mark highlight now": "🎯  Hoogtepunt nu markeren",
    "🎯 Highlights cleared — 🐂 auto-detection will run again.":
        "🎯 Hoogtepunten gewist — 🐂 de automatische herkenning draait opnieuw.",
    "🎯 Last mark deleted — 🐂 auto-detection takes over again.":
        "🎯 Laatste markering gewist — 🐂 de automatische herkenning neemt het weer over.",
    "🎯 Play a Paso Doble first, then click when a highlight hits.":
        "🎯 Speel eerst een Paso Doble af en klik als er een hoogtepunt komt.",
    "🎵  Check music": "🎵  Muziek controleren",
    "🎵  Check music speed": "🎵  Muzieksnelheid controleren",
    "🎵  Check music speed (unavailable)":
        "🎵  Muzieksnelheid controleren (niet beschikbaar)",
    "🎵  Music check": "🎵  Muziekcontrole",
    "🎵 Checks": "🎵 Controles",
    "🎵 Music speed": "🎵 Muzieksnelheid",
    "🎵 Music check aborted.": "🎵 Muziekcontrole afgebroken.",
    "🎵  One flat list of": "🎵  Eén platte lijst van",
    "🎵  Show its tracks": "🎵  De nummers tonen",
    "🎵 0 titles": "🎵 0 titels",
    "🎵 %d title": "🎵 %d titel",
    "🎵 %d titles": "🎵 %d titels",
    "  ·  ✦ %d new": "  ·  ✦ %d nieuw",
    "🎼  Build chroma cover / remix index…":
        "🎼  Chroma-index voor covers / remixes opbouwen…",
    "🎚️  Open playlists": "🎚️  Open afspeellijsten",
    "🎚️  Timbre + Rhythm (librosa)": "🎚️  Timbre + ritme (librosa)",
    "🎛 Playsets": "🎛 Speelsets",
    "🎛 No free pad voice — every voice holds a looping pad.":
        "🎛 Geen vrije padstem — elke stem houdt een lopende pad vast.",
    "🎤 Vocal": "🎤 Zang",
    "🎙️  Only instrumental tracks (no vocals)":
        "🎙️  Alleen instrumentale nummers (zonder zang)",
    "🎧  Open in external player": "🎧  In externe speler openen",
    "🌐  Whole repository": "🌐  Hele repository",
    "🌐  Build librosa index (needs librosa)":
        "🌐  Librosa-index opbouwen (vereist librosa)",
    "🌐  Build / refresh librosa audio index (whole repo)…":
        "🌐  Librosa-audio-index opbouwen / vernieuwen (hele repo)…",
    "🔬  Timbre Gaussian / KL (Mandel-Ellis)":
        "🔬  Timbre Gauss / KL (Mandel-Ellis)",
    "⚠  That spot is no longer in an open deck.":
        "⚠  Die plek staat niet meer in een open deck.",
    "↺  Default blue": "↺  Standaardblauw",
    "↺  Default rules": "↺  Standaardregels",
    "1 playlist": "1 afspeellijst",
    "%d playlist": "%d afspeellijst",
    "%d playlists": "%d afspeellijsten",
    "No playlist": "Geen afspeellijst",
    "No wishlist": "Geen wensenlijst",
    "1 wishlist": "1 wensenlijst",
    "2 wishlists": "2 wensenlijsten",
    "3 wishlists": "3 wensenlijsten",
    "4 wishlists": "4 wensenlijsten",
    "4 wishlists (2×2)": "4 wensenlijsten (2×2)",
    "Build a practice playlist into the focused deck:\n"
    "• Practice for a tournament class — the class's dances round-robin\n"
    "  (e.g. Latin S: SA, CC, RB, PD, JI …), TSO-conform, popular + fresh.\n"
    "• Party — alternating 3-dance rounds across all dances.\n"
    "Draw from your ⭐ Favorites (unused tracks), the open wishlists\n"
    "or a chosen .m3u file.":
        "Een oefenafspeellijst in het actieve deck bouwen:\n"
        "• Oefenen voor een toernooiklasse — de dansen van de klasse om de beurt\n"
        "  (bijv. Latin S: SA, CC, RB, PD, JI …), TSO-conform, populair + nieuw.\n"
        "• Feest — afwisselende rondes van 3 dansen over alle dansen.\n"
        "Put uit je ⭐ Favorieten (ongebruikte nummers), de open wensenlijsten\n"
        "of een gekozen .m3u-bestand.",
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
        "Elk nummer in de decks controleren op toernooiproblemen:\n"
        "• Tempo: label in de bestandsnaam (T51 = maten per minuut, via de\n"
        "  maatsoort van de dans) tegen het door librosa gemeten tempo — vindt verkeerd gelabelde bestanden.\n"
        "• TSO-bereik: ligt het tempo binnen het officiële maatbereik van de dans.\n"
        "• Lengte: waarschuwt als een nummer korter is dan de speeltijd van 1:30–1:45\n"
        "  of langer dan 4:00.\n"
        "• Rondeopbouw: ongelijk aantal dansen in een ronde en afwijkingen in\n"
        "  het aantal heats in finale/halve finale.\n"
        "Verdachte nummers kun je vanuit het rapport beluisteren, verwijderen of vervangen.\n"
        "Tempo- en bereikcontroles hebben 🔬 audioanalyse nodig voor het gemeten tempo.",
    "Collapse every round and dance header of every playlist —\n"
    "click again to open them all.":
        "Alle ronde- en danskoppen van alle afspeellijsten inklappen —\n"
        "klik nogmaals om ze allemaal te openen.",
    "The playlist headers: full → 🗜 Compact (per-dance header rows\n"
    "hidden, each round lists its songs directly) → 🚫 No groups (round and\n"
    "─── section headers dropped too, so the list — a Practice / party\n"
    "list above all — is one flat run of songs) → 🔢 Numbers (no groups,\n"
    "plus an Nb. column up front counting the titles).":
        "De koppen van de afspeellijst: volledig → 🗜 Compact (kopregels per\n"
        "dans verborgen, elke ronde toont zijn nummers direct) → 🚫 Geen groepen (ook ronde-\n"
        "en ───-sectiekoppen vallen weg, zodat de lijst — vooral een oefen- / feest-\n"
        "lijst — één doorlopende reeks nummers is) → 🔢 Nummers (geen groepen,\n"
        "plus vooraan een Nr.-kolom die de titels telt).",
    "Pick the wishlist area: off, 1, 2, 3, 4 or 4 stacked 2×2.\n"
    "The mouse wheel steps through them, a right click steps back.\n"
    "Off hides it entirely, even with multiple decks.\n"
    "Double-click any deck/wishlist title to rename it.":
        "Het wensenlijstgebied kiezen: uit, 1, 2, 3, 4 of 4 gestapeld 2×2.\n"
        "Het muiswiel loopt ze door, een rechtsklik gaat een stap terug.\n"
        "Uit verbergt het helemaal, ook bij meerdere decks.\n"
        "Dubbelklik op een deck- of wensenlijsttitel om hem te hernoemen.",
    "Export the playlist decks, the party list and the wishlists,\n"
    "each to its own .m3u named after it. Asks first which ones,\n"
    "and where: the playlist folder or a folder of your own.":
        "De afspeellijstdecks, de feestlijst en de wensenlijsten exporteren,\n"
        "elk naar een eigen .m3u met hun naam. Vraagt eerst welke\n"
        "en waarheen: de afspeellijstmap of een eigen map.",
    "💾 Save all playlists": "💾 Alle afspeellijsten opslaan",
    "What should be saved?": "Wat moet er worden opgeslagen?",
    "Where?": "Waarheen?",
    "The playlist folder: %s": "De afspeellijstmap: %s",
    "A folder of your own:": "Een eigen map:",
    "📂  Choose…": "📂  Kiezen…",
    "💾  Save": "💾  Opslaan",
    "Put the notes back into the main window.\n"
    "They return to the edge they were last docked at.":
        "De notities terugzetten in het hoofdvenster.\n"
        "Ze keren terug naar de rand waar ze het laatst vastgezet waren.",
    "Import notes from a Markdown or text file, at the cursor.\n"
    "Dropping the file onto the sheet does the same.":
        "Notities importeren uit een Markdown- of tekstbestand, bij de cursor.\n"
        "Het bestand op het blad slepen doet hetzelfde.",
    "Export the notes as a Markdown file (Ctrl+S).": "De notities exporteren als Markdown-bestand (Ctrl+S).",
    "Empty the whole sheet, no selection needed.\nCtrl+Z brings the notes back.":
        "Het hele blad leegmaken, zonder iets te selecteren.\nCtrl+Z haalt de notities terug.",
    "Import notes": "Notities importeren",
    "Export notes": "Notities exporteren",
    "Notes (*.md *.markdown *.txt);;All files (*)": "Notities (*.md *.markdown *.txt);;Alle bestanden (*)",
    "Could not read file:\n%s": "Bestand kon niet worden gelezen:\n%s",
    "Export playlists as a self-contained venue bundle — asks first\n"
    "what to take: open decks, the 📅 tournament day, the party list,\n"
    "⭐ wishlists or saved .m3u files, in any combination.\n"
    "One sub-folder per playlist holding its tracks copied in numbered\n"
    "play order (0_0_1 - Title WW29.mp3) plus the playlist's .m3u — each\n"
    "folder plays in order even without the M3U, from any drive,\n"
    "laptop or UltraMixer at the venue (no path fixing needed there).\n"
    "Also offers the 📦 venue pack: this desk in one file for another PC.":
        "Afspeellijsten exporteren als zelfstandig zaalpakket — vraagt eerst\n"
        "wat mee moet: open decks, de 📅 toernooidag, de feestlijst,\n"
        "⭐ wensenlijsten of opgeslagen .m3u-bestanden, in elke combinatie.\n"
        "Eén submap per afspeellijst met haar nummers gekopieerd in genummerde\n"
        "speelvolgorde (0_0_1 - Title WW29.mp3) plus de .m3u van de afspeellijst — elke\n"
        "map speelt in volgorde, ook zonder de M3U, vanaf elke schijf,\n"
        "laptop of UltraMixer in de zaal (daar hoeven geen paden te worden hersteld).\n"
        "Biedt ook het 📦 zaalpakket: deze tafel in één bestand voor een andere pc.",
    "Export the focused playlist as a printable PDF\n"
    "(rounds, heats, titles, lengths) into the playlist folder.":
        "De actieve afspeellijst als afdrukbare PDF\n"
        "(rondes, heats, titels, lengtes) naar de afspeellijstmap exporteren.",
    "Fold every visible playlist deck and wishlist to its header tab —\n"
    "click again to open them all.\n"
    "Click a single tab (or its arrow) to open just that one.":
        "Elk zichtbaar afspeellijstdeck en elke wensenlijst tot zijn koptab inklappen —\n"
        "klik nogmaals om ze allemaal te openen.\n"
        "Klik op één tab (of zijn pijl) om alleen die te openen.",
    "Plan a whole tournament day: define the day's competitions\n"
    "(style, age, class, round pattern) and generate them all at once\n"
    "into the 📅 Tournament-day tab — eight dedicated day decks in two\n"
    "sub-tabs, separate from the normal playlists; more than 8\n"
    "competitions stack several per deck. All share one no-repeat\n"
    "pool, so a song never appears in two of the day's competitions\n"
    "(Paso excepted). Exports write one M3U per competition.":
        "Een hele toernooidag plannen: de wedstrijden van de dag vastleggen\n"
        "(stijl, leeftijd, klasse, rondeschema) en ze allemaal tegelijk\n"
        "in de tab 📅 Toernooidag maken — acht eigen dagdecks in twee\n"
        "subtabs, los van de gewone afspeellijsten; bij meer dan 8\n"
        "wedstrijden komen er meerdere per deck. Ze delen allemaal één pool\n"
        "zonder herhaling, zodat een nummer nooit in twee wedstrijden van de dag\n"
        "voorkomt (Paso uitgezonderd). De export schrijft één M3U per wedstrijd.",
    "Relocate broken track references in the visible deck(s) to matching\n"
    "real files in the library — fixes moved folders / changed drive\n"
    "letters after an import. Anything still unresolved is reported.":
        "Kapotte nummerverwijzingen in de zichtbare deck(s) omleiden naar passende\n"
        "echte bestanden in de bibliotheek — herstelt verplaatste mappen / gewijzigde\n"
        "stationsletters na een import. Wat daarna nog open is, wordt gemeld.",
    "Save the whole working session right now — every deck, wishlist and the\n"
    "window layout — so it comes back exactly on the next launch.  (Ctrl+Shift+S)\n"
    "(This also happens automatically on every edit and on close.)":
        "De hele werksessie nu opslaan — elk deck, elke wensenlijst en de\n"
        "vensterindeling — zodat hij bij de volgende start precies zo terugkomt.  (Ctrl+Shift+S)\n"
        "(Dit gebeurt ook automatisch bij elke wijziging en bij het sluiten.)",
    "Scan the visible playlist deck(s) for songs that appear more than once,\n"
    "then resolve each: keep the ones you want and replace the rest with a\n"
    "similar track (chosen from the Similar-Tracks picker).":
        "De zichtbare afspeellijstdeck(s) doorzoeken op nummers die meer dan eens voorkomen,\n"
        "en elk geval oplossen: behoud wat je wilt en vervang de rest door een\n"
        "vergelijkbaar nummer (gekozen in de keuze van vergelijkbare nummers).",
    "Show / hide the library browser under the wishlists:\n"
    "filter the whole competition library and drag tracks\n"
    "straight into a deck or wishlist.":
        "De bibliotheekbrowser onder de wensenlijsten tonen / verbergen:\n"
        "filter de hele wedstrijdbibliotheek en sleep nummers\n"
        "rechtstreeks naar een deck of wensenlijst.",
    "Show / hide the 🎛 sample-pad wall:\n"
    "drop Tusch, applause or a background bed onto a pad and tap it —\n"
    "it plays on top of the running music instead of replacing it.\n"
    "Drag its title bar to dock it left / right / below, or float it.":
        "De 🎛 samplepad-wand tonen / verbergen:\n"
        "zet een Tusch, applaus of een achtergrondtapijt op een pad en tik erop —\n"
        "het speelt boven op de lopende muziek in plaats van die te vervangen.\n"
        "Sleep de titelbalk om hem links / rechts / onder vast te zetten, of laat hem zweven.",
    "Space: play / stop the selected song\n"
    "Ctrl + ← / → : seek 30 s back / forward\n"
    "Click a round / dance header to collapse or expand it":
        "Spatie: het geselecteerde nummer afspelen / stoppen\n"
        "Ctrl + ← / → : 30 s terug / vooruit\n"
        "Klik op een ronde- / danskop om hem in of uit te klappen",
    "💥  The app did not shut down cleanly last time.\n"
    "\n"
    "The crash log of that session is under 'Show Details…' (it is overwritten on every start).":
        "💥  De app is de vorige keer niet netjes afgesloten.\n"
        "\n"
        "Het crashlog van die sessie staat onder 'Details weergeven…' (het wordt bij elke start overschreven).",
    "AI Error": "AI-fout",
    "CLAUDE_CONFIG_DIR — which claude login the CLI uses.\n"
    "Empty leaves it to the CLI (~/.claude).":
        "CLAUDE_CONFIG_DIR — welke claude-aanmelding de CLI gebruikt.\n"
        "Leeg laat het aan de CLI over (~/.claude).",
    "Free text. The tempo table, the track catalog and the answer\n"
    "format are added automatically — describe only what makes a\n"
    "playlist good in your eyes.":
        "Vrije tekst. De tempotabel, de nummercatalogus en het antwoord-\n"
        "formaat worden automatisch toegevoegd — beschrijf alleen wat in jouw ogen\n"
        "een goede afspeellijst maakt.",
    "How much text this run moves.\n"
    "\n"
    "Sent is everything the model was given (the rules, the library summary, the catalog rows), back is what it answered. The biggest turn is the one that has to fit the model's context window: one prompt plus its reply.\n"
    "\n"
    "Token counts are estimated at ~4 characters each — no backend here reports its real usage.":
        "Hoeveel tekst deze run verplaatst.\n"
        "\n"
        "Verzonden is alles wat het model kreeg (de regels, de samenvatting van de bibliotheek, de catalogusregels), terug is wat het antwoordde. De grootste beurt is degene die in het contextvenster van het model moet passen: één prompt plus het antwoord.\n"
        "\n"
        "Tokens worden geschat op ~4 tekens per stuk — geen enkele backend hier meldt zijn echte verbruik.",
    "Name the tracks yourself. The model does the looking up: it finds\n"
    "the library title behind every shortened or mistyped wish.":
        "Noem de nummers zelf. Het opzoeken doet het model: het vindt\n"
        "de bibliotheektitel achter elke afgekorte of verkeerd getypte wens.",
    "Style, age, start class, dances and the round pattern come from\n"
    "the panel on the left. The model only picks and orders the music.":
        "Stijl, leeftijd, klasse, dansen en het rondeschema komen uit\n"
        "het paneel links. Het model kiest en ordent alleen de muziek.",
    "Write the wishes however you like — one per line, a sentence, or a whole sheet pasted in with a column per dance:\n"
    "\n"
    "lw            t               ww        qs\n"
    "White wings   a new life      Willow    quit playing games !!\n"
    "melancolia !  Dance of love   Kiss me   youre so fine\n"
    "\n"
    "Short names and typos are fine. A two-letter code beside a title names its dance, ! or !! marks the ones you really want, and anything else you write here is read as an instruction.":
        "Schrijf de wensen zoals je wilt — één per regel, een zin, of een heel blad geplakt met een kolom per dans:\n"
        "\n"
        "lw            t               ww        qs\n"
        "White wings   a new life      Willow    quit playing games !!\n"
        "melancolia !  Dance of love   Kiss me   youre so fine\n"
        "\n"
        "Korte namen en typfouten zijn geen probleem. Een code van twee letters naast een titel noemt zijn dans, ! of !! markeert de nummers die je echt wilt, en al het andere dat je hier schrijft wordt als instructie gelezen.",
    "e.g. 'club evening, keep it modern', 'no covers in the final',\n"
    "'the wishes are for a show — put the two marked ones last'":
        "bijv. 'clubavond, houd het modern', 'geen covers in de finale',\n"
        "'de wensen zijn voor een show — zet de twee gemarkeerde als laatste'",
    "🏆  Competition playlist — rounds and heats from the left panel":
        "🏆  Wedstrijdafspeellijst — rondes en heats uit het linkerpaneel",
    "Drag .m3u playlists or audio files here; drag a title out (e.g. to the reference field) to remove it":
        "Sleep .m3u-afspeellijsten of audiobestanden hierheen; sleep een titel eruit (bijv. naar het referentieveld) om hem te verwijderen",
    "Open file": "Bestand openen",
    "Open folder": "Map openen",
    "Show in Explorer": "In Verkenner tonen",
    "📂  Drop .m3u playlists (or audio files) here, or click to browse":
        "📂  Zet hier .m3u-afspeellijsten (of audiobestanden) neer, of klik om te bladeren",
    "Could not parse any competition lines from the pasted text.\n"
    "Each line needs a class label, a style (STD/LAT) and the\n"
    "heat counts, e.g.  'U21 STD (50) 4 - 4 - 3 - 2 - 1'.":
        "Uit de geplakte tekst kon geen enkele wedstrijdregel worden gelezen.\n"
        "Elke regel heeft een klasselabel, een stijl (STD/LAT) en het\n"
        "aantal heats nodig, bijv.  'U21 STD (50) 4 - 4 - 3 - 2 - 1'.",
    "Let a model build the playlist instead of the scoring algorithm.\n"
    "You give it the rules (a default set is filled in), it picks and\n"
    "orders the music — either into the rounds/heats configured above\n"
    "or as one flat list.\n"
    "Runs on your Claude subscription via the claude CLI, with\n"
    "OpenRouter as fallback.":
        "Laat een model de afspeellijst bouwen in plaats van het scoringsalgoritme.\n"
        "Jij geeft de regels (een standaardset is ingevuld), het kiest en\n"
        "ordent de muziek — in de hierboven ingestelde rondes/heats\n"
        "of als één platte lijst.\n"
        "Draait op je Claude-abonnement via de claude-CLI, met\n"
        "OpenRouter als terugvaloptie.",
    "Runs through the claude CLI on your Claude subscription — no API key. Falls back to OpenRouter if that fails.":
        "Draait via de claude-CLI op je Claude-abonnement — geen API-sleutel. Valt terug op OpenRouter als dat mislukt.",
    "⚠ claude CLI not found — OpenRouter will be used. Set the CLAUDE_BIN environment variable to use your subscription.":
        "⚠ claude-CLI niet gevonden — OpenRouter wordt gebruikt. Stel de omgevingsvariabele CLAUDE_BIN in om je abonnement te gebruiken.",
    "Load an existing .m3u into the focused deck or wishlist.\n"
    "Decks detect rounds, dances and heats automatically — a final\n"
    "with extra backup variants (e.g. two Sambas) is handled too.\n"
    "A focused wishlist appends the tracks flat.":
        "Een bestaande .m3u in het actieve deck of de actieve wensenlijst laden.\n"
        "Decks herkennen rondes, dansen en heats automatisch — ook een finale\n"
        "met extra reservevarianten (bijv. twee Samba's).\n"
        "Een actieve wensenlijst voegt de nummers plat toe.",
    "No competitions parsed": "Geen wedstrijden herkend",
    "On: changing a round's strategy re-rolls that whole round.\n"
    "Off: keep the current grid and change only the songs you want\n"
    "via the ↺ buttons (they use the newly selected strategy).":
        "Aan: de strategie van een ronde wijzigen loot de hele ronde opnieuw.\n"
        "Uit: het huidige raster blijft en je wisselt alleen de nummers die je wilt\n"
        "via de ↺-knoppen (die gebruiken de nieuw gekozen strategie).",
    "Open the last conversation with the model again.\n"
    "It is kept until the next AI run starts.":
        "Het laatste gesprek met het model opnieuw openen.\n"
        "Het blijft bewaard tot de volgende AI-run begint.",
    "When enabled, songs within a round are scored for\n"
    "timbral similarity to the round's first song.\n"
    "Disable for more varied song choices.":
        "Indien aan, worden de nummers binnen een ronde gescoord op\n"
        "timbre-overeenkomst met het eerste nummer van de ronde.\n"
        "Zet uit voor een gevarieerdere keuze.",
    "Which titles ⚡ Generate may pick from.\n"
    "Favorites library — everything scanned from your library folder.\n"
    "Open wishlists — only what you parked in the ⭐ wishlists.\n"
    "An .m3u file — only the tracks in that one playlist.\n"
    "With the last two, a dance the pool cannot cover stays blank.":
        "Uit welke titels ⚡ Maken mag kiezen.\n"
        "Favorietenbibliotheek — alles wat uit je bibliotheekmap is ingelezen.\n"
        "Open wensenlijsten — alleen wat je in de ⭐ wensenlijsten hebt gezet.\n"
        "Een .m3u-bestand — alleen de nummers in die ene afspeellijst.\n"
        "Bij de laatste twee blijft een dans die de pool niet kan dekken leeg.",
    "“Proven” = songs you played in THIS competition's past lists · “New” = never played.  🎯 keeps a round to this competition; untick it to draw that round from ALL your playlists.":
        "„Beproefd” = nummers die je in eerdere lijsten van DEZE wedstrijd draaide · „Nieuw” = nooit gespeeld.  🎯 houdt een ronde bij deze wedstrijd; vink het uit om die ronde uit AL je afspeellijsten te halen.",
    "🎯 ticked: draw this round's songs from THIS competition's past lists only.\n"
    "Unticked: draw from ALL your playlists.":
        "🎯 aangevinkt: de nummers van deze ronde alleen uit eerdere lijsten van DEZE wedstrijd halen.\n"
        "Uitgevinkt: uit AL je afspeellijsten halen.",
    "<b>App mode</b> — which side of the app is shown:":
        "<b>App-modus</b> — welke kant van de app wordt getoond:",
    "<b>Favorites library</b> — scanned on start (your tanzcds folder):":
        "<b>Favorietenbibliotheek</b> — ingelezen bij het starten (je tanzcds-map):",
    "<b>Reference path</b> — base folder the playlist files live in on THIS PC; 🧭 Fix paths re-roots broken references here (e.g. C:\\Users\\…\\my music\\tanzcds):":
        "<b>Referentiepad</b> — basismap waarin de afspeellijstbestanden op DEZE pc staan; 🧭 Paden herstellen hangt kapotte verwijzingen hier opnieuw in (bijv. C:\\Users\\…\\my music\\tanzcds):",
    "<b>Save-as folder</b> — where 'Save as M3U…' starts (e.g. D:\\Playlists):":
        "<b>Map voor Opslaan als</b> — waar 'Opslaan als M3U…' begint (bijv. D:\\Playlists):",
    "<b>Playlist file format</b> — what 'Save as M3U' and the exports write:":
        "<b>Bestandsformaat van afspeellijsten</b> — wat 'Opslaan als M3U' en de exports schrijven:",
    "UTF-8 (.m3u) — default": "UTF-8 (.m3u) — standaard",
    "UTF-8 with BOM (.m3u) — for Windows tools that guess ANSI":
        "UTF-8 met BOM (.m3u) — voor Windows-programma's die ANSI gokken",
    "UTF-8 (.m3u8) — the encoding named in the extension":
        "UTF-8 (.m3u8) — de codering staat in de extensie",
    "UTF-8 keeps every umlaut and is what current players read.\n"
    "Pick the BOM variant only if an older Windows tool shows 'Ã¼' instead\n"
    "of 'ü'; .m3u8 is the same UTF-8 under the extension some players expect.":
        "UTF-8 behoudt elk accent en is wat huidige spelers lezen.\n"
        "Kies de BOM-variant alleen als een ouder Windows-programma 'Ã¼' toont in plaats\n"
        "van 'ü'; .m3u8 is dezelfde UTF-8 onder de extensie die sommige spelers verwachten.",
    "<b>Search folders</b> — where else to look for a track when a playlist was written on another PC, one folder per line (e.g. F:\\my music and C:\\Users\\…\\Documents\\datein\\my music):":
        "<b>Zoekmappen</b> — waar verder naar een nummer gezocht wordt als een afspeellijst op een andere pc is geschreven, één map per regel (bijv. F:\\my music en C:\\Users\\…\\Documents\\datein\\my music):",
    "<b>Tournament playlists</b> — learned for popularity: .m3u files and/or tournament folders with copied music (e.g. H:\\DM Latein 2026):":
        "<b>Toernooiafspeellijsten</b> — geleerd voor populariteit: .m3u-bestanden en/of toernooimappen met gekopieerde muziek (bijv. H:\\DM Latein 2026):",
    "<b>What do you want to use this app for?</b>":
        "<b>Waarvoor wil je deze app gebruiken?</b>",
    "<b>Whole music repository</b> — used by global search (e.g. F:\\my music):":
        "<b>Hele muziekrepository</b> — gebruikt door globaal zoeken (bijv. F:\\my music):",
    "<b>▶ Player position</b> — where the master player stands in ▶ Playing mode:":
        "<b>▶ Positie van de speler</b> — waar de hoofdspeler staat in de modus ▶ Afspelen:",
    "<b>🌐 Language</b> — menus, buttons and dialogs:":
        "<b>🌐 Taal</b> — menu's, knoppen en dialogen:",
    "🇬🇧  English — the language the app is written in (default)":
        "🇬🇧  English — de taal waarin de app is geschreven (standaard)",
    "Every label exactly as the app ships it.":
        "Elk label precies zoals de app het levert.",
    "Menus, buttons and dialogs are translated. Track names, dance names and anything read from your files stay as they are.":
        "Menu's, knoppen en dialogen worden vertaald. Nummernamen, dansnamen en alles wat uit je bestanden wordt gelezen blijven zoals ze zijn.",
    "<b>🖥 Presenter screen</b> — the colours it wears:":
        "<b>🖥 Presentatie</b> — de kleuren die ze draagt:",
    "🖼 From a picture": "🖼 Uit een afbeelding",
    "🖼 Choose picture…": "🖼 Afbeelding kiezen…",
    "A picture behind the presenter screen: a flyer, a screenshot or a\n"
    "photo (JPEG, PNG, JFIF). It fills the screen under a veil, and the\n"
    "text takes colours that read on it. A copy is kept with the app.":
        "Een afbeelding achter het presentatiescherm: een flyer, een screenshot of een\n"
        "foto (JPEG, PNG, JFIF). Ze vult het scherm onder een sluier, en de\n"
        "tekst krijgt kleuren die er goed op leesbaar zijn. De app bewaart een kopie.",
    "No picture chosen": "Geen afbeelding gekozen",
    "Picture for the presenter screen": "Afbeelding voor het presentatiescherm",
    "🤖 Colours and font by AI":
        "🤖 Kleuren en lettertype door AI",
    "Shows the picture to the AI of ⚙ Settings → 🤖 AI (the chosen CLI\nand the host, in the order set there) and takes its colours and font\nfor the presenter screen. The model must be able to see pictures.\nThe veil stays, so the text reads.":
        "Toont de afbeelding aan de AI uit ⚙ Instellingen → 🤖 AI (de gekozen CLI\nen de aanbieder, in de volgorde die daar is ingesteld) en neemt de kleuren\nen het lettertype over voor het presentatiescherm. Het model moet\nafbeeldingen kunnen zien. De sluier blijft, zodat de tekst leesbaar is.",
    "🤖 Asking…":
        "🤖 Bezig met vragen…",
    "Colours and font by AI":
        "Kleuren en lettertype door AI",
    "The picture could not be copied:\n%s":
        "De afbeelding kon niet worden gekopieerd:\n%s",
    "The picture cannot be read.":
        "De afbeelding kan niet worden gelezen.",
    "The AI sent no colours:":
        "De AI stuurde geen kleuren:",
    "The AI did not answer:":
        "De AI heeft niet geantwoord:",
    "🤖 Landscape without text by AI":
        "🤖 Landschap zonder tekst door AI",
    "Makes the picture a wide background for the beamer, without its\ntext (date, prices), in the order of ⚙ Settings → 🤖 AI: the chosen\nCLI edits a copy with a script, an image model on OpenRouter paints\nit anew for a few cents. The result becomes the picture; every try\nturns out differently.":
        "Maakt van de afbeelding een brede achtergrond voor de beamer, zonder\nde tekst (datum, prijzen), in de volgorde uit ⚙ Instellingen → 🤖 AI: de\ngekozen CLI bewerkt een kopie met een script, een beeldmodel bij OpenRouter\nschildert hem opnieuw voor een paar cent. Het resultaat wordt de afbeelding;\nelke poging valt anders uit.",
    "🤖 Painting…":
        "🤖 Bezig met schilderen…",
    "Landscape without text by AI":
        "Landschap zonder tekst door AI",
    "＋  Save as new theme…":
        "＋  Opslaan als nieuw thema…",
    "Keeps the theme picked above under a name of your own: with a\npicture, the picture and its colours and font too. Its colours\ncan be changed by hand before saving.":
        "Bewaart het hierboven gekozen thema onder een eigen naam: met een\nafbeelding ook de afbeelding met haar kleuren en lettertype. De kleuren\nkun je vóór het opslaan met de hand aanpassen.",
    "✎  Edit colours…":
        "✎  Kleuren bewerken…",
    "Change the colours and the font of a theme of your own by hand.":
        "Pas de kleuren en het lettertype van een eigen thema met de hand aan.",
    "Only a theme of your own can be edited. Pick one in the list,\nor first keep this one with ＋ Save as new theme…":
        "Alleen een eigen thema kan worden bewerkt. Kies er een in de lijst\nof bewaar dit eerst met ＋ Opslaan als nieuw thema…",
    "Delete presenter theme":
        "Presentatiethema verwijderen",
    "Delete the presenter theme “%s”? This cannot be undone.":
        "Het presentatiethema „%s” verwijderen? Dit kan niet ongedaan worden gemaakt.",
    "Presenter theme not saved":
        "Presentatiethema niet opgeslagen",
    "The presenter themes file could not be written. The log names the reason.":
        "Het bestand met presentatiethema's kon niet worden geschreven. Het logboek noemt de reden.",
    "🖥  Presenter theme":
        "🖥  Presentatiethema",
    "Ground":
        "Achtergrond",
    "Dance now":
        "Dans nu",
    "Titles":
        "Titels",
    "Time left":
        "Resterende tijd",
    "Last seconds":
        "Laatste seconden",
    "Bar track":
        "Balk, nog te gaan",
    "Bar fill":
        "Balk, gespeeld",
    "The dance":
        "De dans",
    "Font of the dance:":
        "Lettertype van de dans:",
    "✓ Every line reads clearly against its ground.":
        "✓ Elke regel is goed leesbaar op zijn achtergrond.",
    "Saved themes are kept on this computer. An open presenter screen takes the change when ⚙ Settings is saved.":
        "Opgeslagen thema's blijven op deze computer. Een open presentatiescherm neemt de wijziging over zodra ⚙ Instellingen wordt opgeslagen.",
    "The whole screen.":
        "Het hele scherm.",
    "The running dance, and the queue rows behind the next.":
        "De lopende dans en de rijen van de wachtrij na de volgende.",
    "Song titles, headers and the elapsed time.":
        "Songtitels, kopjes en de verstreken tijd.",
    "The dance that comes next: the accent.":
        "De dans die hierna komt: de accentkleur.",
    "The remaining time.":
        "De resterende tijd.",
    "The time left blinks in this over the last seconds.":
        "In deze kleur knippert de resterende tijd in de laatste seconden.",
    "The title the evening has already spent.":
        "De titel die de avond al achter zich heeft.",
    "The lines between the queue rows, and the foot hint.":
        "De lijnen tussen de rijen van de wachtrij en de hint onderaan.",
    "The part of the progress bar still to come.":
        "Het deel van de voortgangsbalk dat nog komt.",
    "The part of the progress bar already played.":
        "Het deel van de voortgangsbalk dat al gespeeld is.",
    "How the presenter screen looks in this theme.":
        "Zo ziet het presentatiescherm eruit in dit thema.",
    'Command:':
        'Opdracht:',
    'Run with:':
        'Uitvoeren met:',
    'e.g. ollama run llama3':
        'bijv. ollama run llama3',
    "Claude login":
        'Claude-aanmelding',
    "Fills in the line for another Claude Code login on this PC (a\n~/.claude-… folder): claude then answers with that login's account.":
        'Vult de regel in voor een andere Claude Code-aanmelding op deze pc (een\nmap ~/.claude-…): claude antwoordt dan met het account van die aanmelding.',
    'own command':
        'eigen opdracht',
    'Program directly':
        'Programma direct',
    'A program of your own that answers: the question goes in on its\ninput (stdin), the answer is what it prints. It runs with your\nrights. Kept on this PC only, never in a venue pack.':
        'Een eigen programma dat antwoordt: de vraag gaat via zijn\ninvoer (stdin) erin, het antwoord is wat het afdrukt. Het draait met\njouw rechten. Alleen op deze pc bewaard, nooit in een locatiepakket.',
    "How the line is started: as a program, or read by a shell. A\nPowerShell script that reads $input gets umlauts in the console's\ncode page; a program it starts gets them unchanged.":
        'Hoe de regel wordt gestart: als programma of gelezen door een shell.\nEen PowerShell-script dat $input leest, krijgt umlauts in de codepagina\nvan de console; een programma dat het start, krijgt ze ongewijzigd.',
    "Add a presenter theme someone exported.":
        "Een presentatiethema toevoegen dat iemand heeft geëxporteerd.",
    "Save the selected theme of your own as a file, its picture\ninside, to give it to another PC or person.":
        "Sla het gekozen eigen thema op als bestand, met de afbeelding\nerin, om het aan een andere pc of persoon te geven.",
    "Import a presenter theme":
        "Een presentatiethema importeren",
    "Presenter themes (*.json)":
        "Presentatiethema's (*.json)",
    "Presenter theme not imported":
        "Presentatiethema niet geïmporteerd",
    "This file holds no presenter theme the app can use:\n%s":
        "Dit bestand bevat geen presentatiethema dat de app kan gebruiken:\n%s",
    "Export the presenter theme":
        "Het presentatiethema exporteren",
    "Presenter theme not exported":
        "Presentatiethema niet geëxporteerd",
    "<b>🎚 Accent colour</b> — the blue the buttons, sliders and the ▶ player panel are built around:":
        "<b>🎚 Accentkleur</b> — het blauw waaromheen de knoppen, schuifregelaars en het ▶ spelerpaneel zijn opgebouwd:",
    "<b>🎚 TSO pitch target</b> — which takt the 🎚 button pitches a heat to. <i>Middle of the round</i> puts the round on one takt: the takt most of its titles are on where a step of one gets the rest there cheaply (T30+T31+T31 Cha-Chas → 31), the middle of its takte where it does not (T24+T25+T25 Rumbas → 24.5, T50+T52+T52 Quicksteps → 51). Nothing moves more than a takt. A fixed takt puts every title of that dance on the same tempo instead — worth setting on the slow dances, where one takt out of 24 is twice the pitch shift one takt out of 50 is.":
        "<b>🎚 TSO-toonhoogtedoel</b> — naar welke maatslag de 🎚 knop een heat trekt. <i>Midden van de ronde</i> zet de ronde op één maatslag: de maatslag waarop de meeste titels staan, als een stap van één de rest er goedkoop heen brengt (T30+T31+T31 Cha-Cha's → 31), anders het midden van de maatslagen (T24+T25+T25 Rumba's → 24,5, T50+T52+T52 Quicksteps → 51). Niets verschuift meer dan één maatslag. Een vaste maatslag zet in plaats daarvan elke titel van die dans op hetzelfde tempo — de moeite waard bij de langzame dansen, waar één maat van 24 twee keer zoveel toonhoogteverschuiving is als één maat van 50.",
    "<b>🎛 Playsets</b> — the set buttons on the ▶ Playing panel put the controls on these values in one press:":
        "<b>🎛 Speelsets</b> — de setknoppen op het paneel ▶ Afspelen zetten de bediening met één druk op deze waarden:",
    "<b>🎨 Theme</b> — the classic light or dark, or one of the looks:":
        "<b>🎨 Thema</b> — het klassieke licht of donker, of een van de looks:",
    "<b>🎵 Check music</b> — thresholds used by the tournament checks (open decks and dragged-in files):":
        "<b>🎵 Muziek controleren</b> — drempels van de toernooicontroles (open decks en binnengesleepte bestanden):",
    "<b>🔊 Audio backend</b> — the engine every title is played through:":
        "<b>🔊 Audio-backend</b> — de engine waarmee elke titel wordt afgespeeld:",
    "Build everything on this tab in one go for a chosen library, in turn:\n"
    "🎚 librosa → 📊 loudness → 🔇 silences → 🐂 PD highlights → 🧠 MERT →\n"
    "🎼 Chroma. Reuses anything already cached and can be cancelled\n"
    "between/within steps. Read-only; your audio files are never modified.\n"
    "Skips models that aren't installed — and 🎙 Demucs vocals, which are far\n"
    "slower than the rest and stay a deliberate choice.":
        "Alles op deze tab in één keer bouwen voor een gekozen bibliotheek, om de beurt:\n"
        "🎚 librosa → 📊 luidheid → 🔇 stiltes → 🐂 PD-hoogtepunten → 🧠 MERT →\n"
        "🎼 Chroma. Hergebruikt alles wat al gecachet is en kan worden geannuleerd\n"
        "tussen en tijdens de stappen. Alleen-lezen; je audiobestanden worden nooit gewijzigd.\n"
        "Slaat niet-geïnstalleerde modellen over — en 🎙 Demucs-zang, die veel\n"
        "trager is dan de rest en een bewuste eigen keuze blijft.",
    "Chroma vectors match melody/harmony instead of sound, so the\n"
    "Similar-Tracks window can find remixes & covers of the same tune.\n"
    "librosa-only; reuses anything already cached.":
        "Chroma-vectoren vergelijken melodie/harmonie in plaats van klank, zodat\n"
        "het venster met vergelijkbare nummers remixes en covers van hetzelfde lied vindt.\n"
        "Alleen met librosa; hergebruikt alles wat al gecachet is.",
    "Close this and filter the library pane to the selected\n"
    "row's dance + class, showing only tracks you have never played.":
        "Dit sluiten en het bibliotheekpaneel filteren op dans + klasse van de\n"
        "geselecteerde rij, met alleen nummers die je nog nooit hebt gedraaid.",
    "Compute the selected similarity index over the library (global repo\n"
    "when global search is on, else the favorites library). Reuses anything\n"
    "already cached; only missing vectors are added.":
        "De gekozen overeenkomstindex over de bibliotheek berekenen (de globale repo\n"
        "als globaal zoeken aan staat, anders de favorietenbibliotheek). Hergebruikt alles\n"
        "wat al gecachet is; alleen ontbrekende vectoren worden toegevoegd.",
    "Detect the highlights of every Paso Doble in the music library\n"
    "and store them in the local database, so the highlight stop is\n"
    "armed instantly on playback (already-analyzed tracks are skipped).":
        "De hoogtepunten van elke Paso Doble in de muziekbibliotheek detecteren\n"
        "en in de lokale database opslaan, zodat de hoogtepuntstop\n"
        "bij het afspelen meteen klaarstaat (al geanalyseerde nummers worden overgeslagen).",
    "Find the silent stretches of every track of the music library\n"
    "(via ffmpeg; already-probed tracks are skipped, results are\n"
    "cached). Playback probes each new title itself — doing it up\n"
    "front keeps that decode off the disk during a tournament.":
        "De stille stukken van elk nummer in de muziekbibliotheek vinden\n"
        "(via ffmpeg; al onderzochte nummers worden overgeslagen, resultaten\n"
        "worden gecachet). Het afspelen onderzoekt elke nieuwe titel zelf — vooraf\n"
        "gedaan houdt dat het decoderen tijdens een toernooi van de schijf.",
    "Global search needs the repo's audio analyzed once (⚗ Analysis tab). Analysis only <i>reads</i> your files — it never modifies them. Results are cached, so repeat searches are fast.":
        "Globaal zoeken heeft de audio van de repo één keer geanalyseerd nodig (tab ⚗ Analyse). De analyse <i>leest</i> je bestanden alleen — ze wijzigt ze nooit. Resultaten worden gecachet, dus herhaalde zoekopdrachten zijn snel.",
    "Shorter by %s s": "%s s korter",
    "Longer by %s s — past %s the title plays to its end":
        "%s s langer — voorbij %s speelt de titel tot het einde",
    "Tempo %s %s — hold to glide": "Tempo %s %s — vasthouden om te glijden",
    "slower": "langzamer",
    "faster": "sneller",
    "How long the volume takes to ramp down to 0 when\n"
    "the play length cuts a title — half-second steps":
        "Hoe lang het volume nodig heeft om naar 0 te zakken wanneer\n"
        "de speelduur een titel afkapt — in stappen van een halve seconde",
    "Invalid rounds": "Ongeldige rondes",
    "Library gap dashboard: per dance × class — pool size, tournament-\n"
    "tempo compliance, proven/fresh split and staleness. Thin pools\n"
    "are marked red.":
        "Overzicht van gaten in de bibliotheek: per dans × klasse — poolgrootte, naleving\n"
        "van het toernooitempo, verdeling beproefd/nieuw en veroudering. Dunne pools\n"
        "zijn rood gemarkeerd.",
    "Measure each track's vocal share by actually separating the vocals\n"
    "from the music (Demucs source separation) — far more reliable than\n"
    "the tag/filename heuristics for the Vocal/Instrumental filter.\n"
    "~7 s per track, cached; already-measured tracks are skipped.":
        "Het zangaandeel van elk nummer meten door de zang echt van de\n"
        "muziek te scheiden (Demucs-bronscheiding) — veel betrouwbaarder dan\n"
        "de heuristiek op tags/bestandsnaam voor het filter Zang/Instrumentaal.\n"
        "~7 s per nummer, gecachet; al gemeten nummers worden overgeslagen.",
    "Measure the EBU R128 loudness of every track of the music\n"
    "library (via ffmpeg; already-measured tracks are skipped,\n"
    "results are cached). Enables 🔊 Equalize volume in Playing mode.":
        "De EBU R128-luidheid van elk nummer in de muziekbibliotheek\n"
        "meten (via ffmpeg; al gemeten nummers worden overgeslagen,\n"
        "resultaten worden gecachet). Maakt 🔊 Volume gelijktrekken in de afspeelmodus mogelijk.",
    "One row per competition, each in its own 📅 day deck. No title plays twice that day (Paso Doble may).":
        "Eén rij per wedstrijd, elk in een eigen 📅 dagdeck. Geen titel klinkt die dag twee keer (Paso Doble mag).",
    "More than 8 competitions share decks, with labeled round headers.":
        "Meer dan 8 wedstrijden delen decks, met gelabelde rondekoppen.",
    "↶ Undo remove":
        "↶ Herstellen",
    "Bring back the competition removed last":
        "Haalt de laatst verwijderde wedstrijd terug",
    "Only change this if the sound gives you trouble: a title that\n"
    "won't play, or the short gap a pitch change costs — the two\n"
    "engines handle that differently. Takes effect on the next start.":
        "Wijzig dit alleen als het geluid problemen geeft: een titel die\n"
        "niet speelt, of het korte gat dat een toonhoogtewijziging kost — de twee\n"
        "engines gaan daar verschillend mee om. Werkt bij de volgende start.",
    "Only the accent's own family of tints follows this colour.\n"
    "A red warning, a green proven mark and the popularity amber mean\n"
    "something, so they keep their hue.":
        "Alleen de eigen tintenfamilie van het accent volgt deze kleur.\n"
        "Een rode waarschuwing, een groen beproefd-teken en het amber van populariteit\n"
        "betekenen iets en houden daarom hun kleur.",
    "Planner only hides the tournament floor's playing panel;\n"
    "Player only hides everything that generates or checks a playlist.\n"
    "Nothing is removed — switching back brings it all straight back.":
        "Alleen planner verbergt alleen het afspeelpaneel voor de toernooivloer;\n"
        "Alleen speler verbergt alleen alles wat een afspeellijst genereert of controleert.\n"
        "Er wordt niets verwijderd — terugschakelen brengt alles meteen terug.",
    "Playlists still build and play without it. These need it and stay unavailable:<ul><li>analysing the library — tempo, similar tracks</li><li>🔊 loudness levelling (EBU R128)</li><li>🔇 silence detection at the start and end of a track</li></ul>":
        "Afspeellijsten kunnen ook zonder worden gemaakt en afgespeeld. Dit heeft het nodig en blijft niet beschikbaar:<ul><li>de bibliotheek analyseren — tempo, vergelijkbare nummers</li><li>🔊 luidheid gelijktrekken (EBU R128)</li><li>🔇 stiltedetectie aan begin en einde van een nummer</li></ul>",
    "Re-read every M3U and tournament music folder in the tournament\n"
    "playlist folder and rebuild the popularity / co-occurrence index from\n"
    "it — WITHOUT rescanning files or audio. Use after exporting a played\n"
    "tournament so it counts right away.":
        "Elke M3U en elke toernooimuziekmap in de toernooi-afspeellijstmap\n"
        "opnieuw inlezen en de index voor populariteit / samen voorkomen daaruit\n"
        "opnieuw opbouwen — ZONDER bestanden of audio opnieuw in te lezen. Gebruik dit na\n"
        "het exporteren van een gespeeld toernooi, zodat het meteen meetelt.",
    "Remove cached rows for music files that no longer exist (features,\n"
    "embeddings, loudness, …) and compact the database file (VACUUM).\n"
    "Slow on a big library; refuses to run when the music drive looks\n"
    "unmounted so cached analysis can't be wiped by accident.":
        "Gecachete rijen verwijderen voor muziekbestanden die niet meer bestaan (kenmerken,\n"
        "embeddings, luidheid, …) en het databasebestand comprimeren (VACUUM).\n"
        "Traag bij een grote bibliotheek; weigert te draaien als de muziekschijf\n"
        "niet gekoppeld lijkt, zodat de opgeslagen analyse niet per ongeluk wordt gewist.",
    "Run librosa on the favorites library's MP3 files not yet cached.\n"
    "Required for timbral similarity scoring; when everything is cached\n"
    "a click offers a full re-analysis (e.g. after a tempo-method change).":
        "librosa laten lopen over de nog niet gecachete MP3-bestanden van de favorietenbibliotheek.\n"
        "Nodig voor de timbre-overeenkomstscore; als alles gecachet is\n"
        "biedt een klik een volledige heranalyse aan (bijv. na een wijziging van de tempomethode).",
    "Scan the whole repository and analyze any files not yet cached, using the\n"
    "fast librosa timbre+rhythm features (the default similarity method).\n"
    "Read-only; runs in the background and can be left to finish.":
        "De hele repository doorzoeken en alle nog niet gecachete bestanden analyseren, met de\n"
        "snelle librosa-kenmerken voor timbre+ritme (de standaardmethode voor overeenkomst).\n"
        "Alleen-lezen; draait op de achtergrond en kan worden afgemaakt.",
    "Takes effect after restarting the app. If the sound stays away afterwards, switch back here — the setting is only read at start, so nothing else in the app depends on it.":
        "Werkt na een herstart van de app. Blijft het geluid daarna weg, schakel hier dan terug — de instelling wordt alleen bij het starten gelezen, dus verder hangt niets in de app ervan af.",
    "🐂 Each set carries its own Paso Doble values. Under 🏆 the highlight stop is <i>off</i> by default: the detection is not good enough yet to cut a competition Paso Doble on, and a heat stopped in the wrong bar is danced twice. Under 🎉 it stops after the 2nd highlight and waits 1 s, under 🏃 2 s, so the couples can take their position.":
        "Elke set heeft zijn eigen 🐂 Paso Doble-waarden. Onder 🏆 staat de stop op het hoogtepunt standaard <i>uit</i>: de herkenning is nog niet goed genoeg om een wedstrijd-Paso Doble daarop af te kappen, en een ronde die in de verkeerde maat stopt wordt twee keer gedanst. Onder 🎉 stopt hij na het 2e hoogtepunt en wacht 1 s, onder 🏃 2 s, zodat de paren hun positie kunnen innemen.",
    "Shut the music off at the chosen highlight instead of\nthe play length. On by default: at a party the\nPaso Doble ends on its 2nd highlight.":
        "De muziek op het gekozen hoogtepunt stoppen in plaats van\nop de speelduur. Standaard aan: op een feest eindigt de\nPaso Doble op zijn 2e hoogtepunt.",
    "Hold a Paso Doble back this long before the music\nstarts, so the couples can take their position.":
        "Een Paso Doble zo lang tegenhouden voordat de muziek\nbegint, zodat de paren hun positie kunnen innemen.",
    "🐂  Paso Doble: stop after highlight":
        "🐂  Paso Doble: stop na hoogtepunt",
    "Shut the music off at the chosen highlight instead of\nthe play length. Off by default: a highlight detected\nin the wrong bar cuts the heat short.":
        "De muziek op het gekozen hoogtepunt stoppen in plaats van\nop de speelduur. Standaard uit: een hoogtepunt dat in de\nverkeerde maat wordt herkend, kapt de ronde te vroeg af.",
    "Hold a Paso Doble back this long before the music\nstarts. 0 s = at once: at a competition the couples\nstand before the music, the chairman's call is the wait.":
        "Een Paso Doble zo lang tegenhouden voordat de muziek\nbegint. 0 s = meteen: op een wedstrijd staan de paren klaar\nvoor de muziek, de oproep van de wedstrijdleider is het wachten.",
    "Theme, accent and language are read when the app starts, so a change takes effect after a restart — you are asked once you save.":
        "Thema, accent en taal worden gelezen als de app start, dus een wijziging werkt na een herstart — dat wordt je gevraagd zodra je opslaat.",
    "Keep the German dance and round names on a screen in another language (Langsamer Walzer, Vorrunde, Standardrunde 1, Eintanzen …)":
        "De Duitse dans- en rondenamen behouden op een scherm in een andere taal (Langsamer Walzer, Vorrunde, Standardrunde 1, Eintanzen …)",
    "On: the presenter screen and the recorded announcements are German too, a 🤸 practice list is called Eintanzen, also in its saved file, and the tempo rules are named TSO (off: WDSF CR).\n"
    "Off: Slow Waltz, Round 1, Standard round 1, Practice … — the playlists and exports keep the German dance and round names either way.":
        "Aan: ook het presentatiescherm en de opgenomen aankondigingen zijn in het Duits, een 🤸 oefenlijst heet Eintanzen, ook in het opgeslagen bestand, en de temporegels heten TSO (uit: WDSF CR).\n"
        "Uit: Slow Waltz, Round 1, Standard round 1, Oefenen … — de afspeellijsten en exports houden in elk geval de Duitse dans- en rondenamen.",
    "You can change this later under ⚙ Settings → ⚙ General.":
        "Je kunt dit later wijzigen onder ⚙ Instellingen → ⚙ Algemeen.",
    "lower": "laag",
    "middle": "midden",
    "upper": "hoog",
    "⚠️  <b>ffmpeg is not installed on this computer.</b>":
        "⚠️  <b>ffmpeg is niet geïnstalleerd op deze computer.</b>",
    "🌐  Global search — match dropped files against the whole repository (default: favorites library only)":
        "🌐  Globaal zoeken — neergezette bestanden vergelijken met de hele repository (standaard: alleen de favorietenbibliotheek)",
    "🎧  Preview player":
        "🎧  Voorbeeldspeler",
    "Floats a mini player (seek / skip / volume) over the deck when a ▶ button is clicked.":
        "Toont een minispeler (spoelen / overslaan / volume) boven het deck als op een ▶-knop wordt geklikt.",
    "🐘 Heavy — AI models, needs the FULL build (or the requirements-full.txt extras)":
        "🐘 Zwaar — AI-modellen, vereist de VOLLEDIGE build (of de extra's uit requirements-full.txt)",
    "🔇  Release the sound card between titles":
        "🔇  De geluidskaart tussen titels vrijgeven",
    "Takes away the hiss an onboard output puts on the PA while the app holds it open.":
        "Haalt de ruis weg die een onboard-uitgang op de geluidsinstallatie zet zolang de app hem openhoudt.",
    "🔕  Mute system sounds while the evening runs":
        "🔕  Systeemgeluiden dempen zolang de avond loopt",
    "No error ding or notification chime over the speakers.":
        "Geen foutpiep of meldingsgeluid over de luidsprekers.",
    "⚠️ The settings could not be saved — is the settings folder writable and the disk not full?":
        "⚠️ De instellingen konden niet worden opgeslagen — is de instellingenmap schrijfbaar en de schijf niet vol?",
    "🔧 “%s” is damaged and plays from a repaired copy — replace the file at its source.":
        "🔧 ‘%s’ is beschadigd en speelt vanaf een gerepareerde kopie — vervang het bestand bij de bron.",
    "🐞  Send error reports — when the app hits an error, send its technical details to the developer":
        "🐞  Foutrapporten versturen — als de app een fout tegenkomt, de technische details naar de ontwikkelaar sturen",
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
        "Gaat naar het GlitchTip-project van de ontwikkelaar (app.glitchtip.com),\n"
        "dat ook het IP-adres ziet waar een rapport vandaan komt.\n"
        "\n"
        "Verstuurd: de fout en waar in het programma die gebeurde, de laatste\n"
        "logregels ervoor (die kunnen de spelende titel noemen),\n"
        "het besturingssysteem en de app-versie.\n"
        "\n"
        "Niet verstuurd: je muziek, je afspeellijsten, de naam van je computer.\n"
        "Je gebruikersmap wordt uit elk pad geknipt.\n"
        "\n"
        "Standaard uit. Geldt zodra je opslaat.",
    "Error reports": "Foutrapporten",
    "Send error reports to the developer?":
        "Foutrapporten naar de ontwikkelaar sturen?",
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
        "Als de app een fout tegenkomt, kan hij de technische details\n"
        "naar het GlitchTip-project van de ontwikkelaar (app.glitchtip.com) sturen,\n"
        "zodat de fout wordt verholpen. GlitchTip ziet daarbij ook het IP-adres\n"
        "waar een rapport vandaan komt.\n"
        "\n"
        "Verantwoordelijk: marcelkb, de ontwikkelaar. Vragen over je gegevens\n"
        "of het verwijderen van rapporten: github.com/dancesport-dj/DanceSportPlayer/issues\n"
        "\n"
        "Verstuurd: de fout en waar in het programma die gebeurde, de laatste\n"
        "logregels ervoor (die kunnen de spelende titel noemen),\n"
        "het besturingssysteem en de app-versie.\n"
        "\n"
        "Niet verstuurd: je muziek, je afspeellijsten, de naam van je computer.\n"
        "Je gebruikersmap wordt uit elk pad geknipt.\n"
        "\n"
        "Je kunt dit altijd wijzigen onder ⚙ Instellingen → ⚙ Algemeen.",
    "Send reports": "Rapporten versturen",
    "Don't send": "Niet versturen",
    "Once per start, the app asks GitHub (api.github.com) for the latest\n"
    "release. The request carries nothing about you or your music; GitHub\n"
    "sees the IP address it comes from. A newer version is announced once,\n"
    "with a link to its download page. Nothing is downloaded or installed unless you ask.\n"
    "\n"
    "You can change this at any time under ⚙ Settings → ⚙ General.":
        "Eén keer per start vraagt de app GitHub (api.github.com) naar de\n"
        "nieuwste release. Het verzoek bevat niets over jou of je muziek; GitHub\n"
        "ziet het IP-adres waar het vandaan komt. Een nieuwere versie wordt één\n"
        "keer aangekondigd, met een link naar de downloadpagina. Er wordt niets\n"
        "gedownload of geïnstalleerd, tenzij je erom vraagt.\n"
        "\n"
        "Je kunt dit altijd wijzigen onder ⚙ Instellingen → ⚙ Algemeen.",
    "New versions": "Nieuwe versies",
    "Tell you when a new version is out?": "Je laten weten wanneer er een nieuwe versie is?",
    "Check for new versions": "Naar nieuwe versies zoeken",
    "Don't check": "Niet zoeken",
    "🔔  Check for new versions — once per start, ask GitHub whether a newer release is out":
        "🔔  Naar nieuwe versies zoeken — één keer per start GitHub vragen of er een nieuwere release is",
    "Asks api.github.com for the latest release. The request carries\n"
    "nothing about you or your music; GitHub sees the IP address it\n"
    "comes from. A newer version is announced once, with a link to\n"
    "its download page. Nothing is downloaded or installed unless you ask.\n"
    "\n"
    "Off by default. Applies from the next start.":
        "Vraagt api.github.com naar de nieuwste release. Het verzoek bevat niets\n"
        "over jou of je muziek; GitHub ziet het IP-adres waar het vandaan komt.\n"
        "Een nieuwere versie wordt één keer aangekondigd, met een link naar de\n"
        "downloadpagina. Er wordt niets gedownload of geïnstalleerd, tenzij je erom vraagt.\n"
        "\n"
        "Standaard uit. Geldt vanaf de volgende start.",
    "New version": "Nieuwe versie",
    "Version %s is out.": "Versie %s is uit.",
    "You are running %s. The download page lists what changed.":
        "Je gebruikt %s. De downloadpagina vermeldt wat er veranderd is.",
    "🔔  Check for updates":
        "🔔  Naar updates zoeken",
    "Only a release build with internet access can check.":
        "Alleen een releasebuild met internettoegang kan zoeken.",
    "Asking GitHub…":
        "GitHub wordt gevraagd…",
    "GitHub could not be reached. Try again later.":
        "GitHub was niet bereikbaar. Probeer het later opnieuw.",
    "You have the latest version (%s).":
        "Je hebt de nieuwste versie (%s).",
    "Download and install":
        "Downloaden en installeren",
    "Downloading version %s …":
        "Versie %s wordt gedownload…",
    "Preparing version %s for the install …":
        "Versie %s wordt voorbereid voor de installatie…",
    "The update could not be downloaded:\n%s\n\nOpen the download page instead?":
        "De update kon niet worden gedownload:\n%s\n\nDe downloadpagina openen?",
    "Version %s is downloaded. The app closes, installs it and starts again.\n\nInstall now?":
        "Versie %s is gedownload. De app sluit, installeert hem en start opnieuw.\n\nNu installeren?",
    "Could not start the setup — please start the app again yourself.":
        "De installatie kon niet starten — start de app zelf opnieuw.",
    "Open download page": "Downloadpagina openen",
    "The music and the computer share the one sound card, so every\n"
    "sound the system makes goes out over the PA too.\n"
    "\n"
    "Muted all through Playing mode and whenever something plays,\n"
    "put back when you return to planning or close the app.\n"
    "Windows: the System Sounds slider of the volume mixer.\n"
    "macOS: the alert volume. Linux (GNOME): event sounds.":
        "De muziek en de computer delen één geluidskaart, dus elk\n"
        "geluid van het systeem gaat ook over de geluidsinstallatie.\n"
        "\n"
        "Gedempt in de hele afspeelmodus en telkens als er iets speelt,\n"
        "teruggezet als je terugkeert naar plannen of de app sluit.\n"
        "Windows: de schuif Systeemgeluiden in het volumemengpaneel.\n"
        "macOS: het waarschuwingsvolume. Linux (GNOME): gebeurtenisgeluiden.",
    "🧭 Fix paths tries the Reference path first and then these folders,\n"
    "in order, cutting the foreign path down until what is left lands on a\n"
    "real file underneath one of them. A path is only ever rewritten to a\n"
    "file that is actually there.":
        "🧭 Paden herstellen probeert eerst het referentiepad en dan deze mappen,\n"
        "op volgorde, en kort het vreemde pad in tot wat overblijft op een\n"
        "echt bestand onder een ervan uitkomt. Een pad wordt alleen herschreven\n"
        "naar een bestand dat er echt is.",
    "Drag <b>.m3u playlists</b> here (audio files work too) to check whether any of their tracks are duplicates of <b>each other</b> — across the dropped playlists, by audio content, else title.":
        "Sleep hier <b>.m3u-afspeellijsten</b> naartoe (audiobestanden kan ook) om te controleren of nummers <b>onderling</b> dubbel zijn — over de neergezette afspeellijsten heen, op audio-inhoud, anders op titel.",
    "Drop a <b>reference playlist</b> (.m3u) and the <b>tournament files</b> (.m3u playlists or audio) below. The reference is compared against the tournament tracks and every <b>hard duplicate</b> (byte-identical audio) is removed; the leftover <b>unused</b> tracks are exported to a new .m3u. <span style='color:#666'>Paso Doble is excluded from the comparison and always kept.</span>":
        "Zet hieronder een <b>referentie-afspeellijst</b> (.m3u) en de <b>toernooibestanden</b> (.m3u-afspeellijsten of audio) neer. De referentie wordt vergeleken met de toernooinummers en elk <b>hard duplicaat</b> (byte-identieke audio) wordt verwijderd; de overgebleven <b>ongebruikte</b> nummers worden naar een nieuwe .m3u geëxporteerd. <span style='color:#666'>Paso Doble valt buiten de vergelijking en blijft altijd staan.</span>",
    "Duplicate songs across your open playlist(s), in playlist order.<br><span style='color:#666'>🟰 <b>Exact</b> = identical audio. ≈ <b>Similar</b> = same title, a different recording. Keep the ones you want; switch the others to <b>Replace</b> and pick a track for each, or to <b>Remove</b>.</span>":
        "Dubbele nummers in je open afspeellijst(en), in de volgorde van de afspeellijst.<br><span style='color:#666'>🟰 <b>Exact</b> = identieke audio. ≈ <b>Vergelijkbaar</b> = dezelfde titel, een andere opname. Houd de gewenste; zet de andere op <b>Vervangen</b> en kies voor elk een nummer, of op <b>Verwijderen</b>.</span>",
    "Every copy of this song is already controlled by the within-playlist\n"
    "section above, so there is nothing left to resolve on this row.":
        "Elke kopie van dit nummer wordt al geregeld door het onderdeel\n"
        "‘binnen de afspeellijst’ hierboven, dus op deze regel valt niets meer op te lossen.",
    "Export unused tracks": "Ongebruikte nummers exporteren",
    "No hard duplicates of the tournament files were found in the reference — nothing to remove.":
        "Er zijn geen harde duplicaten van de toernooibestanden in de referentie gevonden — niets te verwijderen.",
    "Nothing to change — no occurrence is set to Replace or Remove.":
        "Niets te wijzigen — geen enkel voorkomen staat op Vervangen of Verwijderen.",
    "Reference base": "Referentiebasis",
    "Resolve duplicates": "Duplicaten oplossen",
    "Sort the exported tracks by dance?\n"
    "\n"
    "(%s)":
        "De geëxporteerde nummers op dans sorteren?\n"
        "\n"
        "(%s)",
    "The reference base must be a single .m3u playlist.":
        "De referentiebasis moet één .m3u-afspeellijst zijn.",
    "This list holds some titles more than once.<br><span style='color:#666'>For each title, pick the file to keep — the others are removed. <b>Keep all</b> leaves that title alone.</span>":
        "Deze lijst bevat sommige titels meer dan eens.<br><span style='color:#666'>Kies per titel het bestand dat blijft — de andere worden verwijderd. <b>Alle houden</b> laat die titel met rust.</span>",
    "Browse by library category — 🏆 Tournament hides the non-tournament\n"
    "folders (anthems, background, wrong-tempo, duplicates, seasonal);\n"
    "pick a category to look only at those (handy for parties).":
        "Bladeren op bibliotheekcategorie — 🏆 Toernooi verbergt de mappen\n"
        "die niet voor toernooien zijn (hymnes, achtergrond, verkeerd tempo,\n"
        "duplicaten, seizoensgebonden); kies een categorie om alleen die te zien (handig voor feesten).",
    "Drag a track onto a deck or wishlist to use it.\n"
    "▶ to preview · right-click for more · a double-click opens it in\n"
    "the system's music player if ⚙ Settings say so.":
        "Sleep een nummer naar een deck of wensenlijst om het te gebruiken.\n"
        "▶ om voor te luisteren · rechtsklik voor meer · een dubbelklik opent het in\n"
        "de muziekspeler van het systeem als ⚙ Instellingen dat zeggen.",
    "Only tracks suited for one of the ticked starting classes\n(tick several; tracks without a class tag show only with all classes)":
        "Alleen nummers die passen bij een van de aangevinkte startklassen\n(meerdere mogelijk; nummers zonder klasse alleen bij alle klassen)",
    "Only tracks whose file was created in the library that\n"
    "recently. Combine with ✦ Never played to see what you\n"
    "copied in but have never actually used.":
        "Alleen nummers waarvan het bestand zo recent in de bibliotheek\n"
        "is aangemaakt. Combineer met ✦ Nooit gespeeld om te zien wat je\n"
        "erin hebt gekopieerd maar nooit echt hebt gebruikt.",
    "Show only tracks not already used in any open playlist deck —\n"
    "handy for finding fresh music while building rounds.":
        "Alleen nummers tonen die nog in geen enkel open afspeellijstdeck\n"
        "staan — handig om verse muziek te vinden bij het bouwen van rondes.",
    "Substring of the title, the artist, or a comment marker\n"
    "(vocal_f, classic, eintanzen, …)":
        "Deel van de titel, de artiest of een commentaarmarkering\n"
        "(vocal_f, classic, eintanzen, …)",
    "proven": "beproefd",
    "rare": "zeldzaam",
    "Audio analysis unavailable": "Audioanalyse niet beschikbaar",
    "Audio cache not ready yet — try again shortly.":
        "De audiocache is nog niet klaar — probeer het zo opnieuw.",
    "Build ALL caches": "ALLE caches bouwen",
    "Build all caches": "Alle caches bouwen",
    "Analyze loudness": "Luidheid analyseren",
    "Analyze vocals (Demucs)": "Zang analyseren (Demucs)",
    "No Paso Doble tracks in the library.":
        "Geen Paso Doble-nummers in de bibliotheek.",
    "Probe silences": "Stiltes onderzoeken",
    "Re-analyze Audio": "Audio opnieuw analyseren",
    "Redo the 🐂 auto-detection for the whole library — for after the\n"
    "detector changed. Hand-set 🎯 marks are kept untouched.":
        "De automatische 🐂-herkenning opnieuw draaien voor de hele bibliotheek —\n"
        "voor als de detector is veranderd. Met de hand gezette 🎯-markeringen blijven onaangeroerd.",
    "The music library is not loaded yet.":
        "De muziekbibliotheek is nog niet geladen.",
    "ffmpeg was not found (neither on PATH nor the copy bundled\n"
    "with the project) — loudness cannot be measured.":
        "ffmpeg is niet gevonden (niet op PATH en ook niet de kopie die\n"
        "bij het project zit) — de luidheid kan niet worden gemeten.",
    "ffmpeg was not found (neither on PATH nor the copy bundled\n"
    "with the project) — silences cannot be probed.":
        "ffmpeg is niet gevonden (niet op PATH en ook niet de kopie die\n"
        "bij het project zit) — stiltes kunnen niet worden onderzocht.",
    "Clear playlists": "Afspeellijsten leegmaken",
    "Clear tournament day": "Toernooidag leegmaken",
    "Close tournament day": "Toernooidag sluiten",
    "Competition name (empty = default):":
        "Naam van de wedstrijd (leeg = standaard):",
    "Competition name:": "Naam van de wedstrijd:",
    "Free order": "Vrije volgorde",
    "None of these tracks says which dance it is, so there is no grid to build from them — the list stays a free running order.":
        "Geen van deze nummers zegt welke dans het is, dus er valt geen raster van te bouwen — de lijst blijft een vrije speelvolgorde.",
    "New tournament day": "Nieuwe toernooidag",
    "Rename tournament day": "Toernooidag hernoemen",
    "Rename tab": "Tab hernoemen",
    "Name (empty = default):": "Naam (leeg = standaard):",
    "Shuffle — the whole list at random, or refresh the proven\nstart with titles from further down (asks how).":
        "Schudden — de hele lijst willekeurig, of het beproefde begin\nopfrissen met titels van verder onderaan (vraagt hoe).",
    "🔀  Shuffle the party list":
        "🔀  Feestlijst schudden",
    "🎲  Random — the whole list in a fresh order":
        "🎲  Willekeurig — de hele lijst in een nieuwe volgorde",
    "♻  Refresh — keep the proven start, bring in titles from below":
        "♻  Opfrissen — het beproefde begin houden, titels van onderaan erbij halen",
    "Refresh":
        "Opfrissen",
    "Proven start: the first":
        "Beproefd begin: de eerste",
    "titles, of them keep":
        "titels, daarvan houden",
    "Keep the order — a title makes room for one of the same dance\nin its place (otherwise the start is shuffled again)":
        "Volgorde houden — een titel maakt plaats voor een van dezelfde dans\nop zijn plek (anders wordt het begin opnieuw geschud)",
    "→ %d of the first %d titles come from further down the list,\nthe never played first, then the longest unheard":
        "→ %d van de eerste %d titels komen van verder onderaan de lijst,\neerst de nooit gespeelde, dan de langst niet gehoorde",
    "♻ %s refreshed — %d of the first %d titles came from below, %d of them not played on the ticked evenings":
        "♻ %s opgefrist — %d van de eerste %d titels kwamen van onderaan, %d daarvan niet gespeeld op de aangevinkte avonden",
    "Heard by these guests on (📜 play log)":
        "Al gehoord door deze gasten op (📜 speellog)",
    "No evening in the play log yet — every title counts as fresh.":
        "Nog geen avond in het speellog — elke titel telt als nieuw.",
    "%d titles":
        "%d titels",
    "Total play time of this playlist\n"
    "(↳ backup rows not counted — they only play as stand-ins)\n"
    "Click ▸ for the songs per dance":
        "Totale speelduur van deze afspeellijst\n"
        "(↳ reserveregels tellen niet mee — die spelen alleen als invaller)\n"
        "Klik op ▸ voor de nummers per dans",
    "Every similar track is already in an open playlist.":
        "Elk vergelijkbaar nummer staat al in een open afspeellijst.",
    "No similar tracks found — the song may not be audio-analyzed yet.":
        "Geen vergelijkbare nummers gevonden — het nummer is misschien nog niet geanalyseerd.",
    "Replace duplicate": "Duplicaat vervangen",
    "Audio index": "Audio-index",
    "Audio index ready": "Audio-index klaar",
    "Build audio index": "Audio-index bouwen",
    "Embedding index error": "Fout in de embedding-index",
    "Favorites library isn't loaded yet.":
        "De favorietenbibliotheek is nog niet geladen.",
    "The whole-repository library isn't loaded yet. Drop a file (or build the librosa index over the repository) once to load it, then retry.":
        "De bibliotheek van de hele verzameling is nog niet geladen. Zet één keer een bestand neer (of bouw de librosa-index over de verzameling) om hem te laden en probeer het dan opnieuw.",
    "Titles saved with their own path": "Titels met hun eigen pad opgeslagen",
    "Save Error": "Fout bij opslaan",
    "Save as M3U": "Opslaan als M3U",
    "This deck is empty.": "Dit deck is leeg.",
    "Fold this playlist to a tab —\n"
    "the other open playlists get its space.":
        "Deze afspeellijst tot een tabblad inklappen —\n"
        "de andere open afspeellijsten krijgen de ruimte.",
    "AI playlist": "AI-afspeellijst",
    "AI playlist failed": "AI-afspeellijst mislukt",
    "All picks are TSO-conform (T24 Rumba / T58-59 Paso allowed, like the normal playlist).":
        "Alle keuzes zijn TSO-conform (T24 Rumba / T58-59 Paso toegestaan, zoals bij de normale afspeellijst).",
    "Cap the party-list length — handy when drawing from the whole library.\n"
    "The round it lands in is played out, so the list can run a title or two over.\n"
    "0 = No limit (use every eligible track).":
        "De lengte van de feestlijst begrenzen — handig als je uit de hele bibliotheek put.\n"
        "De ronde waarin de grens valt wordt uitgespeeld, dus de lijst kan een titel of twee langer zijn.\n"
        "0 = Geen grens (elk geschikt nummer gebruiken).",
    "Choose an .m3u file first.": "Kies eerst een .m3u-bestand.",
    "Day plan": "Dagplan",
    "Draw from your library, exactly like the left panel's Favorites mode.":
        "Uit je bibliotheek putten, precies zoals de modus Favorieten van het linkerpaneel.",
    "Draw only from the tracks currently parked in your open ⭐ wishlists.":
        "Alleen putten uit de nummers die nu in je open ⭐ wensenlijsten staan.",
    "Practice Error": "Oefenfout",
    "Enter a valid round pattern (e.g. 6-3-2-1).":
        "Voer een geldig rondeschema in (bijv. 6-3-2-1).",
    "Generate Error": "Fout bij genereren",
    "History Error": "Fout in de geschiedenis",
    "Library gaps": "Gaten in de bibliotheek",
    "No Competition": "Geen wedstrijd",
    "No Dances": "Geen dansen",
    "No Matches": "Geen treffers",
    "No Rounds": "Geen rondes",
    "No Theme": "Geen thema",
    "No candidate tracks for those settings — check the dances, the\n"
    "start class and that the library actually holds those tempos.":
        "Geen kandidaat-nummers voor deze instellingen — controleer de dansen, de\n"
        "startklasse en of de bibliotheek die tempo's echt heeft.",
    "No matching tracks for the chosen options — check the class, the source and that the library / .m3u actually has those dances.":
        "Geen passende nummers voor de gekozen opties — controleer de klasse, de bron en of de bibliotheek / .m3u die dansen echt heeft.",
    "No resolvable tracks in %s.":
        "Geen enkel nummer in %s kon worden gevonden.",
    "Error loading library:\n%s":
        "Fout bij het laden van de bibliotheek:\n%s",
    "🧭  1 track in %s named a folder this machine does not have. It was found under the search folders and the deck points at that file now.":
        "🧭  1 nummer uit %s stond in een map die deze computer niet heeft. Het is in de zoekmappen gevonden en de afspeellijst verwijst nu naar dat bestand.",
    "🧭  %d tracks in %s named a folder this machine does not have. They were found under the search folders and the deck points at those files now.":
        "🧭  %d nummers uit %s stonden in een map die deze computer niet heeft. Ze zijn in de zoekmappen gevonden en de afspeellijst verwijst nu naar die bestanden.",
    "⚠  1 track could not be found at all — that slot stays in the deck but has no file.\nAdd the folder your music is in under Settings → search folders, then import again.":
        "⚠  1 nummer is nergens gevonden. De plek blijft in de afspeellijst, maar zonder bestand.\nVoeg de map met je muziek toe onder Instellingen → zoekmappen en importeer opnieuw.",
    "⚠  %d tracks could not be found at all — those slots stay in the deck but have no file.\nAdd the folder your music is in under Settings → search folders, then import again.":
        "⚠  %d nummers zijn nergens gevonden. De plekken blijven in de afspeellijst, maar zonder bestand.\nVoeg de map met je muziek toe onder Instellingen → zoekmappen en importeer opnieuw.",
    "No resolvable tracks in that .m3u file.":
        "Geen enkel nummer in dat .m3u-bestand kon worden gevonden.",
    "Paste a schedule and click 'Parse schedule', then pick a competition.":
        "Plak een schema, klik op ‘Schema lezen’ en kies dan een wedstrijd.",
    "Pick at least Standard or Latin dances.":
        "Kies ten minste Standard- of Latin-dansen.",
    "Please select a theme.": "Kies een thema.",
    "Please select at least one dance.": "Kies ten minste één dans.",
    "Replace day plan": "Dagplan vervangen",
    "Share of slots that lean FRESH (least-played) instead of proven favourites.\n"
    "Higher = more never/barely-played tracks — at 100 % the list is\n"
    "built from the least-played tracks upward (not just the few with zero plays).":
        "Aandeel van de plaatsen dat naar VERS (minst gespeeld) neigt in plaats van naar beproefde favorieten.\n"
        "Hoger = meer nooit of nauwelijks gespeelde nummers — bij 100 % wordt de lijst\n"
        "opgebouwd vanaf de minst gespeelde nummers (niet alleen de paar zonder enige keer).",
    "The Tournament-day tab still holds an earlier day plan.\n"
    "\n"
    "Replace it with the new one?":
        "Het tabblad Toernooidag bevat nog een eerder dagplan.\n"
        "\n"
        "Vervangen door het nieuwe?",
    "The library is still loading — try again in a moment.":
        "De bibliotheek wordt nog geladen — probeer het zo opnieuw.",
    "The model answered, but none of its picks matched the\n"
    "catalog. Try again — or lower the round count.":
        "Het model antwoordde, maar geen van zijn keuzes paste bij de\n"
        "catalogus. Probeer het opnieuw — of verlaag het aantal rondes.",
    "The model answered, but none of its picks matched the catalog.":
        "Het model antwoordde, maar geen van zijn keuzes paste bij de catalogus.",
    "The selected competition has no valid heat counts.":
        "De gekozen wedstrijd heeft geen geldige aantallen heats.",
    "The wish list is empty — write the titles you want, one\n"
    "per line or a column per dance.":
        "De wensenlijst is leeg — schrijf de gewenste titels op, één\n"
        "per regel of een kolom per dans.",
    "Theme Error": "Themafout",
    "Upper limit. The list stops here or when the TSO-conform pool runs dry — whichever comes first.":
        "Bovengrens. De lijst stopt hier of als de TSO-conforme pool op is — wat het eerst gebeurt.",
    "Your open wishlists are empty — park some tracks there first.":
        "Je open wensenlijsten zijn leeg — zet daar eerst wat nummers neer.",
    "🆕 This competition has no saved work yet — press ⚡ Generate from History to seed it":
        "🆕 Voor deze wedstrijd is nog niets opgeslagen — druk op ⚡ Genereren uit geschiedenis om te beginnen",
    "🏆  Practice for a tournament class (round-robin through the class's dances)":
        "🏆  Oefenen voor een toernooiklasse (de dansen van de klasse om de beurt)",
    "Analysis Error": "Analysefout",
    "Build librosa index": "librosa-index bouwen",
    "Clean up database": "Database opruimen",
    "Could not start a new instance — please start the app again yourself.":
        "Kon geen nieuwe instantie starten — start de app zelf opnieuw.",
    "Finding similar tracks for a file needs librosa + ffmpeg.\n"
    "Install them, then retry.":
        "Vergelijkbare nummers voor een bestand zoeken vereist librosa + ffmpeg.\n"
        "Installeer ze en probeer het opnieuw.",
    "Global Index Error": "Fout in de globale index",
    "Global search": "Globaal zoeken",
    "Library Load Error": "Fout bij laden van de bibliotheek",
    "Re-learn playlists": "Afspeellijsten opnieuw leren",
    "Set a valid music repository folder first.":
        "Stel eerst een geldige map voor de muziekverzameling in.",
    "Set a valid music repository folder in ⚙ Settings first.":
        "Stel eerst in ⚙ Instellingen een geldige map voor de muziekverzameling in.",
    "Settings saved": "Instellingen opgeslagen",
    "Similar Tracks": "Vergelijkbare nummers",
    "The favorites library path changed.\n"
    "Restart the app to load the new library.":
        "Het pad van de favorietenbibliotheek is gewijzigd.\n"
        "Start de app opnieuw om de nieuwe bibliotheek te laden.",
    "Couldn't detect any danceable tracks in that playlist.":
        "Er kon geen dansbaar nummer in die afspeellijst worden herkend.",
    "Import Error": "Importfout",
    "Import M3U": "M3U importeren",
    "Not enough free playlists": "Niet genoeg vrije afspeellijsten",
    "Nothing imported": "Niets geïmporteerd",
    "Remove from the playlist(s) — the slot stays empty (Ctrl+Z undoes)":
        "Uit de afspeellijst(en) verwijderen — de plek blijft leeg (Ctrl+Z maakt het ongedaan)",
    "Drop <b>.m3u playlists</b> here — only playlists carry track paths to fix.":
        "Zet hier <b>.m3u-afspeellijsten</b> neer — alleen afspeellijsten bevatten nummerpaden om te corrigeren.",
    "Fix & overwrite": "Corrigeren & overschrijven",
    "Fix paths": "Paden corrigeren",
    "No track paths that can be re-rooted under the search folders.":
        "Geen nummerpaden die onder de zoekmappen opnieuw te koppelen zijn.",
    "Set a Reference path or a search folder in Settings before fixing dropped playlists.":
        "Stel in Instellingen een referentiepad of een zoekmap in voordat je neergezette afspeellijsten corrigeert.",
    "⚠  No <b>search folder</b> set — open Settings and name the base folder(s) the music lives in on this PC.":
        "⚠  Geen <b>zoekmap</b> ingesteld — open Instellingen en geef de basismap(pen) op waarin de muziek op deze pc staat.",
    "Nothing to print — no songs found.":
        "Niets af te drukken — geen nummers gevonden.",
    "Print playlist": "Afspeellijst afdrukken",
    "Add folder": "Map toevoegen",
    "No alternative Practice track found.":
        "Geen ander oefennummer gevonden.",
    "No alternative song found.": "Geen ander nummer gevonden.",
    "Re-roll this song — best timbre match first  (Ctrl+R / Ctrl+N)":
        "Dit nummer opnieuw kiezen — beste klankovereenkomst eerst  (Ctrl+R / Ctrl+N)",
    "Swap with a %s from the end of the list — a leftover that fits no round first; clicked again, one from the bottom 30%% as well  (Ctrl+R / Ctrl+N)":
        "Ruilen met een %s van het einde van de lijst — eerst een restant dat in geen ronde past; nogmaals geklikt, ook een uit de onderste 30%%  (Ctrl+R / Ctrl+N)",
    "↺ click to swap it with a %s from the end of the list":
        "↺ klik om het te ruilen met een %s van het einde van de lijst",
    "↺ click to re-roll a replacement":
        "↺ klik om een vervanger opnieuw te kiezen",
    "🔁 Marked for potential replace  (Ctrl+M to toggle)":
        "🔁 Gemarkeerd voor mogelijke vervanging  (Ctrl+M schakelt om)",
    "⚠ File not found on disk:\n"
    "%s":
        "⚠ Bestand niet gevonden op de schijf:\n"
        "%s",
    "Is the drive unplugged, or was the file moved or renamed? It cannot play until it is back.":
        "Is de schijf losgekoppeld, of is het bestand verplaatst of hernoemd? Het kan pas weer spelen als het terug is.",
    "Regenerate": "Opnieuw genereren",
    "Regenerate Error": "Fout bij opnieuw genereren",
    "Track length (m:ss)\n"
    "orange = shorter than the configured play length, or 5 s or more\n"
    "of stillness at an edge that the player skips (the cell's own\n"
    "tooltip says which, and how long it really plays)":
        "Lengte van het nummer (m:ss)\n"
        "oranje = korter dan de ingestelde speelduur, of 5 s of meer\n"
        "stilte aan een rand die de speler overslaat (de tooltip van de\n"
        "cel zegt welke, en hoe lang het echt speelt)",
    "Playlist": "Afspeellijst",
    "Wishlist": "Wensenlijst",
    "Rating — click a star to set it, the last lit one again to clear it.\n"
    "Kept in the app's database; the MP3 itself is not changed.":
        "Waardering — klik op een ster om die in te stellen, nog eens op de laatste verlichte om ze te wissen.\n"
        "Bewaard in de database van de app; de MP3 zelf wordt niet gewijzigd.",
    "≈  timbral similarity to round anchor\n"
    "    (only shown after running Audio Analysis)\n"
    "[D,C,…]  class tags from MP3 COMM field":
        "≈  klankgelijkenis met het anker van de ronde\n"
        "    (pas zichtbaar na een audioanalyse)\n"
        "[D,C,…]  klassen uit het COMM-veld van de MP3",
    "Audio cache/library not available for this search.":
        "Audiocache/bibliotheek niet beschikbaar voor deze zoekopdracht.",
    "Embedding error": "Embedding-fout",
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
        "Gauss/KL: de MFCC-verdeling per nummer (gemiddelde + covariantie)\n"
        "vergeleken met symmetrische KL — het Mandel-Ellis-model, zoals de oude\n"
        "Java-app. De zuiverste rangorde van klankgenoten; echte treffers scoren ≳ 80 %.\n"
        "Librosa: snelle, met de hand gebouwde vector van klank + ritme (cosinus).\n"
        "MERT: een voorgetrainde neurale muziek-embedding — vaak dichter bij het\n"
        "ervaren ‘klinkt hetzelfde’. Vereist:  pip install torch transformers\n"
        "Chroma cover/remix: vergelijkt MELODIE/harmonie, niet de klank — vindt\n"
        "remixen & covers van hetzelfde stuk, ook met een andere klank,\n"
        "toonsoort of tempo. Alleen librosa; bouw de index één keer, zoals bij de andere.\n"
        "Gecombineerd (standaard): de gemiddelde plaats van een nummer bij Gauss/KL,\n"
        "librosa en chroma — wat alle drie hoog plaatsen, komt eerst.\n"
        "Gecombineerd + MERT: hetzelfde, met MERT als vierde blik.",
    "Off: sound-alike tracks (audio timbre).\n"
    "On: tracks that keep appearing in the same old playlists as this one.":
        "Uit: nummers die hetzelfde klinken (audioklank).\n"
        "Aan: nummers die steeds weer in dezelfde oude afspeellijsten staan als dit nummer.",
    "Replace the duplicate with the selected track (Enter, or double-click a row)":
        "Het duplicaat vervangen door het gekozen nummer (Enter, of dubbelklik op een rij)",
    "Several copies of a song often exist under slightly different names\n"
    "(e.g. '… DJ Ice', 'jive(43) - Bim Bam', '16 Bim Bam'). When on, only the\n"
    "first copy of each song title is shown.":
        "Van een nummer bestaan vaak meerdere kopieën onder licht afwijkende namen\n"
        "(bijv. ‘… DJ Ice’, ‘jive(43) - Bim Bam’, ‘16 Bim Bam’). Als dit aan staat,\n"
        "wordt van elke titel alleen de eerste kopie getoond.",
    "Show only tracks considered instrumental: an explicit 'instr' tag /\n"
    "'(Instr.)' filename marker, a Demucs-measured vocal share (🎙️ Analyze\n"
    "vocals), or the learned audio probability. Unknown tracks count as\n"
    "vocal, so they are hidden while this is on.":
        "Alleen nummers tonen die als instrumentaal gelden: een expliciete ‘instr’-tag /\n"
        "‘(Instr.)’ in de bestandsnaam, een door Demucs gemeten zangaandeel (🎙️ Zang\n"
        "analyseren) of de geleerde audiokans. Onbekende nummers tellen als\n"
        "gezongen en blijven dus verborgen zolang dit aan staat.",
    "Space: play / stop the selected track\n"
    "Ctrl + ← / → : seek 30 s back / forward":
        "Spatie: het gekozen nummer afspelen / stoppen\n"
        "Ctrl + ← / → : 30 s terug / vooruit",
    "This track isn't in any of your old playlists yet — nothing to learn from. Switch the toggle off for sound-alike tracks.":
        "Dit nummer staat nog in geen enkele van je oude afspeellijsten — er valt niets uit te leren. Zet de schakelaar uit voor nummers die hetzelfde klinken.",
    "🧹  Hide duplicate copies (same song, ignoring DJ / dance / BPM tags)":
        "🧹  Dubbele kopieën verbergen (hetzelfde nummer, DJ- / dans- / BPM-tags genegeerd)",
    "Clear playlist": "Afspeellijst leegmaken",
    "Clear wishlist": "Wensenlijst leegmaken",
    "Find planned before": "Eerder gepland zoeken",
    "No similar tracks found (audio features may be missing).":
        "Geen vergelijkbare nummers gevonden (misschien ontbreken de audiokenmerken).",
    "Select exactly two titles of the same dance to swap them.":
        "Kies precies twee titels van dezelfde dans om ze te ruilen.",
    "Swap titles": "Titels ruilen",
    "Already planned": "Al gepland",
    "Different dance": "Andere dans",
    "Move Error": "Fout bij verplaatsen",
    "Move track": "Nummer verplaatsen",
    "Replace Error": "Fout bij vervangen",
    "Different style": "Andere stijl",
    "Load playlist": "Afspeellijst laden",
    "Name (competition, day, tournament):": "Naam (wedstrijd, dag, toernooi):",
    "New folder": "Nieuwe map",
    "Remove": "Verwijderen",
    "Remove this song from its slot? The slot stays empty.":
        "Dit nummer van zijn plek verwijderen? De plek blijft leeg.",
    "Remove %d songs from their slots? The slots stay empty.":
        "%d nummers van hun plek verwijderen? De plekken blijven leeg.",
    "Remove this song from the running order?":
        "Dit nummer uit de speelvolgorde verwijderen?",
    "Remove %d songs from the running order?":
        "%d nummers uit de speelvolgorde verwijderen?",
    "Rename": "Hernoemen",
    "Songs and total play time of the selected playlist\n"
    "(tracks this library doesn't know count, but add no time)":
        "Nummers en totale speelduur van de gekozen afspeellijst\n"
        "(nummers die deze bibliotheek niet kent tellen mee, maar zonder tijd)",
    "The playlists filed in the selected folder, one slot each.\n"
    "Drag a slot onto a deck to load that round · double-click it to\n"
    "load it onto the focused deck · right-click to rename, remove or\n"
    "read its tracks.":
        "De afspeellijsten in de gekozen map, elk op een eigen plek.\n"
        "Sleep een plek op een deck om die ronde te laden · dubbelklik om\n"
        "hem op het actieve deck te laden · rechtsklik om te hernoemen, te\n"
        "verwijderen of de nummers in te lezen.",
    "The tracks of the selected playlist, in playing order.\n"
    "▶ or Space previews · drag them onto a deck or the player list ·\n"
    "a double-click opens or 🏷 edits them as ⚙ Settings say.":
        "De nummers van de gekozen afspeellijst, in speelvolgorde.\n"
        "▶ of Spatie luistert voor · sleep ze op een deck of de spelerlijst ·\n"
        "een dubbelklik opent of 🏷 bewerkt ze zoals ⚙ Instellingen dat zeggen.",
    "Your competitions, days and tournaments — folders are labels,\n"
    "the 🎵 entries point at .m3u files wherever they lie.\n"
    "\n"
    "Drop .m3u files or a whole folder in from Explorer · pick a folder\n"
    "to lay its playlists out as slots on the right · drag a slot onto\n"
    "a deck to load the round · double-click it to load it onto the\n"
    "focused deck.":
        "Je wedstrijden, dagen en toernooien — mappen zijn alleen labels,\n"
        "de 🎵 items wijzen naar .m3u-bestanden, waar die ook staan.\n"
        "\n"
        "Zet .m3u-bestanden of een hele map neer vanuit Verkenner · kies een map\n"
        "om zijn afspeellijsten rechts als plekken uit te leggen · sleep een plek op\n"
        "een deck om de ronde te laden · dubbelklik om hem op het actieve\n"
        "deck te laden.",
    "📂  (not in a folder)": "📂  (niet in een map)",
    "Party play time, songs at full length with no pause.\n"
    "The count simulates the party generator with your library's\n"
    "track lengths per dance (3.5 min where none are known).":
        "Speelduur van het feest, nummers op volle lengte zonder pauze.\n"
        "De telling bootst de feestgenerator na met de nummerlengtes per dans\n"
        "uit je bibliotheek (3,5 min waar er geen bekend zijn).",
    "Per dance: songs to have ready — enough for 9 of 10 generated lists.":
        "Per dans: nummers om klaar te hebben — genoeg voor 9 van de 10 gegenereerde lijsten.",
    "A key given to a pad follows it wherever it is moved and works\n"
    "from any page. Empty = that pad answers to its slot's key.":
        "Een toets die aan een pad is gegeven, volgt het waarheen het ook wordt\n"
        "verplaatst en werkt vanaf elke pagina. Leeg = het pad luistert naar de toets van zijn plek.",
    "Export cartwall": "Cartwall exporteren",
    "Import cartwall": "Cartwall importeren",
    "Pads per page. Making the grid smaller never loses a pad —\n"
    "whatever no longer fits moves to the first free slot.":
        "Pads per pagina. Een kleiner raster verliest nooit een pad —\n"
        "wat niet meer past, schuift naar de eerste vrije plek.",
    "Page name:": "Paginanaam:",
    "Play this pad over and over until it is stopped —\n"
    "for a background bed under a ceremony.":
        "Dit pad steeds opnieuw afspelen tot het wordt gestopt —\n"
        "als achtergrond onder een ceremonie.",
    "Remove page": "Pagina verwijderen",
    "Rename page": "Pagina hernoemen",
    "Snap the wall back into the main window.\n"
    "It returns to the edge it was last docked at.":
        "De wand terugzetten in het hoofdvenster.\n"
        "Hij keert terug naar de rand waaraan hij het laatst gekoppeld was.",
    "That file is not a cartwall this version can read.":
        "Dat bestand is geen cartwall die deze versie kan lezen.",
    "The key fires whichever pad sits in that slot on the page you are\n"
    "looking at, so the same finger hits the same corner on every page.":
        "De toets activeert het pad dat op die plek ligt op de pagina die je\n"
        "bekijkt, zodat dezelfde vinger op elke pagina dezelfde hoek raakt.",
    "No pause started — enable auto-advance and have a next song queued.":
        "Geen pauze gestart — zet automatisch doorgaan aan en zorg voor een volgend nummer in de wachtrij.",
    "⏹ The playing title is no longer in its deck — the music was stopped.":
        "⏹ Het spelende nummer staat niet meer in zijn deck — de muziek is gestopt.",
    "✏️ Title ended — still loaded for editing; scrub back and ⏯ to listen.":
        "✏️ Nummer afgelopen — nog geladen om te bewerken; spoel terug en ⏯ om te luisteren.",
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
        "Een Paso Doble onder deze schakelaar wordt nooit weggefaded en negeert\n"
        "de speelduur — er wordt op zijn gechoreografeerde hoogtepunten gedanst.\n"
        "De hoogtepunten (crescendo → dramatische val) worden op de achtergrond\n"
        "automatisch herkend en de muziek stopt meteen zodra het\n"
        "gekozen hoogtepunt (zijn slotgong) valt. Een hoogtepunt dat de herkenning\n"
        "niet kan vastpinnen, valt terug op de standaardfrasering\n"
        "(1e ≈ 0:45, 2e ≈ 1:15).\n"
        "\n"
        "Uit is een Paso Doble een gewoon nummer: de speelduur kapt het af\n"
        "en de fade haalt het weg, zoals bij elke andere dans.",
    "Append the heat number (\"…, Heat 3\") — the couples hear which\n"
    "heat they are about to dance.\n"
    "\n"
    "Only a round grid has heats: a theme list, the warm-up and a free\n"
    "running order are announced without one. Recorded for heats 1-8;\n"
    "beyond that the number is left out.":
        "Het heatnummer toevoegen (‘…, Gruppe 3’) — de paren horen in welke\n"
        "heat ze zo gaan dansen.\n"
        "\n"
        "Alleen een rondeschema heeft heats: een themalijst, het oefenen en een vrije\n"
        "speelvolgorde worden zonder aangekondigd. Opgenomen voor heats 1-8;\n"
        "daarboven valt het nummer weg.",
    "Compensate loudness differences between tracks on playback:\n"
    "each song's measured EBU R128 loudness is pulled towards a common\n"
    "target, so quiet old recordings and loud modern masters play at\n"
    "a similar level. Needs 📊 Analyze loudness (⚙ Settings) first.":
        "Luidheidsverschillen tussen nummers bij het afspelen compenseren:\n"
        "de gemeten EBU R128-luidheid van elk nummer wordt naar een gemeenschappelijk\n"
        "doel getrokken, zodat zachte oude opnames en luide moderne masters op\n"
        "een vergelijkbaar niveau spelen. Vereist eerst 📊 Luidheid analyseren (⚙ Instellingen).",
    "Forget this title's highlights and let 🐂 auto-detection\n"
    "find them again now. Your own marks are lost.":
        "De hoogtepunten van deze titel vergeten en de 🐂 automatische\n"
        "herkenning ze nu opnieuw laten vinden. Je eigen markeringen gaan verloren.",
    "Hold a Paso Doble back this long before the music starts, so the\n"
    "couples reach their position after the dance is called. Applies\n"
    "to every way a PD is started — ▶, a double-click, auto-advance.\n"
    "0 s = start at once, like every other dance.\n"
    "\n"
    "With 🔈 Announce next dance on, the app makes the call and the\n"
    "seconds run from it; off, the hall's announcer does and the wait\n"
    "runs silently — counted down on this panel either way.":
        "Een Paso Doble zo lang tegenhouden voordat de muziek begint, zodat de\n"
        "paren hun positie bereiken nadat de dans is omgeroepen. Geldt\n"
        "voor elke manier waarop een PD start — ▶, een dubbelklik, automatisch doorgaan.\n"
        "0 s = meteen starten, zoals elke andere dans.\n"
        "\n"
        "Met 🔈 Volgende dans aankondigen aan doet de app de omroep en lopen de\n"
        "seconden vanaf daar; uit doet de omroeper in de zaal het en loopt de wachttijd\n"
        "stil — in beide gevallen afgeteld op dit paneel.",
    "Keep the screensaver and the display timeout off while music is\n"
    "playing or the presenter screen is open.\n"
    "\n"
    "The system counts idle time from the mouse and the keyboard,\n"
    "never from the speakers — so an hour of music with nobody touching\n"
    "the desk blanks the screen mid-heat, the beamer included. It goes\n"
    "back to its normal timeouts ten minutes after both have ended.":
        "De schermbeveiliging en het uitschakelen van het scherm tegenhouden zolang er muziek\n"
        "speelt of het presentatiescherm open is.\n"
        "\n"
        "Het systeem telt de inactieve tijd aan muis en toetsenbord,\n"
        "nooit aan de luidsprekers — dus een uur muziek zonder dat iemand de tafel\n"
        "aanraakt, maakt het scherm midden in de heat zwart, de beamer inbegrepen. Het gaat\n"
        "terug naar de normale tijden tien minuten nadat beide zijn geëindigd.",
    "Off: the next song starts the moment the current one ends, with\n"
    "no pause music. The configured time is kept\n"
    "for switching back.\n"
    "\n"
    "Needs ⏭ auto-advance — without it the next song waits for the\n"
    "operator anyway, so there is no gap to fill.":
        "Uit: het volgende nummer begint op het moment dat het huidige eindigt, zonder\n"
        "pauzemuziek. De ingestelde tijd blijft bewaard\n"
        "voor als je terugschakelt.\n"
        "\n"
        "Vereist ⏭ automatisch doorgaan — zonder dat wacht het volgende nummer\n"
        "hoe dan ook op de operator, dus er is geen gat te vullen.",
    "🔈 The pause is off because the next dance is announced: the\n"
    "call comes with the title and needs no gap. Switch the pause\n"
    "back on to have both.":
        "🔈 De pauze staat uit omdat de volgende dans wordt aangekondigd: de\n"
        "aankondiging komt met het nummer en heeft geen gat nodig. Zet de\n"
        "pauze weer aan om beide te hebben.",
    "Pitch every title to the mean tempo of its dance in the\n"
    "current round, kept inside the TSO range — what a heat is\n"
    "danced to. Wrong for a party, where the next song is a\n"
    "different dance at whatever tempo it was recorded at.":
        "Elk nummer naar het gemiddelde tempo van zijn dans in de\n"
        "huidige ronde trekken, binnen het TSO-bereik — zo wordt een heat\n"
        "gedanst. Verkeerd voor een feest, waar het volgende nummer een\n"
        "andere dans is in het tempo waarin het is opgenomen.",
    "Open a second, full-screen window showing only the running title\n"
    "with its dance and the next three songs — big and plain, for a\n"
    "beamer or a monitor turned towards the floor. Pick the screen\n"
    "next to it; Esc (or this button) closes it again.":
        "Een tweede venster op volledig scherm openen dat alleen het spelende nummer\n"
        "met zijn dans en de volgende drie nummers toont — groot en eenvoudig, voor een\n"
        "beamer of een monitor die naar de vloer is gedraaid. Kies het scherm\n"
        "ernaast; Esc (of deze knop) sluit het weer.",
    "Pause the music and suspend the highlight stop, so the whole Paso\n"
    "Doble is reachable while you set its marks: scrub to a crash, ⏯ to\n"
    "listen, hit 🎯, delete a wrong mark with its ✕. Marking within 3 s\n"
    "of an existing mark moves that one instead of adding a fourth.\n"
    "\n"
    "Leaving edit mode arms the stop again and PAUSES at it the next\n"
    "time it's reached, so you can hear whether the mark sits right.":
        "De muziek pauzeren en de hoogtepuntstop opschorten, zodat de hele Paso\n"
        "Doble bereikbaar is terwijl je de markeringen zet: spoel naar een klap, ⏯ om te\n"
        "luisteren, druk op 🎯, verwijder een verkeerde markering met haar ✕. Markeren binnen 3 s\n"
        "van een bestaande markering verplaatst die in plaats van een vierde toe te voegen.\n"
        "\n"
        "Bij het verlaten van de bewerkmodus wordt de stop weer ingeschakeld en PAUZEERT de speler daar de volgende\n"
        "keer dat hij wordt bereikt, zodat je hoort of de markering goed zit.",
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
        "Het paneel in één keer terugzetten op de wedstrijdwaarden: de\n"
        "ingestelde speelduur, geen pauze tussen nummers, geen automatisch doorgaan\n"
        "en geen gesproken aankondiging — de instellingen waarmee een heat loopt.\n"
        "\n"
        "Goud verlicht zolang het paneel op die waarden staat, zoals 🎉\n"
        "paars oplicht tijdens een feest. Zet de 🎉 feestset uit. Wat het precies\n"
        "instelt, kun je zelf aanpassen: ⚙ Instellingen → 🎛 Speelsets.\n"
        "\n"
        "Brandt hij, dan zet een klik hem uit: de lijst keert terug naar\n"
        "de waarden van vóór het indrukken van de set.",
    "Say the next dance out loud shortly before the pause ends\n"
    "(\"Nächster Tanz: Langsamer Walzer\"). Without a pause the dance\n"
    "is named as the title starts instead (\"Langsamer Walzer\") —\n"
    "over the first bars or before them, as ⚙ Settings → ▶ Player\n"
    "has it.":
        "De volgende dans hardop zeggen kort voordat de pauze eindigt\n"
        "(‘Nächster Tanz: Langsamer Walzer’). Zonder pauze wordt de dans\n"
        "genoemd als het nummer begint (‘Langsamer Walzer’) —\n"
        "over de eerste maten of ervoor, zoals ingesteld onder\n"
        "⚙ Instellingen → ▶ Speler.",
    "The dance is named while the music is already running, ducked\n"
    "under the voice — the hall hears both at once and the title\n"
    "loses none of its first bars.\n"
    "\n"
    "Applies where a title names its dance as it starts: 🔈 Announce\n"
    "next dance on, and no pause between songs (a pause has a gap of\n"
    "its own for the call).":
        "De dans wordt genoemd terwijl de muziek al loopt, zachter gezet\n"
        "onder de stem — de zaal hoort beide tegelijk en het nummer\n"
        "verliest geen van zijn eerste maten.\n"
        "\n"
        "Geldt waar een nummer zijn dans bij de start noemt: 🔈 Volgende\n"
        "dans aankondigen aan, en geen pauze tussen nummers (een pauze heeft een eigen\n"
        "gat voor de omroep).",
    "The dance is called into silence and the music follows when the\n"
    "voice is done — the hall hears WHICH dance before it starts, at\n"
    "the cost of a second or two of quiet.\n"
    "\n"
    "Applies where a title names its dance as it starts: 🔈 Announce\n"
    "next dance on, and no pause between songs (a pause has a gap of\n"
    "its own for the call).":
        "De dans wordt in de stilte omgeroepen en de muziek volgt als de\n"
        "stem klaar is — de zaal hoort WELKE dans er komt voordat hij begint, ten koste\n"
        "van een seconde of twee stilte.\n"
        "\n"
        "Geldt waar een nummer zijn dans bij de start noemt: 🔈 Volgende\n"
        "dans aankondigen aan, en geen pauze tussen nummers (een pauze heeft een eigen\n"
        "gat voor de omroep).",
    "Show a cover picture next to the title on the player.\n"
    "The playlist's own image is used when it has one (an #EXTIMG line\n"
    "in the .m3u or a cover file beside it), otherwise the track's\n"
    "embedded artwork, otherwise a plain ♪ tile.":
        "Een hoesafbeelding naast de titel op de speler tonen.\n"
        "De eigen afbeelding van de afspeellijst wordt gebruikt als die er een heeft (een #EXTIMG-regel\n"
        "in de .m3u of een hoesbestand ernaast), anders de ingesloten\n"
        "afbeelding van het nummer, anders een eenvoudige ♪-tegel.",
    "Speak a sample announcement now — check voice and level\n"
    "before the round, not during it.":
        "Nu een voorbeeldaankondiging uitspreken — controleer stem en niveau\n"
        "vóór de ronde, niet tijdens.",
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
        "De toernooi-instellingen in één keer omzetten naar feestgebruik:\n"
        "elk nummer op volle lengte, automatisch door naar het volgende, geen\n"
        "pauze (dus geen pauzemuziek) ertussen en geen gesproken aankondiging.\n"
        "\n"
        "Wordt vanzelf toegepast zodra je speelt uit de 🤸 oefen- /\n"
        "feestlijst, en teruggezet als een toernooideck het overneemt —\n"
        "een melding zegt in beide gevallen wat er is veranderd. Wat het precies instelt,\n"
        "kun je zelf aanpassen: ⚙ Instellingen → 🎛 Speelsets.\n"
        "\n"
        "Brandt hij, dan zet een klik hem uit: de lijst keert terug naar\n"
        "de waarden van vóór het indrukken van de set.",
    "Default (black)": "Default (zwart)",
    "The colours of the presenter screen. 'Default' is the black hall\n"
    "display; 'Light' is creme paper with warm brown type and rose\n"
    "gold for the next dance — made for a lit room, where black on a\n"
    "beamer is just a grey rectangle. Applies straight away.":
        "De kleuren van het presentatiescherm. ‘Default’ is het zwarte\n"
        "zaalscherm; ‘Light’ is crèmekleurig papier met warmbruine letters en\n"
        "roségoud voor de volgende dans — gemaakt voor een verlichte ruimte, waar zwart op een\n"
        "beamer slechts een grijze rechthoek is. Werkt meteen.",
    "The evening's running order — when dinner is, when the opening\n"
    "dance is — as a second page on the presenter screen.\n"
    "\n"
    "Type it here; on the screen itself, T (or its 🕒 button) switches\n"
    "to it, and it can fade between the two pages by itself.":
        "Het programma van de avond — wanneer het diner is, wanneer de openings-\n"
        "dans is — als tweede pagina op het presentatiescherm.\n"
        "\n"
        "Typ het hier; op het scherm zelf schakelt T (of zijn 🕒-knop) ernaartoe,\n"
        "en het kan vanzelf tussen de twee pagina’s overvloeien.",
    "There is one player for every deck, so leaving a title to hear\n"
    "another one loses your place in it. On: the spot a title stopped\n"
    "at is kept and it starts there again — marked by a tick on the\n"
    "seek bar and by ↩ mm:ss on its row.\n"
    "\n"
    "A title played to its end keeps no mark, and the marks are\n"
    "forgotten when the app closes.":
        "Er is één speler voor alle decks, dus wie een nummer verlaat om een\n"
        "ander te horen, raakt zijn plek erin kwijt. Aan: de plek waar een nummer stopte,\n"
        "wordt bewaard en het begint daar opnieuw — gemarkeerd met een streepje op de\n"
        "zoekbalk en met ↩ mm:ss in zijn rij.\n"
        "\n"
        "Een nummer dat tot het einde is gespeeld, houdt geen markering, en de markeringen worden\n"
        "vergeten als de app sluit.",
    "Time for the couples to change / catch breath before the next song":
        "Tijd voor de paren om te wisselen / op adem te komen voor het volgende nummer",
    "Volume ramps to 0 over the last N seconds,\n"
    "in steps of half a second":
        "Het volume zakt in de laatste N seconden naar 0,\n"
        "in stappen van een halve seconde",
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
        "Als een nummer eindigt (fade-out of natuurlijk einde), de\n"
        "ingestelde tijd pauzeren en dan de volgende nummerrij van het deck spelen —\n"
        "zodat een hele ronde zonder handwerk doorloopt. Stopt aan het einde\n"
        "van de ronde (🏁) — de volgende ronde wordt met de hand gestart.\n"
        "\n"
        "Uitschakelen stopt ook 🔈 Volgende dans aankondigen: niets\n"
        "mag een dans omroepen die daarna niet speelt. Weer\n"
        "inschakelen herstelt de aankondiging die je had.\n"
        "\n"
        "Elke afspeellijst houdt haar eigen antwoord: dit is dat van de\n"
        "laatst aangeklikte lijst, hetzelfde als ⏭/✋ onder dat deck.",
    "✋  Manual": "✋  Handmatig",
    "Auto: a finished song is followed by the next row of the deck, so\n"
    "a whole round runs hands-free.\n"
    "Manual: every song is started by the operator, and 🔈 Announce\n"
    "next dance stops with it — back on Auto it returns.\n"
    "\n"
    "This playlist's own answer, remembered for it: the party list can\n"
    "run hands-free while the round next to it is started by hand.\n"
    "⏭ Auto-advance on the play panel is the same answer while this\n"
    "list is the one last clicked.":
        "Automatisch: op een afgelopen nummer volgt de volgende rij van het deck, zodat\n"
        "een hele ronde zonder handwerk doorloopt.\n"
        "Handmatig: elk nummer wordt door de operator gestart, en 🔈 Volgende\n"
        "dans aankondigen stopt mee — terug op Automatisch komt het terug.\n"
        "\n"
        "Het eigen antwoord van deze afspeellijst, voor haar onthouden: de feestlijst kan\n"
        "zonder handwerk lopen terwijl de ronde ernaast met de hand wordt gestart.\n"
        "⏭ Automatisch doorgaan op het speelpaneel is hetzelfde antwoord zolang deze\n"
        "lijst de laatst aangeklikte is.",
    "Manual: every song is started by the operator, and 🔈 Announce\n"
    "next dance is off with it.\n"
    "Auto: a finished song is followed by the next row of the deck, so\n"
    "a whole round runs hands-free — and the announcement returns.\n"
    "\n"
    "This playlist's own answer, remembered for it: the party list can\n"
    "run hands-free while the round next to it is started by hand.\n"
    "⏭ Auto-advance on the play panel is the same answer while this\n"
    "list is the one last clicked.":
        "Handmatig: elk nummer wordt door de operator gestart, en 🔈 Volgende\n"
        "dans aankondigen staat mee uit.\n"
        "Automatisch: op een afgelopen nummer volgt de volgende rij van het deck, zodat\n"
        "een hele ronde zonder handwerk doorloopt — en de aankondiging komt terug.\n"
        "\n"
        "Het eigen antwoord van deze afspeellijst, voor haar onthouden: de feestlijst kan\n"
        "zonder handwerk lopen terwijl de ronde ernaast met de hand wordt gestart.\n"
        "⏭ Automatisch doorgaan op het speelpaneel is hetzelfde antwoord zolang deze\n"
        "lijst de laatst aangeklikte is.",
    "When the LAST title of the list has finished, carry on with its\n"
    "first one instead of stopping — so a party keeps its music going\n"
    "without anybody at the desk.\n"
    "\n"
    "The 🏁 end of a round is untouched: that one happens between\n"
    "rounds, and still waits for the operator.\n"
    "\n"
    "Needs ⏭ auto-advance.":
        "Als het LAATSTE nummer van de lijst is afgelopen, doorgaan met het\n"
        "eerste in plaats van te stoppen — zo houdt een feest zijn muziek gaande\n"
        "zonder dat iemand aan de tafel staat.\n"
        "\n"
        "Het 🏁 einde van een ronde blijft onaangeroerd: dat ligt tussen\n"
        "rondes en wacht nog steeds op de operator.\n"
        "\n"
        "Vereist ⏭ automatisch doorgaan.",
    "Which highlight ends the Paso Doble — usually the 2nd,\n"
    "in rare cases the 3rd.":
        "Welk hoogtepunt de Paso Doble beëindigt — meestal het 2e,\n"
        "in zeldzame gevallen het 3e.",
    "Which monitor the presenter screen fills. Same screen as the app\n"
    "is fine too — double-click the presenter window to shrink it back\n"
    "out of full screen.":
        "Welke monitor het presentatiescherm vult. Hetzelfde scherm als de app\n"
        "kan ook — dubbelklik op het presentatievenster om het weer\n"
        "uit volledig scherm te halen.",
    "Which recorded voice announces the dance. “Mixed” alternates them\n"
    "— she, he, she, he — so an evening doesn't run on a single voice.\n"
    "\n"
    "A dance that was never recorded is not announced.":
        "Welke opgenomen stem de dans aankondigt. ‘Gemengd’ wisselt ze af\n"
        "— zij, hij, zij, hij — zodat een avond niet op één stem draait.\n"
        "\n"
        "Een dans die nooit is opgenomen, wordt niet aangekondigd.",
    "While a Paso Doble plays, click exactly when a highlight (the\n"
    "dramatic gong / drop) hits to teach its position. Click again at\n"
    "the 2nd / 3rd highlight. Manually learned highlights are flagged\n"
    "in the database and are never overwritten by 🐂 auto-detection.":
        "Klik, terwijl een Paso Doble speelt, precies wanneer een hoogtepunt (de\n"
        "dramatische gong / val) valt om zijn positie te leren. Klik opnieuw bij\n"
        "het 2e / 3e hoogtepunt. Handmatig geleerde hoogtepunten worden gemarkeerd\n"
        "in de database en nooit overschreven door 🐂 automatische herkenning.",
    "Adjusted play length (timed play / Paso Doble highlight stop)\n"
    "next to the track's full length":
        "Aangepaste speelduur (getimed spelen / hoogtepuntstop van de Paso Doble)\n"
        "naast de volle lengte van het nummer",
    "Auto-equalize the heat tempo (toggle):\n"
    "while on, every title is pitched to the average tempo of its\n"
    "dance in this round, kept inside the TSO range (e.g. a Rumba\n"
    "at 23 → T24, a Paso Doble at 57 → T58).":
        "Het heattempo automatisch gelijktrekken (schakelaar):\n"
        "zolang aan, wordt elk nummer naar het gemiddelde tempo van zijn\n"
        "dans in deze ronde getrokken, binnen het TSO-bereik (bijv. een Rumba\n"
        "op 23 → T24, een Paso Doble op 57 → T58).",
    "Disable preview player  (re-enable in Settings)":
        "Voorluisterspeler uitschakelen  (weer aan te zetten in Instellingen)",
    "Endless repeat of THIS title (toggle):\n"
    "while on, the running title starts again every time it ends —\n"
    "for the moment the floor is still full or the speech runs long.\n"
    "\n"
    "It holds the evening on one title, so it beats the 🏁 end of a\n"
    "round and works with ⏭ auto-advance off too. Switch it off and\n"
    "the list carries on where it stands.":
        "Eindeloos herhalen van DIT nummer (schakelaar):\n"
        "zolang aan, begint het spelende nummer opnieuw elke keer dat het eindigt —\n"
        "voor het moment dat de vloer nog vol is of de toespraak uitloopt.\n"
        "\n"
        "Het houdt de avond op één nummer, gaat dus boven het 🏁 einde van een\n"
        "ronde en werkt ook met ⏭ automatisch doorgaan uit. Zet het uit en\n"
        "de lijst gaat verder waar ze staat.",
    "Next dance": "Volgende dans",
    "Cut the pause short and go to the next dance. Its announcement\n"
    "still plays first; the pause music fades out, like ⏭.":
        "De pauze inkorten en naar de volgende dans. De omroep ervan\n"
        "komt nog eerst; de pauzemuziek wordt uitgefaded, zoals bij ⏭.",
    "Extend the auto-advance pause (add another pause length) —\n"
    "use it when the heat change is taking longer than planned.":
        "De pauze van automatisch doorgaan verlengen (nog een pauzelengte toevoegen) —\n"
        "gebruik het als de heatwissel langer duurt dan gepland.",
    "Fade the music out and HOLD it there (over the fade time).\n"
    "Nothing ends and nothing advances — ⏯ resumes at exactly the\n"
    "spot it went quiet. For an announcement or an incident on the floor.\n"
    "The 🎶 background pads come back up meanwhile.":
        "De muziek wegfaden en daar VASTHOUDEN (over de fadetijd).\n"
        "Niets eindigt en niets gaat door — ⏯ gaat verder op precies de\n"
        "plek waar het stil werd. Voor een mededeling of een incident op de vloer.\n"
        "De 🎶 achtergrondpads komen intussen weer op.",
    "Fade this song out now (over the configured fade time), then end it\n"
    "— for a quick, clean finish on the floor.":
        "Dit nummer nu wegfaden (over de ingestelde fadetijd) en het dan beëindigen\n"
        "— voor een snel, net einde op de vloer.",
    "Go to the pause music — fade this song out (over the configured\n"
    "fade time), then start the between-songs pause (e.g. the dancers\n"
    "are already leaving).":
        "Naar de pauzemuziek — dit nummer wegfaden (over de ingestelde fadetijd)\n"
        "en dan de pauze tussen de nummers starten (bijv. de dansers verlaten de vloer al).",
    "Tap along to the beat to measure this track's live tempo by hand,\n"
    "against a target for its dance (Sollwert) — display only, does not\n"
    "touch the fader.":
        "Tik mee op de beat om het werkelijke tempo van dit nummer met de hand te meten,\n"
        "tegen een streefwaarde voor zijn dans (Sollwert) — alleen weergave, de\n"
        "fader wordt niet aangeraakt.",
    "Tempo −16 % … +16 % without changing the pitch (time stretch) —\n"
    "e.g. to pull a track onto the takt the tournament needs.\n"
    "Stays set across tracks; a double-click on the fader (or the\n"
    "button below) resets it.":
        "Tempo −16 % … +16 % zonder de toonhoogte te veranderen (time stretch) —\n"
        "bijv. om een nummer op de maat te trekken die het toernooi nodig heeft.\n"
        "Blijft ingesteld over nummers heen; een dubbelklik op de fader (of de\n"
        "knop eronder) zet hem terug.",
    "📌 Pin the tempo: the fader stays where you left it when the next\n"
    "title starts.\n"
    "Off: every new title begins at ±0 %.\n"
    "Switching TSO on takes the pin off — TSO pitches each title itself.":
        "📌 Het tempo vastzetten: de fader blijft waar je hem liet als het volgende\n"
        "nummer begint.\n"
        "Uit: elk nieuw nummer begint op ±0 %.\n"
        "TSO aanzetten haalt de vastzetting weg — TSO stelt elk nummer zelf bij.",
    "Off, the running order goes by this machine's clock.\n"
    "\n"
    "On, it goes by the time you set here — from the moment you save,\n"
    "and running on from there. An evening half an hour behind stays\n"
    "half an hour behind; the screen does not stand still.\n"
    "\n"
    "This is not saved with the programme: the next start of the app\n"
    "is back on the machine's clock.":
        "Uit volgt het programma de klok van deze computer.\n"
        "\n"
        "Aan volgt het de tijd die je hier instelt — vanaf het moment dat je opslaat,\n"
        "en vanaf daar doorlopend. Een avond die een half uur achterloopt, blijft\n"
        "een half uur achter; het scherm staat niet stil.\n"
        "\n"
        "Dit wordt niet met het programma opgeslagen: bij de volgende start van de app\n"
        "geldt weer de klok van de computer.",
    "Off, the screen stays on whichever page you picked (T on the\n"
    "presenter screen, or its 🕒 button, switches by hand).\n"
    "\n"
    "On, it fades from one to the other by itself — so the hall sees\n"
    "both without anybody at the desk touching anything.":
        "Uit blijft het scherm op de pagina die je koos (T op het\n"
        "presentatiescherm, of zijn 🕒-knop, schakelt met de hand).\n"
        "\n"
        "Aan vloeit het vanzelf van de een naar de ander over — zo ziet de zaal\n"
        "beide zonder dat iemand aan de tafel iets aanraakt.",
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
        "Wat het presentatiescherm op zijn tweede pagina toont — het\n"
        "programma van de avond. De regel die de klok heeft bereikt, wordt gemarkeerd,\n"
        "de regels ervoor worden grijs.\n"
        "\n"
        "Een tijd mag alles zijn wat je op een programma zou schrijven; alleen echte\n"
        "kloktijden (20:30, 20.30) doen mee aan de markering.\n"
        "\n"
        "‘Tot’ is optioneel en laat het ene punt het andere omvatten: geef\n"
        "het feest 19:00–01:00 en de openingsdans 19:30–19:50, en als\n"
        "de dans voorbij is, gaat de markering terug naar het feest. Ofwel een\n"
        "eindtijd (01:00) of een lengte in minuten (20).",
    "Dance": "Dans",
    "Title": "Titel",
    "📋  Path copied to clipboard": "📋  Pad naar het klembord gekopieerd",
    "Artist": "Artiest",
    "🏷 MP3 tag": "🏷 MP3-tag",
    "🔬 Measured": "🔬 Gemeten",
    "🔀  Shared between playlists": "🔀  Gedeeld tussen afspeellijsten",
    "Action": "Actie",
    "“%s” is playing or was changed while the model was working, and "
    "no deck is free.\n\nReplace its list with the new one?":
        "“%s” speelt of is gewijzigd terwijl het model bezig was, en er is geen "
        "deck vrij.\n\nDe lijst vervangen door de nieuwe?",
    "The list was not used — the decks were left alone.":
        "De lijst is niet gebruikt — de decks zijn ongemoeid gelaten.",
    "Nothing usable — the decks were left alone.":
        "Niets bruikbaars — de decks zijn ongemoeid gelaten.",
    "Issue(s)": "Probleem/problemen",
    "Remove song": "Nummer verwijderen",
    "Remove dance": "Dans verwijderen",
    " tracks": " nummers",
    "In your own words — what this list is for (optional):":
        "In je eigen woorden — waar deze lijst voor is (optioneel):",
    "Rules the model has to follow:":
        "Regels waaraan het model zich moet houden:",
    "Claude login:": "Claude-aanmelding:",
    "📝  Details copied to clipboard":
        "📝  Details naar het klembord gekopieerd",
    "Mode:": "Modus:",
    "Favorites": "Favorieten",
    "Theme": "Thema",
    "Past Competitions": "Eerdere wedstrijden",
    "Draw tracks from:": "Nummers nemen uit:",
    "Dance Style:": "Dansstijl:",
    "Age Class:": "Leeftijdsklasse:",
    "Start Class:": "Startklasse:",
    "Dances:": "Dansen:",
    "Heats per round  (e.g. 6-3-2-1):": "Heats per ronde  (bijv. 6-3-2-1):",
    "Paste competition schedule:": "Wedstrijdschema plakken:",
    "Competition:": "Wedstrijd:",
    "Seeds the grid from songs you played at this\n"
    "class before (matching per-class M3U files).":
        "Vult het raster met nummers die je eerder in deze\n"
        "klasse hebt gedraaid (passende M3U-bestanden per klasse).",
    "Theme:": "Thema:",
    "Number of tracks:": "Aantal nummers:",
    "Themes use ID3 year tags + themes.json overrides.\n"
    "Decade themes need year data in your MP3s.":
        "Thema’s gebruiken ID3-jaartags + overschrijvingen in themes.json.\n"
        "Decenniumthema’s hebben jaargegevens in je MP3’s nodig.",
    "⏱  Too short — at or below:": "⏱  Te kort — gelijk aan of onder:",
    "The cut must cover the 1:30–1:45 TSO play time; default 1:45.":
        "De knip moet de TSO-speelduur van 1:30–1:45 dekken; standaard 1:45.",
    "⏳  Too long — above:": "⏳  Te lang — boven:",
    "Only flagged when the ⏳ checkbox in the Music-check window is on (Practice playlists); default 4:00.":
        "Alleen gemeld als het vakje ⏳ in het muziekcontrolevenster aan staat (oefenafspeellijsten); standaard 4:00.",
    "⚡  Tempo mismatch — deviation above:":
        "⚡  Tempo wijkt af — afwijking boven:",
    "Measured tempo vs the filename label (detector ×2, ×3, ×1.5 … slips are excused first); default 10 %.":
        "Gemeten tempo tegen het label in de bestandsnaam (uitschieters van de detector ×2, ×3, ×1,5 … worden eerst vergeven); standaard 10 %.",
    "🔇  Hiss — noise floor above:": "🔇  Ruis — ruisvloer boven:",
    "How quiet a track must get somewhere. A clean file reaches its lead-in silence, a tape rip never gets below its own hiss; default −50 dB. Only flagged when the 🔇 checkbox in the Music-check window is on.":
        "Hoe stil een nummer ergens moet worden. Een schoon bestand bereikt zijn stilte vóór de inzet, een bandopname komt nooit onder zijn eigen ruis; standaard −50 dB. Alleen gemeld als het vakje 🔇 in het muziekcontrolevenster aan staat.",
    "📄 File name": "📄 Bestandsnaam",
    "Source": "Bron",
    "Speed": "Snelheid",
    "— (no BPM tag)": "— (geen BPM-tag)",
    "— (not measured)": "— (niet gemeten)",
    "🔁  Doubled inside one playlist": "🔁  Dubbel in één afspeellijst",
    "File": "Bestand",
    "📌  Reference base (single .m3u)": "📌  Referentiebasis (één .m3u)",
    "🎯  Tournament files (compared against)":
        "🎯  Toernooibestanden (waarmee vergeleken wordt)",
    "🔁  Doubled inside a playlist": "🔁  Dubbel in een afspeellijst",
    "Added": "Toegevoegd",
    "Last": "Laatst",
    "Build all caches — librosa…": "Alle caches opbouwen — librosa…",
    "Analyzing audio (timbre)…": "Audio analyseren (klank)…",
    "Audio analysis": "Audioanalyse",
    "Measuring loudness (EBU R128)…": "Luidheid meten (EBU R128)…",
    "Loudness analysis": "Luidheidsanalyse",
    "Probing silent stretches…": "Stille stukken controleren…",
    "Silence probe": "Stiltecontrole",
    "Separating vocals (Demucs)…": "Zang scheiden (Demucs)…",
    "Vocal separation": "Zangscheiding",
    "Detecting Paso Doble highlights…":
        "Hoogtepunten van de Paso Doble herkennen…",
    "PD highlight detection": "Herkenning van PD-hoogtepunten",
    "✅  No other open playlist to compare against":
        "✅  Geen andere open afspeellijst om mee te vergelijken",
    "✅  Nothing here is in another open playlist":
        "✅  Niets hiervan staat in een andere open afspeellijst",
    "Remove duplicates": "Duplicaten verwijderen",
    "🌐  Whole repository — every file under your music repo (global search).\n"
    "🎯  Favorites library — just your tanzcds folder.\n"
    "➕  Both — the repository and the favorites library.":
        "🌐  Hele repository — elk bestand onder je muziekrepository (globaal zoeken).\n"
        "🎯  Favorietenbibliotheek — alleen je tanzcds-map.\n"
        "➕  Beide — de repository en de favorietenbibliotheek.",
    "Standard dances": "Standaarddansen",
    "Latin dances": "Latijnse dansen",
    "Interleave short social-dance rounds — needs those tracks in your library.":
        "Korte rondes sociale dansen tussenvoegen — vereist die nummers in je bibliotheek.",
    "No Paso Doble": "Geen Paso Doble",
    # 🤸 party round order
    "Dances come in rounds; the round order below sets which and how long (not competition rounds).":
        "Dansen komen in rondes; de rondevolgorde hieronder bepaalt welke en hoe lang (geen wedstrijdrondes).",
    "Round order:":
        "Rondevolgorde:",
    "Standard %s":
        "Standaard %s",
    "Latin %s":
        "Latijn %s",
    "Social %s":
        "Sociaal %s",
    "%s Standard":
        "%s standaard",
    "%s Latin":
        "%s Latijn",
    "%s social":
        "%s sociaal",
    "Standard":
        "Standaard",
    "Latin":
        "Latijn",
    "Social":
        "Sociaal",
    "+ Add round":
        "+ Ronde toevoegen",
    "Add a round at the end; drag it where it belongs.":
        "Voegt aan het eind een ronde toe; sleep die naar de juiste plek.",
    "Drag to move this round.":
        "Sleep om deze ronde te verplaatsen.",
    "Titles in this round.":
        "Titels in deze ronde.",
    "Remove this round.":
        "Deze ronde verwijderen.",
    "A ready-made order; it sets the rounds below.":
        "Een kant-en-klare volgorde; die stelt de rondes hieronder in.",
    "The rounds, repeated to the end of the list (drag a round to move it):":
        "De rondes, herhaald tot het eind van de lijst (sleep een ronde om die te verplaatsen):",
    "Save as preset":
        "Opslaan als voorinstelling",
    "Keep the rounds below in the list.":
        "Bewaart de rondes hieronder in de lijst.",
    "Take your own preset out of the list.":
        "Haalt je eigen voorinstelling uit de lijst.",
    "🧒 Kids: all":
        "🧒 Kinderen: alle",
    "✅ Fine for kids":
        "✅ Geschikt voor kinderen",
    "🚫 Not for kids":
        "🚫 Niet voor kinderen",
    'By the kid flag: your own flag first, else the lyrics analysis.\nFine needs your ✅ or the whole song heard without a hit;\nmaybe is a mild word, or the word lists and the AI check disagree;\na title nobody analysed shows only under 🧒 Kids: all.':
        'Volgens de kindermarkering: eerst je eigen, anders de songtekstanalyse.\nGeschikt vraagt je ✅ of het hele nummer zonder treffer gehoord;\nMisschien is een mild woord, of de woordenlijsten en de AI-controle zijn het oneens;\neen nummer dat niemand analyseerde staat alleen onder 🧒 Kinderen: alle.',
    '🟡 Maybe for kids':
        '🟡 Misschien voor kinderen',
    "1 social":
        "1 sociaal",
    "📤  Export database…":
        "📤  Database exporteren…",
    "📤 Export database":
        "📤 Database exporteren",
    "Exporting the database…":
        "Database wordt geëxporteerd…",
    "The export did not run:":
        "Het exporteren is niet uitgevoerd:",
    "again from the start":
        "weer van voren af aan",
    "Round order: %s":
        "Rondevolgorde: %s",
    "“%s” is not a block like S3, L3 or M1-2":
        "‘%s’ is geen blok zoals S3, L3 of M1-2",
    "“%s”: only a social block may be 1-2":
        "‘%s’: alleen een sociaal blok mag 1-2 zijn",
    "“%s”: 1 to %d titles":
        "‘%s’: 1 tot %d titels",
    "needs at least one Standard (S) or Latin (L) block":
        "heeft minstens één standaard- (S) of Latijns blok (L) nodig",
    "all Standard rounds hold the same number of titles, and so do all Latin rounds":
        "alle standaardrondes hebben evenveel titels, en zo ook alle Latijnse rondes",
    "Standard and Latin rounds take turns":
        "standaard- en Latijnse rondes wisselen elkaar af",
    "Late Wiener Walzer (hold back early / not back-to-back)":
        "Weense wals laat (vroeg achterhouden / niet direct na elkaar)",
    "Late Paso Doble (not in the first ~40 songs)":
        "Paso Doble laat (niet in de eerste ~40 nummers)",
    "Failed — nothing was changed.": "Mislukt — er is niets gewijzigd.",
    "♻️  Restoring your last session…": "♻️  Je laatste sessie herstellen…",
    "Indexing whole repository…": "Hele repository indexeren…",
    "Build / refresh librosa audio index":
        "librosa-audio-index opbouwen / vernieuwen",
    "Scanning repository…": "Repository doorzoeken…",
    "Cleaning up database…": "Database opruimen…",
    "Re-learning playlist popularity…":
        "Populariteit van afspeellijsten opnieuw leren…",
    "Loading repository from cache…": "Repository uit de cache laden…",
    "🔊 Audio backend": "🔊 Audio-backend",
    "The audio backend is chosen when the app starts, so the new one takes over after a restart.\n"
    "\n"
    "Restart now?":
        "De audio-backend wordt bij het starten van de app gekozen, dus de nieuwe werkt pas na een herstart.\n"
        "\n"
        "Nu opnieuw starten?",
    "The theme, the accent colour and the language are applied while the app starts, so they take over after a restart.\n"
    "\n"
    "Restart now?":
        "Het uiterlijk, de accentkleur en de taal worden bij het starten van de app toegepast, dus ze werken pas na een herstart.\n"
        "\n"
        "Nu opnieuw starten?",
    "📂  Nothing new — all tracks already in the wishlist":
        "📂  Niets nieuws — alle nummers staan al op de wensenlijst",
    "Length": "Lengte",
    "Drag <b>.m3u playlists</b> (or audio files) here to check their tracks for the same issues — tempo label vs measured, TSO takt range, play length — plus the playlists' round structure (heat tempo spread).":
        "Sleep hier <b>.m3u-afspeellijsten</b> (of audiobestanden) naartoe om hun nummers op dezelfde problemen te controleren — tempolabel tegen meting, TSO-maatbereik, speelduur — plus de rondeopbouw van de afspeellijsten (tempospreiding per heat).",
    "Drag <b>.m3u playlists</b> here to check their track paths against the <b>search folders</b> (Settings). Broken references <b>and valid paths on a different root</b> (e.g. C:) that can be re-rooted there are listed per playlist; <b>🧭 Fix &amp; overwrite</b> rewrites those path lines <b>in place</b> — only the file path changes, every #EXTINF / comment line is kept exactly as-is.":
        "Sleep hier <b>.m3u-afspeellijsten</b> naartoe om hun nummerpaden te controleren tegen de <b>zoekmappen</b> (Instellingen). Kapotte verwijzingen <b>en geldige paden op een andere schijf</b> (bijv. C:) die daar opnieuw gekoppeld kunnen worden, worden per afspeellijst getoond; <b>🧭 Corrigeren &amp; overschrijven</b> herschrijft die padregels <b>ter plekke</b> — alleen het bestandspad verandert, elke #EXTINF- / commentaarregel blijft precies zoals ze is.",
    "↶  Nothing to undo": "↶  Niets om ongedaan te maken",
    "↷  Nothing to redo": "↷  Niets om opnieuw te doen",
    "✅  No wishlist tracks are in an open playlist":
        "✅  Geen nummers van de wensenlijst staan in een open afspeellijst",
    "🔁  Cleared all replacement marks": "🔁  Alle vervangmarkeringen gewist",
    "✅  Kept all titles": "✅  Alle titels behouden",
    "✅  No duplicate titles in this list":
        "✅  Geen dubbele titels in deze lijst",
    "Already in the list — nothing added":
        "Staat al in de lijst — niets toegevoegd",
    "⭐  Already in the wishlist — nothing added":
        "⭐  Staat al op de wensenlijst — niets toegevoegd",
    "Replace the existing track with this one?":
        "Het bestaande nummer door dit nummer vervangen?",
    "Remove heat": "Heat verwijderen",
    "Remove round": "Ronde verwijderen",
    "Remove backup": "Reserve verwijderen",
    "Remove this backup song?": "Dit reservenummer verwijderen?",
    "⬆  Backup moved up into the empty slot":
        "⬆  Reserve is naar de lege plek opgeschoven",
    "Couldn't read the dropped track(s).":
        "De neergezette nummers konden niet worden gelezen.",
    "📊 Loudness probe failed": "📊 Luidheidsmeting mislukt",
    "🔇 Silence probe failed": "🔇 Stiltecontrole mislukt",
    "Slot defaults — apply to every page":
        "Standaardwaarden voor plekken — gelden voor elke pagina",
    "Pad keys — travel with the pad": "Padtoetsen — reizen mee met het pad",
    "🔈  announcing…": "🔈  aankondigen…",
    "🛑  held": "🛑  vastgehouden",
    "🐂  detecting highlights…": "🐂  hoogtepunten herkennen…",
    "🐂  plays to the end": "🐂  speelt tot het einde",
    "🎯  stop reached — ⏯ to go on": "🎯  stop bereikt — ⏯ om door te gaan",
    "🐂  Stop Paso Doble after highlight":
        "🐂  Paso Doble stoppen na hoogtepunt",
    "⏭  Auto-advance to next song": "⏭  Automatisch naar het volgende nummer",
    "over the first bars": "over de eerste maten",
    "before the music starts": "voordat de muziek begint",
    "⏸  No pause between songs": "⏸  Geen pauze tussen nummers",
    "🔁  Start again at the end": "🔁  Aan het einde opnieuw beginnen",
    "🗑  Remove played titles from the list":
        "🗑  Gespeelde titels uit de lijst verwijderen",
    "A title that ran to its end leaves its list, so the list only\nholds what is still to come. ⏭ or starting another title does\nnot count as played. ↶ Undo brings a title back.\n\nWhile it is on, 🔁 Start again at the end is off: an emptied\nlist has nothing to start again with.":
        "Een titel die tot het einde speelde, verlaat zijn lijst; zo bevat\nde lijst alleen wat nog komt. ⏭ of een andere titel starten\ntelt niet als gespeeld. ↶ Ongedaan maken haalt een titel terug.\n\nZolang dit aan staat, staat 🔁 Aan het einde opnieuw beginnen\nuit: een geleegde lijst heeft niets om opnieuw mee te beginnen.",
    "⏹  Stop:":
        "⏹  Stoppen:",
    "Never":
        "Nooit",
    "After this title":
        "Na dit nummer",
    "After … titles":
        "Na … nummers",
    "At …":
        "Om …",
    "Let the music stop by itself: after the title playing now,\nafter a number of titles (the one playing now is the first),\nor with the first title that ends at or after a time of day.\n\nA title is not cut: it plays to its end, then the next one\nwaits on the player for ⏯ — unless an \"At …\" time is set to\nfade it. A ⏭ skip does not count as an end.\n\nSet for this evening only. After a crash or a restart\nthe app offers to set a time again.\n\nNeeds ⏭ auto-advance.":
        "De muziek vanzelf laten stoppen: na het nummer dat nu speelt,\nna een aantal nummers (het huidige is het eerste)\nof met het eerste nummer dat om of na een tijdstip eindigt.\n\nEen nummer wordt niet afgekapt: het speelt tot het einde, daarna\nwacht het volgende in de speler op ⏯ — tenzij een „Om …”-tijd op\nuitfaden staat. Een ⏭ sprong telt niet als einde.\n\nAlleen voor deze avond. Na een crash of herstart\nbiedt de app aan een tijdstip opnieuw in te stellen.\n\nVereist ⏭ automatisch doorgaan.",
    "play it to its end":
        "tot het einde spelen",
    "fade out at the time":
        "uitfaden op het tijdstip",
    "hybrid: fade if ≥ 1:30 played":
        "hybride: uitfaden bij ≥ 1:30 gespeeld",
    "What the title playing at the time does:\n\nPlay it to its end — the first title that ends at or after the\ntime is the last.\nFade out at the time — it fades out the moment the time comes.\nHybrid — it fades if it had played 1:30 by then, a younger\none plays to its end.\n\nA title that starts after the time always plays to its end.\nThis choice is remembered.":
        "Wat het nummer doet dat op het tijdstip speelt:\n\nTot het einde spelen — het eerste nummer dat om of na het\ntijdstip eindigt, is het laatste.\nUitfaden op het tijdstip — het faadt uit zodra het tijdstip er is.\nHybride — het faadt uit als het dan al 1:30 speelde, een\nkorter gespeeld nummer speelt tot het einde.\n\nEen nummer dat na het tijdstip begint, speelt altijd tot het einde.\nDeze keuze wordt onthouden.",
    "The first title that ends at or after this time is the last.\nOnly times still to come are offered, on through midnight to about 2.\nDouble-click the time to type any other.":
        "Het eerste nummer dat om of na dit tijdstip eindigt, is het laatste.\nAlleen tijden die nog komen staan in de lijst, over middernacht tot ongeveer 2 uur.\nDubbelklik op het tijdstip om een ander in te typen.",
    "⏹  Stops after this title":
        "⏹  Stopt na dit nummer",
    "⏹  Stops after %d titles":
        "⏹  Stopt na %d nummers",
    "⏹  Stops at %s":
        "⏹  Stopt om %s",
    "⏹  Stopped as planned":
        "⏹  Gestopt zoals gepland",
    "⏹ Stopped as planned — ⏯ plays the next title.":
        "⏹ Gestopt zoals gepland — ⏯ speelt het volgende nummer.",
    "The evening stopped %d min ago, with %d titles played.":
        "De avond brak %d min geleden af, met %d gespeelde nummers.",
    "Grey them out again? Nothing starts by itself.":
        "Weer grijs maken? Niets start vanzelf.",
    "The music was set to stop at %s.":
        "De muziek zou om %s stoppen.",
    "Set this time again? Nothing starts by itself.":
        "Dit tijdstip weer instellen? Niets start vanzelf.",
    "The music stops at %s again.":
        "De muziek stopt weer om %s.",
    "The %d titles played this evening grey out again.":
        "De %d vanavond gespeelde nummers worden weer grijs.",
    "▶ Pick up the evening?":
        "▶ De avond hervatten?",
    "▶  Pick up":
        "▶  Hervatten",
    "Start fresh":
        "Opnieuw beginnen",
    "▶ Evening picked up — %d titles played.":
        "▶ Avond hervat — %d nummers gespeeld.",
    "Pause between songs:": "Pauze tussen nummers:",
    "🔈  Announce next dance": "🔈  Volgende dans aankondigen",
    "…with heat": "…met heat",
    "Endless repeat":
        "Eindeloze herhaling",
    "🔁 This title has a play length of %s, so it would fade out there and start again.\n\nRepeat it at its full length instead?":
        "🔁 Deze titel heeft een speelduur van %s, dus hij zou daar uitfaden en opnieuw beginnen.\n\nIn plaats daarvan in volledige lengte herhalen?",
    "Full length":
        "Volledige lengte",
    "Play length %s":
        "Speelduur %s",
    "Endless repeat is on":
        "Eindeloos herhalen staat aan",
    "🔁 This title starts again every time it ends, so the list\n"
    "will not move on to the next one.\n\n"
    "Switch endless repeat off?":
        "🔁 Dit nummer begint telkens opnieuw als het eindigt, dus de lijst\n"
        "gaat niet door naar het volgende.\n\n"
        "Eindeloos herhalen uitzetten?",
    "🔊  Equalize volume": "🔊  Volume gelijktrekken",
    "🖼  Show artwork":
        "🖼  Hoes tonen",
    "A cover next to the title on the player card.":
        "Een afbeelding naast de titel op de spelerkaart.",
    "〰  Show waveform":
        "〰  Golfvorm tonen",
    "The title's waveform in place of the player card's seek bar.":
        "De golfvorm van de titel in plaats van de zoekbalk van de spelerkaart.",
    "Draw the playing title's waveform in place of the seek bar: quiet\n"
    "passages, the skipped silence, the Paso Doble highlights and\n"
    "where the fade-out of a timed cut begins. Click it to jump.":
        "De golfvorm van het spelende nummer in plaats van de zoekbalk tekenen: stille\n"
        "passages, de overgeslagen stilte, de hoogtepunten van de Paso Doble en\n"
        "waar de fade-out van een getimede knip begint. Klik om te springen.",
    "The waveform of the title — what has played is blue, all of it\n"
    "red in the final seconds. The broad orange bar is where it plays.\n"
    "Shaded: silence the player skips · thin orange: Paso Doble\n"
    "highlights · red-tinted: the fade-out of a timed cut · gold: the\n"
    "fade-in · green line: where the title starts · golden line: where\n"
    "a final's title faded out into the celebration.\n"
    "Click to jump there.":
        "De golfvorm van het nummer — wat al gespeeld is, is blauw, in de\n"
        "laatste seconden alles rood. De brede oranje balk is waar het speelt.\n"
        "Gearceerd: stilte die de speler overslaat · dun oranje: hoogtepunten\n"
        "van de Paso Doble · roodachtig: de fade-out van een getimede knip · goud:\n"
        "de fade-in · groene lijn: waar het nummer begint · gouden lijn:\n"
        "waar een nummer van de finale uitfadede naar de viering.\n"
        "Klik om daarheen te springen.",
    "▶️  Double-click starts the title": "▶️  Dubbelklik start het nummer",
    "Reset the time marker?": "Tijdmarkering wissen?",
    "A title is playing. “%s” has a time marker at %s.\n"
    "Stop the playing title and start it from where?":
        "Er speelt een nummer. “%s” heeft een tijdmarkering op %s.\n"
        "Het spelende nummer stoppen en vanaf waar starten?",
    "At the marker": "Bij de markering",
    "From the beginning": "Vanaf het begin",
    "Start from where?": "Waar beginnen?",
    "You moved the playhead of “%s” to %s.\nStart it from where?": "Je hebt de afspeelpositie van ‘%s’ naar %s gezet.\nWaar moet hij beginnen?",
    "At %s": "Bij %s",
    "🎚  TSO pitch to the heat tempo": "🎚  TSO: naar het heattempo trekken",
    "↩  Remember where a title stopped": "↩  Onthouden waar een nummer stopte",
    "☀  Keep the screen awake": "☀  Het scherm wakker houden",
    "Show the transport on this screen": "De bediening op dit scherm tonen",
    "Show the title played before this one": "Het vorige nummer tonen",
    "Show the timetable  ·  T\n"
    "Right-click to edit it":
        "Het tijdschema tonen  ·  T\n"
        "Rechtsklik om het te bewerken",
    "Close the presenter screen": "Het presentatiescherm sluiten",
    "Pause / resume\nWhile paused, the 🎶 background pads stay down.":
        "Pauze / verder\nTijdens de pauze blijven de 🎶 achtergrondpads omlaag.",
    "Previous title": "Vorig nummer",
    "Play / pause": "Afspelen / pauze",
    "Next title": "Volgend nummer",
    "Position in the title": "Positie in het nummer",
    "Over to the break music": "Naar de pauzemuziek",
    "Back 10 s": "10 s terug",
    "Forward 10 s": "10 s vooruit",
    "Extend the pause": "Pauze verlengen",
    "Fade out and hold": "Uitfaden en stilhouden",
    "Duck the music": "Muziek dempen",
    "Waveform": "Golfvorm",
    "Pin the tempo": "Tempo vastzetten",
    "Number of titles": "Aantal nummers",
    "Time of the stop": "Tijd van de stop",
    "How the last title ends": "Hoe het laatste nummer eindigt",
    "Shape of the crossfade": "Verloop van het overvloeien",
    "Screen for the presenter": "Scherm voor de presentatie",
    "Time": "Tijd",
    "Until": "Tot",
    "What": "Wat",
    "Note": "Notitie",
    "♪ Takt meter": "♪ Maatmeter",
    "Takt count:": "Getelde maten:",
    "Target:": "Streefwaarde:",
    " Takt/min": " maten/min",
    "Correction needed:": "Benodigde correctie:",
    "Apply": "Toepassen",
    "Apply this correction to the tempo fader.":
        "Deze correctie op de tempofader toepassen.",
    "Next dances": "Volgende dansen",
    "⌨  Keyboard": "⌨  Toetsenbord",
    "Space": "Spatie",
    "Play / stop the selected song": "Het gekozen nummer afspelen / stoppen",
    "Seek 30 s back / forward while playing":
        "Tijdens het afspelen 30 s terug / vooruit springen",
    "Ctrl + R  or  Ctrl + N": "Ctrl + R  of  Ctrl + N",
    "Re-roll (regenerate) the selected song":
        "Het gekozen nummer opnieuw kiezen (opnieuw genereren)",
    "Save the focused playlist / wishlist as M3U":
        "De actieve afspeellijst / wensenlijst als M3U opslaan",
    "Save the whole session state (decks, wishlists, layout)":
        "De hele sessiestatus opslaan (decks, wensenlijsten, indeling)",
    "Undo / redo (also Ctrl + Shift + Z)":
        "Ongedaan maken / opnieuw (ook Ctrl + Shift + Z)",
    "Ctrl + X  or  Ctrl + W": "Ctrl + X  of  Ctrl + W",
    "Close the active dialog or the preview mini player":
        "Het actieve dialoogvenster of de mini-voorluisterspeler sluiten",
    "Remove the selected rows (wishlist) / empty the selected heat slots (deck)":
        "De gekozen rijen verwijderen (wensenlijst) / de gekozen heatplekken leegmaken (deck)",
    "Del  with nothing selected": "Del  zonder selectie",
    "Clear that whole playlist / wishlist (confirmed) — same when every song is selected at once":
        "Die hele afspeellijst / wensenlijst leegmaken (met bevestiging) — hetzelfde als alle nummers tegelijk zijn gekozen",
    "Clear the focused playlist / wishlist (confirmed), wherever the cursor is":
        "De actieve afspeellijst / wensenlijst leegmaken (met bevestiging), waar de cursor ook staat",
    "Dynamic deck: remove the whole heat under the cursor (on a ↳ backup row: just that backup)":
        "Dynamisch deck: de hele heat onder de cursor verwijderen (op een ↳ reserverij: alleen die reserve)",
    "Dynamic deck or free running order: mark / unmark the selected song(s) for potential replace (❗ orange). Ctrl + 1 does the same, but only while the 🎛 cartwall is hidden — the wall claims that key for its first pad":
        "Dynamisch deck of vrije speelvolgorde: de gekozen nummers markeren / ontmarkeren voor mogelijke vervanging (❗ oranje). Ctrl + 1 doet hetzelfde, maar alleen zolang de 🎛 cartwall verborgen is — de wand neemt die toets voor zijn eerste pad",
    "F2  in the 📅 tournament tree": "F2  in de 📅 toernooiboom",
    "Rename the entry under the cursor (Del removes it)":
        "Het item onder de cursor hernoemen (Del verwijdert het)",
    "Ctrl + A  in 🏆 Tournaments": "Ctrl + A  in 🏆 Toernooien",
    "Mark every slot of the folder, or every entry of the tree — Del and a drag then take them all":
        "Elke plek van de map markeren, of elk item van de boom — Del en slepen nemen ze dan allemaal mee",
    "Click a star in the ★ column": "Klik op een ster in de kolom ★",
    "Rate the title; click the star the rating ends on to clear it":
        "Het nummer waarderen; klik op de ster waar de waardering eindigt om ze te wissen",
    "Esc  in the 🖥 presenter window": "Esc  in het 🖥 presentatievenster",
    "This cheat sheet": "Dit overzicht",
    "Nothing found": "Niets gevonden",
    "🔍  Find a key or an action…": "🔍  Zoek een toets of een actie…",
    "⚙  Settings…  (F12 / Ctrl+Alt+S)": "⚙  Instellingen…  (F12 / Ctrl+Alt+S)",
    "Open ⚙ Settings": "⚙ Instellingen openen",
    "Fullscreen on / off — with date and time in the status bar":
        "Volledig scherm aan / uit — met datum en tijd in de statusbalk",
    "🖱  Mouse": "🖱  Muis",
    "Click a round / dance header": "Klik op een ronde- / danskop",
    "Collapse or expand that section": "Die sectie in- of uitklappen",
    "Double-click a deck title": "Dubbelklik op een decknaam",
    "Rename the playlist / wishlist":
        "De afspeellijst / wensenlijst hernoemen",
    "▾ / ▸ arrow in a deck header": "Pijl ▾ / ▸ in een deckkop",
    "Fold the deck to a header tab (click the tab to reopen)":
        "Het deck inklappen tot een koptab (klik op de tab om het weer te openen)",
    "Drag a row": "Een rij slepen",
    "Move a song to another slot, deck, wishlist — or drop it into Explorer / UltraMixer":
        "Een nummer naar een andere plek, ander deck of wensenlijst verplaatsen — of het in Verkenner / UltraMixer neerzetten",
    "Drag a dance header": "Een danskop slepen",
    "Reorder the dance columns of a static deck":
        "De danskolommen van een statisch deck herschikken",
    "Right-click ▸ 🔍 Find a genre": "Rechtsklik ▸ 🔍 Genre zoeken",
    "Jump to a song by name; or highlight every row of a genre at once":
        "Op naam naar een nummer springen; of alle rijen van een genre "
        "tegelijk oplichten",
    "Ctrl + drag onto a filled slot": "Ctrl + slepen naar een gevulde plek",
    "Dynamic deck: replace the song in that slot with the dragged one":
        "Dynamisch deck: het nummer op die plek vervangen door het gesleepte",
    "Drop a file from outside": "Een bestand van buiten neerzetten",
    "Replace a slot / add to a wishlist (.m3u on a deck imports it)":
        "Een plek vervangen / aan een wensenlijst toevoegen (een .m3u op een deck importeert hem)",
    "▶ or Space on a 📚 library row":
        "▶ of Spatie op een rij van de 📚 bibliotheek",
    "Preview that track in the mini player":
        "Dat nummer voorbeluisteren in de minispeler",
    "Double-click a 📚 library row":
        "Dubbelklik op een rij van de 📚 bibliotheek",
    "Open the track in your external audio player — when ⚙ Settings → ▶ Player allows it":
        "Het nummer openen in je externe audiospeler — als ⚙ Instellingen → ▶ Speler het toestaat",
    "📂  Double-click on a title in 📚 the library:":
        "📂  Dubbelklik op een nummer in 📚 de bibliotheek:",
    "📚 Library":
        "📚 Bibliotheek",
    "Only for 📚 the library and the 🏆 lists while planning. In ▶ Playing mode a double-click always plays or cues the title.":
        "Alleen voor 📚 de bibliotheek en de 🏆 lijsten tijdens het plannen. In de modus ▶ Afspelen speelt of cuet een dubbelklik het nummer altijd.",
    "Nothing":
        "Niets",
    "Open external player":
        "In externe speler openen",
    "What a double-click on a title does in 📚 the library and the 🏆\ntournament lists.\n\nNothing: the title stays as it is; ▶ plays it.\nOpen external player: the program your system plays music with\n(on a Mac, Music) — in the decks and the dialogs too.\nEdit tags: the 🏷 Tags editor, where you choose what Save\nwrites into the file and what stays in the app.\n\nRight-click still offers all of it, and in Playing mode a\ndouble-click always plays or cues the title.":
        "Wat een dubbelklik op een nummer doet in 📚 de bibliotheek en de 🏆\ntoernooilijsten.\n\nNiets: het nummer blijft zoals het is; ▶ speelt het.\nIn externe speler openen: het programma waarmee je systeem muziek\nafspeelt (op een Mac: Muziek) — ook in de decks en de dialogen.\nTags bewerken: de 🏷 Tags-editor, waar je kiest wat Opslaan in het\nbestand schrijft en wat in de app blijft.\n\nRechtsklik biedt nog steeds alles aan, en in de afspeelmodus\nspeelt of laadt een dubbelklik het nummer altijd.",
    "Edit tags":
        "Tags bewerken",
    "▶ / ■ in a row": "▶ / ■ in een rij",
    "Play / stop exactly that song": "Precies dat nummer afspelen / stoppen",
    "↺ in a row / header": "↺ in een rij / kop",
    "Re-roll that song / every song of the dance or round":
        "Dat nummer opnieuw kiezen / elk nummer van de dans of de ronde",
    "Drop files on a pad": "Bestanden op een pad neerzetten",
    "Assign that sample — a multi-select fills the free pads after it (an empty pad can also be clicked to browse)":
        "Dat sample toewijzen — een meervoudige selectie vult de vrije pads erna (op een leeg pad kun je ook klikken om te bladeren)",
    "Click a pad": "Klik op een pad",
    "Fire it over the running music; click again to fade it out":
        "Het over de lopende muziek afvuren; nog eens klikken om het weg te faden",
    "Fire the first nine pads of the page on screen (works from anywhere while the wall is shown, and takes Ctrl + 1 away from the mark shortcut above)":
        "De eerste negen pads van de getoonde pagina afvuren (werkt overal zolang de wand zichtbaar is, en neemt Ctrl + 1 af van de markeersneltoets hierboven)",
    "Right-click a pad": "Rechtsklik op een pad",
    "🎨 colour straight away, or Settings… for label, volume, its own key, 🔁 endless repeat and whether it ducks the music":
        "🎨 meteen een kleur, of Instellingen… voor label, volume, een eigen toets, 🔁 eindeloos herhalen en of het de muziek dempt",
    "Drag a pad onto another": "Een pad op een ander slepen",
    "Swap the two pads": "De twee pads ruilen",
    "Stop every pad (same as ⏹ Stop all)":
        "Alle pads stoppen (hetzelfde als ⏹ Alles stoppen)",
    "⚙  Settings…": "⚙  Instellingen…",
    "🎨  Colour": "🎨  Kleur",
    "🗑  Clear pad": "🗑  Pad leegmaken",
    "Wall default": "Standaard van de cartwall",
    "Grey": "Grijs",
    "Green": "Groen",
    "Red": "Rood",
    "Olive": "Olijf",
    "Purple": "Paars",
    "White": "Wit",
    "📂  Show in Explorer (not saved as a file yet)":
        "📂  Tonen in Verkenner (nog niet als bestand opgeslagen)",
    "Unfold this wishlist": "Deze wensenlijst uitklappen",
    "Fold to a tab": "Inklappen tot een tab",
    "🔁  Mark for potential replace\tCtrl+M":
        "🔁  Markeren voor mogelijke vervanging\tCtrl+M",
    "🔁  Unmark (potential replace)\tCtrl+M":
        "🔁  Markering weghalen (mogelijke vervanging)\tCtrl+M",
    "➕  Create new round": "➕  Nieuwe ronde aanmaken",
    "➕  Insert new round after %s": "➕  Nieuwe ronde invoegen na %s",
    "🗑  Remove %s from this round (keep other dances)":
        "🗑  %s uit deze ronde verwijderen (andere dansen blijven)",
    "🗑  Remove %s from all rounds and heats":
        "🗑  %s uit alle rondes en heats verwijderen",
    "🔒  Back to a planned grid": "🔒  Terug naar een gepland raster",
    "🔒  Switch to static mode": "🔒  Naar de statische modus",
    "🔓  Switch to dynamic mode": "🔓  Naar de dynamische modus",
    "🧹  Empty this wishlist": "🧹  Deze wensenlijst leegmaken",
    "Columns in every playlist": "Kolommen in elke afspeellijst",
    "Columns in every wishlist": "Kolommen in elke wensenlijst",
    "Columns in every party list": "Kolommen in elke feestlijst",
    "Σ  %d song": "Σ  %d nummer",
    "Σ  %d songs": "Σ  %d nummers",
    "other": "ander",
    "✦new": "✦nieuw",
    "new": "nieuw",
    "Round": "Ronde",
    "Female": "Vrouwelijk",
    "Male": "Mannelijk",
    "Mixed": "Gemengd",
    # ── 🎙 the voice line under 🔈 Announce next dance ──
    "🎙  Announcement voice:": "🎙  Stem van de omroep:",
    "The voice, the heat number and whether the dance is\nnamed over the music or before it are set in\n⚙ Settings → ▶ Player.":
        "De stem, het heatnummer en of de dans over de muziek of ervoor\nwordt genoemd, stel je in onder\n⚙ Instellingen → ▶ Speler.",
    "Female voice": "Vrouwenstem",
    "Male voice": "Mannenstem",
    "Mixed voices": "Gemengde stemmen",
    "with heat": "met heat",
    "heat only": "alleen de groep",
    "Only the heat is announced": "Alleen de groep wordt omgeroepen",
    "The announcement is set to say only the heat (“Heat 1”),\nnot the dance.\n\nWhat should it say?": "De aankondiging is ingesteld op alleen de groep („Groep 1”),\nniet de dans.\n\nWat moet er worden omgeroepen?",
    "Only the dance": "Alleen de dans",
    "Dance with heat": "Dans met groep",
    "Only the heat": "Alleen de groep",
    "🔢  Only the heat, not the dance (practice)": "🔢  Alleen de groep, niet de dans (training)",
    "On: every call says just “Heat 1”, without “Next dance” and\n"
    "without the dance, whatever the two boxes above say.\n"
    "Where there is no heat to call (or one past 8, which was never\n"
    "recorded), the dance is called as usual.":
        "Aan: elke omroep zegt alleen “Groep 1”, zonder “Volgende dans” en\n"
        "zonder de dans, wat de twee vakjes hierboven ook zeggen.\n"
        "Waar geen groep om te roepen is (of een boven 8, die nooit is\n"
        "opgenomen), wordt de dans zoals gewoonlijk omgeroepen.",
    "📣  Say “Next dance” before the dance": "📣  “Volgende dans” voor de dans zeggen",
    "On: the pause announces “Next dance: Rumba”.\n"
    "Off: just “Rumba” (with the heat number, if that is on).\n"
    "\n"
    "A dance named as its music starts is always said without it.":
        "Aan: de pauze kondigt „Volgende dans: Rumba” aan.\n"
        "Uit: alleen „Rumba” (met het heatnummer, als dat aan staat).\n"
        "\n"
        "Een dans die bij de start van zijn muziek genoemd wordt, altijd zonder.",
    "🗣  Dance is named:": "🗣  Dans wordt genoemd:",
    "over the music": "over de muziek",
    "before the music": "voor de muziek",
    "🎉  Party check": "🎉  Feestcontrole",
    "Check the party list — rounds, the late WW / PD rules,\n"
    "duplicates, takt and over-long titles.":
        "De feestlijst controleren — rondes, de regels ‘Weense wals laat’ / ‘Paso Doble laat’,\n"
        "dubbele nummers, maat en te lange titels.",
    "Party list": "Feestlijst",
    "Undo": "Ongedaan maken",
    "Redo": "Opnieuw",
    "Search the transcribed lyrics too": "Ook in de uitgeschreven songteksten zoeken",
    "Collapse every folder": "Alle mappen inklappen",
    "Open every folder": "Alle mappen openen",
    "Shuffle the party list": "Feestlijst schudden",
    "Check the party list": "Feestlijst controleren",
    "Fold the panel to its header": "Het paneel tot zijn kopregel inklappen",
    "Back to the automatic party list": "Terug naar de automatische feestlijst",
    "Edit the party list by hand": "Feestlijst met de hand bewerken",
    "Fold this playlist to a tab": "Deze afspeellijst tot een tabblad inklappen",
    "Fold the library and the tournaments away": "Bibliotheek en toernooien inklappen",
    "Fold the panel on the left away": "Het linkerpaneel inklappen",
    "Forget this title's highlights": "Hoogtepunten van deze titel vergeten",
    "Pick the closing song": "Afsluiter kiezen",
    "The evening's running order": "Het verloop van de avond",
    "Guest requests": "Verzoekjes van gasten",
    "Relaxed": "Gezellig",
    "Reset the tempo": "Tempo herstellen",
    "Tempo check and equalizer": "Tempocontrole en equalizer",
    "🎉 <b>%s</b> — %d titles, 1 finding":
        "🎉 <b>%s</b> — %d titels, 1 bevinding",
    "🎉 <b>%s</b> — %d titles, %d findings":
        "🎉 <b>%s</b> — %d titels, %d bevindingen",
    "✅  Nothing to report — the list reads like one the party builder would have made.":
        "✅  Niets te melden — de lijst leest als een die de feestgenerator gemaakt zou hebben.",
    "↻  Check again": "↻  Opnieuw controleren",
    "🔁 Rounds": "🔁 Rondes",
    "⏳ Spacing": "⏳ Afstanden",
    "👯 Duplicates": "👯 Dubbele",
    "⏱ Length": "⏱ Lengte",
    "row %d": "rij %d",
    "Standard rounds": "Standaardrondes",
    "Latin rounds": "Latijnse rondes",
    "Social rounds": "Sociale rondes",
    "“%s” is %d title long, not %d — from ":
        "‘%s’ is %d titel lang, geen %d — vanaf ",
    "“%s” is %d titles long, not %d — from ":
        "‘%s’ is %d titels lang, geen %d — vanaf ",
    "a round": "een ronde",
    "the Samba plays two %s running, the second at ":
        "de Samba speelt in twee %s achter elkaar, de tweede op ",
    "“%s” opens the section with %s, not %s — from ":
        "‘%s’ opent de sectie met %s, niet met %s — vanaf ",
    "nothing": "niets",
    "two %s run back to back — “%s” starts at ":
        "twee %s direct na elkaar — ‘%s’ begint op ",
    ", with no round of the other section between them.":
        ", zonder een ronde van de andere sectie ertussen.",
    "the %s never plays — %d %s and not one of them.":
        "de %s speelt nooit — %d %s en in geen enkele.",
    "the %s sits out %d %s running, from ":
        "de %s slaat %d %s achter elkaar over, vanaf ",
    "the Wiener Walzer opens the evening at ":
        "de Wiener Walzer opent de avond op ",
    " — “late WW” holds it back until %d titles have played.":
        " — ‘Weense wals laat’ houdt hem tegen tot er %d titels gespeeld zijn.",
    "a Paso Doble plays at ": "een Paso Doble speelt op ",
    " — “late PD” holds the first one back until %d titles have played.":
        " — ‘Paso Doble laat’ houdt de eerste tegen tot er %d titels gespeeld zijn.",
    "two Paso Dobles sit %d Latin round apart, the second at ":
        "twee Paso Dobles liggen %d Latijnse ronde uit elkaar, de tweede op ",
    "two Paso Dobles sit %d Latin rounds apart, the second at ":
        "twee Paso Dobles liggen %d Latijnse rondes uit elkaar, de tweede op ",
    " — the rule is %d.": " — de regel is %d.",
    "“%s” plays %d times, at ": "‘%s’ speelt %d keer, op ",
    "“%s” and “%s” look like the same song, at ":
        "‘%s’ en ‘%s’ lijken hetzelfde nummer, op ",
    "“%s” is a %s at T%d, outside T%d–T%d — ":
        "‘%s’ is een %s op T%d, buiten T%d–T%d — ",
    "“%s” runs %d:%02d, past %d:%02d — ":
        "‘%s’ duurt %d:%02d, langer dan %d:%02d — ",
    "Class %s": "Klasse %s",
    "★ Rarely (1–%d)": "★ Zelden (1–%d)",
    "★ Proven (≥%d)": "★ Beproefd (≥%d)",
    "Filter by how the track was used so far:\n"
    "✦ never — in none of your playlists\n"
    "★ rarely / proven — in 1–%d vs. %d+ of them\n"
    "📅 not since — played, but the newest playlist\n"
    "carrying it is that old (the year comes from the\n"
    "playlist's path; undated lists don't count as old).":
        "Filteren op hoe het nummer tot nu toe gebruikt is:\n"
        "✦ nooit — in geen van je afspeellijsten\n"
        "★ zelden / beproefd — in 1–%d tegen %d+ ervan\n"
        "📅 niet sinds — gespeeld, maar de nieuwste afspeellijst\n"
        "met het nummer is zo oud (het jaar komt uit het\n"
        "pad van de afspeellijst; lijsten zonder datum tellen niet als oud).",
    "🎄 Seasonal / Christmas": "🎄 Seizoen / Kerst",
    "🎺 Anthems": "🎺 Volksliederen",
    "🎶 Background / non-dance": "🎶 Achtergrond / geen dans",
    "⏱️ Wrong tempo / not tournament": "⏱️ Verkeerd tempo / geen toernooi",
    "👥 Duplicates / raw versions": "👥 Dubbele / ruwe versies",
    # The deck/library column with the cleaned-up file name.
    "Filename": "Bestandsnaam",
    # ⚙ Settings → 🔊 Sound: an output per source.
    "<b>🔈 Outputs</b> — where each part of the evening is heard:":
        "<b>🔈 Uitgangen</b> — waar elk deel van de avond te horen is:",
    "🎵  Music:":
        "🎵  Muziek:",
    "🔈  Announcements:":
        "🔈  Aankondigingen:",
    "🔈 Announcements": "🔈 Aankondigingen",
    "System default (follows the OS)":
        "Systeemstandaard (volgt het systeem)",
    "Same as the music":
        "Zelfde als de muziek",
    'Every output the operating system lists can be chosen. On a sound card\nwith several outputs, each pair that shows up as a device of its own\n("Out 3/4" next to "Out 1/2") can take a source of its own. A card\nlisted as ONE multichannel device offers its further pairs as\n"— Out 3/4" entries. There the app makes the music\'s tempo\nitself (⏩ Tempo): the pitch stays.\n\nA card that is not plugged in plays on the system default until it is back.':
        'Elke uitgang die het besturingssysteem toont, is te kiezen. Bij een\ngeluidskaart met meerdere uitgangen kan elk paar dat als eigen apparaat\nverschijnt ("Out 3/4" naast "Out 1/2") een eigen bron krijgen. Een kaart\ndie als ÉÉN meerkanaalsapparaat verschijnt, biedt zijn verdere paren aan als\nitems "— Out 3/4". Daar maakt de app het tempo van de muziek\nzelf (⏩ Tempo): de toonhoogte blijft.\n\nEen kaart die niet is aangesloten speelt op de systeemstandaard tot hij terug is.',
    '🔀 A card listed as one multichannel device offers its further outputs ("— Out 3/4") to every source. There the app makes the music\'s tempo itself, with the stretch chosen under ⏩ Tempo: the pitch stays, at a little more CPU than on a whole output.':
        '🔀 Een kaart die als één meerkanaalsapparaat verschijnt, biedt zijn verdere uitgangen ("— Out 3/4") aan elke bron. Daar maakt de app het tempo van de muziek zelf, met de rek gekozen onder ⏩ Tempo: de toonhoogte blijft, met iets meer CPU dan op een hele uitgang.',
    "Music on a channel pair":
        "Muziek op een kanaalpaar",
    'On %s the app makes the tempo itself, with the stretch chosen under ⏩ Tempo: the pitch stays, at a little more CPU than on a whole output.\n\nPlay the music on this pair anyway?':
        'Op %s maakt de app het tempo zelf, met de rek gekozen onder ⏩ Tempo: de toonhoogte blijft, met iets meer CPU dan op een hele uitgang.\n\nDe muziek toch op dit paar spelen?',
    "⚠  %s (not connected)":
        "⚠  %s (niet aangesloten)",
    "The music plays on %s — click for the sound settings.":
        "De muziek speelt op %s — klik voor de geluidsinstellingen.",
    "⏹ Stop all music":
        "⏹ Alle muziek stoppen",
    "Cuts the music, every pad and the pre-listen at once, without a fade.":
        "Breekt de muziek, elke pad en het voorbeluisteren meteen af, zonder uitfaden.",
    "🔈 %s is not connected — playing on the system default until it is back.":
        "🔈 %s is niet aangesloten — het speelt op de systeemstandaard tot het terug is.",
    "🔈 %s was unplugged — the music has stopped. ▶ plays on the system default until it is back.":
        "🔈 %s is losgekoppeld — de muziek is gestopt. ▶ speelt op de systeemstandaard tot het terug is.",
    "🔈 %s refused the channel pair or the equalizer — playing on the whole device without them.":
        "🔈 %s weigerde het kanaalpaar of de equalizer — het speelt zonder allebei op het hele apparaat.",
    # ⚙ Settings → 🔊 Sound: 🎧 pre-listen.
    "🎧  Pre-listen:":
        "🎧  Voorbeluisteren:",
    "▶ in the library pane, the 🏆 pane, the Similar window and the\n"
    "event plan plays here, with a mini player of its own, and the\n"
    "music keeps running. Refused while it is the output the music\n"
    "plays on, unless it is the only output. \"Same as the music\": they\n"
    "play on the music's player.":
        "▶ in het bibliotheekpaneel, het 🏆-paneel, het venster Vergelijkbare\n"
        "nummers en het evenementplan speelt hier, met een eigen minispeler, en de\n"
        "muziek loopt door. Geweigerd zolang het de uitgang van de muziek is,\n"
        "tenzij het de enige is.\n"
        "‘Zelfde als de muziek’: ze spelen op de speler van de muziek.",
    "🎧 The pre-listen output is not connected, and the system default is the music's own output.":
        "🎧 De voorbeluister-uitgang is niet aangesloten en de systeemstandaard is de uitgang van de muziek.",
    "🎧 Pre-listen refused — its output is the one the music plays on. Choose another in ⚙ Settings.":
        "🎧 Voorbeluisteren geweigerd — de uitgang is die van de muziek. Kies een andere in ⚙ Instellingen.",
    # ⌨ Desk keys: the dialog, the volume steps and the F1 sheet.
    "🔼  Music volume up":
        "🔼  Muziek harder",
    "🔽  Music volume down":
        "🔽  Muziek zachter",
    "🎛  Cartwall volume (fader or knob)":
        "🎛  Cartwall-volume (fader of draaiknop)",
    "🔼  Cartwall volume up":
        "🔼  Cartwall harder",
    "🔽  Cartwall volume down":
        "🔽  Cartwall zachter",
    "◀  Previous cartwall page":
        "◀  Vorige cartwall-pagina",
    "▶  Next cartwall page":
        "▶  Volgende cartwall-pagina",
    "Cartwall volume — every pad, apart from the music volume.\n"
    "Also on a controller fader and the desk keys (⌨).":
        "Cartwall-volume — alle pads, los van het muziekvolume.\n"
        "Ook via een fader van de controller en de bureautoetsen (⌨).",
    "🎚  Tempo / pitch (fader or knob)":
        "🎚  Tempo / pitch (fader of draaiknop)",
    "⏫  Tempo up":
        "⏫  Tempo sneller",
    "⏬  Tempo down":
        "⏬  Tempo langzamer",
    "🎯  Tempo back to ±0 %":
        "🎯  Tempo terug naar ±0 %",
    '📌  Pin the tempo on / off':
        '📌  Tempo vastzetten aan / uit',
    'TSO  Equalize the heat tempo on / off':
        'TSO  Heattempo gelijktrekken aan / uit',
    "🎚  Music EQ: bass (knob)":
        "🎚  Muziek-EQ: lage tonen (draaiknop)",
    "🎚  Music EQ: low mid (knob)":
        "🎚  Muziek-EQ: laag-midden (draaiknop)",
    "🎚  Music EQ: presence (knob)":
        "🎚  Muziek-EQ: presentie (draaiknop)",
    "🎚  Music EQ: treble (knob)":
        "🎚  Muziek-EQ: hoge tonen (draaiknop)",
    "🎚  The music EQ is off: switch it on in the 🎚 card first.":
        "🎚  De muziek-EQ staat uit: zet hem eerst aan in de 🎚-kaart.",
    "⌨  Keys":
        "⌨  Toetsen",
    "Keys: the pads' and the desk's, in one window":
        "Toetsen: die van de pads en de bedieningstoetsen, in één venster",
    "⌨  Desk keys":
        "⌨  Bedieningstoetsen",
    "⌨  Keys…":
        "⌨  Toetsen…",
    "The player's actions on the keyboard, from anywhere in the window — the same ones the 📱 phone and a 🎛 controller run.":
        "De acties van de speler op het toetsenbord, vanaf elke plek in het venster — dezelfde die de 📱 telefoon en een 🎛 controller uitvoeren.",
    "💡 A Stream Deck or a macro keypad can send F13–F24: no keyboard has them, so they never clash. A MIDI pad goes through 🎛 Controller instead (on Windows via loopMIDI).":
        "💡 Een Stream Deck of een macro-keypad kan F13–F24 sturen: geen toetsenbord heeft ze, dus ze botsen nooit. Een MIDI-pad loopt in plaats daarvan via 🎛 Controller (op Windows via loopMIDI).",
    "↺  Restore defaults":
        "↺  Standaard herstellen",
    "⚠ moved to %s": "⚠ verplaatst naar %s",
    "⚠ The app uses this key":
        "⚠ De app gebruikt deze toets",
    "Remove this key": "Deze toets verwijderen",
    "Another key for this action": "Nog een toets voor deze actie",
    "⚠ Also on %s — that one keeps it":
        "⚠ Ook op %s — die houdt hem",
    "🏷 No class": "🏷 Geen klasse",
    "🏷  Leave titles without a class out of generated playlists":
        "🏷  Nummers zonder klasse buiten gegenereerde playlists houden",
    "Competition titles whose comment carries no class tag are listed\n"
    "under the '🏷 No class' library category either way. Ticked, they\n"
    "also stay out of the generated playlists, the warm-up and the AI search.":
        "Wedstrijdnummers zonder klassetag in het commentaar staan hoe dan ook in\n"
        "de bibliotheekcategorie '🏷 Geen klasse'. Aangevinkt blijven ze ook buiten\n"
        "de gegenereerde playlists, de warming-up en de AI-zoekopdracht.",
    "🏷 Only with a class": "🏷 Alleen met klasse",
    "Hide competition titles without a class tag — the class filter\n"
    "shows those for every class.":
        "Wedstrijdnummers zonder klasse-tag verbergen — het klassefilter\n"
        "toont die bij elke klasse.",
    "(%d/%d tracks)": "(%d/%d nummers)",
    "▶  Play": "▶  Afspelen",
    "⏱  Length": "⏱  Lengte",
    "★  Rating": "★  Waardering",
    "Class tags from the MP3 comment field":
        "Klassetags uit het commentaarveld van de MP3",
    "Newest playlist carrying this track":
        "Nieuwste afspeellijst met dit nummer",
    "Never played": "Nooit gespeeld",
    "Played, but none of those playlists is dated":
        "Gespeeld, maar geen van die afspeellijsten heeft een datum",
    "⚡ Light — librosa/ffmpeg, works in every install (lite build)":
        "⚡ Licht — librosa/ffmpeg, werkt in elke installatie (lite-build)",
    "⚡ Light — ffmpeg, works in every install (player build)":
        "⚡ Licht — ffmpeg, werkt in elke installatie (speler-build)",
    "🔬  Analyze audio (timbre) — %d files to do":
        "🔬  Audio analyseren (klank) — nog %d bestanden",
    "🔬  Re-analyze audio (timbre)  ✓ all cached":
        "🔬  Audio opnieuw analyseren (klank)  ✓ alles in de cache",
    "🎚️  librosa indexed": "🎚️  librosa geïndexeerd",
    "🎼  Chroma indexed": "🎼  Chroma geïndexeerd",
    "📊  Loudness measured": "📊  Luidheid gemeten",
    "🐂  PD highlights detected": "🐂  PD-hoogtepunten herkend",
    "🔇  Silences probed": "🔇  Stiltes gecontroleerd",
    "🧠  MERT indexed": "🧠  MERT geïndexeerd",
    "🧠  MERT 'sounds-alike' index": "🧠  MERT-index ‘klinkt hetzelfde’",
    "🎙️  Analyze vocals (Demucs)…": "🎙️  Zang analyseren (Demucs)…",
    "  – not installed": "  – niet geïnstalleerd",
    "The values a heat is run with — pressed to get back to them after a party list has pulled the panel somewhere else.":
        "De waarden waarmee een heat speelt — druk erop om ze terug te halen nadat een feestlijst het paneel ergens anders heen heeft getrokken.",
    "Applied by itself as soon as you play from the 🤸 Practice / party list, and switched back when a tournament deck takes over.":
        "Wordt vanzelf toegepast zodra je uit de 🤸 oefen- / feestlijst speelt, en teruggezet als een toernooideck het overneemt.",
    "An onboard sound card un-mutes its output stage the moment an app\n"
    "opens it, and the amplifier carries that hiss across the hall — you\n"
    "hear it start with the app and stop when it closes, whether or not\n"
    "anything is playing.\n"
    "\n"
    "Handing the device back after %.0f s of silence takes it away. The cost is the soft click the card makes re-opening it\n"
    "for the next title, so only switch this on if you hear the hiss.":
        "Een ingebouwde geluidskaart zet de demping van zijn uitgangstrap uit op het moment\n"
        "dat een app hem opent, en de versterker draagt die ruis door de hele zaal — je\n"
        "hoort hem beginnen met de app en stoppen als die sluit, of er nu iets speelt of niet.\n"
        "\n"
        "Het apparaat na %.0f s stilte teruggeven haalt hem weg. De prijs is de zachte klik die de kaart maakt als hij opnieuw opent\n"
        "voor de volgende titel, dus zet dit alleen aan als je de ruis hoort.",
    "⚠️  Not read — %s": "⚠️  Niet gelezen — %s",
    "🧹  Removed %d title already in another playlist":
        "🧹  %d titel verwijderd die al in een andere afspeellijst stond",
    "🧹  Removed %d titles already in another playlist":
        "🧹  %d titels verwijderd die al in een andere afspeellijst stonden",
    "🔁  Replaced %d duplicate": "🔁  %d dubbel nummer vervangen",
    "🔁  Replaced %d duplicates": "🔁  %d dubbele nummers vervangen",
    "⚠  %d duplicate was no longer in its playlist — left as it is":
        "⚠  %d dubbel nummer stond niet meer in zijn afspeellijst — gelaten zoals het is",
    "⚠  %d duplicates were no longer in their playlist — left as they are":
        "⚠  %d dubbele nummers stonden niet meer in hun afspeellijst — gelaten zoals ze zijn",
    "💾  Saved → %s": "💾  Opgeslagen → %s",
    "💾  Saved %d competition playlist(s)":
        "💾  %d wedstrijdafspeellijst(en) opgeslagen",
    "📅  Planned %d competition(s) into %d deck(s)":
        "📅  %d wedstrijd(en) in %d deck(s) gepland",
    "📂  Added %d track(s) from %d file(s)":
        "📂  %d nummer(s) uit %d bestand(en) toegevoegd",
    "📂  Imported %d playlists into %d free slot(s)":
        "📂  %d afspeellijsten in %d vrije plek(ken) geïmporteerd",
    "this playlist":
        "deze afspeellijst",
    "You picked %d playlist files.\n\nYes: %s goes into %s and the others into the playlists after it, one each. A playlist that holds tracks asks before it is replaced; kept, it passes its file on to the next one.\n\nNo: only %s is imported, into %s.":
        "Je hebt %d afspeellijstbestanden gekozen.\n\nJa: %s gaat naar %s en de andere naar de afspeellijsten erna, één per lijst. Een afspeellijst met nummers vraagt eerst of hij vervangen mag worden; houd je hem, dan geeft hij zijn bestand door aan de volgende.\n\nNee: alleen %s wordt geïmporteerd, in %s.",
    "No playlist left for %d file(s), not imported:\n\n%s":
        "Geen afspeellijst meer over voor %d bestand(en), niet geïmporteerd:\n\n%s",
    "📂  Imported %d playlist file(s)":
        "📂  %d afspeellijstbestand(en) geïmporteerd",
    "%d extra final-round track(s) kept as backups (stacked under their dance)":
        "%d extra finalenummer(s) als reserve bewaard (onder hun dans gestapeld)",
    "%s line(s) name a file the list already had (imported again, not skipped)":
        "%s regel(s) noemen een bestand dat de lijst al had (opnieuw geïmporteerd, niet overgeslagen)",
    "%s file(s) not found on disk":
        "%s bestand(en) niet op de schijf gevonden",
    "%s track(s) with no recognizable dance (skipped)":
        "%s nummer(s) zonder herkenbare dans (overgeslagen)",
    "%s track(s) left out — no round/dance column to put them in":
        "%s nummer(s) weggelaten — geen ronde-/danskolom om ze in te zetten",
    "%s of %s songs": "%s van %s nummers",
    "%s songs": "%s nummers",
    "📂 Imported %s · %d round(s) · %d dance(s) (markers)":
        "📂 %s geïmporteerd · %d ronde(s) · %d dans(en) (markeringen)",
    "📂 Imported %s · %d round(s) · %d dance(s) (auto-detected)":
        "📂 %s geïmporteerd · %d ronde(s) · %d dans(en) (automatisch herkend)",
    "📂 Imported %s · %d round(s)": "📂 %s geïmporteerd · %d ronde(s)",
    "⚠ %d row(s) marked red — play-length / takt issues (hover a red title for details)":
        "⚠ %d rij(en) rood gemarkeerd — problemen met speelduur / maat (houd de muis op een rode titel voor details)",
    "🏷  %s is not on disk any more": "🏷  %s staat niet meer op de schijf",
    "🏷  Couldn't re-read %s: %s": "🏷  %s kon niet opnieuw gelezen worden: %s",
    "★  Couldn't store the rating: %s":
        "★  De waardering kon niet opgeslagen worden: %s",
    "🏷  Couldn't store the tags: %s":
        "🏷  De tags konden niet opgeslagen worden: %s",
    "🏷  Custom was not mapped — the tags are still being read. Try again in a moment.":
        "🏷  Custom is niet gekoppeld — de tags worden nog gelezen. Probeer het zo opnieuw.",
    "🏷  Edit tags…": "🏷  Tags bewerken…",
    "🏷  Edit tags of %d tracks…": "🏷  Tags van %d nummers bewerken…",
    "%d tracks — a field they differ in is kept per track until you change it.":
        "%d nummers — een veld waarin ze verschillen, blijft per nummer behouden tot je het wijzigt.",
    "keep (differs per track)": "behouden (verschilt per nummer)",
    "no stars": "geen sterren",
    "Stars:": "Sterren:",
    "Classes:": "Klassen:",
    "None ticked = suits every class.":
        "Niets aangevinkt = past bij elke klasse.",
    "Instrumental (no vocals)": "Instrumentaal (zonder zang)",
    "differs per track — typing here replaces them all":
        "verschilt per nummer — hier typen vervangt ze allemaal",
    "e.g. classic, vocal_f": "bijv. classic, vocal_f",
    "Markers:": "Markeringen:",
    "Add this marker, or take it out again":
        "Deze markering toevoegen, of weer weghalen",
    "↺  Back to the file's tags": "↺  Terug naar de tags van het bestand",
    "Forget every change made here in the app — stars, classes,\n"
    "instrumental, markers and Custom read from the MP3 again.":
        "Elke wijziging die hier in de app is gemaakt vergeten — sterren, klassen,\n"
        "instrumentaal, markeringen en Custom worden opnieuw uit de MP3 gelezen.",
    "Filled from the MP3 tag %s. What is typed here wins over it.":
        "Gevuld uit de MP3-tag %s. Wat hier getypt wordt, gaat voor.",
    "Kept in the app only. Right-click a column header to fill it from an MP3 tag.":
        "Alleen in de app bewaard. Rechtsklik op een kolomkop om hem uit een MP3-tag te vullen.",
    "Changed in the Custom field on the first tab":
        "Wordt gewijzigd in het veld Custom op de eerste tab",
    "Map Custom to an MP3 tag…": "Custom aan een MP3-tag koppelen…",
    "🏷  Custom field": "🏷  Veld Custom",
    "🏷  Fill Custom from this tag": "🏷  Custom uit deze tag vullen",
    "In none of the %d sampled MP3s": "In geen van de %d bekeken MP3’s",
    "The old tag's comment is read only: a value typed in the app stays in the app.":
        "De opmerking van de oude tag is alleen-lezen: een waarde die in de app is getypt, blijft in de app.",
    "In %d of %d sampled MP3s, e.g. “%s”":
        "In %d van %d bekeken MP3’s, bijv. ‘%s’",
    "The Custom column shows this tag of each MP3. A value typed in the 🏷 editor wins over it, and on Save it can be written into it.":
        "De kolom Custom toont deze tag van elke MP3. Een waarde getypt in de 🏷-editor gaat voor en kan bij Opslaan erin geschreven worden.",
    "In the app only": "Alleen in de app",
    "Description:": "Beschrijving:",
    "e.g. ultramixer_last_played": "bijv. ultramixer_last_played",
    "Custom — a free field per track, typed in the 🏷 editor.\n"
    "Right-click the header to fill it from an MP3 tag.":
        "Custom — een vrij veld per nummer, getypt in de 🏷-editor.\n"
        "Rechtsklik op de kop om het uit een MP3-tag te vullen.",
    "Custom goes into the tag it is mapped to.":
        "Custom gaat naar de tag waaraan het gekoppeld is.",
    "Extended tags": "Uitgebreide tags",
    "Every frame of the MP3, written straight into the file on Save. The fields of the form on the first tab are changed there.":
        "Elk frame van de MP3, bij Opslaan direct in het bestand geschreven. De velden van het formulier op de eerste tab worden daar gewijzigd.",
    "Changed in the form on the first tab":
        "Wordt gewijzigd in het formulier op de eerste tab",
    "In the MP3 file": "In het MP3-bestand",
    "In the app": "In de app",
    "In the app's database": "In de database van de app",
    "Kept in the app only — the file itself is not changed.":
        "Alleen in de app bewaard — het bestand zelf verandert niet.",
    "Only for MP3 files on disk": "Alleen voor MP3-bestanden op de schijf",
    "Covers differ": "Hoezen verschillen",
    "Cover can't be shown": "Hoes kan niet getoond worden",
    "No cover": "Geen hoes",
    "< keep >": "< behouden >",
    "< blank >": "< leeg >",
    "Title:": "Titel:",
    "Artist:": "Artiest:",
    "Year:": "Jaar:",
    "Track:": "Nummer:",
    "Comment:": "Commentaar:",
    "Album artist:": "Albumartiest:",
    "Composer:": "Componist:",
    "Disc number:": "Schijfnummer:",
    "Description": "Beschrijving",
    "Value": "Waarde",
    "➕  Add field": "➕  Veld toevoegen",
    "Only for an MP3 file on disk": "Alleen voor een MP3-bestand op de schijf",
    "🏷  Reading the tags of %d titles…": "🏷  De tags van %d titels worden gelezen…",
    "🏷  Writing the tags…": "🏷  De tags worden geschreven…",
    "🏷  Stopped after %d of %d titles. The others are unchanged.":
        "🏷  Gestopt na %d van %d titels. De andere zijn ongewijzigd.",
    "Couldn't read the MP3 tags: %s":
        "De MP3-tags konden niet gelezen worden: %s",
    "Can only be removed, not edited here":
        "Kan hier alleen verwijderd worden, niet bewerkt",
    "🏷  %s is in the player — stop it to write its MP3 tags":
        "🏷  %s staat in de speler — stop het om de MP3-tags te schrijven",
    "🏷  Couldn't write the MP3 tags: %s":
        "🏷  De MP3-tags konden niet geschreven worden: %s",
    "🏷  Tags of %d tracks":
        "🏷  Tags van %d nummers",
    "Also write these into the MP3 file":
        "Deze ook in het MP3-bestand schrijven",
    "Stars go into the Windows rating; classes, instrumental and markers into the comment, where other programs see them too. Unticked, they stay in the app only.":
        "Sterren gaan naar de Windows-waardering; klassen, instrumentaal en markeringen naar het commentaar, waar andere programma’s ze ook zien. Niet aangevinkt blijven ze alleen in de app.",
    "stars": "sterren",
    "custom": "Custom",
    "Custom text": "Eigen tekst",
    "Comment": "Commentaar",
    "Plays": "Gespeeld",
    "Reset the play counters": "Speeltellers op nul zetten",
    "How often the title has played in the last 24 hours, in any list\n"
    "Right-click the header to reset the counters":
        "Hoe vaak het nummer de laatste 24 uur is gespeeld, uit welke lijst ook\n"
        "Rechtsklik op de kolomkop zet de tellers op nul",
    "Custom link": "Eigen link",
    "Rating": "Waardering",
    "Picture": "Afbeelding",
    "Private data": "Privégegevens",
    "Embedded object": "Ingesloten object",
    "CD identifier": "Cd-kenmerk",
    "Unique file id": "Unieke bestands-id",
    "Lyrics": "Songtekst",
    "Play count": "Aantal keer afgespeeld",
    "Volume adjustment": "Volumeaanpassing",
    "Grouping": "Groepering",
    "Subtitle": "Ondertitel",
    "Album artist": "Albumartiest",
    "Conductor": "Dirigent",
    "Remixed by": "Geremixt door",
    "Key": "Toonsoort",
    "Composer": "Componist",
    "Lyricist": "Tekstschrijver",
    "Track number": "Tracknummer",
    "Disc number": "Schijfnummer",
    "Year": "Jaar",
    "Recording date": "Opnamedatum",
    "Publisher": "Uitgever",
    "Language": "Taal",
    "Length (ms)": "Lengte (ms)",
    "Encoded by": "Gecodeerd door",
    "Encoder settings": "Encoderinstellingen",
    "Media type": "Mediatype",
    "Grouping (iTunes)": "Groepering (iTunes)",
    "Comment of the old tag": "Opmerking van de oude tag",
    "🏷  %s: tags unchanged": "🏷  %s: tags ongewijzigd",
    "⚠  Track no longer in any open deck":
        "⚠  Het nummer staat in geen enkel open deck meer",
    "🗑  Removed “%s” from 1 slot — Ctrl+Z undoes":
        "🗑  ‘%s’ uit 1 plek verwijderd — Ctrl+Z maakt het ongedaan",
    "🗑  Removed “%s” from %d slots — Ctrl+Z undoes":
        "🗑  ‘%s’ uit %d plekken verwijderd — Ctrl+Z maakt het ongedaan",
    "↺  Replaced “%s” with “%s” in 1 slot — Ctrl+Z undoes":
        "↺  ‘%s’ vervangen door ‘%s’ op 1 plek — Ctrl+Z maakt het ongedaan",
    "↺  Replaced “%s” with “%s” in %d slots — Ctrl+Z undoes":
        "↺  ‘%s’ vervangen door ‘%s’ op %d plekken — Ctrl+Z maakt het ongedaan",
    "🧭  Fixed %d track path": "🧭  %d nummerpad gecorrigeerd",
    "🧭  Fixed %d track paths": "🧭  %d nummerpaden gecorrigeerd",
    "🧭  Moved %d track onto the Reference path":
        "🧭  %d nummer naar het referentiepad verplaatst",
    "🧭  Moved %d tracks onto the Reference path":
        "🧭  %d nummers naar het referentiepad verplaatst",
    "No tracks in the visible playlists or the wishlists.":
        "Geen nummers in de zichtbare afspeellijsten of de wensenlijsten.",
    "Checked %d tracks — %d already valid.":
        "%d nummers gecontroleerd — %d al geldig.",
    "🧭  Relocated %d broken reference to their real files (Ctrl+Z undoes).":
        "🧭  %d kapotte verwijzing naar het echte bestand omgezet (Ctrl+Z maakt het ongedaan).",
    "🧭  Relocated %d broken references to their real files (Ctrl+Z undoes).":
        "🧭  %d kapotte verwijzingen naar de echte bestanden omgezet (Ctrl+Z maakt het ongedaan).",
    "⚠  %d still unresolved — no matching file in the library:":
        "⚠  %d nog onopgelost — geen passend bestand in de bibliotheek:",
    "⚠  %d valid track is not on the Reference path %s":
        "⚠  %d geldig nummer staat niet in het referentiepad %s",
    "⚠  %d valid tracks are not on the Reference path %s":
        "⚠  %d geldige nummers staan niet in het referentiepad %s",
    "↪ %d has a copy there — 🧭 Fix swaps them in the playlists.":
        "↪ %d heeft daar een kopie — 🧭 Herstellen wisselt ze in de afspeellijsten.",
    "↪ %d have a copy there — 🧭 Fix swaps them in the playlists.":
        "↪ %d hebben daar een kopie — 🧭 Herstellen wisselt ze in de afspeellijsten.",
    "⚠ %d has no copy there:":
        "⚠ %d heeft daar geen kopie:",
    "⚠ %d have no copy there:":
        "⚠ %d hebben daar geen kopie:",
    "✅  All track paths are valid.":
        "✅  Alle nummerpaden zijn geldig.",
    "🎛  Re-pointed %d cartwall pad at its real sample.":
        "🎛  %d Cartwall-Pad wijst weer naar zijn echte sample.",
    "🎛  Re-pointed %d cartwall pads at their real samples.":
        "🎛  %d Cartwall-Pads wijzen weer naar hun echte samples.",
    "🧭  Fixed 1 path in 1 file": "🧭  1 pad in 1 bestand gecorrigeerd",
    "🧭  Fixed %d paths in 1 file": "🧭  %d paden in 1 bestand gecorrigeerd",
    "🧭  Fixed %d paths in %d files":
        "🧭  %d paden in %d bestanden gecorrigeerd",
    "🧹  Removed %d track(s) already in a playlist":
        "🧹  %d nummer(s) verwijderd die al in een afspeellijst stonden",
    "↺  This is the last %s in the list, nothing to swap with":
        "↺  Dit is de laatste %s in de lijst, niets om mee te wisselen",
    "🔍  No title matching “%s”": "🔍  Geen titel past bij ‘%s’",
    "🔁  Marked %d track for replace":
        "🔁  %d nummer gemarkeerd om te vervangen",
    "🔁  Marked %d tracks for replace":
        "🔁  %d nummers gemarkeerd om te vervangen",
    "🔁  Unmarked %d track": "🔁  Markering van %d nummer verwijderd",
    "🔁  Unmarked %d tracks": "🔁  Markering van %d nummers verwijderd",
    "📌  Pin — keep this title when the round is re-rolled":
        "📌  Vastzetten — deze titel houden als de ronde opnieuw geloot wordt",
    "📌  Unpin": "📌  Losmaken",
    "📌  Pinned — unpin the title to re-roll it":
        "📌  Vastgezet — maak de titel los om hem opnieuw te loten",
    "📌  Pinned %d title — the round's ↻ keeps it":
        "📌  %d titel vastgezet — de ↻ van de ronde houdt hem",
    "📌  Pinned %d titles — the round's ↻ keeps them":
        "📌  %d titels vastgezet — de ↻ van de ronde houdt ze",
    "📌  Unpinned %d title": "📌  %d titel losgemaakt",
    "📌  Unpinned %d titles": "📌  %d titels losgemaakt",
    "🚦  Check ▾": "🚦  Controle ▾",
    "🚦 Ready? — the pre-flight before the event, one traffic light per\n"
    "check: missing files, loudness, silence probe, Paso Doble highlights,\n"
    "duplicates and the music check, each with its fix.\n"
    "The menu also opens 🔁 Check duplicates, 🎵 Check music and\n"
    "🧭 Fix paths on their own.":
        "🚦 Klaar? — de controle vóór het evenement, één verkeerslicht per\n"
        "controle: ontbrekende bestanden, luidheid, stiltecontrole, Paso Doble-\n"
        "hoogtepunten, dubbele en de muziekcontrole, elk met de oplossing.\n"
        "Het menu opent ook 🔁 Dubbelen controleren, 🎵 Muziek controleren en\n"
        "🧭 Paden herstellen afzonderlijk.",
    "🚦  Ready?": "🚦  Klaar?",
    "Pre-flight before the event, one traffic light per check — over every\n"
    "deck that holds titles and the Practice list, each with its fix.\n"
    "A heading in the report opens its full tool.":
        "Controle vóór het evenement, één verkeerslicht per controle — over elk\n"
        "deck met titels en de oefenlijst, elk met de oplossing.\n"
        "Een kop in het rapport opent het volledige hulpmiddel.",
    "No tempo, length or round-structure problem in the decks.":
        "Geen probleem met tempo, lengte of rondeopbouw in de decks.",
    "%d titles with a tempo or length problem: %s":
        "%d titels met een tempo- of lengteprobleem: %s",
    "%d playlists with uneven rounds or heats: %s":
        "%d afspeellijsten met ongelijke rondes of heats: %s",
    "🎵  Show the report…": "🎵  Rapport tonen…",
    "Click the heading to open the full tool.":
        "Klik op de kop om het volledige hulpmiddel te openen.",
    "🚦  Ready for the event?": "🚦  Klaar voor het evenement?",
    "🟢  Ready — every check is green.": "🟢  Klaar — elke controle is groen.",
    "🟡  Playable, with loose ends.": "🟡  Speelbaar, met losse eindjes.",
    "🔴  Not ready — some titles will not play.":
        "🔴  Niet klaar — sommige titels zullen niet spelen.",
    "🧭  Fix paths…": "🧭  Paden repareren…",
    "📊  Measure loudness…": "📊  Luidheid meten…",
    "🐂  Find highlights…": "🐂  Hoogtepunten zoeken…",
    "🔁  Resolve duplicates…": "🔁  Dubbele oplossen…",
    "📁  Music files": "📁  Muziekbestanden",
    "Every title is where the list says.":
        "Elke titel staat waar de lijst zegt.",
    "%d titles are not on the Reference path.":
        "%d titels staan niet op het referentiepad.",
    "%d have a copy there — 🧭 Fix paths swaps them in.":
        "%d hebben daar een kopie — 🧭 Paden herstellen wisselt ze in.",
    "%d have no copy there: %s": "%d hebben daar geen kopie: %s",
    "Drive %s is not connected — %d titles live there.":
        "Schijf %s is niet aangesloten — daar staan %d titels.",
    "%d titles not found: %s": "%d titels niet gevonden: %s",
    "🎶  Playlists": "🎶  Afspeellijsten",
    "Nothing to play yet — load or build a playlist first.":
        "Nog niets te spelen — laad of maak eerst een afspeellijst.",
    "📊  Loudness": "📊  Luidheid",
    "Every title is measured — 🔊 Equalize volume can stay on.":
        "Elke titel is gemeten — 🔊 Volume gelijktrekken kan aan blijven.",
    "%d of %d titles have no loudness measurement — 🔊 Equalize volume stays off.":
        "%d van %d titels hebben geen luidheidsmeting — 🔊 Volume gelijktrekken blijft uit.",
    "🔇  Silence probe": "🔇  Stiltecontrole",
    "Every title is probed — playback skips its silent edges.":
        "Elke titel is gecontroleerd — het afspelen slaat de stille randen over.",
    "%d of %d titles are not probed — each is decoded when it starts.":
        "%d van %d titels zijn niet gecontroleerd — elk wordt bij de start gedecodeerd.",
    "🐂  Paso Doble highlights": "🐂  Paso Doble-hoogtepunten",
    "Every Paso Doble knows its highlights.":
        "Elke Paso Doble kent zijn hoogtepunten.",
    "No Paso Doble in tonight's lists.":
        "Geen Paso Doble in de lijsten van vanavond.",
    "%d of %d Paso Dobles have no highlights — 🐂 cannot stop at one.":
        "%d van %d Paso Dobles hebben geen hoogtepunten — 🐂 kan bij geen enkele stoppen.",
    "🔁  Duplicates": "🔁  Dubbele",
    "%d duplicates across the decks and the Practice list.":
        "%d dubbele over de decks en de oefenlijst.",
    "No title is planned twice.": "Geen titel is twee keer ingepland.",
    "🧹  Removed %d duplicate title": "🧹  %d dubbele titel verwijderd",
    "🧹  Removed %d duplicate titles": "🧹  %d dubbele titels verwijderd",
    "⭐  Moved %d track(s) to the wishlist":
        "⭐  %d nummer(s) naar de wensenlijst verplaatst",
    "⭐  Added %d track(s) to the wishlist":
        "⭐  %d nummer(s) aan de wensenlijst toegevoegd",
    "  ·  ⚠ %d already in a playlist (duplicate)":
        "  ·  ⚠ %d al in een afspeellijst (duplicaat)",
    "➕  Added %d track(s)": "➕  %d nummer(s) toegevoegd",
    "➕  Added %d track(s) — rounds re-cut":
        "➕  %d nummer(s) toegevoegd — rondes opnieuw verdeeld",
    "🎯  Placed %d track(s)": "🎯  %d nummer(s) geplaatst",
    "  (%d skipped — no free slot)": "  (%d overgeslagen — geen vrije plek)",
    "… plus %d more": "… en nog %d",
    "🔁  Replaced “%s” with “%s”": "🔁  ‘%s’ vervangen door ‘%s’",
    "⚠  “%s” is already in this playlist — not replaced":
        "⚠  ‘%s’ staat al in deze afspeellijst — niet vervangen",
    "🔁  Replaced %d track(s)": "🔁  %d nummer(s) vervangen",
    "🔁  Replaced %d, ➕ added %d track(s)":
        "🔁  %d vervangen, ➕ %d nummer(s) toegevoegd",
    "  (%s — skipped)": "  (%s — overgeslagen)",
    "Duplicates in this list":
        "Dubbelen in deze lijst",
    "Duplicate songs in this list, in running order.<br><span style='color:#666'>🟰 <b>Exact</b> = identical audio. ≈ <b>Similar</b> = same title, a different recording. Keep the ones you want; switch the others to <b>Replace</b> and pick a track for each, or to <b>Remove</b>.</span>":
        "Dubbele nummers in deze lijst, in speelvolgorde.<br><span style='color:#666'>🟰 <b>Exact</b> = identieke audio. ≈ <b>Vergelijkbaar</b> = dezelfde titel, een andere opname. Houd de gewenste; zet de andere op <b>Vervangen</b> en kies voor elk een nummer, of op <b>Verwijderen</b>.</span>",
    "Duplicate songs across your open playlist(s), in playlist order.":
        "Dubbele nummers in je open playlists, in volgorde van de playlist.",
    "🎼  Comparing recordings…":
        "🎼  Opnames vergelijken…",
    "These dropped titles are in the list already. What should happen to each?": "Deze neergezette titels staan al in de lijst. Wat moet er met elk gebeuren?",
    "🟰  Same audio": "🟰  Dezelfde audio",
    "≈  Same title or recording": "≈  Dezelfde titel of opname",
    "In the list: %s": "In de lijst: %s",
    "Dropped: %s": "Neergezet: %s",
    "Skip": "Overslaan",
    "Tab moves through the titles · S = skip · R = replace · E / B = keep both": "Tab loopt door de titels · S = overslaan · R = vervangen · E / B = beide behouden",
    "K = keep · R = replace · D / X = remove": "K = houden · R = vervangen · D / X = verwijderen",
    "%d already planned": "%d al ingepland",
    "%d with no dance": "%d zonder dans",
    "⚠  Couldn't tell what dance “%s” is — nothing added":
        "⚠  Kon niet zien welke dans ‘%s’ is — niets toegevoegd",
    "⚠  “%s” is already in this playlist — nothing added":
        "⚠  ‘%s’ staat al in deze afspeellijst — niets toegevoegd",
    "Nothing added — %s": "Niets toegevoegd — %s",
    "TSO tempo equalize → on": "TSO-tempo gelijktrekken → aan",
    "TSO tempo equalize → off": "TSO-tempo gelijktrekken → uit",
    "🎉  Party set — %s": "🎉  Feestinstelling — %s",
    "🏆  Tournament set — %s": "🏆  Toernooi-instelling — %s",
    "🎚  Own settings — %s": "🎚  Eigen instellingen — %s",
    "🎉  Party set applied": "🎉  Feestinstelling toegepast",
    "🏆  Tournament set applied": "🏆  Toernooi-instelling toegepast",
    "nothing to change": "niets te wijzigen",
    ", running at %s": ", klok staat op %s",
    "🕒  Timetable saved — %d entries": "🕒  Tijdschema opgeslagen — %d regels",
    ", fading every %ss": ", overgang elke %s s",
    "play length → %s": "speelduur → %s",
    "fade-out → %s s": "uitfaden → %s s",
    "auto-advance → on": "automatisch naar het volgende nummer → aan",
    "auto-advance → off": "automatisch naar het volgende nummer → uit",
    "pause between songs → on": "pauze tussen nummers → aan",
    "pause between songs → off (no break music)":
        "pauze tussen nummers → uit (geen pauzemuziek)",
    "announce next dance → on": "volgende dans aankondigen → aan",
    "announce next dance → off": "volgende dans aankondigen → uit",
    "🐂 Paso Doble highlight stop → on":
        "🐂 Paso Doble: stoppen bij het hoogtepunt → aan",
    "🐂 Paso Doble highlight stop → off":
        "🐂 Paso Doble: stoppen bij het hoogtepunt → uit",
    "🐂 Paso Doble start after → %s s":
        "🐂 Paso Doble: start na → %s s",
    "🐂 Paso Doble stop after highlight → %d":
        "🐂 Paso Doble stop na hoogtepunt → %d",
    "📌 Session saved — decks, wishlists, 🎛 cartwall and layout.":
        "📌 Sessie opgeslagen — decks, wensenlijsten, 🎛 Cartwall en indeling.",
    "Error generating playlist: %s":
        "Fout bij het maken van de afspeellijst: %s",
    "  (iteration %d)": "  (iteratie %d)",
    " — from %s": " — uit %s",
    "Generated %d songs — %s, %s, %s": "%d nummers gemaakt — %s, %s, %s",
    "Skipped competition(s):": "Overgeslagen wedstrijd(en):",
    "📅 Day plan: %d generated, %d skipped":
        "📅 Dagplanning: %d gemaakt, %d overgeslagen",
    "📅 Day plan: %d competition(s) generated":
        "📅 Dagplanning: %d wedstrijd(en) gemaakt",
    "Seeding '%s' from past playlists…":
        "‘%s’ vullen uit eerdere afspeellijsten…",
    "Error reading past playlists: %s":
        "Fout bij het lezen van eerdere afspeellijsten: %s",
    "Generated %d songs — %s": "%d nummers gemaakt — %s",
    "Timbre similarity on for ↺ regenerations":
        "Timbre-overeenkomst aan voor opnieuw loten ↺",
    "Timbre similarity off for ↺ regenerations":
        "Timbre-overeenkomst uit voor opnieuw loten ↺",
    "Building '%s' playlist…": "Afspeellijst ‘%s’ maken…",
    "No tracks matched theme '%s'.": "Geen nummers passen bij thema ‘%s’.",
    "Decade themes require year tags in your MP3s; you can also map\n"
    "songs to themes in themes.json (track_themes).":
        "Decennium-thema’s hebben jaartags in je MP3’s nodig; je kunt nummers ook\n"
        "in themes.json (track_themes) aan thema’s koppelen.",
    "No tracks matched '%s'.": "Geen nummers passen bij ‘%s’.",
    "Theme '%s' — %d tracks": "Thema ‘%s’ — %d nummers",
    "🤸 Building %s…": "🤸 %s maken…",
    "Building %s…": "%s maken…",
    "%s — %d tracks": "%s — %d nummers",
    "🔀 %s shuffled — %d tracks": "🔀 %s geschud — %d nummers",
    "🤸 Practice: nothing loadable from %s":
        "🤸 Oefenen: niets te laden uit %s",
    "🎧 Nothing loadable from %s": "🎧 Niets te laden uit %s",
    "🤖 %d/%d slots filled by %s": "🤖 %d/%d plekken gevuld door %s",
    "🤖 %d tracks by %s": "🤖 %d nummers van %s",
    "%s not installed": "%s is niet geïnstalleerd",
    "Build %s index": "%s-index opbouwen",
    "Build the %s index over %s tracks from %s?":
        "De %s-index opbouwen over %s nummers uit %s?",
    "Analyses the melody/harmony of each track once (slow the first time, then cached).":
        "Analyseert de melodie/harmonie van elk nummer één keer (de eerste keer traag, daarna bewaard).",
    "Loads a neural model and embeds each track once (slow the first time, then cached).":
        "Laadt een neuraal model en verwerkt elk nummer één keer (de eerste keer traag, daarna bewaard).",
    "Reuses anything already computed.":
        "Wat al berekend is, wordt hergebruikt.",
    "Building %s index…": "%s-index wordt opgebouwd…",
    "%s indexing failed": "%s-indexering mislukt",
    "All %d file(s) failed to embed.\n"
    "\n"
    "First error:\n"
    "%s\n"
    "\n"
    "See the console log for the full traceback.":
        "Geen van de %d bestand(en) kon worden verwerkt.\n"
        "\n"
        "Eerste fout:\n"
        "%s\n"
        "\n"
        "Het consolelog toont de volledige traceback.",
    "unknown": "onbekend",
    "%s indexing failed.": "%s-indexering mislukt.",
    "%s index built — %d embedded, %d failed.":
        "%s-index opgebouwd — %d verwerkt, %d mislukt.",
    "%s index built — %d embedded.": "%s-index opgebouwd — %d verwerkt.",
    "%s index ready": "%s-index klaar",
    "Embedded %d track(s) (%d failed — see log).":
        "%d nummer(s) verwerkt (%d mislukt — zie log).",
    "Embedded %d track(s).": "%d nummer(s) verwerkt.",
    "The %s method is now ready in the Similar-Tracks window.":
        "De methode %s is nu beschikbaar in het venster Vergelijkbare nummers.",
    "%s indexing cancelled — %d embedded so far (cached).":
        "%s-indexering afgebroken — tot nu toe %d verwerkt (bewaard).",
    "Library error: %s": "Bibliotheekfout: %s",
    "Analyzing %s …": "%s analyseren …",
    "⏳ Still busy with the last job — try again when it is done.":
        "⏳ De vorige taak loopt nog — probeer het opnieuw als die klaar is.",
    "Only %s of %s tracks are analyzed so far (analysis is still running). Let analysis finish and try again.":
        "Pas %s van %s nummers zijn geanalyseerd (de analyse loopt nog). Laat de analyse afmaken en probeer het opnieuw.",
    "Only %s of %s tracks are analyzed so far. Let analysis finish and try again.":
        "Pas %s van %s nummers zijn geanalyseerd. Laat de analyse afmaken en probeer het opnieuw.",
    "Global search is on but the repository isn't analyzed yet — open ⚙ Settings → “Build / refresh global audio index”.":
        "Globaal zoeken staat aan, maar de verzameling is nog niet geanalyseerd — open ⚙ Instellingen → ‘Globale audio-index opbouwen / verversen’.",
    "No tracks are analyzed yet — run 'Analyze Audio' first.":
        "Nog geen nummers geanalyseerd — voer eerst ‘Audio analyseren’ uit.",
    "All tracks are analyzed — this file just has no close match.":
        "Alle nummers zijn geanalyseerd — dit bestand heeft gewoon geen nauwe overeenkomst.",
    "No similar tracks found in %s.":
        "Geen vergelijkbare nummers gevonden in %s.",
    "Found %d similar to %s (%s)": "%d vergelijkbaar met %s gevonden (%s)",
    "Global library ready from cache — %s files.":
        "Globale bibliotheek klaar uit de cache — %s bestanden.",
    "Global index: %s files, %s analyzed.":
        "Globale index: %s bestanden, %s geanalyseerd.",
    "Scanning repository… %s/%s  (%s left)":
        "Verzameling scannen… %s/%s  (nog %s)",
    "Remove cached data of deleted music files and compact %s (%s MB)?":
        "Bewaarde gegevens van verwijderde muziekbestanden weghalen en %s (%s MB) comprimeren?",
    "Feature vectors, embeddings and loudness of files that no longer exist on disk are removed for good (they would simply be re-analyzed if the files ever come back). Compacting can take a few minutes.":
        "Kenmerkvectoren, embeddings en luidheid van bestanden die niet meer op de schijf staan, worden definitief verwijderd (komen de bestanden ooit terug, dan worden ze gewoon opnieuw geanalyseerd). Comprimeren kan enkele minuten duren.",
    "deleted tracks": "verwijderde nummers",
    "tag records": "tagregels",
    "feature vectors": "kenmerkvectoren",
    "AI embeddings": "AI-embeddings",
    "loudness values": "luidheidswaarden",
    "silence maps": "stiltekaarten",
    "vocal shares": "zangaandelen",
    "noise floors": "ruisvloeren",
    "playlist index entries": "regels in de afspeellijstindex",
    "stale index markers": "verouderde indexmarkeringen",
    "🧹 Database compacted: %s MB → %s MB (%s MB freed).":
        "🧹 Database gecomprimeerd: %s MB → %s MB (%s MB vrijgekomen).",
    "Removed rows: %s.": "Verwijderde rijen: %s.",
    "none — everything is still in use": "geen — alles wordt nog gebruikt",
    "Cleanup did not run:": "Het opruimen is niet uitgevoerd:",
    "🗑  Reset database…":
        "🗑  Database resetten…",
    "Empty chosen parts of the database: the tags read from the files,\nthe audio analysis, your own data. A dialog asks which; your own\ndata is backed up first, and the app restarts afterwards.":
        "Gekozen delen van de database legen: de tags uit de bestanden, de\naudio-analyse, je eigen gegevens. Een dialoog vraagt welke; je eigen\ngegevens worden eerst geback-upt, daarna start de app opnieuw.",
    "🗑  Reset database":
        "🗑  Database resetten",
    "🗑 Reset database":
        "🗑 Database resetten",
    "🏷  Tags read from the music files":
        "🏷  Tags uit de muziekbestanden",
    "🎚  Audio analysis":
        "🎚  Audio-analyse",
    "✋  My own data":
        "✋  Mijn eigen gegevens",
    "Dance, BPM, class and title of every file, the file list and the learned playlist index. The next library scan reads them again (minutes).":
        "Dans, BPM, klasse en titel van elk bestand, de bestandslijst en de geleerde playlist-index. De volgende bibliotheekscan leest ze opnieuw (minuten).",
    "Features, AI embeddings, loudness, silences, waveforms, vocal shares and detected PD highlights. ⚗ Analysis builds them again (hours).":
        "Features, AI-embeddings, luidheid, stiltes, golfvormen, vocale aandelen en gevonden PD-highlights. ⚗ Analyse bouwt ze opnieuw op (uren).",
    "Your tag edits, hand-set PD marks and the 📜 play log. Nothing rebuilds them; only ♻ Restore user data backup brings them back.":
        "Je tagwijzigingen, met de hand gezette PD-markeringen en het 📜 afspeellogboek. Niets bouwt ze opnieuw op; alleen ♻ Back-up van eigen gegevens herstellen haalt ze terug.",
    "Empty the chosen parts of the database. Your own data is backed up first either way, and the app restarts afterwards.":
        "De gekozen delen van de database legen. Je eigen gegevens worden hoe dan ook eerst geback-upt, en de app start daarna opnieuw.",
    "Reset and restart":
        "Resetten en herstarten",
    "Resetting database…":
        "Database wordt gereset…",
    "The app still shows the old data until it restarts. Restart now?":
        "De app toont de oude gegevens tot hij opnieuw start. Nu herstarten?",
    "Reset did not run:":
        "Het resetten is niet uitgevoerd:",
    "<b>Excluded folders</b> — titles in these folders and below stay out of the library, one folder per line:":
        "<b>Uitgesloten mappen</b> — titels in deze mappen en eronder blijven buiten de bibliotheek, één map per regel:",
    "Left out of ⭐ Favorites and 🌐 Whole library alike: not shown, not\nsearched, never suggested. Nothing on disk changes, and the tags\nread so far stay cached, so a folder taken off the list is back\nafter a restart.":
        "Weg uit ⭐ Favorieten en 🌐 Hele bibliotheek: niet getoond, niet\ndoorzocht, nooit voorgesteld. Op de schijf verandert niets en de gelezen\ntags blijven bewaard, dus een map die van de lijst gaat is na een\nherstart terug.",
    "Hide a folder from the library":
        "Een map in de bibliotheek verbergen",
    "🙈 Excluded folders":
        "🙈 Uitgesloten mappen",
    "The library is loaded when the app starts, so the excluded folders change with the next start.\n\nRestart now?":
        "De bibliotheek wordt geladen als de app start, dus de uitgesloten mappen veranderen bij de volgende start.\n\nNu herstarten?",
    "📤  Export manual PD marks…": "📤  Handmatige PD-markeringen exporteren…",
    "📥  Import manual PD marks…": "📥  Handmatige PD-markeringen importeren…",
    "Export manual PD marks": "Handmatige PD-markeringen exporteren",
    "Import manual PD marks": "Handmatige PD-markeringen importeren",
    "Save the Paso Doble highlights you set by hand (🎯) to a file,\n"
    "to take them to another PC. Detected highlights are not included —\n"
    "🐂 finds those again by itself.":
        "De met de hand gezette Paso Doble-hoogtepunten (🎯) in een bestand opslaan,\n"
        "om ze naar een andere pc mee te nemen. Herkende hoogtepunten zitten er niet bij —\n"
        "die vindt 🐂 zelf opnieuw.",
    "Load hand-set Paso Doble highlights exported on another PC.\n"
    "They are matched by the music itself, not by the file path, and\n"
    "replace what this PC has for those tracks.":
        "Met de hand gezette Paso Doble-hoogtepunten laden die op een andere pc zijn geëxporteerd.\n"
        "Ze worden gekoppeld via de muziek zelf, niet via het bestandspad, en\n"
        "vervangen wat deze pc voor die nummers heeft.",
    "No Paso Doble highlight has been set by hand yet.":
        "Er is nog geen Paso Doble-hoogtepunt met de hand gezet.",
    "Could not write the file:": "Het bestand kon niet geschreven worden:",
    "📤 %d hand-set Paso Doble highlight(s) saved to:\n"
    "%s":
        "📤 %d met de hand gezet(te) Paso Doble-hoogtepunt(en) opgeslagen in:\n"
        "%s",
    "This is no manual-PD-marks file:":
        "Dit is geen bestand met handmatige PD-markeringen:",
    "📥 %d hand-set Paso Doble highlight(s) imported — %d of them belong to a track this PC already knows.\n"
    "\n"
    "The others are kept and apply as soon as that music turns up here.":
        "📥 %d met de hand gezet(te) Paso Doble-hoogtepunt(en) geïmporteerd — %d daarvan horen bij een nummer dat deze pc al kent.\n"
        "\n"
        "De andere blijven bewaard en gelden zodra die muziek hier opduikt.",
    "<b>Backup folder</b> — where the daily backup of your own data goes (e.g. a Dropbox folder). Empty: next to the database.":
        "<b>Back-upmap</b> — waar de dagelijkse back-up van je eigen gegevens heen gaat (bijv. een Dropbox-map). Leeg: naast de database.",
    "waveforms":
        "golfvormen",
    "chroma fingerprints":
        "chroma-vingerafdrukken",
    "AI lyrics checks":
        "AI-controles van songteksten",
    "Added rows: %s.":
        "Toegevoegde rijen: %s.",
    "The merge did not run:":
        "Het samenvoegen is niet uitgevoerd:",
    "Merging analysis…":
        "Analyse wordt samengevoegd…",
    "♻  Restore user data backup…":
        "♻  Back-up van eigen gegevens terugzetten…",
    "Restore user data backup": "Back-up van eigen gegevens terugzetten",
    "Merge a daily backup of your tag edits, hand-set Paso Doble\n"
    "highlights and play log back in. The app keeps one per day for the last 7 days.\n"
    "Everything else in the database is left as it is.":
        "Een dagelijkse back-up van je tagwijzigingen, met de hand gezette\n"
        "Paso Doble-hoogtepunten en afspeellogboek terugzetten. De app bewaart er één per dag voor de laatste 7 dagen.\n"
        "Al het andere in de database blijft zoals het is.",
    "Nothing was restored:\n%s": "Er is niets teruggezet:\n%s",
    "This is no user data backup:": "Dit is geen back-up van eigen gegevens:",
    '♻ %d tag edit(s), %d hand-set Paso Doble highlight(s), %d kid flag(s) and %d title(s) left out of lyrics runs restored, %d played title(s) added to the play log.\n\nThey take effect after a restart of the app.':
        '♻ %d tagwijziging(en), %d met de hand gezette Paso Doble-highlight(s), %d kindermarkering(en) en %d van songtekstrondes uitgesloten nummer(s) teruggezet, %d afgespeeld(e) nummer(s) aan het afspeellogboek toegevoegd.\n\nZe werken na een herstart van de app.',
    "Date": "Datum",
    "List": "Lijst",
    "Duration": "Duur",
    "📜 Played titles": "📜 Gespeelde titels",
    "📜  Played titles…": "📜  Gespeelde titels…",
    "📝  Export log…":
        "📝  Log exporteren…",
    "Export log — pick a folder":
        "Log exporteren — kies een map",
    "Export log":
        "Log exporteren",
    "The log could not be exported:\n%s":
        "Het log kon niet worden geëxporteerd:\n%s",
    "There is no log to export yet.":
        "Er is nog geen log om te exporteren.",
    "Log exported to:\n%s":
        "Log geëxporteerd naar:\n%s",
    "Nothing has been played yet. A title is logged in playing mode\n"
    "once it has run for 10 seconds, the moment its row greys out.":
        "Er is nog niets gespeeld. Een titel wordt in de speelmodus vastgelegd\n"
        "zodra hij 10 seconden heeft gelopen, op het moment dat zijn rij grijs wordt.",
    "💾  Save as CSV…": "💾  Opslaan als CSV…",
    "Save this evening as a table for Excel: date, start, artist, title,\n"
    "composer, dance, list and how long each title ran — e.g. for a GEMA report.":
        "Slaat deze avond op als tabel voor Excel: datum, start, artiest, titel,\n"
        "componist, dans, lijst en hoe lang elke titel liep — bijv. voor een melding aan de auteursrechtenorganisatie.",
    "🗑  Delete evening": "🗑  Avond verwijderen",
    "Delete evening": "Avond verwijderen",
    "Could not delete the evening:": "De avond kon niet worden verwijderd:",
    "%d title(s)": "%d titel(s)",
    "Save played titles": "Gespeelde titels opslaan",
    "CSV files (*.csv);;All files (*)":
        "CSV-bestanden (*.csv);;Alle bestanden (*)",
    "Delete the evening of %s with its %d title(s) from the play log?\n"
    "\n"
    "Its daily backups still hold it for 7 days.":
        "De avond van %s met zijn %d titel(s) uit het logboek verwijderen?\n"
        "\n"
        "De dagelijkse back-ups bevatten hem nog 7 dagen.",
    "Playlist popularity re-learned from %s playlists.":
        "Populariteit van afspeellijsten opnieuw geleerd uit %s afspeellijsten.",
    "📜 %s playlists analyzed (M3U files + tournament folders) — popularity and co-occurrence are up to date, so a just-exported tournament counts now.\n"
    "\n"
    "Rows already in the grid keep their old Pop value until regenerated.":
        "📜 %s afspeellijsten geanalyseerd (M3U-bestanden + toernooimappen) — populariteit en samen voorkomen zijn bijgewerkt, dus een net geëxporteerd toernooi telt al mee.\n"
        "\n"
        "Rijen die al in het raster staan, houden hun oude Pop-waarde tot ze opnieuw geloot worden.",
    "Re-learn failed:": "Opnieuw leren mislukt:",
    "  … and %d more": "  … en nog %d",
    "⚠ %d title(s) are not on the Reference path\n"
    "%s\n"
    "and were saved with their own path:":
        "⚠ %d titel(s) staan niet op het referentiepad\n"
        "%s\n"
        "en zijn met hun eigen pad opgeslagen:",
    "⚠ %d title(s) are not on disk any more\n"
    "and were saved with their old path:":
        "⚠ %d titel(s) staan niet meer op de schijf\n"
        "en zijn met hun oude pad opgeslagen:",
    "💾 Saved %d playlist → %s": "💾 %d afspeellijst opgeslagen → %s",
    "💾 Saved %d playlists → %s": "💾 %d afspeellijsten opgeslagen → %s",
    "Saved %d playlist(s) to:\n"
    "%s":
        "%d afspeellijst(en) opgeslagen in:\n"
        "%s",
    "Saved %d wishlist(s) to:\n"
    "%s":
        "%d wensenlijst(en) opgeslagen in:\n"
        "%s",
    "Skipped (empty): %s": "Overgeslagen (leeg): %s",
    "Kept as they were: %s": "Ongewijzigd gelaten: %s",
    "Errors:": "Fouten:",
    "“%s” already exists in the target folder.\n"
    "Replace it, or keep both?":
        "‘%s’ bestaat al in de doelmap.\n"
        "Vervangen, of beide houden?",
    "“%s” already exists in the target folder and holds more than a USB export, "
    "so it cannot be replaced.\nKeep both?":
        "‘%s’ bestaat al in de doelmap en bevat meer dan een USB-export, "
        "dus kan niet worden vervangen.\nBeide houden?",
    "“%s” already exists in the target folder, and this export reads tracks "
    "from it, so it cannot be replaced.\nKeep both?":
        "‘%s’ bestaat al in de doelmap en deze export leest nummers daaruit, "
        "dus kan niet worden vervangen.\nBeide houden?",
    "Could not remove “%s”:\n%s\n\nIt may be partly deleted; nothing was exported.":
        "‘%s’ kon niet worden verwijderd:\n%s\n\n"
        "Mogelijk is de map deels gewist; er is niets geëxporteerd.",
    "Could not create “%s”:\n%s":
        "‘%s’ kon niet worden aangemaakt:\n%s",
    "🧳 Bundle: %d playlist folder(s), %d track(s), %s MB → %s":
        "🧳 Pakket: %d afspeellijstmap(pen), %d nummer(s), %s MB → %s",
    "Bundle written to:\n"
    "%s":
        "Pakket geschreven naar:\n"
        "%s",
    "%d playlist folder(s) · %d track(s) · %s MB — each folder holds the tracks numbered in play order plus the playlist's M3U, so it plays even without the M3U.":
        "%d afspeellijstmap(pen) · %d nummer(s) · %s MB — elke map bevat de nummers genummerd in speelvolgorde plus de M3U van de afspeellijst, dus hij speelt ook zonder de M3U.",
    "⚠ %d track(s) were missing on disk and kept their original absolute path.":
        "⚠ %d nummer(s) ontbraken op de schijf en hebben hun oorspronkelijke absolute pad behouden.",
    "💾 Saved %d competition playlist → %s":
        "💾 %d wedstrijdafspeellijst opgeslagen → %s",
    "💾 Saved %d competition playlists → %s":
        "💾 %d wedstrijdafspeellijsten opgeslagen → %s",
    "Saved %d competition playlist(s) to:\n"
    "%s":
        "%d wedstrijdafspeellijst(en) opgeslagen in:\n"
        "%s",
    "Nothing to save.": "Niets op te slaan.",
    "Saved → %s": "Opgeslagen → %s",
    "Saved %d competition playlist(s) → %s":
        "%d wedstrijdafspeellijst(en) opgeslagen → %s",
    "Close the tournament-day view? This clears %d day playlist.":
        "De toernooidagweergave sluiten? Dit leegt %d dagafspeellijst.",
    "Close the tournament-day view? This clears %d day playlists.":
        "De toernooidagweergave sluiten? Dit leegt %d dagafspeellijsten.",
    "Clear the %d day playlist?": "De %d dagafspeellijst leegmaken?",
    "Clear all %d day playlists?": "Alle %d dagafspeellijsten leegmaken?",
    "Clear the %d playlist on “%s”?": "De %d afspeellijst op ‘%s’ leegmaken?",
    "Clear all %d playlists on “%s”?":
        "Alle %d afspeellijsten op ‘%s’ leegmaken?",
    "🧹 %s playlists cleared.": "🧹 Afspeellijsten op %s leeggemaakt.",
    " — %d track(s) of no known dance left out":
        " — %d nummer(s) zonder bekende dans weggelaten",
    "🔒 Static mode — a drop now replaces a single slot":
        "🔒 Statische modus — neerzetten vervangt nu één plek",
    "Show the tracks of one playlist instead of the slots —\n"
    "the whole tree on the left, the titles of whatever is\n"
    "picked on the right (click again for the slots)":
        "De nummers van één afspeellijst tonen in plaats van de plekken —\n"
        "links de hele boom, rechts de nummers van wat gekozen is\n"
        "(klik nogmaals voor de plekken)",
    "Back to the slots —\n"
    "the folders on the left, their playlists as tiles\n"
    "to drag (click again for the tracks)":
        "Terug naar de plekken —\n"
        "links de mappen, rechts hun afspeellijsten als tegels\n"
        "om te slepen (klik nogmaals voor de nummers)",
    "Static deck — drops replace a single slot.\n"
    "Click to switch to Dynamic: drag songs in to\n"
    "build rounds & heats automatically.":
        "Statisch deck — neerzetten vervangt één plek.\n"
        "Klik om over te schakelen naar Dynamisch: sleep nummers hierheen\n"
        "en de rondes & heats worden vanzelf opgebouwd.",
    "Dynamic deck — drag songs in to build rounds & heats.\n"
    "Click to switch to Free order: one running order,\n"
    "every row draggable anywhere (like the party list).":
        "Dynamisch deck — sleep nummers hierheen om rondes & heats op te bouwen.\n"
        "Klik om over te schakelen naar Vrije volgorde: één volgorde,\n"
        "elke rij kan overal heen gesleept worden (zoals de feestlijst).",
    "Free order — one running order, drag any row anywhere\n"
    "and a dropped song lands where you drop it.\n"
    "Click to go back to a planned Static grid.":
        "Vrije volgorde — één volgorde, sleep elke rij waarheen je wilt\n"
        "en een neergezet nummer komt precies daar terecht.\n"
        "Klik om terug te gaan naar een gepland statisch raster.",
    "Remove the selected entry from the tree —\n"
    "the playlist file on disk is left alone (Del)":
        "Het gekozen item uit de boom verwijderen —\n"
        "het afspeellijstbestand op de schijf blijft staan (Del)",
    "New folder — a day, a venue, a competition":
        "Nieuwe map — een dag, een locatie, een wedstrijd",
    "Add playlist files (.m3u) to the selected folder":
        "Afspeellijstbestanden (.m3u) aan de gekozen map toevoegen",
    "Rename the selected entry (F2)":
        "Het gekozen item hernoemen (F2)",
    "Regenerate every dance in this round":
        "Alle dansen in deze ronde opnieuw genereren",
    "Regenerate every heat of this dance (this round only)":
        "Alle heats van deze dans opnieuw genereren (alleen in deze ronde)",
    "🔓 Dynamic mode — drag songs from the wishlist or another deck to build rounds & heats":
        "🔓 Dynamische modus — sleep nummers uit de wensenlijst of een ander deck om rondes & heats op te bouwen",
    "✋ Free order — every row can be dragged anywhere, and a dropped song lands where you drop it":
        "✋ Vrije volgorde — elke rij kan overal heen gesleept worden, en een neergezet nummer komt precies daar terecht",
    "%d of these %d tracks say nothing about which dance they are. A grid has no column to put them in, so building one leaves them out of the deck.\n"
    "\n"
    "Build the grid without them?":
        "%d van deze %d nummers zeggen niet welke dans ze zijn. Een raster heeft geen kolom voor ze, dus bij het opbouwen vallen ze uit het deck.\n"
        "\n"
        "Het raster zonder ze opbouwen?",
    "🤸 %s panel shown — drop an .m3u here or build one with 🤸 %s.":
        "🤸 %s-paneel getoond — zet hier een .m3u neer of maak er een met 🤸 %s.",
    "🤸 %s panel hidden": "🤸 %s-paneel verborgen",
    "📚 Library filtered: %s": "📚 Bibliotheek gefilterd: %s",
    "all dances": "alle dansen",
    " · class %s": " · klasse %s",
    " · never played": " · nooit gespeeld",
    "<b>%d</b> of %d checked tracks have at least one issue.":
        "<b>%d</b> van %d gecontroleerde nummers hebben minstens één probleem.",
    "Plus <b>%d</b> 🧩 round-structure issue — see the yellow box below.":
        "Plus <b>%d</b> 🧩 probleem in de rondeopbouw — zie het gele vak hieronder.",
    "Plus <b>%d</b> 🧩 round-structure issues — see the yellow box below.":
        "Plus <b>%d</b> 🧩 problemen in de rondeopbouw — zie het gele vak hieronder.",
    "%d tracks skipped — no label/dance/length or not audio-analyzed.":
        "%d nummers overgeslagen — geen label/dans/lengte of niet audio-geanalyseerd.",
    "⚡ tempo label vs measured off > %.0f%% (×2, ×3, ×1.5 … slips excused) · 🐢/🐇 takt outside the official TSO range · ⏱ real play ≤ %s":
        "⚡ tempolabel wijkt > %.0f%% af van de meting (×2, ×3, ×1,5 … worden toegestaan) · 🐢/🐇 maat buiten het officiële TSO-bereik · ⏱ echte speelduur ≤ %s",
    "⏳ longer than %s": "⏳ langer dan %s",
    "🔇 noise floor above %.0f dB": "🔇 ruisvloer boven %.0f dB",
    "Thresholds: ⚙ Settings → 🎵 Checks.":
        "Drempels: ⚙ Instellingen → 🎵 Controles.",
    "⏳  Also flag long tracks (> %s) — only relevant when building a Practice playlist":
        "⏳  Ook lange nummers markeren (> %s) — alleen van belang bij het maken van een oefenafspeellijst",
    "🔇  Also flag hissy tracks (never quieter than %.0f dB) — measures each track once with ffmpeg, so the first run takes a moment":
        "🔇  Ook ruisende nummers markeren (nooit zachter dan %.0f dB) — meet elk nummer één keer met ffmpeg, dus de eerste keer duurt even",
    "🧩 <b>Round structure</b> — click a spot to jump to it":
        "🧩 <b>Rondeopbouw</b> — klik op een plek om erheen te springen",
    "In playlist: %s": "In afspeellijst: %s",
    "⚠  “%s” is no longer in an open deck.":
        "⚠  ‘%s’ staat in geen enkel open deck meer.",
    "<b>%d</b> of %d checked tracks have an issue.":
        "<b>%d</b> van %d gecontroleerde nummers hebben een probleem.",
    "%d skipped — not found / not audio-analyzed.":
        "%d overgeslagen — niet gevonden / niet audio-geanalyseerd.",
    "⚡ tempo label vs measured · 🐢/🐇 takt outside the TSO range · ⏱ short · ⏳ long · 🔇 hiss · 🧩 round structure (uneven dances, heat taper, heat tempo spread).":
        "⚡ tempolabel tegen meting · 🐢/🐇 maat buiten het TSO-bereik · ⏱ kort · ⏳ lang · 🔇 ruis · 🧩 rondeopbouw (ongelijke dansen, krimpende heats, tempospreiding per heat).",
    "🧩 <b>Round structure</b>": "🧩 <b>Rondeopbouw</b>",
    "%d valid · %d unresolved across %d playlist.":
        "%d geldig · %d onopgelost in %d afspeellijst.",
    "%d valid · %d unresolved across %d playlists.":
        "%d geldig · %d onopgelost in %d afspeellijsten.",
    "🔧 %d path line to fix": "🔧 %d padregel te corrigeren",
    "🔧 %d path lines to fix": "🔧 %d padregels te corrigeren",
    "✅ Nothing to fix": "✅ Niets te corrigeren",
    "🔧 %d track can be moved onto the Reference path":
        "🔧 %d nummer kan naar het referentiepad worden verplaatst",
    "🔧 %d tracks can be moved onto the Reference path":
        "🔧 %d nummers kunnen naar het referentiepad worden verplaatst",
    "%d tracks — <span style='color:#2a7a45;'>%d valid</span> · <b style='color:#e07b00; font-size:13px;'>🔧 %d to fix</b> · <span style='color:#a33;'>%d unresolved</span>":
        "%d nummers — <span style='color:#2a7a45;'>%d geldig</span> · <b style='color:#e07b00; font-size:13px;'>🔧 %d te corrigeren</b> · <span style='color:#a33;'>%d onopgelost</span>",
    "⚠  unresolved (no match under the search folders):":
        "⚠  onopgelost (geen treffer onder de zoekmappen):",
    "Rewrite %d path line(s) across %d playlist(s) in place?\n"
    "\n"
    "Only the file-path lines change — #EXTINF and every other line stay exactly as-is. This overwrites the .m3u files on disk; each original is kept next to it as <name>.m3u.bak.":
        "%d padregel(s) in %d afspeellijst(en) ter plekke herschrijven?\n"
        "\n"
        "Alleen de bestandspadregels veranderen — #EXTINF en alle andere regels blijven precies zoals ze zijn. Dit overschrijft de .m3u-bestanden op de schijf; elk origineel blijft ernaast bewaard als <name>.m3u.bak.",
    "🧭  Rewrote %d path line(s) in %d playlist(s).":
        "🧭  %d padregel(s) in %d afspeellijst(en) herschreven.",
    "⚠  Left unchanged:": "⚠  Ongewijzigd gelaten:",
    "… and %d more": "… en nog %d",
    "Could not apply snapshot: %s":
        "Momentopname kon niet worden toegepast: %s",
    "Could not restore saved playlist: %s":
        "Opgeslagen afspeellijst kon niet worden hersteld: %s",
    "⚠  %d saved track(s) not found.":
        "⚠  %d opgeslagen nummer(s) niet gevonden.",
    "Is the music drive plugged in?":
        "Is de muziekschijf aangesloten?",
    "The saved session is kept as %s.":
        "De opgeslagen sessie blijft bewaard als %s.",
    "↩  Restored your in-progress playlist — %d songs (%s, %s)":
        "↩  Je onafgemaakte afspeellijst is hersteld — %d nummers (%s, %s)",
    "↩  Restored your running order — %d tracks":
        "↩  Je draaiboek is hersteld — %d nummers",
    "↩  Restored your themed playlist — %d tracks":
        "↩  Je themalijst is hersteld — %d nummers",
    "All %d playlists already hold tracks — there's no free slot to import into.\n"
    "\n"
    "Clear a playlist first, or pick a single file to overwrite the focused deck.":
        "Alle %d afspeellijsten bevatten al nummers — er is geen vrije plek om in te importeren.\n"
        "\n"
        "Maak eerst een afspeellijst leeg, of kies één bestand om het deck met de focus te overschrijven.",
    "You picked %d files but only %d playlist slot(s) are free.\n"
    "\n"
    "Import the first %d into the free slots and skip the rest?":
        "Je hebt %d bestanden gekozen, maar er zijn maar %d afspeellijstplek(ken) vrij.\n"
        "\n"
        "De eerste %d in de vrije plekken importeren en de rest overslaan?",
    "Importing %s …": "%s importeren …",
    "Import failed: %s": "Importeren mislukt: %s",
    "Remove %d title from %s?\n"
    "It is already planned in: %s":
        "%d titel uit %s verwijderen?\n"
        "Hij is al ingepland in: %s",
    "Remove %d titles from %s?\n"
    "They are already planned in: %s":
        "%d titels uit %s verwijderen?\n"
        "Ze zijn al ingepland in: %s",
    "↩  Restored your worked playlist for “%s” — %d songs":
        "↩  Je bewerkte afspeellijst voor ‘%s’ is hersteld — %d nummers",
    "this competition": "deze wedstrijd",
    "⚠  Session not saved — the snapshot failed: %r":
        "⚠  Sessie niet opgeslagen — de momentopname is mislukt: %r",
    "⚠  Session NOT saved — the autosave file could not be written. Check the disk and try again.":
        "⚠  Sessie NIET opgeslagen — het autosave-bestand kon niet worden geschreven. Controleer de schijf en probeer het opnieuw.",
    "Could not write the PDF:\n"
    "%s":
        "Het pdf-bestand kon niet worden geschreven:\n"
        "%s",
    "🖨 Playlist saved — %s": "🖨 Afspeellijst opgeslagen — %s",
    "Playlist saved as\n"
    "%s\n"
    "\n"
    "Open it now?":
        "Afspeellijst opgeslagen als\n"
        "%s\n"
        "\n"
        "Nu openen?",
    "Click picks 1, 2, 4 or 8 playlists, or none.":
        "Een klik kiest 1, 2, 4 of 8 afspeellijsten, of geen.",
    "Click picks 1, 2 or 4 playlists, or none.":
        "Een klik kiest 1, 2 of 4 afspeellijsten, of geen.",
    "The mouse wheel steps through them, a right click steps back.":
        "Het muiswiel loopt ze door, een rechtsklik gaat een stap terug.",
    "8 splits into two tabs of four (Group A–D / Group E–H).":
        "8 wordt verdeeld over twee tabbladen van vier (Groep A–D / Groep E–H).",
    "No-playlist hides every deck so the Practice / wishlist / library panes take over.":
        "‘Geen afspeellijst’ verbergt alle decks, zodat de panelen Oefenen / wensenlijst / bibliotheek de ruimte innemen.",
    "Two or more decks also reveal the wishlist below.":
        "Vanaf twee decks verschijnt eronder ook de wensenlijst.",
    "Generate / Save / ↺ / play act on whichever deck has focus.":
        "Genereren / Opslaan / ↺ / afspelen werken op het deck met de focus.",
    "Show / hide the %s panel.\n"
    "Opens an empty panel — drop an existing .m3u onto it, or build a fresh list with 🤸 %s.":
        "Het %s-paneel tonen / verbergen.\n"
        "Opent een leeg paneel — zet er een bestaande .m3u op neer, of maak een nieuwe lijst met 🤸 %s.",
    "⭐ Swapped %s ⇄ %s": "⭐ %s ⇄ %s verwisseld",
    "Show only the %d track(s) currently in your wishlist(s),\n"
    "ranked by how well they match this song — pick the best one to add.\n"
    "Matches by song (title / fingerprint), so a different copy still counts.":
        "Toont alleen de %d nummer(s) die nu in je wensenlijst(en) staan,\n"
        "gesorteerd op hoe goed ze bij dit nummer passen — kies het beste om toe te voegen.\n"
        "Vergeleken wordt het nummer (titel / vingerafdruk), dus een andere kopie telt ook mee.",
    "🎼  Chroma cover / remix (melody/harmony, same tune)":
        "🎼  Chroma cover / remix (melodie/harmonie, dezelfde melodie)",
    "🎧 Hear and choose — %s": "🎧 Beluisteren en kiezen — %s",
    "🎧 Hear and choose…": "🎧 Beluisteren en kiezen…",
    "Now: %s": "Nu: %s",
    "Now: —": "Nu: —",
    "Where from": "Waarvandaan",
    "Offered for this slot": "Aangeboden voor deze plek",
    "Play / stop this title": "Deze titel afspelen / stoppen",
    "▶ or Space plays a title, again stops it, Ctrl+←/→ seeks 30 s, Ctrl+Shift+←/→ plays the title before or after it; a double click or \"Take\" puts it into the slot.":
        "▶ of Spatie speelt een titel, nog eens stopt hem, Ctrl+←/→ spoelt 30 s, Ctrl+Shift+←/→ speelt de titel ervoor of erna; een dubbelklik of ‘Overnemen’ zet hem op de plek.",
    "Take": "Overnemen",
    "⚖️  Combined: timbre + groove + melody (mean)":
        "⚖️  Gecombineerd: klankkleur + groove + melodie (gemiddelde)",
    "⚖️  Combined + MERT: timbre + groove + melody + MERT (mean)":
        "⚖️  Gecombineerd + MERT: klankkleur + groove + melodie + MERT (gemiddelde)",
    "⚖️ Combined + MERT — the mean of where each title ranks by timbre, groove, melody and MERT.":
        "⚖️ Gecombineerd + MERT — het gemiddelde van waar elke titel staat op klankkleur, groove, melodie en MERT.",
    "⚖️ Combined — the mean of where each title ranks by timbre, groove and melody.":
        "⚖️ Gecombineerd — het gemiddelde van waar elke titel staat op klankkleur, groove en melodie.",
    "★  Only rarely played (1–%d playlists)":
        "★  Alleen zelden gespeeld (1–%d afspeellijsten)",
    "The same three picks as 📚 the library's ★ Plays selector.\n"
    "'Never played': the track is in none of your old playlists.\n"
    "'Rarely played': in 1–%d of them — %d+ is a proven title.\n"
    "'Not since 1 y': it is played, but the newest playlist carrying\n"
    "it is from an earlier year — the year comes from the playlist's\n"
    "path, so lists without a date never count as old.":
        "Dezelfde drie filters als de ★ Gespeeld-kiezer van de 📚 bibliotheek.\n"
        "‘Nooit gespeeld’: het nummer staat in geen van je oude afspeellijsten.\n"
        "‘Zelden gespeeld’: in 1–%d ervan — vanaf %d is het een beproefde titel.\n"
        "‘Niet sinds 1 jaar’: het wordt gespeeld, maar de nieuwste afspeellijst ermee\n"
        "is van een eerder jaar — het jaar komt uit het pad van de\n"
        "afspeellijst, dus lijsten zonder datum gelden nooit als oud.",
    "%d %s tracks most often played together with this one — ▶ to preview, double-click to open, drag rows into another app":
        "%d %s-nummers die het vaakst samen met dit nummer zijn gespeeld — ▶ om te beluisteren, dubbelklik om te openen, sleep rijen naar een andere app",
    "%d %s tracks most similar (sound-alike) to this one — ▶ to preview, double-click to open, drag rows into another app":
        "%d %s-nummers die het meest op dit nummer lijken (klinken) — ▶ om te beluisteren, dubbelklik om te openen, sleep rijen naar een andere app",
    "⭐ wishlist only": "⭐ alleen wensenlijst",
    "📜 played in this round before": "📜 eerder in deze ronde gespeeld",
    "📜  Only titles I played in this round before (%s)":
        "📜  Alleen titels die ik eerder in deze ronde heb gespeeld (%s)",
    "Show only titles your past competitions played in this round —\n"
    "any heat of it, from lists of a class and age category that fit\n"
    "this deck (the same history as 📜 Find planned before).\n"
    "Still ranked by how much they sound like this one.":
        "Toon alleen titels die je eerdere wedstrijden in deze ronde speelden —\n"
        "in welke heat dan ook, uit lijsten van een klasse en leeftijdscategorie die\n"
        "bij dit deck passen (dezelfde geschiedenis als 📜 Eerder gepland zoeken).\n"
        "Nog steeds gesorteerd op hoeveel ze als dit nummer klinken.",
    "🎙 instrumental only (%d vocal hidden)":
        "🎙 alleen instrumentaal (%d met zang verborgen)",
    "%s (%d hidden)": "%s (%d verborgen)",
    "%d duplicate hidden": "%d duplicaat verborgen",
    "%d duplicates hidden": "%d duplicaten verborgen",
    "%d track(s) you planned for this dance &amp; round in past competitions — best competition match first (see Class) — ▶ to preview, drag a row onto the slot, double-click to open":
        "%d nummer(s) die je voor deze dans &amp; ronde op eerdere wedstrijden hebt ingepland — beste wedstrijdtreffer eerst (zie Klasse) — ▶ om te beluisteren, sleep een rij op de plek, dubbelklik om te openen",
    "Similar to: %s": "Vergelijkbaar met: %s",
    "📋 Learned from your playlists — %d often played together.":
        "📋 Geleerd uit je afspeellijsten — %d vaak samen gespeeld.",
    "%s vectors for these %d tracks haven't been built yet.\n"
    "\n"
    "Building analyses each track once (slow the first time, then cached).\n"
    "Build now?":
        "%s-vectoren voor deze %d nummers zijn nog niet opgebouwd.\n"
        "\n"
        "Opbouwen analyseert elk nummer één keer (de eerste keer traag, daarna bewaard).\n"
        "Nu opbouwen?",
    "Building %s embedding index…": "%s-embeddingindex wordt opgebouwd…",
    "All %d file(s) failed to embed.\n"
    "\n"
    "First error:\n"
    "%s\n"
    "\n"
    "Common causes: the neural model couldn't load, or the deps are mismatched. See the console log for the full traceback.":
        "Alle %d bestand(en) konden niet worden verwerkt.\n"
        "\n"
        "Eerste fout:\n"
        "%s\n"
        "\n"
        "Veelvoorkomende oorzaken: het neurale model kon niet laden, of de afhankelijkheden passen niet bij elkaar. Het consolelog toont de volledige traceback.",
    "🧠 %s index ready (%d embedded, %d failed).":
        "🧠 %s-index klaar (%d verwerkt, %d mislukt).",
    "🧠 %s index ready (%d embedded).": "🧠 %s-index klaar (%d verwerkt).",
    "%s indexing cancelled — showing librosa results.":
        "%s-indexering afgebroken — librosa-resultaten worden getoond.",
    "Ranking by %s embedding…": "Sorteren op %s-embedding…",
    "No %s matches yet — try building the index over more tracks.":
        "Nog geen %s-treffers — bouw de index op over meer nummers.",
    "🧠 %s — %d deep-embedding matches.": "🧠 %s — %d deep-embedding-treffers.",
    "Refreshed — %d similar to %s": "Ververst — %d vergelijkbaar met %s",
    "%s / %s  (%s left)": "%s / %s  (nog %s)",
    "~%s remaining": "nog ~%s",
    "Listing files…": "Bestanden worden opgesomd…",
    "⬇ Downloading the MERT model (once) — MB":
        "⬇ Het MERT-model wordt gedownload (eenmalig) — MB",
    "This is not an audio file, so it won't be opened:\n"
    "%s":
        "Dit is geen audiobestand, dus het wordt niet geopend:\n"
        "%s",
    "File not found:\n"
    "%s":
        "Bestand niet gevonden:\n"
        "%s",
    "Couldn't open the file:\n"
    "%s":
        "Het bestand kon niet worden geopend:\n"
        "%s",
    "Folder not found:\n"
    "%s":
        "Map niet gevonden:\n"
        "%s",
    "Couldn't open the folder:\n"
    "%s":
        "De map kon niet worden geopend:\n"
        "%s",
    "Couldn't reveal the file:\n"
    "%s":
        "Het bestand kon niet worden getoond:\n"
        "%s",
    "✅  No duplicates among the %d file added.":
        "✅  Geen duplicaten onder het %d toegevoegde bestand.",
    "✅  No duplicates among the %d files added.":
        "✅  Geen duplicaten onder de %d toegevoegde bestanden.",
    "Comparison failed:\n"
    "%s":
        "Vergelijken mislukt:\n"
        "%s",
    "✅  %d hard duplicate(s) to remove, %d unused track(s) to export (of %d; %d Paso Doble kept). Review below, then export.":
        "✅  %d harde duplica(a)t(en) te verwijderen, %d ongebruikt(e) nummer(s) te exporteren (van %d; %d Paso Doble behouden). Controleer hieronder en exporteer dan.",
    "Could not write file:\n"
    "%s":
        "Het bestand kon niet worden geschreven:\n"
        "%s",
    "The reference playlist itself was overwritten with the cleaned list.":
        "De referentieafspeellijst zelf is overschreven met de opgeschoonde lijst.",
    "The reference playlist was left unchanged.":
        "De referentieafspeellijst is ongewijzigd gebleven.",
    "📤  Exported %d track(s) (sorted by dance) → %s":
        "📤  %d nummer(s) geëxporteerd (op dans gesorteerd) → %s",
    "📤  Exported %d track(s) → %s": "📤  %d nummer(s) geëxporteerd → %s",
    "Exported %d unused track(s) to:\n"
    "%s\n"
    "\n"
    "%d hard duplicate(s) removed. %s":
        "%d ongebruikt(e) nummer(s) geëxporteerd naar:\n"
        "%s\n"
        "\n"
        "%d harde duplica(a)t(en) verwijderd. %s",
    "🔁  Replace in %s": "🔁  Vervangen in %s",
    "This song is in %d open playlists. Replacing it on one\n"
    "row leaves the other copies — pick a copy on each of its rows to\n"
    "replace them all (the choices are merged when you press Apply).":
        "Dit nummer staat in %d open afspeellijsten. Vervang je het in één\n"
        "rij, dan blijven de andere kopieën staan — kies in elk van zijn rijen een\n"
        "kopie om ze allemaal te vervangen (de keuzes worden samengevoegd bij Toepassen).",
    "%d occurrence(s) are set to Replace but have no replacement track yet.\n"
    "Pick a track for each, or switch them back to Keep.":
        "%d keer staat op Vervangen, maar heeft nog geen vervangend nummer.\n"
        "Kies voor elk een nummer, of zet ze terug op Behouden.",
    "%d copy/copies are set to two different changes on different rows.\n"
    "Choose the same on each, or set one back to Keep all.":
        "%d kopie(ën) staan op twee verschillende wijzigingen in verschillende rijen.\n"
        "Kies overal hetzelfde, of zet er één terug op Alles behouden.",
    "🗑  Remove from %s": "🗑  Verwijderen uit %s",
    "🗑  Removed %d duplicate": "🗑  %d duplicaat verwijderd",
    "🗑  Removed %d duplicates": "🗑  %d duplicaten verwijderd",
    "A track named “%s” is already in this playlist,\n"
    "but it’s a different file.":
        "Een nummer met de naam ‘%s’ staat al in deze afspeellijst,\n"
        "maar het is een ander bestand.",
    "“%s” is already in this playlist —\n"
    "“%s” looks like the same title in another file.":
        "‘%s’ staat al in deze afspeellijst —\n"
        "‘%s’ lijkt dezelfde titel in een ander bestand.",
    "“%s” is already in this playlist.\n"
    "\n"
    "Remove it from the wishlist anyway?":
        "‘%s’ staat al in deze afspeellijst.\n"
        "\n"
        "Toch uit de wensenlijst verwijderen?",
    "“%s” is already in this playlist.\n"
    "\n"
    "Remove it from the playlist anyway?":
        "‘%s’ staat al in deze afspeellijst.\n"
        "\n"
        "Toch uit de afspeellijst verwijderen?",
    "%d dragged track(s) are already in this playlist.\n"
    "\n"
    "Remove them from the wishlist anyway?":
        "%d gesleept(e) nummer(s) staan al in deze afspeellijst.\n"
        "\n"
        "Toch uit de wensenlijst verwijderen?",
    "%d dragged track(s) are already in this playlist.\n"
    "\n"
    "Remove them from the playlist anyway?":
        "%d gesleept(e) nummer(s) staan al in deze afspeellijst.\n"
        "\n"
        "Toch uit de afspeellijst verwijderen?",
    "“%s” looks like a %s track, but this slot is %s.\n"
    "\n"
    "Replace anyway?":
        "‘%s’ lijkt een %s-nummer, maar deze plek is %s.\n"
        "\n"
        "Toch vervangen?",
    "Remove this whole heat (all dances) from %s?":
        "Deze hele heat (alle dansen) uit %s verwijderen?",
    "Its backup titles (%d) go with it.":
        "De reservenummers van deze heat (%d) gaan ook weg.",
    "⬆  %d song(s) moved up into empty slots":
        "⬆  %d nummer(s) doorgeschoven naar vrije plekken",
    "Remove the entire round “%s” and all %d of its heats?":
        "De hele ronde ‘%s’ met alle %d heats verwijderen?",
    "Remove %s from %s?\n"
    "%d song(s) in this round will be cleared.":
        "%s uit %s verwijderen?\n"
        "%d nummer(s) in deze ronde worden leeggemaakt.",
    "Hide the empty %s from %s?": "%s (leeg) in %s verbergen?",
    "Remove %s from all rounds and heats?\n"
    "%d song(s) across the playlist will be cleared.":
        "%s uit alle rondes en heats verwijderen?\n"
        "%d nummer(s) in de hele afspeellijst worden leeggemaakt.",
    "Hide the empty %s from all rounds?":
        "%s (leeg) in alle rondes verbergen?",
    "%d dropped track(s) look like %s dances, but this is a %s list.\n"
    "\n"
    "Add them anyway?":
        "%d neergezet(te) nummer(s) lijken %s-dansen, maar dit is een %s-lijst.\n"
        "\n"
        "Toch toevoegen?",
    "All open playlists (%d deck)": "Alle open afspeellijsten (%d deck)",
    "All open playlists (%d decks)": "Alle open afspeellijsten (%d decks)",
    "%d file added.": "%d bestand toegevoegd.",
    "%d files added.": "%d bestanden toegevoegd.",
    "Dance: %s": "Dans: %s",
    "%s (%d beats/bar)": "%s (%d tellen/maat)",
    "'%s' is not a valid round pattern for %s %s — use heat counts like 6-3-2-1.":
        "‘%s’ is geen geldig rondepatroon voor %s %s — gebruik heataantallen zoals 6-3-2-1.",
    "Red: the pool can't carry a competition (pool < %d or proven < %d — a 6-3-2-1 needs 12 per dance).  Orange: < 80 %% of the takt-labelled tracks are tournament tempo, or over half the pool is stale (no dateable playlist in ≥ 3 years; 'never played' always counts as stale).  Double-click a row to browse its never-played tracks in 📚 the library.":
        "Rood: de pool draagt geen wedstrijd (pool < %d of beproefd < %d — een 6-3-2-1 heeft 12 per dans nodig).  Oranje: < 80 %% van de nummers met maatlabel heeft toernooitempo, of meer dan de helft van de pool is verouderd (geen dateerbare afspeellijst in ≥ 3 jaar; ‘nooit gespeeld’ telt altijd als verouderd).  Dubbelklik op een rij om de nooit gespeelde nummers ervan in 📚 de bibliotheek te bekijken.",
    "⚠️ %d gap(s) found": "⚠️ %d gat(en) gevonden",
    "(%d playlist)": "(%d afspeellijst)",
    "(%d playlists)": "(%d afspeellijsten)",
    "%d song": "%d nummer",
    "%d songs": "%d nummers",
    "The playlist file is gone:\n"
    "\n"
    "%s":
        "Het afspeellijstbestand is er niet meer:\n"
        "\n"
        "%s",
    "Folder name": "Mapnaam",
    "There is already a folder “%s” on this level.":
        "Er is op dit niveau al een map ‘%s’.",
    "No .m3u playlists found under “%s”.":
        "Geen .m3u-afspeellijsten gevonden onder ‘%s’.",
    "Couldn't read the folder “%s”:\n"
    "%s":
        "De map ‘%s’ kon niet worden gelezen:\n"
        "%s",
    "Remove “%s” from the tree?\n"
    "\n"
    "%d playlist file(s) are listed under it — they stay on disk, only this entry goes.":
        "‘%s’ uit de boom verwijderen?\n"
        "\n"
        "Eronder staan %d afspeellijstbestand(en) — die blijven op de schijf, alleen deze regel verdwijnt.",
    "Remove %d entries from the tree?\n"
    "\n"
    "%d playlist file(s) are listed under them — they stay on disk, only these entries go.":
        "%d regels uit de boom verwijderen?\n"
        "\n"
        "Eronder staan %d afspeellijstbestand(en) — die blijven op de schijf, alleen deze regels verdwijnen.",
    "%s and %s are different dances.\n"
    "\n"
    "Only titles of the same dance can swap places, so every round keeps its dances.":
        "%s en %s zijn verschillende dansen.\n"
        "\n"
        "Alleen titels van dezelfde dans kunnen van plek wisselen, zodat elke ronde haar dansen houdt.",
    "No past competition plans found for %s in %s.":
        "Geen eerdere wedstrijdplanningen gevonden voor %s in %s.",
    "Remove all %d track(s) from wishlist%s?":
        "Alle %d nummer(s) uit wensenlijst%s verwijderen?",
    "Remove the entire playlist%s? The table will be blank again.":
        "De hele afspeellijst%s verwijderen? De tabel is daarna weer leeg.",
    "The title playing now stops.":
        "Het nummer dat nu speelt, stopt dan.",
    "Couldn't read as an audio track:":
        "Kon niet als audionummer worden gelezen:",
    "This list": "Deze lijst",
    "%s holds %d title twice — the same audio, e.g. a copy of the file on another drive:\n"
    "\n"
    "%s\n"
    "\n"
    "Remove the earlier copy? The last one stays.":
        "%s bevat %d titel dubbel — dezelfde audio, bijv. een kopie van het bestand op een andere schijf:\n"
        "\n"
        "%s\n"
        "\n"
        "De eerdere kopie verwijderen? De laatste blijft.",
    "%s holds %d titles twice — the same audio, e.g. a copy of the file on another drive:\n"
    "\n"
    "%s\n"
    "\n"
    "Remove the earlier copies? The last one stays.":
        "%s bevat %d titels dubbel — dezelfde audio, bijv. een kopie van het bestand op een andere schijf:\n"
        "\n"
        "%s\n"
        "\n"
        "De eerdere kopieën verwijderen? De laatste blijft.",
    "Any OpenAI-compatible /chat/completions host.":
        "Elke OpenAI-compatibele /chat/completions-host.",
    "%d models loaded.": "%d modellen geladen.",
    "%d suggestions — %d in your library.":
        "%d suggesties — %d in je bibliotheek.",
    "▾  %d more lines": "▾  nog %d regels",
    "thinking…": "denkt na…",
    "Couldn't read “%s” as an audio track.":
        "‘%s’ kon niet als audionummer worden gelezen.",
    "“%s” holds more than %d tracks (subfolders included).\n"
    "\n"
    "Reading them all takes a moment — every file's tags are read on the way in.\n"
    "\n"
    "Add them?":
        "‘%s’ bevat meer dan %d nummers (submappen meegeteld).\n"
        "\n"
        "Alles inlezen duurt even — van elk bestand worden onderweg de tags gelezen.\n"
        "\n"
        "Toevoegen?",
    "↩ Left at %s — starts there again":
        "↩ Verlaten bij %s — begint daar weer",
    "Plays %s — the stillness at the edges of the file is skipped":
        "Speelt %s — de stilte aan de randen van het bestand wordt overgeslagen",
    "Shorter than the configured play length (%s)":
        "Korter dan de ingestelde speelduur (%s)",
    "%s already holds %d track(s).\n"
    "\n"
    "Importing %s REPLACES them — the list is loaded fresh from the file, the tracks in it now are dropped.\n"
    "\n"
    "Import anyway?":
        "%s bevat al %d nummer(s).\n"
        "\n"
        "%s importeren VERVANGT ze — de lijst wordt opnieuw uit het bestand geladen, de nummers die er nu in staan vervallen.\n"
        "\n"
        "Toch importeren?",
    "“%s” is already used in this playlist.":
        "‘%s’ wordt al gebruikt in deze afspeellijst.",
    "A %s track can only move into another %s slot — not a %s slot.":
        "Een %s-nummer kan alleen naar een andere %s-plek — niet naar een %s-plek.",
    "Dances (%d): %s": "Dansen (%d): %s",
    "Order: %s, %s, …": "Volgorde: %s, %s, …",
    "🟰  Identical files (%d)": "🟰  Identieke bestanden (%d)",
    "🧹  Remove the earlier copies, the last stays":
        "🧹  De eerdere kopieën verwijderen, de laatste blijft",
    "✏  %d pads selected — what you set here (colour, volume, fade, 🔁, 🔈, 🎶, S) applies to all of them. A half-ticked box or “< keep >” leaves each pad its own.\nLabel and shortcut stay with this pad.":
        "✏  %d pads geselecteerd — wat je hier instelt (kleur, volume, uitfaden, 🔁, 🔈, 🎶, S) geldt voor allemaal. Een half aangevinkt vakje of „< behouden >” laat elke pad zijn eigen waarde.\nLabel en sneltoets blijven bij deze pad.",
    "Empty = this slot's default (%s)": "Leeg = standaard van dit slot (%s)",
    "Empty = no key (this slot has no default)":
        "Leeg = geen toets (dit slot heeft geen standaard)",
    "%s (wall)": "%s (Cartwall)",
    "⚠ already used by %s": "⚠ al gebruikt door %s",
    "%d key claimed twice — the marked ones will not fire. Pad keys win over slot keys.":
        "%d toets dubbel toegewezen — de gemarkeerde reageren niet. Padtoetsen gaan voor slottoetsen.",
    "%d keys claimed twice — the marked ones will not fire. Pad keys win over slot keys.":
        "%d toetsen dubbel toegewezen — de gemarkeerde reageren niet. Padtoetsen gaan voor slottoetsen.",
    "Page %d": "Pagina %d",
    "page %d": "pagina %d",
    "%d pads need %d pages at %d × %d; the wall keeps at most %d.\n"
    "Clear some pads or pick a bigger layout.":
        "%d pads hebben %d pagina's nodig bij %d × %d; de Cartwall houdt er hoogstens %d.\n"
        "Maak enkele pads leeg of kies een groter raster.",
    "Remove %s and the %d pads on it?\n"
    "The sample files are left alone — only the pads go.":
        "%s en de %d pads erop verwijderen?\n"
        "De samplebestanden blijven ongemoeid — alleen de pads gaan weg.",
    "%d pads do not fit one %d × %d page.\n"
    "Pick a bigger layout first.":
        "%d pads passen niet op één pagina van %d × %d.\n"
        "Kies eerst een groter raster.",
    "Could not write the wall:\n"
    "%s":
        "De Cartwall kon niet worden geschreven:\n"
        "%s",
    "%d pads written to\n"
    "%s\n"
    "\n"
    "The sample files themselves are not copied — the wall stores their paths.":
        "%d pads geschreven naar\n"
        "%s\n"
        "\n"
        "De samplebestanden zelf worden niet gekopieerd — de Cartwall bewaart hun paden.",
    "Replace the current wall with %d pads from\n"
    "%s?":
        "De huidige Cartwall vervangen door %d pads uit\n"
        "%s?",
    "The wall is full: %d of %d tracks were placed.\n"
    "Clear some pads or pick a bigger layout for the rest.":
        "De Cartwall is vol: %d van %d nummers zijn geplaatst.\n"
        "Maak enkele pads leeg of kies een groter raster voor de rest.",
    "🔇 Only stillness left from %s — song ended.":
        "🔇 Vanaf %s alleen nog stilte — nummer afgelopen.",
    "Stop the analysis of the new titles; the title in work still ends":
        "De analyse van de nieuwe titels stoppen; de titel in bewerking wordt nog afgemaakt",
    "🔬 Analyzing new title: %s":
        "🔬 Nieuwe titel wordt geanalyseerd: %s",
    "🔬 Analyzing new titles…":
        "🔬 Nieuwe titels worden geanalyseerd…",
    "📊 Measuring loudness…":
        "📊 Volume wordt gemeten…",
    "🔇 Skipped %ss of leading silence.":
        "🔇 %s s stilte aan het begin overgeslagen.",
    "⚠️ Sample not found: %s": "⚠️ Sample niet gevonden: %s",
    "\n▶ Queue: place %d — Ctrl+click takes it out":
        "\n▶ Wachtrij: plaats %d — Ctrl+klik haalt hem eruit",
    "\n🔇 Cartwall is muted: this pad is not heard":
        "\n🔇 De cartwall staat gedempt: deze pad is niet te horen",
    "\n↓ Muted, so it does not duck the music":
        "\n↓ Gedempt, dus hij zet de muziek niet zachter",
    "\nCtrl+click: into the ▶ queue":
        "\nCtrl+klik: in de ▶ wachtrij",
    "⚠️ Sample not found, skipped: %s":
        "⚠️ Sample niet gevonden, overgeslagen: %s",
    "⚠️ Queue stopped: none of its samples were found":
        "⚠️ Wachtrij gestopt: geen van de samples gevonden",
    "⏱ Auto-advance pause extended by %ss.":
        "⏱ Pauze voor automatisch doorgaan met %s s verlengd.",
    "🎯 Highlight at %s — %d mark(s). ✔ Done editing arms the stop.":
        "🎯 Hoogtepunt bij %s — %d markering(en). ✔ Klaar met bewerken zet de stop scherp.",
    "🎯 PD highlight %d marked at %s (stop set to #%s)":
        "🎯 PD-hoogtepunt %d gemarkeerd bij %s (stop op #%s gezet)",
    "🏁  %s finished": "🏁  %s afgelopen",
    "🏁 %s finished — auto-advance stopped.":
        "🏁 %s afgelopen — automatisch doorgaan gestopt.",
    "Can't cue — file not found: %s":
        "Kan niet klaarzetten — bestand niet gevonden: %s",
    "⏸ Cued %s — press ⏯ to play. — ⏭ walks the playlist":
        "⏸ %s klaargezet — druk op ⏯ om af te spelen. — ⏭ loopt de afspeellijst af",
    "⏸ Cued %s — press ⏯ to play.":
        "⏸ %s klaargezet — druk op ⏯ om af te spelen.",
    "the %s %s of this round": "de %s %s van deze ronde",
    "this %s": "deze %s",
    "🎚 TSO tempo: %s %s → T%s (target T%s from %s)":
        "🎚 TSO-tempo: %s %s → T%s (doel T%s uit %s)",
    "⏸  cued: %s": "⏸  klaar: %s",
    "↩ Picked up at %s.": "↩ Hervat bij %s.",
    "⏸  editing: %s": "⏸  bewerken: %s",
    "⏸  editing": "⏸  bewerken",
    "Play length per song: each song is stopped after this time,\n"
    "ramping down over the fade time first. Steps of %s s\n"
    "up to %s; one step further is\n"
    "'full' — no cut, every title plays to its own end.\n"
    "\n"
    "Double-click to type an exact length (e.g. 1:37).":
        "Speelduur per nummer: elk nummer wordt na deze tijd gestopt\n"
        "en zakt eerst weg over de uitfaadtijd. Stappen van %s s\n"
        "tot %s; één stap verder is\n"
        "‘volledig’ — geen knip, elke titel speelt tot zijn eigen einde.\n"
        "\n"
        "Dubbelklik om een exacte lengte in te typen (bijv. 1:37).",
    "Move this highlight 0.1 s earlier": "Dit hoogtepunt 0,1 s eerder zetten",
    "Move this highlight 0.1 s later": "Dit hoogtepunt 0,1 s later zetten",
    "〰  The waveform shows:": "〰  De golfvorm toont:",
    "Average level": "Gemiddeld niveau",
    "Loudest moments": "Luidste momenten",
    "Average level: how loud each stretch is on the whole.\nLoudest moments: the highest peak in each stretch.": "Gemiddeld niveau: hoe luid elk stuk gemiddeld is.\nLuidste momenten: de hoogste piek in elk stuk.",
    "⏱  Titles over an hour read:": "⏱  Titels langer dan een uur:",
    "1:04:00 (hours)": "1:04:00 (uren)",
    "64:00 (minutes)": "64:00 (minuten)",
    "How the player and the mini player show the times of a title\nlonger than 59 minutes, such as a long mix.": "Hoe de speler en de minispeler de tijden tonen van een titel\nlanger dan 59 minuten, zoals een lange mix.",
    "🐞 Bugs & ideas": "🐞 Fouten & ideeën",
    "Report a bug or suggest a feature as a GitHub issue: %s": "Meld een fout of stel een functie voor als GitHub-issue: %s",
    "open a new issue": "nieuw issue openen",
    "No GitHub account? Write to %s": "Geen GitHub-account? Schrijf naar %s",
    "🔌 Drive %s is gone: USB stick unplugged? %d titles can't play until it is back.": "🔌 Station %s is weg: USB-stick uitgetrokken? %d titels kunnen niet spelen tot het terug is.",
    "⚠️ %d titles are gone from disk: moved, renamed or deleted?": "⚠️ %d titels staan niet meer op de schijf: verplaatst, hernoemd of verwijderd?",
    "🔌 %d titles are back and can play again.": "🔌 %d titels zijn terug en kunnen weer spelen.",
    "🐂  Keep the pad down while a Paso Doble waits to start":
        "🐂  Pad laag houden terwijl een Paso Doble op de start wacht",
    "With 'Start after' set for the Paso Doble, the deck stands still\nbetween the call and the first bar while the couples walk on.\nOn, a 🎶 Background pad stays down through that wait as if the\nmusic already played. Off, it comes back in the wait like after\nany other title.":
        "Met 'Start na' voor de Paso Doble staat het deck stil tussen de\naankondiging en de eerste maat, terwijl de paren opkomen.\nAan: een 🎶 Achtergrond-pad blijft tijdens die wachttijd laag,\nalsof de muziek al speelt. Uit: het komt in de wachttijd terug\nzoals na elke andere titel.",
    "Off, a title waits until a 🎛 cartwall pad set to 🎶 Background\nhas faded out completely, then starts into silence. The wait is\nthe fade-out time above, or less if the bed is already going down.\nOn, the title starts at once and plays over the fade-out.":
        "Uit: een titel wacht tot een 🎛 cartwall-pad met 🎶 Achtergrond\nhelemaal is uitgefade, en begint dan in de stilte. De wachttijd is\nde uitfadetijd hierboven, of korter als hij al aan het zakken is.\nAan: de titel start meteen en speelt over het uitfaden heen.",
    '🔉↓ 🛑  Fading out by button takes:':
        '🔉↓ 🛑  Uitfaden met de knop duurt:',
    "📊  Equalize volume to:": "📊  Volume gelijktrekken naar:",
    "The loudness 🔊 Equalize volume brings every title to.\n−14 LUFS is the streaming level: most dance tracks are louder\nand are turned down to it. If the evening is too quiet with the\namplifier at its top, a louder target turns them down less.\nA quiet title is never lifted past −1 dB under full scale,\nwhere its peak is measured. Takes effect from the next title.":
        "De luidheid waarop 🔊 Volume gelijktrekken elke titel brengt.\n−14 LUFS is het niveau van streamingdiensten: de meeste dansnummers\nzijn luider en worden daarnaar teruggebracht. Is de avond te zacht met\nde versterker helemaal open, dan brengt een luider doel ze minder terug.\nEen zachte titel wordt nooit boven −1 dB onder volle schaal gebracht,\nals zijn piek gemeten is. Geldt vanaf de volgende titel.",
    "as the list's fade-out":
        "zoals het uitfaden van de lijst",
    "How long these fades take:\n  • 🔉↓ Fade out now\n  • 🛑 Fade out and hold\n  • ⏹ a stop at a set time\n  • closing the app while music plays\nNot the fade at the end of the play length:\nthat one keeps the playlist's own fade-out time.\n0 = these use the playlist's fade-out time as well.":
        'Hoe lang deze fades duren:\n  • 🔉↓ Nu uitfaden\n  • 🛑 Uitfaden en vasthouden\n  • ⏹ een stop op een vast tijdstip\n  • de app sluiten terwijl er muziek speelt\nNiet de fade aan het einde van de speelduur:\ndie houdt de eigen uitfadetijd van de afspeellijst.\n0 = ook deze gebruiken de uitfadetijd van de afspeellijst.',
    "✂️  Fade a title that ends abruptly over:":
        "✂️  Abrupt eindigend nummer uitfaden over:",
    "A title whose file stops in full sound (cut off, no decay) is\ntaken down over this long, ending just before its last moment,\nso the hall hears a fade instead of a cut. Titles that end on\ntheir own decay, like a gong, are left alone.\nOff = no fade: the title plays to the end of its file.":
        "Een nummer waarvan het bestand op volle sterkte stopt (afgekapt, zonder\nuitklank) wordt over deze tijd omlaag gebracht en is net voor zijn laatste\nmoment weg, zodat de zaal een uitfade hoort in plaats van een knip.\nNummers met een eigen uitklank, zoals een gong, blijven ongemoeid.\nUit = geen uitfade: het nummer speelt tot het einde van zijn bestand.",
    "🔇  Fade the duck and mute buttons over:":
        "🔇  Duck- en dempknoppen uitfaden over:",
    "The 🔉 duck and 🔇 mute buttons on the player, and the cartwall's 🔊,\ntake this long to go down and to come back, so the hall hears a\nshort fade instead of a cut. 0 = switch at once.":
        "De 🔉-duck- en 🔇-dempknoppen op de speler en de 🔊 van de cartwall\ndoen er zo lang over om omlaag en terug te gaan, zodat de zaal een korte\nuitfade hoort in plaats van een knip. 0 = meteen schakelen.",
    "🔈  Duck under a voice or pad over:":
        "🔈  Dempen onder stem of pad over:",
    "back up over:":
        "weer omhoog over:",
    "How fast the music gets out of the way when the announcer speaks\nor a 🎛 cartwall pad plays, and how fast it comes back after.\nShort down keeps a pad's first beat clear; a slow way up keeps\nthe return from being an event of its own. The 🔉 Duck button\nis not ramped: it is immediate.":
        "Hoe snel de muziek plaatsmaakt als de omroeper spreekt of een 🎛\ncartwall-pad speelt, en hoe snel ze daarna terugkomt. Kort omlaag\nhoudt de eerste tel van een pad vrij; langzaam omhoog voorkomt dat\nde terugkeer zelf opvalt. De 🔉 Dempen-knop heeft geen helling:\ndie werkt meteen.",
    "🥇  Final: the music plays on":
        "🥇  Finale: de muziek speelt door",
    "After the play length has faded a title of the final out, it comes back up as background while the couples celebrate — until 🔉↓ fades it, the next title starts or the file ends. Only under ✋ Manual: with ⏭ Auto the ⏸ pause and its music follow each title, and a title of the final ends as always.":
        "Heeft de speelduur een titel van de finale uitgefaded, dan komt hij als achtergrondmuziek weer op terwijl de paren feestvieren — tot 🔉↓ hem uitfadet, de volgende titel start of het bestand eindigt. Alleen bij ✋ Handmatig: bij ⏭ Auto volgen op elke titel de ⏸ pauze en haar muziek, en een titel van de finale eindigt zoals altijd.",
    "Off":
        "Uit",
    "After the last dance of the final":
        "Na de laatste dans van de finale",
    "After every dance of the final":
        "Na elke dans van de finale",
    "Which titles of the final come back up after the play\nlength has faded them out. A round is the final when it\nis named Finale, Final or Endrunde.":
        "Welke titels van de finale weer opkomen nadat de speelduur\nze heeft uitgefaded. Een ronde is de finale als ze\nFinale, Final of Endrunde heet.",
    "Level:":
        "Niveau:",
    "How loud it comes back, in % of the music's level.":
        "Hoe luid hij terugkomt, in % van het niveau van de muziek.",
    "Up over:":
        "Opkomen in:",
    "How long it takes to come back up. 0 = at once.":
        "Hoe lang hij nodig heeft om weer op te komen. 0 = meteen.",
    "Down over:":
        "Uitfaden in:",
    "How long it takes to go down when 🔉↓ fades it.":
        "Hoe lang hij nodig heeft om weg te zakken wanneer 🔉↓ hem uitfadet.",
    "quieter":
        "zachter",
    "louder":
        "harder",
    "The pause music is a cartwall pad: it plays at its\nown tempo. Back with the next title.":
        "De pauzemuziek is een cartwall-pad: het speelt in zijn\neigen tempo. Terug bij de volgende titel.",
    "Ducks the pause music too.":
        "Dempt ook de pauzemuziek.",
    "Volume %s %s — hold to glide":
        "Volume %s %s — vasthouden om te glijden",
    "Duck to %d %%, again to mute, again back to full":
        "Dempen naar %d %%, nog eens dempen tot stil, nog eens terug naar vol",
    "🎶 Pause music: the cartwall's ▶ queue plays its 🎶 Background pads.":
        "🎶 Pauzemuziek: de ▶ wachtrij van de cartwall speelt zijn 🎶 Achtergrond-pads.",
    "🎶 Pause music: off for a wishlist, its pauses stay silent.":
        "🎶 Pauzemuziek: uit bij een wensenlijst, de pauzes blijven stil.",
    "mute":
        "stil",
    "🌙  Then:":
        "🌙  Daarna:",
    "A closing song that plays once the stop has ended the music —\n\"Who moved the clock today\". It plays at the music's volume to\nits end (🔉↓ fades it); then the next title waits for ⏯.\nOnly after the planned stop, never after ⏹ by hand.":
        "Een afsluiter die speelt zodra de stop de muziek heeft beëindigd —\n\"Who moved the clock today\". Hij speelt op het volume van de muziek\ntot zijn einde (🔉↓ fadet hem uit); daarna wacht de volgende titel op ⏯.\nAlleen na de geplande stop, nooit na ⏹ met de hand.",
    "No closing song":
        "Geen afsluiter",
    "⏹ Stopped as planned — 🌙 the closing song plays, then ⏯ the next title.":
        "⏹ Gestopt zoals gepland — 🌙 de afsluiter speelt, daarna ⏯ de volgende titel.",
    "🌙 Closing song not found: %s":
        "🌙 Afsluiter niet gevonden: %s",
    "📄  Move to page":
        "📄  Naar pagina verplaatsen",
    "“%s” is full: %d of %d pads were moved.":
        "‘%s’ is vol: %d van %d pads zijn verplaatst.",
    "🔠  Text size:":
        "🔠  Tekstgrootte:",
    "🏅 Background: entrance & awards":
        "🏅 Achtergrond: opkomst & prijsuitreiking",
    "<b>🏅 Background: entrance & awards</b> — a title with one of these words in its file or folder name, title or comment, comma-separated:":
        "<b>🏅 Achtergrond: opkomst & prijsuitreiking</b> — een titel met een van deze woorden in de bestands- of mapnaam, titel of opmerking, gescheiden door komma's:",
    "Upper or lower case does not matter, and a part of a word is\nenough: 'Award' also finds '(Background Award)'. Shown under\n🏅 in the library's category filter and kept out of generated\nplaylists. Leave it empty to go by the folders below only.":
        "Hoofd- of kleine letters maken niet uit, een deel van een woord\nis genoeg: 'Award' vindt ook '(Background Award)'. Te zien onder\n🏅 in het categoriefilter van de bibliotheek en nooit in\ngegenereerde playlists. Laat leeg om alleen de mappen te gebruiken.",
    "…and every title in these folders and below, one folder per line:":
        "…en elke titel in deze mappen en eronder, één map per regel:",
    "Entrance and award music folder":
        "Map met opkomst- en prijsuitreikingsmuziek",
    "Delete the highlight at %s s": "Het hoogtepunt bij %s s verwijderen",
    "⚡ Tempo: measured ~%s vs label %s bpm (off %s%%)":
        "⚡ Tempo: gemeten ~%s tegen label %s bpm (%s%% ernaast)",
    "measured": "gemeten",
    "🐢 Too slow: T%s (%s), TSO %s-%s": "🐢 Te langzaam: T%s (%s), TSO %s-%s",
    "🐇 Too fast: T%s (%s), TSO %s-%s": "🐇 Te snel: T%s (%s), TSO %s-%s",
    "⏱ Short: real play %s — %s file minus %ss silence (≤ %s)":
        "⏱ Kort: echte speelduur %s — bestand van %s min %s s stilte (≤ %s)",
    "⏱ Short: %s (≤ %s play length)": "⏱ Kort: %s (≤ %s speelduur)",
    "⏳ Long: %s (> %s)": "⏳ Lang: %s (> %s)",
    "🔇 Hiss: never quieter than %s dB (> %s dB)":
        "🔇 Ruis: nooit zachter dan %s dB (> %s dB)",
    "“%s”: uneven dance counts — ": "‘%s’: ongelijk aantal dansen — ",
    "%s %d/%d (missing in heat ": "%s %d/%d (ontbreekt in heat ",
    "Final ": "Finale ",
    "Semifinal ": "Halve finale ",
    "“%s”": "‘%s’",
    " has %d heats, expected 1.": " heeft %d heats, verwacht 1.",
    " has %d heats, expected 2.": " heeft %d heats, verwacht 2.",
    "“%s”: %s heats differ by %d takte (allowed: 1) — ":
        "‘%s’: de %s-heats verschillen %d maten (toegestaan: 1) — ",
    "heat %d: T%s “%s”": "heat %d: T%s ‘%s’",
    "“%s” — %s": "‘%s’ — %s",
    "🧩 “%s” %s heats differ by %d takte (allowed: 1)":
        "🧩 ‘%s’: de %s-heats verschillen %d maten (toegestaan: 1)",
    "title": "titel",
    "dance": "dans",
    "takt": "maat",
    "year": "jaar",
    "classes": "klassen",
    "instrumental": "instrumentaal",
    "christmas": "kerst",
    "ID3 title": "ID3-titel",
    "artist": "artiest",
    "length": "lengte",
    "markers": "markeringen",
    "🧒 %d title(s) not for kids left out.":
        "🧒 %d titel(s) niet geschikt voor kinderen weggelaten.",
    "⚠ %s: only %d proven song(s) — finals need %d; expect fresh fill-ins.":
        "⚠ %s: maar %d beproefd(e) nummer(s) — finales hebben er %d nodig; reken op nieuwe opvullers.",
    "♪ %s: no track near the ideal %s bpm.":
        "♪ %s: geen nummer in de buurt van het ideale tempo van %s bpm.",
    "✦ %d/%d songs are fresh (%d%% new).":
        "✦ %d/%d nummers zijn nieuw (%d%% nieuw).",
    "⚠ %s could not fill %d of %d slots (%s) — park more tracks there or switch the source back to the Favorites library.":
        "⚠ %s kon %d van %d plekken niet vullen (%s) — parkeer daar meer nummers of zet de bron terug op de favorietenbibliotheek.",
    "⭐ the open wishlists": "⭐ de open wensenlijsten",
    "📅 Day plan: %d competition(s) generated — %d songs locked for the day (Paso Doble may repeat)":
        "📅 Dagplanning: %d wedstrijd(en) gemaakt — %d nummers voor de dag vergrendeld (Paso Doble mag herhalen)",
    "🕑 Seeded from %d past “%s” list(s) — round pool sizes: %s":
        "🕑 Gevuld uit %d eerdere ‘%s’-lijst(en) — poolgrootte per ronde: %s",
    "⚠️ No past “%s” lists found — used the whole favorites library instead":
        "⚠️ Geen eerdere ‘%s’-lijsten gevonden — in plaats daarvan de hele favorietenbibliotheek gebruikt",
    "🎯 %s: %d tracks  (%s)": "🎯 %s: %d nummers  (%s)",
    "↺ swaps with a title from the end, drag-drop replaces":
        "↺ wisselt met een titel van het einde, slepen en neerzetten vervangt",
    "↺ / drag-drop to replace by timbre":
        "↺ / slepen en neerzetten vervangt op klankkleur",
    "🤸 %s: %d tracks  (%s)  — %s": "🤸 %s: %d nummers  (%s)  — %s",
    "📂 Importing %s…": "📂 %s importeren…",
    "%d tracks are on the table, %d of them already in an open deck.":
        "Er liggen %d nummers klaar, %d daarvan al in een open deck.",
    "%d tracks are on the table.": "Er liggen %d nummers klaar.",
    "💾 Saving %s…": "💾 %s opslaan…",
    "➕  Adding %s tracks…": "➕  %s nummers toevoegen…",
    "🐂  PD in": "🐂  PD over",
    "🐂  PD %s in": "🐂  PD %s over",
    "🐂  Paso Doble in %d s": "🐂  Paso Doble over %d s",
    "⚠ Could not play: %s": "⚠ Kon niet afspelen: %s",
    "the audio engine cannot read the file":
        "de audio-engine kan het bestand niet lezen",
    "\nTry ⚙ Settings ▸ Sound ▸ 🔊 Audio backend ▸ Windows.":
        "\nProbeer ⚙ Instellingen ▸ Geluid ▸ 🔊 Audio-backend ▸ Windows.",
    "⚠ “%s” could not be played — the audio engine cannot read the file.":
        "⚠ ‘%s’ kon niet worden afgespeeld — de audio-engine kan het bestand niet lezen.",
    "⚠ The audio engine cannot read these titles: %s":
        "⚠ De audio-engine kan deze titels niet lezen: %s",
    "⚠ Playback failed: %s": "⚠ Afspelen mislukt: %s",
    "unknown error": "onbekende fout",
    "did not start": "startte niet",
    "⚠ “%s” would not play — skipped to the next title.":
        "⚠ ‘%s’ wilde niet afspelen — door naar de volgende titel.",
    "⚠ Playback stalled — “%s” reloaded at %s.":
        "⚠ Afspelen liep vast — ‘%s’ opnieuw geladen bij %s.",
    "stalled": "liep vast",
    "Pick up after a crash?":
        "Verdergaan na een crash?",
    "The last session ended while “%s” was playing.\n\nCue it again?":
        "De vorige sessie eindigde terwijl “%s” speelde.\n\nOpnieuw klaarzetten?",
    "🔇 would not play: %s": "🔇 wilde niet afspelen: %s",
    "▴  fold back": "▴  weer inklappen",
    "⏹  Stop": "⏹  Stoppen",
    "Stop the run. A model that is still thinking is cut off and nothing is changed.":
        "De run stoppen. Een model dat nog nadenkt wordt afgebroken en er wordt niets veranderd.",
    "Waiting for the model…": "Wachten op het model…",
    "Working…": "Bezig…",
    "Stopping…": "Stoppen…",
    "Check cancelled — drop or ➕ add files to run it again.":
        "Controle afgebroken — zet bestanden neer of voeg ze toe met ➕ om opnieuw te starten.",
    "🧳  Export": "🧳  Exporteren",
    "✅ No gaps — every dance × class pool is healthy":
        "✅ Geen gaten — elke pool van dans × klasse is gezond",
    "Unfold the library pane": "Het bibliotheekpaneel uitklappen",
    "📚 Library browser shown": "📚 Bibliotheekbrowser getoond",
    "📚 Library browser hidden": "📚 Bibliotheekbrowser verborgen",
    "💾 Saving all playlists…": "💾 Alle afspeellijsten opslaan…",
    "🧳 Exporting venue bundle…": "🧳 Zaalpakket exporteren…",
    "💾 Saving tournament-day playlists…":
        "💾 Afspeellijsten van de toernooidag opslaan…",
    "This list is empty.": "Deze lijst is leeg.",
    "This wishlist is empty.": "Deze wensenlijst is leeg.",
    "💾 Saving playlist…": "💾 Afspeellijst opslaan…",
    "💾 Saving wishlist…": "💾 Wensenlijst opslaan…",
    "▴ All playlists folded to tabs — click a tab to open one":
        "▴ Alle afspeellijsten tot tabbladen ingeklapt — klik op een tabblad om er een te openen",
    "▾ All playlists unfolded": "▾ Alle afspeellijsten uitgeklapt",
    "Open the library pane back up": "Het bibliotheekpaneel weer openen",
    "Collapse the whole pane —\n"
    "📚 Library and 🏆 Tournaments together":
        "Het hele paneel inklappen —\n"
        "📚 Bibliotheek en 🏆 Toernooien samen",
    "📚 Library pane collapsed — the arrow in the tab bar opens it":
        "📚 Bibliotheekpaneel ingeklapt — de pijl in de tabbalk opent het",
    "📚 Library pane open": "📚 Bibliotheekpaneel open",
    "It failed": "Het is mislukt",
    "Stopped — nothing was changed.": "Gestopt — er is niets veranderd.",
    "AI playlist stopped.": "AI-afspeellijst gestopt.",
    "Why these tracks": "Waarom deze nummers",
    "📅 Planning tournament day…": "📅 Toernooidag plannen…",
    "Playlist not read": "Afspeellijst niet gelezen",
    "🎵 Checking music…": "🎵 Muziek controleren…",
    "✅  No tempo / length issues in the current tracks.":
        "✅  Geen tempo- of lengteproblemen in de huidige nummers.",
    "No tracks in any open playlist — drag playlists into the 📂 tab to check loose files.":
        "Geen nummers in een open afspeellijst — sleep afspeellijsten naar het 📂-tabblad om losse bestanden te controleren.",
    "Method <span style='color:#b00'>(not used in playlist mode)</span>:":
        "Methode <span style='color:#b00'>(niet gebruikt in afspeellijstmodus)</span>:",
    "📁 Reading the dropped folder…": "📁 De neergezette map inlezen…",
    "Drop one or more audio files here, or click to browse":
        "Zet hier een of meer audiobestanden neer, of klik om te bladeren",
    "Empty — switch ✏ Edit on to fill it":
        "Leeg — zet ✏ Bewerken aan om het te vullen",
    "Editing ON — drop, drag, recolour and reshape the wall.\n"
    "Switch off before the tournament so nothing moves by accident.":
        "Bewerken AAN — neerzetten, slepen, herkleuren en de wand ombouwen.\n"
        "Zet het uit voor het toernooi, zodat er niets per ongeluk verschuift.",
    "Locked: pads only fire. Click to edit the wall.":
        "Vergrendeld: pads spelen alleen af. Klik om de wand te bewerken.",
    "🎛 Cartwall shown": "🎛 Cartwall getoond",
    "🎛 Cartwall hidden": "🎛 Cartwall verborgen",
    "✏️ Editing highlights — playback paused; scrub to a crash, ⏯ to listen, 🎯 sets a mark at the playhead.":
        "✏️ Hoogtepunten bewerken — afspelen gepauzeerd; spoel naar een klap, ⏯ om te luisteren, 🎯 zet een markering op de afspeelpositie.",
    "✔ Highlights armed — playback pauses at the stop once so you can check it.":
        "✔ Hoogtepunten scherp — het afspelen houdt één keer stil bij de stop, zodat je hem kunt controleren.",
    "🖥 The presenter's screen was disconnected — it opens again when the screen is back.":
        "🖥 Het scherm van de presentatie is losgekoppeld — ze opent weer zodra het scherm terug is.",
    "⏹ The next title was removed during the pause — nothing was started.":
        "⏹ De volgende titel is tijdens de pauze verwijderd — er is niets gestart.",
    "✔  Done editing": "✔  Klaar met bewerken",
    "duck": "zachter",
    "instrumental (🎙️ Demucs-measured)":
        "instrumentaal (🎙️ gemeten met Demucs)",
    "instrumental (🎙️ audio-detected)":
        "instrumentaal (🎙️ herkend aan de audio)",
    "🎄 Christmas": "🎄 Kerst",
    "Similarity": "Gelijkenis",
    "Match": "Overeenkomst",
    "Played together": "Samen gespeeld",
    "Classes: %s": "Klassen: %s",
    "In these matching past lists:": "In deze passende eerdere lijsten:",
    "… +%d more": "… +%d meer",
    "In %d of your playlists": "In %d van je afspeellijsten",
    "Played in: %s": "Gespeeld in: %s",
    "▶ This list is playing: this switch decides what follows the title.":
        "▶ Deze lijst speelt nu: deze schakelaar bepaalt wat er na de titel komt.",
    "in the archive since %s": "in het archief sinds %s",
    "%s, sounds like %s (%d%%)": "%s, klinkt als %s (%d%%)",
    "%s, sounds like %s (%s)": "%s, klinkt als %s (%s)",
    "sounds like '%s' of the first heat (%s)":
        "klinkt als ‘%s’ uit de eerste heat (%s)",
    "sounds like '%s' of the first heat": "klinkt als ‘%s’ uit de eerste heat",
    "timbre top %d %%": "klankkleur top %d %%",
    "melody top %d %%": "melodie top %d %%",
    "played %d× at the class": "%d× gespeeld in de klasse",
    "never played at the class": "nooit gespeeld in de klasse",
    "a version of %s, played %d× at the class":
        "een versie van %s — het origineel liep %d× in de klasse",
    "a version of %s, never played at the class":
        "een versie van %s — het origineel liep nooit in de klasse",
    "Titles to choose from": "Titels om uit te kiezen",
    "%d from this event's past years, %d from other events' lists of the class, %d new in the archive, %d rarely played at the class (new ones included)":
        "%d uit eerdere jaren van dit evenement, %d uit lijsten van de klasse bij andere evenementen, %d nieuw in het archief, %d zelden gespeeld in de klasse (nieuwe meegeteld)",
    "🏆  Event — a whole day of competitions, planned from its history":
        "🏆  Evenement — een hele dag wedstrijden, gepland uit de eigen geschiedenis",
    "Paste the event's schedule. Every competition gets up to three\n"
    "variants, drawn from the event's earlier editions, the class's\n"
    "lists at other events and titles that sound like those.":
        "Plak het schema van het evenement. Elke wedstrijd krijgt tot drie\n"
        "varianten, uit eerdere edities van het evenement, de lijsten van de klasse\n"
        "bij andere evenementen en titels die daarop lijken.",
    "Paste the event's schedule, one competition per line:\n"
    "\n"
    "Sa: 10:00 HGR S STD 3-2-1\n"
    "So: 14:00 SEN I S STD (24) 2-1\n"
    "J & J (LW; TG; CC; RB) VR ZR ER 24 - 12 - 6":
        "Plak het schema van het evenement, één wedstrijd per regel:\n"
        "\n"
        "Sa: 10:00 HGR S STD 3-2-1\n"
        "So: 14:00 SEN I S STD (24) 2-1\n"
        "J & J (LW; TG; CC; RB) VR ZR ER 24 - 12 - 6",
    "Competition": "Wedstrijd",
    "Dances": "Dansen",
    "Heats per round": "Heats per ronde",
    "What was read from the schedule. Double-click a cell to correct\n"
    "it — the class (S, A … D), the dance codes, the heats per round.":
        "Wat uit het schema is gelezen. Dubbelklik op een cel om die te\n"
        "corrigeren — de klasse (S, A … D), de danscodes, de heats per ronde.",
    "Event:": "Evenement:",
    "%d editions": "%d edities",
    "The event whose earlier editions are its history — the folders\n"
    "of that name in the playlist folder, whatever the year.":
        "Het evenement waarvan de eerdere edities de geschiedenis vormen — de mappen\n"
        "met die naam in de afspeellijstmap, uit welk jaar ook.",
    "Year planned:": "Gepland jaar:",
    "Editions of this year and later are not used as history.":
        "Edities van dit jaar en later tellen niet als geschiedenis.",
    "Earlier editions of the event": "Eerdere edities van het evenement",
    "Lists of the same class from other events":
        "Lijsten van dezelfde klasse bij andere evenementen",
    "New titles:": "Nieuwe titels:",
    "How much of a variant may be titles that came into the archive in\n"
    "the last 24 months and were never played at the class. \"Like last\n"
    "year\" takes none — it offers them as replacements instead.":
        "Hoeveel van een variant mag bestaan uit titels die in de laatste 24 maanden\n"
        "in het archief kwamen en nooit in de klasse zijn gespeeld. ‘Zoals vorig\n"
        "jaar’ neemt er geen — het biedt ze in plaats daarvan als vervanging aan.",
    "Rarely played:": "Zelden gespeeld:",
    "How much of a variant may be titles played at most twice at the\n"
    "class so far, new ones included, the ones that sound like the\n"
    "played ones first. \"Like last year\" takes none.":
        "Hoeveel van een variant mag bestaan uit titels die tot nu toe hoogstens\n"
        "twee keer in de klasse zijn gespeeld, nieuwe meegeteld — die als de\n"
        "gespeelde klinken eerst. ‘Zoals vorig jaar’ neemt er geen.",
    "Variants:": "Varianten:",
    "Like last year": "Zoals vorig jaar",
    "Last year, renewed": "Vorig jaar, vernieuwd",
    "Proven + fresh": "Beproefd + vers",
    "Variety": "Afwisseling",
    "🤖  Let the AI check the drafts":
        "🤖  De AI de concepten laten controleren",
    "The model reads every draft and proposes swaps; each one is\n"
    "checked against the day before it goes in. Without it the\n"
    "computed plan is shown as it is.":
        "Het model leest elk concept en stelt wissels voor; elke wissel wordt\n"
        "tegen de dag gecontroleerd voordat hij erin gaat. Zonder AI wordt het\n"
        "berekende plan getoond zoals het is.",
    "Event plan": "Evenementplan",
    "No competition could be read from the schedule. Each line\n"
    "needs a class, a style (STD/LAT) or its dances in brackets,\n"
    "and the heats per round, e.g.  'HGR S STD 3-2-1'.":
        "Uit het schema kon geen wedstrijd worden gelezen. Elke regel\n"
        "heeft een klasse nodig, een stijl (STD/LAT) of de dansen tussen haakjes,\n"
        "en de heats per ronde, bijv.  ‘HGR S STD 3-2-1’.",
    "Tick at least one variant to plan.":
        "Vink minstens één variant aan om te plannen.",
    "no earlier edition found — the class lists carry the plan":
        "geen eerdere editie gevonden — de klassenlijsten dragen het plan",
    "not used": "niet gebruikt",
    "%d competitions. Earlier editions: %s":
        "%d wedstrijden. Eerdere edities: %s",
    "Asking again about: %s": "Opnieuw gevraagd naar: %s",
    "Event": "Evenement",
    "The plan": "Het plan",
    "🏆 Planning the event…": "🏆 Evenement plannen…",
    "🏆 %d competitions planned in %d variants":
        "🏆 %d wedstrijden gepland in %d varianten",
    "The AI's limit held back: %s\n"
    "\n"
    "%s\n"
    "\n"
    "Wait and ask again by itself in %d minutes?":
        "De limiet van de AI hield tegen: %s\n"
        "\n"
        "%s\n"
        "\n"
        "Wachten en over %d minuten zelf opnieuw vragen?",
    "🏆 Asking the AI again at %s": "🏆 De AI wordt om %s opnieuw gevraagd",
    "1 swap not applied, kept for your choice":
        "1 wissel niet toegepast, bewaard voor jouw keuze",
    "%d swaps not applied, kept for your choice":
        "%d wissels niet toegepast, bewaard voor jouw keuze",
    "the AI could not check it — the plan stands":
        "de AI kon het niet controleren — het plan blijft staan",
    "held back by the AI's limit — ask again later":
        "tegengehouden door de limiet van de AI — vraag het later opnieuw",
    "🏆 Event plan": "🏆 Evenementplan",
    "🟦 This event's lists": "🟦 Lijsten van dit evenement",
    "🟩 The class lists": "🟩 De klassenlijsten",
    "🟨 New titles": "🟨 Nieuwe titels",
    "🟧 Rarely played": "🟧 Zelden gespeeld",
    "⬜ Library": "⬜ Bibliotheek",
    "↺ Replaces '%s' of last year — %s": "↺ Vervangt ‘%s’ van vorig jaar — %s",
    "↻ Suggested instead: %s — %s": "↻ In plaats daarvan voorgesteld: %s — %s",
    "✋ The AI wanted '%s': %s": "✋ De AI wilde ‘%s’: %s",
    "⏳ Ask about the held back now": "⏳ Nu naar het tegengehoudene vragen",
    "🔁 Second round": "🔁 Tweede ronde",
    "Ask the AI again where a swap was lost, to fill or improve those slots.":
        "De AI opnieuw vragen waar een wissel verloren ging, om die plekken te vullen of te verbeteren.",
    "The earlier editions had no list of this competition — 'like similar competitions' fills it from the class lists 🟩":
        "De eerdere edities hadden geen lijst van deze wedstrijd — ‘Zoals vergelijkbare wedstrijden’ vult hem uit de klassenlijsten 🟩",
    "Like similar competitions": "Zoals vergelijkbare wedstrijden",
    "The variant of the competition in front — each tab keeps its own, ✔ in its header; a click on a column header chooses it too":
        "De variant van de wedstrijd vooraan — elk tabblad houdt de zijne, ✔ in de kop; een klik op een kolomkop kiest hem ook",
    "Drag a title onto the same dance in another variant to take it over there, within its variant to swap the two":
        "Sleep een titel op dezelfde dans in een andere variant om hem daar over te nemen, binnen zijn variant om de twee te wisselen",
    "'%s' ⇄ '%s': %s.\n"
    "\n"
    "Swap anyway?":
        "‘%s’ ⇄ ‘%s’: %s.\n"
        "\n"
        "Toch wisselen?",
    "▶ A title's ▶ or Space plays it, again stops it; Ctrl+click in the menu one to choose from":
        "▶ Het ▶ van een titel of Spatie speelt hem, nog eens stopt hem; Ctrl+klik in het menu een om uit te kiezen",
    "📅 Into the tournament-day decks": "📅 Naar de toernooidag-decks",
    "🏆  Open the last plan": "🏆  Het laatste plan openen",
    "Show the last event plan side by side again, as you left it —\n"
    "nothing is planned or asked anew.":
        "Toont het laatste evenementplan weer naast elkaar, zoals je het verliet —\n"
        "er wordt niets opnieuw gepland of gevraagd.",
    "⏳ Held back by the AI's limit: %s":
        "⏳ Tegengehouden door de limiet van de AI: %s",
    "⚠ The AI could not check: %s — the plan stands":
        "⚠ De AI kon niet controleren: %s — het plan blijft staan",
    "🔁 A swap was lost at: %s — a second round can fill or improve those slots":
        "🔁 Een wissel ging verloren bij: %s — een tweede ronde kan die plekken vullen of verbeteren",
    "Double-click or right-click a title for what else fits there.  🟦 event  🟩 class lists  🟨 new  🟧 rarely played  ⬜ library  ↺ replaces last year's title  ↻ a replacement is offered  ✋ the AI wanted another":
        "Dubbel- of rechtsklik op een titel om te zien wat daar nog meer past.  🟦 evenement  🟩 klassenlijsten  🟨 nieuw  🟧 zelden gespeeld  ⬜ bibliotheek  ↺ vervangt de titel van vorig jaar  ↻ er wordt een vervanging aangeboden  ✋ de AI wilde een andere",
    "'Last year, renewed' found no sound-alike to swap here — the same as 'Like last year'":
        "‘Vorig jaar, vernieuwd’ vond hier niets dat erop lijkt om te wisselen — hetzelfde als ‘Zoals vorig jaar’",
    "↺ Back to last year: %s": "↺ Terug naar vorig jaar: %s",
    "↻ Take the suggestion: %s": "↻ Het voorstel overnemen: %s",
    "✋ The AI wanted: %s (%s)": "✋ De AI wilde: %s (%s)",
    "'%s' %s.\n"
    "\n"
    "Put it in anyway?":
        "‘%s’ %s.\n"
        "\n"
        "Toch plaatsen?",
    "🏆  %s: %d competitions into %d deck(s)":
        "🏆  %s: %d wedstrijden in %d deck(s)",
    "already plays that day": "speelt die dag al",
    "already plays in that round": "speelt al in die ronde",
    "is offered for another slot": "is voorgesteld voor een andere plek",
    "too many swaps": "te veel wissels",
    "that slot is swapped already": "die plek is al gewisseld",
    "belongs to another competition's history": "hoort bij de geschiedenis van een ander toernooi",
    "nothing there to offer a replacement for": "daar staat niets om te vervangen",
    "📦 Venue pack": "📦 Zaalpakket",
    "Take this desk to another PC in one file: the settings, every deck "
    "and wishlist, the 🎛 cartwall with its pads and keys — and, if you "
    "want, the music they use. Folder settings stay with each PC.":
        "Deze tafel in één bestand meenemen naar een andere pc: de instellingen, "
        "elk deck en elke wensenlijst, de 🎛 Cartwall met pads en toetsen — en, "
        "als je wilt, de muziek die ze gebruiken. Mapinstellingen blijven bij elke pc.",
    "📦  Export venue pack…": "📦  Zaalpakket exporteren…",
    "📥  Import venue pack…": "📥  Zaalpakket importeren…",
    "Save this desk to one file to take to another PC: the settings,\n"
    "every deck and wishlist, the 🎛 cartwall with its pads and keys —\n"
    "and, if you want, the music they use. Folder settings stay with\n"
    "each PC.":
        "Bewaar deze tafel in één bestand om mee te nemen naar een andere pc: de\n"
        "instellingen, elk deck en elke wensenlijst, de 🎛 Cartwall met pads en toetsen —\n"
        "en, als je wilt, de muziek die ze gebruiken. Mapinstellingen blijven bij\n"
        "elke pc.",
    "Load a venue pack made on another PC. It replaces this PC's\n"
    "settings, decks and cartwall at the next start; what it replaces\n"
    "is kept in a before-venue-import folder next to them.":
        "Een zaalpakket laden dat op een andere pc is gemaakt. Het vervangt bij de\n"
        "volgende start de instellingen, decks en Cartwall van deze pc; wat het vervangt\n"
        "blijft bewaard in een map before-venue-import ernaast.",
    "Export venue pack": "Zaalpakket exporteren",
    "Import venue pack": "Zaalpakket importeren",
    "Include the music files?\n"
    "\n"
    "Yes: the %d track(s) the decks and the cartwall use go into the pack too (%s MB) — the other PC needs nothing else.\n"
    "No: settings, decks and cartwall only — the other PC has the music already.":
        "De muziekbestanden meenemen?\n"
        "\n"
        "Ja: de %d nummer(s) die de decks en de Cartwall gebruiken gaan ook in het pakket (%s MB) — de andere pc heeft verder niets nodig.\n"
        "Nee: alleen instellingen, decks en Cartwall — de andere pc heeft de muziek al.",
    "Venue packs": "Zaalpakketten",
    "📦 Writing the venue pack…": "📦 Zaalpakket schrijven…",
    "📥 Unpacking the venue pack…": "📥 Zaalpakket uitpakken…",
    "All files": "Alle bestanden",
    "📦 Venue pack cancelled — nothing was written.":
        "📦 Zaalpakket afgebroken — er is niets geschreven.",
    "📦 Venue pack saved to:\n"
    "%s":
        "📦 Zaalpakket opgeslagen in:\n"
        "%s",
    "%d track(s) included.": "%d nummer(s) meegenomen.",
    "⚠ %d track(s) were missing on disk and are not in the pack.":
        "⚠ %d nummer(s) ontbraken op de schijf en zitten niet in het pakket.",
    "⚠ %d track(s) of the pack were not unpacked: this PC cannot take their file names. They keep the path of the other PC.":
        "⚠ %d nummer(s) uit het pakket zijn niet uitgepakt: deze pc staat hun bestandsnamen niet toe. Ze houden het pad van de andere pc.",
    "This is no venue pack:": "Dit is geen zaalpakket:",
    "The pack carries %d music file(s).\n"
    "\n"
    "Yes: unpack them into a folder of this PC — the decks and the cartwall then play them from there.\n"
    "No: leave them in the pack — this PC has the music already (🧭 Fix paths finds it if it lives elsewhere).":
        "Het pakket bevat %d muziekbestand(en).\n"
        "\n"
        "Ja: uitpakken in een map op deze pc — de decks en de Cartwall spelen ze dan vanaf daar.\n"
        "Nee: in het pakket laten — deze pc heeft de muziek al (🧭 Paden herstellen vindt hem als hij ergens anders staat).",
    "Folder for the venue pack's music":
        "Map voor de muziek van het zaalpakket",
    "📥 Venue pack import cancelled.":
        "📥 Import van het zaalpakket afgebroken.",
    "The import did not run:": "De import is niet uitgevoerd:",
    "The venue pack takes over at the next start: settings, decks and cartwall are replaced then, and what they replace is kept in a before-venue-import folder.\n"
    "\n"
    "Anything you change before that is lost.\n"
    "\n"
    "Restart now?":
        "Het zaalpakket neemt het over bij de volgende start: dan worden instellingen, decks en Cartwall vervangen, en wat ze vervangen blijft bewaard in een map before-venue-import.\n"
        "\n"
        "Wat je daarvoor nog verandert, gaat verloren.\n"
        "\n"
        "Nu opnieuw starten?",
    "Play, skip, fade and fire pads from a phone's browser on this network — no app to install. The server's window shows the address, a QR code that logs the phone in, and the PIN.":
        "Afspelen, overslaan, uitfaden en pads afvuren vanuit de browser van een telefoon in dit netwerk — geen app te installeren. Het venster van de server toont het adres, een QR-code die de telefoon aanmeldt, en de pincode.",
    "📱  Start Server": "📱  Server starten",
    "📱  Stop Server": "📱  Server stoppen",
    "Stops the phone remote's server — connected phones lose the remote.":
        "Stopt de server van de telefoonbediening — verbonden telefoons verliezen de bediening.",
    "The phone remote's server is running — click to open or close its window.":
        "De server van de telefoonbediening draait — klik om zijn venster te openen of te sluiten.",
    "The hardware controller is connected — click for its window.":
        "De hardwarecontroller is verbonden — klik voor zijn venster.",
    "Starts the server and opens its window — stop it there again.\n"
    "\n"
    "Only phones on the same network get in, and only with the PIN;\n"
    "wrong PINs lock the phone out for a while.\n"
    "Windows may ask once whether the app may use the network —\n"
    "allow it for private networks.":
        "Start de server en opent zijn venster — daar stop je hem ook weer.\n"
        "\n"
        "Alleen telefoons in hetzelfde netwerk komen erin, en alleen met de pincode;\n"
        "verkeerde pincodes sluiten de telefoon een tijdje buiten.\n"
        "Windows vraagt misschien één keer of de app het netwerk mag gebruiken —\n"
        "sta het toe voor privénetwerken.",
    "New PIN": "Nieuwe pincode",
    "Make up a new PIN — phones that know the old one have to enter it again.":
        "Een nieuwe pincode bedenken — telefoons die de oude kennen, moeten hem opnieuw invoeren.",
    "📱 Remote":
        "📱 Afstandsbediening",
    "📱 The phone remote could not start: %s":
        "📱 De telefoonbediening kon niet starten: %s",
    "📱 Phone remote on — open %s on the phone, PIN %s":
        "📱 Telefoonbediening aan — open %s op de telefoon, pincode %s",
    "📱  Phone remote": "📱  Telefoonbediening",
    "Scan the code with the phone's camera — it opens the remote, logged in. Or type the address:":
        "Scan de code met de camera van de telefoon — die opent de bediening, al aangemeld. Of typ het adres:",
    "This PC is on more than one network. The first one is the way to\n"
    "the internet, usually the Wi-Fi the phone is on as well.":
        "Deze pc zit in meer dan één netwerk. Het eerste is de weg naar\n"
        "het internet, meestal de wifi waar de telefoon ook op zit.",
    "Opens the remote in this PC's browser — a quick test that the server answers.":
        "Opent de bediening in de browser van deze pc — een snelle test of de server antwoordt.",
    "Nothing turns up in the log when the phone tries? Then a firewall on this PC drops it: allow the program below for private networks (Windows Defender Firewall, or your security suite's own, e.g. Norton → Firewall → Program Control). The phone must be on the same Wi-Fi.%s":
        "Verschijnt er niets in de log als de telefoon het probeert? Dan gooit een firewall op deze pc het weg: sta het programma hieronder toe voor privénetwerken (Windows Defender Firewall, of die van je beveiligingspakket, bijv. Norton → Firewall → Programmabeheer). De telefoon moet op dezelfde wifi zitten.%s",
    "● Running — port %d": "● Draait — poort %d",
    "○ Stopped": "○ Gestopt",
    "■  Stop": "■  Stoppen",
    "▶  Start": "▶  Starten",
    "No network found — is this PC on the Wi-Fi?":
        "Geen netwerk gevonden — zit deze pc op de wifi?",
    "Press Start — the code to scan shows up here.":
        "Druk op Starten — dan verschijnt hier de code om te scannen.",
    "Connecting… the code to scan shows up as soon as guests can reach the page.":
        "Verbinden… de code om te scannen verschijnt zodra gasten de pagina kunnen bereiken.",
    "No QR code: the segno package is missing. Type the address instead.":
        "Geen QR-code: het pakket segno ontbreekt. Typ in plaats daarvan het adres.",
    "▶ Server started on port %(detail)s":
        "▶ Server gestart op poort %(detail)s",
    "■ Server stopped": "■ Server gestopt",
    "%(ip)s opened the page": "%(ip)s heeft de pagina geopend",
    "✔ %(ip)s logged in with the PIN":
        "✔ %(ip)s heeft zich aangemeld met de pincode",
    "✖ %(ip)s sent a wrong PIN": "✖ %(ip)s stuurde een verkeerde pincode",
    "⛔ %(ip)s locked out for %(detail)s s — too many wrong PINs":
        "⛔ %(ip)s %(detail)s s buitengesloten — te veel verkeerde pincodes",
    "⛔ New phones refused until a new PIN — too many wrong PINs from the network":
        "⛔ Nieuwe telefoons geweigerd tot een nieuwe pincode — te veel verkeerde pincodes uit het netwerk",
    "⛔ %(ip)s refused — not on the local network":
        "⛔ %(ip)s geweigerd — niet in het lokale netwerk",
    "⚠ Could not start: %(detail)s": "⚠ Kon niet starten: %(detail)s",
    "DanceSport Player remote": "DanceSport Player-bediening",
    "Connect": "Verbinden",
    "Wrong PIN": "Verkeerde pincode",
    "Too many wrong PINs — wait, or ask the desk for a new PIN":
        "Te veel verkeerde pincodes — wacht of vraag de tafel om een nieuwe pincode",
    "No connection to the desk": "Geen verbinding met de tafel",
    "Nothing is playing": "Er speelt niets",
    "Play \"%s\" now? The playing title fades out.":
        "\"%s\" nu spelen? De lopende titel faadt uit.",
    "Stop all pads": "Alle pads stoppen",
    "Next": "Volgende",
    "Fade & hold": "Uitfaden & vasthouden",
    "Announce next dance": "Volgende dans aankondigen",
    "Crossfade": "Overvloeien",
    "Manual": "Handmatig",
    "Menus, buttons and dialogs are in Spanish. Dances and rounds keep their international English names; track names and anything read from your files stay as they are.":
        "Menu's, knoppen en dialogen in het Spaans. Dansen en rondes houden hun internationale Engelse namen; titels en alles wat uit je bestanden wordt gelezen blijven zoals ze zijn.",
    "Menus, buttons and dialogs are in Dutch. Dances and rounds keep their international English names; track names and anything read from your files stay as they are.":
        "Menu's, knoppen en dialogen in het Nederlands. Dansen en rondes houden hun internationale Engelse namen; titels en alles wat uit je bestanden wordt gelezen blijven zoals ze zijn.",
    "Menus, buttons and dialogs are in Russian. Dances and rounds keep their international English names; track names and anything read from your files stay as they are.":
        "Menu's, knoppen en dialogen in het Russisch. Dansen en rondes houden hun internationale Engelse namen; titels en alles wat uit je bestanden wordt gelezen blijven zoals ze zijn.",
    'Play, skip, fade, set the volume and fire cartwall pads from a USB MIDI controller (e.g. Korg nanoKONTROL2) or a HID one (e.g. a Traktor controller in its native mode). Pick the device, load a profile or click Learn and press the button that should do it.':
        'Afspelen, overslaan, uitfaden, het volume instellen en cartwall-pads afvuren vanaf een USB-MIDI-controller (bijv. Korg nanoKONTROL2) of een HID-controller (bijv. een Traktor-controller in zijn eigen modus). Kies het apparaat, laad een profiel of klik op Aanleren en druk op de knop die het moet doen.',
    '— none —':
        '— geen —',
    'Device:':
        'Apparaat:',
    'Look for devices again':
        'Opnieuw naar apparaten zoeken',
    'Show all HID devices, not only DJ controllers':
        'Alle HID-apparaten tonen, niet alleen DJ-controllers',
    '📂  Load profile…':
        '📂  Profiel laden…',
    '💾  Save profile…':
        '💾  Profiel opslaan…',
    'Control':
        'Bedieningselement',
    'Learn':
        'Aanleren',
    'Unbind this action':
        'Toewijzing verwijderen',
    '%s — not plugged in':
        '%s — niet aangesloten',
    '● Connected — %s':
        '● Verbonden — %s',
    '○ Not connected — %s':
        '○ Niet verbonden — %s',
    'No controller chosen.':
        'Geen controller gekozen.',
    'Profile: %s':
        'Profiel: %s',
    'own':
        'eigen',
    'Press or move a control…':
        'Druk op of beweeg een element…',
    'on the fader — %s':
        'via de fader — %s',
    'Load controller profile':
        'Controllerprofiel laden',
    'Controller profiles (*.json)':
        'Controllerprofielen (*.json)',
    'This file is not a controller profile:\n%s':
        'Dit bestand is geen controllerprofiel:\n%s',
    'Save controller profile':
        'Controllerprofiel opslaan',
    'Could not save the profile:\n%s':
        'Kon het profiel niet opslaan:\n%s',
    'not bound':
        'niet toegewezen',
    'Last: %(control)s = %(value)d%% → %(action)s':
        'Laatst: %(control)s = %(value)d%% → %(action)s',
    '🎛  Cartwall pad %d':
        '🎛  Cartwall-pad %d',
    '⏯  Play / pause':
        '⏯  Afspelen / pauze',
    '⏭  Next title':
        '⏭  Volgende titel',
    '⏮  Previous title':
        '⏮  Vorige titel',
    '⇤  Back to the start (0:00)':
        '⇤  Terug naar het begin (0:00)',
    '⏪  Back 10 s':
        '⏪  10 s terug',
    '⏩  Forward 10 s':
        '⏩  10 s vooruit',
    '🔁  Repeat this title on / off':
        '🔁  Dit nummer herhalen aan / uit',
    '🔉↓  Fade out now':
        '🔉↓  Nu uitfaden',
    '🛑  Fade out and hold':
        '🛑  Uitfaden en vasthouden',
    '☕  Fade out, then the pause music':
        '☕  Uitfaden, dan de pauzemuziek',
    '🔀  Crossfade into the next title now':
        '🔀  Nu overvloeien naar de volgende titel',
    '⏱➕  Extend the pause':
        '⏱➕  Pauze verlengen',
    '⏭/✋  Auto-advance / manual':
        '⏭/✋  Automatisch door / handmatig',
    '⏱  Play length shorter':
        '⏱  Speelduur korter',
    '⏱  Play length longer':
        '⏱  Speelduur langer',
    '🛋  Relaxed on / off':
        '🛋  Gemütlich aan / uit',
    '🔉  Duck, mute, back to full':
        '🔉  Dempen, stil, weer vol',
    '🔈  Announce the next dance on / off':
        '🔈  Volgende dans aankondigen aan / uit',
    '🔊  Music volume (fader or knob)':
        '🔊  Muziekvolume (fader of draaiknop)',
    '⏹  Stop all pads':
        '⏹  Alle pads stoppen',
    '⏹  Stop all music at once, without a fade':
        '⏹  Alle muziek meteen stoppen, zonder uitfaden',
    'Play, skip, fade, set the volume and fire cartwall pads from a USB MIDI or HID controller — a profile for the Korg nanoKONTROL2 is built in, any other is learned by pressing its buttons.':
        'Afspelen, overslaan, uitfaden, het volume instellen en cartwall-pads afvuren vanaf een USB-MIDI- of HID-controller — een profiel voor de Korg nanoKONTROL2 is ingebouwd, elke andere leer je aan door op zijn knoppen te drukken.',
    '🎛  Set up…':
        '🎛  Instellen…',
    # 🤸 the practice panel's own name
    "Practice": "Oefenen",
    "Practice / Party": "Oefenen / Feest",
    "🤸  Practice / Party": "🤸  Oefenen / Feest",
    "🤸  Practice / Party ▾": "🤸  Oefenen / Feest ▾",
    "Tempo from the file name": "Tempo uit de bestandsnaam",
    "Tempo from the BPM tag (%s bpm)": "Tempo uit de BPM-tag (%s bpm)",
    "Tempo from the title tag": "Tempo uit de titeltag",
    "🔈  Sound outputs":
        "🔈  Audio-uitgangen",
    "%s %s is not connected — it plays on the system default.":
        "%s %s is niet aangesloten — het speelt op de systeemstandaard.",
    "🎧 Pre-listen is on the music's own output — every preview is refused.":
        "🎧 Voorbeluisteren staat op de uitgang van de muziek — elk voorbeluisteren wordt geweigerd.",
    "🎧 Pre-listen is on the same output as the music — the hall hears every preview.":
        "🎧 Voorbeluisteren staat op dezelfde uitgang als de muziek — de zaal hoort elk voorbeluisteren.",
    "Every chosen output is plugged in.":
        "Elke gekozen uitgang is aangesloten.",
    "%s is connected.":
        "%s is verbonden.",
    "%s is not connected — plug it in if tonight needs it.":
        "%s is niet verbonden — sluit hem aan als vanavond hem nodig heeft.",
    "☀  Screen and sleep":
        "☀  Scherm en slaapstand",
    "While music plays or the presenter screen is up, the screen, the beamer and the computer stay awake.":
        "Zolang er muziek speelt of het presentatiescherm open is, blijven het scherm, de beamer en de computer wakker.",
    "☀ Keep the screen awake is off — an hour nobody touches the desk blanks the screen and the beamer, and may put the computer to sleep.":
        "☀ Het scherm wakker houden staat uit — een uur zonder iemand aan de tafel maakt het scherm en de beamer zwart, en kan de computer in slaap brengen.",
    "🧒  Kids' rounds":
        "🧒  Kinderrondes",
    "No title in the kids' rounds is flagged as not for kids.":
        "Geen titel in de kinderrondes is gemarkeerd als niet geschikt voor kinderen.",
    "%d titles not for kids: %s":
        "%d titels niet geschikt voor kinderen: %s",
    "%d titles maybe not for kids: %s":
        "%d titels misschien niet geschikt voor kinderen: %s",
    "%d of %d titles have no transcript — run 📝 Analyze lyrics.":
        "%d van %d titels hebben geen transcriptie — start 📝 Songtekst analyseren.",
    "🔋  Power":
        "🔋  Stroom",
    "🔌 On mains power":
        "🔌 Op netstroom",
    "🔋 On battery: plug in the charger":
        "🔋 Op de accu: sluit de oplader aan",
    "🔋 On battery, %d %%: plug in the charger":
        "🔋 Op de accu, %d %%: sluit de oplader aan",
    "🔴  Not ready — a sound output is not connected.":
        "🔴  Niet klaar — een audio-uitgang is niet aangesloten.",
    "⚙  Choose outputs…":
        "⚙  Uitgangen kiezen…",
    "🎛  Open the controller…":
        "🎛  De controller openen…",
    "☀  Keep it awake":
        "☀  Wakker houden",
    "🔀  Crossfade:":
        "🔀  Overvloeien:",
    "crossfade → %s s":
        "overvloeien → %s s",
    "crossfade → off":
        "overvloeien → uit",
    "🔀 The last %s s of a title and the first %s s of the next play together:\nred the one going out, green the one coming in.":
        "🔀 De laatste %s s van een nummer en de eerste %s s van het volgende spelen samen:\nrood het vertrekkende, groen het komende.",
    "🔀 No crossfade: one title ends, then the next starts.":
        "🔀 Geen overvloeien: het ene nummer stopt, dan begint het volgende.",
    "The next title comes in under the end of the\nlast one — only where the list walks on with\nno pause. Off: one ends, the next starts.":
        "Het volgende nummer komt binnen onder het einde van\nhet vorige — alleen waar de lijst zonder pauze\ndoorloopt. Uit: het ene stopt, het volgende begint.",
    "The last seconds of a title and the first of the next play\ntogether: the old one fades out while the new one fades in,\nso the floor never hears a gap. Only where the list walks on\nby itself with no pause — a heat keeps its gap. Not after a\n🏁 round, a 🔁 title or a 🐂 Paso Doble run to its highlight.\n\nOff: one title ends, then the next starts. Every playlist\nkeeps its own answer.":
        "De laatste seconden van een nummer en de eerste van het volgende\nspelen samen: het oude fadet uit terwijl het nieuwe infadet,\nzodat de vloer nooit een gat hoort. Alleen waar de lijst vanzelf\nzonder pauze doorloopt — een wedstrijdronde houdt haar gat.\nNiet na een 🏁 ronde, een 🔁 nummer of een 🐂 Paso Doble tot zijn hoogtepunt.\n\nUit: het ene nummer stopt, dan begint het volgende. Elke\nplaylist houdt haar eigen antwoord.",
    "How long the two titles play together — half-second steps":
        "Hoe lang de twee nummers samen spelen — in halve seconden",
    "crossfade curve → %s":
        "overvloeicurve → %s",
    "equal power":
        "gelijk vermogen",
    "linear":
        "lineair",
    "S-curve":
        "S-vormig",
    "🔀 Equal power: the two titles add up to one steady level\nall the way across — right for two unrelated songs.":
        "🔀 Gelijk vermogen: de twee nummers geven samen één gelijkmatig\nniveau over de hele overgang — goed voor twee verschillende songs.",
    "🔀 Linear: two straight lines, the way a plain mixer fader\ndoes it — a little quieter in the middle.":
        "🔀 Lineair: twee rechte lijnen, zoals een eenvoudige mengpaneelfader\nhet doet — in het midden iets zachter.",
    "🔀 S-curve: steady like equal power, but slow off both ends —\nthe new title is barely there at first, the old one lingers.":
        "🔀 S-curve: gelijkmatig zoals gelijk vermogen, maar traag aan beide kanten —\nhet nieuwe nummer is eerst nauwelijks te horen, het oude blijft even hangen.",
    # ── 📨 Guest requests ──
    "📨  Guest requests":
        "📨  Verzoekjes van gasten",
    "📨  Guest requests…":
        "📨  Verzoekjes van gasten…",
    "Guests search the library on their phones and ask for a title, or\nleave a few words — it lands in an inbox, and you put it on the\nwishlist or dismiss it. Nothing a guest sends is played on its own.":
        "Gasten zoeken op hun telefoon in de bibliotheek en vragen een titel aan, of\nlaten een paar woorden achter — dat komt in een inbox, en jij zet het op de\nwensenlijst of laat het vallen. Niets wat een gast stuurt, speelt vanzelf.",
    "Guests scan the code with their phone's camera — it opens the request page. Or show them the address:":
        "Gasten scannen de code met de camera van hun telefoon — die opent de verzoekpagina. Of laat ze het adres zien:",
    "This PC is on more than one network. The first one is the way to\nthe internet, usually the Wi-Fi the guests are on as well.":
        "Deze pc zit op meer dan één netwerk. Het eerste is de weg naar\ninternet, meestal de wifi waar de gasten ook op zitten.",
    "Opens the request page in this PC's browser — a quick test that the server answers.":
        "Opent de verzoekpagina in de browser van deze pc — een snelle test of de server antwoordt.",
    "New code":
        "Nieuwe code",
    "Make up a new event code — older links and photos of the QR code stop working.":
        "Een nieuwe evenementcode bedenken — oudere links en foto's van de QR-code werken dan niet meer.",
    "⭐  To wishlist":
        "⭐  Naar de wensenlijst",
    "Put the requested title on the first ⭐ wishlist.":
        "De aangevraagde titel op de eerste ⭐ wensenlijst zetten.",
    "✕  Dismiss":
        "✕  Laten vallen",
    "Take the request out of the inbox. The guest who asked reads the\nreason picked under \"Your requests\".":
        "Het verzoek uit de inbox halen. Wie het vroeg, leest de gekozen\nreden onder ‘Jouw verzoeken’.",
    "Other…":
        "Andere reden…",
    "No reason":
        "Geen reden",
    "Dismiss":
        "Laten vallen",
    "What the guest reads:":
        "Dit leest de gast:",
    "Not suitable for this event":
        "Past niet bij dit evenement",
    "Wrong dance or tempo for now":
        "Nu de verkeerde dans of het verkeerde tempo",
    "Already played tonight":
        "Vanavond al gedraaid",
    "Not in the library":
        "Niet in de bibliotheek",
    "○ Closed":
        "○ Gesloten",
    "● Open — port %d":
        "● Open — poort %d",
    "Event code: %s":
        "Evenementcode: %s",
    "▶ Guest requests open on port %(detail)s":
        "▶ Verzoekjes open op poort %(detail)s",
    "■ Guest requests closed":
        "■ Verzoekjes gesloten",
    "📨 %(ip)s asks for %(detail)s":
        "📨 %(ip)s vraagt %(detail)s aan",
    "📨 %(ip)s wishes: %(detail)s":
        "📨 %(ip)s wenst: %(detail)s",
    "✖ %(ip)s came with an old code":
        "✖ %(ip)s kwam met een oude code",
    "⛔ %(ip)s sent too many requests":
        "⛔ %(ip)s stuurde te veel verzoeken",
    "Guest requests — click to open or close the inbox.":
        "Verzoekjes van gasten — klik om de inbox te openen of te sluiten.",
    "⭐ On the wishlist: %s":
        "⭐ Op de wensenlijst: %s",
    "⭐ Already on the wishlist: %s":
        "⭐ Staat al op de wensenlijst: %s",
    "📨 Guest request: %s": "📨 Verzoek van een gast: %s",
    "📨 Guest wish: %s": "📨 Wens van een gast: %s",
    "📨 Guest requests could not start: %s":
        "📨 Verzoekjes konden niet starten: %s",
    "Song requests":
        "Verzoekjes",
    "Now playing":
        "Nu speelt",
    "Request a song":
        "Nummer aanvragen",
    "Up next":
        "Hierna",
    "Nothing lined up yet":
        "Nog niets gepland",
    "Search a title or artist":
        "Zoek een titel of artiest",
    "Loading the titles…":
        "De titels worden geladen…",
    "No matching title — write it as a wish below":
        "Geen passende titel — schrijf hem hieronder als wens",
    "Request":
        "Aanvragen",
    "Not in the list? Write your wish:":
        "Staat hij er niet bij? Schrijf je wens:",
    "Send":
        "Versturen",
    "Thank you — the DJ has your request":
        "Bedankt — de dj heeft je verzoek",
    "That was a lot of requests — please wait a few minutes":
        "Dat waren veel verzoeken — wacht een paar minuten",
    "Requests are closed right now":
        "Verzoekjes zijn nu gesloten",
    "This link is out of date — scan the current QR code":
        "Deze link is verouderd — scan de huidige QR-code",
    "No connection to the DJ — try again in a moment":
        "Geen verbinding met de dj — probeer het zo opnieuw",
    "Guests must be on the same Wi-Fi as this PC — or on its hotspot.":
        "Gasten moeten op dezelfde wifi zitten als deze pc — of op zijn hotspot.",
    "Nothing turns up in the log when a phone on the Wi-Fi tries? Then a firewall on this PC drops it: allow the program below for private networks.%s":
        "Verschijnt er niets in het logboek als een telefoon op de wifi het probeert? Dan houdt een firewall op deze pc het tegen: sta het programma hieronder toe voor privénetwerken.%s",
    "The https address works on mobile data too, and on any Wi-Fi. It is new on every start — show the fresh QR code.":
        "Het https-adres werkt ook via mobiele data en op elke wifi. Het is bij elke start nieuw — laat de verse QR-code zien.",
    "Guests reach the page:":
        "Gasten bereiken de pagina:",
    "Wi-Fi only":
        "Alleen wifi",
    "Wi-Fi and mobile data (Cloudflare tunnel)":
        "Wifi en mobiele data (Cloudflare-tunnel)",
    "Wi-Fi only: guests must be on the same Wi-Fi as this PC, or on its hotspot.\nCloudflare tunnel: a public https address leads to this PC as well —\nno account and no router setup; it changes with every start.\nNeeds the free cloudflared program (asked for on the first start).":
        "Alleen wifi: gasten moeten op dezelfde wifi zitten als deze pc, of op zijn hotspot.\nCloudflare-tunnel: een openbaar https-adres leidt ook naar deze pc —\ngeen account en geen routerinstellingen; het verandert bij elke start.\nHeeft het gratis programma cloudflared nodig (gevraagd bij de eerste start).",
    "The tunnel needs Cloudflare's free cloudflared program (about 55 MB). Download it now from Cloudflare's releases on GitHub?\n\nIt goes to: %s":
        "De tunnel heeft het gratis programma cloudflared van Cloudflare nodig (ongeveer 55 MB). Nu downloaden van de releases van Cloudflare op GitHub?\n\nHet komt in: %s",
    "Then download cloudflared yourself from\n%s\nand put it next to the program, as %s in:\n%s\n\nUntil then choose Wi-Fi only.":
        "Download cloudflared dan zelf van\n%s\nen zet het naast het programma, als %s in:\n%s\n\nKies tot dan „Alleen wifi”.",
    "Downloading cloudflared…":
        "cloudflared wordt gedownload…",
    "Download it yourself instead from <a href=\"%s\">Cloudflare's releases on GitHub</a>:":
        "Download het in plaats daarvan zelf van <a href=\"%s\">de releases van Cloudflare op GitHub</a>:",
    "Take <b>%s</b>, double-click it to unpack it, and put the <b>cloudflared</b> inside into:":
        "Neem <b>%s</b>, dubbelklik om het uit te pakken en zet de <b>cloudflared</b> daarin in:",
    "Take <b>%s</b> and save it as <b>%s</b> in:":
        "Neem <b>%s</b> en sla het op als <b>%s</b> in:",
    "Then make it runnable: <code>chmod +x %s</code>":
        "Maak het daarna uitvoerbaar: <code>chmod +x %s</code>",
    "Or, with Homebrew: <code>brew install cloudflared</code>":
        "Of met Homebrew: <code>brew install cloudflared</code>",
    "Then start again. Until then choose Wi-Fi only.":
        "Start daarna opnieuw. Kies tot dan „Alleen wifi”.",
    "The download failed: %s":
        "Het downloaden is mislukt: %s",
    "● Open — port %d, waiting for Cloudflare…":
        "● Open — poort %d, wacht op Cloudflare…",
    "🌐 Connecting to Cloudflare…":
        "🌐 Verbinden met Cloudflare…",
    "🌐 Public address: %(detail)s":
        "🌐 Openbaar adres: %(detail)s",
    "⚠ The tunnel ended (exit code %(detail)s) — guests on mobile data are cut off":
        "⚠ De tunnel is gestopt (exitcode %(detail)s) — gasten op mobiele data zijn afgesneden",
    "⚠ cloudflared not found — guests reach the page on the Wi-Fi only":
        "⚠ cloudflared niet gevonden — gasten bereiken de pagina alleen via wifi",
    "⚠ The tunnel could not start: %(detail)s":
        "⚠ De tunnel kon niet starten: %(detail)s",
    "The phone reaches the desk:":
        "De telefoon bereikt de desk:",
    "Wi-Fi only: the phone must be on the same Wi-Fi as this PC, or on its hotspot.\nCloudflare tunnel: a public https address leads to this PC as well —\nno account and no router setup; it changes with every start, and\nthe PIN grows to 8 digits. Needs the free cloudflared program.":
        "Alleen wifi: de telefoon moet op dezelfde wifi zitten als deze pc, of op zijn hotspot.\nCloudflare-tunnel: een openbaar https-adres leidt ook naar deze pc —\ngeen account en geen routerinstellingen; het verandert bij elke start, en\nde pincode groeit naar 8 cijfers. Heeft het gratis programma cloudflared nodig.",
    "The https address works on mobile data too, and on any Wi-Fi. It is new on every start — scan the fresh QR code. Whoever has the address still needs the PIN.":
        "Het https-adres werkt ook met mobiele data en op elke wifi. Het is bij elke start nieuw — scan de verse QR-code. Wie het adres heeft, heeft nog steeds de pincode nodig.",
    "On Wi-Fi the PIN travels unencrypted: anyone on the same network can read it. On a network you do not trust, use the Cloudflare tunnel.":
        "Op wifi gaat de pincode onversleuteld over de lijn: iedereen op hetzelfde netwerk kan hem meelezen. Gebruik op een netwerk dat je niet vertrouwt de Cloudflare-tunnel.",
    "● Running — port %d, waiting for Cloudflare…":
        "● Actief — poort %d, wacht op Cloudflare…",
    "Connecting… the code to scan shows up as soon as the phone can reach the desk.":
        "Verbinden… de code om te scannen verschijnt zodra de telefoon de desk kan bereiken.",
    "⚠ The tunnel ended (exit code %(detail)s) — the phone reaches the desk on the Wi-Fi only":
        "⚠ De tunnel is gestopt (afsluitcode %(detail)s) — de telefoon bereikt de desk alleen via wifi",
    "⚠ cloudflared not found — the phone reaches the desk on the Wi-Fi only":
        "⚠ cloudflared niet gevonden — de telefoon bereikt de desk alleen via wifi",
    "Song request?":
        "Verzoeknummer?",
    "🖥  Show the QR code on the presenter screen":
        "🖥  De QR-code op het presentatiescherm tonen",
    "While guest requests are open, the presenter screen shows the code in\nits corner — guests scan it from the floor.":
        "Zolang verzoeken open zijn, toont het presentatiescherm de code in\nde hoek — gasten scannen hem vanaf de dansvloer.",
    "🎉  Put requested titles into the party list by themselves":
        "🎉  Gevraagde nummers vanzelf in de feestlijst zetten",
    "A requested title takes the place of a planned title of its dance in the\nnext round that has one (a social dance: the next social round), one\nrequest per round, guests in turn. ↶ Undo takes it back.\nEach guest's phone can ask for %d titles; New code or ↺ Reset counts\nstarts again. One network address gets three phones' worth at most,\nwith the tunnel thirty.\nWishes in words, and titles the list has no place for, stay in the inbox.":
        "Een gevraagd nummer neemt de plaats in van een gepland nummer van zijn dans\nin de volgende ronde met die dans (een socialdans: de volgende socialronde),\néén verzoek per ronde, de gasten om de beurt. ↶ Ongedaan maken draait het terug.\nDe telefoon van elke gast kan %d nummers vragen; ‘Nieuwe code’ of ↺ ‘Tellers resetten’\nbegint opnieuw. Eén netwerkadres krijgt hooguit wat drie telefoons krijgen,\nmet de tunnel wat dertig krijgen.\nWensen in woorden en nummers waarvoor de lijst geen plek heeft, blijven in de inbox.",
    "Set aside for guest requests": "Opzijgezet voor verzoeken van gasten",
    "🎉 Guest request into the party list: %s":
        "🎉 Verzoek van een gast in de feestlijst: %s",
    "⛔ %(ip)s asked for more titles than one guest may tonight":
        "⛔ %(ip)s vroeg meer nummers dan één gast vanavond mag",
    "↺  Reset counts":
        "↺  Tellers resetten",
    "Every guest may ask for titles again — the code stays, so the QR code\nand its photos keep working.":
        "Elke gast mag weer nummers vragen — de code blijft, dus de QR-code\nen foto's ervan blijven werken.",
    "↺ Every guest's count starts again":
        "↺ De telling van elke gast begint opnieuw",
    "🎉 %(detail)s — into the party list":
        "🎉 %(detail)s — in de feestlijst gezet",
    "🎉 %(detail)s — in the party list already":
        "🎉 %(detail)s — staat al in de feestlijst",
    "🎉 %(detail)s — waits for a free round":
        "🎉 %(detail)s — wacht op een vrije ronde",
    "That is all the songs one guest can request tonight":
        "Meer nummers kan één gast vanavond niet vragen",
    "Your requests":
        "Jouw verzoeken",
    "Your name (optional) — the DJ sees it with your requests":
        "Je naam (optioneel) — de DJ ziet hem bij je verzoeken",
    "Coming up in about {n} songs":
        "Komt over ongeveer {n} nummers",
    "Already planned — in about {n} songs":
        "Al gepland — over ongeveer {n} nummers",
    "Waiting for a free spot":
        "Wacht op een vrije plek",
    "Sent to the DJ":
        "Naar de DJ gestuurd",
    "Show more ({n} left)":
        "Meer tonen (nog {n})",
    "You have requested {n} titles tonight, the most one phone can. A wish written below still reaches the DJ.":
        "Je hebt vanavond al {n} nummers aangevraagd, meer kan niet per telefoon. Een wens die je hieronder schrijft, komt nog wel bij de DJ.",
    "The phones on this network have used their titles for tonight ({n} each). A wish written below still reaches the DJ.":
        "De telefoons op dit netwerk hebben hun nummers voor vanavond opgebruikt ({n} per telefoon). Een wens die je hieronder schrijft, komt nog wel bij de DJ.",
    "Take back":
        "Terugnemen",
    "Taken back":
        "Teruggenomen",
    "Too late — the DJ has placed or answered it already":
        "Te laat — de DJ heeft hem al ingepland of beantwoord",
    "↩ %(ip)s took back %(detail)s":
        "↩ %(ip)s neemt %(detail)s terug",
    "With the DJ":
        "Bij de DJ",
    "On the DJ's wishlist":
        "Op de wensenlijst van de DJ",
    "On the DJ's playlist":
        "In de playlist van de DJ",
    "On the DJ's playlist — in about {n} songs":
        "In de playlist van de DJ — over ongeveer {n} nummers",
    "Not this time":
        "Deze keer niet",
    "Playing now":
        "Speelt nu",
    "Played":
        "Gespeeld",
    "refused":
        "geweigerd",
    "Music folder":
        "Muziekmap",
    "Where is your dance music?":
        "Waar staat je dansmuziek?",
    "Use this folder":
        "Deze map gebruiken",
    "Choose another folder…":
        "Andere map kiezen…",
    "Every start reads the MP3 files in this folder and in all\n"
    "folders below it. The first start reads each file once,\n"
    "which takes long on a whole drive or an external disk,\n"
    "so pick the folder that holds your dance music.\n\n"
    "Found: %s\n\n"
    "You can change it at any time under ⚙ Settings → 📚 Library.":
        "Elke start leest de MP3-bestanden in deze map en in alle\n"
        "mappen daaronder. De eerste start leest elk bestand één keer,\n"
        "wat lang duurt op een hele schijf of een externe schijf,\n"
        "dus kies de map met je dansmuziek.\n\n"
        "Gevonden: %s\n\n"
        "Je kunt dit altijd wijzigen onder ⚙ Instellingen → 📚 Bibliotheek.",
    "Name the folder for the bundle on “%s”:":
        "Naam van de map voor het pakket op ‘%s’:",
    "Make a folder named after the tournament in “%s”?":
        "Een map met de naam van het toernooi maken in ‘%s’?",
    "📁  Create folder":
        "📁  Map maken",
    "Straight into “%s”":
        "Rechtstreeks in ‘%s’",
    "📦 Venue pack: this desk for another PC…":
        "📦 Zaalpakket: deze tafel voor een andere pc…",
    "⭐ Include wishlists (%d)":
        "⭐ Wensenlijsten meenemen (%d)",
    "Each ⭐ wishlist with titles in it gets its own numbered\n"
    "folder in the bundle, beside the playlists.":
        "Elke ⭐ wensenlijst met nummers krijgt een eigen genummerde\n"
        "map in het pakket, naast de afspeellijsten.",
    "One file with the settings, every deck and wishlist and the\n"
    "cartwall, the music they use if you want: the same as\n"
    "⚙ Settings → 📦 Venue pack → Export venue pack….":
        "Eén bestand met de instellingen, elk deck en elke wensenlijst en de\n"
        "Cartwall, als je wilt met de muziek die ze gebruiken: hetzelfde als\n"
        "⚙ Instellingen → 📦 Zaalpakket → Zaalpakket exporteren….",
    "📚 Listing the library folder…":
        "📚 Muziekmap wordt gelezen…",
    "📚 Library: %s / %s files":
        "📚 Bibliotheek: %s / %s bestanden",
    "📚 The library is still loading — this works once it is done.":
        "📚 De bibliotheek laadt nog — dit werkt zodra ze klaar is.",
    "🎯  Focus playlist 1":
        "🎯  Afspeellijst 1 focussen",
    "🎯  Focus playlist 2":
        "🎯  Afspeellijst 2 focussen",
    "🎯  Focus playlist 3":
        "🎯  Afspeellijst 3 focussen",
    "🎯  Focus playlist 4":
        "🎯  Afspeellijst 4 focussen",
    "🎯  Focus playlist 5":
        "🎯  Afspeellijst 5 focussen",
    "🎯  Focus playlist 6":
        "🎯  Afspeellijst 6 focussen",
    "🎯  Focus playlist 7":
        "🎯  Afspeellijst 7 focussen",
    "🎯  Focus playlist 8":
        "🎯  Afspeellijst 8 focussen",
    "🎯  Focus wishlist 1":
        "🎯  Wensenlijst 1 focussen",
    "🎯  Focus wishlist 2":
        "🎯  Wensenlijst 2 focussen",
    "🎯  Focus wishlist 3":
        "🎯  Wensenlijst 3 focussen",
    "🎯  Focus wishlist 4":
        "🎯  Wensenlijst 4 focussen",
    "📚  Focus the library":
        "📚  Bibliotheek focussen",
    "🔄  Browse the list (endless knob)":
        "🔄  Door de lijst bladeren (eindeloze draaiknop)",
    "🔄  Browse the cartwall pads (endless knob)":
        "🔄  Door de cartwall-pads bladeren (eindeloze draaiknop)",
    "◀  Previous cartwall pad":
        "◀  Vorige cartwall-pad",
    "▶  Next cartwall pad":
        "▶  Volgende cartwall-pad",
    "▶  Play the cartwall pad under the cursor":
        "▶  Cartwall-pad onder de cursor afspelen",
    "Ctrl + Alt + Return":
        "Ctrl + Alt + Enter",
    "⬆  Browse up":
        "⬆  Omhoog bladeren",
    "⬇  Browse down":
        "⬇  Omlaag bladeren",
    "▶  Play the selected title":
        "▶  Geselecteerde titel afspelen",
    "➕  Selected title to the playlist":
        "➕  Geselecteerde titel naar de afspeellijst",
    "⭐  Selected title to the wishlist":
        "⭐  Geselecteerde titel naar de wensenlijst",
    "➕  This playlist takes a title only dragged onto a slot.":
        "➕  Deze afspeellijst neemt een titel alleen op een plek gesleept.",
    "Warm-up list: swap the two selected titles of one dance":
        "Warming-uplijst: de twee geselecteerde titels van één dans omwisselen",
    "Play / stop the selected song — in Playing mode also in the list playing, where Space pauses the player":
        "Het gekozen nummer afspelen / stoppen — in de afspeelmodus ook in de lijst die speelt, waar Spatie de speler pauzeert",
    "⏸ Library scan paused: %s / %s files":
        "⏸ Bibliotheekscan gepauzeerd: %s / %s bestanden",
    "⏹ Stopping the library scan…":
        "⏹ Bibliotheekscan wordt gestopt…",
    "Pause the library scan":
        "Bibliotheekscan pauzeren",
    "Go on with the library scan":
        "Bibliotheekscan hervatten",
    "Stop the library scan and use the titles read so far; the next start scans the rest":
        "Bibliotheekscan stoppen en de tot nu toe gelezen nummers gebruiken; de volgende start scant de rest",
    "⭐ Favorites":
        "⭐ Favorieten",
    "🌐 Whole library":
        "🌐 Hele bibliotheek",
    "⏳ Whole library…":
        "⏳ Hele bibliotheek…",
    "The whole library is still loading in the background.\nIt is listed here when it is there; keep working meanwhile.":
        "De hele bibliotheek wordt nog op de achtergrond geladen.\nHij verschijnt hier zodra hij er is; werk intussen gewoon verder.",
    "🌐 The whole library is still loading — it is listed when it is there.":
        "🌐 De hele bibliotheek wordt nog geladen — hij verschijnt zodra hij er is.",
    "🌐 Loading the whole library…":
        "🌐 De hele bibliotheek wordt geladen…",
    "🌐 Listing the whole library: %s / %s titles":
        "🌐 De hele bibliotheek wordt opgesomd: %s / %s titels",
    "📚 Listing the library: %s / %s titles":
        "📚 De bibliotheek wordt opgesomd: %s / %s titels",
    "Listing the whole music repository.\nClick to go back to the favorites library.":
        "Toont de hele muziekcollectie.\nKlik om terug te gaan naar de favorietenbibliotheek.",
    "Listing the favorites library.\nClick to list the whole music repository instead.":
        "Toont de favorietenbibliotheek.\nKlik om in plaats daarvan de hele muziekcollectie te tonen.",
    '🔄  Scan repository for new titles':
        '🔄  Muziekverzameling op nieuwe titels scannen',
    'Walk the whole music repository folder and read the tags of new and\nchanged files, so 🌐 Whole library in the library pane and the global\nsearch know every title. No audio analysis; the scan runs in the\nbackground, its progress in the status bar.':
        'De hele map van de muziekverzameling doorlopen en de tags van nieuwe en\ngewijzigde bestanden lezen, zodat 🌐 Hele bibliotheek in het bibliotheekpaneel\nen de globale zoekfunctie elke titel kennen. Geen audio-analyse; de scan\nloopt op de achtergrond, de voortgang in de statusbalk.',
    'Scan the whole music repository again for new and changed titles.\nReads the tags only, no audio analysis; the progress shows in the\nstatus bar.':
        'De hele muziekverzameling opnieuw scannen op nieuwe en gewijzigde titels.\nLeest alleen de tags, geen audio-analyse; de voortgang staat in de\nstatusbalk.',
    '🌐 Repository: %s / %s files':
        '🌐 Muziekverzameling: %s / %s bestanden',
    'Go on with the repository scan':
        'Doorgaan met de scan van de muziekverzameling',
    'Pause the repository scan':
        'Scan van de muziekverzameling pauzeren',
    'Stop the repository scan and use the titles read so far; the next scan reads the rest':
        'Scan van de muziekverzameling stoppen en de tot nu toe gelezen titels gebruiken; de volgende scan leest de rest',
    '⏹ Stopping the repository scan…':
        '⏹ Scan van de muziekverzameling wordt gestopt…',
    '⏸ Repository scan paused: %s / %s files':
        '⏸ Scan van de muziekverzameling gepauzeerd: %s / %s bestanden',
    '🌐 Listing the repository folder…':
        '🌐 Map van de muziekverzameling wordt opgesomd…',
    '🌐 The repository is being scanned already.':
        '🌐 De muziekverzameling wordt al gescand.',
    'Scan repository':
        'Muziekverzameling scannen',
    'Another task (a library scan or an analysis) is writing to the database. Let it finish, then try again.':
        'Een andere taak (een bibliotheekscan of een analyse) schrijft naar de database. Laat die eerst klaar zijn en probeer het dan opnieuw.',
    "The Paso Doble pick for %s in ⚙ Settings → 🎛 Playsets\n(played in full reads as the 3rd highlight). A change here\nholds for this list only.":
        "De Paso Doble-keuze voor %s in ⚙ Instellingen → 🎛 Speelsets\n(volledig gespeeld telt als het 3e hoogtepunt). Een wijziging hier\ngeldt alleen voor deze lijst.",
    "🐂 Paso Doble → each round's own pick":
        "🐂 Paso Doble → weer de keuze van elke ronde",
    "Advanced: duck, fades and celebration":
        "Geavanceerd: dempen, faden en viering",
    "🔉  Duck and mute":
        "🔉  Dempen en geluid uit",
    "🌅  Fading titles in and out":
        "🌅  Titels in- en uitfaden",
    "How far the duck goes and how fast, the fade times of every\nkind of fade and how a final's music plays on.\nThe defaults suit most evenings.":
        "Hoe ver en hoe snel er gedempt wordt, de tijden van elke soort\nfade en hoe de muziek van een finale doorspeelt.\nDe standaardwaarden passen bij de meeste avonden.",
    "\n🔁 Loop is off in the queue: it plays once":
        "\n🔁 Herhalen staat uit in de wachtrij: het speelt één keer",
    "➕  − / + buttons beside the volume and tempo sliders":
        "➕  Knoppen − / + naast de schuiven voor volume en tempo",
    "Step the music or the cartwall volume by 2 % a click, the tempo by 0.1 %;\nheld, they glide. Double-click the % readout to type a level instead.":
        "Verandert het volume van de muziek of de cartwall met 2 % per klik, het tempo met 0,1 %;\nvastgehouden glijden ze. Dubbelklik op de %-waarde om een niveau in te typen.",
    "Mute the cartwall, again to bring it back":
        "Cartwall dempen, nog eens klikken haalt hem terug",
    "🔌 %d titles are no longer on %s: found on %s, they play from there.":
        "🔌 %d titels staan niet meer op %s: gevonden op %s, ze spelen vanaf daar.",
    "Every text in the app, menus and tables included.\nAbove 115 % the buttons grow with it.\nRead when the app starts, like the theme.":
        "Alle teksten in de app, ook menu's en tabellen.\nBoven 115 % groeien de knoppen mee.\nWordt bij het starten gelezen, net als het thema.",
    "< filename >":
        "< bestandsnaam >",
    "How many titles, the one playing now included —\nthe count beside it runs down as they end.":
        "Hoeveel nummers, het huidige meegeteld —\nde teller ernaast telt af bij elk einde.",
    "Titles still to end, the one playing now included.":
        "Nummers die nog moeten eindigen, het huidige meegeteld.",
    "%d left":
        "nog %d",
    "🎚  Start the main player's title while the background is still fading out":
        "🎚  Titel in de hoofdspeler al starten terwijl de achtergrond nog uitfadet",
    "%s — its own length, then plays on":
        "%s — eigen lengte, speelt dan door",
    "Plays on after its length":
        "Speelt na de lengte door",
    "These settings are not the ones of the list playing now":
        "Deze instellingen zijn niet die van de lijst die nu speelt",
    "These settings are for the picked title, not the one playing now":
        "Deze instellingen horen bij het gekozen nummer, niet bij het nummer dat nu speelt",
    "Hold:":
        "Vasthouden:",
    "How long it stays at its dip before it comes back up.\n0 = it comes up at once.":
        "Hoe lang hij in het dal blijft voordat hij weer opkomt.\n0 = hij komt meteen op.",
    "Dip to:":
        "Dalen tot:",
    "How low the play-length fade takes it before it comes\nback up, in % of the music's level. 0 = all the way down.\nAt most the level it comes back at.":
        "Hoe ver de fade aan het eind van de speelduur hem laat zakken\nvoordat hij weer opkomt, in % van het muziekniveau. 0 = helemaal weg.\nHooguit het niveau waarop hij terugkomt.",
    "Already in this list":
        "Staat al in deze lijst",
    "Same recording found":
        "Dezelfde opname gevonden",
    "These titles you just added are the same recording as titles already in the list. What should happen to each?":
        "Deze zojuist toegevoegde titels zijn dezelfde opname als titels die al in de lijst staan. Wat moet er met elk gebeuren?",
    "Tab moves through the titles · K = keep both · N = remove the new one · L = remove the one in the list":
        "Tab gaat van titel naar titel · K = beide houden · N = de nieuwe verwijderen · L = die in de lijst verwijderen",
    "Remove the new one":
        "De nieuwe verwijderen",
    "Remove the one in the list":
        "Die in de lijst verwijderen",
    "🗑  Removed %d title of the same recording":
        "🗑  %d titel van dezelfde opname verwijderd",
    "🗑  Removed %d titles of the same recording":
        "🗑  %d titels van dezelfde opname verwijderd",
    "“%s” is already in this list.":
        "“%s” staat al in deze lijst.",
    "Replace: it moves here and “%s” leaves the list.":
        "Vervangen: de titel komt hier en “%s” gaat uit de lijst.",
    "Replace: it moves here from its old place.":
        "Vervangen: de titel komt hier vanaf zijn oude plek.",
    "Swap: it changes places with “%s”.":
        "Wisselen: hij wisselt van plaats met “%s”.",
    "Move it to this slot?":
        "Naar deze plek verplaatsen?",
    "Add here too":
        "Hier ook toevoegen",
    "Add here too: it plays here and stays at its old place as well.":
        "Ook toevoegen: hij speelt hier en blijft ook op zijn oude plek.",
    "🗑  Remove this title and its slot":
        "🗑  Deze titel met zijn plek verwijderen",
    "🗑  Remove %d selected titles and their slots":
        "🗑  %d geselecteerde titels met hun plekken verwijderen",
    "Remove this song and its slot?":
        "Dit nummer met zijn plek verwijderen?",
    "Remove %d songs and their slots?":
        "%d nummers met hun plekken verwijderen?",
    "⬇  Move to the end of the list": "⬇  Naar het einde van de lijst",
    "⬇  Move %d selected titles to the end":
        "⬇  %d gekozen titels naar het einde",
    "⤴  Move up: play next": "⤴  Omhoog: hierna afspelen",
    "⤴  Move %d selected titles up: play next":
        "⤴  %d geselecteerde titels omhoog: hierna afspelen",
    "⤵  Move down: play next": "⤵  Omlaag: hierna afspelen",
    "⤵  Move %d selected titles down: play next":
        "⤵  %d geselecteerde titels omlaag: hierna afspelen",
    "At 100 %%: each click takes back %g dB of the cut 🔊 Equalize volume put on this title, up to its full level":
        "Op 100 %%: elke klik neemt %g dB terug van de verlaging die 🔊 Volume gelijktrekken op deze titel zette, tot het volle niveau",
    "Right after the playing title; with nothing playing, after the last one played":
        "Direct na de titel die nu speelt; speelt er niets, dan na de laatst gespeelde",
    "Reset the played titles (grey)":
        "Gespeelde titels terugzetten (grijs)",
    "Drag to change the width. Double-click for the automatic width.":
        "Sleep om de breedte te wijzigen. Dubbelklik voor de automatische breedte.",
    "↔  Expand this wishlist\tCtrl+Shift+E":
        "↔  Deze wensenlijst vergroten\tCtrl+Shift+E",
    "↔  Show all wishlists again\tCtrl+Shift+E":
        "↔  Alle wensenlijsten weer tonen\tCtrl+Shift+E",
    "Your notes: opens the sheet with the keyboard in it; from inside the sheet, closes it":
        "Je notities: opent het blad met het toetsenbord erin; vanuit het blad sluit het",
    "The focused wishlist gets the whole area, the others fold to tabs; again: all open":
        "De actieve wensenlijst krijgt het hele gebied, de andere klappen in tot tabs; nogmaals: alle open",
    "Find a title or a genre in the focused list. Enter steps to the next match, Shift + Enter back; Esc closes the bar":
        "Een titel of genre in de actieve lijst zoeken. Enter springt naar de volgende treffer, Shift + Enter terug; Esc sluit de balk",
    "Find title (Ctrl+F)":
        "Titel zoeken (Ctrl+F)",
    "Genre / dance":
        "Genre / dans",
    "Previous match (Shift+Enter)":
        "Vorige treffer (Shift+Enter)",
    "Next match (Enter)":
        "Volgende treffer (Enter)",
    "A word of the title, the tag title or the file name":
        "Een woord uit de titel, de tagtitel of de bestandsnaam",
    "Highlights every row of the list whose dance or genre matches -\nleave empty to search titles only.":
        "Markeert elke rij van de lijst waarvan de dans of het genre overeenkomt -\nlaat leeg om alleen titels te zoeken.",
    "📅 Tournament day (%d playlist)":
        "📅 Toernooidag (%d afspeellijst)",
    "📅 Tournament day (%d playlists)":
        "📅 Toernooidag (%d afspeellijsten)",
    "🎉 Practice / party list (%d title)":
        "🎉 Oefen- / feestlijst (%d titel)",
    "🎉 Practice / party list (%d titles)":
        "🎉 Oefen- / feestlijst (%d titels)",
    "Every AI button asks two ways: a CLI on this PC (claude, codex, opencode or a command of your own) and an OpenRouter connection, any model in its list on your own key. The other one steps in when the first fails.":
        "Elke AI-knop vraagt op twee manieren: via een CLI op deze pc (claude, codex, opencode of een eigen opdracht) en via een OpenRouter-verbinding, elk model uit de lijst met je eigen sleutel. Mislukt de eerste, dan springt de andere in.",
    "🖥  Which AI answers":
        "🖥  Welke AI antwoordt",
    "Order:":
        "Volgorde:",
    "CLI first, OpenRouter as fallback":
        "Eerst de CLI, OpenRouter als reserve",
    "OpenRouter first, CLI as fallback":
        "Eerst OpenRouter, de CLI als reserve",
    "Not found on this PC.":
        "Niet gevonden op deze pc.",
    "Not a model name this CLI accepts, the old one stays:":
        "Deze CLI accepteert die modelnaam niet, de vorige blijft:",
    "API key:":
        "API-sleutel:",
    "From openrouter.ai/keys. Kept on this PC only, never in a venue pack.":
        "Van openrouter.ai/keys. Blijft alleen op deze pc, nooit in een locatiepakket.",
    "The exact model ID. Load models fills this list from the host;\ntype any part of a name to find it.":
        "De exacte model-ID. Modellen laden vult deze lijst vanaf de host;\ntyp een deel van een naam om het te vinden.",
    "Check transcribed lyrics for kids with Jev (OpenRouter keys only)":
        "Herkende songteksten met Jev controleren op geschiktheid voor kinderen (alleen OpenRouter-sleutels)",
    "The lyrics analysis sends each transcript's text and title to\nOpenRouter, where TypeSafe's Jev model judges whether it suits\nchildren. Only those leave this PC, never a folder path.":
        "De songtekstanalyse stuurt de tekst en de titel van elke herkenning naar\nOpenRouter, waar het model Jev van TypeSafe beoordeelt of die geschikt is\nvoor kinderen. Alleen die verlaten deze pc, nooit een mappad.",
    "OpenRouter key for Jev:":
        "OpenRouter-sleutel voor Jev:",
    "Jev runs on OpenRouter only. Put an OpenRouter key here when the\nAPI key above belongs to another host. Empty: the key above is used\nif it is OpenRouter's. Kept on this PC only.":
        "Jev werkt alleen via OpenRouter. Vul hier een OpenRouter-sleutel in als de\nAPI-sleutel hierboven bij een andere aanbieder hoort. Leeg: de sleutel hierboven\nwordt gebruikt als die van OpenRouter is. Blijft alleen op deze pc.",
    "maybe not for kids (a mild or sexual word)":
        "misschien niet voor kinderen (een mild scheldwoord of een seksueel woord)",
    "AI: not for kids (%s)":
        "AI: niet voor kinderen (%s)",
    "swearing":
        "scheldwoorden",
    "sexual":
        "seksueel",
    "violence":
        "geweld",
    "Could not fetch the model list: %s":
        "Kon de modellenlijst niet ophalen: %s",
    "AI settings":
        "AI-instellingen",
    "The AI settings could not be saved completely: the file could not be written, or the old API key is still in the credential store. Check the session log.":
        "De AI-instellingen konden niet volledig worden opgeslagen: het bestand kon niet worden geschreven, of de oude API-sleutel staat nog in de referentiekluis. Zie het sessielogboek.",
    "Session not saved":
        "Sessie niet opgeslagen",
    "The session could not be saved: the autosave file could not be written. Quit anyway and lose the latest changes?":
        "De sessie kon niet worden opgeslagen: het autosave-bestand kon niet worden geschreven. Toch afsluiten en de laatste wijzigingen kwijtraken?",
    "Asks %s on %s first, the %s CLI after that. ⚙ Settings → 🤖 AI changes it.":
        "Vraagt eerst %s op %s, daarna de %s-CLI. Te wijzigen via ⚙ Instellingen → 🤖 AI.",
    "Runs through the %s CLI set in ⚙ Settings → 🤖 AI, OpenRouter after that. The model and login here only apply to claude.":
        "Loopt via de %s-CLI uit ⚙ Instellingen → 🤖 AI, daarna via OpenRouter. Model en login hier gelden alleen voor claude.",
    "🎉  Party list":
        "🎉  Feestlijst",
    "🤸  Warm-up list":
        "🤸  Oefenlijst",
    "Each kind asks the model for something else: a party list for a\nfull floor, a warm-up list for couples before their competition.":
        "Elke soort vraagt het model iets anders: een feestlijst voor een\nvolle vloer, een oefenlijst voor paren vóór hun wedstrijd.",
    '🤖  OpenRouter connection':
        '🤖  OpenRouter-verbinding',
    '📁 Folders':
        '📁 Mappen',
    "Search the transcribed lyrics too: the search box then also finds\n"
    "the titles that sing the typed words, in that order. Only tracks\n"
    "whose lyrics were analysed (⚙ Settings → Analysis) can match.":
        "Ook in de uitgeschreven songteksten zoeken: het zoekveld vindt dan\n"
        "ook de nummers die de getypte woorden in die volgorde zingen.\n"
        "Alleen nummers met een geanalyseerde songtekst\n"
        "(⚙ Instellingen → Analyse) komen in aanmerking.",
    '📁 All folders':
        '📁 Alle mappen',
    'Show the folders beside the list: choosing one lists only the titles\ndirectly in it. Here 🆕 Unplanned hides the planned file itself, and\nthe same music in another folder stays, marked with ♊.':
        'Toont de mappen naast de lijst: een gekozen map toont alleen de nummers\ndie er direct in staan. Hier verbergt 🆕 Ongepland het geplande bestand\nzelf, en dezelfde muziek in een andere map blijft staan, gemarkeerd met ♊.',
    '♊ The same music is planned from another folder':
        '♊ Dezelfde muziek is gepland vanuit een andere map',
    '🎼 Same recording': '🎼 Dezelfde opname',
    'A title is playing. Stop it and cue “%s”?':
        'Er speelt een nummer. Stoppen en “%s” klaarzetten?',
    'A title is playing. Stop it and start “%s”?':
        'Er speelt een nummer. Stoppen en “%s” starten?',
    'Clear highlights':
        'Hoogtepunten wissen',
    'Copy the file path of the selected title':
        'Het bestandspad van de gekozen titel kopiëren',
    'Edit the tags of the selected title(s)':
        'De tags van de gekozen titel(s) bewerken',
    'Find a folder…':
        'Een map zoeken…',
    'Forget the highlights of this title?\n\nManual marks are lost; 🐂 auto-detection runs again.':
        'De hoogtepunten van dit nummer vergeten?\n\nHandmatige markeringen gaan verloren; 🐂 de automatische herkenning draait opnieuw.',
    'How the pasted wishes are read and when a wish may be answered with\nsomething else. The search steps are added automatically, because\nthe code depends on them.':
        'Hoe de geplakte wensen worden gelezen en wanneer een wens met\niets anders beantwoord mag worden. De zoekstappen worden automatisch\ntoegevoegd, omdat de code ervan afhangt.',
    'Keep slot':
        'Plek behouden',
    'Remove with slot':
        'Met de plek verwijderen',
    'On: a double-click on another title while one is playing\nasks first — No keeps the music on the floor.\nOff: the new title takes over at once.':
        'Aan: een dubbelklik op een ander nummer terwijl er een speelt\nvraagt eerst — Nee laat de muziek op de vloer.\nUit: het nieuwe nummer neemt meteen over.',
    'Remove %d songs?':
        '%d nummers verwijderen?',
    'Remove this song?':
        'Dit nummer verwijderen?',
    'Show the selected title in Explorer':
        'De gekozen titel in Verkenner tonen',
    'Sort by name':
        'Op naam sorteren',
    'Sort by size':
        'Op grootte sorteren',
    'Sort the folders':
        'De mappen sorteren',
    'Stop the playing title?':
        'Het spelende nummer stoppen?',
    'The list changed meanwhile — nothing done':
        'De lijst is intussen veranderd — niets gedaan',
    '“%s” is playing now — nothing replaced':
        '‘%s’ speelt nu — niets vervangen',
    '“%s” is playing or comes next — it stays in the list':
        '‘%s’ speelt nu of komt hierna — het nummer blijft in de lijst',
    'What a party list is for. It is sent with the task, after the rules,\nand says which of the rules do not apply. Each mode keeps its own text.':
        'Waar een feestlijst voor dient. Hij wordt met de taak na de regels\nmeegestuurd en zegt welke regels niet gelden. Elke modus houdt zijn eigen tekst.',
    'What a warm-up list is for. It is sent with the task, after the\nrules, and says which of the rules do not apply. Each mode keeps\nits own text.':
        'Waar een oefenlijst voor dient. Hij wordt met de taak na de\nregels meegestuurd en zegt welke regels niet gelden. Elke modus houdt\nzijn eigen tekst.',
    'Which tracks suit a higher-class event. It is sent with the task,\nafter the rules, for the B, A and S classes; the lower classes get\nnone. The rounds, heats, dances and tempos are added automatically.':
        "Welke nummers passen bij een toernooi van de hogere klassen. Hij wordt met de taak\nna de regels meegestuurd, voor de klassen B, A en S; de lagere klassen\nkrijgen er geen. De rondes, heats, dansen en tempo's komen automatisch erbij.",
    'change a value by hand, or press the other set':
        'een waarde met de hand wijzigen of op de andere set drukken',
    'double-click → asks before it stops a title':
        'dubbelklik → vraagt eerst voordat een nummer stopt',
    'double-click → stops a title without asking':
        'dubbelklik → stopt een nummer zonder te vragen',
    '↩  Reset time marker':
        '↩  Tijdmarkering terugzetten',
    '❓  Ask before a double-click stops the title':
        '❓  Vragen voordat een dubbelklik het nummer stopt',
    '🎉  Party set off — earlier values back':
        '🎉  Feestset uit — eerdere waarden terug',
    '🎉  Party set stays on — no earlier values to go back to':
        '🎉  Feestset blijft aan — geen eerdere waarden om naar terug te gaan',
    '🏆  Tournament set off — earlier values back':
        '🏆  Toernooiset uit — eerdere waarden terug',
    '🏆  Tournament set stays on — no earlier values to go back to':
        '🏆  Toernooiset blijft aan — geen eerdere waarden om naar terug te gaan',
    '🎉 Party-list prompt (added to the rules):':
        '🎉 Prompt voor de feestlijst (aan de regels toegevoegd):',
    '🏆 Competition prompt (added to the rules, sent for the B, A and S classes only):':
        '🏆 Prompt voor toernooien (aan de regels toegevoegd, alleen verstuurd voor de klassen B, A en S):',
    '📝 Wish-list prompt (added to the rules):':
        '📝 Prompt voor de wensenlijst (aan de regels toegevoegd):',
    '🤸 Warm-up-list prompt (added to the rules):':
        '🤸 Prompt voor de oefenlijst (aan de regels toegevoegd):',
    '🔍  Find a title or genre in this list…\tCtrl+F':
        '🔍  Een titel of genre in deze lijst zoeken…\tCtrl+F',
    '🔍  No title of “%s” in this list':
        '🔍  Geen titel van “%s” in deze lijst',
    'Not a round pattern — fix it (e.g. 6-3-2-1).':
        'Geen rondepatroon — verbeter het (bijv. 6-3-2-1).',
    'Also find the same recording under different file names?\n\nThat reads the sound of %s track(s), about 0.2 s each. You can cancel anytime; results so far are kept.':
        'Ook dezelfde opname onder andere bestandsnamen zoeken?\n\nDaarvoor wordt het geluid van %s nummer(s) gelezen, ongeveer 0,2 s per nummer. Je kunt altijd annuleren; resultaten tot dan toe blijven bewaard.',
    'The heats of a dance in a round sound alike: the first track is the\nanchor, the others are its nearest by timbre. The final and semifinal\nprefer the titles you played there before.':
        'De heats van een dans in een ronde klinken op elkaar: het eerste nummer is het\nanker, de andere zijn de dichtstbijzijnde qua timbre. De finale en halve finale\ngeven de voorkeur aan nummers die je daar eerder hebt gedraaid.',
    'Fresh titles in the early rounds:':
        'Nieuwe nummers in de eerste rondes:',
    'Share of the heats in the rounds before the semifinal that go to fresh titles. The semifinal and the final keep to the titles you know.':
        'Aandeel van de heats in de rondes vóór de halve finale dat naar nieuwe nummers gaat. De halve finale en de finale houden zich aan nummers die je kent.',
    'New (at most 2 years in the library)':
        'Nieuw (hoogstens 2 jaar in de bibliotheek)',
    'Rarely played (any age)':
        'Zelden gedraaid (elke leeftijd)',
    'Which titles count as fresh: new ones, or any title that was hardly ever played.':
        'Welke nummers als nieuw gelden: nieuwe, of elk nummer dat zelden is gedraaid.',
    'Reading Chromaprints…':
        'Chromaprints worden gelezen…',
    'Skip greyed titles':
        'Grijze titels overslaan',
    'Leave out the titles another deck already holds — planned or\nplayed (played ones stay in their deck, greyed). The deck this\nrun fills does not count: its content is being replaced.':
        'Laat titels weg die een ander deck al bevat (gepland of\ngespeeld; gespeelde blijven grijs in hun deck). Het deck dat\ndeze run vult telt niet mee: de inhoud wordt vervangen.',
    '📁  Chosen library folders':
        '📁  Gekozen bibliotheekmappen',
    'Choose…':
        'Kiezen…',
    '%d folders chosen':
        '%d mappen gekozen',
    'No folder chosen':
        'Geen map gekozen',
    'Draw from these folders':
        'Uit deze mappen putten',
    'Each folder counts for the titles directly in it,\nnot for the folders below it.':
        'Elke map telt voor de titels die er direct in staan,\nniet voor de mappen eronder.',
    '(main folder)':
        '(hoofdmap)',
    '📁 %s — %d titles':
        '📁 %s — %d titels',
    'Manual — every row can be dragged anywhere, like a playlist.\nClick to get the automatic party list back.':
        'Handmatig: elke rij kan overal naartoe worden gesleept, zoals in een afspeellijst.\nKlik om de automatische feestlijst terug te krijgen.',
    'Manual — keep the list as it is and edit it by hand:\nevery row can be dragged anywhere, like a playlist.\nClick again to get the automatic list back.':
        'Handmatig: laat de lijst zoals hij is en bewerk hem met de hand:\nelke rij kan overal naartoe worden gesleept, zoals in een afspeellijst.\nKlik nogmaals om de automatische lijst terug te krijgen.',
    '✋ Automatic — the party list is grouped by its rules again':
        '✋ Automatisch: de feestlijst is weer gegroepeerd volgens zijn regels',
    '✋ Manual — every row can be dragged anywhere':
        '✋ Handmatig: elke rij kan overal heen gesleept worden',
    '📁 the chosen folders':
        '📁 de gekozen mappen',
    'One button for all sets, named for the one that is on':
        'Eén knop voor alle sets, genoemd naar de actieve',
    'The play set the panel stands on — 🏆 tournament (gold),\n🎉 party (purple) or 🏃 training (green). A click goes on to the\nnext one in that order, from training back to tournament; with\nnone on, to the tournament set. What each sets is yours to\nchange: ⚙ Settings → 🎛 Playsets.':
        'De afspeelset waarop het paneel staat: 🏆 toernooi (goud),\n🎉 feest (paars) of 🏃 training (groen). Een klik gaat naar de\nvolgende in die volgorde, van training terug naar toernooi; is er\ngeen aan, dan naar de toernooiset. Wat elke set instelt, wijzig je in\n⚙ Instellingen → 🎛 Afspeelsets.',
    '🏆 / 🎉 / 🏃  Play set':
        '🏆 / 🎉 / 🏃  Afspeelset',
    'pause → %s s':
        'pauze → %s s',
    '🏃  Training set':
        '🏃  Trainingsset',
    'Play a training: every title to its end, one after the other,\nwith a pause of 25 s in between to talk and take position, and\nthe Paso Doble starting 2 s after it is called. What exactly it\nsets is yours to change: ⚙ Settings → 🎛 Playsets.\n\nClicked while lit, it switches itself off: the list goes back to\nthe values it had before the set was pressed.':
        'Een training afspelen: elke titel tot het einde, na elkaar, met 25 s\npauze ertussen om te praten en op te stellen, en de Paso Doble start\n2 s na het afroepen. Wat de set precies instelt, wijzig je in\n⚙ Instellingen → 🎛 Afspeelsets.\n\nAls je erop klikt terwijl hij brandt, gaat hij uit: de lijst keert terug\nnaar de waarden van daarvoor.',
    '🏃  Training set — %s':
        '🏃  Trainingsset — %s',
    '🏃  Training set stays on — no earlier values to go back to':
        '🏃  Trainingsset blijft aan — geen eerdere waarden om naar terug te gaan',
    '🏃  Training set off — earlier values back':
        '🏃  Trainingsset uit — eerdere waarden terug',
    '🏃  Training set applied':
        '🏃  Trainingsset toegepast',
    "A party's way of playing with a pause between the titles to talk and take position, and a short wait before a Paso Doble.":
        'De speelwijze van een feest met pauze tussen de titels om te praten en op te stellen, en een korte wachttijd voor een Paso Doble.',
    "Every title of this list plays on after the play length: the\nmusic comes back up while the couples celebrate.\nWorks only with a play length set, not with 'full',\nand only in ✋ Manual, not with ⏭ auto-advance.":
        "Elke titel van deze lijst speelt na de speeltijd door: de\nmuziek komt weer omhoog terwijl de paren vieren.\nWerkt alleen met een ingestelde speeltijd, niet met 'volledig',\nen alleen in ✋ Handmatig, niet met ⏭ automatisch naar het volgende nummer.",
    '↺ Reset to defaults':
        '↺ Standaardwaarden herstellen',
    'Puts everything on this tab back on the values the program\nships with. Nothing is saved until you press OK.':
        'Zet alles op dit tabblad terug op de waarden waarmee het\nprogramma wordt geleverd. Pas na OK wordt er opgeslagen.',
    'Reset to defaults':
        'Standaardwaarden herstellen',
    'Put every value on the 🎛 Playsets tab back on the default? Nothing is saved until you press OK.':
        'Alle waarden op het tabblad 🎛 Speelsets terugzetten naar de standaardwaarden? Pas na OK wordt er opgeslagen.',
    "<b style='color:#d32f2f; font-size:16px'>⚠ LOUD MUSIC ON A HEADSET</b><br><br>The music is set to <b>%d %%</b> on <b>%s</b> (system volume %d %%). That can damage your hearing. Playback waits for your choice.":
        "<b style='color:#d32f2f; font-size:16px'>⚠ LUIDE MUZIEK OP EEN KOPTELEFOON</b><br><br>De muziek staat op <b>%d %%</b> op <b>%s</b> (systeemvolume %d %%). Dat kan je gehoor beschadigen. Het afspelen wacht op je keuze.",
    'You are asked again only if it gets louder than what you choose now.':
        'Je wordt alleen opnieuw gevraagd als het luider wordt dan wat je nu kiest.',
    'Reduce to %d %%':
        'Verlagen naar %d %%',
    'Keep %d %%':
        '%d %% houden',
    '⚠ Loud music on a headset (%d %%): can damage your hearing':
        '⚠ Luide muziek op een koptelefoon (%d %%): kan je gehoor beschadigen',
    "Level, dip and times: ▶ Player → ▸ Advanced.":
        "Niveau, daling en tijden: ▶ Speler → ▸ Geavanceerd.",
    "🥇  Celebration — the music plays on":
        "🥇  Viering — de muziek speelt door",
    "🥇  Celebration: music plays on":
        "🥇  Viering: de muziek speelt door",
    "After the play length has faded a title out, it can come back up\nas background while the couples celebrate. Which titles do:\nthe 🥇 switch on the ▶ panel, and for the 🏆 tournament set's\nfinals ⚙ Settings → 🎛 Playsets.":
        "Nadat de speelduur een titel heeft weggefaded, kan hij als\nachtergrond terugkomen terwijl de paren vieren. Welke titels:\nde 🥇 schakelaar in het ▶ paneel en, voor de finales van de\n🏆 toernooiset, ⚙ Instellingen → 🎛 Speelsets.",
    "Clear":
        "Leegmaken",
    "Which lists should be emptied? This can't be undone.":
        "Welke lijsten moeten leeggemaakt worden? Dit kan niet ongedaan worden gemaakt.",
    "🎚  Playlists (%d)":
        "🎚  Afspeellijsten (%d)",
    "⭐  Wishlists (%d)":
        "⭐  Wensenlijsten (%d)",
    "📅  Tournament day (%d)":
        "📅  Toernooidag (%d)",
    "🤸  Party / competition list (%d titles)":
        "🤸  Party-/wedstrijdlijst (%d titels)",
    "Put every value on the 🎛 Cartwall tab back on the default? Nothing is saved until you press OK.":
        "Alle waarden op het tabblad 🎛 Cartwall terugzetten naar de standaard? Er wordt pas iets opgeslagen als je op OK drukt.",
    "Put the fade times, the duck, the pre-roll, the celebration and the player position back on the default? Nothing is saved until you press OK.":
        "De fadetijden, de ducking, de voorloop, de viering en de positie van de speler terugzetten naar de standaard? Er wordt pas iets opgeslagen als je op OK drukt.",
    "Every title of that source is already in a deck.":
        "Elke titel van die bron staat al in een deck.",
    "The chosen folders hold no titles.":
        "De gekozen mappen bevatten geen titels.",
    "Choose at least one library folder first.":
        "Kies eerst minstens één bibliotheekmap.",
    "Puts everything on this tab back on the values the program\nships with. Pads keep their own settings. Nothing is saved\nuntil you press OK.":
        "Zet alles op dit tabblad terug op de waarden waarmee het programma\nwordt geleverd. Pads behouden hun eigen instellingen. Er wordt pas\niets opgeslagen als je op OK drukt.",
    "Puts the fade times, the duck, the pre-roll, the celebration and the player position back on the values the program ships with. Nothing is saved until you press OK.":
        "Zet de fadetijden, de ducking, de voorloop, de viering en de positie van de speler terug op de waarden waarmee het programma wordt geleverd. Er wordt pas iets opgeslagen als je op OK drukt.",
    "Draw only from the titles in the library folders you tick. A folder counts for the titles directly in it, not below it.":
        "Alleen trekken uit de titels van de aangevinkte bibliotheekmappen. Een map telt voor de titels die er direct in staan, niet voor die eronder.",
    "Leave out the titles another deck already holds — planned or played (played ones stay in their deck, greyed).":
        "Titels weglaten die een ander deck al bevat — gepland of gespeeld (gespeelde blijven grijs in hun deck staan).",
    "Ask which lists to empty: every playlist, wishlist and the party /\ncompetition list that has titles, all ticked; untick what to keep.\nTip: Del on a deck's title clears just that one playlist;\nDel on a wishlist's title clears that wishlist.":
        "Vraagt welke lijsten leeggemaakt moeten worden: elke afspeellijst, wensenlijst en de\nparty-/wedstrijdlijst met titels, allemaal aangevinkt; vink uit wat moet blijven.\nTip: Del op de titel van een deck maakt alleen die ene afspeellijst leeg;\nDel op de titel van een wensenlijst maakt die wensenlijst leeg.",
    "Nothing to clear — all lists are empty.":
        "Niets om leeg te maken — alle lijsten zijn leeg.",
    "🧹 Cleared the chosen lists.":
        "🧹 De gekozen lijsten zijn leeggemaakt.",
    "%s already exists.\n\nReplace it?":
        "%s bestaat al.\n\nVervangen?",
    "The settings could not be saved.\n\nThey apply until the app is closed. Is the settings folder writable and the disk not full?":
        "De instellingen konden niet worden opgeslagen.\n\nZe gelden tot de app wordt afgesloten. Is de instellingenmap beschrijfbaar en de schijf niet vol?",
    "“%s” already exists and holds files.\nReplace writes the playlists over the files of the same name; other files in it stay.\nKeep both saves into a new folder.":
        "„%s” bestaat al en bevat bestanden.\nVervangen schrijft de afspeellijsten over de bestanden met dezelfde naam; andere bestanden blijven staan.\nBeide bewaren slaat op in een nieuwe map.",
    "Already running": "Draait al",
    "DanceSport Planner & Player is already running.\nSwitch to its window; a second copy would overwrite its playlist.":
        "DanceSport Planner & Player draait al.\nGa naar dat venster; een tweede kopie zou de afspeellijst overschrijven.",
    "Check failed — %s":
        "Controle mislukt — %s",
    "Relaxed (toggle):\nwhile on, a title recorded faster than the top tempo set for its\ndance (⚙ Settings → 🎛 Playsets) is slowed down to it — a Jive at\nT43 plays at T41. Slower titles are left alone.":
        "Gezellig (schakelaar):\nzolang het aan staat, wordt een titel die sneller is opgenomen dan het\nvoor zijn dans ingestelde toptempo (⚙ Instellingen → 🎛 Speelsets) tot\ndat tempo afgeremd — een Jive op T43 speelt op T41. Langzamere titels\nblijven ongemoeid.",
    "🛋  Relaxed: hold each dance to its top tempo":
        "🛋  Gezellig: houd elke dans op zijn toptempo",
    "Takes the TSO button's place on the party list: a title\nrecorded faster than the top tempo set below for its\ndance is slowed down to it. Slower titles are left alone.":
        "Neemt op de feestlijst de plaats van de TSO-knop in: een titel die sneller\nis opgenomen dan het hieronder voor zijn dans ingestelde toptempo\nwordt tot dat tempo afgeremd. Langzamere titels blijven ongemoeid.",
    "<b>🛋 Relaxed top tempo</b> — what the 🛋 button holds a dance to at a party: a title recorded faster is slowed down to it (Jive T41 instead of T43), a slower one is left alone. <i>No limit</i> leaves the dance as it was recorded.":
        "<b>🛋 Gezellig toptempo</b> — waartoe de 🛋-knop een dans op een feest begrenst: een sneller opgenomen titel wordt tot dat tempo afgeremd (Jive T41 in plaats van T43), een langzamere blijft ongemoeid. <i>Geen limiet</i> laat de dans zoals hij is opgenomen.",
    "No limit":
        "Geen limiet",
    "🛋 Relaxed: %s T%s → T%s":
        "🛋 Gezellig: %s T%s → T%s",
    "⚠ %s measured at T%s, far over the T%s limit: probably a wrong measure, not slowed":
        "⚠ %s gemeten op T%s, ver boven de limiet T%s: waarschijnlijk verkeerd gemeten, niet vertraagd",
    "⚠ %s measured at T%s, outside the TSO band T%s–T%s: probably a wrong measure, not pitched":
        "⚠ %s gemeten op T%s, buiten het TSO-bereik T%s–T%s: waarschijnlijk verkeerd gemeten, niet aangepast",
    "🔄  Refresh from disk":
        "🔄  Opnieuw van schijf lezen",
    "What should this pack replace on this PC?":
        "Wat moet dit pakket op deze pc vervangen?",
    "⚙ Settings":
        "⚙ Instellingen",
    "🎼 Decks and playlists":
        "🎼 Decks en afspeellijsten",
    "🎛 Cartwall — pads and keys":
        "🎛 Cartwall — pads en toetsen",
    "📝 Notes":
        "📝 Notities",
    "Zip archive (*.zip)":
        "Zip-archief (*.zip)",
    "All lists":
        "Alle lijsten",
    "Show only the titles of one list. Save as CSV then writes just those.":
        "Toont alleen de titels van één lijst. „Opslaan als CSV” schrijft dan alleen die.",
    "Party list / wishlist: send the selected titles to the end":
        "Inspeellijst / verlanglijst: de geselecteerde titels naar het einde zetten",
    "Comparing recordings":
        "Opnames vergelijken",
    "🔭  Find this title…":
        "🔭  Deze titel zoeken…",
    "🔭  No other file with this title found":
        "🔭  Geen ander bestand met deze titel gevonden",
    "🔭  Replaced by “%s”":
        "🔭  Vervangen door „%s”",
    "Find this title":
        "Deze titel zoeken",
    "These files hold the same title. Take which one?":
        "Deze bestanden bevatten dezelfde titel. Welke gebruiken?",
    "“%s” is already planned in another open playlist.\n\nTake it anyway?":
        "“%s” staat al gepland in een andere open afspeellijst.\n\nToch gebruiken?",
    "“%s” has a time marker at %s.\nStart it from where?":
        "„%s” heeft een tijdmarkering op %s.\nVanaf waar starten?",
    "↺  Swap with a %s from the end of the list":
        "↺  Wisselen met een %s van het einde van de lijst",
    "↺  Swap with a %s further up…":
        "↺  Wisselen met een %s hoger in de lijst…",
    "↺  Swap further up":
        "↺  Naar boven wisselen",
    "Swap “%s” with a %s further up: ▶ to hear it first, double-click or ⇅ Swap to take it.":
        "„%s” wisselen met een %s hoger in de lijst: ▶ om eerst te luisteren, dubbelklik of ⇅ Wisselen om hem te nemen.",
    "⇅  Swap":
        "⇅  Wisselen",
    "🎧  Profile:":
        "🎧  Profiel:",
    "A profile is a saved set of the outputs below. Main is the hall\n(music on the PA); Rehearsal is everything on the headphones and\nthe hall hears nothing of it. Both always exist; you can add more\nof your own. Switch here, or from the status bar at the bottom\nwhile the app runs.":
        "Een profiel is een opgeslagen set van de uitgangen hieronder. Main is de\nzaal (muziek op de PA); Rehearsal is alles op de koptelefoon en de zaal\nhoort er niets van. Beide bestaan altijd; je kunt eigen profielen toevoegen.\nHier omschakelen, of in de statusbalk onderaan terwijl de app draait.",
    "💾 Save as…":
        "💾 Opslaan als…",
    "🗑 Delete":
        "🗑 Verwijderen",
    "Main and Rehearsal cannot be deleted.":
        "Main en Rehearsal kunnen niet worden verwijderd.",
    "🎧 Save audio profile":
        "🎧 Audioprofiel opslaan",
    "Profile name:":
        "Profielnaam:",
    "🎧 Delete audio profile":
        "🎧 Audioprofiel verwijderen",
    "A profile called %s exists. Replace it?":
        "Er bestaat al een profiel met de naam %s. Vervangen?",
    "Delete the profile %s? Main takes over.":
        "Het profiel %s verwijderen? Main neemt het over.",
    "🎧 (no profile)":
        "🎧 (geen profiel)",
    "No audio profile is active — click to choose one.":
        "Er is geen audioprofiel actief — klik om er een te kiezen.",
    "🎧 Audio profile: %s":
        "🎧 Audioprofiel: %s",
    "Rehearsal profile %s — the hall hears nothing. Click to switch or to stop all music.":
        "Oefenprofiel %s — de zaal hoort niets. Klik om om te schakelen of om alle muziek te stoppen.",
    "Audio profile %s — click to switch or to stop all music.":
        "Audioprofiel %s — klik om om te schakelen of om alle muziek te stoppen.",
    "🔇 Rehearsal profile %s is on — the hall hears nothing.":
        "🔇 Oefenprofiel %s staat aan — de zaal hoort niets.",
    "Collapse every folder — click again to open them all\n(a whole season of weekends is a long tree)":
        "Alle mappen inklappen — nog een klik opent ze weer allemaal\n(een heel seizoen aan weekenden is een lange boom)",
    "📥  Load into…":
        "📥  Laden in…",
    "🔎  Checking %s tracks for duplicates…":
        "🔎  %s nummers op dubbelen controleren…",
    "⋯ Filters":
        "⋯ Meer filters",
    "⋯ Filters (%d)":
        "⋯ Meer filters (%d)",
    "Show the vocal, play-history, added-date, language and kid filters.":
        "Toont de filters voor zang, speelgeschiedenis, datum van toevoegen, taal en kinderen.",
    "🧹 Clear filters":
        "🧹 Filters wissen",
    "Reset every library filter: the search text, the lists, the ticks and the 📁 folder.":
        "Zet alle bibliotheekfilters terug: de zoektekst, de keuzelijsten, de vinkjes en de 📁 map.",
    "Only tracks whose lyrics are sung in this language. Known for the\ntracks whose lyrics were analysed (⚙ Settings → Analysis).":
        "Alleen nummers waarvan de songtekst in deze taal wordt gezongen. Bekend voor\nde nummers waarvan de songtekst is geanalyseerd (⚙ Instellingen → Analyse).",
    "🗣 Any language":
        "🗣 Elke taal",
    "🗣 English":
        "🗣 Engels",
    "🗣 German":
        "🗣 Duits",
    "🗣 Spanish":
        "🗣 Spaans",
    "🗣 Russian":
        "🗣 Russisch",
    "🗣 Other language":
        "🗣 Andere taal",
    "📐  Screen:":
        "📐  Scherm:",
    "Auto":
        "Automatisch",
    "Normal":
        "Normale weergave",
    "Compact":
        "Compacte weergave",
    "Compact: the hints fold to one line, an empty wishlist starts\nfolded and the rows sit tighter — for a 13″ laptop.\nAuto: Compact when the screen is less than 800 px high.\nRead when the app starts, like the theme.":
        "Compact: de hints klappen in tot één regel, een lege verlanglijst\nbegint ingeklapt en de rijen staan dichter op elkaar — voor een 13″-laptop.\nAutomatisch: compact wanneer het scherm minder dan 800 px hoog is.\nWordt bij het starten gelezen, net als het thema.",
    "+%d more ▾":
        "+%d meer ▾",
    "Auto (Compact on this screen)":
        "Automatisch (compact op dit scherm)",
    "Auto (Normal on this screen)":
        "Automatisch (normaal op dit scherm)",
    "Compact fits more rows on a 12-13″ laptop. ⚙ Settings → 🎨 Look changes it later.":
        "Compact toont meer rijen op een 12-13″-laptop. Later te wijzigen onder ⚙ Instellingen → 🎨 Uiterlijk.",
    '<b>⏩ Tempo</b> — how the music keeps its pitch when the tempo fader moves:':
        '<b>⏩ Tempo</b> — hoe de muziek haar toonhoogte houdt als de temporegelaar beweegt:',
    '🎼  Rubber Band — through ffmpeg, crisp beats, more CPU':
        '🎼  Rubber Band — via ffmpeg, strakke beats, meer CPU',
    "▶  Qt (standard) — Qt's own stretch, stutters briefly when the tempo changes (default)":
        '▶  Qt (standaard) — de eigen rek van Qt, hapert even bij een tempowissel (standaard)',
    "〰  Signalsmith — the app's own, a tempo change without a gap":
        '〰  Signalsmith — die van de app zelf, een tempowissel zonder onderbreking',
    "All three keep the pitch when the tempo fader moves, for every title.\nQt (standard): Qt's own stretch; every tempo change leaves a short gap.\nWhile the 🎚 equalizer is on, Signalsmith stands in, the same stretch.\nSignalsmith: the app makes the tempo itself, light on the CPU, a\nchange without a gap. Rubber Band keeps drum hits crisper but costs\nclearly more CPU; it runs inside ffmpeg (shipped with the app on\nWindows; Homebrew or the package manager elsewhere).":
        'Alle drie houden de toonhoogte als de temporegelaar beweegt, bij elke titel.\nQt (standaard): de eigen rek van Qt; elke tempowissel laat een korte onderbreking.\nZolang de 🎚 equalizer aan is, springt Signalsmith in, dezelfde rek.\nSignalsmith: de app maakt het tempo zelf, licht voor de CPU, een\nwissel zonder onderbreking. Rubber Band houdt slagen strakker maar kost\nduidelijk meer CPU; het draait in ffmpeg (meegeleverd op Windows;\nelders Homebrew of de pakketbeheerder).',
    'Applies from the next title. A title ffmpeg is not ready for goes through Signalsmith.':
        'Geldt vanaf de volgende titel. Een titel waarvoor ffmpeg niet klaar is, gaat via Signalsmith.',
    'This ffmpeg has no Rubber Band filter: Signalsmith makes the tempo.':
        'Deze ffmpeg heeft geen Rubber Band-filter: Signalsmith maakt het tempo.',
    'Music equalizer':
        'Muziek-equalizer',
    "Turn the music's equalizer on?":
        'De equalizer van de muziek aanzetten?',
    "With the EQ on, the app makes the music's tempo itself, with the stretch chosen under ⚙ Settings → ⏩ Tempo (now: %s). The pitch stays when the tempo fader moves, at a little more CPU; Rubber Band takes clearly more.\n\nIt starts at once, after a short gap.":
        'Met de EQ aan maakt de app het tempo van de muziek zelf, met de rek gekozen onder ⚙ Instellingen → ⏩ Tempo (nu: %s). De toonhoogte blijft als de temporegelaar beweegt, met iets meer CPU; Rubber Band kost duidelijk meer.\n\nHet begint meteen, na een korte onderbreking.',
    "Don't ask again":
        'Niet meer vragen',
    'Turn it on':
        'Aanzetten',
    'Leave it off':
        'Uit laten',
    '⚙ Advanced: frequencies and widths':
        '⚙ Geavanceerd: frequenties en breedtes',
    'On':
        'Aan',
    'Off: the player plays as without an EQ. On and off are heard at\nonce, after a short gap; Bypass compares without one.':
        'Uit: de speler speelt als zonder EQ. Aan en uit zijn meteen te\nhoren, na een korte onderbreking; Zonder EQ vergelijkt zonder.',
    'Bypass':
        'Zonder EQ',
    'Hear it without the EQ for a moment, at once.':
        'Even zonder de EQ horen, meteen.',
    'A starting point for a room; the sliders fine-tune it.':
        'Een startpunt voor een zaal; de schuiven stemmen het fijn af.',
    'This band on or off':
        'Deze band aan of uit',
    'Double-click: back to 0 dB':
        'Dubbelklik: terug naar 0 dB',
    'Custom':
        'Eigen',
    'Low cut':
        'Laagafsnijding',
    'Bass':
        'Lage tonen',
    'Low mid':
        'Laag-midden',
    'Presence':
        'Presentie',
    'Treble':
        'Hoge tonen',
    'Flat':
        'Vlak',
    'Boomy hall':
        'Galmende zaal',
    'Small room':
        'Kleine ruimte',
    'Weak speakers':
        'Zwakke boxen',
    'Speech clarity':
        'Spraakhelderheid',
    '🎵 Music':
        '🎵 Muziek',
    '🔈 Voice':
        '🔈 Stem',
    '🎧 Cue':
        '🎧 Voorbeluisteren',
    'The pre-listen plays on the music\'s output ("Same as the music"):\nthe music\'s EQ is what is heard there.':
        'Voorbeluisteren speelt op de uitgang van de muziek ("Zoals de muziek"):\ndaar is de EQ van de muziek te horen.',
    "Only with the FFmpeg engine: ⚙ Settings → 🔊 Sound → Audio backend.":
        "Alleen met de FFmpeg-engine: ⚙ Instellingen → 🔊 Geluid → Audio-backend.",
    'Tempo check':
        'Tempocontrole',
    '♪ Tempo check  ·  🎚 Equalizer':
        '♪ Tempocontrole  ·  🎚 Equalizer',
    '🎚 Equalizer: fit the music, the announcements and the pre-listen\nto the room and its speakers.':
        '🎚 Equalizer: muziek, omroepen en voorbeluisteren afstemmen\nop de zaal en de boxen.',
    "🎚 The pre-listen's equalizer":
        '🎚 De equalizer van voorbeluisteren',
    '<b>🎚 Equalizer</b> — fit the music, the announcements and the pre-listen to the room and its speakers:':
        '<b>🎚 Equalizer</b> — muziek, omroepen en voorbeluisteren afstemmen op de zaal en de boxen:',
    'Keep these four gains as a preset of your own, for every tab.':
        'Deze vier versterkingen bewaren als eigen voorinstelling, voor elk tabblad.',
    'Delete this preset of your own.':
        'Deze eigen voorinstelling verwijderen.',
    'Save preset':
        'Voorinstelling opslaan',
    'Name of the preset:':
        'Naam van de voorinstelling:',
    'A built-in preset has that name. Please choose another one.':
        'Een ingebouwde voorinstelling heeft die naam. Kies een andere.',
    'Replace your preset "%s"?':
        'Je voorinstelling "%s" vervangen?',
    'Delete preset':
        'Voorinstelling verwijderen',
    'Delete your preset "%s"?':
        'Je voorinstelling "%s" verwijderen?',
    'Takes away everything below this frequency: rumble, stage\nthumps, hum. Off lets the deepest bass through.':
        'Haalt alles onder deze frequentie weg: gerommel, gebonk op het\npodium, brom. Uit laat ook de diepste bas door.',
    '%d titles, rate them?':
        '%d titels, laten beoordelen?',
    'The model could not answer: %s':
        'Het model kon niet antwoorden: %s',
    '💾 %d titles saved to %s':
        '💾 %d titels opgeslagen in %s',
    '📄 %d titles copied':
        '📄 %d titels gekopieerd',
    '⭐ %d of %d added to the wishlist':
        '⭐ %d van %d toegevoegd aan de wensenlijst',
    '📋 %d of %d added to the active deck':
        '📋 %d van %d toegevoegd aan het actieve deck',
    '📋 %d titles loaded as a new list':
        '📋 %d titels geladen als nieuwe lijst',
    'AI hint':
        'AI-hint',
    'Last year':
        'Vorig jaar',
    '✨  Ask AI':
        '✨  AI vragen',
    '✨  Ask AI…':
        '✨  AI vragen…',
    "Ask anything about your music, e.g. new favorites for a dance\nthat suit kids, or what last year's list lacks. The model plans,\nthe library is searched here, and the result can be rated.":
        'Vraag alles over je muziek, bijv. nieuwe favorieten voor een dans\ndie bij kinderen passen, of wat de lijst van vorig jaar mist. Het model plant,\ner wordt hier in de bibliotheek gezocht en het resultaat kan worden beoordeeld.',
    "Type a request about your music, e.g. “new favorites for LW CC RB JV that suit kids, mark last year's Kinder list”.":
        'Typ een vraag over je muziek, bijv. ‘nieuwe favorieten voor LW CC RB JV die bij kinderen passen, Kinder-lijst van vorig jaar markeren’.',
    'What are you looking for?':
        'Wat zoek je?',
    '✨  Ask':
        '✨  Vragen',
    '📂  Reference…':
        '📂  Referentie…',
    'Pick one or more playlists to compare with, instead\nof the one found by year and age class.':
        'Kies een of meer afspeellijsten om mee te vergelijken, in plaats\nvan de lijst die via jaar en leeftijdsklasse wordt gevonden.',
    '✨  Rate':
        '✨  Beoordelen',
    '➕  Add checked to…':
        '➕  Aangevinkte toevoegen aan…',
    '⭐  Wishlist':
        '⭐  Wensenlijst',
    '📋  Active deck':
        '📋  Actief deck',
    '🆕  New flat list':
        '🆕  Nieuwe platte lijst',
    '💾  Save M3U…':
        '💾  Opslaan als M3U…',
    '📄  Copy as text':
        '📄  Kopiëren als tekst',
    'Follow-up, e.g. “only the Cha Chas”':
        'Vervolgvraag, bijv. ‘alleen de Cha Cha’s’',
    '↪  Ask':
        '↪  Vragen',
    '↩  Back':
        '↩  Terug',
    'Show the result before the last question again':
        'Het resultaat van vóór de laatste vraag weer tonen',
    '📜  My rules':
        '📜  Mijn regels',
    '💬  Conversation with the model':
        '💬  Gesprek met het model',
    'Your answer…':
        'Je antwoord…',
    'Your last questions':
        'Je laatste vragen',
    'Rules for every question, e.g. “no titles under 2:30”, “no remixes”.':
        'Regels voor elke vraag, bijv. ‘geen titels korter dan 2:30’, ‘geen remixen’.',
    'Loading the whole repository…':
        'De hele repository wordt geladen…',
    'Tick the titles first (the ✔ column).':
        'Vink eerst titels aan (kolom ✔).',
    'How it read the request':
        'Zo begreep het de vraag',
    'Rating…':
        'Bezig met beoordelen…',
    'Every deck already holds a list — clear one first.':
        'Elk deck heeft al een lijst — maak er eerst een leeg.',
    'The active deck is a round/heat draw — pick a flat list, a wishlist or a new list.':
        'Het actieve deck is een loting per ronde en heat — kies een platte lijst, een wensenlijst of een nieuwe lijst.',
    'Whole repository':
        'Hele repository',
    'Previous result':
        'Vorig resultaat',
    'Result':
        'Resultaat',
    'added since %s':
        'toegevoegd sinds %s',
    'created since %s':
        'aangemaakt sinds %s',
    '%s → %d titles':
        '%s → %d titels',
    'on %s → %d titles':
        'op %s → %d titels',
    'not on %s → %d titles':
        'niet op %s → %d titels',
    'AI rated':
        'door de AI beoordeeld',
    'not rated':
        'niet beoordeeld',
    'No reference playlist found for %s. Pick one with 📂 Reference…, or name the year and age class.':
        'Geen referentie-afspeellijst gevonden voor %s. Kies er een met 📂 Referentie… of noem het jaar en de leeftijdsklasse.',
    'reference %s → %d marked':
        'referentie %s → %d gemarkeerd',
    'reference %s → %d left out':
        'referentie %s → %d weggelaten',
    'Playlists':
        'Afspeellijsten',
    'Which playlists do you mean? Name the event or the playlist.':
        'Welke afspeellijsten bedoel je? Noem het evenement of de lijst.',
    ' · %d not in the library':
        ' · %d niet in de bibliotheek',
    '%s (%d playlists)':
        '%s (%d afspeellijsten)',
    'Playlists read':
        'Gelezen afspeellijsten',
    'compare skipped: no reference list':
        'vergelijking overgeslagen: geen referentielijst',
    'sorted by %s':
        'gesorteerd op %s',
    'first %d':
        'de eerste %d',
    'Which time frame do you mean? This one I cannot read: %s':
        'Welke periode bedoel je? Deze kan ik niet lezen: %s',
    'duplicates → %d left out':
        'dubbele → %d weggelaten',
    'duplicates → %d marked':
        'dubbele → %d gemarkeerd',
    '%d titles match; the first %d are rated. Narrow the request to rate the rest.':
        '%d titels passen; de eerste %d worden beoordeeld. Maak de vraag nauwer om de rest te beoordelen.',
    'added %s':
        'toegevoegd %s',
    'created %s':
        'aangemaakt %s',
    '📂  %d playlists':
        '📂  %d afspeellijsten',
    'Reference playlists':
        'Referentie-afspeellijsten',
    "🧱  Build all caches for %d tracks…": "🧱  Alle caches voor %d nummers opbouwen…",
    "🧱  Build all caches for this track…": "🧱  Alle caches voor dit nummer opbouwen…",
    "the selected tracks": "de geselecteerde nummers",
    '📝  Analyze lyrics…':
        '📝  Songtekst analyseren…',
    "Transcribe the lyrics of every track of the music library on this\n"
    "computer (Whisper; already-transcribed tracks are skipped). Slow:\n"
    "about 40 s per track. Can be cancelled, results so far are kept.\n"
    "Feeds the lyrics search and the kid flag of 🤖 Ask AI.":
        "De songteksten van elk nummer in de muziekbibliotheek op deze\n"
        "computer uitschrijven (Whisper; al uitgeschreven nummers worden\n"
        "overgeslagen). Traag: zo'n 40 s per nummer. Afbreken kan altijd,\n"
        "wat klaar is blijft bewaard. Voedt het zoeken in songteksten en\n"
        "de kindermarkering van 🤖 Ask AI.",
    "📝  Lyrics transcribed": "📝  Songteksten uitgeschreven",
    "📝 Lyrics: %s": "📝 Songteksten: %s",
    "📝  Show lyrics…":
        "📝  Songtekst tonen…",
    "No transcript of this title yet: 📝 Analyze lyrics in ⚙ Settings makes one.":
        "Deze titel heeft nog geen transcriptie: 📝 Songtekst analyseren in ⚙ Instellingen maakt er een.",
    "📝  Lyrics — %s":
        "📝  Songtekst — %s",
    "Language: %s":
        "Taal: %s",
    "🚫 Not for kids (set by hand)":
        "🚫 Niet voor kinderen (handmatig gezet)",
    "✅ Fine for kids (set by hand)":
        "✅ Geschikt voor kinderen (handmatig gezet)",
    "✅ Fine for kids (lyrics analysis)":
        "✅ Geschikt voor kinderen (volgens de songtekstanalyse)",
    "🚫 Not for kids: the marked words":
        "🚫 Niet voor kinderen: de gemarkeerde woorden",
    "🚫 Not for kids: a word in its title":
        "🚫 Niet voor kinderen: een woord in de titel",
    "🟡 Maybe for kids: a word in its title":
        "🟡 Misschien voor kinderen: een woord in de titel",
    "No swear word heard. Whisper can mishear one: no hit is no proof.":
        "Geen scheldwoord gehoord. Whisper kan zich vergissen: geen treffer is geen bewijs.",
    "⚠ The transcriber got stuck in a loop: this is what it heard until then.":
        "⚠ De transcriptie bleef in een lus hangen: dit heeft ze tot dan gehoord.",
    "⚠ The transcriber could not read this file.":
        "⚠ De transcriptie kon dit bestand niet lezen.",
    "Skipped by its name (instrumental or karaoke).":
        "Overgeslagen vanwege de naam (instrumentaal of karaoke).",
    "%d tracks could not be transcribed:\n%s\n\nLeave them out of later lyrics runs? Otherwise every run tries them again. A repaired file is transcribed afresh either way.":
        "%d nummers konden niet worden getranscribeerd:\n%s\n\nBij latere songtekstrondes overslaan? Anders probeert elke ronde het opnieuw. Een gerepareerd bestand wordt hoe dan ook opnieuw getranscribeerd.",
    "⚠ The transcriber failed on this file, and it was left out of later lyrics runs by hand.":
        "⚠ De transcriptie mislukte bij dit bestand, en het is handmatig uit latere songtekstrondes gehaald.",
    "📝 %s transcripts (%s KB) are kept: Clean up does not remove lyrics.":
        "📝 %s transcripties (%s KB) blijven bewaard: opschonen verwijdert geen songteksten.",
    "🧑 Jugend: %d title(s) in this list are flagged not for kids — check whether they fit.":
        "🧑 Jugend: %d titels in deze lijst zijn gemarkeerd als niet geschikt voor kinderen — controleer of ze passen.",
    "🧑  Jugend rounds":
        "🧑  Jugendrondes",
    "No title in the Jugend rounds is flagged as not for kids.":
        "Geen titel in de Jugendrondes is gemarkeerd als niet geschikt voor kinderen.",
    "%d titles flagged not for kids — check whether they fit: %s":
        "%d titels gemarkeerd als niet geschikt voor kinderen — controleer of ze passen: %s",
    "%d titles maybe not for kids — check whether they fit: %s":
        "%d titels misschien niet geschikt voor kinderen — controleer of ze passen: %s",
    '🚫  Not for kids':
        '🚫  Niet voor kinderen',
    '✅  Fine for kids':
        '✅  Geschikt voor kinderen',
    '↺  As the lyrics analysis says':
        '↺  Zoals de songtekstanalyse zegt',
    'Analyze lyrics':
        'Songteksten analyseren',
    'The lyrics analysis is not available in this build.\nIt needs the faster-whisper add-on.':
        'De songtekstanalyse is in deze versie niet beschikbaar.\nZe heeft de faster-whisper-uitbreiding nodig.',
    'The lyrics analysis needs a speech model first: %s MB from\nhuggingface.co, downloaded once into the app\'s data folder.\n\nDownload it now?':
        'De songtekstanalyse heeft eerst een spraakmodel nodig: %s MB van\nhuggingface.co, eenmalig gedownload naar de gegevensmap van de app.\n\nNu downloaden?',
    'Downloading the speech model…':
        'Spraakmodel wordt gedownload…',
    'The speech model could not be downloaded:\n%s':
        'Het spraakmodel kon niet worden gedownload:\n%s',
    'The speech model is downloaded first: %s MB from huggingface.co.':
        'Eerst wordt het spraakmodel gedownload: %s MB van huggingface.co.',
    'lyrics':
        'songteksten',
    'All %s tracks already have their lyrics.':
        'Alle %s nummers hebben hun songtekst al.',
    'Transcribing lyrics…':
        'Songteksten uitschrijven…',
    'Lyrics analysis':
        'Songtekstanalyse',
    'tracks transcribed':
        'nummers uitgeschreven',
    ' · lyrics known for %d of %d':
        ' · songtekst bekend bij %d van %d',
    "Kids":
        "Kinderen",
    "Kids — 🚫 not for kids, ✅ fine, ✋ set by hand (right-click a\n"
    "title → 📝 Show lyrics). Empty: nobody has analysed the lyrics.":
        "Kinderen — 🚫 niet voor kinderen, ✅ geschikt, ✋ met de hand gezet (rechtsklik op een\n"
        "titel → 📝 Songtekst tonen). Leeg: de songtekst is nog niet geanalyseerd.",
    '🔀 Merge database':
        '🔀 Database samenvoegen',
    '🔀  Merge another database…':
        '🔀  Andere database samenvoegen…',
    'Bring in what another PC has (e.g. a Mac): its analysis, PD marks and\nkid flags set by hand, tag edits and play log; you tick which. Tracks\nare matched by the music itself, not the path. What this PC measured\nis kept; where both hold a different value of your own, you are asked.':
        'Haalt op wat een andere pc heeft (bijv. een Mac): de analyse, met de hand\ngezette PD-markeringen en kindermarkeringen, tagwijzigingen en het\nafspeellogboek; jij kiest wat. Nummers worden aan de muziek zelf herkend,\nniet aan het pad. Wat deze pc gemeten heeft, blijft; waar beide een andere\neigen waarde hebben, wordt het je gevraagd.',
    'Write the whole database (analysis and your own data) to one file,\ne.g. into Dropbox. On another PC, 🔀 Merge another database brings it in.':
        'Schrijft de hele database (analyse en je eigen gegevens) naar één bestand,\nbijv. in Dropbox. Op een andere pc haalt 🔀 Andere database samenvoegen hem binnen.',
    'The database is in %s.\n\nOn the other PC, ⚙ Settings → Analysis → 🔀 Merge another database… brings it in.':
        'De database staat in %s.\n\nOp de andere pc haalt ⚙ Instellingen → Analyse → 🔀 Andere database samenvoegen… hem binnen.',
    '⚗ Analysis (tempo, loudness, AI embeddings, lyrics …)':
        '⚗ Analyse (tempo, luidheid, AI-embeddings, songteksten …)',
    '🐂 Paso Doble highlights set by hand':
        '🐂 Met de hand gezette Paso Doble-highlights',
    '🧒 Kid flags set by hand':
        '🧒 Met de hand gezette kindermarkeringen',
    '🏷 Tag edits':
        '🏷 Tagwijzigingen',
    '📜 Play log':
        '📜 Afspeellogboek',
    'Paso Doble highlights':
        'Paso Doble-highlights',
    'kid flag':
        'kindermarkeringen',
    'tag edits':
        'tagwijzigingen',
    '★ Rating':
        '★ Waardering',
    'Classes':
        'Klassen',
    'Comment tags':
        'Commentaartags',
    '%s — %s MB, %s tables':
        '%s — %s MB, %s tabellen',
    'What should come into this database?':
        'Wat moet er in deze database komen?',
    'Table':
        'Tabel',
    'Columns':
        'Kolommen',
    'Rows':
        'Rijen',
    'Both databases hold different %s for “%s”.':
        'Beide databases hebben verschillende %s voor ‘%s’.',
    'This PC: %s':
        'Deze pc: %s',
    'The other database: %s':
        'De andere database: %s',
    'Do this for the next %d of the same kind':
        'Doe dit ook voor de volgende %d van dezelfde soort',
    "Take the other database's":
        'Die van de andere database nemen',
    "Keep this PC's":
        'Die van deze pc houden',
    'Reading the other database…':
        'De andere database wordt gelezen…',
    'Merging the database…':
        'Database wordt samengevoegd…',
    'Nothing to add: this database already has all of that.':
        'Niets toe te voegen: deze database heeft dat allemaal al.',
    'Not merged, the other database is too old for it:':
        'Niet samengevoegd, de andere database is daarvoor te oud:',
    'hand-set PD highlights':
        'met de hand gezette PD-highlights',
    'kid flags':
        'kindermarkeringen',
    'plays':
        'afgespeelde nummers',
    '(%s titles, %s rows)':
        '(%s nummers, %s rijen)',
    '(%s rows)':
        '(%s rijen)',
    'Library: show the lyrics of the selected title':
        'Bibliotheek: de songtekst van de gekozen titel tonen',
    'maybe not for kids (a swear word heard, the AI check disagrees)':
        'misschien niet voor kinderen (scheldwoord gehoord, de AI-controle is het er niet mee eens)',
    '🟡 Maybe for kids: a mild or sexual word':
        '🟡 Misschien voor kinderen: een mild of seksueel woord',
    '🟡 Maybe for kids: a swear word heard, the AI check disagrees':
        '🟡 Misschien voor kinderen: een scheldwoord gehoord, de AI-controle is het er niet mee eens',
    '🟡 Maybe for kids: the AI check marks it, the word lists heard nothing':
        '🟡 Misschien voor kinderen: de AI-controle markeert het, de woordenlijsten vonden niets',
    '🤖 AI check (Jev): %s':
        '🤖 AI-controle (Jev): %s',
    '🤖 AI check (Jev): no answer':
        '🤖 AI-controle (Jev): geen antwoord',
    '🤖  Ask Jev':
        '🤖  Jev vragen',
    '🤖  Asking Jev…':
        '🤖  Jev wordt gevraagd…',
    'Ask Jev':
        'Jev vragen',
    'Ask Jev whether this title suits children? Its name and its lyrics text go to OpenRouter (Jev), never its folder path.':
        'Jev vragen of deze titel geschikt is voor kinderen? De naam en de songtekst gaan naar OpenRouter (Jev), nooit het mappad.',
    'Jev did not answer:\n%s':
        'Jev heeft niet geantwoord:\n%s',
    'Analyze the lyrics of %s tracks?':
        'De songteksten van %s titels analyseren?',
    'Also analyze the lyrics of %s tracks?':
        'Ook de songteksten van %s titels analyseren?',
    '🎙 Whisper transcribes %s tracks on this computer (~%s min), below the priority of playback.':
        '🎙 Whisper zet %s titels op deze computer om in tekst (~%s min), met lagere prioriteit dan het afspelen.',
    '🤖 Jev then reads the new transcripts: their text and title go to OpenRouter (Jev).':
        '🤖 Daarna leest Jev de nieuwe teksten: die gaan met de titel naar OpenRouter (Jev).',
    '🤖 Jev only reads %s tracks transcribed before: their text and title go to OpenRouter (Jev).':
        '🤖 Jev leest alleen %s eerder omgezette titels: hun tekst en titel gaan naar OpenRouter (Jev).',
    '🤖 Jev is off (⚙ Settings → 🤖 AI): no AI kid check.':
        '🤖 Jev staat uit (⚙ Instellingen → 🤖 AI): geen AI-controle voor kinderen.',
    'The library search then finds what a title sings too.':
        'Dan vindt het zoeken in de bibliotheek ook wat er in een titel gezongen wordt.',
    'Asking Jev…':
        'Jev wordt gevraagd…',
    'Lyrics AI check':
        'AI-controle van de songteksten',
    'tracks checked':
        'titels gecontroleerd',
    'You can cancel anytime; results so far are kept.':
        'Je kunt altijd annuleren; wat tot dan klaar is, blijft bewaard.',
    '🌐  Online translate → EN':
        '🌐  Online vertalen → EN',
    '🌐  Translating…':
        '🌐  Bezig met vertalen…',
    '📝  Show original':
        '📝  Origineel tonen',
    'Online translate':
        'Online vertalen',
    'The online translators are refusing requests from this computer for now. Try again later.':
        'De online vertalers weigeren op dit moment verzoeken van deze computer. Probeer het later opnieuw.',
    'No connection to the online translators. Check the internet connection.':
        'Geen verbinding met de online vertalers. Controleer de internetverbinding.',
    'The online translators took too long. Try again later.':
        'De online vertalers deden er te lang over. Probeer het later opnieuw.',
    'The online translators answered with an error. Try again later.':
        'De online vertalers antwoordden met een fout. Probeer het later opnieuw.',
    'The online translators sent no translation back.':
        'De online vertalers stuurden geen vertaling terug.',
    'Shows the lyrics in English, translated online for free by Google\nTranslate, or by MyMemory when Google refuses. Only the lyrics text is\nsent, never the title or path; the translation is kept for the next\ntime. A second click shows the original.':
        'Toont de songtekst in het Engels, gratis online vertaald door Google\nTranslate, of door MyMemory als Google weigert. Alleen de songtekst wordt\nverstuurd, nooit de titel of het pad; de vertaling wordt bewaard voor de\nvolgende keer. Een tweede klik toont het origineel.',
    '🌐  Show English':
        '🌐  Engels tonen',
    '🎙  Transcribe again':
        '🎙  Opnieuw transcriberen',
    '🎙  Transcribing…':
        '🎙  Bezig met transcriberen…',
    "Lets Whisper listen to this title again, on this computer. The same\nengine hears the same text again; a transcript made on the Mac gets\nthis computer's engine, which may hear more. Jev's answer on the old\ntext is dropped.":
        'Laat Whisper deze titel opnieuw beluisteren, op deze computer. Dezelfde\nengine hoort weer dezelfde tekst; een transcriptie van de Mac krijgt de\nengine van deze computer, die meer kan horen. Het antwoord van Jev op de\noude tekst vervalt.',
    # 📝 the notepad (gui.notepad, gui.window.main_notepad)
    "📝  Notes":
        "📝  Notities",
    "Show / hide your notes (Ctrl+Shift+N)":
        "Je notities tonen / verbergen (Ctrl+Shift+N)",
    "📝 Notes shown":
        "📝 Notities getoond",
    "📝 Notes hidden":
        "📝 Notities verborgen",
    "Your own notes — Ctrl+B bold, Ctrl+I italic, Esc back to the list.":
        "Je eigen notities — Ctrl+B vet, Ctrl+I cursief, Esc terug naar de lijst.",
    "Bold (Ctrl+B)":
        "Vet (Ctrl+B)",
    "Italic (Ctrl+I)":
        "Cursief (Ctrl+I)",
    '<b>🔈 The music is set to %d %%.</b><br><br>Is that intended?':
        '<b>🔈 De muziek staat op %d %%.</b><br><br>Is dat zo bedoeld?',
    'Playback waits for your choice. If you keep it, you are asked again only after the fader has been at 100 %.':
        'Het afspelen wacht op je keuze. Houd je het volume, dan word je pas opnieuw gevraagd nadat de schuif een keer op 100 % stond.',
    '📄  Cartwall page 1':
        '📄  Cartwall-pagina 1',
    '📄  Cartwall page 2':
        '📄  Cartwall-pagina 2',
    '📄  Cartwall page 3':
        '📄  Cartwall-pagina 3',
    '📄  Cartwall page 4':
        '📄  Cartwall-pagina 4',
    "🎧  Pre-listen":
        "🎧  Voorbeluisteren",
    "🎧  Stop pre-listening":
        "🎧  Voorbeluisteren stoppen",
    "Not for kids":
        "Niet geschikt voor kinderen",
    "Maybe not for kids":
        "Misschien niet geschikt voor kinderen",
    "No transcript":
        "Geen transcriptie",
    "Fine":
        "In orde",
    "🧒  Show the titles…":
        "🧒  Titels tonen…",
    "🧑  Show the titles…":
        "🧑  Titels tonen…",
    "🧒  Titles on the kids' decks":
        "🧒  Titels van de kinderrondes",
    "🧑  Titles on the Jugend decks":
        "🧑  Titels van de jeugdrondes",
    "Target deck: %s":
        "Doeldeck: %s",
    "Index details (analyzed / total)":
        "Indexdetails (geanalyseerd / totaal)",
    "analysis incomplete":
        "analyse onvolledig",
    "all analysed ✓":
        "alles geanalyseerd ✓",
    "Rounds":
        "Rondes",
    "Music source":
        "Muziekbron",
    "∅ orange tab: the earlier editions had no list of this competition":
        "∅ oranje tabblad: eerdere edities hadden geen lijst van deze wedstrijd",
    "On: a double-click in a deck puts the title on the speakers at\nonce — what a party wants.\nOff: it is only CUED on the player (loaded, shown, silent) and ⏯\nstarts it — what a heat wants, where the music begins when the\ncouples are on the floor and not a moment earlier.":
        "Aan: een dubbelklik in een deck zet het nummer meteen op de luidsprekers\n— wat een feest wil.\nUit: het wordt alleen KLAARGEZET op de speler (geladen, getoond, stil) en ⏯\nstart het — wat een heat wil, waar de muziek begint als de\nparen op de vloer staan en geen moment eerder.",
    "🔎  Similar to a file…":
        "🔎  Vergelijkbare nummers bij een bestand…",
    '🤖 Colours and font chosen.':
        '🤖 Kleuren en lettertype gekozen.',
    '🖼 Landscape painted.':
        '🖼 Landschap geschilderd.',
    'The picture and the question':
        'De afbeelding en de vraag',
    'The picture to paint again':
        'De afbeelding om opnieuw te schilderen',
    'Requested':
        'Aangevraagd',
    "On the DJ's playlist — up next":
        'In de playlist van de DJ — komt als volgende',
    'You have already asked for this title':
        'Dit nummer heb je al aangevraagd',
    '⛔ %(ip)s asked a second time for the same title':
        '⛔ %(ip)s vroeg hetzelfde nummer een tweede keer aan',
    "At 100 %%: each click takes back %g dB of the cut 🔊 Equalize volume put on a 🎶 background pad":
        "Op 100 %%: elke klik neemt %g dB terug van de verlaging die 🔊 Volume gelijktrekken op een 🎶 achtergrondpad zette",
    '↺  Reset window layout':
        '↺  Vensterindeling herstellen',
    "Puts every divider back where it was on the first start: the\nplayer panel, the playlist columns, the wishlists and the 🎛\ncartwall's width. It happens at once; Cancel does not undo it.":
        'Zet elke scheidingslijn terug waar die bij de eerste start stond: het\nspelerpaneel, de playlistkolommen, de wensenlijsten en de breedte van\nde 🎛 cartwall. Dit gebeurt meteen; Annuleren maakt het niet ongedaan.',
    'Reset window layout':
        'Vensterindeling herstellen',
    'Put every divider of the window back where it was on the first start? This happens at once.':
        'Elke scheidingslijn van het venster terugzetten waar die bij de eerste start stond? Dit gebeurt meteen.',
    '📐 Window layout reset to the default':
        '📐 Vensterindeling hersteld naar de standaard',
    'Show the panel on the left again':
        'Het paneel links weer tonen',
    'Fold the panel on the left away,\nfor more room for the playlists':
        'Het paneel links inklappen,\nvoor meer ruimte voor de playlists',
    '◂ Panel folded away — the ▸ at the bottom left brings it back':
        '◂ Paneel ingeklapt — de ▸ linksonder haalt het terug',
    '▸ Panel back':
        '▸ Paneel terug',
}
