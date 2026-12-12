# 2 · Bibliothek und Turniere

[Zurück zur Übersicht](README.md) · zurück: [Erste Schritte](01-getting-started.md)

Der Bereich unter den Wunschlisten hat zwei Reiter. Du blendest ihn mit
**📚 Bibliothek** in der Werkzeugleiste ein oder aus. Zieh den Teiler darüber,
um ihm mehr Platz zu geben.

## 📚 Bibliothek

Die ganze Favoriten-Bibliothek als eine sortierbare Tabelle. Filtere sie und
zieh dann Titel in ein Deck, den Party-Bereich oder eine Wunschliste.

**⭐ Favoriten** im Kopf schaltet die Tabelle auf **🌐 Ganze Bibliothek** um:
alle Dateien im Ordner *Gesamter Musikbestand* aus ⚙ Einstellungen. Beim
ersten Umschalten wird dieser Index geladen, das kann einen Moment dauern: die
Tabelle zeigt solange **🌐 Die ganze Bibliothek wird geladen…** und zählt dann
an ihrem Fuß die Titel mit, während sie sie auflistet. Ein weiterer Klick
schaltet zurück.

Dieser Index ist nur so aktuell wie der letzte Durchlauf durch den Ordner.
Fehlen Titel, geht **🔄** neben 🌐 (oder **🔄 Musikbestand nach neuen Titeln
durchsuchen** unter ⚙ Einstellungen → 📚 Bibliothek) ihn erneut durch. Gelesen
werden nur die Tags neuer und geänderter Dateien, ohne Audio-Analyse, und das
im Hintergrund: Fortschritt, ⏸ Pause und ⏹ Stopp stehen in der Statusleiste,
wie beim Scan beim Start.

**📁 Ordner** im Kopf zeigt die Ordner neben der Tabelle. Wähle einen, und die
Tabelle listet nur die Titel direkt in diesem Ordner, nicht die aus seinen
Unterordnern. Eine Ordnerzeile ohne Zahl hat keine eigenen Titel: Wähle sie,
und die Tabelle listet die Titel aller Ordner darunter.
**📁 Alle Ordner** listet wieder alles, und der Knopf führt zurück
zur einfachen Liste. In dieser Ansicht blendet **🆕 Ungeplant** die geplante
Datei selbst aus. Dieselbe Musik in einem anderen Ordner bleibt stehen und
bekommt ein **♊** vor dem Titel. Die einfache Liste blendet auch diese Kopien
aus.

Der Baum lässt eine reine Laufwerkszeile weg, die ersten Ordner stehen also
ganz oben. Das Feld darüber, **Ordner suchen…**, behält nur die Ordner, deren
Name deinen Text enthält, und die Ordner darüber. Der Trichter-Knopf daneben
funktioniert wie der Filterknopf einer Tabellenkalkulation: Er öffnet ein Menü,
in dem **Nach Größe sortieren** den Ordner mit den meisten Titeln nach oben
setzt und **Nach Name sortieren** die Vorgabe ist. Der Knopf bleibt gedrückt,
solange eine andere Wahl als die Vorgabe gilt. Ordner tragen ein Ordner-Symbol.

Zieh eine Ordnerzeile in ein Deck, den Party-Bereich oder eine Wunschliste, um
ihre Titel und die aller Unterordner darunter hinzuzufügen, so wie es ein Ablegen
dieser Dateien täte. **📁 Alle Ordner** lässt sich nicht ziehen.

![Der Bibliotheksbrowser](../img/library.png)

