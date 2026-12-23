#!/usr/bin/env python3
"""User stories: getting ready for the evening, what keeps the desk going
through it, and closing it.

Guards, on the real MainWindow:
- 🚦 Ready? before the event: what is loose, the ☀ fix, a file gone missing;
- the titles flagged not for kids stay out of a Kinder list (🧒 Kid flag);
- the loudness measured at home counts on the venue PC (analyse at home);
- the evening offered again after a restart, and refused;
- closing during a title: asked, faded, then gone (closing guard);
- the screen kept awake while music plays, and the ⏳ countdown;
- ⛶ F11 with its clock, and back in fullscreen after a restart;
- ⏮ ⏯ ⏭ under the taskbar's thumbnail, with the title above it;
- settings that can't be saved are said so, once in a box;
- the German dance terms and the 📐 screen mode, both after the restart.
"""

import shutil
import sqlite3
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QPushButton

from gui import screen_mode
from gui.table.table_columns import COL_DANCE
from gui.window import main_music
from planner import config, i18n, store, terms
from player.audio import wake_hold
from player.audio.on_air_note import NOTE
from player.widgets import taskbar
from player.widgets.quit_fade import QuitFadeDialog
from player.window.main_resume import EVENING
from shared import native_events
from shared.stores import SETTINGS
from tests.db_support import use_scratch_db
from tests.gui.monkey_support import needs_audio_device

# story_support before the app modules: it points the app's state files at a
# temp folder first.
from tests.gui.story_support import StoryDesk


class Shell:
    """The Windows taskbar, writing down what it is asked to show."""

    BUTTON_CREATED = 0xC123

    def __init__(self):
        self.tips: list[str] = []
        self.caption = ""
        self.handles = 100

    def small_icon_px(self):
        return 16

    def button_created_message(self):
        return self.BUTTON_CREATED

    def msg_fields(self, message):
        """The story's own messages; not what Windows really says meanwhile."""
        return message if isinstance(message, tuple) else None

    def create(self):
        return 1

    def hicon_from_argb(self, _pixels, _w, _h):
        self.handles += 1
        return self.handles

    def add_buttons(self, _tb, _hwnd, buttons):
        self.tips = [tip for _id, _icon, tip, _on in buttons]
        return 0

    update_buttons = add_buttons

    def set_thumbnail_tooltip(self, _tb, _hwnd, text):
        self.caption = text
        return 0

    def release(self, _tb):
        pass

    def destroy_icon(self, _icon):
        pass


