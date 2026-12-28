# 6 · Settings

[Manual index](README.md) · previous: [Tags](05-tags.md)

Open **⚙ Settings** from the bottom of the Playing panel. The changes apply
when you click **OK**. Theme, accent colour, language and the audio backend
are read at start: for those the app asks for a restart.

The tabs, in order: **⚙ General**, **📚 Library**, **📁 Paths**, **🎨 Look**, **🔊 Sound**,
**🎚 Equalizer**, **▶ Player**, **🎛 Cartwall**, **🔈 Announcements**, **⚗ Analysis**, **🗄 Database**, **🎛 Playsets** and **📦 Venue
pack**. The full app adds **🎵 Checks**, the thresholds of its music check;
the player hides it. Opened again, the settings come back on the tab they
were closed on, until the app is closed.

The tabs stand as a list on the left; a click opens one.

**🔎 Find a setting…** above the list finds a setting by its text, on any
tab: it opens that tab and marks the row dark yellow. ▸ Advanced unfolds as
soon as a match sits behind it. Every other match, on every tab, is marked light
yellow while the text stands in the field. **Enter** goes to the next match,
**Esc** empties the field and takes the marks away. While it has matches, the list keeps only the tabs that
hold one, each with their number; a click goes to the tab's first.

A setting that differs from what the app ships with shows its text in blue,
so a changed value stands out without
opening every tab; the note at the bottom left says so. Its tooltip ends
with the default, *Default: 10 %* for instance. A **↺ Reset to defaults** turns
the values it puts back to the normal colour again.

When the settings cannot be written (the settings folder is read-only or the
disk is full), the status bar says *⚠️ The settings could not be saved* every
time, and the first time in a session a box says so too and names the file.
The changes still apply until the app is closed.

## General

The **⚙ General** tab.

