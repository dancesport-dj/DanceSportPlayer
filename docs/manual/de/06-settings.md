# 6 · Einstellungen

[Zurück zur Übersicht](README.md) · zurück: [Tags](05-tags.md)

Öffne **⚙ Einstellungen** unten im Wiedergabe-Bereich. Die Änderungen gelten,
sobald du auf **OK** klickst. Erscheinungsbild, Akzentfarbe, Sprache und das
Audio-Backend werden beim Start gelesen: für diese fragt die App nach einem
Neustart.

Die Reiter, der Reihe nach: **⚙ Allgemein**, **📚 Bibliothek**, **📁 Pfade**, **🎨 Aussehen**,
**🔊 Ton**, **🎚 Equalizer**, **▶ Player**, **🎛 Cartwall**, **🔈 Ansagen**, **⚗ Analyse**, **🗄 Datenbank**, **🎛 Spiel-Sets** und
**📦 Hallenpaket**. Die volle App ergänzt **🎵 Prüfungen**, die
Schwellenwerte ihrer Musikprüfung; der Player blendet ihn aus. Öffnest du
die Einstellungen wieder, stehen sie auf dem Reiter, auf dem du sie
geschlossen hast, bis die App beendet wird.

Die Reiter stehen als Liste links; ein Klick öffnet einen.

**🔎 Einstellung finden…** über der Liste findet eine Einstellung an ihrem
Text, auf jedem Reiter: Es öffnet den Reiter und markiert die Zeile
dunkelgelb. ▸ Erweitert klappt auf, sobald ein Treffer darin steht. Alle anderen
Treffer auf allen Reitern sind hellgelb markiert, solange der Text im Feld
steht. **Enter** springt zum nächsten Treffer, **Esc** leert das Feld und
nimmt die Markierungen weg. Solange es Treffer gibt, zeigt
die Liste nur die Reiter mit einem Treffer, jeweils mit ihrer Anzahl; ein
Klick springt zum ersten Treffer des Reiters.

Eine Einstellung, die vom Auslieferungszustand abweicht, zeigt ihren Text
blau: So fällt ein geänderter Wert
auf, ohne dass man jeden Reiter öffnen muss; der Hinweis unten links
sagt das. Ihr Tooltip endet mit dem Standardwert, etwa *Standard: 10
%*. Ein **↺ Auf Standard zurücksetzen** färbt die Werte, die es zurücksetzt,
wieder normal.

Lassen sich die Einstellungen nicht schreiben (der Einstellungsordner ist
schreibgeschützt oder die Festplatte voll), sagt die Statusleiste jedes Mal
*⚠️ Die Einstellungen konnten nicht gespeichert werden*, und beim ersten Mal
in einer Sitzung sagt es auch ein Fenster und nennt die Datei. Die
Änderungen gelten trotzdem, bis die App beendet wird.

## Allgemein

Der Reiter **⚙ Allgemein**.

