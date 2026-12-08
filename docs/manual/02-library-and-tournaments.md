# 2 · Library and Tournaments

[Manual index](README.md) · previous: [Getting started](01-getting-started.md)

The pane under the wishlists has two tabs. Show or hide it with **📚 Library**
in the toolbar. Drag the splitter above it to give it more room.

## 📚 Library

The whole Favorites library as one sortable table. Filter it, then drag
titles into a deck, the Party panel or a wishlist.

**⭐ Favorites** in the header switches the table to **🌐 Whole library**:
every file in the *Whole music repository* folder from ⚙ Settings. The
first switch loads that index, which can take a moment: the table shows
**🌐 Loading the whole library…** meanwhile, and then counts the titles at
its foot while it lists them. Click it again to go back.

That index is only as fresh as the last walk of the folder. When titles are
missing, **🔄** next to 🌐 (or **🔄 Scan repository for new titles** under
⚙ Settings → 📁 Paths) walks it again. It reads only the tags of new and
changed files, no audio analysis, and runs in the background: its progress,
⏸ pause and ⏹ stop sit in the status bar, like the scan on start.

**📁 Folders** in the header shows the folders beside the table. Choose one and
the table lists only the titles directly in that folder, not those in its
subfolders. A folder line without a count holds no titles of its own: choose
it and the table lists the titles of every folder below it.
**📁 All folders** lists everything again, and the button goes back
to the plain list. In this view **🆕 Unplanned** hides the planned file itself.
The same music in another folder stays listed and gets a **♊** in front of its
title. The plain list hides those copies too.

The tree leaves out a bare drive line, so the first folders sit at the top.
The box above it, **Find a folder…**, keeps only the folders whose name has
your text, plus the folders above them. The funnel button beside it works
like a spreadsheet's filter button: it opens a menu, where **Sort by size** puts
the folder with the most titles first and **Sort by name** is the default. The
button stays pressed while another choice than the default is active. Folders
wear a folder icon.

Drag a folder line into a deck, the Party panel or a wishlist to add its
titles and those of every subfolder below it, as a drop of those files would.
**📁 All folders** cannot be dragged.

![The library browser](img/library.png)

| Filter | Shows |
|---|---|
| 🔍 text field | Titles whose title, artist, album or comment tag contains the text. Tags are markers like `vocal_f`, `classic`, `eintanzen`. |
| All dances | One dance, or all Standard or all Latin dances. |
| All classes | Titles suited to one of the ticked start classes. A click ticks or unticks a class and leaves the list open, so several can be ticked; All classes clears them, and ticking the last class switches back to All classes and closes the list. Titles without a class tag show only under All classes; social dances have no classes and stay. |
| All categories | 🏆 **Tournament only** hides anthems, background music, wrong-tempo files, duplicates and seasonal folders. You can also pick one of those categories, which is handy for a party. A title outside those folders joins a category when its comment carries the category's name as a tag, e.g. `background`, `anthems`, `wrong tempo`, `duplicates` or `seasonal`; the German names work too. **🏷 No class** lists the competition titles whose comment carries no class tag, so you can tag them. It stays empty until at least one title in the library has a class tag. |
| ⋯ Filters | When the pane has room, every filter shows on one line and this button is gone. Otherwise it shows the next three filters, vocal, plays and added date, and hides them again. While some of them are set, the button counts them, e.g. **⋯ Filters (2)**. |
| 🧹 Clear filters | Resets every filter at once: the search text, the lists, the ticks and the 📁 folder. The whole library shows again. On a narrow pane it sits behind ⋯ Filters with the less-used filters, so the row stays one line. |
| Vocal + instr. | Only 🎤 vocal or only 🎻 instrumental titles. |
| Plays: all | ✦ **Never played**, ★ **Rarely**, ★ **Proven**, or 📅 **Not since 1 y** (played, but not in any playlist of the last year). |
| Added: all | Files created in the last 30 or 90 days, or the last 12, 18 or 24 months. Combine it with ✦ Never played to find what you copied in but never used. |
| 🆕 Unplanned | Only titles that are in none of the open decks. |
| 🏷 Only with a class | Hides the competition titles without a class tag, which show when no class or every class is ticked. Social dances have no classes and stay. |

The filters, the sort, the 📁 folder and the selected titles come back on
the next start, scrolled to the selected titles. **🌐 Whole library** does
not stay on: the app always starts on ⭐ Favorites.

