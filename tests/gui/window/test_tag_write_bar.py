#!/usr/bin/env python3
"""🏷 Tags written into many MP3s: the window lives on, and can stop it.

Run:  py -m unittest tests.gui.window.test_tag_write_bar -v

The window stood still for the whole selection. Now each file is written off
the GUI thread, one after the other, behind a bar with Cancel.
"""
import shutil
import sqlite3
import threading
import unittest
from pathlib import Path
from unittest import mock

from mutagen.id3 import ID3
from PySide6.QtCore import QTimer, QUrl

from gui.common import BusyDialog
from planner.music import id3_frames, tag_edits
from shared.audio.file_write import FileWrite, settled
from tests.gui.test_raw_tag_write import _Answer, _WindowTest

REAL_WRITE = id3_frames.write_tags


class TagWriteBarTest(_WindowTest):

    def setUp(self):
        super().setUp()
        self.entries = [self.entry]
        lib = self.win.library.lib
        for n in range(3):
            path = self.path.with_name(f"Cha {n} (CC 30).mp3")
            shutil.copyfile(self.path, path)
            with path.open("ab") as fh:
                fh.write(bytes([n]) * 5000)    # another recording
            entry = lib._make_entry(path, lib._get_scan_cache(self.win.library.cache))
            lib.entries.append(entry)
            self.entries.append(entry)
        self.before = [Path(e.path).read_bytes() for e in self.entries]

    def save(self, entries=None, on_write=None, **answer):
        """Save an artist and a class for `entries`; `on_write(n)` runs on
        the writing thread before the n-th file is written."""
        entries = entries or self.entries
        seen = []

        def write(path, *args):
            seen.append(Path(path))
            if on_write is not None:
                on_write(len(seen))
            return REAL_WRITE(path, *args)
        with mock.patch.object(id3_frames, "write_tags", write):
            self.win._apply_tag_dialog(entries, _Answer(
                form={"artist": "New Band"}, changes={"classes_ok": ["S"]},
                mp3s=entries, **answer))
        return seen

    def on_gui(self, fn):
        """Run `fn` on the GUI thread from the writing one and wait for it:
        only a window that lives on gets to it."""
        ran = threading.Event()
        QTimer.singleShot(0, self.win, lambda: (fn(), ran.set()))
        self.assertTrue(ran.wait(20), "the window stood still during the write")

    def assert_written(self, *numbers):
        """Just these have the new artist and class, in the file and the DB;
        the others are what they were, byte for byte."""
        cache = self.win.library.cache
        for n, e in enumerate(self.entries):
            path = Path(e.path)
            stored = tag_edits.load(cache.fingerprint(path))
            with self.subTest(title=path.name):
                if n in numbers:
                    self.assertEqual(ID3(path)["TPE1"].text, ["New Band"])
                    self.assertEqual((e.tag_artist, e.classes_ok), ("New Band", ["S"]))
                    self.assertEqual(stored, {"classes_ok": ["S"]})
                else:
                    self.assertEqual(path.read_bytes(), self.before[n])
                    self.assertEqual(e.tag_artist, "Old Band")
                    self.assertEqual(stored, {})

    def cancel(self):
        self.win.findChild(BusyDialog).on_cancel()

    # ===== Acceptance criteria =====

    def test_the_window_lives_on_while_the_files_are_written(self):
        ticks = []
        self.save(on_write=lambda n: self.on_gui(lambda: ticks.append(n)))
        self.assertEqual(ticks, [1, 2, 3, 4])
        self.assert_written(0, 1, 2, 3)
        self.assertEqual(self.toasts, [])

    def test_a_cancel_finishes_the_file_it_is_at_and_leaves_the_rest(self):
        self.save(on_write=lambda n: n == 2 and self.on_gui(self.cancel))
        self.assert_written(0, 1)
        self.assertEqual(self.toasts,
                         ["🏷  Stopped after 2 of 4 titles. The others are unchanged."])

    def test_a_file_that_cannot_be_written_does_not_stop_the_others(self):
        def fail(n):
            if n == 2:
                raise PermissionError("read only")
        self.save(on_write=fail)
        self.assertEqual([ID3(e.path)["TPE1"].text[0] for e in self.entries],
                         ["New Band", "Old Band", "New Band", "New Band"])
        self.assertEqual([e.classes_ok for e in self.entries], [["S"]] * 4)
        self.assertEqual(self.toasts, ["🏷  Couldn't write the MP3 tags: read only"])

    def test_a_locked_database_stops_the_run_and_says_so(self):
        with mock.patch.object(self.win.library.lib, "edit_tags",
                               side_effect=sqlite3.OperationalError("locked")):
            seen = self.save()
        self.assertEqual(len(seen), 1)
        self.assertEqual(self.toasts[-1],
                         "🏷  Couldn't store the tags: locked\n"
                         "🏷  Stopped after 1 of 4 titles. The others are unchanged.")

    def test_a_cued_title_is_written_by_the_window_itself(self):
        """⏯ would start it halfway through the write."""
        threads = []
        with mock.patch.object(self.win.desks[0].player, "source",
                               return_value=QUrl.fromLocalFile(str(self.path))):
            self.save(on_write=lambda _n: threads.append(
                threading.current_thread() is threading.main_thread()))
        self.assertEqual(threads, [True, False, False, False])
        self.assert_written(0, 1, 2, 3)

    def test_a_player_waits_for_the_file_being_written(self):
        """The phone or the next dance loads a title while its tags are
        written: the player opens it whole."""
        loaded = []
        asked = threading.Event()

        def load():
            asked.set()
            settled(QUrl.fromLocalFile(str(self.entries[1].path)))
            loaded.append(ID3(self.entries[1].path)["TPE1"].text[0])

        def on_write(n):
            if n == 2:
                QTimer.singleShot(0, self.win, load)
                self.assertTrue(asked.wait(20))
        self.save(on_write=on_write)
        self.assertEqual(loaded, ["New Band"])

    def test_every_player_asks_before_it_opens_a_file(self):
        from player.audio.cart_voices import CartVoices
        from player.audio.cue_player import CuePlayer
        url = QUrl.fromLocalFile(str(self.path))
        desk, cue, pads = self.win.desks[0], CuePlayer(), CartVoices()
        self.addCleanup(cue.deleteLater)
        self.addCleanup(pads.deleteLater)
        for module, load in (
                ("player.window.main_load", lambda: desk._set_deck_source(url)),
                ("player.audio.cue_player", lambda: cue.play(self.path, cue.audio_output.device())),
                ("player.audio.cart_voices", lambda: pads.pool[0].load_at(url, 0))):
            with self.subTest(module=module), \
                    mock.patch(module + ".settled", side_effect=settled) as asked:
                load()
                asked.assert_called_once_with(url)

    def test_closing_the_app_waits_for_the_file_and_then_closes(self):
        closed = []

        def close():
            self.assertFalse(self.win.close())
        with mock.patch.object(type(self.win), "_may_quit",
                               lambda _w: closed.append(FileWrite.running) and False):
            self.save(on_write=lambda n: n == 2 and self.on_gui(close))
            self.assertEqual(closed, [])
            self.app.processEvents()
        self.assertEqual(closed, [None], "the close came again once the job was over")
        self.assert_written(0, 1)

    def test_windows_signing_out_stops_after_the_file(self):
        asked, finished = threading.Event(), []

        def sign_out():
            asked.set()
            self.win.closing.cut_job_short()
            finished.append(FileWrite.running.isFinished())

        def on_write(n):
            if n == 2:
                QTimer.singleShot(0, self.win, sign_out)
                self.assertTrue(asked.wait(20))
        self.save(on_write=on_write)
        self.assertEqual(finished, [True])
        self.assert_written(0, 1)

    # ===== Coverage and null checks =====

    def test_one_title_is_written_at_once_without_a_bar(self):
        threads = []
        with mock.patch("gui.window.main_tags.BusyDialog") as bar:
            self.save([self.entry], on_write=lambda _n: threads.append(
                threading.current_thread() is threading.main_thread()))
        bar.assert_not_called()
        self.assertEqual(threads, [True])
        self.assert_written(0)

    def test_the_bar_goes_and_nothing_waits_any_more(self):
        self.save()
        self.assertIsNone(FileWrite.running)
        self.assertFalse(self.win.closing.waits_for_job())


if __name__ == "__main__":
    unittest.main()
