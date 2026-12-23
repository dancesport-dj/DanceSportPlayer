#!/usr/bin/env python3
"""🧭 One resolver finds a moved file for decks, wishlists and cartwall pads.

Run:  py -m unittest tests.app.test_resolve_file -v

A path written on another PC (`F:\\my music\\tanzcds\\…`) names a drive this
PC may not have. An imported playlist was already re-rooted under the
Reference path and the search folders (⚙ Settings); a wishlist fed from an
.m3u, a restored deck or wishlist and a 🎛 pad were not — the pad stayed red
and the wishlist line was dropped. Now all of them ask
`planner.music.paths.resolve_file`, the search 🧭 Fix paths runs, and none of
them rewrites the stored path: the stick may come back under its old letter.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_resolve_file_"))

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from gui.table.playlist_table import PlaylistTable
from gui.window.main_restore import RestoreMixin
from planner.models import MusicEntry
from planner.music import paths
from planner.music.paths import resolve_file, search_roots
from planner.playing import cartwall as pc
from player.widgets.cartwall import CartwallWidget
from player.window.main_cartwall import CartwallMixin
from tests.qt_test_support import reap_widget, settle_wall_checks

app = QApplication.instance() or QApplication(sys.argv)

FOREIGN = r"F:\my music\tanzcds\lateincd\08 Trijntje Oosterhuis - Another Saturday Night cc31.mp3"


class _Base(unittest.TestCase):
    """A music folder at <tmp>/datein/my music/tanzcds holding the one title."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dp_resolve_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "datein" / "my music" / "tanzcds"
        self.real = self.root / "lateincd" / Path(FOREIGN.replace("\\", "/")).name
        self.real.parent.mkdir(parents=True)
        self.real.write_bytes(b"ID3")
        # Written as Marcel wrote it on Windows: forward slashes, a backslash at
        # the end. Elsewhere a backslash is a letter of a folder name.
        ref = self.root.as_posix()
        if sys.platform == "win32":
            ref = ref.replace("/tanzcds", "\\tanzcds")
        self.settings = {"reference_path": ref}


class ResolverTest(_Base):

    def test_a_path_that_is_there_is_itself(self):
        self.assertEqual(resolve_file(self.real, self.settings), self.real)

    def test_a_foreign_path_lands_under_the_reference_path(self):
        self.assertEqual(resolve_file(FOREIGN, self.settings), self.real)

    def test_forward_slashes_work_too(self):
        self.assertEqual(resolve_file(FOREIGN.replace("\\", "/"), self.settings),
                         self.real)

    def test_a_search_folder_is_tried_after_the_reference_path(self):
        settings = {"reference_path": str(self.tmp / "elsewhere"),
                    "remap_paths": [str(self.root)]}
        self.assertEqual(resolve_file(FOREIGN, settings), self.real)

    def test_nothing_found_is_none(self):
        self.assertIsNone(resolve_file(r"F:\gone\nowhere.mp3", self.settings))

    def test_no_settings_only_takes_what_is_there(self):
        self.assertIsNone(resolve_file(FOREIGN, {}))
        self.assertEqual(resolve_file(self.real, None), self.real)

    def test_the_roots_are_fix_paths_roots(self):
        roots = search_roots({"reference_path": "R", "remap_paths": ["S1", "S2"]})
        self.assertEqual(roots[:3], ["R", "S1", "S2"])


