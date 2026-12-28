# 4 · Den Abend fahren

[Zurück zur Übersicht](README.md) · zurück: [Wiedergabelisten](03-playlists.md)

Die Seitenleiste hält die Player-Karte und darunter den Wiedergabe-Bereich.
Du spielst direkt aus den Decks, dem Party-Bereich und den Wunschlisten.

![Das Hauptfenster beim Abspielen](../img/main-playing.png)

Ist beim Start des Abspielens das [🎧 Übungsprofil Rehearsal](06-settings.md#-audio-profile)
aktiv, nennt eine rote Meldung es: Der Saal hört nichts, bis du auf Main
zurückschaltest, in der Statusleiste oder in ⚙ Einstellungen.

## 🚦 Bereit? vor dem Abend

**🚦 Prüfen ▸ 🚦 Bereit?** in der Werkzeugleiste prüft jedes Deck, das Titel
hält, und die Partyliste in einem Durchgang. Es zeigt eine Ampel pro Prüfung
und ein Gesamturteil: 🟢 *Bereit*, 🟡 *Spielbar, mit offenen Punkten* oder
🔴 *Nicht bereit*: Manche Titel werden nicht spielen, oder ein Audioausgang
ist nicht angeschlossen.

| Zeile | Prüft |
|---|---|
| 📁 Musikdateien | Jede Datei ist da. Ein Laufwerk, das nicht angesteckt ist, wird als solches genannt. Titel, die nicht unter dem Referenzpfad liegen, färben die Zeile gelb. |
| 📊 Lautheit | Jeder Titel ist gemessen, so kann 🔊 Pegel angleichen an bleiben. |
| 🔇 Stille-Prüfung | Jeder Titel ist geprüft, so werden seine stillen Ränder übersprungen. |
| 🐂 Paso-Doble-Highlights | Jeder Paso Doble kennt seine Höhepunkte. |
| 🔁 Doppelte | Kein Titel steht in zwei Listen. |
| 🎶 Wiedergabelisten | Es gibt überhaupt etwas zu spielen. |
| 🔈 Audioausgänge | Jeder Ausgang, der in ⚙ Einstellungen → 🔊 Ton gewählt ist, ist angeschlossen. Fehlt die Karte für die Musik, die Cartwall oder die Ansagen, ist die Zeile rot: Diese Quelle spielt dann auf dem Systemstandard. Fehlt die Karte fürs 🎧 Vorhören, ist sie gelb, ebenso wenn das Vorhören auf dem Ausgang der Musik läge, denn dann würde jedes Vorhören abgelehnt. Steht das Vorhören auf *Wie die Musik*, ist sie auch gelb, denn der Saal hört jedes Vorhören mit. Mit nur einem Ausgang gibt es keinen anderen zur Wahl, dann meldet die Zeile nichts. Ein liegengebliebenes [🎧 Übungsprofil Rehearsal](06-settings.md#-audio-profile) ist ebenfalls rot: Alles liegt auf dem Kopfhörer, und der Saal hört nichts. Auf Rehearsal darf das Vorhören auf dem Ausgang der Musik liegen, das wird dort nicht gemeldet. |
| 🎛 Controller | Der gewählte Hardware-Controller ist verbunden. Nicht jeder Abend braucht einen, darum ist diese Zeile höchstens gelb, und sie fehlt, solange kein Controller eingerichtet ist. |
| ☀ Bildschirm und Ruhezustand | ☀ Bildschirm wach halten ist an, also bleiben Bildschirm, Beamer und Computer wach, solange Musik läuft oder der Präsentationsbildschirm offen ist. |
| 🔋 Stromversorgung | Der Computer hängt am Stromnetz. Im Akkubetrieb ist die Zeile gelb und nennt den Ladestand. Nur unter Windows, sonst fehlt die Zeile. |

Eine Zeile, die nicht grün ist, hat einen Knopf, der sie behebt:
**📊 Lautheit messen…**, **🐂 Highlights finden…**, **🔁 Doppelte
auflösen…**, **⚙ Ausgänge wählen…**, **🎛 Controller öffnen…** oder
**☀ Wach halten**. **🧭 Pfade reparieren…** steht jedes Mal in der Zeile
📁 Musikdateien, ob grün oder nicht. Das Fenster bleibt offen, während eine
Behebung läuft; **↻ Nochmal prüfen** bewertet neu. Die volle App ergänzt eine
Zeile 🎵 Musikprüfung für Tempo, Länge und den Aufbau der Runden.

## Einen Titel starten

- **▶** in einer Zeile spielt genau diesen Titel. **■** stoppt ihn.
- Die **Leertaste** pausiert den Player und setzt ihn fort, egal wo der Fokus
  ist, außer in einem Textfeld und in einer anderen Liste mit einem gewählten
  Titel: dort startet sie diesen Titel. Zwei Anschläge innerhalb der
  Doppelklick-Zeit zählen als einer, ein hastiges doppeltes Antippen
  pausiert also nicht und startet gleich wieder.
- **Eingabe** startet den in der Liste im Fokus gewählten Titel, auch in der
  Liste, die gerade spielt.
- Ein **Doppelklick** auf eine Zeile startet sie entweder sofort oder legt sie
  nur *bereit*: sie wird geladen und angezeigt, stumm, und ⏯ startet sie. Der
  Schalter dafür ist **▶️ Doppelklick startet den Titel** unter
  [⚙ Einstellungen ▸ ▶ Player](06-settings.md#player).
  Während ein Titel läuft, fragt der Doppelklick erst nach (**Laufenden Titel
  anhalten?**), und **Nein** lässt die Musik an. Ob er fragt, legt jedes
  Spiel-Set fest, mit **❓ Fragen, bevor ein Doppelklick den Titel anhält**
  unter [⚙ Einstellungen ▸ 🎛 Spiel-Sets](06-settings.md#spiel-sets); in
  allen dreien an (🏆, 🎉, 🏃). Würde der Doppelklick einen Titel mit ↩ Zeitmarke starten, heißt
  die Frage stattdessen **Zeitmarke zurücksetzen?**, und sie kommt immer: **Von
  vorn**, **An der Zeitmarke** (die Vorgabe: Enter wählt sie) oder
  **Abbrechen** (Esc), das die Musik anlässt.
- **▶** in der Zeile, **Leertaste** und **Enter** fragen bei einem Titel mit
  ↩ Zeitmarke genauso: *Ab wo starten?* **Von vorn** verwirft die Marke,
  **An der Zeitmarke** ist die Vorgabe, und **Abbrechen** startet nichts.
  Das Antippen der nächsten Runde und die Sprungpfeile fragen auch;
  Abbrechen lässt dort den laufenden Titel in Ruhe. Der Titel, der schon auf
  dem Player liegt, fragt nicht, ebenso wenig ⏯ auf der Karte, wenn es einen
  angehaltenen Titel weiterspielt; ⏯ auf einem *bereitgelegten* Titel mit
  ↩ Zeitmarke stellt dieselbe Frage. Ein Titel, den die
  Liste von selbst startet, nach der Pause oder anstelle eines Titels, der
  nicht spielt, hat niemanden zum Fragen: Er startet von vorn, und seine
  Marke fällt weg. Steht ein Titel zweimal in der Liste und startest du den
  zweiten direkt aus dem ersten heraus, kommt auch keine Frage: Er spielt
  von vorn.
- Ein *bereiter* Titel, dessen Abspielkopf du verschoben hast (ein Klick in
  die 〰 Wellenform, der Suchbalken, die Sprungtasten), fragt, wenn ⏯ ihn
  startet: *Von wo starten?* **Von vorn** (auch seine ↩ Zeitmarke fällt
  weg), **Bei m:ss**, die Stelle, an die du ihn gesetzt hast (die Vorgabe:
  Enter nimmt sie), oder **Abbrechen** (Esc), dann bleibt er bereit. Dort
  aufgenommen, kommt er herein wie ein Start an der Zeitmarke.
- **Strg + Umschalt + ← / →** springt zum vorigen oder nächsten Titel, und
  **Strg + ← / →** springt 30 s.

Jedes Deck hat in seiner unteren Leiste einen eigenen Schalter
**✋ Manuell / ⏭ Auto**:

- **⏭ Auto**: auf einen fertigen Titel folgt die nächste Zeile, so läuft eine
  ganze Runde ohne Handgriff.
- **✋ Manuell**: du startest jeden Titel selbst. Die gesprochene Ansage ist
  dann ebenfalls aus. Endet ein Titel, durch Ausblenden, die Spieldauer oder
  sein natürliches Ende, liegt die nächste Zeile stumm bei 0:00 auf der
  Player-Karte bereit, ihre Zeile markiert. **⏯** startet sie, und **⏭** geht
  von dort weiter.

Jede Liste merkt sich ihre eigene Einstellung. Die Partyliste kann von selbst
laufen, während das Turnier-Deck daneben von Hand gestartet wird.

Der Wiedergabe-Bereich zeigt immer die Werte der Liste, die du zuletzt
angeklickt hast, und beim 🏆 Turnier-Set die Länge der Zeile, die dort
ausgewählt ist. Läuft gerade eine andere Liste oder eine Wunschliste, steht in
Orange über der Länge, dass diese Einstellungen nicht für die Liste gelten, die
gerade läuft. Beim 🏆 Turnier-Set kannst du auch in der laufenden Liste eine
andere Zeile auswählen, etwa eine Rumba, während der Cha-Cha läuft: Dann zeigt
der Bereich die Einstellungen dieser Zeile, und die orange Zeile sagt, dass sie
für den gewählten Titel gelten, nicht für den, der gerade läuft.

### Ein Titel, der nicht spielt

Ist eine Datei beschädigt oder weg, lässt der Player die Fläche nicht in der
Stille stehen: Er nennt den Titel in einer kurzen Meldung, färbt seine Zeile
rot mit dem Grund im Tooltip und startet unter ⏭ Auto den nächsten Titel
derselben Runde. Unter ✋ Manuell und 🔁 hält er dort an, und am Ende einer
Runde ebenso, wie nach jedem letzten Titel. Ist **🔁 Am Ende von vorn**
an und spielt der letzte Titel der Liste nicht, geht es mit dem
ersten weiter; spielt kein Titel der Liste, hört die Musik auf. Die Markierung
verschwindet, sobald die Datei wieder spielt.

Manche MP3-Dateien liest die Audio-Maschine falsch: Sie hält sie für
stundenlang und beendet sie sofort. So ein Titel wird noch einmal aus einer
reparierten Kopie im Temp-Ordner geöffnet und spielt dann; die Originaldatei
wird nie beschrieben. Endet ein Titel trotzdem innerhalb von 5 s nach seinem
Start, zählt er als einer, der nicht spielt: Die Zeile wird rot, der nächste
Titel startet, und am Ende der Runde nennt eine Meldung ihn und schlägt
⚙ Einstellungen ▸ 🔊 Ton ▸ **🔊 Audio-Backend** ▸ *Windows* vor, das
diese Dateien richtig liest.

Spielt ein Titel in einer Sitzung zum ersten Mal aus so einer Kopie, nennt
ihn eine kurze Meldung: *🔧 „Cha Cha Cha 03“ ist beschädigt und spielt aus
einer reparierten Kopie — ersetze die Datei an ihrer Quelle.* Die Kopie
überdeckt den Fehler nur, also ersetze die Datei dort, wo sie herkommt. Eine
Kopie, die eine Woche lang nicht gespielt wurde, wird beim Start der App
entfernt; ein Titel, der sie wieder braucht, bekommt eine neue.

Die App behält das Musik-Laufwerk auch im Blick, während sie läuft:

- Ein abgezogener USB-Stick färbt seine Titel sofort rot, und eine rote
  Meldung sagt es: *🔌 Laufwerk F: ist weg: USB-Stick abgezogen? 12 Titel
  können nicht spielen, bis es wieder da ist.* Ein fehlender Titel lässt
  sich nicht starten; der laufende spielt aus dem weiter, was schon geladen
  ist.
- Ist er zurück, heißt es *🔌 12 Titel sind wieder da und können spielen*,
  und das Rot geht.
- Windows gibt einem wieder eingesteckten Stick oft den nächsten freien
  Buchstaben. Die App findet dann denselben Pfad auf dem anderen Laufwerk
  und spielt von dort: *🔌 12 Titel sind nicht mehr auf F:: auf G:
  gefunden, sie spielen von dort.* Umgeschrieben wird nichts, am nächsten
  Abend kann der Stick wieder F: sein.
- Cartwall-Pads, Wunschlisten und beim Start wiederhergestellte Decks finden
  eine verschobene Datei so, wie es [🧭 Pfade reparieren](03-playlists.md)
  tut: unter dem Referenzpfad und den Suchordnern.

Meldungen über einen Fehler oder eine Ablehnung sind rot, die anderen
schlicht.
Solange eine rote zu sehen ist, verdeckt eine schlichte sie nicht; ein
neuerer Fehler schon.

## Die Player-Karte

Die Karte oben in der Seitenleiste zeigt den laufenden Titel, seinen Tanz und
die Restzeit.

| Bedienelement | Macht |
|---|---|
| **\|◀** | Springt zurück auf 0:00 dieses Titels. |
| **⏮ / ⏭** | Voriger / nächster Titel. |
| **◀◀ / ▶▶** | 10 s zurück / vor. |
| **⏯** | Pause / weiter. In der Pause zwischen zwei Titeln startet es den nächsten Titel, wie ⏭. |
| **🔁** | Wiederholt *diesen* Titel endlos, wenn die Fläche noch voll ist oder eine Rede länger dauert. Das geht auch mit ausgeschaltetem ⏭ Auto. Schaltest du eine Liste auf ⏭ Auto, während das läuft, fragt das Programm, ob die Wiederholung ausgehen soll; sonst ginge die Liste nie weiter. Wiederholt er einen Titel, der ganz spielt, zählt das ▶ Feld bis zum eigenen Ende des Titels herunter (**🔁 m:ss**). Schaltest du ihn aus, nachdem die Ausblendung der Spiellänge begonnen hat, spielt der Titel bis zu seinem eigenen Ende weiter und blendet dort aus (**⏳ m:ss**); früher ausgeschaltet, gilt wieder die Spiellänge. |
| Ausblend-Knopf (durchgestrichener Lautsprecher) | Blendet den Titel jetzt über die Ausblendzeit aus und beendet ihn dann. |
| **☕** | Blendet den Titel über die 🔉↓-Rampe aus, die Karte blinkt dabei orange, und startet dann die Pause. Ein mit ⏯ angehaltener Titel geht direkt hinein, ein nur bereitgelegter bleibt, wie er ist. Nur da, solange **Pause zwischen den Titeln** an ist. |
| Verlängern-Knopf | Hängt eine weitere Pausenlänge an, wenn der Gruppenwechsel länger dauert. |
| **⏭** (nächster Tanz) | Nur während der Pause. Verkürzt das Warten, behält aber die Ansage: Die Pausenmusik blendet aus (die Karte blinkt dabei orange), der Tanz wird angesagt, dann startet der Titel. Ist die Ansage schon gesprochen, sind die Ansagen aus, steht ✋ Manuell oder hält ⏯ die Pause an, geht es sofort weiter. |
| **⊗** | Notfall: blendet die Musik aus und *hält* sie an. Nichts endet und nichts geht weiter. **⏯** setzt genau an dieser Stelle fort und blendet ein wie ein Titel, der an seiner ↩ Zeitmarke weiterläuft (⚙ Einstellungen ▸ ▶ Player); ein Paso Doble setzt auf den Schlag wieder ein. Auch in den letzten Sekunden eines Titels gedrückt, bleibt es danach still im Saal: Der nächste Titel liegt bereit und wartet auf ⏯. Mit den Lautstärke-Knöpfen − / + rückt er neben den Ausblend-Knopf und erscheint nur, solange ein Titel läuft. |
| **🔊** | Drei Stufen: der erste Klick senkt auf 10 %, der zweite schaltet stumm, der dritte holt die Musik wieder auf voll. Jede Stufe blendet über eine kurze Zeit (ab Werk 0,3 s, ⚙ Einstellungen ▸ ▶ Player), damit die Musik nicht knackt. Das Symbol folgt jeder Stufe, und die Anzeige unter dem Regler sagt rot **stumm**, solange stumm ist. Die Pausenmusik geht mit herunter. Wie weit abgesenkt wird, stellst du unter ⚙ Einstellungen ▸ ▶ Player ▸ ▸ Erweitert ▸ **🔉 Absenken auf** ein; der Tooltip des Knopfs nennt es. |
| Lautstärkeregler | Gesamtlautstärke. Beim Absenken und Stummschalten geht er mit der Musik herunter und zeigt, was zu hören ist; bewegst du ihn, endet das Absenken auf dieser Lautstärke. |
| **− / +** daneben | Ändern die Lautstärke um 2 % je Klick, gedrückt gehalten gleiten sie. Ein Doppelklick auf die % unter dem Regler lässt dich einen Wert eintippen. Von Haus aus an; ⚙ Einstellungen ▸ ▶ Player ▸ **➕ − / + neben den Reglern für Lautstärke und Tempo** blendet sie aus, die des Tempo-Reglers mit. |

Die Zeiten eines Titels über einer Stunde, etwa eines langen Mixes, lauten
**1:04:00** oder **64:00**, wie es ⚙ Einstellungen ▸ ▶ Player ▸
**⏱ Titel über einer Stunde** sagt.

### ⏹ Alles stopp: sofort Stille

Ein Klick auf das Audioprofil am rechten Ende der Statusleiste (**🔊** oder
**🎧** mit seinem Namen) öffnet die Profilauswahl, und an ihrem Fuß steht
das rote **⏹ Alle Musik stoppen**. Es bringt sofort und ohne Ausblenden
alles zum Schweigen, was die App spielt: die Musik (samt Überblend-Rest,
gesprochener Ansage und anstehendem Weiterschalten), jedes 🎛 Cartwall-Pad,
auch Hintergrund-Betten und endlos laufende Pads, und das 🎧 Vorhören. Es
ist für den Moment, in dem das falsche Pad losgeht. Es ist der andere Stopp
als **⊗**, das den Titel ausblendet und hält, damit die Runde weitergehen
kann.

**Umschalt + Esc** tut dasselbe, im Hauptfenster, auf der schwebenden
Cartwall und auf der Präsentation; **Esc** allein blendet nur die Pads aus.
Das ist eine [Pult-Taste](#-pult-tasten), ⌨ Tasten kann sie also verlegen.

### 〰 Die Wellenform

Unter der Zeit liegt die **Wellenform** des laufenden Titels: die leisen
Stellen, die Stille, die übersprungen wird, die Paso-Doble-Höhepunkte und wo
das Ausblenden eines gekürzten Titels beginnt. In den letzten Sekunden wird
sie rot.

Eine **grüne Linie** markiert, wo der Titel beginnt, wenn er nicht bei 0:00
startet: nach einem Vorlauf, an einem Fortsetzungspunkt oder hinter einem
übersprungenen stillen Intro. Die Strecke davor ist abgedunkelt. Mit
🌅 Einblenden ist das Einblenden **gold** getönt, das Spiegelbild des rötlich
getönten Ausblendens. Ein Titel, den eine 🔀 Überblendung hereinholt, hat
keine Goldtönung, denn die Überblendung blendet ihn ein. Ein Klick oder
Ziehen von Hand in der Wellenform nimmt die grüne Linie weg: der Titel
beginnt dann nicht mehr dort, wo sie stand.

Eine **goldene Linie**, die Farbe des Pokals, markiert, wo ein Titel in die
🥇 Feier hinein ausgeblendet wurde.

Der Umriss zeigt den mittleren Pegel der Musik oder ihre lautesten Stellen:
**〰 Darstellung der Wellenform** unter
[⚙ Einstellungen ▸ ▶ Player](06-settings.md#player) legt das fest. Bei einem
Titel, den die App noch nicht gemessen hat, wächst die Wellenform von links,
während er gelesen wird; kommt eine lautere Stelle, können die Balken dabei
etwas kleiner werden. Der nächste Titel der Liste wird schon vorher gemessen,
seine Wellenform ist deshalb meist da, wenn er beginnt.

- **Zeigst** du darauf, siehst du die Zeit unter der Maus, noch vor dem Klick.
- Ein **Klick** springt an diese Stelle. **Ziehen** spult: Abspielkopf und
  Zeiten folgen der Maus, und die Musik springt beim Loslassen. Über den
  linken Rand hinaus gezogen geht es auf 0:00.
- Die Wellenform ersetzt den Suchbalken, der dieselbe Strecke abdeckt: Man
  sieht das eine oder das andere, nie beides. Den Suchbalken bringt
  **〰 Wellenform anzeigen** zurück, ausgeschaltet unter
  [⚙ Einstellungen ▸ ▶ Player](06-settings.md#player).

Die Tempo-Zeile darunter:

- **Tempo-Regler** (beschriftet mit *Tempo*): −16 % bis +16 %, ohne die Tonhöhe zu ändern (Time
  Stretch), zum Beispiel um einen Titel auf das Tempo zu ziehen, das das
  Turnier braucht. **− / +** gehen in Schritten, gedrückt gehalten gleiten
  sie. Eine Folge von Klicks auf **− / +** zählt als eine Änderung und wird
  750 ms nach dem letzten Klick angewendet; Mausrad und Tasten wirken nach
  450 ms. **0** oder ein Doppelklick auf den Regler setzt ihn zurück. Auch
  [Pult-Tasten](#-pult-tasten) und ein Drehregler am
  [DJ-Controller](#-ein-dj-controller) bewegen ihn.
  Abseits von ±0 % zählt die Karte die getanzte Zeit: Verstrichene und
  verbleibende Zeit und der Schnitt der Spiellänge sind Zeit auf der
  Fläche, eine Spiellänge von 1:30 zeigt bei −16 % also weiter 1:30, und
  eine Änderung mitten im Titel lässt die schon getanzte Zeit, wie sie ist.
  Der Suchbalken bleibt in der Zeit der Datei.
- **TSO**: solange an, wird jeder Titel auf das mittlere Tempo seines Tanzes in
  dieser Runde gezogen, innerhalb des TSO-Bereichs. Eine Rumba mit 23 wird
  T24, ein Paso Doble mit 57 wird T58. Ein Titel ohne Tempo im Dateinamen
  wird nach seinem gemessenen Tempo angepasst und zählt im Mittel der Runde
  mit, solange es höchstens 2 Takte außerhalb des Bereichs seines Tanzes
  liegt: eine mit T22 gemessene Rumba wird T24. Liegt die Messung weiter
  daneben, ist sie wohl halb oder doppelt gezählt: Der Titel bleibt, wie er
  ist, und eine Meldung nennt Tanz, gemessenes Tempo und Bereich.
- **🛋 Gemütlich** steht auf einer Party-Liste, die keine Runde zum Mitteln
  hat, an der Stelle von TSO. Solange an, wird ein Titel, der schneller
  aufgenommen ist als das Höchsttempo seines Tanzes, darauf heruntergebremst:
  ein Jive mit T43 spielt mit T41. Ein langsamerer Titel bleibt, wie er ist;
  schneller gemacht wird nie etwas. Die Höchsttempi stehen in
  [⚙ Einstellungen ▸ 🎛 Spiel-Sets](06-settings.md#spiel-sets), und
  **Strg + Umschalt + G** schaltet es um, solange es zu sehen ist. Ein Titel
  ohne Tempo im Dateinamen wird nach seinem gemessenen Tempo gebremst, außer
  es liegt mehr als 3 Takte über dem Höchsttempo; dann sagt eine Meldung,
  dass er gelassen wurde, wie er ist.
- **📌**: hält das Tempo fest, so bleibt der Regler dort, wo du ihn gelassen
  hast, wenn der nächste Titel startet.
- **♪**: ein Knopf für zwei Karten. Sein Menü bietet **♪ Taktmessung** und
  **🎚 Equalizer**; ist eine Karte offen, schließt ein Klick sie und zeigt
  das Menü wieder. Der Knopf wird blau, solange ein Equalizer an ist
  (Musik, Stimme oder Vorhören).
  - **♪ Taktmessung**: klick im Takt mit, um das tatsächliche Tempo von
    Hand zu messen. Das ist nur eine Anzeige und ändert nichts.
  - **🎚 Equalizer**: die Equalizer-Karte neben dem Player, auf dem Reiter
    der Musik, daneben 🔈 Stimme und 🎧 Vorhören. Jede Änderung ist sofort zu
    hören und wird gespeichert; ein EQ schaltet nach einer kurzen Lücke ein
    oder aus. Das 🎚 am Vorhör-Mini-Player öffnet dieselbe Karte auf dem
    Reiter 🎧 Vorhören. Ein Klick daneben schließt sie. Nur mit dem
    FFmpeg-Backend; mehr unter [⚙ Einstellungen](06-settings.md#equalizer).

## Der Wiedergabe-Bereich

![Der Wiedergabe-Bereich](../img/playing-panel.png)

### Spieldauer und Ausblenden

- Die große Zahl ist die **Spieldauer**: jeder Titel stoppt nach dieser Zeit.
  **− / +** ändern sie in Schritten. Nach dem letzten Schritt läuft der Titel
  bis zu seinem Ende (**komplett**). Ein Doppelklick auf die Zahl lässt dich
  eine genaue Länge eintippen, zum Beispiel `1:37`.
- **Ausblenden**: die Lautstärke fährt über die letzten Sekunden auf 0.
- **in der Spieldauer**: angehakt endet das Ausblenden mit der
  Spieldauer, ein Titel mit 1:45 und 3 s Ausblenden wird also ab 1:42 leiser.
  Nicht angehakt läuft der Titel die vollen 1:45 und wird danach ausgeblendet,
  er endet also bei 1:48.

Sobald die Analyse sie gemessen hat, wird Stille am Anfang und Ende eines
Titels übersprungen. Ein Titel, dessen Datei in voller Lautstärke abbricht,
wird über seine letzten 3 s ausgeblendet; ⚙ Einstellungen ▸ ▶ Player
stellt diese Zeit ein oder schaltet es aus.

### 🐂 Paso Doble

**🐂 Paso: Stopp am Höhepunkt**: ein Paso Doble wird nicht ausgeblendet.
Er stoppt an einem Höhepunkt, dem musikalischen Break, auf den die Paare
tanzen.

- **Stopp nach Highlight** wählt welchen, meist den 2.
  Hat eine Runde in ⚙ Einstellungen → 🎛 Spiel-Sets einen eigenen Wert,
  zeigt die Zahl diesen, solange die Liste die Länge des 🏆-Sets spielt
  (eine Runde *ganz* zeigt 3). Wer sie dort ändert, ändert den Wert nur
  für diese Liste; zurückgedreht, oder mit dem 🏆-Set neu gesetzt, gilt
  wieder der Wert der Runde.
- Die Höhepunkte stehen in der Wellenform und unter **✏️ Highlights
  bearbeiten** auch dann, wenn der Paso Doble ganz läuft.
- Die Höhepunkte findet die Analyse. Fehlt einer oder sitzt er falsch, klick
  während des Abspielens genau auf dem Höhepunkt auf
  **🎯 Highlight markieren**. **✖** fragt nach, bevor es die Marken dieses
  Titels vergisst, und lässt das Programm sie dann gleich neu finden;
  **Nein** lässt sie.
- Ein Stopp, an dem der Titel schon vorbei ist, schneidet ihn nicht ab.
  Eine Marke hinter der Abspielposition oder ein Sprung über den
  scharfen Stopp lässt den Paso Doble bis zum Ende laufen.
- **✏️ Highlights bearbeiten** pausiert die Musik und setzt den Stopp aus, so
  kannst du durch den ganzen Titel spulen und seine Marken setzen. Jede
  Marke steht auf die Zehntelsekunde genau da, *0:44,3*, und die **− / +**
  daneben schieben sie um 0,1 s früher oder später, für einen Klick, der
  etwas zu früh oder zu spät kam.
- 🎯, ✖ und ✏️ wirken auf den geladenen Titel, sie erscheinen also nur,
  solange ein Paso Doble im Player steht.
- **Start nach** hält einen Paso Doble vor dem Musikstart zurück, damit die
  Paare ihre Ausgangsposition einnehmen können. Die Player-Karte zählt die
  Wartezeit dort herunter, wo die Werte des Titels stehen, mit dem Takt, in dem er läuft, *🐂 PD T60 in 5 s*,
  wie sie eine Pause herunterzählt; die Werte kommen zurück, sobald die
  Musik startet. Ein Paso Doble, der an seiner
  ↩-Marke wieder aufgenommen wird, startet sofort: die Paare stehen noch auf
  der Fläche. Mit einem 🎶 Hintergrund-Pad auf der Cartwall geht erst der
  Teppich herunter, und die Wartezeit läuft danach in der Stille, so hören
  die Paare, dass die Musik kommt. Ob der Teppich für die Wartezeit überhaupt
  unten bleibt, steht unter ⚙ Einstellungen ▸ 🎛 Cartwall ▸ **🐂 Pad unten
  lassen, solange ein Paso Doble auf den Start wartet** (von Haus aus an);
  er bleibt auch in einer Pause vor einem Paso Doble unten.

Mit ausgeschaltetem Schalter ist ein Paso Doble ein gewöhnlicher Titel.

### Weiter und Pause

- **⏭ Automatisch weiter**: derselbe Schalter wie ⏭ Auto auf dem
  Deck, das du zuletzt angeklickt hast.
- **🔁 Am Ende von vorn** und **🗑 Gespielte Titel aus der Liste entfernen**
  stehen unter ⚙ [Einstellungen ▸ ▶ Player](06-settings.md#player).
- **⏹ Stopp**: lässt die Musik von selbst enden, zum Schluss einer Party
  oder für den letzten Bus. Braucht das automatische Weiterschalten.
  - **Nie**: die Liste läuft weiter, der Standard.
  - **Nach diesem Titel**: der laufende Titel ist der letzte.
  - **Nach … Titeln**: 2 bis 99 Titel, der laufende als erster gezählt. Das
    bernsteinfarbene *noch 3* daneben zählt herunter, wie sie enden.
  - **Um …**: eine Uhrzeit aus der Liste, alle fünf Minuten. Sie bietet nur
    noch kommende Zeiten an, über Mitternacht bis 01:55 und immer mindestens
    die nächsten zwei Stunden. Mit einem Doppelklick auf die Zeit tippst du
    stattdessen eine beliebige Zeit (23:17, 2317, 23.17 oder nur eine volle
    Stunde): **Enter** oder das Verlassen des Felds stellt sie scharf, Text,
    der keine Zeit ist, bringt die alte zurück, und eine getippte Zeit, die
    nicht in der Liste steht, bleibt sichtbar. Das Feld daneben sagt, was der Titel tut, der zu
    der Zeit läuft: **zu Ende spielen** (der erste Titel, der um oder nach
    der Uhrzeit endet, ist der letzte), **um die Zeit ausblenden** oder
    **hybrid: ab 1:30 ausblenden** (ein Titel, der gerade erst begonnen hat,
    spielt zu Ende). Diese Wahl bleibt gespeichert.

  Ein Titel wird nie abgeschnitten, außer eine *Um …*-Zeit ist aufs
  Ausblenden gestellt: er spielt zu Ende, dann wartet der nächste auf dem
  Player auf ⏯. Ein ⏭ zählt nicht als Ende. Der Stopp gilt nur für diesen
  Abend. Eine Uhrzeit bietet die App [nach einem Absturz oder
  Neustart](#-nach-einem-absturz-oder-neustart) wieder an, eine Anzahl Titel
  nicht.
- **🌙 Danach**: ein Rausschmeißer für nach dem geplanten Stopp, *Who moved
  the clock today* oder ähnlich. **📂** wählt ihn, **✕** entfernt ihn. Er
  spielt in der Lautstärke der Musik bis zu seinem Ende (🔉↓ blendet ihn
  aus); danach wartet der nächste Titel auf ⏯. Er folgt nur dem ⏹ Stopp
  oben, nie einem ⏹ von Hand. Der Titel bleibt gespeichert.
- **Pause zwischen den Titeln**: Zeit für die Paare zum Wechseln oder
  Durchatmen. Solange sie zählt, blinkt die Karte orange, wie beim Warten vor
  einem Paso Doble. Aus, folgt der nächste Titel sofort. Braucht das
  automatische Weiterschalten: Unter ✋ Manuell verschwindet die Zeile aus dem
  Bereich und kommt unter ⏭ Auto mit ihren Sekunden zurück.
  Was als Nächstes kommt, kannst du währenddessen noch ändern: Nach **↺** auf
  dem nächsten Titel spielt der, der an seine Stelle rückt, ein von Hand
  verschobener Titel kommt von seinem neuen Platz, und **Strg + Z** beendet
  die Pause nicht. **↺** auf einem Titel, der auf ⏯ wartet, wirkt genauso.
  🛑 *Ausblenden und halten* am Handy oder am Controller beendet die Pause:
  Der nächste Titel wartet auf ⏯.
- **🎶 Pausenmusik**: ein Hinweis in einer Zeile unter dem Pausenschalter. Die
  Pausenmusik ist die [▶ Warteschlange](#-eine-warteschlange-aus-pads) der
  Cartwall: Eine Pause startet sie beim ersten 🎶 Hintergrund-Pad, sofern
  nicht schon ein Lauf der Warteschlange geht. Pads ohne 🎶 werden
  übersprungen, weil sie über den Titel hinweg weiterspielen würden. Ohne
  🎶 Pad in der Warteschlange spielt das ausgewählte 🎶 Pad für sich; ist
  keines ausgewählt, spielt nichts. Ein 🎶 Pad, das schon läuft, spielt einfach
  weiter. Die 🎶 Pads werden unter der gesprochenen Ansage leiser wie die Musik und
  treten zurück, wenn der nächste Titel startet. Um die Pausenmusik zu
  ändern, ändert man die Warteschlange.
  Eine ⭐ Wunschliste bekommt keine Pausenmusik: Ihre Pausen bleiben still,
  und der Hinweis sagt das, solange der Bereich eine Wunschliste zeigt.
  Solange die Pausenmusik spielt und das Deck steht, sind Lautstärke- und
  Tempo-Regler der Karte samt − / + ausgegraut: Die Pads folgen dem Regler
  der Cartwall und spielen in ihrem eigenen Tempo. Mit dem nächsten Titel
  kommen sie zurück. **🔊** bleibt bedienbar, denn sein Absenken nimmt auch
  die Pausenmusik herunter.
- **🔀 Überblenden**: die letzten Sekunden eines Titels und die ersten des
  nächsten spielen zusammen. Der alte blendet aus, während der neue einblendet,
  so hört die Fläche nie eine Lücke. Die Beschriftung ist ein Schalter: aus,
  endet ein Titel und dann beginnt der nächste. Die Sekunden daneben (0,5 bis
  10, in halben Sekunden) bleiben eingestellt, solange er aus ist, sodass er
  beim Einschalten auf ihnen weitermacht; beim ersten Mal sind es 4 s. Das
  kleine Bild zeigt die
  Überblendung wie ein DJ-Mixer: rot der ausgehende Titel, grün der kommende,
  und je steiler das Kreuz, desto kürzer die Überblendung. *aus* ist ein harter
  Schnitt.

  Der Knopf links vom Bild wählt die Form der Überblendung, und das Bild folgt
  ihm:
  - **gleiche Leistung** (Standard): die beiden Titel ergeben zusammen einen
    gleichmäßigen Pegel über die ganze Strecke, richtig für zwei verschiedene
    Songs.
  - **geradlinig**: zwei gerade Linien, wie ein einfacher Mischpult-Fader es
    macht, in der Mitte etwas leiser.
  - **S-Kurve**: gleichmäßig wie gleiche Leistung, aber an beiden Enden
    langsam: der neue Titel ist anfangs kaum da, der alte klingt noch nach.

  Eine Überblendung, die schon läuft, behält die Form, mit der sie begann.
  Rund um sie wandert eine gelbe Linie durch das Bild, mit einem Punkt auf
  jeder Kurve, wo die beiden Titel gerade stehen. Sie kommt einige Sekunden
  vor der Überblendung am linken Rand herein, erreicht die Rampe genau, wenn
  der nächste Titel einsetzt, und geht danach am rechten Rand hinaus. So
  sieht man eine Überblendung kommen.

  Sie passiert nur, wo die Liste von selbst ohne Pause weiterläuft. Eine Pause,
  ⏭ automatisches Weiterschalten aus, das 🏁 Ende einer Runde, ein 🔁 Titel,
  ein 🐂 Paso Doble bis zum Höhepunkt und ein 🔉↓ Ausblenden von Hand behalten
  das gewohnte Ende. Solange eine Pause an ist, verschwindet die Zeile: eine
  Pause braucht kein Überblenden, und was der Pausenschalter zeigt, steht
  direkt unter ihm. ⏭ blendet genauso in
  den nächsten Titel über, auch in die nächste Runde. ⏹, ⏭ oder ein Klick
  auf einen anderen Titel während der Überblendung schneidet den alten
  Titel sofort ab. Jede Wiedergabeliste behält ihren eigenen Wert.

- **🥇 Feier: Musik spielt weiter**: Nachdem die Spieldauer einen
  Titel ausgeblendet hat, sinkt er ab und kommt als Hintergrund wieder
  hoch, während die Paare feiern, bis **🔉↓** ihn ausblendet, der nächste
  Titel startet oder die Datei endet. Ein Schalter der Liste wie die
  anderen, pro Wiedergabeliste gemerkt und ab Werk aus. Er braucht eine
  Spieldauer: bei *komplett* wird nichts gekürzt, dann ist der Schalter
  weg. Er folgt nur ✋ Manuell: unter ⏭ Auto folgen ⏸ Pause und ihre Musik
  jedem Titel, und ein Titel endet wie immer. Die
  [Wellenform](#-die-wellenform) markiert mit einer goldenen Linie, wo der
  Titel in die Feier überging, und die goldene Zeile unter den Ziffern
  sagt *Spielt nach der Länge weiter*. Lautstärke, Absenken und Zeiten
  stehen in
  [⚙ Einstellungen ▸ ▶ Player ▸ Erweitert ▸ 🥇 Feier](06-settings.md#-feier-die-musik-spielt-weiter).

### 🔈 Nächsten Tanz ansagen

Die App sagt den nächsten Tanz laut an. Ab Werk nennt sie nur den Tanz,
„Langsamer Walzer“; **📣 „Nächster Tanz“ vor dem Tanz sagen** in
⚙ Einstellungen ▸ ▶ Player schaltet die Einleitung wieder ein,
„Nächster Tanz: Langsamer Walzer“. **🔢 Nur die Gruppe** sagt stattdessen nur
„Gruppe 1“, für einen Trainingsabend.

- Mit Pause kommt die Ansage kurz bevor die Pause endet, so wie ein Sprecher
  in die Pause hinein spricht. Das Ein- oder Ausschalten der Ansage lässt
  Pause und Überblenden, wie sie sind.
- Ist die Ansage auf nur die Gruppe gestellt, fragt das Einschalten, was sie
  sagen soll: **Nur der Tanz** (die Vorgabe), **Tanz mit Gruppe** oder
  **Nur die Gruppe** (Esc), das die Einstellung behält. Eine liegengebliebene
  Trainings-Einstellung würde auf einer Party sonst nie einen Tanz nennen.
- Ohne Pause wird der Tanz genannt, wenn der Titel startet: **über den ersten
  Takten** (die Musik wird unter der Stimme leiser) oder **vor dem
  Musikstart** (die Musik folgt der Ansage), je nach ⚙ Einstellungen ▸
  ▶ Player.
- Mit 🔀 Überblenden wird der Tanz genannt, sobald die Überblendung durch
  ist, über der Musik, egal was eingestellt ist. Ein 🐂 Paso Doble mit
  Wartezeit vor dem Start wird nur einmal genannt, zu Beginn der Wartezeit.
- Stimme, Gruppennummer und über/vor der Musik werden unter ⚙ Einstellungen
  ▸ ▶ Player eingestellt (siehe [Einstellungen](06-settings.md)).
  Solange der Schalter an ist, nennt eine Zeile darunter die Wahl kurz, etwa
  *Gemischte Stimmen · mit Gruppe · über der Musik*. Beim Überblenden fehlt
  der letzte Teil. Ein Tanz, der nie aufgenommen wurde, wird nicht angesagt.
- Die Ansage ist deutsch bei deutscher Oberfläche, und bei einer anderen, wenn
  **Deutsche Tanz- und Rundennamen auch in einer anderssprachigen Oberfläche**
  angehakt ist. Sonst ist sie englisch („Slow Waltz“, mit Einleitung „Next dance: Slow Waltz“); eine
  Aufnahme, die bei den englischen fehlt, kommt aus den deutschen.

### Abspiel-Sets

Drei Sets stellen den ganzen Bereich auf einmal um. Von Haus aus zeigt der
Bereich einen Knopf, benannt nach dem Set, das an ist: golden 🏆, violett 🎉,
grün 🏃. Ein Klick geht zum nächsten Set (🏆, 🎉, 🏃 und wieder von vorn) und
schaltet das 🏆 Set an, wenn keins an ist. Ein Haken in
[⚙ Einstellungen ▸ 🎛 Spiel-Sets](06-settings.md#spiel-sets) bringt einen
Knopf je Set zurück.

- **🏆 Turnier-Set**: 1:45 Spieldauer, danach 3 s Ausblenden, keine Pause,
  kein Überblenden, kein automatisches Weiterschalten, keine Ansage.
  Es stellt auch den 🐂 Paso Doble auf die Werte des Sets: von Haus aus
  Stopp nach dem 2. Highlight und Start nach auf 0 s. Es leuchtet golden, solange der Bereich
  auf diesen Werten steht.
- **🎉 Party-Set**: jeder Titel in voller Länge mit 3 s Ausblenden darin,
  kein 🔀 Überblenden, automatisch weiter, keine Pause und keine Ansage.
  Der 🐂 Paso Doble stoppt nach seinem 2. Highlight und startet nach 1 s.
  Es wird von selbst angewandt, wenn du aus dem 🤸 Party-Bereich spielst, und
  zurückgeschaltet, wenn ein Turnier-Deck übernimmt.
- **🏃 Trainings-Set**: die Spielweise der Party mit der Pause wieder an:
  25 s zwischen den Titeln, zum Reden und Aufstellen. Der 🐂 Paso Doble stoppt
  nach seinem 2. Highlight und startet 2 s nach dem Aufruf. Die Länge der Pause
  stellst du im Reiter Spiel-Sets ein.

Bei den einzelnen Knöpfen schaltest du ein leuchtendes Set mit einem zweiten Klick wieder aus: die
Liste kehrt zu den Werten zurück, auf denen sie vorher stand. Gibt es nichts
zum Zurückkehren, etwa nach einem Neustart der App, bleibt das Set an, und ein
Hinweis sagt das.

Was jedes Set enthält, legst du selbst fest, unter
[⚙ Einstellungen ▸ 🎛 Spiel-Sets](06-settings.md#spiel-sets).

Das Turnier-Set kann einem Tanz auch **eine eigene Spieldauer** geben, zum
Beispiel 1:30 für den Wiener Walzer und 1:37 für den Tango. Solange
eine Liste die Dauer des 🏆 Sets spielt, zeigt die große Zahl die Dauer dieses Tanzes,
und darunter steht der Tanz in Gold. Das ist der Tanz, der gerade spielt, sonst
die gewählte Zeile. **− / +** und Eintippen ändern dann die Dauer dieses Tanzes,
nicht die der Liste. Die Dauer entscheidet, mit einer Ausnahme: auf ⏭ Auto ohne Pause (Übungsmusik
am Stück) spielt jeder Titel die Dauer der Liste. ⏭ Auto mit Pause, wie in einer
Runde, behält die Dauer jedes Tanzes. Änderst du die Dauer der Liste von Hand, gilt
ab dann ihre eine Dauer für jeden Tanz. Ab Werk spielt das
🏆 Set 1:30 für Langsamen Walzer, Wiener Walzer, Quickstep und Jive und 1:37
für Tango, Slowfox, Samba, Cha-Cha-Cha und Rumba. Der Paso Doble läuft
komplett oder bis zu seinem Highlight, siehe
[⚙ Einstellungen ▸ 🎛 Spiel-Sets](06-settings.md#spiel-sets).

**🥇 Finale: Die Musik spielt weiter.** Im Finale tanzen die Paare gern
weiter oder feiern, wenn die Spieldauer um ist. Eine Liste im 🏆 Set, an
der niemand etwas angefasst hat, folgt ⚙ Einstellungen ▸ 🎛 Spiel-Sets:
Wähle dort **Nach dem letzten Tanz des Finales** oder **Nach jedem Tanz
des Finales**; von Haus aus steht es auf **Aus**. Ein Klick auf den
Schalter **🥇 Feier** der Liste geht vor, ein oder aus. Jede andere Liste
spielt nur weiter, wenn ihr Schalter an ist. Zwischen zwei Tänzen des
Finales spielt er statt der ⏸ Pausenmusik. Eine Runde gilt als Finale,
wenn sie *Finale*, *Final* oder *Endrunde* heißt. Der Wiedergabe-Bereich
zeigt dann *eigene Länge, spielt dann weiter*.

### 🖥 Präsentation

**🖥 Präsentation** öffnet ein zweites Vollbildfenster für einen Beamer oder
einen Monitor, der zur Fläche zeigt. Es zeigt den laufenden Titel mit seinem
Tanz und die nächsten drei Titel. Hat die laufende Zeile eine Gruppe, nennt die
Tanzzeile sie: *Langsamer Walzer · Heat 2* oder *Gruppe 2*, mit den deutschen
Namen. Ein Tanz, der in seiner Runde nur einmal gespielt wird, zeigt den Tanz
allein. Die Handy-Fernbedienung liest dieselbe Zeile. Ein kommender Titel,
den sich ein Gast gewünscht hat (siehe [📨 Gästewünsche](#-gästewünsche)),
trägt rechts neben seinem Titel einen kleinen Brief mit Herz, in der
Farbe seines Tanzes; sonst bleibt die Zeile, wie sie ist. Läuft er, steht
der Brief neben dem großen Titel.

![Der Präsentationsbildschirm](../img/presenter.png)

- Das Feld daneben wählt den Bildschirm.
- **🕒**, am Ende derselben Zeile, hält einen Zeitplan für den Abend, etwa Essen oder den
  Eröffnungstanz. Er ist eine zweite Seite der Präsentation. **T** schaltet
  dort zwischen den Seiten um.
- **Esc** schließt die Präsentation. Ein Doppelklick darauf verlässt den
  Vollbildmodus. Beim Beenden der App schließt sie sich mit.

Ihre Farben stellst du unter
[⚙ Einstellungen ▸ 🎨 Aussehen](06-settings.md#aussehen) ein.

**☀ Bildschirm wach halten** hält Bildschirmschoner und Bildschirm-Abschaltung
auf, solange Musik läuft (auch ein Pad der Cartwall, etwa die 🎶 Pausenmusik)
oder die Präsentation offen ist, und noch zehn Minuten danach, damit der
Bildschirm zwischen den Titeln an bleibt.

## 🎧 Vorhören über Kopfhörer

Mit einem zweiten Ausgang, zum Beispiel Kopfhörern am Pult, hörst du einen
Titel vor, während der Saal die Musik hört. Wähl diesen Ausgang unter
[⚙ Einstellungen ▸ 🔊 Ton ▸ 🔈 Ausgänge ▸ 🎧 Vorhören](06-settings.md#-ausgänge).

- **▶** in der 📚 Bibliothek und im Bereich 🏆 Turniere spielt dann auf dem
  Vorhör-Ausgang, ebenso ▶ in den Fenstern für ähnliche Titel und Duplikate.
  Die Musik läuft weiter.
- Das Vorhören hat einen eigenen Mini-Player mit Suchbalken, ⏮ / ⏭ und
  Lautstärke, die zugleich die Hauptlautstärke ist: Der Regler zeigt und
  setzt denselben Pegel wie der des Players. **✕** darauf stoppt nur das
  Vorhören; **Esc** stoppt und schließt es ebenfalls, wie **Strg + X**.
- **Strg+←/→** springt im Vorhören um 30 s, solange es läuft, in den
  Bereichen und Fenstern, die vorhören. Auf einer Deck-Zeile springen sie
  weiter in der Musik.
- **▶** in einer Deck-Zeile startet weiterhin die Musik für den Saal.
- **🎧 Vorhören** im Rechtsklickmenü einer Zeile in einer Playlist oder
  Wunschliste spielt den Titel dort ab: zum Prüfen, bevor der Saal ihn
  hört, oder für einen Musikwunsch, der noch nicht in der Bibliothek ist.
  Noch einmal gewählt, hört er auf (**🎧 Vorhören beenden**).
- Ist der Vorhör-Ausgang nicht angeschlossen, spielt er auf dem
  Systemstandard. Ist dieser Standard der Ausgang der Musik, wird das
  Vorhören mit einer Meldung abgelehnt: ein Vorhören über die Anlage ist
  schlimmer als keins. Dasselbe gilt für ein Kanalpaar wie „Out 3/4“, das
  die Karte der Musik nicht mehr hat; ein Vorhören, das dort schon läuft,
  hört auf. Ein Computer mit nur einem Ausgang hat keinen
  anderen zur Wahl, dort spielt das Vorhören auf ihm.
- Steht er auf **Wie die Musik**, spielt ▶ in der 📚 Bibliothek und im Bereich
  🏆 Turniere trotzdem in diesem Mini-Player, auf dem Ausgang der Musik und
  neben ihr. Der Haupt-Player und seine Karte bleiben, wie sie sind. Ein ▶ im
  Deck stoppt es.

## 🎧 Laute Musik auf einem Kopfhörer

Eine Lautstärke, die für die Beschallung passt, kann im Kopfhörer wehtun. Im
Ohr kommt der Regler des Players mal der Systemregler an, 100 % in der App bei
7 % am Systemregler sind also in Ordnung, 100 % auf beiden nicht. Soll ein
Titel auf einem Ausgang spielen, der am Kopf getragen wird, und liegt dieses
Produkt über 70 %, hält das Pult die Musik an und fragt zuerst:

- **⚠ LAUTE MUSIK AUF EINEM KOPFHÖRER** nennt den Ausgang und beide
  Lautstärken. Bis du antwortest, spielt nichts.
- **Auf … senken** gibt es zweimal und stellt den Regler des Players so, dass
  Regler mal Systemregler auf den Wert am Knopf kommt. Steht der Regler auf
  100 %, bieten die Knöpfe 30 % und 50 % an, darunter 50 % und 70 %.
  **Enter** und **Esc** nehmen den höheren.
- **… beibehalten** spielt in der Lautstärke, die es war.

Gefragt wirst du einmal je Stufe: Was du gewählt hast, gilt, bis die App
schließt, und erst eine lautere Einstellung fragt erneut. Wer wieder auf eine
Stufe hochgeht, nach der schon gefragt wurde, sieht nur einen roten Hinweis,
solange Musik spielt. Geprüft wird, wenn ein Titel startet, die Ausgänge
wechseln, Einstellungen angewendet werden und der Regler zur Ruhe kommt.

Welche Ausgänge zählen: Windows meldet die Art jedes Ausgangs, Kopfhörer und
Headsets werden also abgefragt, ein Audio-Interface, HDMI oder S/PDIF nie. Auf
einem Mac oder unter Linux, und wo ein Treiber nur „Lautsprecher“ sagt,
entscheidet der Name des Ausgangs (Headset, Kopfhörer, AirPods und ähnliche).
Die eingebaute Buchse eines Macs kann auch einen Lautsprecher speisen, darum
wird dort nur gefragt, wenn alles auf 100 % steht.

## 🔈 Musik fast ganz leise

Ein Regler, der nach einem leisen Wunschtitel oder einem Test unten geblieben
ist, fällt leicht erst auf, wenn der Saal nichts hört. Soll ein Titel starten,
während der Musikregler des Players unter 25 % steht, hält das Pult ihn an und
fragt **🔈 Die Musik steht auf … %. Ist das so gewollt?** Bis du antwortest,
spielt nichts.

- **50 %**, **75 %** und **100 %** stellen den Regler auf diesen Wert und
  spielen.
- **… % beibehalten** spielt in der Lautstärke, die es war. **Enter** und
  **Esc** behalten sie.

Nach **Beibehalten** fragt das Pult nicht mehr, wie weit der Regler auch
sinkt, bis er einmal auf 100 % stand; danach fragt ein Start unter 25 % wieder. Weiterspielen nach ⏸, ein 🔀 Crossfade und
eine ⭐ Wunschliste fragen nie: Musik in dieser Lautstärke ist schon zu hören,
und Wunschtitel und Hintergrundmusik sind oft absichtlich leise.

## 🎛 Die Cartwall

**🎛 Cartwall** in der Werkzeugleiste zeigt eine Wand aus Sample-Pads:
Fanfaren, ein Trommelwirbel, die Nationalhymne, ein Jingle für die
Siegerehrung.

![Die Cartwall rechts neben den Decks angedockt](../img/main-cartwall.png)

- Ein **Klick auf ein Pad** feuert es über die laufende Musik. Hält man ein
  laufendes Pad gedrückt und zieht darüber, springt es an diese Stelle: Das
  gespielte Band folgt der Maus, und beim Loslassen springt das Pad, vor oder
  zurück. Noch ein Klick blendet es aus, in 1 s. ⚙ Einstellungen ▸ 🎛 Cartwall ▸
  **⏱ Erneut angetippt oder ⏹ — Pad ausblenden über** stellt diese Zeit für die ganze Wand ein; **Eigenes Ausblenden** in den
  **⚙ Einstellungen…** eines Pads gibt ihm eine eigene.
- **Strg + 1 … 9** feuern die ersten neun Pads der sichtbaren Seite.
- **⏹ Alles stoppen** oder **Esc** blendet jedes Pad aus.
  [**⏹ Alle Musik stoppen**](#-alles-stopp-sofort-stille) in der
  Profilauswahl, oder **Umschalt + Esc**, schneidet jedes Pad und die Musik
  sofort ab, ohne Ausblenden.
- **🔊** daneben ist die eigene Lautstärke der Cartwall, für alle Pads. Sie
  ist von der Musiklautstärke getrennt: wird die Musik leiser gezogen,
  bleiben die Pads, wo sie sind. Die Lautstärke eines Pads (in seinen
  **⚙ Einstellungen…**) gilt relativ dazu. Die Tasten
  **Strg + Alt + ↑ / ↓**, die **− / +** neben dem Regler und ein
  Controller-Fader stellen sie auch. Ein Klick auf **🔊** schaltet die Wand
  stumm (aus 🔊 wird 🔇, und ihr Wert zeigt ein rotes *stumm*); ein zweiter
  Klick holt sie zurück. Beides blendet wie 🔊 am Player. Eine stumme Wand
  macht die Musik auch nicht leiser, und der Tooltip jedes Pads sagt
  *Cartwall ist stummgeschaltet: dieser Pad ist nicht zu hören*. Die
  Stummschaltung bleibt über einen Neustart nicht erhalten.
- **✏** entsperrt die Wand zum Bauen. Zieh Audiodateien auf ein Pad, um es zu
  füllen. Eine Mehrfachauswahl füllt die freien Pads danach. Zieh ein Pad auf
  ein anderes, um die beiden zu tauschen. Ein klingendes Pad spielt weiter,
  so stellst du ein Bett ein, während du es hörst; bei eingeschaltetem ✏
  wählt ein Klick es aus, also stoppt es **⏹ Alles stoppen** oder **Esc**.
  Sperr die Wand vor dem Turnier wieder, damit nichts aus Versehen
  verrutscht.
- Bei eingeschaltetem **✏** bietet ein **Rechtsklick auf ein Pad** seine
  🎨 Farbe, 🗑 Leeren, **📄 Auf Seite verschieben** oder
  **⚙ Einstellungen…** für Beschriftung, Lautstärke, eigene Taste,
  🔁 endlose Wiederholung und was es absenkt, solange es spielt:
  **🔈 Hauptmusik absenken**, **🔈 Andere Pads absenken** (ein Titel auf
  einem anderen Pad geht nach unten und kommt danach auf seine eigene
  Lautstärke zurück) oder beides. Wie weit, steht unter ⚙ Einstellungen ▸
  🎛 Cartwall. Leiser macht
  nur ein Pad, das du antippst: Rückt die Warteschlange zum nächsten Pad
  weiter oder füllt ein Pad eine Pause, bleibt die Musik, wo sie ist. Senkt
  ein Pad die Musik ab, geht der Lautstärkeregler mit nach unten; eine Hand
  am Regler hebt das Absenken auf, und was du einstellst, ist sofort zu
  hören. *Auf Seite
  verschieben* legt das Pad auf denselben Platz der anderen Seite, wenn der
  frei ist, sonst auf ihr erstes freies Pad; eine volle Seite nimmt, was
  passt, und sagt, wie viele verschoben wurden. Bei gesperrter Wand bietet der Rechtsklick
  **⚙ Cartwall-Einstellungen…**, das die ⚙ Einstellungen auf ihrem Reiter
  [🎛 Cartwall](06-settings.md#cartwall) öffnet, und **⌨ Tastenkürzel…**.
- **🎶 Hintergrund** dreht das um: Das Pad selbst verstummt, solange ein
  Titel läuft, und blendet sich wieder ein, sobald der Titel zu Ende ist. Das passt für eine
  Hintergrundmusik, die den ganzen Abend läuft. Ein Haken bei 🎶 Hintergrund setzt das Pad auf die Bett-Lautstärke, ab
  Werk 50 % (⚙ Einstellungen ▸ 🎛 Cartwall). Ein Hintergrund-Pad macht
  die Musik nie leiser, wird aber unter der Ansage leiser wie die Musik. Bei
  Pads auf *Pausieren* zeigt ein Pad, das unter einem Titel stillsteht, **⏸**,
  mit seiner Nummer in der Warteschlange daneben, falls es eine hat. Ein Titel wartet, bis der Hintergrund ausgeblendet
  ist, und startet dann in die Stille; soll er sofort über das Ausblenden
  starten, soll das Pad stattdessen pausieren, oder soll es schneller oder
  langsamer ab- und wieder auftauchen, siehe ⚙ Einstellungen ▸ 🎛 Cartwall ▸
  **🎶 Pads mit 🎶 Hintergrund**. Der Hintergrund bleibt auch unten,
  solange ein 🐂 Paso Doble auf den Start wartet, solange ein Titel auf seine
  Ansage wartet (⏳ *vor dem Musikstart*) und solange der Player mit ⏯
  angehalten ist: Anhalten heißt, alle Musik steht. Ein Hintergrund-Pad, das
  du in diesem Anhalten antippst, ist zu hören. Ein Stopp oder ein Ausblenden
  in die Pause zwischen zwei Titeln lässt die Betten weiterhin hochkommen,
  ebenso 🛑 *Ausblenden und halten*: Der Titel wartet auf ⏯, und die Betten
  laufen unter der Durchsage.
- **S Die anderen Pads stoppen** in den **⚙ Einstellungen…** eines Pads
  blendet alle anderen laufenden Pads aus, sobald dieses startet. Das passt
  für eine Hymne oder eine Siegerfanfare, die den Raum braucht.
- **🔁 endlose Wiederholung** fängt die Datei an ihrem Ende von vorn an, so
  wie es ⚙ Einstellungen ▸ 🎛 Cartwall ▸ **🔁 Am Loop-Punkt eines Pads**
  sagt: **Überblenden** (ab Werk) startet die nächste Runde 3 s vor dem Ende
  auf einer zweiten Stimme und blendet beide ineinander, **Ausblenden und
  neu starten** senkt das Pad über 1 s ab und startet es neu, **Hart stoppen
  und neu starten** springt sofort zurück. Jede Runde beginnt dort, wo die
  Musik beginnt: Eine längere Stille am Anfang oder Ende der Datei (ab
  1,5 s, gefunden von der 🔇 Stille-Prüfung) bleibt weg. **Eigene
  Überblendung** in den **⚙ Einstellungen…** des Pads gibt einem Pad eine
  eigene Länge.
- **🔇 Stille am Anfang und Ende der Datei überspringen** in den
  **⚙ Einstellungen…** eines Pads startet es dort, wo seine Musik beginnt, und
  beendet es, wo sie aufhört. So klingt ein Jingle, der mit einem Moment
  Stille anfängt, beim Antippen und nicht einen Schlag später, und das nächste
  Pad einer Warteschlange folgt ohne Lücke; der Countdown läuft bis zum Ende
  der Musik, und ein endlos laufendes Pad beginnt dort seine nächste Runde.
  Die App sieht sich die ersten und die letzten 10 s der Datei an, wenn die
  Wand lädt und wenn du das Pad speicherst, und findet Lücken ab etwa 0,05 s.
- Die Fläche eines Pads zeigt, wie es sich verhält: 🔁 endlose Wiederholung,
  ↓ senkt die Musik oder die anderen Pads ab, ⇓ senkt beides ab,
  ♫ Hintergrund, 🅂 stoppt die anderen Pads, dazu
  seine Lautstärke, wenn sie unter 100 % liegt. Der Tooltip des Pads nennt jede angehakte Option und was sie beim Abspielen bewirkt.
- Mit **✏** wählt ein Klick ein Pad aus, statt es abzufeuern, und
  **Strg+Klick** oder **Umschalt+Klick** nimmt weitere dazu. Ein
  ausgewähltes Pad trägt einen bernsteinfarbenen Rahmen. Ein Rechtsklick
  auf ein ausgewähltes Pad wirkt dann auf alle: 🎨 Farbe, 🗑 Pad leeren,
  📄 Auf Seite verschieben oder **⚙ Einstellungen…**. Wie im Tag-Editor für mehrere Titel ist dort ein
  Kästchen halb angehakt, wo sich die Pads unterscheiden, und Farbe oder
  Lautstärke steht auf **< beibehalten >**. Was du einstellst, gilt für alle
  Pads; was du so lässt, behält jedes Pad für sich, zum Beispiel 🔈 Musik
  leiser oder 🅂 für sechs Pads auf einmal.
  Beschriftung und Taste bleiben bei jedem Pad.
- Die Seitenpfeile, sichtbar ab einer zweiten Seite, schalten die Seiten um, **Strg + Alt + ← / →** ebenso; **Strg + Alt + 1** bis **4** springen direkt auf Seite 1 bis 4. Ein Doppelklick auf den Seitennamen
  benennt die Seite um. Das Größenfeld legt das Raster fest, zum Beispiel
  2 × 7. Ein kleineres Raster verliert nie ein Pad.
- **🗂** exportiert oder importiert die Wand oder packt alle Pads auf eine
  Seite.
- Zieh die Wand links oder rechts ans Fenster, unter die Decks oder als
  eigenes Fenster hinaus. **📌** holt eine schwebende Wand zurück.

### ▶ Eine Warteschlange aus Pads

Für eine Reihe Jingles oder die Einlaufmusik Paar für Paar spielt die Wand
Pads selbst nacheinander ab.

![Drei Pads in der Warteschlange, das erste läuft, und ein unter einem Titel angehaltenes Bett](../img/cartwall-queue.png)

Das erste Pad läuft (**▶ 1**), die nächsten beiden warten (**≡ 2**, **≡ 3**), und
das Pad darunter ist ein unter einem Titel angehaltenes 🎶 Bett: seine Zeit steht
grau hinter den Pausenstrichen.

- Bei gesperrter Wand legt **Strg+Klick** ein Pad in die Warteschlange. Ein
  🎶 Pad, das noch auf voller Lautstärke steht, kommt mit der Bett-Lautstärke
  hinein; ein von Hand gesetzter Pegel bleibt. Die
  Reihenfolge der Klicks ist die Reihenfolge, in der sie spielen. Ein kleines
  **≡ 1**, **≡ 2** … auf dem Pad und ein dunkelblauer Rand, tiefer als das
  Blau eines laufenden Pads, zeigen seinen Platz. Ein zweiter Strg+Klick nimmt es wieder heraus.
- **Ein Klick auf ein Pad der Warteschlange** startet sie dort. Endet das
  Pad, beginnt das nächste; nach dem letzten geht es mit dem ersten weiter.
  Eine Warteschlange aus einem Pad spielt es immer wieder.
- Das laufende Pad zeigt **▶** statt **≡**.
- In der Warteschlange gilt die 🔁 Endloswiederholung eines Pads nicht, sonst
  käme sie nie weiter: sein 🔁 ist rot durchgestrichen, und das Pad zählt
  herunter wie jedes andere. Allein in der Warteschlange wiederholt es sich aber,
  darum bleibt sein 🔁 dann unverändert. Alles andere (Lautstärke, Musik leiser,
  🎶 Hintergrund, das Ausblenden) bleibt, wie es am Pad eingestellt ist.
- Ein Pad, dessen Datei fehlt, wird übersprungen, mit einem Hinweis in der
  Statusleiste. Fehlen alle, hält die Warteschlange an.
- Eine Pause zwischen zwei Titeln startet die Warteschlange nur, solange kein
  anderes 🎶 Hintergrund-Pad klingt und kein 🔁 endloses Pad läuft, das du
  von Hand gestartet hast. Stoppst du dieses Pad, startet die Warteschlange,
  falls die Pause noch läuft.
- **Ein Klick auf das laufende Pad**, **⏹ Alles stoppen**, **Esc** oder ein
  Pad mit **S Die anderen Pads stoppen** beendet die Warteschlange. Ein gewöhnliches Pad dazwischen lässt sie weiterlaufen.
- Die Warteschlange wird mit der Wand gespeichert. Nach einem Neustart ist
  sie noch da, aber es spielt nichts, bis du eines ihrer Pads anklickst.

### ⌨ Die Tasten der Cartwall

Bei gesperrter Wand öffnet **Rechtsklick auf ein Pad ▸ ⌨ Tastenkürzel…** das Fenster
**⌨ Tasten** auf seinem Reiter **🎛 Cartwall**. Ist die Wand mit ✏
entsperrt, öffnet es auch der Knopf **⌨** neben ✏. Der Reiter listet jede
Taste, auf die die Wand hört:

- **Slot-Vorgaben** feuern das Pad, das auf der sichtbaren Seite in diesem
  Slot sitzt, so trifft derselbe Finger auf jeder Seite dieselbe Ecke. Slot 1
  bis 9 beginnen auf **Strg + 1 … 9**.
- **Pad-Tasten** wandern mit ihrem Pad, wohin es auch verschoben wird, und
  gehen von jeder Seite aus. Ein Pad ohne eigene Taste hört auf die Taste
  seines Slots.

![Die Tasten der Cartwall, eine Taste doppelt vergeben](../img/cartwall-keys.png)

Für eine Taste klickst du **Anlernen** und drückst sie. Jede Taste geht, auch
F13 bis F24 von einem Stream Deck oder einem Makro-Keypad. Solange es wartet,
heißt **Anlernen** **Abbrechen**: ein zweiter Klick behält die alte Taste.
**✕** nimmt die Taste weg.

Eine doppelt vergebene Taste wird in ihrer Zeile markiert.
**⚠ schon belegt von Anthem (p1)** nennt das Pad oder den Slot, der sie hat,
und **⚠ Die App nutzt diese Taste: …** nennt eine [Pult-Taste](#-pult-tasten)
oder ein Tastenkürzel der App. Eine Taste mit zwei Besitzern löst bei keinem
aus, darum zählt die Zeile unten, welche Tasten noch doppelt vergeben sind.
Eine Pad-Taste geht vor einer Slot-Taste. **Standardbelegung
wiederherstellen** legt die Slots wieder auf Strg + 1 … 9 und lässt die
Pad-Tasten, wie sie sind.

Der andere Reiter des Fensters enthält die [Pult-Tasten](#-pult-tasten), und
ein **OK** speichert beide Reiter. Eine Taste, die du auf einem Reiter
anlernst, wird auf dem anderen sofort markiert, noch bevor etwas gespeichert
ist.

## 📝 Notizen

![Das Notizblatt unter der Cartwall](../img/notes.png)

Ein Blatt für deine eigenen Notizen, in einem Dock unter der Cartwall: die
Paare, die du ansagen willst, ein Wunsch für später, worum der Veranstalter
gebeten hat. **📝** in der Werkzeugleiste, links von ❔, oder
**Strg + Umschalt + N** blendet es ein und aus.

- **Strg + Umschalt + N** öffnet das Blatt und setzt die Tastatur hinein. Ist
  das Blatt schon offen, landet die Tastatur dort; im Blatt selbst schließt
  die Taste es wieder.
- Jede Taste, die du ins Blatt tippst, bleibt dort: Die **Leertaste** setzt
  ein Leerzeichen und startet oder pausiert keine Musik, **Entf**, **Strg + Z**
  und **Strg + Y** wirken auf den Text, nicht auf die Decks. **Esc** gibt die
  Tastatur an die Liste zurück, das Blatt bleibt offen.
- **B** und **I** über dem Blatt oder **Strg + B** und **Strg + I** setzen
  Text fett oder kursiv. Eingefügter Text kommt ohne Formatierung, außer er
  enthält eine Markdown-Tabelle.
- Eine Markdown-Tabelle erscheint als Tabelle: eine Zeile `| Tanz | Paare |`,
  dann `|---|---|`, dann eine Zeile pro Reihe, eingefügt oder aus der Datei.
  Ihre Zellen können fett und kursiv sein, und das Blatt speichert sie als
  dieselbe Tabelle zurück.
- **📥** neben **B** und **I** fügt eine Markdown- oder Textdatei (`.md`,
  `.txt`) an der Schreibmarke ein; eine Datei, die du auf das Blatt ziehst,
  ebenso. Nichts auf dem Blatt wird ersetzt, und **Strg + Z** nimmt den
  Import zurück. **📤** oder **Strg + S** im Blatt exportiert das Blatt als
  `.md`-Datei.
- **🗑** neben 📤 leert das ganze Blatt, ohne dass etwas markiert sein muss.
  Es fragt vorher nicht: **Strg + Z** holt die Notizen zurück.
- Das Dock lässt sich an einen anderen Rand des Fensters ziehen oder als
  eigenes Fenster herauslösen; **📌** rechts in seiner Knopfzeile holt es dann an
  den Rand zurück, an dem es zuletzt angedockt war. Sein ✕ schließt es; die
  App merkt sich, ob es eingeblendet war.
- Das Blatt speichert sich kurz nachdem du aufhörst zu tippen und beim
  Beenden. Es hat eine eigene Datei, `notepad.json`, in Markdown: **Strg + Z**
  auf einem Deck nimmt nie eine Zeile weg, und jeder Texteditor kann die Datei
  lesen. Ein [Hallenpaket](06-settings.md#hallenpaket) nimmt es mit.

## 📱 Die Handy-Fernbedienung

Die Handy-Fernbedienung steuert das Pult aus dem Browser eines Handys, im
selben Netz wie der PC. Eine App musst du nicht installieren. Vom Handy aus
kannst du:

- sehen, was läuft und was als Nächstes kommt;
- einen Titel unter *Weiter* antippen, um ihn sofort zu spielen. Das Handy
  fragt vorher nach. Bei Ja wird der laufende Titel ausgeblendet, während der
  angetippte kommt, über die Überblendlänge, oder über die Ausblendzeit, wenn
  das Überblenden aus ist. Läuft nichts, oder in einer Pause zwischen den
  Tänzen, startet er einfach;
- abspielen und pausieren, zum vorigen oder nächsten Titel gehen;
- ausblenden, oder ausblenden und halten;
- die Lautstärke der Musik mit dem Regler unter den Ausblend-Knöpfen
  einstellen. Er folgt einer Änderung am Pult;
- **🔈 Nächsten Tanz ansagen** ein- oder ausschalten. Es ist derselbe
  Schalter wie im Wiedergabe-Bereich, Stimme und Zeitpunkt folgen also;
- zwischen **⏭ Auto** und **✋ Manuell** wechseln und **🔀 Überblenden**
  ein- oder ausschalten. Es sind die Schalter des Wiedergabe-Bereichs; sie
  und 🔈 gelten immer für die Liste, die gerade spielt, auch wenn am Pult
  eine andere ausgewählt ist. Unter
  ✋ Manuell oder mit einer Pause zwischen den Titeln zeigt das Handy keinen
  Überblenden-Knopf, so wie der Bereich dann keine Überblenden-Zeile zeigt;
- den Fortschrittsbalken ziehen, um zu spulen. Die Stelle unter deinem
  Finger ist die Stelle, die die Fläche hört;
- die Pads der sichtbaren Cartwall-Seite feuern oder alle stoppen.

![Die Handy-Fernbedienung im Browser eines Handys](../img/phone-remote.png)

**Zum Starten** klickst du **📱 Server starten** unter ⚙ Einstellungen ▸
⚙ Allgemein. Das Fenster der Fernbedienung öffnet sich:

- **● Läuft / ○ Gestoppt** mit **▶ Starten / ■ Stoppen**;
- **Das Handy erreicht das Pult:** **Nur WLAN**, oder **WLAN und mobile Daten
  (Cloudflare-Tunnel)** für den Fall, dass das Handy Internet hat, aber nicht
  im Netz des PCs ist. Der Tunnel funktioniert wie der der Gästeseite (siehe
  unten): kein Konto, das kostenlose Programm `cloudflared`, das der erste
  Start zum Herunterladen anbietet, und bei jedem Start eine neue Adresse
  `https://….trycloudflare.com`, die das Fenster als erste nennt. Bis
  Cloudflare antwortet, zeigt das Fenster „warte auf Cloudflare…“ und keinen
  QR-Code. Durch den Tunnel wächst die PIN auf 8 Stellen, weil die Adresse
  dem ganzen Internet offensteht; der QR-Code tippt sie für dich. Eine andere
  Wahl startet einen laufenden Server neu;
- ein **QR-Code**: scann ihn mit der Kamera des Handys, und das Handy ist
  drin, ohne die PIN zu tippen;
- die Adresse, mit einer Auswahl, wenn der PC in mehr als einem Netz hängt,
  und ein Link, der die Fernbedienung zum schnellen Test im Browser dieses
  PCs öffnet;
- die **PIN** und **Neue PIN**, die ein laufender Server sofort übernimmt;
- ein **Protokoll** dessen, was beim Server ankam: Handys, die die Seite
  geöffnet haben, Anmeldungen, falsche PINs und jeder Befehl.

Solange der Server läuft, trägt die Statusleiste ein grünes Abzeichen
**📱 Fernbedienung**; ein Klick darauf holt das Fenster zurück. In ⚙ Einstellungen heißt
der Knopf dann **📱 Server stoppen**.

- Nur Handys im lokalen Netz kommen hinein, und nur mit der PIN. Falsche PINs
  sperren ein Handy eine Weile aus. Nach 30 falschen PINs aus dem ganzen Netz
  binnen zehn Minuten kommt kein neues Handy mehr hinein, auch nicht mit der
  richtigen PIN, bis du im Fernbedienungs-Fenster **Neue PIN** drückst; eine
  4-stellige PIN hielte einen Fremden, der den ganzen Abend rät, nicht aus.
  Handys, die schon drin sind, laufen bis dahin weiter. Das Fernbedienungs-Fenster selbst sagt, dass die
  PIN unverschlüsselt durchs WLAN geht.
- Die PIN geht unverschlüsselt übers Netz (einfaches HTTP). Im eigenen Netz ist
  das in Ordnung. In einem offenen WLAN der Halle könnte sie jeder darin
  mitlesen; nimm dort wenn möglich einen Handy-Hotspot oder einen eigenen Router
  für das Pult.
- Beim ersten Mal fragt Windows vielleicht, ob die App das Netz nutzen darf.
  Erlaube es für private Netze. Taucht nichts im Protokoll auf, während das
  Handy es versucht, steht eine Firewall im Weg; das Fenster nennt das
  Programm, das du freigeben musst.
- Der Server läuft nur so lange wie die App. Jeder Start beginnt ohne ihn.

## 📨 Gästewünsche

Gäste wünschen sich Titel vom eigenen Handy aus. Sie durchsuchen die
Bibliothek und wünschen sich einen Titel, oder schreiben ein paar Worte, wenn
er nicht dabei ist. Nichts, was ein Gast schickt, läuft von selbst: es landet
in einem Posteingang, und du entscheidest.

**Zum Starten** klickst du **📨 Gästewünsche…** unter ⚙ Einstellungen ▸
⚙ Allgemein, neben der Handy-Fernbedienung. Das Fenster enthält:

- **▶ Starten / ■ Stoppen** und **Gäste erreichen die Seite:** mit zwei Wegen
  (siehe unten);
- einen **QR-Code** für die Kameras der Gäste, die Adresse und den
  **Event-Code**. **Neuer Code** sperrt jeden älteren Link und jedes Foto des
  QR-Codes aus, und jeder Gast darf wieder wünschen. **↺ Zähler
  zurücksetzen** tut nur das Zweite: der Code und jedes Foto des QR-Codes
  funktionieren weiter;
- **🖥 QR-Code auf dem Präsentationsbildschirm zeigen** (von Haus aus an):
  solange Gäste wünschen können, trägt der Präsentationsbildschirm denselben
  Code unten rechts, unter „Musikwunsch?“, und die Gäste scannen
  ihn von der Fläche aus;
- den **Posteingang**: eine Zeile je Titel oder Wunsch, mit der Zahl, wie oft
  er kam, und hinter 👤 den Namen, die Gäste angegeben haben (das Namensfeld
  auf der Gästeseite ist freiwillig, das Handy merkt es sich). **⭐ Auf die Wunschliste** (oder ein Doppelklick) setzt einen Titel
  auf die erste ⭐ Wunschliste; **✕ Verwerfen** nimmt eine Zeile heraus.
  Der Posteingang fasst bis zu 200 verschiedene Wünsche. Darüber hinaus
  wird ein neuer abgewiesen, die schon darin zählen weiter hoch;
- **🎉 Gewünschte Titel von selbst in die Partyliste setzen** (von Haus
  aus ausgeschaltet, siehe unten);
- ein **Protokoll** dessen, was beim Server ankam.

Solange Gäste wünschen können oder Wünsche warten, trägt die Statusleiste ein
blaues Abzeichen **📨** mit der Zahl der wartenden Wünsche. Ein Klick darauf
öffnet das Fenster. Kommt ein neuer Wunsch, während das Fenster zu ist, nennt
ihn eine kurze Meldung, und das Abzeichen blinkt orange, bis du das Fenster
öffnest.

**🎉 Gewünschte Titel in die Partyliste.** Ist dieses Kästchen angehakt,
kommt ein Titel, den ein Gast aus der Bibliothek wählt, ohne dich in die
🤸 Partyliste: Er ersetzt einen geplanten Titel seines Tanzes in der
nächsten Runde, die diesen Tanz hat (ein Socialtanz: in der nächsten
Socialrunde). Der geplante Titel geht nicht verloren: Er rückt ans Ende der
Liste (in einer aus einer Datei geladenen Partyliste mit eigenen Runden unter eine
eigene Trennzeile „Für
Gästewünsche zurückgestellt“). Ein Titel, den sich ein Gast gewünscht hat, trägt in jeder Liste den
kleinen Brief mit Herz vom Präsentationsbildschirm vor seinem Titel, und seine
Zeile ist lavendelfarben hinterlegt. Ein
Wunsch pro Runde, die Gäste abwechselnd. Der Titel, der
gerade läuft, und der danach werden nie ersetzt, und jeder Tausch ist ein
Schritt für ↶ Rückgängig. Eine aus einer Datei geladene Partyliste mit
eigenen Runden (*Vorrunde*, *1. Zwischenrunde*, …) funktioniert genauso: Der
Wunsch kommt in die nächste dieser Runden, die seinen Tanz hat. Steht ein
gewünschter Titel schon in der Liste, aber mehr als drei Runden nach der
laufenden, tauscht er den Platz mit dem Titel seines Tanzes in der nächsten
Runde, die ihn hat; ans Ende rückt dann nichts.

- Jeder Gast darf sich pro Handy fünf Titel am Abend wünschen; ein
  weiterer Wunsch bekommt die Antwort, dass das für heute alles war.
  Wünsche in Worten zählen nicht mit. Mit oder ohne Häkchen kann sich ein
  Handy jeden Titel nur einmal wünschen (bis Neuer Code oder ↺ Zähler
  zurücksetzen); beim zweiten Mal sagt die Seite, dass er schon gewünscht
  ist. Andere Gäste dürfen ihn sich trotzdem wünschen.
- In den Posteingang kommen weiterhin Wünsche in Worten, Titel, für die die
  Liste keinen Platz hat, Titel, die heute schon liefen, und Titel, die noch
  warten, wenn du das Kästchen ausschaltest.
- Ein Titel, den du aus der Partyliste nimmst, bleibt draußen.
- Auf dem Handy des Gastes zeigt **Eigene Wünsche**, wo jeder Titel steht:
  kommt in etwa so vielen Titeln und Minuten, schon eingeplant, wartet auf
  einen freien Platz, beim DJ, läuft gerade oder lief schon.

**Auf dem Handy des Gastes** ist ein gewünschter Titel in der Titelliste mit
*Gewünscht* markiert und unter **Als Nächstes** grün hervorgehoben, sobald
er abgeschickt ist.
**✕** neben einem Wunsch, der noch wartet, nimmt ihn zurück. Ein Titel auf
der Liste des DJs sagt, wann er etwa kommt: in etwa so vielen Titeln, mit
ungefähr so vielen Minuten, wenn die Spiellängen bekannt sind, oder *kommt
als Nächstes*.

**Wie Gäste die Seite erreichen:**

| Weg | Was er braucht | Die Adresse |
|---|---|---|
| **Nur WLAN** | Gäste im selben WLAN wie der PC oder in seinem Hotspot. | Die dieses PCs im lokalen Netz. |
| **WLAN und mobile Daten (Cloudflare-Tunnel)** | Das kostenlose Programm `cloudflared`. Ein schon installiertes (Installer, winget, Homebrew) wird von selbst gefunden. Sonst bietet der erste Start an, es herunterzuladen (etwa 55 MB), oder du legst es neben das Programm. Kein Konto. | Bei jedem Start eine neue `https://….trycloudflare.com`. |

- Jeder Gast darf in zehn Minuten 20 Wünsche schicken, alle Gäste zusammen
  240. Einen Wunsch zurücknehmen geht immer, auch über dieses Limit hinaus. Ein Gast ist ein Handy: Die Seite legt darauf eine Zufallszahl ab, so
  zählen Gäste im Mobilfunknetz, die sich oft eine Adresse ihres Anbieters
  teilen, getrennt. Eine Adresse bekommt höchstens so viel wie drei Handys,
  mit dem Tunnel deutlich mehr, denn dort kommt das ganze WLAN eines Saals
  von einer Adresse.
  Falsche oder alte Event-Codes zählen für sich, je Adresse.
- Stoppen schließt die Seite für die Gäste. Wie die Handy-Fernbedienung
  laufen Gästewünsche nur so lange wie die App.
- Solange der Tunnel sich verbindet, auch nach einem Wechsel des
  Wegs bei offenen Wünschen, zeigt das Fenster *Verbinde…* statt eines
  QR-Codes. Der Code erscheint, sobald Gäste die Seite erreichen; so
  kopiert niemand eine Adresse, die (noch) nicht geht.

## ⌨ Pult-Tasten

Jede Aktion der Handy-Fernbedienung und des Controllers, außer den Fadern und
den Pads, hat auch eine Taste. Die Tasten gehen von überall im Fenster, so
kann alles, was tippt, das Pult steuern: ein Stream Deck im Hotkey-Modus oder
ein Makro-Keypad braucht dafür keinen Treiber.

| Aktion | Taste zu Beginn |
|---|---|
| ⏯ Abspielen / Pause | **Strg + Umschalt + P** |
| ⏭ Nächster Titel / ⏮ Vorheriger Titel | **Strg + Umschalt + → / ←** |
| ⇤ Zurück an den Anfang (0:00) | **Strg + Umschalt + B** |
| ⏪ / ⏩ 10 s zurück / vor | **Strg + Umschalt + J / L** |
| 🔁 Diesen Titel wiederholen an / aus | **Strg + Umschalt + O** |
| 🔉↓ Jetzt ausblenden | **Strg + Umschalt + F** |
| 🛑 Ausblenden und halten | **Strg + Umschalt + H** |
| ☕ Ausblenden, dann die Pausenmusik | **Strg + Umschalt + U** |
| 🔀 Jetzt in den nächsten Titel überblenden | **Strg + Umschalt + W** |
| ⏱➕ Pause verlängern | **Strg + Umschalt + V** |
| ⏭/✋ Automatisch weiter / manuell | **Strg + Umschalt + K** |
| ⏱ Spieldauer kürzer / länger, 15 s pro Schritt | **Alt + Bild ↓ / Bild ↑** |
| 🔉 Absenken, stumm, wieder voll | **Strg + Umschalt + D** |
| 🔈 Nächsten Tanz ansagen an / aus | **Strg + Umschalt + A** |
| 🔼 / 🔽 Musik lauter / leiser, 5 % pro Schritt | **Strg + Umschalt + ↑ / ↓** |
| 🔼 / 🔽 Cartwall lauter / leiser, 5 % pro Schritt | **Strg + Alt + ↑ / ↓** |
| ◀ / ▶ Vorherige / nächste Cartwall-Seite | **Strg + Alt + ← / →** |
| 📄 Cartwall-Seite 1 … 4 | **Strg + Alt + 1 … 4** |
| ⏫ / ⏬ Tempo schneller / langsamer, 0,1 % pro Schritt | **Strg + Umschalt + Bild ↑ / Bild ↓** |
| 🎯 Tempo zurück auf ±0 % | **Strg + Umschalt + Pos1** |
| 📌 Tempo festnageln an / aus | **Strg + Umschalt + I** |
| TSO Tempo der Gruppe angleichen an / aus | **Strg + Umschalt + T** |
| ⏹ Alle Pads stoppen | **Strg + Umschalt + X** |
| ⏹ Alle Musik sofort stoppen, ohne Ausblenden | **Umschalt + Esc** |
| 🎯 Wiedergabeliste 1–8 fokussieren | **Alt + 1** … **Alt + 8** |
| 🎯 Wunschliste 1–4 fokussieren | **Alt + Q**, **W**, **E**, **R** |
| 📚 Bibliothek fokussieren | **Alt + L** |
| ⬆ / ⬇ Nach oben / unten blättern | **Alt + ↑ / ↓** |
| ▶ Gewählten Titel abspielen | **Alt + P** |
| ➕ Gewählten Titel in die Wiedergabeliste | **Alt + A** |
| ⭐ Gewählten Titel in die Wunschliste | **Alt + D** |

Ändern kannst du sie über **⌨ Tasten…** in ⚙ Einstellungen ▸
⚙ Allgemein ▸ 🎛 DJ-Controller oder in der Übersicht unter **F1**, die die
Tasten so listet, wie sie belegt sind. Beide öffnen das Fenster **⌨ Tasten**
auf seinem Reiter **⌨ Pult-Tasten**. Sein Reiter **🎛 Cartwall** enthält die
[Tasten der Cartwall](#-die-tasten-der-cartwall), so stellst du alle Tasten an
einer Stelle ein.

![Die Pult-Tasten, eine davon auch auf einem Cartwall-Pad](../img/desk-keys.png)

- **Anlernen**, dann die Taste drücken. Noch einmal Anlernen bricht ab und
  behält die alte Taste. **✕** lässt die Aktion ohne Taste.
- **＋** neben der Taste einer Aktion fügt ein Feld für eine weitere Taste
  hinzu. Jede Taste der Aktion macht dasselbe, und der F1-Spickzettel listet
  sie in einer Zeile. **−** neben einem hinzugefügten Feld nimmt es samt
  seiner Taste wieder weg.
- Ein Stream Deck oder ein Makro-Keypad kann **F13 bis F24** senden. Keine
  Tastatur hat diese Tasten, also kommen sie nie mit etwas anderem ins Gehege.
- Eine Taste, die schon vergeben ist, sagt das in ihrer Zeile.
  **⚠ Die App nutzt diese Taste: …** nennt, was die App oder ein Cartwall-Pad
  damit macht. Änder eine der beiden: eine Taste mit zwei Besitzern löst bei
  keinem aus.
- **↺ Standard wiederherstellen** legt jede Taste zurück auf die Tabelle oben.

## 🎛 Ein DJ-Controller

Ein USB-MIDI- oder HID-Controller kann das Pult mit echten Tasten und einem
Fader steuern. Eingerichtet wird er unter ⚙ Einstellungen ▸ ⚙ Allgemein ▸
🎛 DJ-Controller ▸ **🎛 Einrichten…**.

Was er auslösen kann:

- ⏯ Abspielen / Pause, ⏭ Nächster Titel, ⏮ Vorheriger Titel;
- ⇤ Zurück an den Anfang (0:00), ⏪ 10 s zurück, ⏩ 10 s vor und
  🔁 Diesen Titel wiederholen an / aus, wie auf der Player-Karte;
- 🔉↓ Jetzt ausblenden, 🛑 Ausblenden und halten, 🔀 Jetzt in den nächsten Titel überblenden;
- ☕ Ausblenden, dann die Pausenmusik und ⏱➕ Pause verlängern. Sie
  wirken nur, solange ihr Knopf auf der Player-Karte zu sehen ist;
- ⏭/✋ Automatisch weiter / manuell und ⏱ Spieldauer kürzer / länger,
  der Schalter und das − / + des Wiedergabe-Bereichs;
- 🔉 Absenken, stumm, wieder voll, 🔈 Nächsten Tanz ansagen an / aus;
- 🔊 Musiklautstärke, über einen Fader oder einen Regler, und 🔼 / 🔽 Musik
  lauter / leiser in 5-%-Schritten, für Tasten;
- 🎛 Cartwall-Lautstärke, über einen Fader oder einen Regler, und 🔼 / 🔽
  Cartwall lauter / leiser, dasselbe für die Pads; ◀ / ▶ Vorherige /
  nächste Cartwall-Seite;
- 🎚 Tempo / Pitch, über einen Fader oder einen Drehregler: seine Mitte ist
  ±0 %, seine Enden −16 % und +16 %. Für Tasten ⏫ / ⏬ Tempo schneller /
  langsamer in 0,1-%-Schritten und 🎯 Tempo zurück auf ±0 %. Das Tempo
  ändert sich, sobald der Regler stillsteht, nicht bei jedem Schritt: so
  stockt die Musik nicht, während du drehst;
- 🎚 Musik-EQ: Bass, untere Mitten, Präsenz und Höhen, je über einen
  Drehregler: seine Mitte ist 0 dB, seine Enden −12 und +12 dB, sofort zu
  hören. Nur solange der [🎚 Equalizer](06-settings.md#equalizer) der Musik
  an ist; sonst sagt eine Meldung, dass du ihn erst einschalten musst. Die
  🎚 Karte und geöffnete ⚙ Einstellungen folgen dem Regler;
- 📌 Tempo festnageln an / aus und TSO Tempo der Gruppe angleichen
  an / aus, die beiden Schalter unter dem Tempo-Fader. TSO tut nichts
  auf einer Party-Liste, wo 🛋 an seiner Stelle steht, und 📌 nichts,
  solange TSO an ist;
- 🎯 Wiedergabeliste 1–8 fokussieren und 🎯 Wunschliste 1–4 fokussieren: eine
  Taste pro Liste holt sie auf den Schirm und macht sie zur aktiven Liste.
  Die Ansicht wird breiter, wenn diese Wiedergabeliste verborgen ist, und es gehen
  mehr Wunschlisten auf, wenn weniger zu sehen sind. Der Player-Build zeigt
  vier Wiedergabelisten, dort tun 5–8 nichts. Sie haben auch
  [Pult-Tasten](#-pult-tasten);
- 📚 Bibliothek fokussieren holt den Bibliotheksbereich auf den Schirm und
  macht ihn zur aktiven Liste;
- 🔄 Durch die Liste blättern, über einen Endlosregler, und ⬆ / ⬇ Nach oben
  / unten blättern, für Tasten, bewegen die Auswahl in der Liste mit dem
  Fokus, wie die Pfeiltasten. Durch die Liste blättern nimmt einen
  MIDI-Regler, der Schritte sendet (1, 2, … in die eine Richtung und 127,
  126, … in die andere, oder 65, 66, … und 63, 62, …); ein Regler mit
  Anfang und Ende kann nicht blättern;
- ▶ Gewählten Titel abspielen spielt ihn ab, wie **Eingabe** in dieser
  Liste;
- ➕ Gewählten Titel in die Wiedergabeliste und ⭐ Gewählten Titel in die
  Wunschliste hängen ihn ans Ende der aktiven Wiedergabeliste oder der zuletzt
  fokussierten Wunschliste (Wunschliste 1, wenn noch keine fokussiert war),
  als wäre er dorthin gezogen. Die Liste, aus der er kommt, behält ihn. Eine
  geplante Auslosung nimmt einen Titel nur auf einen Platz, darum sagt ➕
  dort das und fügt nichts hinzu. Auch diese haben
  [Pult-Tasten](#-pult-tasten);
- ⏹ Alle Pads stoppen, ⏹ Alle Musik sofort stoppen, und sechzehn Cartwall-Pads: Pad *n* ist das *n*-te
  Pad der sichtbaren Seite, wie bei **Strg + *n***.

Im Fenster:

![Das Controller-Fenster mit dem Profil für den nanoKONTROL2](../img/controller.png)

1. Wähl den Controller unter **Gerät**. **↻** sucht nach neuen. Hak **Alle
   HID-Geräte zeigen, nicht nur DJ-Controller** an, wenn deiner fehlt.
2. **Vorlagen ▾** hält ein fertiges Profil für den Korg nanoKONTROL2. Dort
   steuert die Transportreihe den Player, Fader 1 ist die Musiklautstärke,
   Fader 2 die Cartwall-Lautstärke, der Drehregler über Fader 1 das Tempo, und **S1** setzt das Tempo zurück auf
   ±0 % (die Drehregler lassen sich nicht drücken). **TRACK ▶** fokussiert
   die Bibliothek, **MARKER ◀ / ▶** blättern in der Liste mit dem Fokus
   nach oben und unten, und **S2**, **S3**, **S4** spielen den gewählten
   Titel ab oder schicken ihn in die Wiedergabeliste oder die Wunschliste. Seine
   Drehregler haben Anschläge, darum blättert keiner davon. Die
   Cartwall-Pads liegen auf den Tasten S, M und R der Kanäle 5–8 und auf
   M1–M4.
3. Für jeden anderen Controller klickst du **Anlernen** neben einer Aktion
   und drückst die Taste oder bewegst den Fader, auf die sie hören soll.
   Solange es wartet, heißt der Knopf **Abbrechen**: noch ein Klick darauf,
   oder **✕**, beendet das Anlernen und behält die bisherige Zuordnung.
   **✕** in jeder anderen Zeile löst die Zuordnung dieser Aktion. Die Zeile
   unter der Tabelle zeigt das zuletzt berührte Bedienelement.
4. **💾 Profil speichern…** und **📂 Profil laden…** halten eine Belegung als
   Datei fest, zum Beispiel für den PC in der Halle.

- Ein Bedienelement macht nur eine Sache. Nimmt Anlernen ein Bedienelement,
  das eine andere Aktion hatte, steht in deren Zeile **⚠ verschoben auf …**
  mit der Aktion, die es jetzt hat. Lern diese Zeile neu an oder lass sie
  leer.
- Anlernen unterscheidet eine Taste von einem Drehregler oder Fader daran,
  wie sie sich bewegen. Eine Tasten-Aktion nimmt nur einen Druck an, ein
  Drehregler, der dabei gedreht wird, zählt nicht. Lautstärken und Tempo
  nehmen nur einen Drehregler oder Fader, nie eine Taste.
- **Shift + Taste**: Ein Controller, dessen Shift-Taste eine eigene Taste
  ist, etwa der Xone:K3, kann einer Taste eine zweite Aktion geben. Klick
  auf **Anlernen**, halte Shift und drück die Taste: In der Zeile steht dann
  zum Beispiel **Note 15 · ch 15 + Note 55 · ch 15**, und Shift behält, was
  es vorher tat. Solange Shift gehalten wird, tut eine Taste ohne
  Shift-Aktion nichts. Darum ist so ein Paar der sichere Platz für **⏹ Alle
  Musik sofort stoppen**: Wer die Taste allein versehentlich berührt,
  stoppt nicht den Saal.
- 🔼 / 🔽 Musik lauter / leiser ohne eigene Taste zeigen in Grau
  **über den Fader — CC 0 · ch 1**: der 🔊 Fader stellt die Lautstärke schon.
  Die Vorlage für den nanoKONTROL2 lässt sie so, und ebenso 🔼 / 🔽 der
  Cartwall unter ihrem Fader.

Solange der Controller verbunden ist, trägt die Statusleiste ein grünes
Abzeichen mit seinem Namen, etwa **🎛 nanoKONTROL2**. Ein Klick darauf öffnet
das Controller-Fenster.

![Das Controller-Abzeichen in der Statusleiste](../img/controller-badge.png)

Der Controller wirkt, sobald du ihn einrichtest, und wird gemerkt. Wird er
abgezogen, verschwindet das Abzeichen nach wenigen Sekunden, und die App
sucht alle paar Sekunden wieder nach ihm; wieder eingesteckt, wird er von
selbst wieder benutzt. MIDI geht unter Windows, macOS und Linux.

## 🆘 Nach einem Absturz oder Neustart

Wurde die App nicht sauber beendet, sagt es der nächste Start. Das
Absturzprotokoll dieser Sitzung steht unter **Details anzeigen…**, mit den
letzten Zeilen ihres Protokolls, sodass ein Kopieren für eine Fehlermeldung
reicht. Enthält es nur einen Fehler, den die App nicht abgefangen hat, und
keinen Absturz, heißt die Meldung **Letzte Sitzung hat einen Fehler
protokolliert**: Die App lief danach womöglich weiter.

Auch der Abend geht nicht verloren. Lief beim Absturz ein Titel, fragt der
Start **Nach einem Absturz weitermachen?** **Ja** legt diesen Titel wieder in
seiner Zeile bereit, von vorn, im Abspielmodus, und graut die Titel aus, die
der Abend schon gespielt hatte; **Nein** lässt beides. Nach einem Neustart
zwischen zwei Titeln fragt der Start für sich **▶ Den Abend fortsetzen?**:
**▶ Fortsetzen** wechselt in den Abspielmodus und graut die Titel des Abends
wieder aus, **Neu beginnen** lässt die Decks, wie sie sind, und löscht den
gespeicherten Abend. Beide Fragen nennen die Uhrzeit für **⏹ Stopp**, die du
eingestellt hattest, solange sie noch kommt; **Ja** oder **▶ Fortsetzen**
stellt sie wieder ein. Nichts startet von selbst, denn im Saal kann
gerade eine Rede laufen: **⏯** spielt den bereitgelegten Titel. Ein Abend
gilt bis vier Stunden nach seinem letzten Titel als derselbe, wie bei den
[📜 gespielten Titeln](#-gespielte-titel).

## 🪟 Der Mini-Player in der Taskleiste

Unter Windows: Fahr mit der Maus über den Knopf der App in der Taskleiste.
Unter dem Vorschaubild des Fensters sitzen **⏮ ⏯ ⏭**, so springst oder
pausierst du, ohne das Fenster nach vorn zu holen. Sie tun, was die Knöpfe
der Player-Karte tun. **⏯** zeigt, was ein Klick bewirkt, ▶ oder ⏸, und die
Beschriftung des Vorschaubilds ist der laufende Titel.

## 📜 Gespielte Titel

Im Spielmodus schreibt die App jeden Titel auf, sobald er 10 Sekunden
gelaufen ist, also in dem Moment, in dem seine Zeile grau wird: mit
Startzeit, Interpret, Tanz und Liste. Vorhören beim Planen wird nie
protokolliert. **❔ ▸ 📜 Gespielte Titel…** listet die Abende, der neueste
oben; eine Pause von mehr als vier Stunden beginnt einen neuen, damit eine
Party über Mitternacht ein Abend bleibt.

- Klick auf einen Abend, um seine Titel zu sehen und wie lange jeder lief.
- Ein 🎛 Cartwall-Pad, das 10 s oder länger zu hören war, wird auch
  protokolliert, unter der Liste *Cartwall*, mit den Sekunden, die es zu
  hören war.
- Das Listenfeld (anfangs **Alle Listen**) zeigt nur eine Liste des Abends.
- **💾 Als CSV speichern…** speichert den Abend als Tabelle für Excel, zum
  Beispiel für eine GEMA-Meldung: Datum, Start, Interpret, Titel, Komponist, Tanz, Liste
  und Dauer. Ist eine Liste gewählt, wird nur sie gespeichert, und der
  Dateiname trägt sie.
- **🗑 Abend löschen** entfernt ihn nach einer Rückfrage aus dem Protokoll.
- Eine Spalte, die du auf eine neue Breite ziehst, behält sie (gespeichert in
  `play_log_dialog.json`); die übrigen Spalten passen sich dem gezeigten Abend
  an, und eine lange Zelle bestimmt nicht mehr die Breite ihrer ganzen Spalte.

Weiter: [Tags](05-tags.md)