| Setting | Does |
|---|---|
| **App mode** | Which side of the app is shown: *Both*, *Planner only* or *Player only*. Switching back brings everything back. A deck that still shows a planned grid becomes its running order under *Player only*: the same songs in the same order, the rounds as ─── strips, without slots. Switching back does not bring the grid back. The player build has no such row. |
| **📱 Phone remote** | **📱 Start Server** starts the phone remote and opens its window on top of the settings. While it runs, the button reads **📱 Stop Server**. See [chapter 4](04-playing.md#-the-phone-remote). |
| **🎛 Controller** | **🎛 Set up…** opens the window for a USB MIDI or HID controller. See [chapter 4](04-playing.md#-a-hardware-controller). **⌨ Keys…** puts the same actions on keys and holds the cartwall's keys too, see [chapter 4](04-playing.md#-desk-keys). |
| **🐞 Send error reports** | Only in builds that can send them. When the app hits an error, it sends the technical details to the developer: the error, the last log lines, the system and the app version. Never your music or playlists. Off by default. |
| **🐞 Bugs & ideas** | Not a setting: ❔ ▸ ℹ About links to a new GitHub issue for a bug or a feature you would like, and gives a mail address for those without a GitHub account. |
| **🔔 Check for new versions** | Once per start, ask GitHub (api.github.com) whether a newer release is out, and announce it once with a link to its download page. The request carries nothing about you or your music; GitHub sees the IP address it comes from. Nothing is downloaded or installed unless you ask: on a Windows player installed with its setup, a Linux player in a folder you may write to, or a Mac player (Apple silicon) in an Applications folder you may write to, the notice also offers **Download and install**. The download comes from the release on github.com and is checked against the SHA-256 GitHub lists for it; after your OK the app closes as it does on ✕, the new version is put in place, and it starts. On a Mac, macOS asks again for access to your music folders, as after any new version; if it blocks the start, System Settings opens at Privacy & Security, where **Open Anyway** lets it start. Off by default; the first start asks. Applies from the next start. ❔ ▸ ℹ About ▸ **🔔 Check for updates** asks right away, also with this setting off. |

## Library

The **📚 Library** tab: the folders the library reads, and what a
double-click on a title does in it.

![Settings, Library tab](img/settings-library.png)

The **Favorites library** is scanned on every start and fills 📚 the
library, see [chapter 1](01-getting-started.md#point-the-app-at-your-music).
The **Whole music repository** holds everything else you own.
**🔄 Scan repository for new titles** reads the tags of its new and
changed files in the background, so 🌐 Whole library knows every title.

**Excluded folders**, one per line (or picked with **Add…**), keep a folder
and everything below it out of the library: ⭐ Favorites and 🌐 Whole
library leave those titles out of the list, the search and the
suggestions. Nothing on disk changes. A change takes effect with the next
start, and the app offers to restart.

**📂 Double-click on a title in 📚 the library**: What a double-click does in 📚 the library and the 🏆 Tournaments lists while planning: **Nothing** (the default; ▶ plays the title), **Open external player** (the program your system plays music with, on a Mac Music; then also for a deck row while planning and in the dialogs) or **Edit tags** (the [🏷 Tags editor](05-tags.md#opening-the-editor), opened on the field of the column you double-clicked; you choose there what Save writes into the file). While planning, a double-click on a deck row plays the title in the mini player unless *Open external player* is chosen. Right-click offers all of it either way, and in Playing mode a double-click always plays or cues the title.

## Paths

The **📁 Paths** tab.

![Settings, Paths tab](img/settings-paths.png)

The music folders sit on [📚 Library](#library); the others are described in
[chapter 1](01-getting-started.md#point-the-app-at-your-music). Among them
sits the **Playlist file format**: *UTF-8 (.m3u)*, *UTF-8 with BOM (.m3u)* or
*UTF-8 (.m3u8)*, see
[chapter 3](03-playlists.md#the-playlist-file-format).

**🏅 Background: entrance & awards** gathers the music for the couples'
entrance and the award ceremony into a library category of its own. A
title joins it when one of the words, comma-separated, is in its file or
folder name, its title or its comment: out of the box *Einmarsch,
Siegerehrung, Entrance, Award, Ceremony*. Upper or lower case does not
matter, and a part of a word is enough: *Award* also finds *(Background
Award)*. Every title in the folders listed under it, one per line, joins
too. These titles show under 🏅 in the library's category filter and are
kept out of generated playlists. The category wins over a 🎶 background
folder.

## Look

The **🎨 Look** tab.

![Settings, Look tab](img/settings-look.png)

- **🎨 Theme**: a list of every look, each with a picture of the main window
  in it beside the list.
  - **Standard**: the classic *Light*, the default, and *Dark* for a dim hall. They keep the emoji on the
    buttons and take the accent colour below.
  - **Platform looks**: Windows 11, macOS and Linux GNOME, each light and
    dark. Every look can be picked on every system.
  - **Desk looks**: *Console*, *Carbon*, *Neon* and *Studio*, dark like a
    mixing desk.
  - **Modern looks**: *Graphite*, *Midnight*, *Aurora*, *Paper* and two
    high-contrast looks, picked for readability first.

  A look restyles the buttons, fields, tabs and menus, brings its own font and
  accent colour, and swaps the button emoji for drawn icons. Warnings stay red
  in every theme.
  - **Own looks**: looks you make yourself, kept on this computer.
    **＋ New look…** copies the selected look (*Light* and *Dark* start from
    *Paper* and *Graphite*) and opens the editor: every colour, the corners, the
    button, tab and focus style and the font, with a live preview beside them.
    Text that reads too faintly against its ground is listed as a warning.
    **✎ Edit…** and **🗑 Delete** change or remove an own look, **Export…**
    saves one as a `.json` file and **Import…** adds one someone passed on.
    These buttons save at once. Changing the look the app runs in offers a
    restart when you close the settings with OK.
- **🔠 Text size**: every text in the app, menus and tables included, at
  90 %, 100 % (the default), 105, 110, 115, 130 or 150 %. At 90 % the text
  shrinks and the buttons keep their size; above 115 % the buttons grow with
  it. Read when the app starts, like the theme.
- **📐 Screen**: *Auto* (the default), *Normal* or *Compact*. Compact is the
  shape for a 12-13″ laptop: an empty wishlist starts folded, the library
  keeps room for six rows, the decks start on the 🗜 compact header view
  until you pick one yourself, and the song rows sit lower. *Auto* picks
  Compact when the screen leaves less than 800 pixels of height, e.g.
  1366 × 768 or a 1080p screen at 150 %. *Auto* decides again when the window moves to a
  screen of another size; only the wishlist folding is decided at start.
  A change here offers a restart.
- **🎚 Accent colour**: the blue of the buttons, sliders and the player panel,
  for *Light* and *Dark*.
  **↺ Default blue** resets it. Colours that mean something, such as red
  warnings, keep their hue.
- **🌐 Language**: English, Deutsch, Español, Nederlands or Русский. Track
  names and anything read from your files stay as they are.
- **Keep the German dance and round names on a screen in another language**:
  *Langsamer Walzer*, *Vorrunde*, *Eintanzen* instead of *Slow Waltz*,
  *Round 1*, *Practice*. The presenter screen and the recorded announcements
  are then German too, and the tempo rules are named TSO instead of WDSF CR.

Theme, accent colour and language take effect after a restart.

- **⛶ Fullscreen clock**: the clock in the status bar while the window is in
  [fullscreen](01-getting-started.md#-fullscreen): **Date and time** (the
  default), **Only the time** (20:45:12) or **Off**, for no clock at all. It
  changes within a second of saving.
- **↺ Reset window layout** (bottom right): puts every divider back where it
  was on the first start, so the player panel, the playlist columns, the
  wishlists and the 🎛 cartwall get their first width again. The window size,
  the number of playlists and folded lists stay as they are. It happens as
  soon as you say yes; *Cancel* does not undo it.
- **🖥 Presenter screen**: the colours of the
  [presenter](04-playing.md#-presenter). *Default* is the black hall display.
  *Light* is cream paper with warm brown type, for a lit room. An open
  presenter changes as soon as you save.

## Sound

The **🔊 Sound** tab: the engine and what reaches the PA, set once for a
venue. It opens with the [🔈 Outputs](#-outputs), the part that changes
with the venue; the audio backend, set once, comes last before ⏩ Tempo.

| Setting | Does |
|---|---|
| **🔊 Equalize volume** | On by default. Levels the loudness between titles; it needs the loudness analysis (⚙ Settings ▸ ⚗ Analysis). It also keeps every title's true peak at −1 dBTP or below: a quiet title that would clip when raised is raised less, and one mastered over the ceiling comes down. A title measured by an older version is measured again in the background. 🎶 Background pads of the cartwall are levelled the same way, so the pause music does not jump against the title before it; jingles keep their own level. One switch for every list and every play set. |
| **📊 Equalize volume to** | The loudness 🔊 Equalize volume brings every title to: −14 LUFS (the streaming level, the default), −12, −10 or −9 LUFS. Most dance tracks are louder than −14 and are turned down to it. If the evening is too quiet with the amplifier at its top, pick a louder target: the loud titles are turned down less. A quiet title is never lifted past −1 dB under full scale. Takes effect from the next title. Shown only while 🔊 Equalize volume is on. |
| **🔇 Release the sound card between titles** | An onboard sound card puts a hiss on the PA while an app holds it open. This hands the device back after a few seconds of silence. The price is a soft click when the next title starts, so switch it on only if you hear the hiss. |
| **🔕 Mute system sounds while the evening runs** | No error ding or notification chime over the speakers. The system sounds come back when you close the app. |
| **🔊 Audio backend** | The engine every title is played through. On Windows: *FFmpeg* (the default) or *Windows Media Foundation*. Only change it when a title won't play or a tempo change leaves a gap. Takes effect after a restart. |
| **⏩ Tempo** | How the music keeps its pitch when the tempo fader moves, for every title. *Qt (standard)* (the default) is Qt's own stretch; every tempo change leaves a short gap. Where the app makes the tempo itself (with the 🎚 equalizer on, and on a channel pair such as "Out 3/4"), Signalsmith stands in, the same stretch. *Signalsmith* lets the app make the tempo of every title, light on the CPU, a change without a gap. *Rubber Band* keeps drum hits crisper but costs clearly more CPU; it runs inside ffmpeg and is greyed when this ffmpeg has none. |

### 🔈 Outputs

Where each part of the evening is heard. Every output the operating system
lists can be picked, on Windows, macOS and Linux.

![Settings, Sound tab with the outputs](img/settings-sound.png)

| Output | Plays |
|---|---|
| **🎵 Music** | The titles. *System default (follows the OS)* goes wherever Windows sends its sound. |
| **🎧 Pre-listen** | ▶ in the 📚 Library and the 🏆 Tournaments pane, with a mini player of its own, while the music runs on. See [chapter 4](04-playing.md#-pre-listening-on-headphones). |
| **🎛 Cartwall** | The pads. |
| **🔈 Announcements** | The spoken calls. |

- Every output except the music starts on **Same as the music**. *System
  default* pins one to the default while the music plays elsewhere.
- On a sound card with several outputs, each pair the system shows as a
  device of its own ("Out 3/4" next to "Out 1/2") can take a source of its
  own. A card Windows lists as *one* multichannel device offers
  "<card> — Out 3/4" for every source, the music included. On such a channel
  pair the app makes the tempo itself (see ⏩ Tempo
  above), so the pitch stays; it costs a little more CPU.
- A card that is not plugged in plays on the system default, with one
  message, and the sound goes back to the card when it is back. When the
  music's card is pulled out while a title plays, the music stops and a
  message says so; ▶ then plays on the system default. The
  pre-listen is the exception when that default is the music's output: it is
  refused, so nothing meant for the headphones reaches the PA. With one
  output only, there is no other to choose, and the pre-listen plays there.
- Windows sometimes gives a replugged card a new number, so
  `2- ESI Audio Device` comes back as `3- ESI Audio Device`. The app then
  finds the card again by its name, as long as only one plugged-in card
  has it.
- While the card chosen for the 🎵 music is plugged in, the status bar
  shows its name. A click on it opens this tab.
- A change of an output is kept and applied at once, without a restart and
  without OK (see the profiles below).

#### 🎧 Audio profiles

A profile is a saved set of the outputs above. Two always exist and cannot
be deleted:

- **Main**, the hall: the music on the PA, the pre-listen on the headphones.
- **Rehearsal**, for preparing the evening: everything on the headphones,
  and the hall hears nothing of it.

**💾 Save as…** stores the outputs as shown under a new name, a hall profile
of your own. **🗑 Delete** drops one of yours, after asking, and Main takes
over with its outputs; for Main and Rehearsal it is greyed. The **Profile**
box switches. Changing an output edits the profile shown. An edit, a
**Save as…** and a **Delete** are kept and applied at once, so a Cancel or a
crash cannot lose a device you set up; picking another profile waits for OK.
A settings file without an active profile opens on Main.

The status bar shows the active profile: **🔊** for a hall profile, **🎧**
for Rehearsal. A click on it opens the list of profiles, no trip through
⚙ Settings; with two, the other one already sits under the pointer, so two
clicks switch. At the foot of the list sits the red
[**⏹ Stop all music**](04-playing.md#-stop-all-silence-at-once).

The active profile is kept across a restart, Rehearsal included. So that a
forgotten Rehearsal cannot silence the hall:

- 🚦 Ready? turns the sound outputs red while it is on.
- Starting to play shows a red message naming it.

## Equalizer

The **🎚 Equalizer** tab: one tab each for 🎵 the music, 🔈 the voice (the
announcements) and 🎧 the pre-listen. Switch it on, pick a preset or move the five bands (low cut, bass, low mid, presence, treble). The low cut takes away everything below the frequency picked in its list: *Off*, 30, 60, 80, 100 or 150 Hz (100 Hz on the voice tab, 30 Hz on the others). A band switched off is greyed. A double-click on a band's slider sets it back to 0 dB; a double-click on its readout lets you type the value. *Bypass* compares with and without (switching the EQ off clears it), *Advanced* opens each band's frequency and width. A boost is heard at its full strength; only the peaks that would clip are held back, so the rest of the music stays as loud as before. 💾 keeps the four gains as a preset of your own, offered on every tab; 🗑 deletes the own preset shown. Only with the FFmpeg backend. Switching the music's EQ on asks once, because the app then makes the tempo itself (see ⏩ Tempo on the [🔊 Sound](#sound) tab). Everything is heard at once; going on or off leaves a short gap. The same panels open from the player's [🎚](04-playing.md#the-player-card).

![Settings, Equalizer tab](img/settings-equalizer.png)

## Player

The **▶ Player** tab: how the player behaves and its card.

| Setting | Does |
|---|---|
| **▶️ Double-click starts the title** | Off by default. On, a double-click on a deck row plays the title at once, what a party wants. Off, it only cues it (loaded, shown, silent) and ⏯ starts it, what a heat wants. One switch for every list and every play set. |
| **↩ Remember where a title stopped** | Off by default. On, a title you left starts again at that spot, coming up over a second instead of at full level (a Paso Doble starts abruptly). The row shows **↩ mm:ss**, in a deck, a party list or a wishlist. The marks are forgotten when the app closes, and when you switch this off. A title heard for less than 10 s, or stopped in its last 10 s, gets no mark: there is nothing to come back to. |
| **🔁 Start again at the end** | On by default. After the last title of a list the first one follows, so a party plays on with nobody at the desk. The 🏁 end of a round is untouched: it still waits for you. Needs ⏭ auto-advance, and is greyed out while 🗑 *Remove played titles* is on. |
| **🗑 Remove played titles from the list** | Off by default. On, a title that ran to its end leaves its list: a party list or a wishlist loses the row, a deck's slot is emptied. A title you skip with ⏭, fade out with 🔉↓ or end with the ⏸ break button stays, and so does one repeating under 🔁. ↶ Undo brings a title back. |
| **🎧 Preview player** | A mini player (seek, skip, volume) floats over the deck when you click a ▶ in a row. |
| **🖼 Show artwork** | A cover next to the title on the player card. It uses the playlist's own image (`#EXTIMG`), a cover file in the folder, or the art in the MP3. |
| **〰 Show waveform** | The title's [waveform](04-playing.md#-the-waveform) on the player card in place of the seek bar. |
| **〰 The waveform shows** | **Average level**, the default: how loud each stretch is on the whole. **Loudest moments**: the highest peak in each stretch. |
| **➕ − / + buttons beside the volume and tempo sliders** | On by default. A − and a + beside the player's and the cartwall's volume slider: 2 % a click, and held they glide. Double-click the % readout to type a level. With the slider at 100 %, each click on + gives back 1 dB of what 🔊 Equalize volume turned the title down, up to its own level; on the cartwall, of every 🎶 background pad playing. The − / + beside the tempo fader (0.1 % a click) come and go with them. |
| **⏱ Titles over an hour read** | How the player and the mini player show a title longer than 59 minutes, such as a long mix: **1:04:00 (hours)**, the default, or **64:00 (minutes)**. |
| **▶ Player position** | Where the player card stands: *beside the playlists*, at the head of the Playing panel, or *above the playlists*, as one wide strip over the decks. |

### ▸ Advanced: duck, fades and celebration

Folded away under the voice rows: most evenings run on the defaults. A
click on **▸ Advanced: duck, fades and celebration** opens three boxes:
**🔉 Duck and mute**, **🌅 Fading titles in and out** and
[🥇 Celebration](#-celebration-the-music-plays-on).

**🔉 Duck and mute**

| Setting | Does |
|---|---|
| **🔉 Duck to** | How far 🔊 Duck pulls everything down on the player card, the mini player and the presenter screen: 10 % by default (about −20 dB), 0 % (silence) to 90 %. A change reaches a duck that is on right now. |
| **🔈 Duck under a voice or pad over … back up over** | How fast the music gets out of the way when the announcer speaks or a 🎛 cartwall pad plays, and how fast it comes back after: 2 s down and 2 s up by default, 0.1 to 5 s each. The 🔉 Duck button has its own, shorter fade, see 🔇 below. |
| **🔇 Fade the duck and mute buttons over** | 0.3 s by default, up to 2 s; 0 switches at once. How long the player's 🔊 duck and mute steps and the cartwall's 🔊 take to go down and to come back. |

**🌅 Fading titles in and out**

| Setting | Does |
|---|---|
| **🌅 Fade each title in over** | Off by default. The main player starts every title at silence and brings it up over 0.5 to 10 s of music. A title that a 🔀 crossfade brings in keeps its own ramp. Couples start on the first downbeat, so leave it off for a competition. |
| **↩ Fade in at a time marker over** | 2 s by default. A title picked up at its ↩ time marker comes up over 0.5 to 10 s of music instead of starting at full level. *off* leaves it to 🌅 above. A Paso Doble always starts abruptly at its marker, whatever 🌅 says: the couples stand and go on the beat. |
| **🔉↓ 🛑 Fading out by button takes** | How long 🔉↓ Fade out now, 🛑 Fade out and hold, a ⏹ stop at a time and the fade before quitting take, up to 10 s. Out of the box *as the list's fade-out*. The fade at the end of the play length always keeps the list's own fade-out time. |
| **✂️ Fade a title that ends abruptly over** | 3 s by default, 0.5 to 5 s, or *off*. A title whose file stops in full sound, cut off with no decay, is taken down over this long, so the hall hears a fade instead of a cut. A title that ends on its own decay, like a gong, is left alone. |
| **⏩ Start each title this far in** | Off by default. The main player skips the first 1 to 30 s of every title, and those seconds don't count against the play length. A title picked up at its ↩ mark starts there instead, and a silent intro is still skipped on top. |

### 🥇 Celebration: the music plays on

The third box of ▸ Advanced, see above. After the play
length has faded a title out, it can come back up as background while the
couples celebrate: the **🥇 Celebration** switch of the
[Playing panel](04-playing.md) turns that on for a list, and for the
finals of the 🏆 set [⚙ Settings ▸ 🎛 Playsets](#play-sets) does. These five
numbers say how it sounds:

| Setting | Does |
|---|---|
| **Level** | How loud it comes back, in % of the music's level: 50 % by default, at least 5 %. |
| **Dip to** | How low the play-length fade takes it first: 5 % by default, 0 % all the way down, at most the level it comes back at. |
| **Down over** | How long it takes to go down at its end, by 🔉↓ or before the next dance of the final starts: 3.0 s by default. |
| **Hold** | How long it stays at its dip: 3.0 s by default, 0 s comes up at once. |
| **Up over** | How long it takes to come back up: 3.0 s by default. |

The three times run up to 10 s.

**↺ Reset to defaults**, at the bottom right of the tab, puts these numbers,
the duck and fade times above and ⏩ start each title this far in back on what
the app ships with, after asking, and puts the player back beside the
playlists. The audio backend and the outputs stay as they are.

## Cartwall

The **🎛 Cartwall** tab holds what every pad of the
[🎛 cartwall](04-playing.md#-the-cartwall) follows unless it was given its
own. *Planner only* mode hides it.

![Settings, Cartwall tab](img/settings-cartwall.png)

**🎛 All pads**

| Setting | Does |
|---|---|
| **🔈 While a pad plays, the main music ducks to** | How loud the music stays while a cartwall pad that pulls the music down plays: 10 % by default (about −20 dB, so a fanfare cuts through), 0 % (silence) to 90 %. Like 🔉 Duck to on the ▶ Player tab, it is a share of the music's volume, not of its loudness; the dialog shows the dB next to it. |
| **🔈 While a pad pulling the other pads down plays, they duck to** | How loud a title running on another pad stays while a pad set to **🔈 Pull the other pads down** plays, as a share of that pad's own volume: 10 % by default (about −20 dB), 0 % (silence) to 90 %. It comes back to its volume when the pad is over. Apart from the music duck above. |
| **🔁 At a pad's loop point** | How a pad on 🔁 endless repeat goes round again at the end of its file: **Crossover** (the default; the next round starts on a second voice shortly before the end, the old round fades out while the new one fades in), **Fade out and restart** (the pad fades itself out, then starts again at full level) or **Hard stop and restart** (it jumps straight back). Every round starts where the music does, past a longer silence at the top of the file. |
| **🔁 …blend or dip over** | How long the crossover, or the dip before the restart, lasts, counted back from the end of the file and never more than a third of it: 3.0 s for the crossover, 1.0 s for the fade-out, 0 s to 15 s. 0 s restarts at once. Switching the mode puts in that mode's default unless you had set your own. **Own crossover** in a pad's **Settings…** overrides it for that pad. |
| **⏱ Tapped again or ⏹ — fade the pad out over** | How long a pad takes to let go when it is clicked again or ⏹ Stop all fades the wall: 1.0 s by default, 0 s (it stops at once) up to 8 s. A 🎶 Background pad follows it too. **Own fade-out** in a pad's **Settings…** overrides it for that pad. |
| **🖌 Default wall colour** | The colour of every pad left on 🎨 Colour ▸ **Wall default**: white by default. A pad given a colour of its own keeps it. |

**🎶 Pads set to 🎶 Background**, in the order a background pad meets them:

| Setting | Does |
|---|---|
| **🔉 Ticking 🎶 Background sets the pad's volume to** | The bed volume a pad gets when you tick 🎶 Background in its settings, or Ctrl+click a full-volume one into the queue: 50 % by default, as a bed at full volume is as loud as the dance music it fills in for. Only the tick sets it; a bed opened again keeps its own level. |
| **▶ When fired — fade the pad in over** | How long the pad takes to come up from silence when it is fired: 0.2 s by default. 0 s starts it at full volume. |
| **🎵 When the main player starts a title** | What the pad does once the music starts: **Mute and keep playing** (the default; it runs on silently and fades back in when the music stops) or **Pause** (it holds where it was and carries on from there when the music stops). |
| **🌙 …fading the pad out over** | How fast it gets out of the way when a title starts: 0.5 s by default. A pad set to **Pause** fades out too, then holds. There is never a wait here, so the bed does not play over the title's first notes. |
| **🎚 Start the main player's title while the background is still fading out** | Off by default: the title waits until the pad has faded out completely and then starts into silence. The wait is the fade-out time above, or less when the bed is already going down. On, the title starts at once and plays over the fade-out. |
| **⏳ When the main player stops — wait** | How long the music has to stay stopped before the pad comes back: 0.3 s by default. The deck stops for a moment between two titles; the wait keeps the bed from swelling up in every such gap and dipping again a moment later. A title that starts during the wait keeps the bed down. 0 s brings it back the moment the music stops, gaps included; much longer than the default feels as if the bed lags behind. |
| **🌅 …then fade the pad back in over** | How long it then takes to come back to full volume: 2.0 s by default. |
| **🐂 Keep the pad down while a Paso Doble waits to start** | On by default. With *Start after* set for the 🐂 Paso Doble, the deck stands still between the call and the first bar while the couples walk on; the pad stays down through that wait, as if the music already played. It also stays down in the pause before a Paso Doble. Off, it comes back in the wait like after any other title. |

Every other time on this tab runs from 0 s to 8 s in steps of 0.1 s; 0 s
means straight away, without a fade.

The fade-out and the colour belong to the wall rather than to the PC, so a
cartwall carried to another PC in a [venue pack](#venue-pack) brings them
along.

## Announcements

The **🔈 Announcements** tab: the voice that calls the dance, and how it
calls it.

| Setting | Does |
|---|---|
| **🎙 Announcement voice** | Who reads [🔈 Announce next dance](04-playing.md#-announce-next-dance): *Female*, *Male* or *Mixed* (the default), which alternates the two. **…with heat** adds the heat number, off by default. **🔈 Test** speaks a sample in the voice shown, before you click OK. |
| **📣 Say "Next dance" before the dance** | Off by default: the pause call names just the dance, "Rumba". On, it says "Nächster Tanz: Rumba" (German calls), "Next dance: Rumba" (English). |
| **🔢 Only the heat** | Off by default. On, every call says just the heat, "Gruppe 1", never the dance, for a practice evening: the pause call, the start call and the Paso Doble call. **…with heat** and **📣 Say "Next dance"** are greyed meanwhile. Where there is no heat to say, the dance is called as usual. |
| **🗣 Dance is named** | Where the call sits when a title names its dance as it starts, with no pause: **over the first bars** (the default; the music is ducked under the voice) or **before the music starts** (the music follows the call). The ▶ Playing panel names it in short: *over the music* or *before the music*. |

## Analysis

The **⚗ Analysis** tab collects every analysis. It only *reads* your files.
Everything is cached, so a second run only does what is new.

![Settings, Analysis tab](img/settings-analysis.png)

The player needs three of them:

- **📊 Analyze loudness (R128)**: for *Equalize volume*.
- **🐂 Analyze PD highlights**: for the Paso Doble stop.
- **🔇 Probe silences**: for skipping silence at the start and end.

**📝 Analyze lyrics…** transcribes the lyrics of every
title with Whisper, about 40 s a title; transcribed titles are skipped, and a
cancelled run keeps what it has. The first run asks before it downloads the
Whisper model (about 465 MB). It feeds **📝 Show lyrics…** (Ctrl+L) on a
deck's title. Run from the full app, the tab lists more analyses; the player
build shows only these.

**🧱 Build ALL caches…** runs every analysis in turn, for a library you
choose. It can be cancelled. The bar names the step it is on ("step 2 of
6: loudness"), and before each step it counts through the tracks while it
checks what is already built.

Under the button a table shows how far each analysis has got, one column per
library: 🔗 fingerprints, 📊 loudness, 🔇 silences, 🐂 PD highlights and
📝 lyrics. A count that is still short is amber.

## Database

The **🗄 Database** tab holds what the app keeps of your own and the
database itself, in three boxes. You rarely need it.

### 💾 Daily backup

The hand-set PD marks, the kid flags, the tag edits made in the app and the log of
[played titles](04-playing.md#-played-titles) are the only data no analysis
can find again, so the app backs them up by itself: on the first
start of each day it writes a small file to the `backups` folder next to its
database, brings it up to date when the app closes, and keeps the last seven.
**Backup folder** sends them elsewhere instead, for example a Dropbox folder,
so they live off this PC; each PC writes into a subfolder named after it.
**♻ Restore user data backup…** merges one
of them back in; it takes effect after a restart.

### 🔀 Between PCs

**🔀 Merge another database…** brings in what another PC has, a Mac for
example. It first shows that database: its size and, per table, the columns
and rows. Then you tick what comes in: the analysis (loudness, silences, PD
highlights and the other measurements), PD highlights and kid flags set by
hand, tag edits, and the play log. A part the other database has nothing of
cannot be ticked. Titles are matched by the music itself, not by their path,
so the music may sit in other folders there.

What this PC measured itself is kept. Where both databases hold a different
value of your own, a PD mark or kid flag set by hand or an edited tag, the app
asks, like Windows does when a copied file already exists: take the other
database's value or keep this PC's, and tick **Do this for the next …** to
answer all the rest of that kind at once. **Cancel** stops the merge and
writes nothing. Before it replaces anything, the app writes a user data
backup. Merged plays keep the other PC's file paths. The app shows the new
rows after a restart, which it offers.

**📤 Export database…** writes the whole database to one file, by default
`dancesport-<PC name>-<date>.db` in your home folder: put it in Dropbox or on
a stick, and 🔀 Merge another database… on the other PC reads it. The app keeps running while it
is written.

**📤 Export / 📥 Import manual PD marks** carries the highlights you marked by
hand to another PC.

### 🧹 Upkeep

**🧹 Clean up database…** removes cached rows for files that no longer exist
and compacts the database. It refuses to run when the music drive looks
unmounted, so the analysis can't be wiped by accident.

**🗑 Reset database…** empties chosen parts of the database and restarts the
app. A dialog asks which, with nothing ticked: **🏷 Tags read from the music
files** (the next library scan reads them again, minutes), **🎚 Audio
analysis** (⚗ Analysis builds it again, hours) and **✋ My own data** (tag
edits, hand-set PD marks, the 📜 play log). Your own data is backed up first
whatever you pick, so **♻ Restore user data backup…** brings it back.

The copy taken before a reset, before a restore, or before a merge replaces
anything, is a file of its own: `user-data-before-reset-<time>.db`,
`user-data-before-restore-<time>.db` or `user-data-before-merge-<time>.db` in the backup folder. A quit on the same
day does not overwrite it, and the seven-day rotation leaves it alone; the
newest five of each kind are kept.
## Play sets

The **🎛 Playsets** tab sets what the **🏆 Tournament set**, **🎉 Party
set** and **🏃 Training set** buttons of the Playing panel apply (see
[chapter 4](04-playing.md#play-sets)).

![Settings, Playsets tab](img/settings-play-sets.png)

A list that stands on a set follows it when you change the set here: every
value it still has from the set takes the new one, and a value you changed by
hand on the list stays. The decks follow the 🏆 set, the 🤸 Party panel the 🎉 set.

The tick **One button for all sets, named for the one that is on** is on by
default; unticked, the Playing panel shows a button per set. **↺ Reset to
defaults**, at the bottom right of the tab, puts every set back on the values
the app ships with, after asking. The ▶ Player and 🎛 Cartwall tabs
have the same button for their own numbers.

The three sets share one place: a tab each, under the tick. A set that
holds a value off its default shows its tab in blue, so a change on a
set out of sight still stands out. 🔎 Find a setting opens the set of a match.

On each set's tab:

- **Play length**: pick one, type `m:ss` or seconds, or choose *full*.
- **Fade-out**, in half-second steps, and **within the length**: ticked, the
  fade ends at the play length; unticked, it comes after it. The 🏆 set's
  per-dance lengths follow it too. Out of the box the 🏆 set fades after the
  length, the 🎉 set within it.
- **🔀 Crossfade**: a switch, and 0.5 to 10 s in half-second steps, with the
  same curve button (equal power, linear or S-curve) and picture as on the
  Playing panel. Off in every set out of the box, at 4 s with equal power
  once switched on.
- **Pause between songs** (the 🏃 set only): how long the pause lasts, 25 s
  out of the box.
- **⏭ Auto-advance**, **⏸ No pause between songs**, **🔈 Announce next
  dance**, **❓ Ask before a double-click stops the title** and
  **🎚 WDSF CR pitch to the heat tempo**. The 🎉 set has **🛋 Relaxed: hold
  each dance to its top tempo** in its place, off out of the box.

Every set also carries the 🐂 Paso Doble: **stop after highlight** (and which
one) and **Start after**, in half seconds. Out of the box the tournament set stops
after the 2nd highlight, unless a round has its own pick (a final in full,
for example), and Start after is at 0 s. The party set stops after the 2nd highlight
and waits 1 s, so the couples can take their position; the training set
does the same and waits 2 s.

**🥇 Final: the music plays on** belongs to the tournament set. After the
play length has faded a title of the final out, it comes back up as
background while the couples celebrate, until 🔉↓ fades it, the next
title starts or the file ends. Between two dances of the final it plays
in place of the ⏸ pause music. A round is the final when it is named
*Finale*, *Final* or *Endrunde*.

The box holds one choice, **Off / After the last dance of the final /
After every dance of the final**, off by default. It applies to a list on
the 🏆 set whose **🥇 Celebration** switch on the Playing panel nobody has
clicked; a click on the switch wins, on or off. How loud it comes back,
how low it dips and the times are in
[⚙ Settings ▸ ▶ Player ▸ Advanced ▸ 🥇 Celebration](06-settings.md#-celebration-the-music-plays-on).

**💃 Per dance**, below the three sets, lists every dance: the tournament
dances first, then, under *🎉 Party dances*, the ones only a party plays.
Pick a dance and its values show to the right of the list. Beside each dance
the list names, in blue, what differs from the default, e.g. *Final 2:00* or
*🛋 T46*; a dance on its defaults stays plain. Each row's tooltip says what
it does.

Under **🏆 Tournament set** (the tournament dances only):

- **⏱ Length**: leave a dance on *— the set's length*, pick *full* or a
  step, or type `m:ss`. A dance with its own length is cut there while a
  list plays the 🏆 set's length, unless it runs on ⏭ Auto with no pause. Out of
  the box: 1:30 for the Waltz, Viennese Waltz, Quickstep and Jive, 1:37 for
  the Tango, Slow Foxtrot, Samba, Cha-Cha-Cha and Rumba, and the Paso Doble
  in *full*.
- **Paso Doble**: *full*, or *after highlight 1* or *2*. A timed cut
  would end it in the middle of a phrase, so there is nothing else, and a
  3rd highlight comes so late that it reads as *full*. A highlight ticks
  **🐂 Paso Doble: stop after highlight** of the tournament set and sets
  which one; *full* unticks it. Ticking the box moves this pick along.
  Its round rows have their own pick: on *— the dance's length* it runs as
  set here; *full* or a highlight overrides that in this kind of round, so a
  final can run in full and a first round stop after the 2nd highlight.
  Like a round's length, it counts only while the list plays the 🏆 set's
  length.
- **The four rounds**, the first round, the intermediate rounds (one
  setting for all of them), the semi-final and the final: a dance can run a
  different length in that kind of round, every heat of it alike. A dance
  left on *— the dance's length* plays its length from above, and out of the
  box every one is left that way. Where a round has its own length, the
  Playing panel names the round under the digits, e.g. *Viennese Waltz,
  Final — its own length*. A list without rounds, such as a party list, only
  uses the per-dance lengths.
- **🎚 Pitch to**: the tempo the WDSF CR button pitches a heat of this dance
  to. *Middle of the round* puts the whole round on one tempo, where most of
  its titles already are; no title moves more than one bar per minute.
  *Lower*, *Middle* or *Upper* is a fixed tempo within the WDSF CR range.
  This is worth setting for the slow dances, where one bar per minute is a
  much bigger pitch change. With the German dance and round names kept
  (⚙ Settings → Language), and on a German screen, these read TSO instead
  of WDSF CR.

Under **🎉 Party set** (every dance the app knows):

- **🛋 Top tempo**: what the
  [🛋 Relaxed button](04-playing.md#the-player-card) holds the dance to at a
  party, in whole tempo steps: a title recorded faster is slowed down to it,
  a slower one is left alone, and *No limit* leaves the dance as recorded.
  Out of the box the Jive has T41, the Quickstep T50, the Viennese Waltz T58
  and the Discofox T30; every other dance has no limit.

## Venue pack

The **📦 Venue pack** takes the whole desk to another PC in one file: the
settings, every deck and wishlist, the 🎛 cartwall with its pads and keys,
the 📝 notes and your own 🖥 presenter themes, each with its picture. The
themes join those on the other PC, they replace none of them. If you want,
the music they use goes in too. An empty
notes sheet stays at home, so it cannot wipe the notes on the other PC.

- **📦 Export venue pack…** writes the file. A progress window shows how far
  it is and can cancel it. The suggested name is `venue-<date>.dpvenue`, or
  `venue-<date>-with-music.dpvenue` when the music goes in.
- **📥 Import venue pack…** on the other PC loads it. It first asks what the
  pack should replace on this PC: **⚙ Settings**, **🎼 Decks and playlists**,
  **🎛 Cartwall — pads and keys** and **📝 Notes**, all ticked. It takes over what you
  keep ticked at the next start; what it replaces is kept in
  a `before-venue-import` folder next to them. Music in the pack is unpacked
  into a folder you pick, and every deck and pad is pointed at it.

Folder settings, such as the library, playlist and save-as folders, the
presenter screen, the audio backend, the sound outputs and the audio
profiles, stay with each PC. So do the backup folder and the two consents,
the update check and the error reports.

Next: [Keyboard and mouse](07-shortcuts.md)