class SharedIndexTest(_Base):
    """MB4: each missing pad, row or line walked every search folder again."""

    def setUp(self):
        super().setUp()
        walk = mock.patch.object(paths.os, "walk", wraps=os.walk)
        self.walk = walk.start()
        self.addCleanup(walk.stop)

    def test_missing_files_share_one_walk_of_the_search_folder(self):
        for i in range(5):
            self.assertIsNone(resolve_file(rf"F:\gone\{i}.mp3", self.settings))
        self.assertEqual(self.walk.call_count, 1)

    def test_a_file_moved_in_later_is_found_once_the_index_is_old(self):
        self.assertIsNone(resolve_file(r"F:\gone\late.mp3", self.settings))
        late = self.root / "sorted" / "late.mp3"
        late.parent.mkdir()
        late.write_bytes(b"ID3")
        later = paths.time.monotonic() + paths.INDEX_SECS + 1
        with mock.patch.object(paths.time, "monotonic", return_value=later):
            self.assertEqual(resolve_file(r"F:\gone\late.mp3", self.settings), late)

    def test_a_file_back_at_its_own_folder_is_found_at_once(self):
        self.real.unlink()
        self.assertIsNone(resolve_file(FOREIGN, self.settings))
        self.real.write_bytes(b"ID3")
        self.assertEqual(resolve_file(FOREIGN, self.settings), self.real)

    def test_a_file_gone_since_the_walk_is_not_answered(self):
        by_name = r"F:\other\folder" + "\\" + self.real.name
        self.assertEqual(resolve_file(by_name, self.settings), self.real)
        self.real.unlink()
        self.assertIsNone(resolve_file(by_name, self.settings))

    def test_an_empty_folder_is_looked_at_again(self):
        """The stick with the search folder was out at the first look."""
        settings = {"reference_path": str(self.tmp / "stick")}
        by_name = r"F:\other\back.mp3"
        self.assertIsNone(resolve_file(by_name, settings))
        back = self.tmp / "stick" / "deep" / "back.mp3"
        back.parent.mkdir(parents=True)
        back.write_bytes(b"ID3")
        self.assertEqual(resolve_file(by_name, settings), back)

    def test_other_search_folders_are_another_index(self):
        self.assertIsNone(resolve_file(r"F:\gone\x.mp3", {"reference_path": str(self.tmp / "a")}))
        by_name = r"F:\other" + "\\" + self.real.name
        self.assertEqual(resolve_file(by_name, self.settings), self.real)


class _Window(QWidget):
    def __init__(self, settings):
        super().__init__()
        self._settings = settings


class WishlistM3uTest(_Base):

    def test_a_dropped_m3u_line_is_found_under_the_reference_path(self):
        win = _Window(self.settings)
        self.addCleanup(reap_widget, win)
        table = PlaylistTable()
        QVBoxLayout(win).addWidget(table)
        seen = []
        stub: Any = table

        def entry_for(path):
            seen.append(Path(path))
            return MusicEntry(path=Path(path), title="CC", dance="CC", bpm=None)

        stub._entry_for = entry_for
        stub.append_entry = lambda entry, notify=True: None
        m3u = self.tmp / "wish.m3u"
        m3u.write_text("#EXTM3U\n" + FOREIGN + "\n", encoding="utf-8")
        table._resolve_drop_entries([m3u])
        self.assertEqual(seen, [self.real])

    def test_a_network_line_of_someone_elses_m3u_is_not_opened(self):
        win = _Window(self.settings)
        self.addCleanup(reap_widget, win)
        table = PlaylistTable()
        QVBoxLayout(win).addWidget(table)
        stub: Any = table
        stub._entry_for = lambda path: None
        m3u = self.tmp / "wish.m3u"
        m3u.write_text("#EXTM3U\n\\\\evil-host\\share\\x.mp3\n", encoding="utf-8")
        real_is_file, real_exists = Path.is_file, Path.exists

        def refuse_share(real):
            def probe(p, *a, **kw):
                if str(p).startswith("\\\\evil-host"):
                    raise AssertionError(f"stat on a foreign share: {p}")
                return real(p, *a, **kw)
            return probe

        with (mock.patch.object(Path, "is_file", refuse_share(real_is_file)),
              mock.patch.object(Path, "exists", refuse_share(real_exists))):
            self.assertEqual(table._resolve_drop_entries([m3u]), [])

    def test_a_cp1252_m3u_keeps_the_umlauts_of_its_paths(self):
        """Read as UTF-8 with the errors thrown away, `ü` vanished from the
        path and the title was never found."""
        real = self.real.with_name("Mondschein über Wien.mp3")
        real.write_bytes(b"ID3")
        win = _Window(self.settings)
        self.addCleanup(reap_widget, win)
        table = PlaylistTable()
        QVBoxLayout(win).addWidget(table)
        seen = []
        stub: Any = table
        stub._entry_for = lambda path: seen.append(Path(path))
        stub.append_entry = lambda entry, notify=True: None
        m3u = self.tmp / "wish.m3u"
        m3u.write_bytes(("#EXTM3U\r\n" + str(real) + "\r\n").encode("cp1252"))
        table._resolve_drop_entries([m3u])
        self.assertEqual(seen, [real])