| Filter | Zeigt |
|---|---|
| 🔍 Textfeld | Titel, deren Titel, Interpret, Album oder Kommentar-Tag den Text enthält. Tags sind Markierungen wie `vocal_f`, `classic`, `eintanzen`. |
| Alle Tänze | Einen Tanz, oder alle Standard- oder alle Lateintänze. |
| Alle Klassen | Titel, die zu einer der angehakten Startklassen passen. Ein Klick hakt eine Klasse an oder ab und lässt die Liste offen, so lassen sich mehrere anhaken; Alle Klassen nimmt alle Haken weg, und wer auch die letzte Klasse anhakt, landet wieder auf Alle Klassen, und die Liste klappt zu. Titel ohne Klassen-Tag erscheinen nur unter Alle Klassen; Gesellschaftstänze haben keine Klassen und bleiben. |
| Alle Kategorien | 🏆 **Nur Turnier** blendet Hymnen, Hintergrundmusik, Dateien mit falschem Tempo, Duplikate und Saison-Ordner aus. Du kannst auch eine dieser Kategorien wählen, was für eine Party praktisch ist. Ein Titel außerhalb dieser Ordner kommt in eine Kategorie, wenn sein Kommentar ihren Namen als Tag trägt, z. B. `Hintergrund`, `Hymnen`, `kein Turnier`, `Doppelte` oder `Weihnachten`; die englischen Namen gehen auch. **🏷 Kein Klassen-Tag** listet die Turniertitel, deren Kommentar kein Klassen-Tag trägt, damit du sie taggen kannst. Sie bleibt leer, bis mindestens ein Titel der Bibliothek ein Klassen-Tag hat. |
| ⋯ Filter | Hat der Bereich Platz, stehen alle Filter in einer Zeile und der Knopf fehlt. Sonst zeigt er die nächsten drei Filter, Gesang, Gespielt und Hinzugefügt, und blendet sie wieder aus. Sind welche davon gesetzt, zählt der Knopf sie mit, z. B. **⋯ Filter (2)**. |
| 🧹 Filter zurücksetzen | Setzt alle Filter auf einmal zurück: Suchtext, Auswahllisten, Häkchen und den 📁 Ordner. Danach zeigt die Bibliothek wieder alle Titel. Ist der Bereich schmal, steckt der Knopf mit den selteneren Filtern hinter ⋯ Filter, damit die Filter in einer Zeile bleiben. |
| Gesang + Instr. | Nur 🎤 Titel mit Gesang oder nur 🎻 instrumentale Titel. |
| Gespielt: alle | ✦ **Nie gespielt**, ★ **Selten**, ★ **Bewährt** oder 📅 **Seit 1 J. nicht** (gespielt, aber in keiner Wiedergabeliste des letzten Jahres). |
| Hinzugefügt: alle | Dateien, die in den letzten 30 oder 90 Tagen oder den letzten 12, 18 oder 24 Monaten angelegt wurden. Kombiniert mit ✦ Nie gespielt findest du, was du hineinkopiert, aber nie benutzt hast. |
| 🆕 Ungeplant | Nur Titel, die in keinem der offenen Decks stehen. |
| 🏷 Nur mit Klasse | Blendet die Turniertitel ohne Klassen-Tag aus, die sonst erscheinen, wenn keine oder jede Klasse angehakt ist. Gesellschaftstänze haben keine Klassen und bleiben. |

Filter, Sortierung, 📁 Ordner und die markierten Titel sind beim nächsten
Start wieder da, und die Tabelle rollt zu den markierten Titeln. **🌐 Ganze
Bibliothek** bleibt nicht an: Die App startet immer mit ⭐ Favoriten.

