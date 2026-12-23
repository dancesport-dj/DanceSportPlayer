#!/usr/bin/env python3
"""🏆 A playlist's track list marks a track ⚠ missing as it is now, not as it
was when the playlist was first read, and asks the disk off the window thread.

The rows are cached per .m3u by its (mtime, size). A track file moved away or
put back leaves the .m3u as it was, and the cached rows kept the old mark.
On a network or Dropbox drive one look per track or per playlist froze the
window (Marcel D3, 2026-12-03): the ⚠ marks come from a background check.

Run:  py -m unittest tests.gui.test_tournament_rows_missing -v
"""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_tree_rows_missing_"))

from PySide6.QtWidgets import QApplication

from gui import tournament_tree as gt
from planner.models import MusicEntry
from planner.playlist.planned import path_key
from planner.store import JsonStore
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)


def settle(pane):
    """The pane's disk checks finished and their answers applied."""
    for worker in (getattr(pane, "leaf_worker", None), getattr(pane, "track_worker", None)):
        if worker is not None:
            worker.join(10)
    app.processEvents()


class TournamentRowsMissingTest(unittest.TestCase):
    """Review 2026-12-03 (tournament_rows: the missing mark cached on the m3u
    stamp; R5 + D3: no stat on the window thread)."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="dp_tree_rows_missing_"))
        self.pane = gt.TournamentTree(JsonStore.at(self.dir / "t.json"))
        self.addCleanup(reap_widget, self.pane)
        self.pane.view = gt.VIEW_LIST
        self.pane._apply_view()
        self.track = self.dir / "Waltz.mp3"
        self.track.write_bytes(b"")
        self.m3u = self.dir / "T1.m3u"
        self.m3u.write_text(f"#EXTM3U\n{self.track}\n", encoding="utf-8")
        self.pane.nodes.append({"name": "T1", "m3u": str(self.m3u)})

    def _show(self):
        self.pane._rebuild()
        self.pane.tree.setCurrentItem(self.pane.tree.topLevelItem(0))
        self.pane._show_tracks()
        settle(self.pane)
        return self.pane.table.item(0, 4)

    def _looks_on_this_thread(self, *paths):
        """Patches recording each Path.is_file / os.path.isfile of `paths`
        made on the window thread."""
        wanted = {path_key(p) for p in paths}
        calls = []
        real_is_file, real_isfile = Path.is_file, os.path.isfile

        def note(p):
            if threading.current_thread() is threading.main_thread() \
                    and path_key(p) in wanted:
                calls.append(str(p))

        def is_file(p, *a, **kw):
            note(p)
            return real_is_file(p, *a, **kw)

        def isfile(p):
            note(p)
            return real_isfile(p)

        return calls, (mock.patch.object(Path, "is_file", is_file),
                       mock.patch("os.path.isfile", isfile))

    # ===== Acceptance criteria =====

    def test_no_playlist_or_track_is_looked_up_on_the_window_thread(self):
        # As the window sets it: each unknown track was read here (GB3).
        reads = []

        def read(path):
            reads.append(threading.current_thread())
            return MusicEntry(path=path, title="Waltz", dance="LW", bpm=30)
        self.pane.resolve_entry = read
        calls, (p1, p2) = self._looks_on_this_thread(self.m3u, self.track)
        with p1, p2:
            self.pane._rebuild()
            self.pane.tree.setCurrentItem(self.pane.tree.topLevelItem(0))
            self.pane._show_tracks()
            settle(self.pane)
        self.assertEqual(calls, [])
        self.assertTrue(reads)
        self.assertNotIn(threading.main_thread(), reads)
        self.assertEqual(self.pane.table.item(0, 5).text(), "30")

    def test_an_unknown_track_shows_its_line_until_its_file_is_read(self):
        go = threading.Event()

        def read(path):
            go.wait(10)
            return MusicEntry(path=path, title="Waltz", dance="LW", bpm=30)
        self.pane.resolve_entry = read
        gone = self.dir / "Tango.mp3"
        self.m3u.write_text(f"#EXTM3U\n{self.track}\n{gone}\n", encoding="utf-8")
        self.pane._rebuild()
        self.pane.tree.setCurrentItem(self.pane.tree.topLevelItem(0))
        table = self.pane.table
        self.assertEqual([table.item(0, c).text() for c in (2, 4, 5)], ["", "Waltz", ""])
        table.selectRow(0)
        go.set()
        settle(self.pane)
        self.assertEqual([table.item(0, c).text() for c in (2, 4, 5)],
                         ["Langsamer Walzer", "Waltz", "30"])
        self.assertEqual({i.row() for i in table.selectedIndexes()}, {0})
        self.assertEqual(table.item(1, 4).text(), "⚠  Tango")

    def test_a_playlist_file_that_is_gone_gets_its_mark_from_the_check(self):
        self.m3u.unlink()
        self.pane._rebuild()
        settle(self.pane)
        item = self.pane.tree.topLevelItem(0)
        self.assertEqual(item.text(0), "⚠  T1")
        self.assertIn("⚠ missing", item.toolTip(0))

    def test_a_track_on_someone_elses_share_is_never_looked_up(self):
        """A \\\\host\\share line of a foreign playlist opened that host, with the
        user's Windows login (review 2026-12-22 GB13)."""
        lines = [r"\\evil-host\share\Tango.mp3", r"\??\UNC\evil-host\share\Samba.mp3"]
        self.m3u.write_text("#EXTM3U\n" + "\n".join(lines) + "\n", encoding="utf-8")
        self.pane.resolve_entry = mock.Mock(return_value=None)
        looks = []
        with mock.patch.object(Path, "is_file", lambda p, *a, **kw: looks.append(str(p))), \
                mock.patch("os.path.isfile", lambda p: looks.append(str(p))):
            self._show()
        self.assertFalse([p for p in looks if "evil-host" in p])
        self.pane.resolve_entry.assert_not_called()
        self.assertEqual([self.pane.table.item(r, 4).text() for r in range(2)],
                         ["⚠  Tango", "⚠  Samba"])

    # ===== Core behavior =====

    def test_a_track_moved_away_after_the_first_read_is_marked_missing(self):
        self.assertFalse(self._show().text().startswith("⚠"))
        self.track.unlink()
        title = self._show()
        self.assertEqual(title.text(), "⚠  Waltz")
        self.assertIn("⚠", title.toolTip())
        self.assertEqual(title.background().color(), gt.C_MISS_BG)

    def test_a_track_put_back_loses_its_mark(self):
        self.track.unlink()
        self.assertTrue(self._show().text().startswith("⚠"))
        self.track.write_bytes(b"")
        title = self._show()
        self.assertEqual(title.text(), "Waltz")
        self.assertNotIn("⚠", title.toolTip())

    def test_a_file_is_read_once_and_kept(self):
        self.pane.resolve_entry = mock.Mock(return_value=None)   # unreadable
        self._show()
        self.pane.resolve_entry.reset_mock()
        self._show()
        self.pane.resolve_entry.assert_not_called()

    def test_clicking_on_ends_the_reading_of_the_list_before(self):
        go, reads = threading.Event(), []

        def read(path):
            reads.append(path.name)
            go.wait(10)
        self.pane.resolve_entry = read
        more = self.dir / "Tango.mp3"
        more.write_bytes(b"")
        self.m3u.write_text(f"#EXTM3U\n{self.track}\n{more}\n", encoding="utf-8")
        self.pane._rebuild()
        self.pane.tree.setCurrentItem(self.pane.tree.topLevelItem(0))
        late = self.pane.track_worker
        self.pane.tree.setCurrentItem(None)
        go.set()
        late.join(10)
        self.assertLessEqual(len(reads), 1)

    def test_a_reading_from_before_the_library_changed_is_dropped(self):
        go = threading.Event()

        def old(path):
            go.wait(10)
            return MusicEntry(path=path, title="Waltz", dance="LW", bpm=1)
        self.pane.resolve_entry = old
        self.pane._rebuild()
        self.pane.tree.setCurrentItem(self.pane.tree.topLevelItem(0))
        late = self.pane.track_worker
        self.pane.resolve_entry = lambda p: MusicEntry(path=p, title="Waltz", dance="LW", bpm=2)
        self.pane.set_entries([])
        settle(self.pane)
        go.set()
        late.join(10)
        app.processEvents()
        self.assertEqual(self.pane.table.item(0, 5).text(), "2")
        self.pane._show_tracks()
        self.assertEqual(self.pane.table.item(0, 5).text(), "2")

    def test_a_late_answer_for_a_list_shown_before_is_dropped(self):
        self.track.unlink()
        self.pane._rebuild()
        self.pane.tree.setCurrentItem(self.pane.tree.topLevelItem(0))
        self.pane._show_tracks()
        stale = self.pane.track_ticket
        self.track.write_bytes(b"")
        self._show()
        gt.MISSING_NEWS.checked.emit(stale, {path_key(self.track)})
        app.processEvents()
        self.assertEqual(self.pane.table.item(0, 4).text(), "Waltz")


if __name__ == "__main__":
    unittest.main(verbosity=2)