class AroundTheEveningTest(StoryDesk):
    """Before the first title, around the desk, and after the last one."""

    def restart_with(self, *keys, at_start=None):
        """Quit and start again; the new window reads `keys` as the old one
        left them in its settings file."""
        def read_them():
            saved = SETTINGS.read() or {}
            p = mock.patch.dict(self.settings, {k: saved[k] for k in keys})
            p.start()
            self.addCleanup(p.stop)
            if at_start is not None:
                at_start()
        self.restart(read_them)

    def later(self):
        """"Later" to every question whether to restart now."""
        return mock.patch.object(QMessageBox, "question",
                                 lambda *_a, **_kw: QMessageBox.StandardButton.No)

    # ===== Acceptance criteria =====

    def test_the_traffic_light_before_the_event(self):
        """As a DJ I look at 🚦 before the doors open: it names what is loose,
        ☀ is put right with one click, and a file that has gone missing turns
        it red until it is back."""
        # Its own database: another story may have measured these titles.
        self.restart(lambda: use_scratch_db(self, self.out / "fresh.db"))
        with self.clicking() as op, \
                mock.patch.object(main_music, "power_status", lambda: None):
            row = self.open_evening()[-1]   # not the first: the player holds its file
            self.switch(self.panel.awake_check, False)
            op.pick("🚦  Ready?")
            self.click(self.win.check_btn)
            self.until(lambda: getattr(self.win, "ready_dlg", None) is not None,
                       "🚦 opened nothing")
            dlg = self.win.ready_dlg
            self.assertEqual(dlg.headline.text(), "🟡  Playable, with loose ends.")
            self.assertIn("loudness", dlg.fix_buttons, "nobody says the loudness is missing")

            self.click(dlg.fix_buttons["awake"])
            self.assertTrue(self.panel.awake_check.isChecked(), "the fix ticked nothing")
            self.assertNotIn("awake", dlg.fix_buttons, "☀ is still a loose end")

            song = Path(self.entry_at(row).path)
            away = song.with_suffix(".away")
            song.rename(away)
            self.addCleanup(lambda: away.exists() and away.rename(song))
            self.click(dlg.recheck_btn)
            self.assertEqual(dlg.headline.text(),
                             "🔴  Not ready — some titles will not play.")
            away.rename(song)
            for r in self.song_rows():
                self.win.library.cache.put_lufs(Path(self.entry_at(r).path), -14.0, -1.0)
            self.click(dlg.recheck_btn)
            self.assertTrue(dlg.headline.text().startswith("🟡"), dlg.headline.text())
            self.assertNotIn("loudness", dlg.fix_buttons, "the measured titles count as open")
            dlg.reject()

    def test_a_title_not_for_kids_stays_out_of_the_kinder_list(self):
        """As a DJ I flag two Slow Waltzes as not for kids: the Kinder list
        plays the third one and says what it left out; the adults' list says
        nothing."""
        with self.clicking() as op:
            table = self.win.lib_browser.table
            paths = [str(table.item(r, 0).data(Qt.ItemDataRole.UserRole))
                     for r in range(table.rowCount())]
            waltzes = [r for r, p in enumerate(paths) if "(LW" in p]
            self.assertEqual(len(waltzes), 3)
            for row in waltzes[:2]:
                self.not_for_kids(op, row, paths[row])

            self.win.cfg.style_combo.setCurrentText("Standard")
            self.win.cfg.age_combo.setCurrentText("Kinder")
            self.generate(rounds="1")
            self.assertEqual(self.entry_at(self.row_of("LW")).path, Path(paths[waltzes[2]]))
            self.assertIn("🧒 2 title(s) not for kids left out.", self.win.hints_lbl.hints)

            self.win.cfg.age_combo.setCurrentText("Hauptgruppe")
            self.generate(rounds="1")
            self.assertFalse([h for h in self.win.hints_lbl.hints if "🧒" in h])

    def not_for_kids(self, op, row: int, path: str):
        """The library row's 📝 Show lyrics ▸ 🚫."""
        self.give_transcript(path)

        def press(dlg):
            self.click(next(b for b in dlg.findChildren(QPushButton)
                            if b.text() == "🚫  Not for kids"))
            dlg.accept()
        op.pick("📝  Show lyrics")
        op.answer(self.titled("📝  Lyrics"), press)
        self.right_click(op, self.win.lib_browser.table, row)
        self.until(lambda: not op.script, "📝 never opened")

    @needs_audio_device
    def test_what_was_measured_at_home_counts_at_the_venue(self):
        """As a DJ I let the PC at home measure the library and carry only its
        audio_features.db to the venue PC, where the same music lies in
        another folder: a loud title is turned down there at once."""
        home = Path(self.settings["library_dir"])
        venue = self.out / "venue"
        shutil.copytree(home / "StandardCD", venue / "StandardCD", copy_function=shutil.copyfile)
        shutil.copytree(home / "LateinCD", venue / "LateinCD", copy_function=shutil.copyfile)
        for song in home.rglob("*.mp3"):
            self.win.library.cache.put_lufs(song, -8.0, -1.0)
        carried = self.out / "audio_features.db"
        with sqlite3.connect(config.AUDIO_DB_FILE) as src, sqlite3.connect(carried) as dst:
            src.backup(dst)
        src.close()
        dst.close()
        for song in home.rglob("*.mp3"):    # only the carried file says "loud"
            self.win.library.cache.put_lufs(song, -14.0, -1.0)

        p = mock.patch.dict(self.settings, {"library_dir": str(venue), "global_dir": str(venue)})
        p.start()
        self.addCleanup(p.stop)
        self.restart(lambda: use_scratch_db(self, carried))
        with self.clicking():
            row = self.open_evening()[0]
            self.assertTrue(Path(self.entry_at(row).path).is_relative_to(venue))
            self.start(row)
            self.assertIn("-6.0 dB", self.card.gain_lbl.text().replace("−", "-"))

    @needs_audio_device
    def test_the_evening_is_picked_up_after_a_restart(self):
        """As a DJ I restart the PC in the break: the app asks, and the titles
        already danced are grey again. The next time I start fresh, and it
        does not ask once more."""
        asked: list[str] = []
        with self.clicking() as op:
            row = self.open_evening()[0]
            danced = str(self.entry_at(row).path)
            self.start(row)
            self.play_to(12)
            self.until(lambda: danced in self.win._deckset.table.played_paths,
                       "the title never counted as danced")
            self.click(self.card.pause_btn)

            self.answering(op, "▶ Pick up the evening?", "▶  Pick up", asked)
            self.next_start()
            self.until(lambda: asked, "nothing was offered")
            self.assertIn("1 titles played", asked[0])
            self.assertIn(danced, self.win._deckset.table.played_paths, "not grey again")
            self.assertTrue(self.win._is_playing_mode())
            self.assertIsNone(self.on_air(), "it started by itself")

            self.answering(op, "▶ Pick up the evening?", "Start fresh", asked)
            self.next_start()
            self.until(lambda: len(asked) == 2, "the second start did not ask")
            self.assertNotIn(danced, self.win._deckset.table.played_paths)

            self.next_start()
            # The question is a child of the window from before it is shown.
            self.assertEqual([b.windowTitle() for b in self.win.findChildren(QMessageBox)], [],
                             "it asks again")

    def next_start(self):
        for note in (NOTE, EVENING):
            self.assertTrue(note.flush(10))
        self.restart()

    @needs_audio_device
    def test_closing_during_a_title_asks_and_fades_it_out(self):
        """As a DJ I hit the ✕ by accident in the middle of a title: No, and
        nothing has happened. At the end of the night Yes: the music fades,
        a window says so, and the app is gone."""
        asked: list[str] = []
        answers = [QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes]

        def question(_parent, _title, text, *_a, **_kw):
            asked.append(text)
            return answers[len(asked) - 1]
        win = self.win
        with self.clicking(), mock.patch.object(QMessageBox, "question", question):
            row = self.open_evening()[0]
            self.start(row)
            full = self.level()
            levels: list[float] = []
            self.desk.audio_out.volumeChanged.connect(levels.append)
            win.close()
            self.assertEqual(asked, ["Music is playing. Quit anyway and stop it?"])
            self.assertTrue(win.isVisible())
            self.heard(row)
            self.assertEqual(levels, [], "No touched the music")

            win.close()
            self.assertEqual(len(asked), 2)
            self.assertTrue(win.isVisible(), "it cut the title off")
            [closing] = win.findChildren(QuitFadeDialog)
            self.assertTrue(closing.isVisible(), "nobody says the app is closing")
            self.until(lambda: not win.isVisible(), "the app never closed", 15_000)
        between = [v for v in levels if 0.02 < v < full - 0.02]
        self.assertGreater(len(between), 5, f"no fade: {levels}")
        self.assertEqual(between, sorted(between, reverse=True))
        self.assertLess(levels[-1], 0.02)

    @needs_audio_device
    def test_the_screen_stays_on_while_music_plays(self):
        """As a DJ I do not touch the desk for an hour: the screen stays on
        while a title runs and for a while after it, and the panel counts
        down to the title's end. ☀ switched off lets the PC sleep again."""
        told: list[bool] = []

        def machine(on: bool) -> bool:
            told.append(on)
            return True
        with self.clicking(), mock.patch.object(wake_hold, "keep_display_awake", machine):
            rows = self.open_evening()
            self.switch(self.panel.awake_check, True)
            self.type_length("0:15")
            self.assertEqual(told, [], "it holds the screen with nothing playing")
            self.start(rows[0])
            self.assertEqual(told, [True])
            self.until(lambda: self.counts_down() in (14, 15), self.count_shown)
            self.until(lambda: self.counts_down() == 12, self.count_shown)

            self.desk._on_stop_btn()
            self.until(lambda: self.on_air() is None, "⏹ did not stop it")
            self.assertEqual(told, [True], "the gap between two titles let the screen go")
            self.win._wake_hold.release.timeout.emit()   # ten minutes later
            self.assertEqual(told, [True, False])

            self.start(rows[1])
            self.assertEqual(told, [True, False, True])
            self.switch(self.panel.awake_check, False)
            self.assertEqual(told, [True, False, True, False])
            self.desk._on_stop_btn()

    def count_shown(self) -> str:
        return f"the panel shows {ascii(self.panel.countdown_text)}"

    def counts_down(self) -> int | None:
        """The seconds of the panel's ⏳, None without one."""
        text = self.panel.countdown_text or ""
        return int(text.rpartition(":")[2]) if text.startswith("⏳") else None

    @needs_audio_device
    def test_the_taskbar_button_runs_the_desk(self):
        """As a DJ I have the mail open over the app: the taskbar's thumbnail
        names the title and skips, pauses and goes back."""
        shell = Shell()
        p = mock.patch.object(taskbar, "load_win32", lambda: shell)
        p.start()
        self.addCleanup(p.stop)
        self.restart()

        def windows_says(message: int, word: int = 0):
            native_events.RELAY.nativeEventFilter(
                b"windows_generic_MSG", (int(self.win.winId()), message, word))

        def press(tip: str):
            number = {"Previous title": 1, "Play": 2, "Pause": 2, "Next title": 3}[tip]
            self.assertIn(tip, shell.tips)
            windows_says(taskbar.WM_COMMAND, taskbar.THBN_CLICKED << 16 | number)

        def name(row: int) -> str:
            return Path(self.entry_at(row).path).stem
        with self.clicking():
            windows_says(shell.BUTTON_CREATED)
            self.assertEqual(shell.tips, ["Previous title", "Play", "Next title"])
            first, second = self.open_evening()[:2]
            self.start(first)
            self.until(lambda: shell.caption.startswith(name(first)),
                       lambda: ascii(shell.caption))
            press("Next title")
            self.heard(second)
            self.until(lambda: shell.caption.startswith(name(second)),
                       lambda: ascii(shell.caption))
            press("Pause")
            self.until(lambda: self.on_air() is None, "⏸ did not pause it")
            self.assertTrue(shell.caption.startswith(f"⏸  {name(second)}"), ascii(shell.caption))
            press("Play")
            self.heard(second)
            press("Previous title")
            self.heard(first)

    # ===== Core behavior =====

    def test_f11_fills_the_screen_and_shows_the_time(self):
        """As a DJ I press F11: the desk fills the screen and the time stands
        in the corner, as ⚙ says. The next start is in fullscreen again."""
        with self.clicking() as op:
            clock = self.win.clock
            self.assertFalse(clock.isVisible())
            self.at_the_keyboard()
            self.key(Qt.Key.Key_F11)
            self.assertTrue(self.win.isFullScreen())
            self.assertTrue(clock.isVisible())
            self.assertRegex(clock.text(), r"^\w{3}, \d\d\.\d\d\.\d{4} \d\d:\d\d:\d\d$")

            self.clock_setting(op, "time")
            self.until(lambda: len(clock.text()) == len("20:45:12"), clock.text)
            shown = clock.text()
            self.until(lambda: clock.text() != shown, "the clock stands still")
            self.clock_setting(op, "off")
            self.until(lambda: not clock.isVisible(), "the clock is still there")
            self.clock_setting(op, "date")

            self.at_the_keyboard()
            self.key(Qt.Key.Key_F11)
            self.assertFalse(self.win.isFullScreen())
            self.assertFalse(clock.isVisible())
            self.key(Qt.Key.Key_F11)

            # Read as the window opens: the test's screen is 800 px wide, less
            # than the desk needs, and there Qt drops the state while showing it.
            opened: list[bool] = []
            show = self.gui.MainWindow.show

            def opens(win):
                opened.append(win.isFullScreen())
                show(win)
            with mock.patch.object(self.gui.MainWindow, "show", opens):
                self.restart_with("window_layout")
            self.assertEqual(opened, [True], "it came back in a window")
            self.assertTrue(self.win.clock.isVisible())

    def clock_setting(self, op, mode: str):
        def pick(dlg):
            combo = dlg.fullscreen_clock_combo
            combo.setCurrentIndex(combo.findData(mode))
        self.edit_settings(op, pick)

    def test_a_full_disk_is_said_once_and_the_settings_still_count(self):
        """As a DJ with a full disk I switch the pause on: the app says it
        could not save that, in a box only the first time, and the switch
        works. With room on the disk again it is saved."""
        boxes: list[str] = []
        real = config.write_json_atomic

        def disk_full(path, obj):
            if path == SETTINGS.path:
                raise OSError(28, "No space left on device")
            return real(path, obj)

        def status() -> str:
            return self.win.statusBar().currentMessage()

        def warned(_parent, _title, text, *_a, **_kw):
            boxes.append(text)
            return QMessageBox.StandardButton.Ok
        with self.clicking(), mock.patch.object(QMessageBox, "warning", warned):
            self.open_evening()
            self.switch(self.panel.pause_check, False)
            with mock.patch.object(store.config, "write_json_atomic", disk_full):
                self.switch(self.panel.pause_check, True)
                self.until(lambda: boxes, "nobody says the settings are not saved")
                self.assertIn(str(SETTINGS.path), boxes[0])
                self.assertTrue(status().startswith("⚠️ The settings could not be saved"))
                self.assertTrue(self.win._settings["pause_enabled"])

                self.win.statusBar().clearMessage()
                self.switch(self.panel.pause_check, False)
                self.until(lambda: "could not be saved" in status(), "the second time is silent")
                self.assertEqual(len(boxes), 1, "a box for every switch")
            self.switch(self.panel.pause_check, True)
            self.assertTrue((SETTINGS.read() or {})["pause_enabled"])

    def test_the_german_dance_names_on_an_english_desk(self):
        """As a German DJ with an English desk I want the dances called what
        the hall calls them: ticked in ⚙, they are after the restart, and the
        saved playlist had the German round names all along."""
        # Read once at start, by main(): a window alone leaves the names as they are.
        for flag in ("english_terms", "german_kept"):
            self.addCleanup(setattr, terms, flag, getattr(terms, flag))
        terms.apply_settings(self.settings)
        with self.clicking() as op, self.later():
            self.win.cfg.style_combo.setCurrentText("Standard")
            self.generate(rounds="1")
            waltz = self.row_of("LW")
            self.assertEqual(self.dance_shown(waltz), "Slow Waltz")
            self.click(self.win.cfg.save_btn)
            self.assertIn("Finale", self.saved_files()[-1].read_text(encoding="utf-8"))

            self.edit_settings(op, lambda dlg: self.tick(dlg.german_terms_chk))
            self.assertEqual(self.dance_shown(waltz), "Slow Waltz", "half the desk changed")
            self.restart_with("german_dance_terms",
                              at_start=lambda: terms.apply_settings(self.settings))
            self.assertEqual(self.dance_shown(self.row_of("LW")), "Langsamer Walzer")
            self.assertEqual(i18n.active_language(), "en")
            self.assertEqual(terms.hall_language(), "de")

    def dance_shown(self, row: int) -> str:
        return self.win._deckset.table.item(row, COL_DANCE).text()

    def test_the_compact_screen_for_a_small_laptop(self):
        """As a DJ on a 13" laptop I pick 📐 Compact: after the restart the
        rows sit tighter and the hints are one line that a click opens."""
        # Kept in the module: the next window or bare table would stay compact.
        self.addCleanup(setattr, screen_mode, "_compact", screen_mode.compact())

        def compact(dlg):
            combo = dlg.screen_mode_combo
            combo.setCurrentIndex(combo.findData("compact"))

        def normal(dlg):
            combo = dlg.screen_mode_combo
            combo.setCurrentIndex(combo.findData("normal"))
        with self.clicking() as op, self.later():
            self.edit_settings(op, normal)
            self.restart_with("screen_mode")
            table = self.win._deckset.table
            row = self.generated_with_hints()
            tall = table.rowHeight(row)
            self.assertNotIn("more ▾", self.win.hints_lbl.text())

            self.edit_settings(op, compact)
            self.assertEqual(table.rowHeight(row), tall, "it changed before the restart")
            self.restart_with("screen_mode")
            row = self.generated_with_hints()
            self.assertLess(self.win._deckset.table.rowHeight(row), tall)
            hints = self.win.hints_lbl
            self.assertTrue(hints.text().endswith("more ▾"), ascii(hints.text()))
            self.click(hints)
            for hint in hints.hints:
                self.assertIn(hint, hints.text())

    def generated_with_hints(self) -> int:
        """A list with more than one hint; the first title's row."""
        self.win.cfg.age_combo.setCurrentText("Hauptgruppe")
        self.generate(rounds="6-3-2-1")
        self.assertGreater(len(self.win.hints_lbl.hints), 1, self.win.hints_lbl.hints)
        return self.song_rows()[0]


if __name__ == "__main__":
    unittest.main()
