# 1 · Erste Schritte

[Zurück zur Übersicht](README.md)

Wer auf einem Turnier die Musik fährt, plant nichts, sondern lädt eine
fertige Wiedergabeliste und spielt sie ab: zeitgesteuert, mit dem Paso-Doble-Schnitt, den
gesprochenen Tanzansagen, dem Präsentationsbildschirm und der Cartwall. Der
**DanceSport Player** ist die App für genau diese Aufgabe.

Du bekommst ihn auf zwei Wegen:

- als **Player-Build**, `DanceSport-Player`, ein eigenes Programm für den
  PC in der Halle;
- als volle App im **App-Modus** *Nur Player*, unter ⚙ Einstellungen ▸
  ⚙ Allgemein ▸ **App-Modus**.

Beide sehen gleich aus und arbeiten gleich. Das Fenster heißt
**DanceSport Player** und öffnet auf der Seite ▶ Wiedergabe.

## Der erste Start

Beim ersten Start öffnet die App mit einem Layout für die Halle:

- keine Wiedergabelisten-Decks und keine Wunschlisten;
- eine leere **Party**-Liste, bereit für eine `.m3u`, die du darauf ziehst;
- die 📚 Bibliothek offen;
- die 🎛 Cartwall geschlossen;
- das **🎉 Party-Set** an: volle Länge, automatisch weiter, keine Pause. Siehe [Abspiel-Sets](04-playing.md#abspiel-sets).

Das passiert nur einmal. Ab dem zweiten Start öffnet die App so, wie du sie
verlassen hast.

## Der App deine Musik zeigen

Der erste Start fragt nach deinem Musikordner und schlägt den vor, den er
gefunden hat. Wähle den Ordner mit deiner Tanzmusik, nicht ein ganzes
Laufwerk: Jeder Start liest die MP3-Dateien darunter, und der erste Start
liest jede einmal, was auf einer externen Platte lange dauert.

Um ihn später zu ändern, öffne ⚙ **Einstellungen**. Der Knopf sitzt unten im
Wiedergabe-Bereich. Der Reiter **📚 Bibliothek** hält die
Favoriten-Bibliothek, **📁 Pfade** die übrigen Ordner:

![Einstellungen, Reiter Pfade](../img/settings-paths.png)

| Feld | Wofür es da ist |
|---|---|
| **Favoriten-Bibliothek** | Dein Turniermusik-Ordner. Er wird bei jedem Start eingelesen und füllt die 📚 Bibliothek. |
| **Speichern-unter-Ordner** | Wo **Speichern als M3U…** beginnt. |
| **Turnier-Wiedergabelisten** | Deine vorhandenen Turnier-`.m3u`-Dateien. Die Spalte **Pop** zählt, in wie vielen davon ein Titel vorkommt. Gibt es den Ordner nicht, sagt das eine rote Zeile unter dem Feld; die App lernt dann keinen Playlist-Verlauf. |
| **Referenzpfad** | Der Ordner, in dem die Musik auf *diesem* PC liegt. Eine Wiedergabeliste von einem anderen PC wird beim Laden darauf umgehängt, siehe [Kapitel 3](03-playlists.md#wiedergabelisten-von-einem-anderen-pc). |
| **Suchordner** | Weitere Orte, an denen ein Titel gesucht wird, wenn eine Wiedergabeliste auf einem anderen PC geschrieben wurde. Ein Ordner pro Zeile. |

Der Rest dieses Reiters steht unter [Einstellungen](06-settings.md).

## Der erste Scan und die Analyse

Beim Start holt die App deine letzte Sitzung zurück, öffnet sich und liest
danach die Favoriten-Bibliothek ein. Die Statusleiste zeigt, wie weit der
Scan ist (📚 Bibliothek: gelesene / alle Dateien). Deine Decks spielen
sofort; der Bibliotheks-Browser und die 🏆 Turnierliste bleiben grau, bis
der Scan fertig ist. ⏸ neben dem Balken pausiert den Scan, ▶ setzt ihn
fort; ⏹ beendet ihn und verwendet die bisher gelesenen Titel als
Bibliothek, der nächste Start liest den Rest. Titel und Tags werden
zwischengespeichert, nur der erste Scan einer großen Bibliothek dauert
also lange.

Den Tanz eines Titels liest die App aus dem Genre-Tag, dem Dateinamen oder dem
Ordner. Im Genre-Tag darf er verschieden geschrieben sein: *Rumba*,
*08-Rumba*, *Disco Fox* oder mehrere Werte mit Kommas dazwischen.

Drei Funktionen brauchen pro Titel einmal eine kurze Analyse:

- **🔊 Pegel angleichen** braucht die Lautheit,
- der **🐂 Paso-Doble-Stopp** braucht die Höhepunkte,
- das Überspringen von Stille am Anfang und Ende braucht die Stillen.

Du startest sie mit **🧱 ALLE Caches aufbauen…** unter ⚙ Einstellungen ▸
⚗ Analyse. Die Analyse *liest* deine Dateien nur und lässt sich abbrechen.
Was schon im Cache liegt, wird wiederverwendet.

Jeder Lauf schreibt seinen Fortschritt in `session.log` im Datenordner der
App, neben `audio_features.db`: mit wie vielen Dateien er beginnt, alle 5 %
eine Zeile mit der Restzeit und am Ende eine Zusammenfassung mit den
Fehlern.

### Zu Hause analysieren, in der Halle spielen

Die Analyse braucht Zeit, die du am Turniertag vielleicht nicht hast. Lass sie
zu Hause laufen und kopiere dann `audio_features.db` in den Datenordner des
Players auf dem PC in der Halle. Der Player liest die gespeicherten Werte und
braucht in der Halle keine Analyse.

`audio_features.db` liegt im Datenordner der App. Bei einer App, die in einen
eigenen Ordner entpackt wurde (auf einem Stick, auf dem Desktop), ist das der
Ordner mit der `.exe`. Eine installierte App (unter `C:\Program Files`) darf
dort nicht schreiben und legt ihre Daten stattdessen in
`%LOCALAPPDATA%\DanceSport-Planner-Player` ab; der Ordner entsteht beim
ersten Start der App.

## Ein Rundgang durch das Hauptfenster

![Das Hauptfenster beim Abspielen](../img/main-playing.png)

**Links: die Seitenleiste.** Oben die Player-Karte, darunter der
Wiedergabe-Bereich. Beide beschreibt [Kapitel 4](04-playing.md).
Das **◂** am linken Ende der Leiste unter den Playlists klappt die Seitenleiste
ein und gibt ihre Breite den Playlists; das **▸** an derselben Stelle holt sie
in der Breite zurück, die sie hatte. Eine eingeklappte Seitenleiste bleibt auch
beim nächsten Start eingeklappt.

**Oben: die Werkzeugleiste.** Auf schmalen Bildschirmen schrumpfen die Knöpfe
auf ihr Symbol. Fahr mit der Maus darüber, dann siehst du den vollen Namen.

| Knopf | Macht |
|---|---|
| ⊟ Einklappen | Klappt jeden Runden- und Tanzkopf zu. Noch ein Klick öffnet sie wieder. |
| ▴ Decks | Klappt jedes Deck und jede Wunschliste zu einem Reiter ein. |
| 💾 Speichern | Fragt, welche Listen gespeichert werden, jedes Deck, die 🤸 Party-Liste und die Wunschlisten mit Titeln, alle angehakt, und wohin: in den Wiedergabelisten-Ordner oder einen eigenen Ordner. Jede kommt in ihre eigene `.m3u`. |
| 📌 Zustand | Speichert jetzt die ganze Sitzung. Das passiert auch von selbst bei jeder Änderung und beim Schließen. |
| 🧹 Leeren | Zeigt jede Wiedergabeliste, Wunschliste und die 🤸 Party-Liste, die Titel enthält, alle angehakt. Was bleiben soll, abwählen; OK braucht einen Haken. |
| 🚦 Prüfen ▾ | **🚦 Bereit?**, der Check vor dem Abend, siehe [Kapitel 4](04-playing.md#-bereit-vor-dem-abend). Die volle App ergänzt das Menü um 🔁 Doppelte prüfen, 🎵 Musik prüfen und 🧭 Pfade reparieren. |
| ⧉ *n* Listen | Ein Klick listet die Deck-Ansichten zur Wahl: 1, 2 oder 4 Listen oder keine. Das Mausrad darüber schaltet sie durch, ein Rechtsklick geht einen Schritt zurück. |
| 🗜 Kompakt | Ein Klick listet die Kopfzeilen-Ansichten zur Wahl: voll, kompakt, ohne Gruppen, nummeriert. Das Mausrad darüber schaltet sie durch. Ziehe den rechten Rand der Nummern, um ihre Breite zu ändern; ein Doppelklick dort stellt die automatische Breite wieder her. |
| ⭐ *n* Wunschlisten | Ein Klick listet die Wunschlisten-Ansichten zur Wahl: aus, 1, 2, 3, 4 oder 4 als 2×2. Das Mausrad darüber schaltet sie durch, ein Rechtsklick geht einen Schritt zurück. |
| 🤸 Party ▾ | Blendet den Party-Bereich ein oder aus. |
| 📚 Bibliothek | Blendet den Bereich Bibliothek und Turniere ein oder aus. |
| 🎛 Cartwall | Blendet die Wand mit den Sample-Pads ein oder aus. |
| 📝 | Blendet deine [Notizen](04-playing.md#-notizen) ein oder aus (**Strg + Umschalt + N**). |
| ❔ | Ein Menü: ⌨ Tastenkürzel (**F1**), 📖 Handbuch, 📜 Gespielte Titel…, ⛶ Vollbild (**F11**), 📝 Log exportieren… (speichert die Log-Dateien als eine Zip-Datei), ⚙ Einstellungen… (**F12**) und ℹ Über… |

**Mitte: die Decks.** Jedes Deck ist eine Wiedergabeliste, siehe
[Kapitel 3](03-playlists.md).

**Unter den Decks: der Party-Bereich und die Wunschlisten**, und darunter der
Bereich **📚 Bibliothek / 🏆 Turniere**, siehe
[Kapitel 2](02-library-and-tournaments.md).

**Unten:**

- die Knöpfe für Rückgängig und Wiederholen, mit der Zahl der Schritte, die
  sie zurückgehen können;
- der Titel, der im Player bereitliegt;
- die Statusleiste. Solange die 📱 Handy-Fernbedienung läuft, sitzt an ihrem
  rechten Ende ein grünes Abzeichen **📱 Fernbedienung**; ein Klick darauf öffnet das
  Fenster der Fernbedienung, siehe
  [Kapitel 4](04-playing.md#-die-handy-fernbedienung).

Alles, was du siehst, wird beim Arbeiten gespeichert: Decks, Wunschlisten, das
Fensterlayout und was ein- oder ausgeklappt ist. Der nächste Start bringt es
genau so zurück.

### ⛶ Vollbild

**F11** oder ❔ ▸ **⛶ Vollbild** lässt das Fenster den ganzen Bildschirm
füllen. Noch einmal **F11** oder ❔ ▸ **⛶ Vollbild beenden** holt es zurück.
Im Vollbild zeigt die Statusleiste an ihrem rechten Ende eine Uhr, mit Datum
und Sekunden: *Sa, 10.10.2026 20:45:12*. Unter ⚙ Einstellungen ▸ 🎨 Aussehen
zeigt **⛶ Uhr im Vollbild** stattdessen nur die Uhrzeit oder gar keine Uhr.

### Die App schließen

Das Fenster zu schließen, während Musik läuft, würde sie auf der Fläche
anhalten, deshalb fragt die App zuerst: *Es läuft Musik. Trotzdem beenden und
sie anhalten?* **Nein** ist vorgewählt und lässt alles weiterlaufen. **Ja** schneidet die
Musik nicht ab: der Titel blendet über das Ausblenden seiner Liste aus, ebenso
die Musik einer Pause zwischen zwei Titeln; jedes klingende 🎛 Cartwall-Pad
blendet über sein eigenes aus, und das Fenster schließt, wenn
das letzte still ist. Solange sagt ein kleines Fenster *🔉 Die Musik wird
ausgeblendet… Die App schließt gleich.*, sein Balken füllt sich mit dem
Ausblenden. Ein zweites ✕ während des Ausblendens schließt sofort.
Klingt nichts, schließt die App sofort.

Ließ sich die Sitzung beim Schließen nicht speichern (die Platte ist voll,
oder ein anderes Programm hält die Datei offen), sagt die App das und fragt:
*Trotzdem beenden und die letzten Änderungen verlieren?* **Nein** lässt das
Fenster offen, so dass du Platz schaffen und noch einmal schließen kannst.

Die App läuft nur einmal gleichzeitig, denn zwei würden dieselbe Autosicherung
schreiben, und die zuletzt geschlossene gewänne. Ein zweiter Start sagt
*DanceSport Planner & Player läuft bereits* und schließt wieder; wechsle zum
ersten Fenster.

## Der Player-Build

Der Player-Build ist etwa 220 MB groß. Gebaut wird er mit
`build_player.bat`; siehe `BUILD.md` im Projekt. Er enthält alles, womit ein
Turnier läuft: Wiedergabe und den Tempo-Regler mit ±16 %, angeglichene
Lautstärke, die Erkennung der Paso-Doble-Höhepunkte, die Stille-Erkennung,
die Cartwall, die Bibliothek und die Ansagen.

Aus der vollen App im Player-Modus gestartet, bietet die App außerdem
**🖨 Drucken**, ein PDF des Ablaufs, und bis zu acht Decks.

Weiter: [Bibliothek und Turniere](02-library-and-tournaments.md)