- **▶** in a row plays the title on the player. **Space** does the same for
  the selected row. With a [🎧 pre-listen output](04-playing.md#-pre-listening-on-headphones)
  set, it plays there instead, and the music keeps running.
- **Title** shows the MP3's title tag; a file without one shows its
  cleaned-up file name. **BPM** is the tempo in bars per minute, see
  [chapter 3](03-playlists.md).
- **Double-click** a row does what ⚙ Settings ▸ 🔊 Sound & player ▸
  **📂 Double-click on a title in 📚 the library** says: nothing (the
  default), open the file in your system's music player, or open the
  [🏷 Tags editor](05-tags.md#opening-the-editor) on the double-clicked
  field.
- **Right-click** a row for **📋 Copy file path**, **📂 Show in Explorer**,
  **🎧 Open in external player**, **🏷 Re-read MP3 tags** and
  **🏷 Edit tags…** (**Ctrl+T**). With several rows selected, the tag editor
  edits them all. See [chapter 5](05-tags.md).
- **Right-click the column header** to choose the columns, or to switch to
  short dance names (LW, SB). The **★** rating, **Custom**, **Filename**,
  **Album**, **Comment** and **Plays** columns are hidden at first and can be
  shown here. Filename is the cleaned-up name of the file, with the full path
  in its tooltip; Album is the album tag of the MP3, Comment its comment as
  written, and Plays how often the title played in the last 24 hours, as in
  the [playlists](03-playlists.md), with **Reset the play counters** in the same menu. **Map Custom to an MP3 tag…** fills
  Custom from a tag of your choice. **Date only (no hour)** writes the dates
  without their time. **🔢 Numbers (place in the list)** puts the playlists' Nb.
  column in front of the rows: each row shows its place among the rows the
  filters leave shown, so you can see how far down the list you are.

## 🏆 Tournaments

Your archive of tournament playlists, sorted the way you think about them:
a season, a weekend, a venue, a competition. The folders are only labels. The
🎵 entries point at `.m3u` files wherever those are on disk.

![The Tournaments tab, slots view](img/tournaments.png)

### Filling the tree

- Drop `.m3u` files or a whole folder from Explorer onto the tree.
- **📁** creates a folder: a day, a venue, a competition. A level holds one
  folder of each name: a second one, however it is capitalised, is refused
  with a notice. The same name one level down is fine.
- **＋** adds playlist files to the selected folder. Right-click the tree ▸
  **📂 Add a folder of playlists…** files a whole folder from disk as a
  branch, with every `.m3u` under it, the same way a folder dropped from
  Explorer is filed.
- A branch filed from a folder on disk stays linked to it: it shows **🔗**
  instead of 📁, and its tooltip names the path. Right-click it ▸
  **🔄 Refresh from disk** reads the folder again: new playlists are filed,
  deleted ones go, and a name you gave the branch stays. A folder that is gone
  or holds no playlist any more leaves the branch as it was.
- A new folder or playlist is picked right away, and the way to it is
  unfolded. A right-click on the empty part of the tree files into the top
  level, even when a folder was picked before.
- **Drag entries within the tree** to rearrange them. Drop on the middle of a
  folder to put it inside, on the top or bottom edge of a row to put it before
  or after that row, and on the empty space below to put it at the end of the
  top level. Folders move with everything in them; a folder cannot go into
  itself or into a folder it holds. A drop on a deck still loads the playlist.
- **✎** (or **F2**) renames the selected entry. **🗑** (or **Del**) removes
  it from the tree. The file on disk is not touched. In the slots view these
  act on the picked slot; click the folder row to act on the folder.
- **Ctrl + A** marks everything: every slot of the folder, or every entry of
  the tree in the tracks view. **Del** and **🗑** then remove all marked
  entries after one question.
- **⊟**, right after the playlist count, collapses every folder, which helps
  with a long season.
- From a deck: right-click ▸ **🏆 Save and add to Tournaments…** saves the
  playlist and files it here. It goes into the selected folder, next to the
  selected playlist, or at the root. The new entry is picked and shown right
  away.

### Slots view

Pick a folder on the left and its playlists appear on the right as slots.
Each slot shows:

- the playlist name,
- the number of titles (♪),
- the dances,
- the rounds it contains (VR = Vorrunde, ZR = Zwischenrunde, ER = Endrunde).

- **Drag a slot onto a deck** to load that playlist there. Dragging one of
  several marked slots carries them all; they go into the free decks, one
  each. A plain click narrows the marking to one slot.
- **Double-click a slot** to load it onto the focused deck. The deck comes on
  screen and takes the keyboard, also when only the Party panel was showing.
- **Right-click a slot** for ▶ Load onto the focused deck, 🎵 Show its tracks,
  ✎ Rename and 🗑 Remove from tree.
- **📥 Load into…** on the same menu sends the playlist to a list of your
  choice: Playlist 1–4, Wishlist 1–2 or Party. It asks what a drop on that
  list would ask, then brings the list on screen. A playlist row in the
  tracks view has the same entry.

### Tracks view

**▤** switches to the tracks view. The tree now lists the playlists
themselves, and the right side shows the titles of the picked playlist in
playing order, with their round and dance. Rounds are written short, the way
the slots write them (VR, 1ZR, ER). Hover over one for the full name.

![The Tournaments tab, tracks view](img/tournaments-tracks.png)

- **▶** or **Space** plays a title, on the 🎧 pre-listen output when one is
  set. A double-click does what it does in
  the 📚 library (see above).
- Drag titles onto a deck, the Party panel or a wishlist.
- The bar underneath shows songs and play time. Titles the library doesn't
  know count, but add no time.
- **Title** shows the MP3's title tag, or the cleaned-up file name when the
  tag is empty. As in the library, a **right-click on the column header**
  ticks columns on or off (Title always stays), and the headers can be
  dragged into another order. **Filename** and **Plays** are hidden at first:
  Filename shows the cleaned-up file name (full path in its tooltip), Plays
  the last 24 hours' plays. The tab remembers the columns.

**▦** switches back to the slots.

Next: [Playlists](03-playlists.md)