- **▶** in einer Zeile spielt den Titel im Player ab. Die **Leertaste** macht
  dasselbe für die markierte Zeile. Ist ein
  [🎧 Vorhör-Ausgang](04-playing.md#-vorhören-über-kopfhörer) gewählt, spielt
  er dort, und die Musik läuft weiter.
- **Titel** zeigt das Titel-Tag der MP3; eine Datei ohne zeigt ihren
  bereinigten Dateinamen. **BPM** ist das Tempo in Takten pro Minute, siehe
  [Kapitel 3](03-playlists.md).
- Ein **Doppelklick** auf eine Zeile tut, was ⚙ Einstellungen ▸ 📚 Bibliothek ▸
  **📂 Doppelklick auf einen Titel in 📚 der Bibliothek** sagt: nichts (ab
  Werk), die Datei im Musikprogramm deines Systems öffnen, oder den
  [🏷 Tags-Editor](05-tags.md#den-editor-öffnen) auf dem doppelgeklickten
  Feld öffnen.
- Ein **Rechtsklick** auf eine Zeile bietet **📋 Dateipfad kopieren**,
  **📂 Im Explorer zeigen**, **🎧 In externem Player öffnen**,
  **🏷 MP3-Tags neu einlesen** und **🏷 Tags bearbeiten…** (**Strg+T**). Sind
  mehrere Zeilen markiert, bearbeitet der Tag-Editor alle. Siehe
  [Kapitel 5](05-tags.md).
- Ein **Rechtsklick auf den Spaltenkopf** wählt die Spalten oder schaltet auf
  kurze Tanznamen (LW, SB) um. Die Spalten **★** (Bewertung), **Custom**,
  **Dateiname**, **Album**, **Kommentar** und **Gespielt** sind anfangs
  ausgeblendet und lassen sich hier einblenden. Dateiname ist der bereinigte
  Name der Datei, mit dem vollen Pfad im Tooltip; Album ist der Album-Tag der
  MP3, Kommentar ihr Kommentar, wie er drinsteht, und Gespielt, wie oft der
  Titel in den letzten 24 Stunden lief, wie in den
  [Wiedergabelisten](03-playlists.md), mit **Zähler für Gespielt zurücksetzen** im
  selben Menü.
  **Custom einem MP3-Tag zuordnen…** füllt Custom aus einem Tag deiner Wahl.
  **Nur Datum (ohne Uhrzeit)** zeigt die Daten ohne Uhrzeit.
  **🔢 Nummern (Platz in der Liste)** stellt die Spalte Nr. der
  Wiedergabelisten vor die Zeilen: Jede Zeile zeigt ihren Platz unter den
  Zeilen, die die Filter übrig lassen. So siehst du, wie weit unten in der
  Liste du bist.

## 🏆 Turniere

Dein Archiv an Turnier-Wiedergabelisten, so sortiert, wie du über sie denkst: eine
Saison, ein Wochenende, eine Halle, ein Turnier. Die Ordner sind nur
Beschriftungen. Die 🎵 Einträge zeigen auf `.m3u`-Dateien, wo immer diese auf
der Platte liegen.

![Der Reiter Turniere, Slot-Ansicht](../img/tournaments.png)

### Den Baum füllen

- Zieh `.m3u`-Dateien oder einen ganzen Ordner aus dem Explorer auf den Baum.
- **📁** legt einen Ordner an: einen Tag, eine Halle, ein Turnier. Eine Ebene
  hält jeden Ordnernamen nur einmal: Ein zweiter, egal wie groß oder klein
  geschrieben, wird mit einem Hinweis abgelehnt. Derselbe Name eine Ebene
  tiefer ist in Ordnung.
- **＋** fügt dem markierten Ordner Wiedergabelisten-Dateien hinzu. Rechtsklick auf
  den Baum ▸ **📂 Ordner mit Wiedergabelisten hinzufügen…** legt einen ganzen Ordner
  von der Platte als Zweig an, mit jeder `.m3u` darunter, genauso wie ein aus
  dem Explorer gezogener Ordner.
- Ein Zweig, der aus einem Ordner auf der Platte angelegt wurde, bleibt mit ihm
  verbunden: Er zeigt **🔗** statt 📁, und sein Tooltip nennt den Pfad.
  Rechtsklick darauf ▸ **🔄 Vom Datenträger neu einlesen** liest den Ordner neu:
  Neue Wiedergabelisten werden abgelegt, gelöschte verschwinden, und ein Name,
  den du dem Zweig gegeben hast, bleibt. Ein Ordner, der weg ist oder keine
  Wiedergabeliste mehr enthält, lässt den Zweig, wie er war.
- Ein neuer Ordner oder eine neue Wiedergabeliste ist sofort gewählt, und der
  Weg dorthin wird aufgeklappt. Ein Rechtsklick auf den leeren Teil des Baums
  legt auf der obersten Ebene ab, auch wenn vorher ein Ordner gewählt war.
- **Zieh Einträge innerhalb des Baums**, um sie umzuordnen. Lass auf der Mitte
  eines Ordners los, um hineinzulegen, auf der oberen oder unteren Kante einer
  Zeile, um davor oder dahinter zu legen, und auf der leeren Fläche darunter,
  um ans Ende der obersten Ebene zu legen. Ordner wandern mit allem, was sie
  enthalten; ein Ordner kann nicht in sich selbst oder in einen Ordner, den er
  enthält. Ablegen auf einem Deck lädt die Wiedergabeliste weiterhin.
- **✎** (oder **F2**) benennt den markierten Eintrag um. **🗑** (oder
  **Entf**) entfernt ihn aus dem Baum. Die Datei auf der Platte bleibt
  unberührt. In der Slot-Ansicht wirken diese auf den gewählten Slot; klick
  auf die Ordnerzeile, um auf den Ordner zu wirken.
- **Strg + A** markiert alles: jeden Slot des Ordners oder in der
  Titel-Ansicht jeden Eintrag des Baums. **Entf** und **🗑** entfernen dann
  nach einer Rückfrage alle markierten Einträge.
- **⊟**, gleich hinter der Zahl der Wiedergabelisten, klappt jeden Ordner zu,
  was bei einer langen Saison hilft.
- Aus einem Deck: Rechtsklick ▸ **🏆 Speichern und in „Turniere“ eintragen…**
  speichert die Wiedergabeliste und legt sie hier ab. Sie kommt in den markierten
  Ordner, neben die markierte Wiedergabeliste oder an die Wurzel. Der neue Eintrag
  wird sofort gewählt und gezeigt.

### Slot-Ansicht

Wähl links einen Ordner, dann erscheinen rechts seine Wiedergabelisten als Slots.
Jeder Slot zeigt:

- den Namen der Wiedergabeliste,
- die Zahl der Titel (♪) und die Tänze,
- die Runden, die sie enthält (VR = Vorrunde, ZR = Zwischenrunde,
  ER = Endrunde).

- **Zieh einen Slot auf ein Deck**, um diese Wiedergabeliste dort zu laden. Ziehst
  du einen von mehreren markierten Slots, kommen alle mit; sie gehen in die
  freien Decks, je einer. Ein einfacher Klick verengt die Markierung auf einen
  Slot.
- Ein **Doppelklick auf einen Slot** lädt ihn auf das aktive Deck. Das Deck
  kommt auf den Bildschirm und bekommt die Tastatur, auch wenn vorher nur der
  Party-Bereich zu sehen war.
- Ein **Rechtsklick auf einen Slot** bietet ▶ Auf das aktive Deck laden,
  🎵 Seine Titel zeigen, ✎ Umbenennen und 🗑 Aus dem Baum entfernen.
- **📥 Laden in…** im selben Menü schickt die Wiedergabeliste in eine Liste
  deiner Wahl: Wiedergabeliste 1–4, Wunschliste 1–2 oder Party. Es fragt, was ein
  Ablegen auf dieser Liste fragen würde, und holt die Liste dann auf den
  Bildschirm. Eine Wiedergabelisten-Zeile in der Titel-Ansicht hat denselben
  Eintrag.

### Titel-Ansicht

**▤** schaltet auf die Titel-Ansicht. Der Baum listet jetzt die Wiedergabelisten
selbst, und rechts stehen die Titel der gewählten Wiedergabeliste in
Abspielreihenfolge, mit Runde und Tanz. Runden stehen kurz da (VR, 1ZR, ER);
fahr mit der Maus darüber für den vollen Namen.

![Der Reiter Turniere, Titel-Ansicht](../img/tournaments-tracks.png)

- **▶** oder die **Leertaste** spielt einen Titel ab, auf dem 🎧 Vorhör-Ausgang,
  wenn einer gewählt ist. Ein Doppelklick tut dasselbe wie in der 📚 Bibliothek.
- Zieh Titel auf ein Deck, den Party-Bereich oder eine Wunschliste.
- Die Leiste darunter zeigt Titelzahl und Spielzeit (unbekannte Titel zählen
  mit, ohne Zeit).
- **Titel** zeigt den Titel-Tag der MP3 (leer: der bereinigte Dateiname). Wie
  in der Bibliothek blendet ein **Rechtsklick auf den Spaltenkopf** Spalten
  ein oder aus (Titel bleibt immer), die Köpfe lassen sich umsortieren.
  **Dateiname** (voller Pfad im Tooltip) und **Gespielt** (Wiedergaben der
  letzten 24 Stunden) sind anfangs ausgeblendet. Der Reiter merkt sich die
  Spalten.
- **▦** schaltet zurück auf die Slots.

Weiter: [Wiedergabelisten](03-playlists.md)