| Einstellung | Macht |
|---|---|
| **App-Modus** | Welche Seite der App zu sehen ist: *Beides*, *Nur Planer* oder *Nur Player*. Zurückschalten bringt alles wieder. Ein Deck, das noch ein geplantes Raster zeigt, wird unter *Nur Player* zu seiner Spielreihenfolge: dieselben Titel in derselben Reihenfolge, die Runden als ───-Streifen, ohne Plätze. Zurückschalten bringt das Raster nicht wieder. Der Player-Build hat diese Zeile nicht. |
| **📱 Handy-Fernbedienung** | **📱 Server starten** startet die Handy-Fernbedienung und öffnet ihr Fenster über den Einstellungen. Solange sie läuft, heißt der Knopf **📱 Server stoppen**. Siehe [Kapitel 4](04-playing.md#-die-handy-fernbedienung). |
| **🎛 DJ-Controller** | **🎛 Einrichten…** öffnet das Fenster für einen USB-MIDI- oder HID-Controller. Siehe [Kapitel 4](04-playing.md#-ein-dj-controller). **⌨ Tasten…** legt dieselben Aktionen auf Tasten und enthält auch die Tasten der Cartwall, siehe [Kapitel 4](04-playing.md#-pult-tasten). |
| **🐞 Fehlerberichte senden** | Nur in Builds, die sie senden können. Stößt die App auf einen Fehler, schickt sie die technischen Details an den Entwickler: den Fehler, die letzten Protokollzeilen, das System und die App-Version. Nie deine Musik oder Wiedergabelisten. Standardmäßig aus. |
| **🐞 Fehler & Ideen** | Keine Einstellung: ❔ ▸ ℹ Über… verlinkt auf ein neues GitHub-Issue für einen Fehler oder eine Funktion, die du dir wünschst, und nennt eine Mailadresse für alle ohne GitHub-Konto. |
| **🔔 Nach neuen Versionen suchen** | Einmal pro Start bei GitHub (api.github.com) fragen, ob ein neueres Release erschienen ist, und es einmal mit einem Link zur Downloadseite ankündigen. Die Anfrage enthält nichts über dich oder deine Musik; GitHub sieht die IP-Adresse, von der sie kommt. Heruntergeladen oder installiert wird nur, wenn du es willst: Beim Windows-Player, der mit seinem Setup installiert ist, beim Linux-Player in einem Ordner, in den du schreiben darfst, und beim Mac-Player (Apple-Chip) in einem Programme-Ordner, in den du schreiben darfst, bietet die Meldung auch **Herunterladen und installieren** an. Der Download kommt aus dem Release auf github.com und wird gegen die SHA-256 geprüft, die GitHub dazu nennt; nach deinem OK schließt sich das Programm wie mit ✕, die neue Version wird eingespielt und startet. Auf dem Mac fragt macOS danach wieder nach dem Zugriff auf deine Musikordner, wie nach jeder neuen Version; blockiert es den Start, öffnen sich die Systemeinstellungen bei Datenschutz & Sicherheit, wo **Trotzdem öffnen** ihn erlaubt. Standardmäßig aus; der erste Start fragt. Gilt ab dem nächsten Start. ❔ ▸ ℹ Über… ▸ **🔔 Nach Updates suchen** fragt sofort, auch wenn diese Einstellung aus ist. |

## Bibliothek

Der Reiter **📚 Bibliothek**: die Ordner, die die Bibliothek liest, und
was ein Doppelklick auf einen Titel darin tut.

![Einstellungen, Reiter Bibliothek](../img/settings-library.png)

Die **Favoriten-Bibliothek** wird bei jedem Start eingelesen und füllt
📚 die Bibliothek, siehe [Kapitel 1](01-getting-started.md#der-app-deine-musik-zeigen).
Der **gesamte Musikbestand** hält alles andere, was du besitzt.
**🔄 Musikbestand nach neuen Titeln durchsuchen** liest im Hintergrund die Tags
seiner neuen und geänderten Dateien, damit 🌐 Ganze Bibliothek jeden
Titel kennt.

**Ausgeschlossene Ordner**, einer pro Zeile (oder über **Hinzufügen…**
gewählt), halten einen Ordner samt allem darunter aus der Bibliothek
heraus: ⭐ Favoriten und 🌐 Ganze Bibliothek lassen diese Titel in der
Liste, der Suche und den Vorschlägen weg. Auf der Platte ändert sich
nichts. Eine Änderung wirkt ab dem nächsten Start, die App bietet den
Neustart an.

**📂 Doppelklick auf einen Titel in 📚 der Bibliothek**: Was ein Doppelklick beim Planen in 📚 der Bibliothek und in den Listen unter 🏆 Turniere tut: **Nichts** (ab Werk; ▶ spielt den Titel), **In externem Player öffnen** (das Programm, mit dem dein System Musik abspielt, auf dem Mac Musik; dann auch für eine Deckzeile beim Planen und in den Dialogen) oder **Tags bearbeiten** (der [🏷 Tags-Editor](05-tags.md#den-editor-öffnen), geöffnet auf dem Feld der Spalte, auf die du doppelgeklickt hast; dort wählst du, was Speichern in die Datei schreibt). Beim Planen spielt ein Doppelklick auf eine Deckzeile den Titel im Mini-Player, außer *In externem Player öffnen* ist gewählt. Rechtsklick bietet immer alles davon, und im Abspielmodus spielt oder legt ein Doppelklick den Titel immer bereit.

## Pfade

Der Reiter **📁 Pfade**.

![Einstellungen, Reiter Pfade](../img/settings-paths.png)

Die Musikordner stehen unter [📚 Bibliothek](#bibliothek); die übrigen beschreibt
[Kapitel 1](01-getting-started.md#der-app-deine-musik-zeigen). Zwischen ihnen
sitzt das **Wiedergabelisten-Dateiformat**: *UTF-8 (.m3u)*, *UTF-8 mit BOM (.m3u)*
oder *UTF-8 (.m3u8)*, siehe
[Kapitel 3](03-playlists.md#das-wiedergabelisten-dateiformat).

**🏅 Hintergrund: Einmarsch & Siegerehrung** sammelt die Musik für den
Einmarsch der Paare und die Siegerehrung in einer eigenen Kategorie der
Bibliothek. Ein Titel gehört dazu, wenn eines der Wörter, durch Komma
getrennt, in seinem Datei- oder Ordnernamen, seinem Titel oder seinem
Kommentar steht: ab Werk *Einmarsch, Siegerehrung, Entrance, Award,
Ceremony*. Groß- und Kleinschreibung spielen keine Rolle, und ein Teil
eines Wortes reicht: *Award* findet auch *(Background Award)*. Jeder Titel
in den Ordnern darunter, einer pro Zeile, gehört ebenfalls dazu. Diese
Titel stehen unter 🏅 im Kategoriefilter der Bibliothek und bleiben aus
erzeugten Wiedergabelisten heraus. Die Kategorie hat Vorrang vor einem
🎶 Hintergrund-Ordner.

## Aussehen

Der Reiter **🎨 Aussehen**.

![Einstellungen, Reiter Aussehen](../img/settings-look.png)

- **🎨 Erscheinungsbild**: eine Liste aller Looks, jeder mit einem Bild des
  Hauptfensters darin neben der Liste.
  - **Standard**: das klassische *Hell*, die Vorgabe, und *Dunkel* für eine
    dunkle Halle. Sie
    behalten die Emoji auf den Knöpfen und nehmen die Akzentfarbe von unten.
  - **Plattform-Looks**: Windows 11, macOS und Linux GNOME, jeweils hell und
    dunkel. Jeder Look lässt sich auf jedem System wählen.
  - **Pult-Looks**: *Konsole*, *Carbon*, *Neon* und *Studio*, dunkel wie ein
    Mischpult.
  - **Modern Looks**: *Graphit*, *Mitternacht*, *Aurora*, *Papier* und zwei
    Looks mit hohem Kontrast, vor allem auf Lesbarkeit hin ausgesucht.

  Ein Look gestaltet Knöpfe, Felder, Reiter und Menüs neu, bringt seine eigene
  Schrift und Akzentfarbe mit und tauscht die Emoji auf den Knöpfen gegen
  gezeichnete Symbole. Warnungen bleiben in jedem Theme rot.
  - **Eigene Looks**: Looks, die du selbst baust, gespeichert auf diesem
    Computer. **＋ Neuer Look…** kopiert den markierten Look (*Hell* und
    *Dunkel* beginnen bei *Papier* und *Graphit*) und öffnet den Editor: jede
    Farbe, die Ecken, der Stil von Knöpfen, Reitern und Fokus und die Schrift,
    mit einer Live-Vorschau daneben. Text, der sich zu schwach von seinem
    Hintergrund abhebt, wird als Warnung gelistet. **✎ Bearbeiten…** und
    **🗑 Löschen** ändern oder entfernen einen eigenen Look,
    **Exportieren…** speichert einen als `.json`-Datei und **Importieren…**
    fügt einen hinzu, den dir jemand gegeben hat. Diese Knöpfe speichern
    sofort. Änderst du den Look, in dem die App läuft, bietet sie beim
    Schließen der Einstellungen mit OK einen Neustart an.
- **🔠 Schriftgröße**: jeder Text der App, Menüs und Tabellen
  eingeschlossen, mit 90 %, 100 % (die Vorgabe), 105, 110, 115, 130 oder
  150 %. Bei 90 % wird der Text kleiner und die Knöpfe behalten ihre Größe;
  über 115 % wachsen die Knöpfe mit. Gilt ab dem Start der App, wie das
  Erscheinungsbild.
- **📐 Bildschirm**: *Automatisch* (die Vorgabe), *Normale Ansicht*
  oder *Kompakte Ansicht*.
  Kompakt ist die Form für einen 12-13″-Laptop: eine leere Wunschliste startet
  zugeklappt, die Bibliothek behält Platz für sechs Zeilen, die Decks starten
  in der 🗜 kompakten Kopfansicht, bis du selbst eine wählst, und die
  Titelzeilen sind niedriger. *Automatisch* nimmt Kompakt, wenn der Bildschirm
  weniger als 800 Pixel Höhe frei lässt, z. B. 1366 × 768 oder ein
  1080p-Bildschirm bei 150 %. *Automatisch* entscheidet neu, wenn das
  Fenster auf einen Bildschirm anderer Größe wandert; nur das Zuklappen der
  Wunschliste wird beim Start entschieden. Eine Änderung hier bietet einen
  Neustart an.
- **🎚 Akzentfarbe**: das Blau der Knöpfe, Regler und des Player-Bereichs,
  für *Hell* und *Dunkel*. **↺ Standardblau** setzt es zurück. Farben, die
  etwas bedeuten, etwa rote Warnungen, behalten ihren Ton.
- **🌐 Sprache**: English, Deutsch, Español, Nederlands oder Русский.
  Titelnamen und alles, was aus deinen Dateien gelesen wird, bleiben, wie sie
  sind.
- **Deutsche Tanz- und Rundennamen auch in einer anderssprachigen
  Oberfläche**: *Langsamer Walzer*, *Vorrunde*, *Eintanzen* statt *Slow
  Waltz*, *Round 1*, *Practice*. Der Präsentationsbildschirm und die
  aufgenommenen Ansagen sind dann ebenfalls deutsch.

Erscheinungsbild, Akzentfarbe und Sprache wirken nach einem Neustart.

- **⛶ Uhr im Vollbild**: die Uhr in der Statusleiste, solange das Fenster im
  [Vollbild](01-getting-started.md#-vollbild) ist: **Datum und Uhrzeit** (die
  Vorgabe), **Nur die Uhrzeit** (20:45:12) oder **Aus**, dann gibt es keine
  Uhr. Sie wechselt innerhalb einer Sekunde nach dem Speichern.
- **↺ Fensteraufteilung zurücksetzen** (unten rechts): setzt jede Trennlinie
  dorthin zurück, wo sie beim ersten Start war. Spieler-Panel,
  Playlist-Spalten, Wunschlisten und 🎛 Cartwall bekommen ihre erste Breite
  wieder. Fenstergröße, Anzahl der Playlists und eingeklappte Listen bleiben,
  wie sie sind. Es geschieht, sobald du mit Ja bestätigst; *Abbrechen* macht
  es nicht rückgängig.
- **🖥 Präsentation**: die Farben der
  [Präsentation](04-playing.md#-präsentation). *Default* ist die schwarze
  Hallenanzeige. *Light* ist cremefarbenes Papier mit warmer brauner Schrift,
  für einen hellen Raum. Eine offene Präsentation wechselt, sobald du
  speicherst.

## Ton

Der Reiter **🔊 Ton**: die Engine und was an die Anlage geht, einmal je
Saal eingestellt. Oben stehen die [🔈 Ausgänge](#-ausgänge), der Teil, der
sich mit dem Saal ändert; das Audio-Backend, nur einmal gesetzt, steht
zuletzt vor ⏩ Tempo.

| Einstellung | Macht |
|---|---|
| **🔊 Pegel angleichen** | Ab Werk an. Gleicht die Lautheit zwischen den Titeln an; braucht die Lautheitsanalyse (⚙ Einstellungen ▸ ⚗ Analyse). Dabei bleibt der True Peak jedes Titels bei höchstens −1 dBTP: ein leiser Titel, der beim Anheben übersteuern würde, wird weniger angehoben, und einer, der über die Grenze gemastert ist, wird leiser. Ein Titel, den eine ältere Version gemessen hat, wird im Hintergrund neu gemessen. 🎶 Hintergrund-Pads der Cartwall werden genauso angeglichen, damit die Pausenmusik nicht lauter oder leiser einsetzt als der Titel davor; Jingles behalten ihren eigenen Pegel. Ein Schalter für alle Listen und alle Spiel-Sets. |
| **📊 Pegel angleichen auf** | Die Lautheit, auf die 🔊 Pegel angleichen jeden Titel bringt: −14 LUFS (der Pegel der Streamingdienste, die Vorgabe), −12, −10 oder −9 LUFS. Die meisten Tanztitel sind lauter als −14 und werden darauf leiser gemacht. Ist der Abend zu leise, obwohl der Verstärker schon am Anschlag steht, wähle einen lauteren Wert: Die lauten Titel werden dann weniger abgesenkt. Ein leiser Titel wird nie über −1 dB unter Vollaussteuerung angehoben. Gilt ab dem nächsten Titel. Nur zu sehen, solange 🔊 Pegel angleichen an ist. |
| **🔇 Die Soundkarte zwischen den Titeln freigeben** | Eine Onboard-Soundkarte legt ein Rauschen auf die Anlage, solange eine App sie offen hält. Diese Einstellung gibt das Gerät nach ein paar Sekunden Stille zurück. Der Preis ist ein leises Klicken, wenn der nächste Titel startet, schalte sie also nur ein, wenn du das Rauschen hörst. |
| **🔕 Systemklänge stummschalten, solange der Abend läuft** | Kein Fehler- und kein Benachrichtigungston über die Lautsprecher. Die Systemklänge kommen zurück, wenn du die App schließt. |
| **🔊 Audio-Backend** | Die Engine, über die jeder Titel spielt. Unter Windows: *FFmpeg* (die Vorgabe) oder *Windows Media Foundation*. Ändere es nur, wenn ein Titel nicht spielt oder ein Tempowechsel eine Lücke reißt. Wirkt nach einem Neustart. |
| **⏩ Tempo** | Wie die Musik ihre Tonhöhe hält, wenn sich der Tempo-Regler bewegt, bei jedem Titel. *Qt (Standard)* (die Vorgabe) ist Qts eigene Dehnung; jeder Tempowechsel hinterlässt eine kurze Lücke. Wo die App das Tempo selbst macht (mit eingeschaltetem 🎚 Equalizer und auf einem Kanalpaar wie „Out 3/4“), springt Signalsmith ein, dieselbe Dehnung. Mit *Signalsmith* macht die App das Tempo jedes Titels selbst, schont die CPU, ein Wechsel ohne Lücke. *Rubber Band* hält Schlagzeug-Anschläge knackiger, kostet aber deutlich mehr CPU; es läuft in ffmpeg und ist ausgegraut, wenn dieses ffmpeg keins hat. |

### 🔈 Ausgänge

Wo welcher Teil des Abends zu hören ist. Jeder Ausgang, den das
Betriebssystem listet, lässt sich wählen, unter Windows, macOS und Linux.

![Einstellungen, Reiter Ton mit den Ausgängen](../img/settings-sound.png)

| Ausgang | Spielt |
|---|---|
| **🎵 Musik** | Die Titel. *Systemstandard (folgt dem System)* geht dorthin, wohin Windows seinen Ton schickt. |
| **🎧 Vorhören** | ▶ in der 📚 Bibliothek und im Bereich 🏆 Turniere, mit einem eigenen Mini-Player, während die Musik weiterläuft. Siehe [Kapitel 4](04-playing.md#-vorhören-über-kopfhörer). |
| **🎛 Cartwall** | Die Pads. |
| **🔈 Ansagen** | Die gesprochenen Ansagen. |

- Jeder Ausgang außer der Musik beginnt auf **Wie die Musik**.
  *Systemstandard* hält einen davon auf dem Standard fest, während die Musik
  woanders spielt.
- Auf einer Soundkarte mit mehreren Ausgängen kann jedes Paar, das das System
  als eigenes Gerät zeigt („Out 3/4“ neben „Out 1/2“), eine eigene Quelle
  bekommen. Ein Gerät, das Windows als *ein* Mehrkanalgerät
  listet, bietet für jede Quelle, die Musik eingeschlossen, „<Karte> — Out
  3/4“ an. Auf einem solchen Kanalpaar macht die App das Tempo selbst
  (siehe ⏩ Tempo oben), die Tonhöhe bleibt also;
  das kostet etwas mehr CPU.
- Eine Karte, die nicht angeschlossen ist, spielt mit einer Meldung auf dem
  Systemstandard, und der Ton geht zurück auf die Karte, sobald sie wieder da
  ist. Wird die Karte der Musik ausgesteckt, während ein Titel läuft, hält die
  Musik an und eine Meldung sagt es; ▶ spielt dann auf dem Systemstandard. Das Vorhören ist die Ausnahme, wenn dieser Standard der Ausgang der
  Musik ist: es wird abgelehnt, damit nichts, was für die Kopfhörer gedacht
  ist, über die Anlage geht. Mit nur einem Ausgang gibt es keinen anderen zur
  Wahl, und das Vorhören spielt dort.
- Windows gibt einer neu angesteckten Karte manchmal eine neue Nummer, aus
  `2- ESI Audio Device` wird `3- ESI Audio Device`. Die App findet die Karte
  dann an ihrem Namen wieder, solange nur eine angeschlossene Karte so
  heißt.
- Solange die Karte für die 🎵 Musik angeschlossen ist, zeigt die
  Statusleiste ihren Namen. Ein Klick darauf öffnet diesen Reiter.
- Eine Änderung an einem Ausgang wird sofort behalten und angewendet, ohne
  Neustart und ohne OK (siehe die Profile unten).

#### 🎧 Audio-Profile

Ein Profil ist ein gespeicherter Satz der Ausgänge oben. Zwei gibt es immer,
und sie lassen sich nicht löschen:

- **Main**, der Saal: Musik auf der PA, Vorhören auf dem Kopfhörer.
- **Rehearsal**, das Übungsprofil zum Vorbereiten des Abends: alles auf dem
  Kopfhörer, und der Saal hört davon nichts.

**💾 Speichern unter…** legt die Ausgänge, wie sie gezeigt werden, unter einem
neuen Namen ab, als eigenes Saal-Profil. **🗑 Löschen** entfernt eines deiner
eigenen nach einer Rückfrage, und Main übernimmt mit seinen Ausgängen; für
Main und Rehearsal ist es ausgegraut. Die Auswahl **Profil** schaltet um.
Änderst du einen Ausgang, änderst du das gezeigte Profil. Eine Änderung,
**Speichern unter…** und **Löschen** werden sofort behalten und angewendet,
damit ein Abbrechen oder ein Absturz kein eingerichtetes Gerät verliert; die
Wahl eines anderen Profils wartet auf OK. Eine Einstellungsdatei ohne aktives
Profil öffnet auf Main.

Die Statusleiste zeigt das aktive Profil: **🔊** für ein Saal-Profil, **🎧**
für Rehearsal. Ein Klick darauf öffnet die Liste der Profile, ohne Umweg über
⚙ Einstellungen; bei zweien liegt das andere schon unter dem Mauszeiger,
zwei Klicks schalten also um. Am Fuß der Liste steht das rote
[**⏹ Alle Musik stoppen**](04-playing.md#-alles-stopp-sofort-stille).

Das aktive Profil bleibt über einen Neustart erhalten, auch Rehearsal. Damit
ein vergessenes Rehearsal den Saal nicht stumm macht:

- 🚦 Bereit? zeigt die Audioausgänge rot, solange es an ist.
- Beim Start des Abspielens nennt eine rote Meldung es.

## Equalizer

Der Reiter **🎚 Equalizer**: je ein Reiter für 🎵 die Musik, 🔈 die Stimme
(die Ansagen) und 🎧 das Vorhören. Schalte ihn ein, wähle eine Vorgabe oder verschiebe die fünf Bänder (Low-Cut, Bass, untere Mitten, Präsenz, Höhen). Der Low-Cut nimmt alles unter der Frequenz weg, die du in seiner Liste wählst: *Aus*, 30, 60, 80, 100 oder 150 Hz (100 Hz auf dem Reiter Stimme, 30 Hz auf den anderen). Ein ausgeschaltetes Band ist ausgegraut. Ein Doppelklick auf den Regler eines Bands setzt es auf 0 dB zurück; ein Doppelklick auf seine Anzeige lässt dich den Wert eintippen. *Bypass* vergleicht mit und ohne (Ausschalten des EQ nimmt den Haken weg), *Erweitert* öffnet Frequenz und Breite jedes Bands. Eine Anhebung ist in voller Stärke zu hören; nur Spitzen, die übersteuern würden, werden abgefangen, der Rest der Musik bleibt so laut wie vorher. 💾 behält die vier Verstärkungen als eigene Vorgabe, auf jedem Reiter wählbar; 🗑 löscht die gezeigte eigene Vorgabe. Nur mit dem FFmpeg-Backend. Beim Einschalten des Musik-EQ fragt die App einmal, weil sie dann das Tempo selbst macht (siehe ⏩ Tempo auf dem Reiter [🔊 Ton](#ton)). Alles ist sofort zu hören; Ein- und Ausschalten lässt eine kurze Lücke. Dieselben Reiter öffnet das [🎚](04-playing.md#die-player-karte) am Player.

![Einstellungen, Reiter Equalizer](../img/settings-equalizer.png)

## Player

Der Reiter **▶ Player**: wie sich der Player verhält und seine Karte.

| Einstellung | Macht |
|---|---|
| **▶️ Doppelklick startet den Titel** | Ab Werk aus. An, spielt ein Doppelklick auf eine Deckzeile den Titel sofort, wie es eine Party braucht. Aus, legt er ihn nur bereit (geladen, angezeigt, stumm), und ⏯ startet ihn, wie es eine Gruppe braucht. Ein Schalter für alle Listen und alle Spiel-Sets. |
| **↩ Titelposition merken** | Ab Werk aus. An, startet ein Titel, den du verlassen hast, wieder an dieser Stelle und kommt dabei über eine Sekunde hoch, statt mit voller Lautstärke einzusetzen (ein Paso Doble setzt abrupt ein). Die Zeile zeigt **↩ mm:ss**, in einem Deck, einer Party-Liste oder einer Wunschliste. Die Marken werden vergessen, wenn die App schließt und wenn du den Schalter ausschaltest. Ein Titel, der kürzer als 10 s lief oder in seinen letzten 10 s angehalten wurde, bekommt keine Marke: Dort gibt es nichts, wohin man zurückkehren könnte. |
| **🔁 Am Ende von vorn** | Ab Werk an. Nach dem letzten Titel einer Liste folgt wieder der erste, so läuft eine Party weiter, auch wenn niemand am Pult steht. Das 🏁 Ende einer Runde bleibt, wie es ist: Es wartet weiter auf dich. Braucht ⏭ Automatisch weiter und ist ausgegraut, solange 🗑 *Gespielte Titel aus der Liste entfernen* an ist. |
| **🗑 Gespielte Titel aus der Liste entfernen** | Ab Werk aus. An, verlässt ein Titel, der bis zu seinem Ende lief, seine Liste: Eine Party-Liste oder Wunschliste verliert die Zeile, in einem Deck wird der Platz geleert. Ein Titel, den du mit ⏭ überspringst, mit 🔉↓ ausblendest oder mit der ⏸ Pausentaste beendest, bleibt stehen, ebenso einer, der unter 🔁 wiederholt wird. ↶ Rückgängig holt einen Titel zurück. |
| **🎧 Vorhör-Player** | Ein Mini-Player (Spulen, Springen, Lautstärke) schwebt über dem Deck, wenn du auf ein ▶ in einer Zeile klickst. |
| **🖼 Cover anzeigen** | Ein Cover neben dem Titel auf der Player-Karte. Es nimmt das eigene Bild der Wiedergabeliste (`#EXTIMG`), eine Cover-Datei im Ordner oder das Bild in der MP3. |
| **〰 Wellenform anzeigen** | Die [Wellenform](04-playing.md#-die-wellenform) des Titels auf der Player-Karte anstelle des Suchbalkens. |
| **〰 Darstellung der Wellenform** | **Mittlerer Pegel**, die Vorgabe: wie laut jeder Abschnitt insgesamt ist. **Lauteste Stellen**: die höchste Spitze in jedem Abschnitt. |
| **➕ − / + neben den Reglern für Lautstärke und Tempo** | Ab Werk an. Ein − und ein + neben dem Lautstärkeregler des Players und der Cartwall: 2 % je Klick, gehalten gleiten sie. Ein Doppelklick auf die %-Anzeige lässt dich einen Wert eintippen. Steht der Regler auf 100 %, gibt jeder Klick auf + 1 dB von dem zurück, um das 🔊 Pegel angleichen den Titel leiser gemacht hat, bis zu seinem eigenen Pegel; auf der Cartwall bei jedem 🎶 Hintergrund-Pad, das gerade spielt. Die − / + neben dem Tempo-Regler (0,1 % je Klick) kommen und gehen mit ihnen. |
| **⏱ Titel über einer Stunde** | Wie Player und Mini-Player einen Titel zeigen, der länger als 59 Minuten ist, etwa einen langen Mix: **1:04:00 (Stunden)**, die Vorgabe, oder **64:00 (Minuten)**. |
| **▶ Player-Position** | Wo die Player-Karte steht: *neben den Wiedergabelisten*, am Kopf des Wiedergabe-Bereichs, oder *über den Wiedergabelisten*, als ein breiter Streifen über den Decks. |

### ▸ Erweitert: Absenken, Ausblenden und Feier

Unter den Zeilen zur Stimme eingeklappt: die meisten Abende laufen mit den
Vorgaben. Ein Klick auf **▸ Erweitert: Absenken, Ausblenden und Feier**
öffnet drei Gruppen: **🔉 Absenken und Stummschalten**, **🌅 Titel ein- und
ausblenden** und [🥇 Feier](#-feier-die-musik-spielt-weiter).

**🔉 Absenken und Stummschalten**

| Einstellung | Macht |
|---|---|
| **🔉 Absenken auf** | Wie weit 🔊 Absenken alles leiser macht, auf der Player-Karte, im Mini-Player und auf dem Präsentationsbildschirm: 10 % ab Werk (etwa −20 dB), 0 % (Stille) bis 90 %. Eine Änderung gilt auch für ein Absenken, das gerade an ist. |
| **🔈 Unter Ansage oder Pad absenken über … wieder hoch über** | Wie schnell die Musik Platz macht, wenn die Ansage spricht oder ein 🎛 Cartwall-Pad spielt, und wie schnell sie danach zurückkommt: ab Werk 2 s hinunter und 2 s hinauf, je 0,1 bis 5 s. Der Knopf 🔉 Absenken hat ein eigenes, kürzeres Ausblenden, siehe 🔇 unten. |
| **🔇 Duck- und Stumm-Tasten ausblenden über** | Ab Werk 0,3 s, bis 2 s; 0 schaltet sofort. Wie lange die Absenk- und Stumm-Stufen des 🔊 am Player und das 🔊 der Cartwall zum Hinunter- und Zurückgehen brauchen. |

**🌅 Titel ein- und ausblenden**

| Einstellung | Macht |
|---|---|
| **🌅 Jeden Titel einblenden über** | Ab Werk aus. Der große Player startet jeden Titel in der Stille und blendet ihn über 0,5 bis 10 s Musik ein. Ein Titel, den ein 🔀 Überblenden hereinholt, behält seine eigene Rampe. Paare starten auf dem ersten Taktschlag, lass es für ein Turnier also aus. |
| **↩ An einer Zeitmarke einblenden über** | Ab Werk 2 s. Ein Titel, der an seiner ↩ Zeitmarke weiterläuft, kommt über 0,5 bis 10 s Musik hoch, statt mit voller Lautstärke einzusetzen. *aus* überlässt es 🌅 darüber. Ein Paso Doble setzt an seiner Zeitmarke immer abrupt ein, egal was 🌅 sagt: Die Paare stehen und gehen auf den Schlag los. |
| **🔉↓ 🛑 Ausblenden per Knopf dauert** | Wie lange 🔉↓ Jetzt ausblenden, 🛑 Ausblenden und halten, ein ⏹ Stopp zu einer Uhrzeit und das Ausblenden vor dem Beenden dauern, bis 10 s. Ab Werk *wie das Ausblenden der Liste*. Das Ausblenden am Ende der Spieldauer behält immer die eigene Ausblendzeit der Liste. |
| **✂️ Abrupt endenden Titel ausblenden über** | Ab Werk 3 s, 0,5 bis 5 s, oder *aus*. Ein Titel, dessen Datei in voller Lautstärke abbricht, ohne Ausklang, wird über diese Zeit heruntergefahren, so hört der Saal ein Ausblenden statt eines Schnitts. Ein Titel, der von selbst ausklingt, wie ein Gong, bleibt, wie er ist. |
| **⏩ Jeden Titel so weit drin starten** | Ab Werk aus. Der große Player überspringt die ersten 1 bis 30 s jedes Titels, und diese Sekunden zählen nicht zur Spieldauer. Ein Titel, der an seiner ↩ Marke weiterläuft, startet stattdessen dort, und ein stilles Intro wird zusätzlich übersprungen. |

### 🥇 Feier: Die Musik spielt weiter

Die dritte Gruppe unter ▸ Erweitert, siehe oben. Hat die Spieldauer
einen Titel ausgeblendet, kann er als Hintergrund wieder hochkommen, während
die Paare feiern: Der Schalter **🥇 Feier** im
[Wiedergabe-Bereich](04-playing.md) schaltet das für eine Liste ein, und für
die Finals des 🏆 Sets tun es [⚙ Einstellungen ▸ 🎛 Spiel-Sets](#spiel-sets).
Diese fünf Zahlen bestimmen, wie es klingt:

| Einstellung | Macht |
|---|---|
| **Lautstärke** | Wie laut er wiederkommt, in % der Lautstärke der Musik: 50 % ab Werk, mindestens 5 %. |
| **Absenken auf** | Wie weit die Ausblendung am Ende der Spieldauer ihn zuerst absenkt: 5 % ab Werk, 0 % ganz hinunter, höchstens die Lautstärke, mit der er wiederkommt. |
| **Ausblenden über** | Wie lange er an seinem Ende braucht, um zu verklingen, durch 🔉↓ oder bevor der nächste Tanz des Finales startet: 3,0 s ab Werk. |
| **Halten** | Wie lange er unten bleibt: 3,0 s ab Werk, 0 s kommt sofort hoch. |
| **Einblenden über** | Wie lange er braucht, um wieder hochzukommen: 3,0 s ab Werk. |

Die drei Zeiten reichen bis 10 s.

**↺ Auf Standard zurücksetzen**, unten rechts im Reiter, setzt diese Zahlen,
die Absenk- und Ausblendzeiten darüber und ⏩ jeden Titel so weit drin
starten auf die Werte zurück, mit denen die App ausgeliefert wird, nach einer
Rückfrage, und stellt den Player wieder neben die Wiedergabelisten. Das
Audio-Backend und die Ausgänge bleiben, wie sie sind.

## Cartwall

Der Reiter **🎛 Cartwall** hält, was jedes Pad der
[🎛 Cartwall](04-playing.md#-die-cartwall) befolgt, solange es nichts
Eigenes bekommen hat. Der Modus *Nur Planer* blendet ihn aus.

![Einstellungen, Reiter Cartwall](../img/settings-cartwall.png)

**🎛 Alle Pads**

| Einstellung | Macht |
|---|---|
| **🔈 Während ein 🔈-Pad spielt, wird die Musik abgesenkt auf** | Wie laut die Musik bleibt, solange ein Cartwall-Pad läuft, das die Musik leiser macht: 10 % ab Werk (etwa −20 dB, eine Fanfare setzt sich durch), 0 % (Stille) bis 90 %. Wie 🔉 Absenken auf im Reiter ▶ Player ist es ein Anteil an der Lautstärke der Musik, nicht an ihrer Lautheit; der Dialog zeigt die dB daneben. |
| **🔈 Während ein Pad spielt, das die anderen Pads absenkt, werden sie abgesenkt auf** | Wie laut ein Titel auf einem anderen Pad bleibt, solange ein Pad mit **🔈 Andere Pads absenken** spielt, als Anteil an der eigenen Lautstärke dieses Pads: 10 % ab Werk (etwa −20 dB), 0 % (Stille) bis 90 %. Ist das Pad vorbei, kommt er auf seine Lautstärke zurück. Unabhängig vom Absenken der Musik darüber. |
| **🔁 Am Loop-Punkt eines Pads** | Wie ein Pad auf 🔁 endloser Wiederholung am Ende seiner Datei neu beginnt: **Überblenden** (ab Werk; die nächste Runde startet kurz vor dem Ende auf einer zweiten Stimme, die alte blendet aus, während die neue einblendet), **Ausblenden und neu starten** (das Pad blendet sich selbst aus und startet dann mit voller Lautstärke neu) oder **Hart stoppen und neu starten** (es springt sofort zurück). Jede Runde beginnt dort, wo die Musik beginnt, hinter einer längeren Stille am Anfang der Datei. |
| **🔁 …überblenden oder ausblenden über** | Wie lange das Überblenden oder das Absenken vor dem Neustart dauert, vom Ende der Datei zurückgerechnet und nie mehr als ein Drittel davon: 3,0 s fürs Überblenden, 1,0 s fürs Ausblenden, 0 s bis 15 s. 0 s startet sofort neu. Wechselst du die Art, kommt deren Standard hinein, außer du hattest eine eigene Länge eingetragen. **Eigene Überblendung** in den **⚙ Einstellungen…** eines Pads überschreibt es für dieses Pad. |
| **⏱ Erneut angetippt oder ⏹ — Pad ausblenden über** | Wie lange ein Pad zum Ausklingen braucht, wenn es noch einmal angeklickt wird oder ⏹ Alles stoppen die Wand ausblendet: 1,0 s ab Werk, 0 s (es stoppt sofort) bis 8 s. Auch ein 🎶 Hintergrund-Pad folgt dem. **Eigenes Ausblenden** in den **⚙ Einstellungen…** eines Pads überschreibt es für dieses Pad. |
| **🖌 Standardfarbe der Cartwall** | Die Farbe jedes Pads, das auf 🎨 Farbe ▸ **Cartwall-Standard** steht: ab Werk weiß. Ein Pad mit eigener Farbe behält sie. |

**🎶 Pads mit 🎶 Hintergrund**, in der Reihenfolge, in der ein Hintergrund-Pad sie erlebt:

| Einstellung | Macht |
|---|---|
| **🔉 Haken bei 🎶 Hintergrund setzt die Lautstärke des Pads auf** | Die Bett-Lautstärke, die ein Pad bekommt, wenn man in seinen Einstellungen 🎶 Hintergrund anhakt oder ein Pad auf voller Lautstärke per Strg+Klick in die Warteschlange legt: ab Werk 50 %, denn ein Bett auf voller Lautstärke ist so laut wie die Tanzmusik, die es überbrückt. Nur der Haken setzt sie; ein erneut geöffnetes Bett behält seinen Pegel. |
| **▶ Beim Abfeuern — Pad einblenden über** | Wie lange das Pad braucht, um aus der Stille hochzukommen, wenn es abgefeuert wird: 0,2 s ab Werk. 0 s startet es gleich mit voller Lautstärke. |
| **🎵 Wenn der Hauptplayer einen Titel startet** | Was das Pad tut, sobald die Musik startet: **Stumm weiterlaufen** (ab Werk; es läuft leise weiter und blendet sich wieder ein, wenn die Musik endet) oder **Pausieren** (es hält an seiner Stelle an und läuft von dort weiter, wenn die Musik endet). |
| **🌙 …Pad dabei ausblenden über** | Wie schnell es Platz macht, wenn ein Titel startet: 0,5 s ab Werk. Auch ein Pad auf **Pausieren** blendet erst aus und hält dann an. Hier gibt es nie eine Wartezeit, damit der Teppich nicht über die ersten Töne des Titels spielt. |
| **⏳ Wenn der Hauptplayer stoppt — warten** | Wie lange die Musik gestoppt sein muss, bevor das Pad zurückkommt: 0,3 s ab Werk. Zwischen zwei Titeln stoppt das Deck kurz; die Wartezeit verhindert, dass der Teppich in jeder solchen Lücke anschwillt und gleich wieder abtaucht. Startet während der Wartezeit ein Titel, bleibt der Teppich unten. 0 s holt ihn zurück, sobald die Musik stoppt, auch in den Lücken; viel länger als ab Werk wirkt, als hinke der Teppich hinterher. |
| **🎚 Hauptplayer-Titel schon starten, während der Hintergrund ausblendet** | Ab Werk aus: der Titel wartet, bis das Pad ganz ausgeblendet ist, und startet dann in die Stille. Die Wartezeit ist die Ausblendzeit oben, oder weniger, wenn der Teppich schon nach unten geht. Eingeschaltet startet der Titel sofort und spielt über das Ausblenden. |
| **🌅 …dann Pad wieder einblenden über** | Wie lange es danach braucht, bis es wieder voll da ist: 2,0 s ab Werk. |
| **🐂 Pad unten lassen, solange ein Paso Doble auf den Start wartet** | Ab Werk an. Steht *Start nach* für den 🐂 Paso Doble, hält das Deck zwischen Ansage und erstem Takt an, während die Paare auf die Fläche gehen; das Pad bleibt diese Wartezeit über unten, als liefe die Musik schon. Auch in der Pause vor einem Paso Doble bleibt es unten. Aus kommt es in der Wartezeit zurück wie nach jedem anderen Titel. |

Jede andere Zeit auf diesem Reiter reicht von 0 s bis 8 s in Schritten von 0,1 s;
0 s heißt sofort, ohne Blende.

Ausblendzeit und Farbe gehören zur Wand, nicht zum PC: eine Cartwall, die
in einem [Hallenpaket](#hallenpaket) auf einen anderen PC geht, nimmt sie
mit.

## Ansagen

Der Reiter **🔈 Ansagen**: die Stimme, die den Tanz ansagt, und wie sie
ihn ansagt.

| Einstellung | Macht |
|---|---|
| **🎙 Ansagestimme** | Wer [🔈 Nächsten Tanz ansagen](04-playing.md#-nächsten-tanz-ansagen) spricht: *Weiblich*, *Männlich* oder *Gemischt* (die Vorgabe), was die beiden abwechselt. **…mit Gruppe** fügt die Nummer der Gruppe hinzu, standardmäßig aus. **🔈 Test** spricht ein Beispiel in der gezeigten Stimme, noch vor OK. |
| **📣 „Nächster Tanz“ vor dem Tanz sagen** | Ab Werk aus: Die Pausenansage nennt nur den Tanz, „Rumba“. An, sagt sie „Nächster Tanz: Rumba“ (deutsche Ansagen) bzw. „Next dance: Rumba“ (englische). |
| **🔢 Nur die Gruppe** | Ab Werk aus. An, sagt jede Ansage nur die Gruppe, „Gruppe 1“, nie den Tanz, für einen Trainingsabend: die Pausenansage, die Startansage und die Paso-Doble-Ansage. **…mit Gruppe** und **📣 „Nächster Tanz“** sind dabei ausgegraut. Wo es keine Gruppe zu sagen gibt, wird der Tanz wie sonst angesagt. |
| **🗣 Tanz wird angesagt** | Wo die Ansage sitzt, wenn ein Titel ohne Pause seinen Tanz beim Start nennt: **über den ersten Takten** (die Vorgabe; die Musik wird unter der Stimme leiser) oder **vor dem Musikstart** (die Musik folgt der Ansage). Das ▶ Abspielen-Panel nennt die Wahl kurz: *über der Musik* oder *vor der Musik*. |

## Analyse

Der Reiter **⚗ Analyse** sammelt jede Analyse. Sie *liest* deine Dateien nur.
Alles wird zwischengespeichert, ein zweiter Lauf macht also nur, was neu ist.

![Einstellungen, Reiter Analyse](../img/settings-analysis.png)

Der Player braucht drei davon:

- **📊 Lautheit analysieren (R128)**: für *Pegel angleichen*.
- **🐂 PD-Highlights analysieren**: für den Paso-Doble-Stopp.
- **🔇 Stillen prüfen**: zum Überspringen von Stille am Anfang und Ende.

**📝 Liedtext
analysieren…** schreibt mit Whisper die Liedtexte aller Titel mit, etwa 40 s
pro Titel; schon erfasste Titel werden übersprungen, und ein abgebrochener
Lauf behält, was er hat. Beim ersten Lauf fragt die App, bevor sie das
Whisper-Modell (etwa 465 MB) herunterlädt. Davon lebt **📝 Liedtext anzeigen…** (Strg+L) an
einem Titel im Deck. Aus der vollen App
gestartet, listet der Reiter weitere Analysen; der Player-Build zeigt nur
diese.

**🧱 ALLE Caches aufbauen…** lässt jede Analyse der Reihe nach laufen, für
eine Bibliothek deiner Wahl. Sie lässt sich abbrechen. Der Balken nennt den
Schritt, an dem sie gerade ist („Schritt 2 von 6: Lautheit“), und zählt vor
jedem Schritt die Titel durch, während sie prüft, was schon aufgebaut ist.

Unter dem Knopf zeigt eine Tabelle, wie weit jede Analyse ist, eine Spalte je
Bibliothek: 🔗 Fingerabdrücke, 📊 Lautheit, 🔇 Stille, 🐂 PD-Highlights und
📝 Liedtexte. Eine Zahl, die noch nicht voll ist, steht in Orange.

## Datenbank

Der Reiter **🗄 Datenbank** hält, was die App von deinen eigenen Daten
aufbewahrt, und die Datenbank selbst, in drei Kästen. Du brauchst ihn selten.

### 💾 Tägliche Sicherung

Die von Hand gesetzten PD-Marken, die Kinder-Kennzeichen, die in der App
geänderten Tags und das
Protokoll der [gespielten Titel](04-playing.md#-gespielte-titel) sind die
einzigen Daten, die keine Analyse wiederfindet, deshalb sichert die App sie
selbst: beim ersten Start jedes Tages schreibt sie eine kleine Datei in den
Ordner `backups` neben ihrer Datenbank, bringt sie beim Beenden auf den
neuesten Stand und hebt die letzten sieben auf.
**Sicherungsordner** legt sie stattdessen woanders ab, etwa in einem
Dropbox-Ordner, damit sie nicht nur auf diesem PC liegen; jeder PC schreibt in
einen eigenen Unterordner mit seinem Namen.
**♻ Sicherung der eigenen Daten zurückholen…** spielt eine davon wieder ein;
sie wirkt nach einem Neustart.

### 🔀 Zwischen PCs

**🔀 Andere Datenbank zusammenführen…** holt herein, was ein anderer PC hat,
etwa ein Mac. Zuerst zeigt die App diese Datenbank: ihre Größe und je Tabelle
die Spalten und Zeilen. Dann hakst du an, was übernommen wird: die Analyse
(Lautheit, Stillen, PD-Highlights und die übrigen Messungen), von Hand
gesetzte PD-Highlights und Kinder-Kennzeichen, Tag-Änderungen und das
Spielprotokoll. Was die andere Datenbank gar nicht hat, lässt sich nicht
anhaken. Die Titel werden an der Musik selbst erkannt, nicht am Pfad, die
Musik darf dort also in anderen Ordnern liegen.

Was dieser PC selbst gemessen hat, bleibt. Wo beide Datenbanken einen anderen
eigenen Wert haben, eine von Hand gesetzte PD-Marke, ein Kinder-Kennzeichen
oder einen geänderten Tag, fragt die App nach, so wie Windows beim Kopieren,
wenn die Datei schon da ist: den Wert der anderen Datenbank übernehmen oder den
dieses PCs behalten. Mit **Bei den nächsten … dieser Art genauso entscheiden**
gilt die Antwort für alle übrigen derselben Art. **Abbrechen** beendet das
Zusammenführen, ohne etwas zu schreiben. Bevor die App etwas ersetzt, legt sie
eine Sicherung der eigenen Daten an. Übernommene gespielte Titel behalten die
Dateipfade des anderen PCs. Die neuen Zeilen zeigt die App nach einem
Neustart, den sie anbietet.

**📤 Datenbank exportieren…** schreibt die ganze Datenbank in eine Datei,
vorgeschlagen ist `dancesport-<PC-Name>-<Datum>.db` im Benutzerordner: in die
Dropbox oder auf einen Stick damit, und 🔀 Andere Datenbank zusammenführen…
auf dem anderen PC liest sie. Die App läuft weiter, während die Datei geschrieben wird.

**📤 Manuelle PD-Marken exportieren / 📥 importieren** bringt die Höhepunkte,
die du von Hand markiert hast, auf einen anderen PC.

### 🧹 Pflege

**🧹 Datenbank aufräumen…** entfernt zwischengespeicherte Zeilen für Dateien,
die es nicht mehr gibt, und verdichtet die Datenbank. Sie läuft nicht, wenn
das Musiklaufwerk nicht eingebunden aussieht, damit die Analyse nicht aus
Versehen gelöscht wird.

**🗑 Datenbank zurücksetzen…** leert gewählte Teile der Datenbank und startet
die App neu. Ein Dialog fragt, welche, und nichts ist vorab angehakt: **🏷 Aus
den Musikdateien gelesene Tags** (der nächste Bibliotheks-Scan liest sie neu,
Minuten), **🎚 Audio-Analyse** (⚗ Analyse baut sie neu auf, Stunden) und
**✋ Meine eigenen Daten** (Tag-Änderungen, von Hand gesetzte PD-Marken, das
📜 Abspielprotokoll). Deine eigenen Daten werden in jedem Fall vorher
gesichert, **♻ Sicherung der eigenen Daten zurückholen…** holt sie zurück.

Die Kopie vor dem Zurücksetzen, vor dem Zurückholen, oder bevor das
Zusammenführen etwas ersetzt, ist eine eigene Datei:
`user-data-before-reset-<Zeit>.db`, `user-data-before-restore-<Zeit>.db` oder
`user-data-before-merge-<Zeit>.db` im Sicherungsordner. Ein Beenden am selben
Tag überschreibt sie nicht, und die sieben Tagessicherungen lassen sie
unberührt; von jeder Art bleiben die neuesten fünf.
## Spiel-Sets

Der Reiter **🎛 Spiel-Sets** legt fest, was die Knöpfe **🏆 Turnier-Set**,
**🎉 Party-Set** und **🏃 Trainings-Set** im Wiedergabe-Bereich anwenden (siehe
[Kapitel 4](04-playing.md#abspiel-sets)).

![Einstellungen, Reiter Spiel-Sets](../img/settings-play-sets.png)

Eine Liste, die auf einem Set steht, zieht mit, wenn du das Set hier
änderst: jeder Wert, den sie noch vom Set hat, nimmt den neuen an, und ein
Wert, den du an der Liste von Hand geändert hast, bleibt. Die Decks folgen
dem 🏆 Set, der 🤸 Party-Bereich dem 🎉 Set.

Der Haken **Ein Knopf für alle Sets, benannt nach dem aktiven** ist von Haus
aus gesetzt; ohne ihn zeigt der Wiedergabe-Bereich einen Knopf je Set.
**↺ Auf Standard zurücksetzen**, unten rechts im Reiter, setzt jedes Set auf
die Werte zurück, mit denen die App ausgeliefert wird, nach einer Rückfrage.
Die Reiter ▶ Player und 🎛 Cartwall haben denselben Knopf für ihre
eigenen Zahlen.

Die drei Sets teilen sich einen Platz: je ein Reiter unter dem Haken.
Hält ein Set einen Wert, der vom Standard abweicht, steht sein Reiter in
Blau, so fällt auch eine Änderung an einem gerade verdeckten Set auf.
🔎 Einstellung finden öffnet das Set eines Treffers.

Auf dem Reiter jedes Sets:

- **Spieldauer**: wähl eine, tipp `m:ss` oder Sekunden, oder wähl
  *komplett*.
- **Ausblenden**, in Schritten von einer halben Sekunde, und **innerhalb der
  Spieldauer**: angehakt endet das Ausblenden mit der Spieldauer, nicht
  angehakt kommt es danach. Die Spieldauern je Tanz im 🏆 Set folgen dem
  ebenfalls. Ab Werk blendet das 🏆 Set nach der Spieldauer aus, das 🎉 Set
  darin.
- **🔀 Überblenden**: ein Schalter und 0,5 bis 10 s in Schritten von einer
  halben Sekunde, mit demselben Kurvenknopf (gleiche Leistung, geradlinig oder
  S-Kurve) und Bild wie im Wiedergabe-Bereich. Ab Werk in allen Sets aus,
  eingeschaltet mit 4 s und gleicher Leistung.
- **Pause zwischen Titeln** (nur im 🏃 Set): wie lange die Pause dauert, ab Werk
  25 s.
- **⏭ Automatisch weiter**,
  **⏸ Keine Pause zwischen den Titeln**, **🔈 Nächsten Tanz ansagen**,
  **❓ Fragen, bevor ein Doppelklick den Titel anhält** und
  **🎚 TSO: auf den Takt der Gruppe ziehen**. Das 🎉 Set hat an dessen Stelle
  **🛋 Gemütlich: jeden Tanz auf sein Höchsttempo begrenzen**, ab Werk aus.

Jedes Set hat auch den 🐂 Paso Doble: **Stopp nach Highlight** (und nach
welchem) und **Start nach**, in halben Sekunden. Von Haus aus stoppt das Turnier-Set
nach dem 2. Highlight, außer eine Runde hat ihre eigene Wahl (etwa ein Finale
in voller Länge), und Start nach steht auf 0 s. Das Party-Set stoppt
nach dem 2. Highlight und wartet 1 s, damit die Paare ihre Ausgangsposition
einnehmen können; das Trainings-Set tut dasselbe und wartet 2 s.

**🥇 Finale: Die Musik spielt weiter** gehört zum Turnier-Set. Hat die
Spieldauer einen Titel des Finales ausgeblendet, kommt er als Hintergrund
wieder hoch, während die Paare feiern, bis 🔉↓ ihn ausblendet, der nächste
Titel startet oder die Datei endet. Zwischen zwei Tänzen des Finales spielt
er statt der ⏸ Pausenmusik. Eine Runde ist das Finale, wenn sie *Finale*,
*Final* oder *Endrunde* heißt.

Das Feld hat eine Auswahl, **Aus / Nach dem letzten Tanz des Finales /
Nach jedem Tanz des Finales**, ab Werk aus. Sie gilt für eine Liste im
🏆 Set, deren Schalter **🥇 Feier** im Wiedergabe-Bereich niemand angeklickt
hat; ein Klick auf den Schalter geht vor, ein oder aus. Wie laut er
wiederkommt, wie tief er absinkt und die Zeiten stehen in
[⚙ Einstellungen ▸ ▶ Player ▸ Erweitert ▸ 🥇 Feier](06-settings.md#-feier-die-musik-spielt-weiter).

**💃 Pro Tanz**, unter den drei Sets, listet jeden Tanz: zuerst die
Turniertänze, dann, unter *🎉 Partytänze*, die, die nur eine Party spielt.
Wähl einen Tanz, und seine Werte stehen rechts neben der Liste. Neben jedem
Tanz nennt die Liste in Blau, was vom Standard abweicht, z. B. *Finale 2:00*
oder *🛋 T46*; ein Tanz auf seinen Standardwerten bleibt schlicht. Der
Tooltip jeder Zeile sagt, was sie tut.

Unter **🏆 Turnier-Set** (nur die Turniertänze):

- **⏱ Länge**: lass einen Tanz auf *— Länge des Sets*, wähl *komplett* oder
  eine Stufe, oder tipp `m:ss`. Ein Tanz mit eigener Dauer wird dort
  geschnitten, solange eine Liste die Dauer des 🏆 Sets spielt, außer sie läuft
  ohne Pause auf ⏭ Auto. Ab Werk: 1:30 für Langsamen Walzer, Wiener Walzer,
  Quickstep und Jive, 1:37 für Tango, Slowfox, Samba, Cha-Cha-Cha und Rumba,
  der Paso Doble *komplett*.
- **Paso Doble**: *komplett* oder *nach Highlight 1* oder *2*. Ein
  Schnitt nach Zeit würde ihn mitten in einer Phrase beenden, darum gibt es
  nichts anderes, und ein 3. Highlight kommt so spät, dass es als *komplett*
  gilt. Ein Highlight hakt **🐂 Paso Doble: Stopp nach Highlight** des
  Turnier-Sets an und stellt ein, welches; *komplett* nimmt den Haken weg.
  Wer den Haken setzt, zieht diese Auswahl mit. Seine Runden-Zeilen haben
  ihre eigene Auswahl: auf *— Länge des Tanzes* läuft er wie hier
  eingestellt; *komplett* oder ein Highlight gilt stattdessen in dieser Art
  von Runde, so kann ein Finale komplett laufen und eine Vorrunde nach dem
  2. Highlight stoppen. Wie die Länge einer Runde zählt sie nur, solange die
  Liste die Dauer des 🏆 Sets spielt.
- **Die vier Runden**, Vorrunde, Zwischenrunden (eine Einstellung für alle),
  Semifinale und Finale: ein Tanz kann in dieser Art von Runde anders lang
  laufen, in jeder ihrer Gruppen gleich. Ein Tanz auf *— Länge des Tanzes*
  spielt seine Länge von oben, und ab Werk stehen alle so. Hat eine Runde
  ihre eigene Länge, nennt der Wiedergabe-Bereich die Runde unter den
  Ziffern, z. B. *Wiener Walzer, Finale — eigene Länge*. Eine Liste ohne
  Runden, etwa eine Partyliste, nimmt nur die Längen pro Tanz.
- **🎚 Ziehen auf**: auf welches Tempo der Knopf TSO eine Gruppe dieses
  Tanzes zieht. *Mittelwert der Runde* bringt die ganze Runde auf ein Tempo,
  dort, wo die meisten ihrer Titel schon liegen; kein Titel bewegt sich um
  mehr als einen Takt pro Minute. *Unten*, *Mitte* oder *Oben* ist ein festes
  Tempo innerhalb des TSO-Bereichs. Das lohnt sich bei den langsamen Tänzen,
  wo ein Takt pro Minute eine viel größere Tempoänderung ist.

Unter **🎉 Party-Set** (jeder Tanz, den die App kennt):

- **🛋 Höchsttempo**: worauf der
  [🛋 Gemütlich-Knopf](04-playing.md#die-player-karte) den Tanz auf einer
  Party begrenzt, in ganzen Takten: Ein schneller aufgenommener Titel wird
  darauf heruntergebremst, ein langsamerer bleibt, wie er ist, und *Keine
  Grenze* lässt den Tanz, wie er aufgenommen ist. Ab Werk hat der Jive T41,
  der Quickstep T50, der Wiener Walzer T58 und der Discofox T30; alle anderen
  Tänze haben keine Grenze.

## Hallenpaket

Das **📦 Hallenpaket** bringt das ganze Pult in einer Datei auf einen anderen
PC: die Einstellungen, jedes Deck und jede Wunschliste, die 🎛 Cartwall mit
ihren Pads und Tasten, die 📝 Notizen und deine eigenen 🖥 Präsentations-Themes,
jedes mit seinem Bild. Die Themes kommen zu denen auf dem anderen PC dazu und
ersetzen keines davon. Wenn du willst, kommt auch die
Musik mit, die sie benutzen. Ein leeres Notizblatt bleibt zu Hause, damit es
die Notizen auf dem anderen PC nicht löscht.

- **📦 Hallenpaket exportieren…** schreibt die Datei. Ein Fortschrittsfenster
  zeigt, wie weit es ist, und kann abbrechen. Vorgeschlagen wird
  `venue-<Datum>.dpvenue`, oder `venue-<Datum>-with-music.dpvenue`, wenn die
  Musik mit hineinkommt.
- **📥 Hallenpaket importieren…** lädt es auf dem anderen PC. Es fragt erst,
  was das Paket auf diesem PC ersetzen soll: **⚙ Einstellungen**, **🎼 Decks
  und Playlists**, **🎛 Cartwall — Pads und Tasten** und **📝 Notizen**, alle
  angehakt. Was
  angehakt bleibt, übernimmt es beim nächsten Start; was es ersetzt, wird
  in einem Ordner `before-venue-import` daneben aufgehoben. Musik im Paket
  wird in einen Ordner deiner Wahl ausgepackt, und jedes Deck und jedes Pad
  wird darauf umgehängt.

Ordner-Einstellungen wie die Bibliothek, der Wiedergabelisten- und der
Speichern-unter-Ordner, der Präsentationsbildschirm, das Audio-Backend, die
Audioausgänge und die Audio-Profile bleiben bei jedem PC. Ebenso der
Sicherungsordner und die zwei Einwilligungen, die Update-Prüfung und die
Fehlerberichte.

Weiter: [Tastatur und Maus](07-shortcuts.md)
