#!/usr/bin/env python3
"""User stories: what goes wrong or changes in the middle of an evening.

Run:  py -m unittest tests.gui.test_story_mishaps -v

On a real MainWindow (see tests/gui/story_support.py):

- 🔌 the stick a title plays from is pulled and comes back;
- 🖥 the hall's screen loses its cable while the music plays, and gets it back;
- ➕ a round gets one more heat while its first title is on air.

The stick and the hall's screen are stand-ins: the drive list, the drive of one
file and the monitor's signals are the test's; the file is really gone.
"""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtGui import QScreen
from PySide6.QtWidgets import QApplication

from gui.table.row_buttons import BUTTON_ROLE
from gui.window import main_drives
from planner.music import drives
from player.widgets import play_mode_panel
from shared.columns import COL_PLAY
from tests.gui.monkey_support import needs_audio_device

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.story_support import StoryDesk


class Stick:
    """A USB stick with one title on it, as F: in the drive list."""

    def __init__(self, title: Path, drawer: Path):
        self.title, self.drawer = title, drawer / title.name
        self.plugged = True

    def drives(self) -> set[str]:
        return {"C:", "F:"} if self.plugged else {"C:"}

    def drive_of(self, path) -> str:
        return "F:" if Path(path) == self.title else "C:"

    def pull(self):
        self.title.rename(self.drawer)
        self.plugged = False

    def plug_in(self):
        if not self.plugged:
            self.drawer.rename(self.title)
            self.plugged = True


