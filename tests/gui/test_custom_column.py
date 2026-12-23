"""The Custom column: one free field per track, in the decks and the library.

Run:  py -m unittest tests.gui.test_custom_column -v

Marcel: invisible by default, but it can be ticked on to be shown in a
playlist. What it holds is typed in the 🏷 editor (kept in the app), or read
from the MP3 frame it is mapped to — set from the header's right-click menu,
e.g. Custom text (TXXX) with the description ultramixer_last_played. A new
mapping reads that frame of every listed track again, off the GUI thread.
"""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_custom_col_"))

from mutagen.id3 import ID3, TIT2, TXXX
from PySide6.QtCore import Qt

from gui.library_columns import LIB_COL_CUSTOM
from gui.table.table_load import HeatGrid
from planner.generate.suggester import PlaylistSuggester
from planner.models import MusicEntry, RoundConfig
from planner.music import custom_field, tag_edits
from planner.music.library import MusicLibrary
from shared.columns import COL_CUSTOM, COL_REGEN, N_COLS
from tests.db_support import use_scratch_db
from tests.qt_test_support import reap_widget, stub_window_startup

AUDIO = b"\xff\xfb\x90\x00" + b"\x00" * 4000


class _Cache:
    """What edit_tags, the scan cache and the window's repaint ask a cache for,
    keyed by path."""

    def __init__(self, fps: dict[str, str]):
        self.fps = fps

    def fingerprint(self, path):
        return self.fps.get(str(path))

    recorded_fingerprint = fingerprint

    def get_silences(self, *_a, **_kw):
        return None

    def lufs_count(self):
        return 0

    def save(self):
        pass


class ColumnsTest(unittest.TestCase):

    def test_custom_sits_in_front_of_regen(self):
        self.assertEqual((COL_CUSTOM, COL_REGEN, N_COLS), (10, 16, 17))


class CustomColumnTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_custom_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_custom_col_db_"))
        use_scratch_db(self, self.dir / "scratch.db")

        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)

        self.cha = self._entry("Cha One (CC 30)", "CC", "-1", custom="-1")
        self.rum = self._entry("Rum One (RB 25)", "RB", "7")
        lib = MusicLibrary()
        lib.entries.extend([self.cha, self.rum])
        self.win.library.lib = lib
        self.win.library.cache = _Cache({str(self.cha.path): "fpCha",
                                  str(self.rum.path): "fpRum"})
        # Deck C holds an outside copy of the same file, as a restored M3U would.
        self.copy = MusicEntry(path=self.cha.path, title=self.cha.title,
                               dance="CC", bpm=30, custom="-1")
        self._load(self.win._deckset.tableB, self.cha)
        self._load(self.win._deckset.tableC, self.copy)

    def _entry(self, name, dance, played, **kw) -> MusicEntry:
        path = self.dir / f"{name}.mp3"
        path.write_bytes(AUDIO)
        tags = ID3()
        tags.add(TIT2(encoding=1, text=name))
        tags.add(TXXX(encoding=1, desc="ultramixer_last_played", text=played))
        tags.add(TXXX(encoding=1, desc="ultramixer_meter", text=f"meter {name}"))
        tags.save(path, v2_version=3)
        return MusicEntry(path=path, title=name, dance=dance, bpm=30, **kw)

    def _load(self, table, entry):
        table.load({"Runde 1": [[entry, self.rum]]}, ["CC", "RB"],
                   [RoundConfig(name="Runde 1", heats=1, tier="final")], "S",
                   play_cb=self.win._play_on_desk,
                   suggester=PlaylistSuggester(self.win.library.lib),
                   use_timbre=False, style="Latin", grid=HeatGrid(dynamic=True, capacity=[1]))

    def _cell(self, table, entry) -> str:
        for r, m in table.row_meta.numbered():
            if m.entry is entry:
                return table.item(r, COL_CUSTOM).text()
        self.fail(f"no row for {entry.title}")

    def _lib_cell(self, entry) -> str:
        t = self.win.lib_browser.table
        for r in range(t.rowCount()):
            if str(t.item(r, 0).data(Qt.ItemDataRole.UserRole)) == str(entry.path):
                return t.item(r, LIB_COL_CUSTOM).text()
        self.fail(f"no library row for {entry.title}")

    class _Answer:
        """A TagEditDialog after Save, without opening one."""

        def __init__(self, changes, write_app=False, mp3s=()):
            self.changes = changes
            self.mp3s = list(mp3s)
            self.write_app = write_app
            self.reset_requested = False

        def write_app_to_mp3(self):
            return self.write_app

        def changes_for(self, entry):
            return dict(self.changes)

        def raw_edits(self, entry=None):
            return None

        def form_changes(self):
            return {}

        def form_mp3s(self):
            return list(self.mp3s)

    # ----- the column ---------------------------------------------------------

    def test_a_deck_starts_with_it_put_away(self):
        self.assertTrue(self.win._deckset.tableB.isColumnHidden(COL_CUSTOM))
        self.assertEqual(self.win._deckset.tableB.horizontalHeaderItem(COL_CUSTOM).text(), "Custom")

    def test_a_deck_row_shows_the_value(self):
        self.assertEqual(self._cell(self.win._deckset.tableB, self.cha), "-1")
        self.assertEqual(self._cell(self.win._deckset.tableB, self.rum), "")

    def test_the_library_starts_with_it_put_away(self):
        self.assertIn(LIB_COL_CUSTOM, self.win.lib_browser.hidden_columns())

    def test_the_library_shows_the_value(self):
        self.win.lib_browser.set_entries(self.win.library.lib.entries)
        self.assertEqual(self._lib_cell(self.cha), "-1")

    def test_the_header_menu_offers_the_mapping(self):
        menu = self.win._deckset.tableB.build_column_menu()
        texts = [a.text() for a in menu.actions()]
        self.assertIn("Map Custom to an MP3 tag…", texts)
        self.assertIn("Custom", texts)

    def test_the_library_header_menu_offers_the_mapping(self):
        menu = self.win.lib_browser.build_column_menu()
        self.assertIn("Map Custom to an MP3 tag…", [a.text() for a in menu.actions()])

    def test_it_sorts_by_the_value(self):
        key = self.win._deckset.tableB.FLAT_SORT_KEYS[COL_CUSTOM]
        self.assertLess(key(self.rum), key(self.cha))

    # ----- the 🏷 editor -------------------------------------------------------

    def test_what_is_typed_reaches_every_row(self):
        self.win.lib_browser.set_entries(self.win.library.lib.entries)
        self.win._apply_tag_dialog([self.cha], self._Answer({"custom": "Gala"}))
        self.assertEqual(tag_edits.load("fpCha"), {"custom": "Gala"})
        self.assertEqual(self._cell(self.win._deckset.tableB, self.cha), "Gala")
        self.assertEqual(self._cell(self.win._deckset.tableC, self.copy), "Gala")
        self.assertEqual(self._lib_cell(self.cha), "Gala")

    def test_the_editor_opens_on_the_double_clicked_field(self):
        from unittest import mock

        from gui.window import main_tags
        seen = {}

        class _Dlg:
            def __init__(self, *_a, **kw):
                seen.update(kw)

            def exec(self):
                return 0

            def deleteLater(self):
                pass
        with mock.patch.object(main_tags, "TagEditDialog", _Dlg):
            self.win._edit_entry_tags([self.cha], focus="title")
        self.assertEqual(seen["focus"], "title")

    def test_a_long_selection_is_read_off_the_gui_thread(self):
        """REVIEW 2026-12-22 (DC3): Ctrl+A, Ctrl+T read every MP3 of the
        library on the GUI thread; the window stood still until the end."""
        import threading
        from types import SimpleNamespace
        from unittest import mock

        from gui.window import main_tags
        entries = [SimpleNamespace(path=Path(self.dir, f"{n}.mp3")) for n in range(20)]
        read_on, seen = [], {}

        def read(todo):
            read_on.append((len(todo), threading.current_thread()))
            return {}, None

        class _Dlg:
            def __init__(self, *_a, **kw):
                seen.update(kw)

            def exec(self):
                return 0

            def deleteLater(self):
                pass
        with mock.patch.object(main_tags, "TagEditDialog", _Dlg), \
                mock.patch.object(main_tags, "read_mp3_tags", read, create=True):
            self.win._edit_entry_tags(entries)
        self.assertEqual([n for n, _thread in read_on], [20])
        self.assertIsNot(read_on[0][1], threading.main_thread())
        self.assertEqual(seen["tags"], ({}, None))

    def _writes(self, changes):
        """What the ticked editor's Save writes into the MP3, per file."""
        writes = []
        self.win._write_into_mp3 = lambda e, write, what, *_: writes.append(what) or []
        self.win._apply_tag_dialog([self.cha], self._Answer(changes, write_app=True,
                                                                  mp3s=[self.cha]))
        return writes

    def test_without_a_mapping_it_does_not_go_into_the_mp3(self):
        self.assertEqual(self._writes({"custom": "Gala"}), [])

    def test_with_a_mapping_it_goes_into_the_mp3(self):
        custom_field.set_source("TXXX", "ultramixer_last_played")
        writes = self._writes({"custom": "Gala", "rating": 3})
        self.assertEqual(len(writes), 1)
        self.assertIn("custom", writes[0])

    def test_without_a_mapping_only_the_others_go_into_the_mp3(self):
        writes = self._writes({"custom": "Gala", "rating": 3})
        self.assertEqual(len(writes), 1)
        self.assertNotIn("custom", writes[0])

    # ----- mapping it ---------------------------------------------------------

    def _map(self, frame, desc=""):
        import time
        self.win._ask_custom_source = lambda: (frame, desc)
        self.win.map_custom_field()
        self.assertIsNotNone(self.win.custom_reader)
        end = time.monotonic() + 5
        while self.win.custom_reader is not None and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertIsNone(self.win.custom_reader, "the reader never reported back")

    def test_a_new_mapping_reads_the_frame_into_every_row(self):
        self.win.lib_browser.set_entries(self.win.library.lib.entries)
        self._map("TXXX", "ultramixer_meter")
        self.assertEqual(custom_field.source(), ("TXXX", "ultramixer_meter"))
        self.assertEqual(self._cell(self.win._deckset.tableB, self.cha), "meter Cha One (CC 30)")
        self.assertEqual(self._cell(self.win._deckset.tableC, self.copy), "meter Cha One (CC 30)")
        self.assertEqual(self._cell(self.win._deckset.tableB, self.rum), "meter Rum One (RB 25)")
        self.assertEqual(self._lib_cell(self.rum), "meter Rum One (RB 25)")

    def test_app_only_empties_what_came_from_the_files(self):
        custom_field.set_source("TXXX", "ultramixer_last_played")
        self._map(None)
        self.assertIsNone(custom_field.source())
        self.assertEqual(self._cell(self.win._deckset.tableB, self.cha), "")

    def test_the_tag_editor_maps_it_from_a_row(self):
        import time
        self.assertTrue(self.win._set_custom_source("TXXX", "ultramixer_meter"))
        end = time.monotonic() + 5
        while self.win.custom_reader is not None and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertEqual(custom_field.source(), ("TXXX", "ultramixer_meter"))
        self.assertEqual(self._cell(self.win._deckset.tableB, self.rum), "meter Rum One (RB 25)")

    def test_while_a_reading_runs_the_tag_editor_is_told_no(self):
        self.win.custom_reader = object()
        self.addCleanup(setattr, self.win, "custom_reader", None)
        self.assertFalse(self.win._set_custom_source("TXXX", "ultramixer_meter"))
        self.assertIsNone(custom_field.source())

    def test_a_mapping_refused_on_save_is_said(self):
        """The editor hands its "Fill Custom" over on Save; a refusal there
        closed the editor as if it had worked."""
        from unittest import mock

        from gui.window import main_tags
        with mock.patch.object(self.win, "custom_reader", object()), \
                mock.patch.object(main_tags, "show_toast") as toast, \
                self.assertLogs("dancesport", "WARNING"):
            self.win._set_custom_source("TXXX", "ultramixer_meter")
        toast.assert_called_once()
        self.assertTrue(toast.call_args.kwargs.get("error"))

    def test_the_dialog_is_shown_what_the_library_mp3s_hold(self):
        from unittest import mock

        from gui.window import main_tags
        seen = {}

        class _Dlg:
            def __init__(self, current, parent, samples):
                seen["samples"] = samples

            def exec(self):
                return 0

            def deleteLater(self):
                pass
        with mock.patch.object(main_tags, "CustomSourceDialog", _Dlg):
            self.assertIsNone(self.win._ask_custom_source())
        read, found = seen["samples"]
        self.assertEqual(read, 2)
        self.assertEqual(found[("TXXX", "ultramixer_meter")][0], 2)

    def test_a_cancelled_dialog_changes_nothing(self):
        custom_field.set_source("TXXX", "ultramixer_last_played")
        self.win._ask_custom_source = lambda: None
        self.win.map_custom_field()
        self.assertEqual(custom_field.source(), ("TXXX", "ultramixer_last_played"))
        self.assertIsNone(self.win.custom_reader)


if __name__ == "__main__":
    unittest.main(verbosity=2)
