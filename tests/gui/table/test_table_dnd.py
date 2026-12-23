#!/usr/bin/env python3
"""PlaylistTable drag & drop: what each drag source and drop target is offered.

Run:  py -m unittest tests.gui.table.test_table_dnd -v

`TableDragDropMixin` decides, per pixel of a drag and once more on the drop,
what a drag means on this table: a dance header reorders dances, a wishlist or
warm-up row reorders its list, a deck row moves or swaps slots, and a file
from outside replaces, inserts or builds. The drag events are stand-ins that
answer `source()`, `mimeData()`, `position()` and `modifiers()`; QDrag.exec,
which would block on a real drag, is a mock.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_table_dnd_"))

from PySide6.QtCore import QEvent, QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragLeaveEvent, QMouseEvent
from PySide6.QtWidgets import QApplication

import gui.table.table_dnd as dnd
import gui.table.table_drop_rows as drop_rows
from gui.table.playlist_table import PlaylistTable
from gui.table.table_host import TableHost
from gui.table.table_load import HeatGrid
from planner.models import MusicEntry, RoundConfig, Strategy
from shared import ask
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication(sys.argv)

NO_MOD = Qt.KeyboardModifier.NoModifier
CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
COPY = Qt.DropAction.CopyAction
MOVE = Qt.DropAction.MoveAction


def _e(dance, n):
    return MusicEntry(path=Path(f"/music/{dance}{n}.mp3"),
                      title=f"{dance} {n}", dance=dance, bpm=None)


class _Ev:
    """A drag/drop event as far as the mixin asks it anything."""

    def __init__(self, source=None, mime=None, y=0, mods=NO_MOD):
        self._source = source
        self.mime = QMimeData() if mime is None else mime
        self.y = y
        self.mods = mods
        self.action = None
        self.accepted = None

    def source(self):
        return self._source

    def mimeData(self):
        return self.mime

    def position(self):
        return QPointF(5, self.y)

    def modifiers(self):
        return self.mods

    def setDropAction(self, action):
        self.action = action

    def accept(self):
        self.accepted = True

    def ignore(self):
        self.accepted = False


class _NoModsEv(_Ev):
    def modifiers(self):
        raise RuntimeError("no modifiers on this event")


def _urls(*paths):
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(p)) for p in paths])
    return mime


class _Base(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix="dp_table_dnd_"))
        cls.mp3 = cls.dir / "drop.mp3"
        cls.mp3_b = cls.dir / "drop_b.mp3"
        cls.mp3_c = cls.dir / "drop_c.mp3"
        cls.m3u = cls.dir / "Party.m3u"
        cls.txt = cls.dir / "notes.txt"
        for p in (cls.mp3, cls.mp3_b, cls.mp3_c, cls.txt):
            p.write_bytes(b"")
        cls.m3u.write_text("#EXTM3U\n", encoding="utf-8")
        cls.folder = cls.dir / "folder"
        cls.folder.mkdir()

    def table(self):
        t = PlaylistTable()
        t.resize(700, 900)
        self.addCleanup(reap_widget, t)
        return t

    def deck(self, playlist=None, heats=1, **kw):
        t = self.table()
        playlist = playlist or {
            "Vorrunde": [[_e("LW", 1), _e("TG", 2)]],
            "Finale": [[_e("LW", 3), _e("TG", 4)]],
        }
        rounds = [RoundConfig(name=n, heats=heats, tier="final") for n in playlist]
        t.load(playlist, ["LW", "TG"], rounds, "S",
               play_cb=lambda *a: None, suggester=None, use_timbre=False, **kw)
        return t

    def wishlist(self, *entries):
        t = self.table()
        t.load_wishlist(list(entries) or [_e("LW", 1), _e("TG", 2), _e("SF", 3)],
                        play_cb=lambda *a: None, suggester=None)
        return t

    def scanning_wishlist(self, *entries):
        t = self.table()
        t.load_wishlist(list(entries), play_cb=lambda *a: None, suggester=None)
        return t

    def resolves_to(self, t, entry):
        """The window's stand-in library while the scan runs (the table is its
        own window here)."""
        lib = mock.Mock()
        lib.entry_for.return_value = entry
        t.library = SimpleNamespace(resolver=lambda: lib, cache="the cache")
        return lib

    def warmup(self):
        t = self.table()
        t.load_warmup([_e("LW", 1), _e("TG", 2), _e("SF", 3)], "Eintanzen",
                      style="", dance_class="S", relax=True,
                      play_cb=lambda *a: None, suggester=None)
        return t

    @staticmethod
    def row_of(t, title):
        return next(r for r, m in t.row_meta.numbered()
                    if m.entry is not None and m.entry.title == title)

    @staticmethod
    def y_of(t, row):
        return t.rowViewportPosition(row) + 2

    def ev(self, t, row=None, y=None, **kw):
        if y is None:
            y = self.y_of(t, row) if row is not None else 0
        return _Ev(y=y, **kw)

    def patch(self, target, name, **kw):
        patcher = mock.patch.object(target, name, **kw)
        found = patcher.start()
        self.addCleanup(patcher.stop)
        return found

    def toasts(self):
        """One mock for the toasts of both drag & drop modules."""
        toast = self.patch(dnd, "show_toast")
        self.patch(drop_rows, "show_toast", new=toast)
        return toast

    def hdr_row(self, t, dance):
        return next(r for r, d in t.dance_hdr_dance.items() if d == dance)


class DanceHeaderDragTest(_Base):

    def _mouse(self, kind, y, buttons=Qt.MouseButton.LeftButton):
        pos = QPointF(5, y)
        return QMouseEvent(kind, pos, pos, Qt.MouseButton.LeftButton, buttons, NO_MOD)

    def test_a_press_on_a_dance_header_then_a_long_enough_move_starts_the_drag(self):
        t = self.deck()
        start = self.patch(t, "_start_dance_drag")
        y = self.y_of(t, self.hdr_row(t, "TG"))
        t.mousePressEvent(self._mouse(QEvent.Type.MouseButtonPress, y))
        self.assertIsNotNone(t.hdr_press)
        t.mouseMoveEvent(self._mouse(QEvent.Type.MouseMove, y + 1))
        start.assert_not_called()                # still under the drag distance
        t.mouseMoveEvent(self._mouse(QEvent.Type.MouseMove,
                                     y + QApplication.startDragDistance() + 5))
        start.assert_called_once_with("TG")
        self.assertIsNone(t.hdr_press)

    def test_release_forgets_the_press(self):
        t = self.deck()
        y = self.y_of(t, self.hdr_row(t, "LW"))
        t.mousePressEvent(self._mouse(QEvent.Type.MouseButtonPress, y))
        t.mouseReleaseEvent(self._mouse(QEvent.Type.MouseButtonRelease, y,
                                        Qt.MouseButton.NoButton))
        self.assertIsNone(t.hdr_press)

    def test_the_dance_drag_carries_the_dance_and_cleans_up(self):
        t = self.deck()
        drag_cls = self.patch(dnd, "QDrag")
        seen = []
        drag_cls.return_value.exec.side_effect = lambda *a: seen.append(t.dance_drag)
        t._show_drop_row(self.row_of(t, "LW 1"))
        t._start_dance_drag("LW")
        mime = drag_cls.return_value.setMimeData.call_args.args[0]
        self.assertEqual(bytes(mime.data("application/x-dancesport-dance").data()), b"LW")
        drag_cls.return_value.exec.assert_called_once_with(MOVE)
        self.assertEqual(seen, ["LW"])
        self.assertIsNone(t.dance_drag)
        self.assertTrue(t.drop_row_hl.isHidden())

    def test_a_reordered_deck_keeps_its_own_round_strategy(self):
        """Every deck generated from the panel gets the panel's round list. A
        strategy picked for one deck later must not reach another deck when
        that one re-renders (a dance header drag reloads it from its rounds)."""
        playlist = {"Finale": [[_e("LW", 1), _e("TG", 2)]]}
        rounds = [RoundConfig(name="Finale", heats=1, tier="final")]
        a, b = self.table(), self.table()
        for t in (a, b):
            t.load(dict(playlist), ["LW", "TG"], rounds, "S",
                   play_cb=lambda *_: None, suggester=None, use_timbre=False)
        # What a strategy combo change does for deck b (main_generate).
        rounds[0].strategy = Strategy.FRESH
        b.update_strategy("Finale", Strategy.FRESH, True)
        a._reorder_dance("TG", "LW")
        b._reorder_dance("TG", "LW")
        self.assertEqual(a.row_meta[self.row_of(a, "LW 1")].strategy, Strategy.DEFAULT)
        self.assertEqual(b.row_meta[self.row_of(b, "LW 1")].strategy, Strategy.FRESH)


class StartDragTest(_Base):

    def test_the_selected_tracks_go_out_as_file_urls_and_text(self):
        t = self.deck()
        drag_cls = self.patch(dnd, "QDrag")
        seen = []
        drag_cls.return_value.exec.side_effect = lambda *a: seen.append(list(t.drag_src_rows))
        row = self.row_of(t, "TG 2")
        t.selectRow(row)
        t.startDrag(COPY)
        mime = drag_cls.return_value.setMimeData.call_args.args[0]
        self.assertEqual([Path(u.toLocalFile()) for u in mime.urls()],
                         [Path("/music/TG2.mp3")])
        self.assertEqual(Path(mime.text()), Path("/music/TG2.mp3"))
        self.assertEqual(seen, [[row]])
        self.assertEqual(t.drag_src_rows, [])

    def test_without_a_selection_the_current_row_is_dragged(self):
        t = self.deck()
        drag_cls = self.patch(dnd, "QDrag")
        row = self.row_of(t, "LW 3")
        t.selectionModel().setCurrentIndex(
            t.model().index(row, 0), t.selectionModel().SelectionFlag.NoUpdate)
        t.clearSelection()
        t.startDrag(COPY)
        mime = drag_cls.return_value.setMimeData.call_args.args[0]
        self.assertEqual(Path(mime.text()), Path("/music/LW3.mp3"))

    def test_a_header_row_alone_drags_nothing(self):
        t = self.deck()
        drag_cls = self.patch(dnd, "QDrag")
        t.selectionModel().setCurrentIndex(
            t.model().index(self.hdr_row(t, "LW"), 0),
            t.selectionModel().SelectionFlag.NoUpdate)
        t.clearSelection()
        t.startDrag(COPY)
        drag_cls.assert_not_called()


class DroppedPathTest(_Base):

    def test_a_path_inside_a_serialized_payload_is_found(self):
        t = self.table()
        mime = QMimeData()
        mime.setData("application/x-java-serialized-object",
                     b"\xac\xed\x00\x05t\x00" + str(self.mp3).encode("utf-8") + b"\x00x")
        self.assertEqual(t._path_from_raw_mime(mime), self.mp3)

    def test_a_posix_path_after_other_slashes_is_found(self):
        t = self.table()
        wanted = "/home/dj/Musik/LW 01.mp3"
        self.patch(t, "_coerce_audio_path",
                   side_effect=lambda raw: Path(raw) if raw == wanted else None)
        mime = QMimeData()
        mime.setData("application/x-other",
                     b"type application/x-dp item " + wanted.encode("utf-8") + b"\x00x")
        self.assertEqual(t._path_from_raw_mime(mime), Path(wanted))

    def test_a_raw_path_to_a_missing_file_is_no_path(self):
        mime = QMimeData()
        mime.setData("application/x-other", b"C:\\nowhere\\gone.mp3")
        self.assertIsNone(self.table()._path_from_raw_mime(mime))

    def test_no_payload_or_an_unreadable_format_is_no_path(self):
        t = self.table()
        self.assertIsNone(t._path_from_raw_mime(None))
        broken = mock.Mock()
        broken.formats.return_value = ["x/broken"]
        broken.data.side_effect = RuntimeError("gone")
        self.assertIsNone(t._path_from_raw_mime(broken))

    def test_blank_or_quoted_blank_strings_are_no_path(self):
        t = self.table()
        self.assertIsNone(t._coerce_audio_path(""))
        self.assertIsNone(t._coerce_audio_path("  ''  "))
        self.assertIsNone(t._coerce_audio_path(str(self.txt)))
        self.assertEqual(t._coerce_audio_path(QUrl.fromLocalFile(str(self.mp3)).toString()),
                         self.mp3)

    def test_the_text_payload_is_read_line_by_line(self):
        t = self.table()
        mime = QMimeData()
        mime.setText(f"not a path\n{self.mp3}")
        self.assertEqual(t._droppable_path(_Ev(mime=mime)), self.mp3)

    def test_an_event_without_mime_data_carries_nothing(self):
        ev = _Ev()
        ev.mime = None
        self.assertIsNone(self.table()._droppable_path(ev))

    def test_a_file_or_a_folder_is_droppable_on_a_deck(self):
        t = self.table()
        self.assertTrue(t._has_droppable(_Ev(mime=_urls(self.mp3))))
        self.assertTrue(t._has_droppable(_Ev(mime=_urls(self.folder))))
        self.assertFalse(t._has_droppable(_Ev(mime=_urls(self.txt))))


class ForeignShareDragTest(_Base):
    """Text naming someone else's `\\\\host\\share` dragged over a deck: the
    accept-checks run per mouse move, so a stat of it would open an SMB session
    (the user's NTLM hash goes to the host) before anything is dropped."""

    def touched(self):
        """Every path a filesystem check was asked about while the test runs."""
        seen: list[str] = []

        def spy(real):
            def check(path, *a, **kw):
                seen.append(str(path))
                return real(path, *a, **kw)
            return check

        for name in ("is_file", "is_dir", "exists", "stat"):
            patcher = mock.patch.object(Path, name, autospec=True,
                                        side_effect=spy(getattr(Path, name)))
            patcher.start()
            self.addCleanup(patcher.stop)
        for name in ("isfile", "isdir", "exists"):
            patcher = mock.patch.object(os.path, name, side_effect=spy(getattr(os.path, name)))
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(os, "stat", side_effect=spy(os.stat))
        patcher.start()
        self.addCleanup(patcher.stop)
        return seen

    def payloads(self):
        text = QMimeData()
        text.setText("\\\\host\\s\\a.mp3\nfile://host/s/b.mp3\n\\\\host\\s\\folder")
        url = QMimeData()
        url.setUrls([QUrl("file://host/s/c.mp3")])
        raw = QMimeData()
        raw.setData("application/x-java-serialized-object", b"\\\\host\\s\\d.mp3")
        return text, url, raw

    # ===== Acceptance criteria =====

    def test_a_drag_over_a_deck_never_touches_a_foreign_share(self):
        t = self.deck()
        seen = self.touched()
        for mime in self.payloads():
            t.dragEnterEvent(_Ev(mime=mime))
            t.dragMoveEvent(_Ev(mime=mime, y=5))
        self.assertEqual([p for p in seen if "host" in p], [])

    def test_a_drag_over_a_wishlist_never_touches_a_foreign_share(self):
        t = self.wishlist()
        seen = self.touched()
        for mime in self.payloads():
            t.dragEnterEvent(_Ev(mime=mime))
            t.dragMoveEvent(_Ev(mime=mime, y=5))
        self.assertEqual([p for p in seen if "host" in p], [])

    # ===== Core behavior =====

    def test_a_foreign_share_is_not_droppable(self):
        t = self.deck()
        for mime in self.payloads():
            self.assertFalse(t._has_droppable(_Ev(mime=mime)))

    def test_the_users_own_nas_share_is_still_checked(self):
        t = self.deck()
        seen = self.touched()
        with mock.patch.object(TableHost, "settings", return_value={"library_dir": "\\\\nas\\music"}):
            self.assertIsNone(t._coerce_audio_path("\\\\nas\\music\\a.mp3"))
        self.assertIn("\\\\nas\\music\\a.mp3", seen)


class DropRowTest(_Base):

    def test_below_the_last_row_snaps_to_the_nearest_visible_row(self):
        t = self.deck()
        last = t.rowCount() - 1
        far = t.rowViewportPosition(last) + t.rowHeight(last) * 20
        self.assertEqual(t._dynamic_drop_row(_Ev(y=far)), last)
        t.setRowHidden(last, True)
        self.assertEqual(t._dynamic_drop_row(_Ev(y=far)), last - 1)

    def test_an_empty_grid_has_no_row(self):
        self.assertEqual(self.table()._dynamic_drop_row(_Ev(y=50)), -1)

    def test_a_drag_of_only_header_rows_has_no_source(self):
        t = self.deck()
        t.drag_src_rows = [self.hdr_row(t, "LW"), 999]
        self.assertIsNone(t._internal_drag_src())

    def test_the_dance_under_a_row(self):
        t = self.deck()
        self.assertEqual(t._dance_at_row(self.hdr_row(t, "TG")), "TG")
        self.assertEqual(t._dance_at_row(self.row_of(t, "LW 3")), "LW")
        round_hdr = next(r for r in range(t.rowCount())
                         if t.row_meta[r] is None and r not in t.dance_hdr_rows)
        self.assertIsNone(t._dance_at_row(round_hdr))


class DragEnterTest(_Base):

    def test_a_dance_header_drag_is_a_move(self):
        t = self.deck()
        t.dance_drag = "LW"
        ev = _Ev(source=t)
        t.dragEnterEvent(ev)
        self.assertEqual((ev.accepted, ev.action), (True, MOVE))

    def test_a_wishlist_reorder_is_offered_as_copy(self):
        t = self.wishlist()
        t.drag_src_rows = [0]
        ev = _Ev(source=t)
        t.dragEnterEvent(ev)
        self.assertEqual((ev.accepted, ev.action), (True, COPY))

    def test_a_deck_slot_move_needs_a_song_row(self):
        t = self.deck()
        t.drag_src_rows = [self.row_of(t, "LW 1")]
        ev = _Ev(source=t)
        t.dragEnterEvent(ev)
        self.assertTrue(ev.accepted)
        t.drag_src_rows = [self.hdr_row(t, "LW")]
        ev = _Ev(source=t)
        t.dragEnterEvent(ev)
        self.assertFalse(ev.accepted)

    def test_a_wishlist_takes_files_but_not_other_things(self):
        t = self.wishlist()
        ok, bad = _Ev(mime=_urls(self.mp3)), _Ev(mime=_urls(self.txt))
        t.dragEnterEvent(ok)
        t.dragEnterEvent(bad)
        self.assertEqual((ok.accepted, bad.accepted), (True, False))

    def test_a_deck_takes_an_outside_track_but_not_other_things(self):
        t = self.deck()
        ok, bad = _Ev(mime=_urls(self.mp3)), _Ev(mime=_urls(self.txt))
        t.dragEnterEvent(ok)
        t.dragEnterEvent(bad)
        self.assertEqual((ok.accepted, ok.action, bad.accepted), (True, COPY, False))


class BackupDragTest(_Base):
    """BUG_REVIEW B5.1: a "↳ backup" row carries its primary's slot. Swapped
    like a heat row, it wrote into the primary, and the backup played twice."""

    def backup_deck(self):
        return self.deck({"Finale": [[_e("LW", 1), _e("TG", 2)],
                                     [_e("LW", 3), _e("TG", 4)]]},
                         heats=2,
                         grid=HeatGrid(dynamic=True, capacity=[2],
                                       backups={("Finale", 0, 0): [_e("LW", 9)]}))

    def test_a_backup_row_is_no_drag_source(self):
        t = self.backup_deck()
        t.drag_src_rows = [self.row_of(t, "LW 9")]
        self.assertIsNone(t._internal_drag_src())
        ev = _Ev(source=t)
        t.dragEnterEvent(ev)
        self.assertFalse(ev.accepted)

    def test_dropping_a_backup_on_a_heat_changes_nothing(self):
        t = self.backup_deck()
        t.drag_src_rows = [self.row_of(t, "LW 9")]
        t.dropEvent(self.ev(t, self.row_of(t, "LW 3"), source=t))
        self.assertEqual([[e.title for e in h] for h in t.playlist["Finale"]],
                         [["LW 1", "TG 2"], ["LW 3", "TG 4"]])
        self.assertEqual([e.title for e in t.dynamic_backups[("Finale", 0, 0)]],
                         ["LW 9"])


class DropMarkerTest(_Base):

    def test_the_gap_line_below_the_last_row_and_on_an_empty_table(self):
        t = self.deck()
        n = t.rowCount()
        t._show_drop_line(n)
        self.assertEqual(t.drop_line.y(),
                         t.rowViewportPosition(n - 1) + t.rowHeight(n - 1) - 1)
        self.assertFalse(t.drop_line.isHidden())
        self.assertTrue(t.drop_row_hl.isHidden())
        empty = self.table()
        empty._show_drop_line(0)
        self.assertEqual(empty.drop_line.y(), 0)

    def test_a_row_highlight_out_of_range_clears_the_markers(self):
        t = self.deck()
        t._show_drop_line(1)
        t._show_drop_row(t.rowCount() + 3)
        self.assertTrue(t.drop_line.isHidden())
        self.assertTrue(t.drop_row_hl.isHidden())
        t._show_drop_row(1)
        self.assertFalse(t.drop_row_hl.isHidden())
        self.assertTrue(t.drop_line.isHidden())

    def test_modifiers_fall_back_to_the_keyboard_state(self):
        t = self.table()
        with mock.patch.object(QApplication, "keyboardModifiers", return_value=CTRL):
            self.assertTrue(t._drop_ctrl(_NoModsEv()))
            self.assertFalse(t._drop_shift(_NoModsEv()))

    def test_drag_leave_stops_the_scroll_and_hides_the_markers(self):
        t = self.deck()
        t._show_drop_line(1)
        t.autoscroll_dir = 1
        t.autoscroll_timer.start()
        t.dragLeaveEvent(QDragLeaveEvent())
        self.assertEqual(t.autoscroll_dir, 0)
        self.assertFalse(t.autoscroll_timer.isActive())
        self.assertTrue(t.drop_line.isHidden())


class AutoscrollTest(_Base):

    def setUp(self):
        self.t = self.deck()
        self.patch(self.t, "viewport", return_value=SimpleNamespace(height=lambda: 400))

    def test_the_top_edge_scrolls_up_faster_the_closer_it_gets(self):
        self.t._update_drag_autoscroll(_Ev(y=30))
        slow = self.t.autoscroll_speed
        self.assertEqual(self.t.autoscroll_dir, -1)
        self.assertTrue(self.t.autoscroll_timer.isActive())
        self.t._update_drag_autoscroll(_Ev(y=0))
        self.assertEqual(self.t.autoscroll_speed, self.t.AUTOSCROLL_MAX_PX)
        self.assertLess(slow, self.t.AUTOSCROLL_MAX_PX)

    def test_the_bottom_edge_scrolls_down_and_the_middle_stops(self):
        self.t._update_drag_autoscroll(_Ev(y=395))
        self.assertEqual(self.t.autoscroll_dir, 1)
        self.t._update_drag_autoscroll(_Ev(y=200))
        self.assertEqual(self.t.autoscroll_dir, 0)
        self.assertFalse(self.t.autoscroll_timer.isActive())

    def test_a_tick_moves_the_scrollbar_by_the_speed(self):
        bar = mock.Mock()
        bar.value.return_value = 10
        self.patch(self.t, "verticalScrollBar", return_value=bar)
        self.t.autoscroll_dir, self.t.autoscroll_speed = 1, 6
        self.t._drag_autoscroll()
        bar.setValue.assert_called_once_with(16)

    def test_a_tick_without_a_direction_stops_the_timer(self):
        self.t.autoscroll_timer.start()
        self.t.autoscroll_dir = 0
        self.t._drag_autoscroll()
        self.assertFalse(self.t.autoscroll_timer.isActive())


class DragMoveInternalTest(_Base):

    def test_a_dance_drag_over_another_dance_highlights_its_header(self):
        t = self.deck()
        t.dance_drag = "LW"
        ev = self.ev(t, self.row_of(t, "TG 4"), source=t)
        t.dragMoveEvent(ev)
        self.assertEqual((ev.accepted, ev.action), (True, MOVE))
        self.assertEqual(t.drop_row_hl.y(),
                         t.rowViewportPosition(t.row_dance_hdr[self.row_of(t, "TG 4")]))

    def test_a_dance_drag_over_its_own_dance_is_refused(self):
        t = self.deck()
        t.dance_drag = "LW"
        ev = self.ev(t, self.row_of(t, "LW 3"), source=t)
        t.dragMoveEvent(ev)
        self.assertFalse(ev.accepted)

    def test_a_wishlist_reorder_shows_a_gap_or_with_ctrl_a_row(self):
        t = self.wishlist()
        t.drag_src_rows = [0]
        ev = self.ev(t, 2, source=t)
        t.dragMoveEvent(ev)
        self.assertTrue(ev.accepted)
        self.assertFalse(t.drop_line.isHidden())
        ev = self.ev(t, 2, source=t, mods=CTRL)
        t.dragMoveEvent(ev)
        self.assertFalse(t.drop_row_hl.isHidden())
        self.assertTrue(t.drop_line.isHidden())

    def test_a_wishlist_ctrl_swap_that_is_shown_is_also_done(self):
        t = self.wishlist()
        t.drag_src_rows = [0]
        ev = self.ev(t, 2, source=t, mods=CTRL)
        t.dragMoveEvent(ev)
        self.assertTrue(ev.accepted)
        t.dropEvent(self.ev(t, 2, source=t, mods=CTRL))
        app.processEvents()
        self.assertEqual([m.entry.title for _r, m in t.row_meta.numbered()],
                         ["SF 3", "TG 2", "LW 1"])

    def test_a_ctrl_swap_onto_the_dragged_row_itself_is_not_offered(self):
        t = self.wishlist()
        t.drag_src_rows = [0]
        ev = self.ev(t, 0, source=t, mods=CTRL)
        t.dragMoveEvent(ev)
        self.assertFalse(ev.accepted)
        self.assertTrue(t.drop_row_hl.isHidden())

    def test_a_slot_move_takes_the_same_dance_only(self):
        t = self.deck()
        t.drag_src_rows = [self.row_of(t, "LW 1")]
        ok = self.ev(t, self.row_of(t, "LW 3"), source=t)
        bad = self.ev(t, self.row_of(t, "TG 4"), source=t)
        t.dragMoveEvent(ok)
        t.dragMoveEvent(bad)
        self.assertEqual((ok.accepted, bad.accepted), (True, False))


class DragMoveExternalTest(_Base):

    def stats_of(self, path):
        """How often a filesystem check asks about `path` from here on."""
        seen: list[str] = []
        for name in ("is_file", "is_dir"):
            real = getattr(Path, name)

            def check(p, *a, _real=real, **kw):
                seen.append(str(p))
                return _real(p, *a, **kw)
            self.patch(Path, name, autospec=True, side_effect=check)
        return lambda: seen.count(str(path))

    def test_the_mouse_moves_of_one_drag_stat_its_file_once(self):
        """The accept-checks run per mouse move: the files a drag carries do
        not change under it, so they are looked at once per drag."""
        for t in (self.wishlist(), self.deck(), self.warmup(), self.table()):
            mime = _urls(self.mp3)
            t.dragEnterEvent(_Ev(mime=mime))
            stats = self.stats_of(self.mp3)
            for y in (5, 30, 60):
                t.dragMoveEvent(_Ev(mime=mime, y=y))
            self.assertLessEqual(stats(), 1, t)
            mock.patch.stopall()

    def test_a_new_drag_is_looked_at_again(self):
        t = self.wishlist()
        mime = _urls(self.mp3)
        t.dragMoveEvent(_Ev(mime=mime, y=5))
        t.dragLeaveEvent(QDragLeaveEvent())
        stats = self.stats_of(self.mp3)
        t.dragEnterEvent(_Ev(mime=mime))
        t.dragMoveEvent(_Ev(mime=mime, y=5))
        self.assertGreaterEqual(stats(), 1)

    def test_a_wishlist_shows_the_gap_for_files_and_refuses_the_rest(self):
        t = self.wishlist()
        ok = self.ev(t, 1, mime=_urls(self.mp3))
        bad = self.ev(t, 1, mime=_urls(self.txt))
        t.dragMoveEvent(ok)
        self.assertFalse(t.drop_line.isHidden())
        t.dragMoveEvent(bad)
        self.assertEqual((ok.accepted, bad.accepted), (True, False))
        self.assertTrue(t.drop_line.isHidden())

    def test_an_empty_deck_builds_where_the_drop_can_go_dynamic(self):
        t = self.table()
        can = self.patch(t, "_can_dynamic_drop", return_value=True)
        ev = _Ev(mime=_urls(self.mp3), y=5)
        t.dragMoveEvent(ev)
        self.assertTrue(ev.accepted)
        self.assertTrue(t.drop_row_hl.isHidden())
        can.return_value = False
        ev = _Ev(mime=_urls(self.mp3), y=5)
        t.dragMoveEvent(ev)
        self.assertFalse(ev.accepted)

    def test_a_dynamic_deck_highlights_the_slot_it_snaps_to(self):
        t = self.deck(grid=HeatGrid(dynamic=True, capacity=[1, 1]))
        self.patch(t, "_can_dynamic_drop", return_value=True)
        row = self.row_of(t, "TG 2")
        t.dragMoveEvent(self.ev(t, row, mime=_urls(self.mp3)))
        self.assertEqual(t.drop_row_hl.y(), t.rowViewportPosition(row))

    def test_the_warmup_list_inserts_or_with_shift_replaces(self):
        t = self.warmup()
        row = self.row_of(t, "TG 2")
        ev = self.ev(t, row, mime=_urls(self.mp3))
        t.dragMoveEvent(ev)
        self.assertTrue(ev.accepted)
        self.assertFalse(t.drop_line.isHidden())
        ev = self.ev(t, row, mime=_urls(self.mp3), mods=SHIFT)
        t.dragMoveEvent(ev)
        self.assertFalse(t.drop_row_hl.isHidden())
        ev = self.ev(t, row, mime=_urls(self.txt))
        t.dragMoveEvent(ev)
        self.assertFalse(ev.accepted)

    def test_a_static_deck_takes_a_track_on_a_slot_not_on_a_header(self):
        t = self.deck()
        ok = self.ev(t, self.row_of(t, "LW 1"), mime=_urls(self.mp3))
        bad = self.ev(t, self.hdr_row(t, "LW"), mime=_urls(self.mp3))
        t.dragMoveEvent(ok)
        t.dragMoveEvent(bad)
        self.assertEqual((ok.accepted, bad.accepted), (True, False))


class DropInternalTest(_Base):

    def test_a_dance_drop_on_another_dance_reorders(self):
        t = self.deck()
        reorder = self.patch(t, "_reorder_dance")
        t.dance_drag = "LW"
        ev = self.ev(t, self.row_of(t, "TG 2"), source=t)
        t.dropEvent(ev)
        self.assertTrue(ev.accepted)
        reorder.assert_called_once_with("LW", "TG")
        ev = self.ev(t, self.row_of(t, "LW 3"), source=t)
        t.dropEvent(ev)
        self.assertFalse(ev.accepted)

    def test_a_wishlist_reorder_runs_on_the_next_tick(self):
        t = self.wishlist()
        calls = []
        self.patch(t, "_reorder_flat",
                   side_effect=lambda idx: calls.append(("flat", idx, t.drag_src_rows)))
        self.patch(t, "_swap_reorder",
                   side_effect=lambda row: calls.append(("swap", row, t.drag_src_rows)))
        t.drag_src_rows = [0]
        t.dropEvent(self.ev(t, 2, source=t))
        t.drag_src_rows = [1]
        t.dropEvent(self.ev(t, 2, source=t, mods=CTRL))
        self.assertEqual(calls, [])
        app.processEvents()
        self.assertEqual([c[0] for c in calls], ["flat", "swap"])
        self.assertEqual(calls[0][2], [0])
        self.assertEqual(calls[1][1:], (2, [1]))
        self.assertEqual(t.drag_src_rows, [])

    def test_a_warmup_reorder_uses_its_own_reorder(self):
        t = self.warmup()
        reorder = self.patch(t, "_reorder_warmup")
        t.drag_src_rows = [self.row_of(t, "LW 1")]
        t.dropEvent(self.ev(t, self.row_of(t, "SF 3"), source=t))
        app.processEvents()
        reorder.assert_called_once()

    def test_one_slot_moves_alone_several_move_as_a_block(self):
        t = self.deck(playlist={
            "Vorrunde": [[_e("LW", 1), _e("TG", 1)], [_e("LW", 2), _e("TG", 2)]],
            "Finale": [[_e("LW", 3), _e("TG", 3)], [_e("LW", 4), _e("TG", 4)]],
        }, heats=2)
        single = self.patch(t, "_move_or_swap_rows")
        block = self.patch(t, "_move_rows_block")
        src, dst = self.row_of(t, "LW 1"), self.row_of(t, "LW 3")
        t.drag_src_rows = [src]
        ev = self.ev(t, dst, source=t)
        t.dropEvent(ev)
        single.assert_called_once_with(src, dst)
        both = [src, self.row_of(t, "LW 2")]
        t.drag_src_rows = both
        t.dropEvent(self.ev(t, dst, source=t))
        block.assert_called_once_with(both, dst)
        t.drag_src_rows = [src]
        ev = self.ev(t, self.row_of(t, "TG 3"), source=t)
        t.dropEvent(ev)
        self.assertFalse(ev.accepted)


class DropOnWishlistTest(_Base):

    def setUp(self):
        self.toast = self.toasts()
        self.clean = self.patch(TableHost, "clean_wishlist_against_playlists", return_value=0)
        self.planned = self.patch(TableHost, "count_in_playlists", return_value=0)

    def test_nothing_droppable_is_refused(self):
        t = self.wishlist()
        ev = _Ev(mime=_urls(self.txt))
        t.dropEvent(ev)
        self.assertFalse(ev.accepted)

    def test_a_playlist_on_an_empty_wishlist_names_it(self):
        t = self.wishlist()
        t.load_wishlist([], play_cb=None, suggester=None)
        self.patch(t, "insert_drop_files", return_value=2)
        named = self.patch(TableHost, "name_after_playlist")
        t.dropEvent(_Ev(mime=_urls(self.m3u)))
        named.assert_called_once_with("Party")
        self.assertIn("Added 2 track(s)", self.toast.call_args.args[1])

    def test_from_another_wishlist_is_a_move_and_nothing_is_cleaned(self):
        """A drop no longer cleans the wishlist against the open playlists:
        the title just dropped would vanish again. 🧹 in the menu still does."""
        t, other = self.wishlist(), self.wishlist()
        other.drag_src_rows = [0]
        remove = self.patch(other, "remove_rows", return_value=True)
        self.patch(t, "insert_drop_files", return_value=1)
        t.dropEvent(_Ev(source=other, mime=_urls(self.mp3)))
        remove.assert_called_once_with([0], select_after=True)
        self.assertIn("Moved 1 track(s)", self.toast.call_args.args[1])
        self.clean.assert_not_called()

    def test_a_title_left_out_of_the_drop_stays_in_its_wishlist(self):
        """Review 2026-11-29: a "Skip" on the same-title question (or a
        cancelled read) lands fewer titles than were dragged, and every
        dragged row still left the source: the skipped title was in neither
        list."""
        src, dst = self.wishlist(), self.scanning_wishlist()
        src.drag_src_rows = [0, 1]

        def lands_the_first_only(files, at):
            dst.render_flat_entries([_e("LW", 1)])   # "TG 2": Skip
            return 1

        self.patch(dst, "insert_drop_files", side_effect=lands_the_first_only)
        dst.dropEvent(_Ev(source=src, mime=_urls(self.mp3, self.mp3_b)))
        self.assertEqual([e.title for e in src.wishlist_entries()], ["TG 2", "SF 3"])

    def test_a_move_between_wishlists_is_one_saved_state(self):
        """Every change callback snapshots the whole desk for ↶ Undo: one
        reported in between would hold the title in both lists."""
        src, dst = self.wishlist(), self.scanning_wishlist()
        self.resolves_to(dst, _e("LW", 1))
        seen = []

        def changed():
            seen.append(([e.title for e in dst.wishlist_entries()],
                         [e.title for e in src.wishlist_entries()]))

        src.set_change_callback(changed)
        dst.set_change_callback(changed)
        src.drag_src_rows = [0]
        dst.dropEvent(_Ev(source=src, mime=_urls(self.mp3)))
        self.assertEqual(set(map(repr, seen)), {repr((["LW 1"], ["TG 2", "SF 3"]))})

    def test_from_a_deck_its_slot_is_emptied_and_no_clean_runs(self):
        t, deck = self.wishlist(), self.deck()
        deck.drag_src_rows = [self.row_of(deck, "LW 1")]
        clear = self.patch(deck, "clear_slots_at", return_value=True)
        self.patch(t, "insert_drop_files", return_value=1)
        t.dropEvent(_Ev(source=deck, mime=_urls(self.mp3)))
        clear.assert_called_once_with({self.row_of(deck, "LW 1")}, select_after=True)
        self.clean.assert_not_called()

    def test_from_a_warmup_list_the_title_leaves_it_without_a_hole(self):
        """No grid stands behind a warm-up list: an emptied row there is a
        "⚠ No song found" hole nothing fills, gone again at the next edit."""
        t, warm = self.wishlist(), self.warmup()
        warm.drag_src_rows = [self.row_of(warm, "TG 2")]
        self.patch(t, "insert_drop_files", return_value=1)
        t.dropEvent(_Ev(source=warm, mime=_urls(self.mp3)))
        self.assertEqual([m.entry.title for _r, m in warm.row_meta.numbered()],
                         ["LW 1", "SF 3"])
        self.assertTrue(all(m.entry is not None
                            for m in warm.row_meta if m and not m.theme
                            and m.dance), "an emptied row is left in the list")
        self.assertIn("Moved 1 track(s)", self.toast.call_args.args[1])

    def test_ctrl_copies_from_another_wishlist(self):
        t, other = self.wishlist(), self.wishlist()
        other.drag_src_rows = [0]
        remove = self.patch(other, "remove_rows")
        self.patch(t, "insert_drop_files", return_value=1)
        t.dropEvent(_Ev(source=other, mime=_urls(self.mp3), mods=CTRL))
        remove.assert_not_called()
        self.assertIn("Added 1 track(s)", self.toast.call_args.args[1])

    def test_only_duplicates_say_so(self):
        t = self.scanning_wishlist(_e("LW", 1))
        self.resolves_to(t, _e("LW", 1))
        t.dropEvent(_Ev(mime=_urls(self.mp3)))
        self.assertIn("nothing added", self.toast.call_args.args[1])


class DropDuringTheScanTest(_Base):
    """Marcel, v1.5.1 fresh install, the library scan still running: a title
    dropped onto the EMPTY wishlist came back "unreadable", then the toast
    said it was already in the list — the list held nothing. A wishlist has
    no suggester until the scan ends, and without one no dropped file
    resolved at all."""

    def setUp(self):
        self.toast = self.toasts()
        self.info = self.patch(ask, "inform")

    def test_a_drop_during_the_scan_is_built_from_the_file(self):
        t = self.scanning_wishlist()
        lib = self.resolves_to(t, _e("LW", 9))
        t.dropEvent(_Ev(mime=_urls(self.mp3)))
        lib.entry_for.assert_called_once_with(self.mp3, "the cache")
        self.assertEqual([e.title for e in t.wishlist_entries()], ["LW 9"])
        self.assertIn("Added 1 track(s)", self.toast.call_args.args[1])
        self.info.assert_not_called()

    def test_an_unreadable_file_is_not_called_a_duplicate(self):
        t = self.scanning_wishlist()
        self.resolves_to(t, None)
        t.dropEvent(_Ev(mime=_urls(self.mp3)))
        self.info.assert_called_once()
        self.assertFalse(any("nothing added" in str(c.args[1])
                             for c in self.toast.call_args_list))

    def test_a_title_already_in_a_playlist_is_dropped_with_a_hint(self):
        """"If the playlist already contains the title, still allow the drop
        and show only a toast hint"."""
        t = self.scanning_wishlist()
        self.resolves_to(t, _e("LW", 9))
        planned = self.patch(TableHost, "count_in_playlists", return_value=1)
        t.dropEvent(_Ev(mime=_urls(self.mp3)))
        self.assertEqual([e.title for e in t.wishlist_entries()], ["LW 9"])
        self.assertEqual([e.title for e in planned.call_args.args[0]], ["LW 9"])
        msg = self.toast.call_args.args[1]
        self.assertIn("Added 1 track(s)", msg)
        self.assertIn("1 already in a playlist", msg)


class DropOnDeckTest(_Base):

    def setUp(self):
        self.toast = self.toasts()

    def test_an_empty_deck_builds_from_the_drop(self):
        t = self.table()
        self.patch(t, "_can_dynamic_drop", return_value=True)
        build = self.patch(t, "_dynamic_drop", return_value=None)
        move = self.patch(t, "_move_from_drag_source")
        self.patch(t, "_planned_keys", return_value={"k"})
        ev = _Ev(mime=_urls(self.mp3), y=5, mods=CTRL)
        t.dropEvent(ev)
        self.assertTrue(ev.accepted)
        build.assert_called_once_with(ev, -1, replace=True)
        move.assert_called_once_with(ev, pre_planned={"k"})

    def test_an_empty_deck_refuses_what_cannot_go_dynamic(self):
        t = self.table()
        self.patch(t, "_can_dynamic_drop", return_value=False)
        build = self.patch(t, "_dynamic_drop")
        ev = _Ev(mime=_urls(self.mp3), y=5)
        t.dropEvent(ev)
        self.assertFalse(ev.accepted)
        build.assert_not_called()

    def test_a_playlist_without_a_loader_is_refused(self):
        t = self.deck()
        ev = self.ev(t, self.row_of(t, "LW 1"), mime=_urls(self.m3u))
        t.dropEvent(ev)
        self.assertFalse(ev.accepted)

    def test_several_tracks_fill_the_free_slots_and_say_what_was_skipped(self):
        t = self.deck()
        row = self.row_of(t, "LW 1")
        self.patch(t, "_replace_row_with_path", return_value=True)
        fill = self.patch(t, "_fill_empty_slots_with", return_value=[row + 3])
        move = self.patch(t, "_move_from_drag_source")
        marks = self.patch(t, "_probe_then_mark")
        ev = self.ev(t, row, mime=_urls(self.mp3, self.mp3_b, self.mp3_c))
        t.dropEvent(ev)
        self.assertTrue(ev.accepted)
        fill.assert_called_once_with([self.mp3_b, self.mp3_c], row + 1)
        msg = self.toast.call_args.args[1]
        self.assertIn("Placed 2 track(s)", msg)
        self.assertIn("1 skipped", msg)
        move.assert_called_once()
        app.processEvents()
        marks.assert_called_once_with([row, row + 3])

    def test_a_drop_beside_the_grid_is_refused(self):
        t = self.deck()
        ev = _Ev(mime=_urls(self.mp3), y=t.rowViewportPosition(t.rowCount() - 1) * 50)
        t.dropEvent(ev)
        self.assertFalse(ev.accepted)


class DropOnWarmupTest(_Base):

    def setUp(self):
        self.toast = self.toasts()
        self.t = self.warmup()
        self.move = self.patch(self.t, "_move_from_drag_source")

    def test_a_wish_is_inserted_and_the_rounds_recut(self):
        insert = self.patch(self.t, "_insert_warmup_files", return_value=1)
        row = self.row_of(self.t, "TG 2")
        ev = self.ev(self.t, row, mime=_urls(self.mp3))
        self.t.dropEvent(ev)
        self.assertTrue(ev.accepted)
        insert.assert_called_once_with([self.mp3], self.t._drop_index(ev))
        self.move.assert_called_once()
        self.assertIn("rounds re-cut", self.toast.call_args.args[1])

    def test_a_running_order_just_adds(self):
        self.patch(self.t, "_insert_warmup_files", return_value=1)
        self.t.player_list = True
        self.t.dropEvent(self.ev(self.t, 1, mime=_urls(self.mp3)))
        self.assertNotIn("rounds re-cut", self.toast.call_args.args[1])

    def test_a_wish_already_there_adds_nothing(self):
        def held(*_a):
            self.t.drop_held = 1
            return 0
        self.patch(self.t, "_insert_warmup_files", side_effect=held)
        self.t.dropEvent(self.ev(self.t, 1, mime=_urls(self.mp3)))
        self.assertIn("nothing added", self.toast.call_args.args[1])
        self.move.assert_not_called()

    def test_nothing_to_insert_is_refused(self):
        ev = self.ev(self.t, 1, mime=_urls(self.txt))
        self.t.dropEvent(ev)
        self.assertFalse(ev.accepted)


class MoveIsOneStepTest(_Base):
    """Every change callback snapshots the whole desk for ↶ Undo: one reported
    halfway through a move would hold the title in both lists."""

    def watch(self, *tables):
        seen = []

        def changed():
            seen.append(tuple(tuple(e.title for e in t.row_meta.entries()) for t in tables))

        for t in tables:
            t.set_change_callback(changed)
        return seen

    # ===== Acceptance criteria =====

    def test_a_wish_moved_onto_a_party_list_is_one_saved_state(self):
        self.toasts()
        src, dst = self.wishlist(_e("CC", 7), _e("RB", 8)), self.warmup()
        self.resolves_to(dst, _e("CC", 7))
        seen = self.watch(dst, src)
        src.drag_src_rows = [0]
        dst.dropEvent(self.ev(dst, self.row_of(dst, "TG 2"), source=src, mime=_urls(self.mp3)))
        app.processEvents()
        self.assertTrue(seen)
        self.assertEqual({s[1] for s in seen}, {("RB 8",)})


class WarmupSwapTest(_Base):

    # ===== Acceptance criteria =====

    def test_a_swap_of_two_dances_leaves_rows_and_strips_as_a_fresh_list_has_them(self):
        t = self.warmup()
        a, b = t.row_meta.song_rows()[:2]
        t._swap_song_rows(a, b)
        self.assertEqual([(m.dance, m.entry.dance) for _r, m in t.row_meta.numbered()],
                         [("TG", "TG"), ("LW", "LW"), ("SF", "SF")])
        fresh = self.table()
        fresh.load_warmup([_e("TG", 2), _e("LW", 1), _e("SF", 3)], "Eintanzen",
                          style="", dance_class="S", relax=True,
                          play_cb=lambda *a: None, suggester=None)
        self.assertEqual(t.hdr_base_text, fresh.hdr_base_text)


class FillAndMarkTest(_Base):

    def test_extra_tracks_go_into_the_first_free_slot_of_their_dance(self):
        t = self.deck(playlist={
            "Vorrunde": [[_e("LW", 1), None]],
            "Finale": [[None, _e("TG", 4)]],
        })
        tg_free = next(r for r, m in enumerate(t.row_meta)
                       if m and m.entry is None and m.dance == "TG")
        lw_free = next(r for r, m in enumerate(t.row_meta)
                       if m and m.entry is None and m.dance == "LW")
        self.patch(t, "_entries_for_paths",
                   return_value=[_e("TG", 9), _e("LW", 9), _e("SF", 9)])
        replace = self.patch(t, "_replace_row_with_path", return_value=True)
        # Scanning starts below the Finale LW slot, so the TG slot above is
        # reached by wrapping round to the top.
        placed = t._fill_empty_slots_with([self.mp3, self.mp3_b, self.mp3_c], lw_free + 1)
        self.assertEqual(placed, [tg_free, lw_free])
        self.assertEqual(replace.call_count, 2)

    def test_the_drop_check_waits_for_the_probes_off_the_gui_thread(self):
        # Review P7: the marks probed the dropped files' silences and noise
        # floor with ffmpeg inline, on the GUI thread. The window probes them
        # in the background first; the marks follow when it is done.
        t = self.deck()
        row = self.row_of(t, "LW 1")
        self.patch(t, "_replace_row_with_path", return_value=True)
        marks = self.patch(t, "_mark_drop_issues")
        probe = self.patch(TableHost, "probe_tracks")
        t.dropEvent(self.ev(t, row, mime=_urls(self.mp3)))
        app.processEvents()
        marks.assert_not_called()
        entries, done = probe.call_args.args
        self.assertEqual([e.title for e in entries], ["LW 1"])
        done()
        marks.assert_called_once_with([row])

    def test_the_issue_toast_is_deduplicated_and_capped(self):
        t = self.deck()
        self.patch(t, "refresh_issue_marks", return_value={
            1: ["shared", "a", "b", "c"], 2: ["shared", "d", "e", "f", "g"]})
        toast = self.toasts()
        t._mark_drop_issues([1, 2])
        text = toast.call_args.args[1]
        self.assertEqual(text.count("shared"), 1)
        self.assertIn("plus 2 more", text)

    def test_no_issues_no_toast(self):
        t = self.deck()
        self.patch(t, "refresh_issue_marks", return_value={})
        toast = self.toasts()
        t._mark_drop_issues([1])
        toast.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