class _Lib:
    def __init__(self, known):
        self.known = known
        self.asked = []

    def entry_for(self, path, _cache=None, require_file=False):
        self.asked.append(str(path))
        if str(path) == str(self.known):
            return MusicEntry(path=Path(path), title="CC", dance="CC", bpm=None)
        return None


class _Restore(RestoreMixin):
    def __init__(self, settings, lib):
        me: Any = self
        me._settings = settings
        me.library = SimpleNamespace(resolver=lambda: lib, cache=None,
                                      restore_memo=None)


class RestoreTest(_Base):

    def test_a_restored_foreign_path_is_found_under_the_reference_path(self):
        lib = _Lib(self.real)
        entry = _Restore(self.settings, lib)._resolve_entry(FOREIGN)
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(Path(entry.path), self.real)

    def test_a_path_found_as_it_is_is_not_searched(self):
        lib = _Lib(self.real)
        _Restore(self.settings, lib)._resolve_entry(str(self.real))
        self.assertEqual(lib.asked, [str(self.real)])


class _Voices:
    def __init__(self):
        self.fired = []
        self.hushed = frozenset()

    def is_playing(self, _key):
        return False

    def fire(self, key, pad):
        self.fired.append((key, pad.path))
        return True


class _Status:
    def __init__(self):
        self.text = ""

    def showMessage(self, text, *_a):
        self.text = text


class _Desk(CartwallMixin):
    def __init__(self, settings, wall):
        me: Any = self
        me._settings = settings
        me.cartwall = wall
        me.cart_voices = _Voices()
        status = _Status()
        me.statusBar = lambda: status


class CartwallPadTest(_Base):

    def _wall(self, path):
        wall = CartwallWidget()
        self.addCleanup(reap_widget, wall)
        page = pc.Page(name="1")
        page.pads[(0, 0)] = pc.CartPad(path=path)
        wall.set_wall((2, 2), [page])
        return wall

    def test_a_pad_on_a_moved_file_fires_the_file_found(self):
        wall = self._wall(FOREIGN)
        desk = _Desk(self.settings, wall)
        stub: Any = desk
        stub._file_check_for_wall()
        desk._on_pad_clicked((0, 0, 0))
        self.assertEqual(stub.cart_voices.fired, [((0, 0, 0), str(self.real))])
        # The stored path stays: the stick may come back as F:.
        pad = wall.pad_at((0, 0, 0))
        assert pad is not None
        self.assertEqual(pad.path, FOREIGN)

    def test_a_pad_found_elsewhere_is_not_red(self):
        wall = self._wall(FOREIGN)
        _Desk(self.settings, wall)._file_check_for_wall()
        wall.refresh_missing()
        settle_wall_checks(wall)
        self.assertEqual(wall._missing, set())

    def test_a_pad_found_nowhere_stays_red_and_silent(self):
        wall = self._wall(r"F:\gone\nowhere.mp3")
        desk = _Desk(self.settings, wall)
        stub: Any = desk
        stub._file_check_for_wall()
        wall.refresh_missing()
        settle_wall_checks(wall)
        self.assertEqual(wall._missing, {(0, (0, 0))})
        desk._on_pad_clicked((0, 0, 0))
        self.assertEqual(stub.cart_voices.fired, [])


if __name__ == "__main__":
    unittest.main()
