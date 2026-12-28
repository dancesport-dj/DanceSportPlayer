# 4 · Playing the evening

[Manual index](README.md) · previous: [Playlists](03-playlists.md)

The side panel holds the player card and, under it, the Playing panel. You
play straight from the decks, the Party panel and the wishlists.

![The main window while playing](img/main-playing.png)

If the [🎧 Rehearsal audio profile](06-settings.md#-audio-profiles) is active
when playing starts, a red message names it: the hall hears nothing until
you switch back to Main, from the status bar or in ⚙ Settings.

## 🚦 Ready? before the evening

**🚦 Check ▸ 🚦 Ready?** in the toolbar checks every deck that holds titles,
and the Party list, in one go. It shows one traffic light per check and an
overall verdict: 🟢 *Ready*, 🟡 *Playable, with loose ends* or 🔴 *Not
ready*: some titles will not play, or a sound output is not connected.

| Line | Checks |
|---|---|
| 📁 Music files | Every file is there. A drive that is not plugged in is named as such. Titles that are not on the Reference path turn the line yellow. |
| 📊 Loudness | Every title is measured, so 🔊 Equalize volume can stay on. |
| 🔇 Silence probe | Every title is probed, so its silent edges are skipped. |
| 🐂 Paso Doble highlights | Every Paso Doble knows its highlights. |
| 🔁 Duplicates | No title is in two lists. |
| 🎶 Playlists | There is something to play at all. |
| 🔈 Sound outputs | Every output chosen in ⚙ Settings → 🔊 Sound is plugged in. A missing card for the music, the cartwall or the announcements is red: that source plays on the system default instead. A missing 🎧 Pre-listen card is yellow, and so is a pre-listen that would land on the music's own output, because every preview would be refused. Pre-listen left on *Same as the music* is yellow too, because the hall hears every preview. With one output only there is no other to choose, so nothing is flagged. The [🎧 Rehearsal audio profile](06-settings.md#-audio-profiles) left on is red too: everything is on the headphones and the hall hears nothing. On Rehearsal the pre-listen may share the music's output, so that is not flagged there. |
| 🎛 Controller | The chosen hardware controller is connected. Not every evening needs one, so this line is yellow at worst, and it is left out while no controller is set up. |
| ☀ Screen and sleep | ☀ Keep the screen awake is on, so the screen, the beamer and the computer stay awake while music plays or the presenter screen is up. |
| 🔋 Power | The computer runs on mains power. On battery the line is yellow and says how full it is. Windows only: elsewhere the line is left out. |

A line that is not green has a button that fixes it: **📊 Measure
loudness…**, **🐂 Find highlights…**, **🔁 Resolve duplicates…**,
**⚙ Choose outputs…**, **🎛 Open the controller…** or **☀ Keep it awake**.
**🧭 Fix paths…** stands on the 📁 Music files line every time, green or
not. The window stays open while a fix runs; **↻ Check again** grades anew.
The full app adds a 🎵 Music check line for tempo, length and round
structure.

## Starting a title

- **▶** in a row plays exactly that title. **■** stops it.
- **Space** pauses and resumes the player, wherever the focus is, except in a
  text field, and in another list with a title selected, where it starts
  that title. Two presses as quick as a double-click count as one, so a
  hasty double tap does not pause and start again.
- **Enter** starts the title selected in the list in focus, also in the
  list that is playing.
- **Double-click** a row either starts it at once, or only *cues* it: it is
  loaded and shown, silent, and ⏯ starts it. The switch for this is
  **▶️ Double-click starts the title** in
  [⚙ Settings ▸ ▶ Player](06-settings.md#player).
  While a title is playing, the double-click asks first (**Stop the playing
  title?**), and **No** keeps the music on. Whether it asks is set per play
  set, with **❓ Ask before a double-click stops the title** in
  [⚙ Settings ▸ 🎛 Playsets](06-settings.md#play-sets); on in all three
  (🏆, 🎉, 🏃).
  Where the double-click would start a title with a ↩ time marker, the
  question is **Reset the time marker?** instead, and it always comes: **From
  the beginning**, **At the marker** (the default: Enter takes it), or
  **Cancel** (Esc), which keeps the music on.
- **▶** in the row, **Space** and **Enter** ask the same about a title with a
  ↩ time marker: *Start it from where?* **From the beginning** drops the
  marker, **At the marker** is the default, and **Cancel** starts nothing.
  The tap that starts the next round and the skip arrows ask too; Cancel
  there leaves the running title alone. The title already on the player
  does not ask, nor does the card's ⏯ when it resumes a paused title; ⏯ on
  a *cued* title with a ↩ time marker asks the same question. A title the list starts by itself, after the pause
  or in place of one that won't play, has nobody to ask: it starts from the
  beginning and its marker goes. Nor does the second copy of a title that
  stands twice in the list, started straight from the first: it plays from
  the beginning.
- A **cued** title whose playhead you moved (a click in the 〰 waveform, the
  seek bar, the skip buttons) asks when ⏯ starts it: *Start it from
  where?* **From the beginning** (its ↩ time marker goes too), **At m:ss**,
  the spot you moved it to (the default: Enter takes it), or **Cancel**
  (Esc), which leaves it cued. Picked up there, it comes in the way a
  time-marker start does.
- **Ctrl + Shift + ← / →** jumps to the previous or next title, and
  **Ctrl + ← / →** seeks 30 s.

Every deck has its own **✋ Manual / ⏭ Auto** switch in its bottom bar:

- **⏭ Auto**: a finished title is followed by the next row, so a whole round
  runs hands-free.
- **✋ Manual**: you start every title yourself. The spoken announcement is off
  as well. When a title ends, by a fade-out, the play length or its natural
  end, the next row is put on the player card at 0:00, silent, with its row
  marked. **⏯** starts it, and **⏭** walks on from there.

Each list remembers its own answer. The party list can run by itself while the
competition deck next to it is started by hand.

The Playing panel always shows the values of the list you clicked last, and
on the 🏆 tournament set the length of the row picked in it. While another
list or a wishlist is playing, an orange line above the length says that these
settings are not the ones of the list playing now. On the 🏆 tournament set you
can also pick another row of the list playing, say a Rumba while the Cha-Cha
plays: the panel then shows that row's settings, and the orange line says that
they are for the picked title, not the one playing now.

### A title that won't play

When a file is damaged or gone, the player does not leave the floor in
silence: it names the title in a short message, turns its row red with the
reason in the tooltip and, under ⏭ Auto, starts the next title of the same
round. Under ✋ Manual and 🔁 it stops there, and at the end of a round it
stops too, as it would after any last title. With **🔁 Start again at the
end** on, a last title of the list that won't play hands over to the first
one; when no title of the list plays, the music stops. The mark goes as
soon as the file plays again.

Some MP3 files are misread by the audio engine: it takes them for hours long
and ends them at once. Such a title is opened once more from a repaired copy
in the temp folder, so it plays; the original file is never written. A title
that still ends within 5 s of its start counts as one that won't play: the row
turns red, the next title starts, and at the end of the round a message names
it and suggests ⚙ Settings ▸ 🔊 Sound ▸ **🔊 Audio backend** ▸
*Windows*, which reads these files correctly.

The first time in a session a title plays from such a copy, a short message
names it: *🔧 "Cha Cha Cha 03" is damaged and plays from a repaired copy —
replace the file at its source.* The copy only papers over the fault, so
replace the file where it came from. A copy that has not been played for a
week is removed when the app starts; a title that needs it again gets a new
one.

The app also watches the music drive while it runs:

- A USB stick pulled out turns its titles red at once, and a red message
  says so: *🔌 Drive F: is gone: USB stick unplugged? 12 titles can't play
  until it is back.* A gone title can't be started, and the title on air
  plays on from what is already loaded.
- When it is back, *🔌 12 titles are back and can play again*, and the red
  goes.
- Windows often gives a stick plugged in again the next free letter. The app
  then finds the same path on the other drive and plays from there: *🔌 12
  titles are no longer on F:: found on G:, they play from there.* Nothing
  is rewritten, so next evening the stick may be F: again.
- Cartwall pads, wishlists and decks restored at start find a moved file the
  way [🧭 Fix paths](03-playlists.md) does: under the Reference path and the
  search folders.

Messages that report an error or a refusal are red; the others are plain.
While a red one is up, a plain message does not cover it; a newer error
does.

## The player card

The card at the top of the side panel shows the running title, its dance and
the time left.

| Control | Does |
|---|---|
| **\|◀** | Jumps back to 0:00 of this title. |
| **⏮ / ⏭** | Previous / next title. |
| **◀◀ / ▶▶** | Back / forward 10 s. |
| **⏯** | Pause / resume. In the pause between two titles it goes on to the next one, like ⏭. |
| **🔁** | Repeats *this* title endlessly, for when the floor is still full or a speech runs long. It works with ⏭ Auto off, too. Switching a list to ⏭ Auto while it runs asks whether the repeat should go, or the list would never move on. While it repeats a title that plays in full, the ▶ panel counts down to the title's own end (**🔁 m:ss**). Switched off once the play length's fade has begun, the title plays on to its own end and fades out there (**⏳ m:ss**); switched off earlier, the play length holds again. |
| fade button (muted speaker) | Fades the title out now, over the fade time, then ends it. |
| **☕** | Fades the title out over the 🔉↓ ramp, the card blinking orange meanwhile, then starts the pause. A title held with ⏯ goes straight in; one that is only cued stays as it is. Only there while **Pause between songs** is on. |
| extend button | Adds another pause length when the heat change takes longer. |
| **⏭** (next dance) | Only during the pause. Cuts the wait short but keeps the call: the pause music fades out (the card blinks orange meanwhile), the dance is called, then the title starts. Once the call has been spoken, with announcements off, under ✋ Manual or with the pause held by ⏯, it goes on at once. |
| **⊗** | Panic: fades the music out and *holds* it. Nothing ends and nothing advances. **⏯** resumes at exactly that spot and fades in like a title picked up at its ↩ time marker (⚙ Settings ▸ ▶ Player); a Paso Doble comes back on the beat. Pressed in a title's last seconds, it keeps the hall silent too: the next title is cued and waits for ⏯. With the volume − / + buttons on, it moves up beside the fade button and shows only while a title plays. |
| **🔊** | Three steps: the first click ducks to 10 %, the second mutes, the third brings the music back to full. Each step fades over a short span (0.3 s out of the box, ⚙ Settings ▸ ▶ Player), so the music does not click. The icon follows each step, and the readout under the slider says **mute** in red while muted. The pause music comes down too. The duck level is set under ⚙ Settings ▸ ▶ Player ▸ ▸ Advanced ▸ **🔉 Duck to**, and the button's tooltip names it. |
| volume slider | Master volume. During a duck or a mute it comes down with the music and shows what is heard; moving it ends the duck at that level. |
| **− / +** beside it | Step the volume by 2 % a click; held, they glide. Double-click the % under the slider to type a level. On by default; ⚙ Settings ▸ ▶ Player ▸ **➕ − / + buttons beside the volume and tempo sliders** hides them, and the tempo fader's too. |

The time readouts of a title longer than an hour, such as a long mix, read
**1:04:00** or **64:00**, as ⚙ Settings ▸ ▶ Player ▸ **⏱ Titles over
an hour read** says.

### ⏹ Stop all: silence at once

A click on the audio profile at the right end of the status bar (**🔊** or
**🎧** and its name) opens the profile chooser, and at its foot sits the
red **⏹ Stop all music**. It silences everything the app plays at once and
without a fade: the music (with a crossfade tail, a spoken call and a
pending advance), every 🎛 cartwall pad, background beds and looping pads
included, and the 🎧 pre-listen. It is for the moment the wrong pad fires.
It is the other stop from **⊗**, which fades the title out and holds it so
the round can carry on.

**Shift + Esc** does the same, in the main window, on the floating
cartwall and on the presenter; **Esc** alone only fades the pads. It is a
[desk key](#-desk-keys), so ⌨ Keys can move it.

### 〰 The waveform

Below the time sits the running title's **waveform**: the quiet passages,
the silence that is skipped, the Paso Doble highlights and where the
fade-out of a timed cut begins. In the last seconds it turns red.

A **green line** marks where the title starts when it does not start at
0:00: after a pre-roll, at a resume point or behind a skipped silent intro.
The stretch before it is dimmed. With 🌅 fade-in on, the fade-in is tinted
**gold**, the mirror of the red-tinted fade-out. A title brought in by a
🔀 crossfade has no gold tint, because the crossfade does its fade-in. A
click or drag on the waveform by hand takes the green line away: the
title no longer starts where it marked.

A **gold line**, the colour of the cup, marks where a title faded out into
the 🥇 celebration.

The outline shows the average level of the music, or its loudest moments:
**〰 The waveform shows** in [⚙ Settings ▸ ▶ Player](06-settings.md#player)
picks which. A title the app has not measured yet draws its waveform from the
left while it is read, and the bars may shrink a little when a louder place
comes. The next title of the list is measured ahead, so its waveform is
usually there when it starts.

- **Point** at it to see the time under the mouse, before you click.
- **Click** it to jump to that spot. **Drag** along it to scrub: the playhead
  and the times follow the mouse, and the music jumps when you let go. A drag
  off the left edge goes to 0:00.
- The waveform replaces the seek bar, which covers the same stretch: you
  see one or the other, never both. To get the seek bar back, switch
  **〰 Show waveform** off in
  [⚙ Settings ▸ ▶ Player](06-settings.md#player).

The tempo row under it:

- **Tempo fader** (labelled *Tempo*): −16 % to +16 % without changing the pitch (time stretch),
  for example to pull a title onto the tempo the tournament needs. **− / +**
  step it, hold them to glide. A run of clicks on **− / +** counts as one
  change, applied 750 ms after the last click; the wheel and the keys apply
  after 450 ms. **0** or a double-click on the fader resets it.
  [Desk keys](#-desk-keys) and a knob on a
  [hardware controller](#-a-hardware-controller) move it too.
  Off ±0 %, the card counts the time as danced: the elapsed and remaining
  time and the play length's cut are floor time, so a 1:30 play length at
  −16 % still reads 1:30, and a change in mid-title keeps the time already
  danced. The seek bar stays in the file's own time.
- **CR**: while on, every title is pitched to the average tempo of its dance
  in this round, kept inside the tempo range of the WDSF Competition Rules. A
  Rumba at 23 becomes T24, a Paso Doble at 57 becomes T58. With the German
  dance and round names kept (⚙ Settings → Language) the button reads
  **TSO**, after the German rule book. A title without a tempo in its file
  name is pitched from its measured tempo, and counts in the round's
  average, as long as that lies at most 2 bars per minute outside the
  dance's range: a measured T22 Rumba is pitched to T24. A measure further
  off is likely half or double time: the title is left as it is, and a
  message names the dance, the measured tempo and the range.
- **🛋 Relaxed** takes the CR / TSO button's place on a party list, which has
  no round to average. While on, a title recorded faster than the top tempo
  of its dance is slowed down to it: a Jive at T43 plays at T41. A slower
  title is left alone; nothing is ever sped up. The top tempos are set in
  [⚙ Settings ▸ 🎛 Playsets](06-settings.md#play-sets), and
  **Ctrl + Shift + G** switches it while it is shown. A title without a tempo
  in its file name is slowed from its measured tempo, unless that lies more
  than 3 bars per minute over the top; then a message says it was left as it
  is.
- **📌**: pins the tempo, so the fader stays where you left it when the next
  title starts.
- **♪**: one button for two cards. Its menu offers **♪ Tempo check** and
  **🎚 Equalizer**; with a card open, a click closes it and shows the menu
  again. The button turns blue while an equalizer is on (music, voice or
  pre-listen).
  - **♪ Tempo check**: tap along to the beat to measure the live tempo by
    hand. This is for display only and changes nothing.
  - **🎚 Equalizer**: the card beside the player, on the music's tab, with
    🔈 Voice and 🎧 Cue next to it. Every change is heard at once and saved;
    switching an EQ on or off leaves a short gap. The 🎚 on the pre-listen
    mini player opens the same card on the 🎧 Cue tab. A click elsewhere
    closes it. Only with the FFmpeg backend; more in
    [⚙ Settings](06-settings.md#equalizer).

## The Playing panel

![The Playing panel](img/playing-panel.png)

### Play length and fade

- The big number is the **play length**: every title stops after this time.
  **− / +** change it in steps. Past the last step the title plays to its end
  (**full**). Double-click the number to type an exact length, for example
  `1:37`.
- **Fade-out**: the volume ramps to 0 over the last seconds.
- **within the length**: ticked, the fade-out ends at the play length, so a
  1:45 title with a 3 s fade starts fading at 1:42. Unticked, the title plays
  its full 1:45 and then fades, so it ends at 1:48.

Once the analysis has measured it, silence at the start and end of a title
is skipped. A title whose file breaks off in full sound is faded out over
its last 3 s; ⚙ Settings ▸ ▶ Player sets that time, or switches it
off.

### 🐂 Paso Doble

**🐂 Stop Paso Doble after highlight**: a Paso Doble is not faded out. It stops
at a highlight, the musical break the couples dance to.

- **Stop after highlight** picks which one, usually the 2nd.
  Where a round has its own pick in ⚙ Settings → 🎛 Playsets, the number
  shows that pick while the list plays the 🏆 set's length (a round in
  *full* reads as 3). Turning it there changes the pick for this list
  alone; turning it back, or putting the 🏆 set on again, follows the
  round again.
- The highlights show on the waveform and under **✏️ Edit highlights** also
  when the Paso Doble plays in full.
- The highlights are detected by the analysis. When one is missing or wrong,
  click **🎯 Mark highlight now** exactly on the highlight while the title
  plays. **✖** asks before it forgets the marks of this title, then lets
  the program find them again at once; **No** leaves them.
- A stop the title is already past does not cut it. A mark set behind the
  playhead, or a seek past the armed stop, lets the Paso Doble play to the
  end.
- **✏️ Edit highlights** pauses the music and suspends the stop, so you can
  scrub through the whole title and set its marks. Each mark reads to the
  tenth of a second, *0:44.3*, and the **− / +** beside it move that mark
  0.1 s earlier or later, for a tap that landed a little early or late.
- 🎯, ✖ and ✏️ work on the title on the deck, so they only show while a
  Paso Doble is there.
- **Start after** holds a Paso Doble back before the music starts, so the
  couples can take their position. The player card counts the wait down
  where the title's stats stand, with the takt it plays at, *🐂 PD T60 in 5 s*, as it counts down
  a pause; the stats come back when the music starts. A Paso Doble picked up again at its
  ↩ mark starts at once: the couples are still on the floor. With a
  🎶 background pad on the cartwall, the bed goes down first and the wait
  runs in silence after it, so the couples hear that the music is coming.
  Whether the bed stays down for the wait at all is
  ⚙ Settings ▸ 🎛 Cartwall ▸ **🐂 Keep the pad down while a Paso Doble waits
  to start** (on by default); it stays down in a pause before a Paso Doble
  too.

With the switch off, a Paso Doble is an ordinary title.

### Advance and pause

- **⏭ Auto-advance to next song**: the same switch as ⏭ Auto on the deck you
  last clicked.
- **🔁 Start again at the end** and **🗑 Remove played titles from the list**
  are in ⚙ [Settings ▸ ▶ Player](06-settings.md#player).
- **⏹ Stop**: lets the music stop by itself, for the end of a party or the
  last bus home. Needs auto-advance.
  - **Never**: the list runs on, the default.
  - **After this title**: the title on air is the last.
  - **After … titles**: 2 to 99 titles, the one on air counted as the first.
    The amber *3 left* beside it counts down as they end.
  - **At …**: a time from the list, every five minutes. It offers only times
    still to come, on through midnight to 01:55, and always at least the next
    two hours. Double-click the time to type any time instead (23:17, 2317,
    23.17 or a bare hour): **Enter** or leaving the field arms it, text that
    is no time puts the old one back, and a typed time that is not on the
    list stays shown. The box beside it says what the title on air at that time
    does: **play it to its end** (the first title that ends at or after the
    time is the last), **fade out at the time**, or **hybrid: fade if ≥ 1:30
    played** (a title that has just begun plays to its end). This choice is
    remembered.

  A title is never cut, unless an *At …* time is set to fade it: it plays to
  its end, then the next one waits on the player for ⏯. A ⏭ skip does not
  count as an end. The stop is set for this evening only. A time is
  offered again [after a crash or a restart](#-after-a-crash-or-a-restart); a
  number of titles is not.
- **🌙 Then**: a closing song for after the planned stop, *Who moved the
  clock today* or the like. **📂** picks it, **✕** removes it. It plays at
  the music's volume to its end (🔉↓ fades it); then the next title waits for
  ⏯. It only follows the ⏹ Stop above, never a ⏹ by hand. The song is
  remembered.
- **Pause between songs**: time for the couples to change or catch their
  breath. While it counts, the card blinks orange, like the wait before a
  Paso Doble. Off, the next title follows at once. Needs auto-advance: under
  ✋ Manual the row leaves the panel, and comes back with its seconds under
  ⏭ Auto.
  You can still change what comes next while it counts: **↺** on the next
  title plays the one that takes its place, a title you move by hand comes
  from its new place, and **Ctrl + Z** does not end the pause. **↺** on a
  title that waits for ⏯ works the same way. 🛑 *Fade out and hold* on the
  phone or a controller ends the pause: the next title waits for ⏯.
- **🎶 Pause music**: a one-line hint under the pause switch. The pause music
  is the cartwall's [▶ queue](#-a-queue-of-pads): a pause starts it from its
  first 🎶 background pad, unless a queue run is going already. Pads that are
  not 🎶 are skipped, because they would play on over the title. With no 🎶
  pad in the queue, the selected 🎶 pad plays on its own; with none selected
  nothing plays. A 🎶 pad already going simply carries on. The 🎶 pads
  dip under the spoken call like the music does, and step back when the
  next title starts. To change the pause music, change the queue.
  A ⭐ wishlist gets no pause music: its pauses stay silent, and the hint
  says so while the panel shows a wishlist.
  While the pause music plays and the deck stands still, the card's volume
  and tempo faders and their − / + grey out: the pads follow the
  cartwall's fader and play at their own tempo. They come back with the
  next title. **🔊** stays live, because its duck lowers the pause music
  too.
- **🔀 Crossfade**: the last seconds of a title and the first of the next
  play together. The old one fades out while the new one fades in, so the
  floor never hears a gap. The caption is a switch: off, one title ends and
  the next starts. The seconds beside it (0.5 to 10, in half-second steps)
  stay set while it is off, so switching it on comes back on them; the
  first time that is 4 s. The small picture shows the fade the way a DJ mixer
  does: red is the title going out, green the one coming in, and the steeper
  the cross, the shorter the fade. *off* is a hard cut.

  The button left of the picture picks the fade's shape, and the picture
  follows it:
  - **equal power** (the default): the two titles add up to one steady level
    all the way across, right for two unrelated songs.
  - **linear**: two straight lines, the way a plain mixer fader does it,
    a little quieter in the middle.
  - **S-curve**: steady like equal power, but slow off both ends: the new
    title is barely there at first, the old one lingers.

  A fade that is already running keeps the shape it started with. Around
  it, a yellow line walks across the picture, with a dot on each curve
  where the two titles stand. It comes in at the left edge a few seconds
  before the fade, reaches the ramp the moment the next title starts, and
  goes out at the right edge after it, so you can see a crossfade coming.

  It only happens where the list walks on by itself with no pause. A pause,
  ⏭ auto-advance off, the 🏁 end of a round, a 🔁 title, a 🐂 Paso Doble run
  to its highlight and a 🔉↓ fade by hand all keep the ordinary ending. While
  a pause is on, the row is gone: a pause needs no crossfade, and what the
  pause switch shows sits right under it. ⏭ fades into the
  next title the same way, even into the next round. ⏹, ⏭ or a click on
  another title during the fade cuts the old title off at once. Every playlist keeps its own
  value.

- **🥇 Celebration: music plays on**: after the play length has faded a
  title out, it dips and comes back up as background while the couples
  celebrate, until **🔉↓** fades it, the next title starts or the file ends.
  A switch of the list like the others, kept per playlist and off to begin
  with. It needs a play length: with *full* nothing is cut, so the switch
  is gone. It follows ✋ Manual only: under ⏭ Auto the ⏸ pause and its
  music follow each title, and a title ends as always. The
  [waveform](#-the-waveform) marks where the title went over with a gold
  line, and the gold line under the digits reads *Plays on after its
  length*. Level, dip and times are in
  [⚙ Settings ▸ ▶ Player ▸ Advanced ▸ 🥇 Celebration](06-settings.md#-celebration-the-music-plays-on).

### 🔈 Announce next dance

The app says the next dance out loud. Out of the box it names just the
dance, "Langsamer Walzer"; **📣 Say "Next dance" before the dance** in
⚙ Settings ▸ ▶ Player puts the lead-in back, "Nächster Tanz:
Langsamer Walzer". **🔢 Only the heat** says just "Gruppe 1" instead, for a
practice evening.

- With a pause, the call comes shortly before the pause ends, the way an
  announcer speaks into the pause. Switching the call on or off leaves the
  pause and the crossfade as they are.
- When the call is set to say only the heat, switching it on asks what it
  should say: **Only the dance** (the default), **Dance with heat**, or
  **Only the heat** (Esc), which keeps the setting. A practice-evening setting
  left on at a party would never name a dance.
- Without a pause, the dance is named as the title starts: **over the first
  bars** (the music is ducked under the voice) or **before the music starts**
  (the music follows the call), as ⚙ Settings ▸ ▶ Player has it.
- With 🔀 Crossfade, the dance is named once the crossover is through, over
  the music, whatever the setting says. A 🐂 Paso Doble with a start
  wait is named once, at the head of its wait.
- The voice, the heat number and the over/before choice are set in
  ⚙ Settings ▸ ▶ Player (see [Settings](06-settings.md)). While the
  switch is on, a line under it names the choice in short, such as *Mixed
  voices · with heat · over the music*. Under a crossfade the last part is
  left out. A dance that was never recorded is not announced.
- The call is in German on a German screen, and on an English one with
  **Keep the German dance and round names** ticked. Otherwise it is English
  ("Next dance: Slow Waltz" with the lead-in on); a clip missing from the English recordings is
  played from the German ones.

### Play sets

Three sets switch the whole panel over in one go. Out of the box the panel
shows one button, named for the set that is on: gold 🏆, purple 🎉, green 🏃.
A click goes over to the next set (🏆, 🎉, 🏃, and round again), and puts the
🏆 set on when none is. A tick in [⚙ Settings ▸ 🎛 Playsets](06-settings.md#play-sets)
brings back one button per set.

- **🏆 Tournament set**: 1:45 play length, then a 3 s fade-out after it, no
  pause, no crossfade, no auto-advance, no announcement.
  It also puts the 🐂 Paso Doble on the set's values: out of the box a
  stop after the 2nd highlight and Start after 0 s. It is lit gold while the panel is on those
  values.
- **🎉 Party set**: every title at full length with a 3 s fade-out within it,
  no 🔀 crossfade, auto-advance, no pause and no announcement. The 🐂 Paso Doble stops after its 2nd highlight and starts
  after 1 s. It is applied by itself when you play
  from the 🤸 Party panel, and switched back when a tournament deck takes
  over.
- **🏃 Training set**: the party's way of playing with the pause back on: 25 s
  between the titles, to talk and take position. The 🐂 Paso Doble stops
  after its 2nd highlight and starts 2 s after the call. Its pause length is
  set in the Playsets tab.

On the separate buttons, click a lit set again to switch it off: the list goes back to the values it
stood on before you pressed it. With nothing to go back to, for example after
the app was restarted, the set stays on and a note says so.

What each set contains is yours to change, in
[⚙ Settings ▸ 🎛 Playsets](06-settings.md#play-sets).

The tournament set can also give a dance **its own play length**, for
example 1:30 for the Viennese Waltz and 1:37 for the Tango. While a list plays
the 🏆 set's length, the big number shows that dance's length, and the dance is named in
gold underneath. This is the dance that is playing, or else the row you
picked. **− / +** and typing then change that dance's length, not the list's.
The length decides, with one exception: on ⏭ Auto with no pause (non-stop
practice music) every title plays the list's length. ⏭ Auto with the pause, as
in a heat, keeps each dance's length. Change the list's length by hand and from then on its one
length applies to every dance. Out of the box the 🏆 set plays 1:30 for
the Waltz, Viennese Waltz, Quickstep and Jive, and 1:37 for the Tango,
Slow Foxtrot, Samba, Cha-Cha-Cha and Rumba. The Paso Doble plays in full, or
to its highlight, see [⚙ Settings ▸ 🎛 Playsets](06-settings.md#play-sets).

**🥇 Final: the music plays on.** In the final the couples like to dance
on, or to celebrate, after the play length is up. A list on the 🏆 set that
nobody has touched follows ⚙ Settings ▸ 🎛 Playsets: pick **After the last
dance of the final** or **After every dance of the final** there; it is
**Off** out of the box. A click on the list's **🥇 Celebration** switch wins
over that, on or off. Any other list plays on only when its switch is on.
Between two dances of the final it plays in place of the ⏸ pause music. A
round counts as the final when it is named *Finale*, *Final* or *Endrunde*.
The Playing panel then reads *its own length, then plays on*.

### 🖥 Presenter

**🖥 Presenter** opens a second, full-screen window for a beamer or a monitor
turned towards the floor. It shows the running title with its dance and the
next three titles. When the playing row has a heat, the dance line names it:
*Langsamer Walzer · Heat 2*, or *Gruppe 2* with the German names kept. A
dance played once in its round shows the dance alone. The phone remote reads
the same line. A coming title a guest asked for (see
[📨 Guest requests](#-guest-requests)) wears a small letter with a heart right
of its title, in the colour of its dance; the row stays as it is. It keeps
the letter on the big title line while it plays.

![The presenter screen](img/presenter.png)

- The box next to it picks the screen.
- **🕒**, at the end of the same row, holds a running order for the evening, such as dinner or the opening
  dance. It is a second page on the presenter. **T** there switches pages.
- **Esc** closes the presenter. A double-click on it leaves full screen.
  Quitting the app closes it too.

Its colours are set in
[⚙ Settings ▸ 🎨 Look](06-settings.md#look).

**☀ Keep the screen awake** stops the screensaver and the display timeout
while music plays (a cartwall pad counts too, such as the 🎶 bed music in a
break) or the presenter is open, and for ten minutes after both have ended,
so the screen stays on between titles.

## 🎧 Pre-listening on headphones

With a second output, for example headphones on the desk, you can listen to
a title while the hall hears the music. Pick that output in
[⚙ Settings ▸ 🔊 Sound ▸ 🔈 Outputs ▸ 🎧 Pre-listen](06-settings.md#-outputs).

- **▶** in the 📚 Library and in the 🏆 Tournaments pane then plays on the
  pre-listen output, and so does ▶ in the windows for similar titles and
  duplicates. The music keeps running.
- The pre-listen has a mini player of its own, with a seek bar, ⏮ / ⏭ and
  its volume, which is the master volume: the slider shows and sets the
  same level as the player's. **✕** on it stops only the pre-listen;
  **Esc** stops and closes it too, like **Ctrl + X**.
- **Ctrl+←/→** seeks the pre-listen by 30 s while it plays, from the panes
  and windows that pre-listen. On a deck row they still seek the music.
- **▶** on a deck row still starts the music for the hall.
- **🎧 Pre-listen** in the right-click menu of a playlist or wishlist row
  plays that title there, to check it before the hall hears it, or a
  request that is not in the library yet. Picked again, it stops
  (**🎧 Stop pre-listening**).
- A pre-listen output that is not plugged in plays on the system default
  instead. When that default is the music's own output, the pre-listen is
  refused, with a message: a preview on the PA is worse than none. The same
  goes for a channel pair such as "Out 3/4" that the music's card has lost; a
  preview already playing there stops. A
  computer with one output only has no other to choose, so there the
  pre-listen plays on it.
- Left on **Same as the music**, ▶ in the 📚 Library and the 🏆 Tournaments
  pane still plays in that mini player, on the music's own output and
  alongside the music. The main player and its card are left alone. A deck's
  ▶ stops it.

## 🎧 Loud music on a headset

A volume that suits the PA can hurt in a headset. What reaches the ears is the
player's fader times the system's volume slider, so 100 % in the app on a
system slider at 7 % is fine, and 100 % on both is not. When a title is about
to play on an output worn on the head and that product is above 70 %, the
desk holds the music and asks first:

- **⚠ LOUD MUSIC ON A HEADSET** names the output and both volumes. Nothing
  plays until you answer.
- **Reduce to …** comes twice and sets the player's fader so that fader times
  slider comes to the level on the button. With the fader at 100 % the
  buttons offer 30 % and 50 %, below that 50 % and 70 %. **Enter** and
  **Esc** take the higher one.
- **Keep …** plays at the volume it was.

You are asked once per level: what you chose is remembered until the app
closes, and only a louder setting asks again. Going back up to a level that
was asked about shows a red toast while music plays. The check runs when a
title starts, when the outputs change, when settings are applied and when the
fader comes to rest.

Which outputs count: Windows reports the kind of each output, so headphones
and headsets are asked about and an audio interface, HDMI or S/PDIF never. On
a Mac or Linux, and where a driver says only "speakers", the output's name
decides (headset, headphones, Kopfhörer, AirPods and the like). A Mac's
built-in jack may feed a speaker as well, so it is asked about only with
everything at 100 %.

## 🔈 Music turned almost down

A fader left low after a quiet request or a test is easy to miss until the
hall hears nothing. When a title is about to start with the player's music
fader under 25 %, the desk holds it and asks **🔈 The music is set to … %.
Is that intended?** Nothing plays until you answer.

- **50 %**, **75 %** and **100 %** set the fader to that level and play.
- **Keep … %** plays at the level it was. **Enter** and **Esc** keep it.

After **Keep** the desk does not ask again, however low the fader goes,
until it has been at 100 % once; from then on a start under 25 % asks again. Resuming from ⏸, a 🔀 crossfade and a ⭐ wishlist never ask: music
at that level is heard already, and requests and background music are often
meant to be quiet.

## 🎛 The cartwall

**🎛 Cartwall** in the toolbar shows a wall of sample pads: fanfares, a
drum roll, the national anthem, a jingle for the award ceremony.

![The cartwall docked to the right of the decks](img/main-cartwall.png)

- **Click a pad** to fire it over the running music. Press a running pad and
  drag along it to jump to that spot: the played band follows the mouse and
  the pad jumps when you let go, forward or back. Click it again to fade
  it out, over 1 s. ⚙ Settings ▸ 🎛 Cartwall ▸ **⏱ Tapped again or ⏹ — fade the pad out over**
  sets that time for the whole wall; **Own fade-out** in a pad's **Settings…** gives one
  pad its own.
- **Ctrl + 1 … 9** fire the first nine pads of the page on screen.
- **⏹ Stop all** or **Esc** fades every pad out.
  [**⏹ Stop all music**](#-stop-all-silence-at-once) in the audio profile
  chooser, or **Shift + Esc**, cuts every pad and the music at once,
  without a fade.
- **🔊** beside it is the cartwall's own volume, for every pad. It is apart
  from the music volume: pulling the music down leaves the pads where they
  are. A pad's own volume (its **Settings…**) is set relative to it. The
  **Ctrl + Alt + ↑ / ↓** keys, the **− / +** beside the fader and a
  controller fader move it too. A click on **🔊** mutes the wall (🔊 turns
  🔇 and its level reads a red *mute*); a second click brings it back. Both
  fade like the player's 🔊. A muted wall does not duck the music either, and
  each pad's tooltip says *Cartwall is muted: this pad is not heard*. The
  mute is not kept over a restart.
- **✏** unlocks the wall for building. Drop audio files on a pad to fill it.
  A multi-select fills the free pads after it. Drag one pad onto another to
  swap them. A pad that sounds keeps playing, so you can tune a bed while
  you hear it; with ✏ on a click selects it, so **⏹ Stop all** or **Esc**
  stops it. Lock the wall again before the tournament, so nothing moves by
  accident.
- With **✏** on, **right-click a pad** for its 🎨 colour, 🗑 clear,
  **📄 Move to page**, or **Settings…** for its label, volume, own shortcut
  key, 🔁 endless repeat, and what it pulls down while it plays: **🔈 Pull
  the main music down**, **🔈 Pull the other pads down** (a title running on
  another pad goes down and comes back to its own volume afterwards), or
  both. How far is set on ⚙ Settings ▸ 🎛 Cartwall. Only a pad you
  tap ducks: the queue moving on to its next pad, or a pad filling a pause,
  leaves the music where it is. While a pad pulls the music down, the volume
  slider walks down with it; a hand on the slider lifts the pull, and what
  you drag to is heard at once. *Move to page*
  puts the pad on the same spot of the other page when that is free, or
  else on its first free pad; a full page takes what fits and says how
  many were moved. With the wall locked, the right-click
  offers **⚙ Cartwall settings…**, which opens ⚙ Settings on its
  [🎛 Cartwall](06-settings.md#cartwall) tab, and **⌨ Shortcuts…**.
- **🎶 Background** turns that round: the pad itself goes silent while a
  title plays and fades back in once the title has ended. Use it for a bed that runs
  through the evening. Ticking it sets the pad to the bed volume, 50 % by
  default (⚙ Settings ▸ 🎛 Cartwall). A background pad never ducks the music,
  but it ducks under the announcer's call, like the music does. With pads
  set to *Pause*, a pad that stands still under a title shows **⏸**, with its
  queue number beside it when it has one. A title
  waits until the bed has faded out and then starts into silence; to have
  it start at once over the fade-out, to have the pad pause instead, or to
  change how fast it dips and comes back, see
  ⚙ Settings ▸ 🎛 Cartwall ▸ **🎶 Pads set to 🎶 Background**. The bed
  also stays down while a 🐂 Paso Doble waits to start, while a title waits
  for its call (⏳ *before the music starts*), and while the player is paused
  with ⏯: a pause is a full stop of all music. A background pad you tap
  during that pause does sound. A stop, or a fade-out into the pause between
  two titles, still lets the beds come back. So does 🛑 *Fade out and hold*:
  the title waits for ⏯, and the beds play under the announcement.
- **S Stop the other pads** in a pad's **Settings…** fades every other
  running pad out as this one starts, for an anthem or a winners' fanfare
  that needs the room.
- **🔁 endless repeat** goes round the file again at its end, in the way
  ⚙ Settings ▸ 🎛 Cartwall ▸ **🔁 At a pad's loop point** says: a
  **Crossover** (the default) starts the next round on a second voice 3 s
  before the end and blends the two, **Fade out and restart** dips the pad
  over 1 s and starts it again, **Hard stop and restart** jumps straight
  back. Each round starts where the music does: a longer silence at the
  file's start or end (1.5 s or more, found by the 🔇 silence probe) is
  left out.
  **Own crossover** in the pad's **Settings…** gives one pad its own length.
- **🔇 Skip the silence at the start and end of the file** in a pad's
  **Settings…** starts the pad where its music does and ends it where the
  music stops. A jingle that opens with a moment of dead air sounds on the
  tap, not a beat later, and the next pad of a queue follows without a gap;
  the countdown runs to the music's end, and a looping pad goes round from
  there. The app looks at the first and the last 10 s of the file when the
  wall loads and when you save the pad, and finds gaps from about 0.05 s on.
- A pad's face shows how it behaves: 🔁 endless repeat, ↓ pulls the music
  or the other pads down, ⇓ pulls both, ♫ background, 🅂 stops the other pads, and its volume when it is below 100 %. Its tooltip spells out each ticked option and what it does when the pad plays.
- With **✏** on, a click selects a pad instead of firing it, and **Ctrl+click**
  or **Shift+click** adds more. A selected pad wears an amber outline. A
  right-click on a selected pad then works on
  all of them: 🎨 colour, 🗑 clear, 📄 move to page, or **Settings…**. There, as in the tag
  editor for several tracks, an option the pads disagree on starts half-ticked
  and a colour or volume on **< keep >**. What you set reaches every pad, what
  you leave alone stays each pad's own, for example 🔈 ducking or 🅂 for six
  pads at once. Label and shortcut key stay with each pad.
- The page arrows, shown once there is a second page, switch pages, and so do **Ctrl + Alt + ← / →**; **Ctrl + Alt + 1** to **4** jump straight to page 1 to 4. Double-click the page name to rename it. The
  size box sets the grid, for example 2 × 7. A smaller grid never loses a pad.
- **🗂** exports or imports the wall, or packs all pads onto one page.
- Drag the wall to the left or right of the window, below the decks, or out
  as its own window. **📌** snaps a floating wall back.

### ▶ A queue of pads

For a run of jingles, or walk-on music for one couple after the other, the
wall can play pads one after the other by itself.

![Three queued pads, the first running, and a bed paused under a title](img/cartwall-queue.png)

The first pad runs (**▶ 1**), the next two wait (**≡ 2**, **≡ 3**), and the pad
below is a 🎶 bed paused under a title: its time is grey behind the pause bars.

- With the wall locked, **Ctrl+click** a pad to put it in the queue. The
  order you click in is the order they play. A 🎶 pad still at full volume
  joins at the bed volume; a level set by hand stays. A small **≡ 1**, **≡ 2** … on
  the pad and a dark blue edge, deeper than the blue of a running pad, show
  its place. Ctrl+click it again to take it
  out.
- **Click any queued pad** to start the queue there. When the pad ends, the
  next one starts; after the last it begins again with the first. A queue of
  one pad plays it over and over.
- The pad playing shows **▶** instead of **≡**.
- Inside the queue a pad's own 🔁 endless repeat is not used, or the queue
  would never move on: its 🔁 is struck through in red, and the pad counts
  down like any other. Alone in the queue it does repeat, so its 🔁 stays as it
  is. Everything else (volume, ducking, 🎶 background, its fade-out) stays as
  set on the pad.
- A pad whose file is missing is skipped, with a note in the status bar. When
  none of them are found, the queue stops.
- A pause between two titles starts the queue only while no other
  🎶 background pad sounds and no 🔁 endless pad you started by hand runs.
  Stop that pad and the queue starts, if the pause still runs.
- **Click the playing pad**, **⏹ Stop all**, **Esc** or a pad set to
  **S Stop the other pads** stops the queue. Firing an
  ordinary pad on top leaves it running.
- The queue is saved with the wall. After a restart it is still there, but
  nothing plays until you click one of its pads.

### ⌨ The cartwall's keys

With the wall locked, **right-click a pad ▸ ⌨ Shortcuts…** opens the **⌨ Keys** window on its
**🎛 Cartwall** tab. While the wall is unlocked with ✏, the **⌨** button
beside ✏ opens it too. The tab lists every key the wall answers to:

- **Slot defaults** fire whichever pad sits in that slot on the page on
  screen, so the same finger hits the same corner on every page. Slots 1 to
  9 start on **Ctrl + 1 … 9**.
- **Pad keys** travel with their pad, wherever it is moved, and work from any
  page. A pad without one answers to its slot's key.

![The cartwall's keys, with a key taken twice](img/cartwall-keys.png)

To give a key, click **Learn** and press it. Any key works, F13 to F24 from
a Stream Deck or a macro keypad too. While it waits, **Learn** reads
**Cancel**: a second click keeps the old key. **✕** takes the key away.

A key taken twice is marked on its row. **⚠ already used by Anthem (p1)**
names the pad or slot that has it, and **⚠ The app uses this key: …** names
a [desk key](#-desk-keys) or one of the app's own shortcuts. A key with two
owners fires for neither, so the line at the bottom counts the keys still
claimed twice. A pad key wins over a slot key. **Restore slot defaults** puts
the slots back on Ctrl + 1 … 9 and leaves the pad keys alone.

The window's other tab holds the [desk keys](#-desk-keys), and one **OK**
saves both tabs. A key you learn on one tab is flagged on the other at once,
before anything is saved.

## 📝 Notes

![The notes sheet under the cartwall](img/notes.png)

One sheet of your own notes, in a dock under the cartwall: the couples to
announce, a request for later, what the organiser asked for. **📝** in the
toolbar, left of ❔, or **Ctrl + Shift + N**, shows and hides it.

- **Ctrl + Shift + N** opens the sheet with the keyboard in it. With the
  sheet already open, it puts the keyboard there; from inside the sheet, it
  closes it.
- Every key typed into the sheet stays there: **Space** is a space and does
  not start or pause the music, **Del**, **Ctrl + Z** and **Ctrl + Y** work on
  the text, not on the decks. **Esc** hands the keyboard back to the list and
  leaves the sheet open.
- **B** and **I** above the sheet, or **Ctrl + B** and **Ctrl + I**, make the
  text bold or italic. A paste comes in as plain text, unless it holds a
  Markdown table.
- A Markdown table shows as a table: a `| Dance | Couples |` line, then
  `|---|---|`, then one line per row, pasted in or in the file. Its cells
  take bold and italic, and the sheet saves it back as the same table.
- **📥** next to **B** and **I** imports a Markdown or text file (`.md`,
  `.txt`) at the cursor; dropping the file onto the sheet does the same.
  Nothing on the sheet is replaced, and **Ctrl + Z** takes the import back.
  **📤**, or **Ctrl + S** in the sheet, exports the sheet as a `.md` file.
- **🗑** beside 📤 empties the whole sheet, with nothing selected. It asks
  nothing first: **Ctrl + Z** brings the notes back.
- The dock can be dragged to another edge of the window, or out of it as a
  window of its own; **📌** at the right of its button row then puts it back
  at the edge it was docked at. Its ✕ closes it; the app remembers whether
  it was shown.
- The sheet saves itself a moment after you stop typing, and at the quit. It
  has a file of its own, `notepad.json`, written as Markdown: **Ctrl + Z** on a
  deck never takes a line away, and any text editor can read the file. A
  [venue pack](06-settings.md#venue-pack) carries it along.

## 📱 The phone remote

The phone remote runs the desk from a phone's browser, on the same network
as the PC. There is no app to install. From the phone you can:

- see what is playing and what comes next;
- tap a title under *Next* to play it now. The phone asks first. On yes the
  playing title fades out while the tapped one comes in, over the crossfade
  length, or over the fade-out time when the crossfade is off. When nothing
  is playing, or during a pause between dances, it simply starts;
- play and pause, go to the previous or next title;
- fade out, or fade out and hold;
- set the music's volume with the slider below the fade buttons. It follows a
  change made at the desk;
- switch **🔈 Announce next dance** on or off. It is the same switch as on
  the Playing panel, so its voice and timing follow;
- switch between **⏭ Auto** and **✋ Manual**, and **🔀 Crossfade** on or
  off. They are the Playing panel's own switches. Under ✋ Manual or a pause
  between songs the phone shows no crossfade button, as the panel shows no
  crossfade row. These three and 🔈 always belong to the list that
  is playing, also while another list is selected at the desk;
- drag the progress bar to seek. The spot under your finger is the spot the
  floor hears;
- fire the pads of the cartwall page on screen, or stop them all.

![The phone remote in a phone's browser](img/phone-remote.png)

**To start it**, click **📱 Start Server** in ⚙ Settings ▸ ⚙ General.
The remote's window opens:

- **● Running / ○ Stopped** with **▶ Start / ■ Stop**;
- **The phone reaches the desk:** **Wi-Fi only**, or **Wi-Fi and mobile data
  (Cloudflare tunnel)** for when the phone has internet but is not on the
  PC's network. The tunnel works like the guest page's (see below): no
  account, the free program `cloudflared`, offered for download on the first
  start, and a new `https://….trycloudflare.com` address on every start, which
  the window lists first. Until Cloudflare answers, the window shows
  "waiting for Cloudflare…" and no QR code. Through the tunnel the PIN grows
  to 8 digits, as the address is open to the whole internet; the QR code types
  it for you. Changing the choice restarts a running server;
- a **QR code**: scan it with the phone's camera and the phone is in, without
  typing the PIN;
- the address, with a picker when the PC is on more than one network, and a
  link that opens the remote in this PC's browser as a quick test;
- the **PIN** and **New PIN**, which a running server takes at once;
- a **log** of what reached the server: phones that opened the page, logins,
  wrong PINs and every command.

While the server runs, the status bar carries a green **📱 Remote** badge; a
click on it brings the window back. In ⚙ Settings the button then reads
**📱 Stop Server**.

- Only phones on the local network get in, and only with the PIN. Wrong PINs
  lock a phone out for a while. After 30 wrong PINs from the whole network
  within ten minutes no new phone gets in, not even with the right PIN, until
  you press **New PIN** in the remote window; a 4-digit PIN could not stand a
  stranger guessing all evening. Phones already in keep working until then. The remote window itself says that the PIN crosses the Wi-Fi
  unencrypted.
- The PIN travels unencrypted (plain HTTP). On your own network that is fine.
  On an open venue Wi-Fi anyone on it could read it, so start a
  phone hotspot or a router of your own for the desk where you can.
- The first time, Windows may ask whether the app may use the network. Allow
  it for private networks. If nothing turns up in the log while the phone
  tries, a firewall is in the way; the window names the program to allow.
- The server runs only as long as the app. Every start begins without it.

## 📨 Guest requests

Guests ask for songs from their own phones. They search the library and
request a title, or write a few words when it is not there. Nothing a guest
sends is played on its own: it lands in an inbox, and you decide.

**To start it**, click **📨 Guest requests…** in ⚙ Settings ▸ ⚙ General,
next to the phone remote. The window holds:

- **▶ Start / ■ Stop**, and **Guests reach the page:** with two ways (see
  below);
- a **QR code** for the guests' cameras, the address, and the **event
  code**. **New code** turns away every older link and photo of the QR code,
  and every guest may ask again. **↺ Reset counts** does only the latter:
  the code, and every photo of the QR code, keeps working;
- **🖥 Show the QR code on the presenter screen** (on by default): while
  guests can ask, the presenter screen carries the same code in its bottom
  right corner, under "Song request?", so guests scan it from the
  floor;
- the **inbox**: one row per title or wish, with how often it was asked for,
  and after 👤 the names guests gave (the name field on the guest page is
  optional, the phone remembers it).
  **⭐ To wishlist** (or a double-click) puts a title on the first ⭐
  wishlist; **✕ Dismiss** takes a row out.
  The inbox holds up to 200 different requests. Past that a new one is
  turned away, while those already in it still count up;
- **🎉 Put requested titles into the party list by themselves** (off by
  default, see below);
- a **log** of what reached the server.

While guests can ask, or while requests wait, the status bar carries a blue
**📨** badge with the number waiting. A click on it opens the window.
When a new request comes in while the window is closed, a short message
names it and the badge flashes orange until you open the window.

**🎉 Requested titles into the party list.** With this box ticked, a title
a guest picks from the library goes into the 🤸 party list without you: it
takes the place of a planned title of its dance in the next round that has
that dance (a social dance: in the next social round). The planned title
is not lost: it moves to the end of the list (in a party list loaded from a file with its own
rounds, under a strip of its own: "Set aside for guest requests"). A title a guest asked for
wears the presenter's small letter with a heart in front of its title, on
a lavender row, in every list. One request per
round, the guests in turn. The title on air and the one that comes next are
never replaced, and each replacement is one ↶ Undo step. A party list
loaded from a file with its own rounds (*Vorrunde*, *1. Zwischenrunde*, …)
works the same way: the request goes to the next of those rounds that has
its dance. A requested title the list already holds, but more than three
rounds after the one playing, swaps places with the title of its dance in
the next round that has it; nothing moves to the end then.

- Each guest's phone may ask for five titles an evening; one more gets the
  answer that this was all for tonight. Written wishes are not counted.
  With or without the box, a phone can ask for each title only once (until
  New code or ↺ Reset counts); a second time, the page says it was asked
  for already. Another guest may still ask for it.
- The inbox still gets written wishes, titles the list has no place for,
  titles already played tonight, and titles still waiting when you switch
  the box off.
- A title you take out of the party list stays out.
- On the guest's phone, **Your requests** shows where each title is: coming
  up in about so many songs and minutes, already planned, waiting for a free
  spot, with the DJ, playing now, or played.

**On the guest's phone**, a title they asked for is marked *Requested* in
the title list and stands out green under **Up next**, from the moment
they send it. **✕**
beside a request that still waits takes it back. A title on the DJ's list
says about how soon it comes: in about so many songs, with about how many
minutes when the play lengths are known, or *up next*.

**How guests reach the page:**

| Way | What it needs | The address |
|---|---|---|
| **Wi-Fi only** | Guests on the same Wi-Fi as the PC, or on its hotspot. | This PC's, on the local network. |
| **Wi-Fi and mobile data (Cloudflare tunnel)** | The free program `cloudflared`. Already installed (installer, winget, Homebrew) is found on its own. Otherwise the first start offers to download it (about 55 MB), or you put it next to the program. No account. | A new `https://….trycloudflare.com` on every start. |

- Each guest may send 20 requests in ten minutes, and all guests together
  240. Taking a request back always works, even past that limit. A guest is a phone: the page keeps a random number on it, so guests
  on mobile data, who often share one address of their provider, count
  apart. One address gets three phones' worth at most; with the
  tunnel, where a whole hall's Wi-Fi is one address, far more. Wrong or old event
  codes have a count of their own, per address.
- Stopping closes the page for guests. Like the phone remote, guest
  requests run only as long as the app.
- While the tunnel is connecting, also after switching the
  way with requests open, the window shows *Connecting…* instead of a QR
  code. The code appears once guests can reach the page, so nobody
  copies an address that does not work (yet).

## ⌨ Desk keys

Every action of the phone remote and the controller, except the faders and
the pads, also has a key. The keys work from anywhere in the window, so
anything that types can run the desk: a Stream Deck in hotkey mode or a
macro keypad needs no driver for them.

| Action | Key at first |
|---|---|
| ⏯ Play / pause | **Ctrl + Shift + P** |
| ⏭ Next title / ⏮ Previous title | **Ctrl + Shift + → / ←** |
| ⇤ Back to the start (0:00) | **Ctrl + Shift + B** |
| ⏪ / ⏩ Back / forward 10 s | **Ctrl + Shift + J / L** |
| 🔁 Repeat this title on / off | **Ctrl + Shift + O** |
| 🔉↓ Fade out now | **Ctrl + Shift + F** |
| 🛑 Fade out and hold | **Ctrl + Shift + H** |
| ☕ Fade out, then the pause music | **Ctrl + Shift + U** |
| 🔀 Crossfade into the next title now | **Ctrl + Shift + W** |
| ⏱➕ Extend the pause | **Ctrl + Shift + V** |
| ⏭/✋ Auto-advance / manual | **Ctrl + Shift + K** |
| ⏱ Play length shorter / longer, 15 s a step | **Alt + PgDown / PgUp** |
| 🔉 Duck, mute, back to full | **Ctrl + Shift + D** |
| 🔈 Announce the next dance on / off | **Ctrl + Shift + A** |
| 🔼 / 🔽 Music volume up / down, 5 % a step | **Ctrl + Shift + ↑ / ↓** |
| 🔼 / 🔽 Cartwall volume up / down, 5 % a step | **Ctrl + Alt + ↑ / ↓** |
| ◀ / ▶ Previous / next cartwall page | **Ctrl + Alt + ← / →** |
| 📄 Cartwall page 1 … 4 | **Ctrl + Alt + 1 … 4** |
| ⏫ / ⏬ Tempo up / down, 0.1 % a step | **Ctrl + Shift + PgUp / PgDown** |
| 🎯 Tempo back to ±0 % | **Ctrl + Shift + Home** |
| 📌 Pin the tempo on / off | **Ctrl + Shift + I** |
| TSO Equalize the heat tempo on / off | **Ctrl + Shift + T** |
| ⏹ Stop all pads | **Ctrl + Shift + X** |
| ⏹ Stop all music at once, without a fade | **Shift + Esc** |
| 🎯 Focus playlist 1–8 | **Alt + 1** … **Alt + 8** |
| 🎯 Focus wishlist 1–4 | **Alt + Q**, **W**, **E**, **R** |
| 📚 Focus the library | **Alt + L** |
| ⬆ / ⬇ Browse up / down | **Alt + ↑ / ↓** |
| ▶ Play the selected title | **Alt + P** |
| ➕ Selected title to the playlist | **Alt + A** |
| ⭐ Selected title to the wishlist | **Alt + D** |

To change them, open **⌨ Keys…** in ⚙ Settings ▸ ⚙ General ▸
🎛 Controller, or from the **F1** cheat sheet, which lists the keys as they
are bound. Both open the **⌨ Keys** window on its **⌨ Desk keys** tab. Its
**🎛 Cartwall** tab holds the [cartwall's keys](#-the-cartwalls-keys), so
every key is set up in one place.

![The desk keys, one of them also on a cartwall pad](img/desk-keys.png)

- **Learn**, then press the key. Learn pressed again cancels and keeps the
  old key. **✕** leaves the action without a key.
- **＋** beside an action's key adds a field for another key. Every key of
  the action does the same thing, and the F1 cheat sheet lists them on one row.
  **−** beside an added field takes it away again, with its key.
- A Stream Deck or a macro keypad can send **F13 to F24**. No keyboard has
  those keys, so they never clash with anything.
- A key that is taken already says so on its row. **⚠ The app uses this
  key: …** names what the app, or a cartwall pad, does with it. Change one of
  the two: a key with two owners fires for neither.
- **↺ Restore defaults** puts every key back on the table above.

## 🎛 A hardware controller

A USB MIDI or HID controller can run the desk with real buttons and a fader.
Set it up in ⚙ Settings ▸ ⚙ General ▸ 🎛 Controller ▸ **🎛 Set up…**.

The actions it can take:

- ⏯ Play / pause, ⏭ Next title, ⏮ Previous title;
- ⇤ Back to the start (0:00), ⏪ Back 10 s, ⏩ Forward 10 s and
  🔁 Repeat this title on / off, as on the player card;
- 🔉↓ Fade out now, 🛑 Fade out and hold, 🔀 Crossfade into the next title now;
- ☕ Fade out, then the pause music and ⏱➕ Extend the pause. They act
  only while their button shows on the player card;
- ⏭/✋ Auto-advance / manual and ⏱ Play length shorter / longer, the
  switch and the − / + of the Playing panel;
- 🔉 Duck, mute, back to full, 🔈 Announce the next dance on / off;
- 🔊 Music volume, from a fader or a knob, and 🔼 / 🔽 Music volume up /
  down in 5 % steps, for buttons;
- 🎛 Cartwall volume, from a fader or a knob, and 🔼 / 🔽 Cartwall volume
  up / down, the same for the pads; ◀ / ▶ Previous / next cartwall page;
- 🎚 Tempo / pitch, from a fader or a knob: its middle is ±0 %, its ends
  −16 % and +16 %. For buttons, ⏫ / ⏬ Tempo up / down in 0.1 % steps and
  🎯 Tempo back to ±0 %. The tempo changes once the knob stops, not at every
  step, so the music does not break up while you turn it;
- 🎚 Music EQ: bass, low mid, presence and treble, each from a knob: its
  middle is 0 dB, its ends −12 and +12 dB, heard at once. Only while the
  music's [🎚 equalizer](06-settings.md#equalizer) is on; otherwise a
  message says to switch it on first. The 🎚 card and an open ⚙ Settings
  follow the knob;
- 📌 Pin the tempo on / off and TSO Equalize the heat tempo on / off,
  the two switches under the tempo fader. TSO does nothing on a
  party list, where 🛋 takes its place, and the pin nothing while TSO
  is on;
- 🎯 Focus playlist 1–8 and 🎯 Focus wishlist 1–4: one button per list
  brings it on screen and makes it the active list. The view widens if that
  playlist is hidden, and more wishlists open if fewer are shown. The player
  build shows four playlists, so there 5–8 do nothing. They have
  [desk keys](#-desk-keys) too;
- 📚 Focus the library brings the library pane on screen and makes it
  the active list;
- 🔄 Browse the list, from an endless knob, and ⬆ / ⬇ Browse up / down,
  for buttons, move the selection in the list in focus, as the arrow
  keys do. Browse the list takes a MIDI knob that sends steps (1, 2, …
  one way and 127, 126, … the other, or 65, 66, … and 63, 62, …); a
  knob with a start and an end cannot browse;
- ▶ Play the selected title plays it, as **Enter** does in that list;
- ➕ Selected title to the playlist and ⭐ Selected title to the
  wishlist put it at the end of the active playlist, or of the wishlist
  focused last (wishlist 1 if none was), as if it were dragged there.
  The list it came from keeps it. A planned draw takes a title only
  onto a slot, so
  there ➕ says so and adds nothing. These have
  [desk keys](#-desk-keys) too;
- ⏹ Stop all pads, ⏹ Stop all music at once, and sixteen cartwall pads: pad *n* is the *n*-th pad of
  the page on screen, as with **Ctrl + *n***.

In the window:

![The controller window with the nanoKONTROL2 profile](img/controller.png)

1. Pick the controller under **Device**. **↻** looks for new ones. Tick
   **Show all HID devices, not only DJ controllers** if yours is not listed.
2. **Presets ▾** holds a ready profile for the Korg nanoKONTROL2. Its
   transport row drives the player, fader 1 is the music volume, fader 2
   the cartwall volume, the knob above fader 1 the tempo and **S1** puts the tempo back to ±0 % (the knobs
   have no push switch). **TRACK ▶** focuses the library, **MARKER ◀ / ▶**
   browse up and down the list in focus, and **S2**, **S3**, **S4** play
   the selected title or send it to the playlist or the wishlist. Its
   knobs have end stops, so none of them is the browse knob. The cartwall
   pads sit on the S, M and R buttons of strips 5–8 and on M1–M4.
3. For any other controller, click **Learn** next to an action and press the
   button, or move the fader, it should answer to. While it waits, the
   button reads **Cancel**: click it again, or **✕**, to stop and keep what
   was bound. **✕** on any other row unbinds that action. The line under the
   table shows the last control you touched.
4. **💾 Save profile…** and **📂 Load profile…** keep a mapping as a file,
   for example to take it to the venue PC.

- A control can do one thing only. When Learn takes a control another action
  had, that action's row reads **⚠ moved to …** with the action that has it
  now. Learn that row again, or leave it empty.
- Learn tells a button from a knob or fader by how it moves. A button action
  takes only a press, so a knob turned while it waits is passed over. The
  volumes and the tempo take only a knob or fader, never a button.
- **Shift + a button**: a controller with a Shift key that is a button of
  its own, like the Xone:K3, can give a button a second action. Click
  **Learn**, hold Shift and press the button: the row reads, for example,
  **Note 15 · ch 15 + Note 55 · ch 15**, and Shift keeps whatever it did
  before. While Shift is held, a button without a Shift action does
  nothing, so a pair is the safe place for **⏹ Stop all music at once**:
  an accidental touch of the bare button cannot stop the hall.
- 🔼 / 🔽 Music volume up / down without a button of their own read
  **on the fader — CC 0 · ch 1** in grey: the 🔊 fader sets the volume
  already. The nanoKONTROL2 preset leaves them that way, and the cartwall's
  🔼 / 🔽 the same under its fader.

While the controller is connected, the status bar carries a green
**🎛 nanoKONTROL2** badge, with the controller's name. A click on it opens the
controller window.

![The controller badge in the status bar](img/controller-badge.png)

The controller is applied as you set it and remembered. When it is unplugged,
the badge goes within a few seconds, and the app looks for it again every few
seconds; plugged back in, it is used again by itself. MIDI works on Windows,
macOS and Linux.

## 🆘 After a crash or a restart

When the app did not shut down cleanly, the next start says so. The crash
log of that session is under **Show Details…**, with the last lines of its
log, so one copy is enough for a bug report. A log that holds only an error
the app did not handle, and no crash, is reported as **Previous session
logged an error**: the app may well have kept running.

The evening is not lost either. If a title was on air when the app went
down, the start asks **Pick up after a crash?** **Yes** cues that title again
on its row, from its start, in playing mode, and greys out the titles the
evening had already played; **No** leaves both. After a restart between two
titles the start asks **▶ Pick up the evening?** on its own: **▶ Pick up**
switches to Playing mode and greys the evening's titles out again,
**Start fresh** leaves the decks as they are and deletes the saved evening.
Both questions name the **⏹ Stop** time you had set, as long as it is still to
come, and **Yes** or **▶ Pick up** sets it again. Nothing starts by itself, since the hall may be in the middle of a
speech: **⏯** plays the cued title. An evening counts as the same one for
four hours after its last title, as in the [📜 played titles](#-played-titles).

## 🪟 The taskbar mini player

On Windows, hover over the app's button in the taskbar: under the window's
thumbnail sit **⏮ ⏯ ⏭**, so you can skip or pause without bringing the
window to the front. They do what the player card's buttons do. **⏯** shows
what a click does, ▶ or ⏸, and the thumbnail's caption is the running title.

## 📜 Played titles

In playing mode the app writes down every title once it has run for 10
seconds, the moment its row greys out, with its start time, artist, dance and
list. Pre-listening while you plan is never logged. **❔ ▸ 📜 Played titles…**
lists the evenings, newest first; a break of more than four hours starts a
new one, so a party past midnight stays one evening.

- Click an evening to see its titles and how long each one ran.
- A 🎛 cartwall pad heard for 10 s or more is logged too, under the list
  *Cartwall*, with the seconds it was heard.
- The list box (**All lists** to begin with) shows one list of the evening
  only.
- **💾 Save as CSV…** saves the evening as a table for Excel, for example
  for a GEMA report: date, start, artist, title, composer, dance, list and
  duration. With one list chosen, only that list is saved, and the file name
  carries it.
- **🗑 Delete evening** removes it from the log after asking.
- A column you drag to a new width keeps it (kept in `play_log_dialog.json`);
  the other columns fit the evening shown, and one long cell no longer sizes
  its whole column.

Next: [Tags](05-tags.md)
