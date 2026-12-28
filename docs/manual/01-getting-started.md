# 1 · Getting started

[Manual index](README.md)

The person running the music at a tournament does not plan anything. They
load a finished playlist and play it: timed, with the Paso Doble cut, the
spoken dance announcements, the presenter screen and the cartwall. The
**DanceSport Player** is the app for exactly that job.

You get it in two ways:

- the **player build**, `DanceSport-Player`, a program of its own for the
  venue PC;
- the full app set to the **app mode** *Player only*, under ⚙ Settings ▸
  ⚙ General ▸ **App mode**.

Both look and work the same. The window is titled **DanceSport Player** and
opens on the ▶ Playing side.

## The first start

On the first start the app opens on a layout for the venue:

- no playlist decks and no wishlists;
- an empty **Party** list, ready for an `.m3u` to be dropped on it;
- the 📚 library open;
- the 🎛 cartwall closed;
- the **🎉 Party set** on: full length, auto-advance, no pause. See [Play sets](04-playing.md#play-sets).

This happens only once. From the second start on, the app opens as you left
it.

## Point the app at your music

The first start asks for your music folder, with the one it found
preselected. Pick the folder that holds your dance music, not a whole drive:
every start reads the MP3 files below it, and the first start reads each one
once, which takes long on an external disk.

To change it later, open ⚙ **Settings**. The button is at the bottom of the
Playing panel. The **📚 Library** tab holds the Favorites library,
**📁 Paths** the other folders:

![Settings, Paths tab](img/settings-paths.png)

| Field | What it is for |
|---|---|
| **Favorites library** | Your tournament music folder. It is scanned on every start and fills the 📚 library. |
| **Save-as folder** | Where **Save as M3U…** starts. |
| **Tournament playlists** | Your existing tournament `.m3u` files. The **Pop** column counts in how many of them a title appears. If the folder is not there, a red line under the field says so; the app then learns no playlist history. |
| **Reference path** | The folder the music lives in on *this* PC. A playlist written on another PC is moved onto it when you load it, see [chapter 3](03-playlists.md#playlists-from-another-pc). |
| **Search folders** | More places to look for a track when a playlist was written on another PC. One folder per line. |

The rest of this tab is covered in [Settings](06-settings.md).

## The first scan and the analysis

On start the app brings back your last session and opens, then scans the
Favorites library behind it. The status bar shows how far the scan is
(📚 Library: files done / all files). Your decks play right away; the
library browser and the 🏆 tournament list stay grey until the scan is done,
and the analyses say the library is still loading. ⏸ next to the bar pauses the scan and ▶ lets it go on; ⏹ stops it and
uses the titles read so far as the library, and the next start scans the
rest. Titles and tags are
cached, so only the first scan of a large library takes long.

A title's dance comes from its genre tag, its file name or its folder. The
genre tag may write it in many ways: *Rumba*, *08-Rumba*, *Disco Fox*, or
several values with commas between them.

Three features need a short analysis once per track:

- **🔊 Equalize volume** needs the loudness,
- the **🐂 Paso Doble stop** needs the highlights,
- skipping silence at the start and end needs the silences.

Start it with **🧱 Build ALL caches…** in ⚙ Settings ▸ ⚗ Analysis. The
analysis only *reads* your files and can be cancelled. Whatever is already
cached is reused.

Each run writes its progress to `session.log` in the app's data folder,
next to `audio_features.db`: how many files it starts with, a line every
5 % with the time left, and a summary with the errors at the end.

### Analyse at home, play at the venue

The analysis takes time you may not have on the day. Run it at home, then
copy `audio_features.db` into the player's data folder on the venue PC. The
player reads the stored values and needs no analysis at the venue.

`audio_features.db` lives in the app's data folder. For an app unpacked
into a folder of its own (on a stick, on the desktop) that is the folder
with the `.exe`. An installed app (under `C:\Program Files`) may not write
there and keeps its data in `%LOCALAPPDATA%\DanceSport-Planner-Player`
instead; the folder appears the first time the app starts.

## A tour of the main window

![The main window while playing](img/main-playing.png)

**Left: the side panel.** The player card on top, the Playing panel under it.
Both are described in [chapter 4](04-playing.md).
The **◂** at the left end of the bar under the playlists folds the side panel
away and gives its width to the playlists; **▸** in the same place brings it
back at the width it had. A folded panel stays folded on the next start.

**Top: the toolbar.** On narrow screens the buttons shrink to their icons.
Hover over one for its full name.

| Button | Does |
|---|---|
| ⊟ Collapse all | Collapses every round and dance header. Click again to open them. |
| ▴ Fold decks | Folds every deck and wishlist to a header tab. |
| 💾 Save all | Asks which lists to save, every deck, the 🤸 Party list and the wishlists that have titles, all ticked, and where: the playlist folder or a folder of your own. Each goes into its own `.m3u`. |
| 📌 Save state | Saves the whole session now. This also happens by itself on every edit and on close. |
| 🧹 Clear | Lists every playlist, wishlist and the 🤸 Party list that has titles, all ticked. Untick what to keep; OK needs a tick. |
| 🚦 Check ▾ | **🚦 Ready?**, the check before the evening, see [chapter 4](04-playing.md#-ready-before-the-evening). The full app adds 🔁 Check duplicates, 🎵 Check music and 🧭 Fix paths to this menu. |
| ⧉ *n* playlists | A click lists the deck views to pick one: 1, 2 or 4 playlists, or none. The mouse wheel over it steps through them, a right click steps back. |
| 🗜 Compact | A click lists the header views to pick one: full, compact, no groups, numbered. The mouse wheel over it steps through them. Drag the right edge of the numbers to change their width; double-click it for the automatic width. |
| ⭐ *n* wishlists | A click lists the wishlist views to pick one: off, 1, 2, 3, 4, or 4 as 2×2. The mouse wheel over it steps through them, a right click steps back. |
| 🤸 Party ▾ | Shows or hides the Party panel. |
| 📚 Library | Shows or hides the library and tournaments pane. |
| 🎛 Cartwall | Shows or hides the sample-pad wall. |
| 📝 | Shows or hides your [notes](04-playing.md#-notes) (**Ctrl + Shift + N**). |
| ❔ | A menu: ⌨ Keyboard shortcuts (**F1**), 📖 Manual, 📜 Played titles…, ⛶ Fullscreen (**F11**), 📝 Export log… (saves the log files as one zip file), ⚙ Settings… (**F12**) and ℹ About… |

**Middle: the decks.** Each deck is one playlist, see
[chapter 3](03-playlists.md).

**Below the decks: the Party panel and the wishlists**, and under them the
**📚 Library / 🏆 Tournaments** pane, see
[chapter 2](02-library-and-tournaments.md).

**Bottom:**

- the undo and redo buttons, with the number of steps they can go back;
- the title that is cued on the player;
- the status bar. While the 📱 phone remote runs, a green **📱 Remote** badge
  sits at its right end; a click on it opens the remote's window, see
  [chapter 4](04-playing.md#-the-phone-remote).

Everything you see is saved as you work: decks, wishlists, the window layout
and the fold state. The next start brings it back exactly as it was.

### ⛶ Fullscreen

**F11**, or ❔ ▸ **⛶ Fullscreen**, lets the window fill the screen. **F11**
again, or ❔ ▸ **⛶ Exit Fullscreen**, brings it back. In fullscreen the
status bar shows a clock at its right end, with the date and the seconds:
*Sat, 10.10.2026 20:45:12*. **⛶ Fullscreen clock** in ⚙ Settings ▸ 🎨 Look
shows the time alone instead, or no clock at all.

### Closing the app

Closing the window while music plays would stop it on the floor, so the app
asks first: *Music is playing. Quit anyway and stop it?* **No** is the
default and keeps everything running. **Yes** does not cut the music: the
title fades out over its list's fade-out, and so does the music of a pause
between two titles; every sounding 🎛 cartwall pad fades over its own, and
the window closes when the last one is silent. Meanwhile a small window
says *🔉 Fading out the music… The app closes in a moment.*, its bar
filling up with the fade. A second ✕ during the fade closes at once. With nothing sounding, the app closes at
once.

When the session could not be saved on close (a full disk, or a file another
program holds open), the app says so and asks: *Quit anyway and lose the
latest changes?* **No** keeps the window open, so you can free the disk and
close again.

Only one copy of the app runs at a time, because two would write the same
autosave and the one closed last would win. A second start says *DanceSport
Planner & Player is already running* and closes again; switch to the first
window.

## The player build

The player build is about 220 MB. It is built with `build_player.bat`; see
`BUILD.md` in the project. It keeps everything a tournament runs on:
playback and the ±16 % tempo fader, equalized volume, the Paso Doble
highlight detection, the silence detection, the cartwall, the library and
the announcements.

Run from the full app in player mode, the app also offers **🖨 Print**, a PDF
of the running order, and up to eight decks.

Next: [Library and Tournaments](02-library-and-tournaments.md)