class MishapStoryTest(StoryDesk):
    """The evening goes on whatever happens to the hardware or the timetable."""

    def play_cell(self, row: int) -> str:
        """The glyph on the row's ▶ button."""
        return self.win._deckset.table.item(row, COL_PLAY).data(BUTTON_ROLE)

    # ===== Acceptance criteria =====

    @needs_audio_device
    def test_the_music_stick_is_pulled_and_comes_back(self):
        """As a DJ I knock the stick with the next title out while the music
        plays: the desk names the drive, the title gets its ❗ and the music
        plays on, past it. With the stick back in, the title plays again."""
        told: list[str] = []
        with self.clicking():
            running, on_stick, third = self.open_evening()[:3]
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            stick = self.stick_with(on_stick)
            self.addCleanup(stick.plug_in)
            with mock.patch.object(main_drives, "show_toast",
                                   lambda _win, text, *_a, **_kw: told.append(text)):
                self.look_at_the_drives()
                self.start(running)
                stick.pull()
                self.look_at_the_drives()
                self.assertEqual(len(told), 1, told)
                self.assertIn("Drive F: is gone", told[0])
                self.assertEqual(self.play_cell(on_stick), "❗")
                self.assertEqual(self.on_air(), Path(self.entry_at(running).path),
                                 "the music stopped with the stick")
                self.play_out()
                self.heard(third)

                stick.plug_in()
                self.look_at_the_drives()
                self.assertIn("1 titles are back", told[-1])
                self.assertEqual(self.play_cell(on_stick), "▶")
                self.start(on_stick)

    def stick_with(self, row: int) -> Stick:
        """From here on the row's title is the one on the stick."""
        drawer = self.tmp / "pulled"
        drawer.mkdir(exist_ok=True)
        stick = Stick(Path(self.entry_at(row).path), drawer)
        for module, name, value in ((main_drives, "mounted_drives", stick.drives),
                                    (main_drives, "drive_of", stick.drive_of),
                                    (drives, "drive_of", stick.drive_of)):
            p = mock.patch.object(module, name, value)
            p.start()
            self.addCleanup(p.stop)
        return stick

    def look_at_the_drives(self):
        """The look the window takes every few seconds, taken now and only now:
        one under way would swallow this one and answer with what it saw before."""
        hub, looks = self.win.drive_hub, []
        hub.timer.stop()
        self.until(lambda: hub.probe is None or not hub.probe.is_alive(),
                   "the look before never ended")
        QApplication.processEvents()    # its answer, if it is still on its way

        def looked(*_what):
            looks.append(True)
        hub.looked.connect(looked)
        hub.timer.timeout.emit()
        self.until(lambda: looks, "the drives were never looked at")
        hub.looked.disconnect(looked)

    @needs_audio_device
    def test_the_hall_screen_loses_its_cable_and_gets_it_back(self):
        """As a DJ I see the beamer's cable come loose during a title: the hall
        screen closes instead of landing on my desk, the music plays on into
        the next title, and with the cable back the screen shows that one."""
        app = QApplication.instance()
        beamer = app.primaryScreen()    # the test display's, which has no name
        laptop, hall = ("1 · laptop", "LAPTOP"), ("2 · hall", "HALL")
        monitors = [laptop, hall]
        with mock.patch.object(play_mode_panel, "screen_choices", lambda: list(monitors)), \
                mock.patch.object(QScreen, "name", lambda _screen: hall[1]), \
                self.clicking():
            first, second = self.open_evening()[:2]
            self.panel.fill_screens()
            combo = self.panel.presenter_screen_combo
            combo.setCurrentIndex(combo.findText(hall[0]))
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            self.start(first)
            self.click(self.panel.presenter_btn)
            self.on_the_hall_screen(first)

            monitors.remove(hall)
            app.screenRemoved.emit(beamer)
            self.assertIsNone(self.win.presenter, "the hall screen fell onto the desk")
            self.assertFalse(self.panel.presenter_btn.isChecked())
            self.assertEqual(combo.currentText(), laptop[0])
            self.assertIn("disconnected", self.win.statusBar().currentMessage())
            self.assertEqual(self.on_air(), Path(self.entry_at(first).path),
                             "the music stopped with the screen")
            self.play_out()
            self.heard(second)

            monitors.append(hall)
            app.screenAdded.emit(beamer)
            self.assertEqual(combo.currentText(), hall[0])
            self.assertTrue(self.panel.presenter_btn.isChecked())
            self.on_the_hall_screen(second)
            self.click(self.panel.presenter_btn)

    def on_the_hall_screen(self, row: int):
        name = Path(self.entry_at(row).path).stem
        screen = self.win.presenter
        self.assertIsNotNone(screen, "no hall screen")
        self.assertTrue(screen.isVisible())
        self.until(lambda: screen.title_lbl.full_text() == name,
                   lambda: f"the hall reads {screen.title_lbl.full_text()!r}, not {name!r}")

    @needs_audio_device
    def test_a_round_gets_one_more_heat_while_it_runs(self):
        """As a DJ at a tournament I hear in mid-round that it goes in one heat
        more: I add the heat and drag a title into it, the music on air does
        not notice, and the new heat plays next."""
        with self.clicking() as op:
            self.generate(rounds="1-1")
            table = self.win._deckset.table
            self.click(self.win.deck(table).mode_btn)
            self.assertTrue(table.dynamic, "🔓 is not on")
            self.click(self.win.mode_play_btn)
            self.auto(True)
            self.switch(self.panel.pause_check, False)
            first, second = self.song_rows()[:2]
            running, after = self.entry_at(first), self.entry_at(second)
            self.start(first)

            op.pick("➕  Add a heat to this round")
            self.right_click(op, table, first)
            self.until(lambda: not op.script, "no menu on the row")
            slot = next(r for r, m in enumerate(table.row_meta)
                        if m and m.dance == running.dance and m.entry is None)
            self.click(self.win.mode_plan_btn)
            # "Song 15" and "Song 25" read alike, so the app asks about it.
            self.answering(op, "Possible duplicate", "Keep both")
            added = self.drag_from_the_library(running, slot)
            self.assertEqual(self.on_air(), Path(running.path), "the edit stopped the music")
            self.assertIs(self.entry_at(table.current_play_row), running,
                          "the mark left the title on air")

            self.click(self.win.mode_play_btn)
            self.play_out()
            self.until(lambda: self.on_air() == added, "the new heat does not play next")
            self.play_out()
            self.until(lambda: self.on_air() == Path(after.path),
                       "the round did not go on after the new heat")

    def drag_from_the_library(self, like, slot: int) -> Path:
        """A title of `like`'s dance the deck does not hold yet, dragged onto the
        empty slot: its file."""
        planned = {str(self.entry_at(r).path) for r in self.song_rows()}
        library = self.win.lib_browser.table
        kind = like.path.name.partition("(")[2]   # "SB 50).mp3" in every samba
        row, path = next((r, p) for r in range(library.rowCount())
                         if (p := str(library.item(r, 0).data(Qt.ItemDataRole.UserRole))).endswith(kind)
                         and p not in planned)
        self.drag(library, row, self.win._deckset.table, slot)
        self.assertEqual(str(self.entry_at(slot).path), path, "the slot did not take the title")
        return Path(path)


if __name__ == "__main__":
    unittest.main()
