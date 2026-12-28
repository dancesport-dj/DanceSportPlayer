#!/usr/bin/env python3
"""Tests for putting a saved session back on the desk.

Run:  py -m unittest tests.gui.test_restore_env -v

An env has two readers — the startup restore and every undo/redo — and they
were two copies of the same forty lines. They are one method now, so what one
of them can do the other can too, and a piece of the session that comes back in
a fresh start comes back in an undo. Both are asked here, over the same env.
"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

# Offscreen BEFORE any QApplication exists, and state files into a temp dir (the
# gui modules resolve those at import time — see test_gui_smoke.py).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_restore_"))

from PySide6.QtWidgets import QApplication

import dancesport_gui as gui
from gui import dialogs
from gui.window import main_restore
from planner.models import MusicEntry
from planner.music import paths
from tests.qt_test_support import reap_widget, stub_window_startup

# A session with no tracks in it: everything below is about the state AROUND the
# songs — titles, the two view shapes, the 📅 tab, the 🔒/🔓/✋ toggles — which
# is the half both readers used to restore in their own words.
ENV = {
    "deck_count": 4,
    "wish_state": 2,
    "day_tab": "Herbstpokal",
    "names": {"deck_a": "HGR B Latein", "day_c": "Nachmittag",
              "wishlist2": "⭐  Ideen"},
    "deck_modes": {"deck_b": "free", "day_a": "dynamic"},
}


class _WindowCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        # No real scan: on CI's empty music folder it finished at once, and the
        # window being reaped ran the startup restore of the shared autosave.
        stub_window_startup(cls, {"app_mode": "both"})

    def _win(self):
        win = gui.MainWindow()
        win.loading_dlg.accept()      # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, win)
        return win


class RestoreEnvTest(_WindowCase):
    """What one env puts back, whichever reader ran it."""

    def setUp(self):
        self.win = self._win()
        self.win._restore_env(dict(ENV), deck_modes=True)

    def test_the_deck_view_comes_back(self):
        self.assertEqual(self.win._deckset.deck_count, 4)

    def test_the_wishlist_view_comes_back(self):
        self.assertEqual(self.win.wish_state, 2)

    def test_the_competition_name_on_the_day_tab_comes_back(self):
        self.assertEqual(self.win.day_tab_title, "Herbstpokal")

    def test_every_renamed_list_comes_back_named(self):
        """A deck, a 📅 day deck and a wishlist — three different lists reached
        through one walk, where a key that got left out of it means a list that
        silently loses its title."""
        self.assertEqual(self.win.deck(self.win._deckset.tableA).name, "HGR B Latein")
        self.assertEqual(self.win.deck(self.win._deckset.day_decks[2]).name,
                         "Nachmittag")
        self.assertEqual(self.win.deck(self.win._deckset.wishlist2).name, "⭐  Ideen")

    def test_the_toggle_of_a_deck_that_came_back_empty_is_replayed(self):
        """An empty deck carries no state of its own to hold its mode."""
        self.assertEqual(self.win._deck_own_mode(self.win._deckset.tableB), "free")
        self.assertEqual(self.win._deck_own_mode(self.win._deckset.day_decks[0]),
                         "dynamic")

    def test_deck_a_is_left_in_front(self):
        """Restoring the later decks leaves the window's globals theirs."""
        self.assertIs(self.win._deckset.table, self.win._deckset.tableA)


class ReaderParityTest(_WindowCase):
    """The two readers of an env, over the same env."""

    def _restored(self):
        """Through the startup path: the autosave file is all there is."""
        win = self._win()
        self.addCleanup(setattr, main_restore, "load_autosave",
                        main_restore.load_autosave)
        main_restore.load_autosave = lambda: dict(ENV)
        win.library.lib = win.library.lib or object()   # the restore is skipped without one
        win._restore_playlist()
        return win

    def _applied(self):
        """Through the undo path: the env is the whole truth about a moment."""
        win = self._win()
        win._apply_env(dict(ENV))
        return win

    def test_both_readers_bring_back_the_same_titles(self):
        for win in (self._restored(), self._applied()):
            self.assertEqual(win.deck(win._deckset.tableA).name, "HGR B Latein")
            self.assertEqual(win.deck(win._deckset.wishlist2).name, "⭐  Ideen")

    def test_both_readers_bring_back_the_same_views(self):
        for win in (self._restored(), self._applied()):
            self.assertEqual(win._deckset.deck_count, 4)
            self.assertEqual(win.wish_state, 2)
            self.assertEqual(win.day_tab_title, "Herbstpokal")

    def test_an_undo_to_a_session_without_wishlists_shows_one(self):
        """The undo reader has no "unsaid means unchanged": an env that says
        nothing about the wishlist view is a moment that had one wishlist."""
        win = self._win()
        win._set_wish_state(3)
        win._apply_env({"deck_count": 1})
        self.assertEqual(win.wish_state, 1)

    def test_a_startup_from_a_file_that_says_nothing_leaves_the_view_alone(self):
        """A pre-wish_state autosave must not blow the wishlists away."""
        win = self._win()
        win._set_wish_state(3)
        self.addCleanup(setattr, main_restore, "load_autosave",
                        main_restore.load_autosave)
        main_restore.load_autosave = lambda: {"deck_count": 1}
        win.library.lib = win.library.lib or object()
        win._restore_playlist()
        self.assertEqual(win.wish_state, 3)


class EmptyDayTabTest(_WindowCase):
    """Marcel: "can a new tournament tab saved to the json?" A 📅 tab opened
    by hand under a competition name holds no tracks yet — the name alone has
    to come back after a restart, and on an undo."""

    def _opened(self):
        win = self._win()
        win._deckset.deck_count = 4
        win._set_day_tab_title("Herbstpokal")
        win.day_tab_keep = True
        win._apply_deck_view()
        return win

    def test_the_snapshot_says_the_tab_is_open(self):
        self.assertTrue(self._opened()._build_env()["day_tab_keep"])

    def test_an_empty_session_with_the_tab_is_written(self):
        from gui.window import main_persist
        saved = []
        self.addCleanup(setattr, main_persist, "save_autosave",
                        main_persist.save_autosave)
        main_persist.save_autosave = saved.append
        self._opened()._autosave_playlist()
        self.assertTrue(saved and saved[-1]["day_tab_keep"])

    def test_both_readers_bring_the_empty_tab_back(self):
        env = dict(ENV, day_tab_keep=True)
        self.addCleanup(setattr, main_restore, "load_autosave",
                        main_restore.load_autosave)
        main_restore.load_autosave = lambda: dict(env)
        started = self._win()
        started.library.lib = started.library.lib or object()
        started._restore_playlist()
        undone = self._win()
        undone._apply_env(dict(env))
        for win in (started, undone):
            self.assertTrue(win.grid.deck_tabs.isTabVisible(2))
            self.assertEqual(win.grid.deck_tabs.tabText(2), "📅 Herbstpokal")

    def test_a_snapshot_without_it_closes_the_tab(self):
        """An undo to a moment before the tab was opened takes it away again."""
        win = self._opened()
        win._apply_env(dict(ENV))
        self.assertFalse(win.grid.deck_tabs.isTabVisible(2))


HERE = r"F:\my music\tanzcds\WW\Mondschein.mp3"
GONE = r"F:\my music\tanzcds\LW\Weg.mp3"


def _found_unless_gone(path):
    if path == GONE:
        return None
    return MusicEntry(path=Path(path), title=Path(path).stem, dance="WW", bpm=None)


class IncompleteRestoreTest(_WindowCase):
    """F: unplugged at launch: its tracks cannot come back, and the first edit
    wrote the thinned-out desk over the one autosave that still had them."""

    def setUp(self):
        # The state dir is shared by every worker of the run: a copy another
        # test's window kept, even while this one runs, is no copy of this
        # test's. So the autosave and its copies live in a folder of its own.
        folder = Path(tempfile.mkdtemp(prefix="dp_restore_autosave_"))
        patcher = mock.patch.object(dialogs.AUTOSAVE, "root", lambda: folder)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.kept = dialogs.autosave_kept_path()

    def _launch(self, env, resolve=_found_unless_gone):
        dialogs.AUTOSAVE.write(env)
        self.before = dialogs.AUTOSAVE.path.read_bytes()
        win = self._win()
        win.library.lib = win.library.lib or object()
        win._resolve_entry = resolve
        win._restore_playlist()
        return win

    def test_a_restore_that_lost_tracks_keeps_the_saved_session(self):
        win = self._launch({"version": 4, "wishlist": [HERE, GONE]})
        win._autosave_playlist()          # the first edit after the launch
        self.assertEqual(self.kept.read_bytes(), self.before)

    def test_tracks_found_in_the_moved_library_are_not_called_lost(self):
        """Review 2026-12-07: the check compared the saved paths with the
        paths they came back under, so after a library move every track was
        "not found" and the session was kept aside for nothing."""
        moved = r"Q:\new home\WW\Mondschein.mp3"

        class _Lib:
            def entry_for(self, path, cache, require_file=True):
                return (MusicEntry(path=Path(path), title="Mondschein", dance="WW", bpm=None)
                        if str(path) == moved else None)

        dialogs.AUTOSAVE.write({"version": 4, "wishlist": [HERE]})
        win = self._win()
        win.library.lib = win.library.lib or object()
        win.library.resolver = _Lib
        with mock.patch.object(main_restore, "resolve_file",
                               lambda path, _settings: Path(moved) if path == HERE else None):
            win._restore_playlist()
        self.assertEqual(win._build_env()["wishlist"], [moved])
        self.assertFalse(self.kept.exists())

    def _message_for_lost(self, lost):
        def resolve(path):
            return None if path == lost else _found_unless_gone(path)
        win = self._launch({"version": 4, "wishlist": [HERE, lost]}, resolve=resolve)
        return win.statusBar().currentMessage()

    def test_tracks_lost_on_a_drive_that_is_there_are_not_blamed_on_the_drive(self):
        """Deleted files and another PC's paths were all put down to an
        unplugged music drive."""
        lost = str(Path(tempfile.gettempdir()) / "deleted since" / "Weg.mp3")
        message = self._message_for_lost(lost)
        self.assertIn("1 saved track", message)
        self.assertNotIn("drive", message)

    @unittest.skipUnless(sys.platform == "win32", "drive letters are Windows'")
    def test_tracks_lost_on_a_drive_that_is_gone_ask_for_the_drive(self):
        letter = next(c for c in "QRSTUVWXYZ" if not Path(f"{c}:\\").exists())
        message = self._message_for_lost(f"{letter}:\\music\\Weg.mp3")
        self.assertIn("1 saved track", message)
        self.assertIn("drive", message)

    def test_a_number_where_a_track_was_saved_does_not_stop_the_start(self):
        """A damaged autosave with a number in place of a path: the lost-track
        message took it for a path, raised outside the restore's guard, and
        the window stayed behind the splash (test_state_files_fuzz).

        Version 1 is the one-playlist file, so deck_a does not come back and
        both of its entries count as lost."""
        grid = {"0": {"0": HERE, "1": -3.8e184}}
        win = self._launch({"version": 1, "deck_a": {
            "mode": "Favorites", "style": "Standard", "dances": ["LW", "WW"],
            "rounds": [{"name": "Vorrunde", "heats": 1, "grid": grid}]}})
        self.assertIn("2 saved track", win.statusBar().currentMessage())
        self.assertEqual(self.kept.read_bytes(), self.before)

    def test_a_number_where_the_mode_was_saved_does_not_stop_the_start(self):
        """A damaged autosave with a huge number as the deck's mode: the mode
        combo's findData raised OverflowError and the window stayed behind
        the splash (test_state_files_fuzz)."""
        win = self._launch({"version": 4, "deck_a": {
            "mode": "Favorites", "ui_mode": 9_223_388_746_743_283_712,
            "style": "Latin", "dance_class": "S", "age": "Hauptgruppe",
            "dances": ["SA", "CC"],
            "rounds": [{"name": "Vorrunde", "heats": 1, "grid": {"0": {"0": HERE}}}]}})
        win._show_deck_ctx(win._deckset.table)
        self.assertEqual(win.cfg.mode_combo.currentData(), "Favorites")

    def test_a_second_incomplete_restore_does_not_overwrite_the_first_copy(self):
        """The first copy is the full session. The desk the first launch wrote
        back is the thinned one; a second launch with the drive still gone
        copied THAT over it."""
        win = self._launch({"version": 4, "wishlist": [HERE, GONE]})
        win._autosave_playlist()
        full = self.before
        self.assertEqual(self.kept.read_bytes(), full)

        thin = {"version": 4, "wishlist": [HERE], "note": "thinned"}
        win2 = self._launch({**thin, "wishlist": [HERE, GONE]})
        win2._autosave_playlist()
        self.assertEqual(self.kept.read_bytes(), full)
        others = [p for p in self.kept.parent.glob(
            self.kept.stem + "*.json") if p != self.kept]
        self.addCleanup(lambda: [p.unlink(missing_ok=True) for p in others])
        self.assertEqual([p.read_bytes() for p in others], [self.before])

    def test_the_same_session_kept_twice_is_one_copy(self):
        self._launch({"version": 4, "wishlist": [HERE, GONE]})
        first = dialogs.keep_autosave_copy()
        again = dialogs.keep_autosave_copy()
        self.assertEqual(first, again)
        self.assertEqual(list(self.kept.parent.glob(self.kept.stem + "*.json")),
                         [self.kept])

    def test_an_older_copy_that_cannot_be_read_does_not_stop_the_new_one(self):
        """A locked older copy ended the whole thing: nothing was kept, and the
        thinned desk went over the good autosave (DA7)."""
        self._launch({"version": 4, "wishlist": [HERE, GONE]})
        locked = self.kept
        self.assertTrue(locked.exists())
        dialogs.AUTOSAVE.write({"version": 4, "note": "the next session"})
        read = Path.read_bytes

        def read_bytes(path):
            if path == locked:
                raise PermissionError("locked by the virus scanner")
            return read(path)

        with mock.patch.object(Path, "read_bytes", read_bytes):
            kept = dialogs.keep_autosave_copy()
        self.assertIsNotNone(kept)
        self.addCleanup(kept.unlink, missing_ok=True)
        self.assertNotEqual(kept, locked)
        self.assertEqual(kept.read_bytes(), dialogs.AUTOSAVE.path.read_bytes())

    def test_only_the_newest_kept_sessions_stay(self):
        """Every launch with tracks missing kept one more copy, and none was
        ever removed: they piled up beside the autosave."""
        pattern = self.kept.stem + "*.json"
        self.addCleanup(lambda: [p.unlink(missing_ok=True)
                                 for p in self.kept.parent.glob(pattern)])
        sessions = [{"version": 4, "note": n} for n in range(dialogs.KEPT_RESTORE_COPIES + 3)]
        for age, env in enumerate(sessions):
            dialogs.AUTOSAVE.write(env)
            stamp = 1_700_000_000 + age * 60      # copy2 carries the autosave's time
            os.utime(dialogs.AUTOSAVE.path, (stamp, stamp))
            dialogs.keep_autosave_copy()
        left = sorted(json.loads(p.read_text(encoding="utf-8"))["note"]
                      for p in self.kept.parent.glob(pattern))
        newest = [env["note"] for env in sessions[-dialogs.KEPT_RESTORE_COPIES:]]
        self.assertEqual(left, newest)

    def test_an_autosave_of_an_unknown_version_is_kept_aside(self):
        """A newer build's file is not restored, and the first edit would write
        the default desk over it."""
        win = self._launch({"version": 99, "wishlist": [HERE]})
        win._autosave_playlist()
        self.assertEqual(self.kept.read_bytes(), self.before)

    def test_one_bad_part_does_not_cost_the_rest_of_the_desk(self):
        """Review 2026-11-29: a round without a name raised out of deck A's
        restore and everything after it (the wishlists, the names, the views)
        stayed empty; the next edit then wrote the thinned desk."""
        win = self._launch({
            "version": 4,
            "deck_a": {"mode": "Favorites", "style": "Standard", "dances": ["LW"],
                       "rounds": [{"heats": 1, "grid": {}}]},
            "wishlist": [HERE],
            "names": {"deck_b": 5, "wishlist": "Wünsche"},
            "m3u_paths": {"deck_a": 5},
            "wish_state": "x"})
        self.assertEqual(win._build_env()["wishlist"], [HERE])
        self.assertEqual(win.deck(win._deckset.wishlists[0]).name, "Wünsche")
        self.assertEqual(self.kept.read_bytes(), self.before)

    def test_a_saved_playlist_file_must_be_a_local_m3u(self):
        """Review 2026-11-29: a deck's file is where "save to its file"
        writes, and a hand-edited or foreign autosave could point it at any
        file, or at someone else's share."""
        win = self._launch({
            "version": 4, "wishlist": [HERE],
            "m3u_paths": {"deck_a": r"C:\lists\a.m3u", "deck_b": r"C:\app\run.py",
                          "deck_c": r"\\evil\share\c.m3u", "deck_d": 5,
                          "wishlist": r"C:\lists\w.m3u8"}})
        decks = win._deckset.decks
        self.assertEqual(decks[0].m3u_path, Path(r"C:\lists\a.m3u"))
        self.assertEqual([t.m3u_path for t in decks[1:4]], [None, None, None])
        self.assertEqual(win._deckset.wishlists[0].m3u_path, Path(r"C:\lists\w.m3u8"))
        self.assertEqual(win._build_env()["wishlist"], [HERE])

    def test_a_playlist_file_on_the_users_own_share_is_kept(self):
        own = r"\\nas\music\lists\a.m3u"
        self.addCleanup(setattr, paths, "own_shares", paths.own_shares)
        with mock.patch.object(gui, "set_own_shares", lambda settings: paths.set_own_shares(
                {**settings, "library_dir": r"\\nas\music"})):
            win = self._launch({"version": 4, "wishlist": [HERE],
                                "m3u_paths": {"deck_a": own}})
        self.assertEqual(win._deckset.decks[0].m3u_path, Path(own))

    def test_a_complete_restore_keeps_no_copy(self):
        win = self._launch({"version": 4, "wishlist": [HERE]})
        # Red on CI only (64d53d2), never here: the status bar says whether
        # the restore raised or lost a track.
        self.assertFalse(self.kept.exists(), win.statusBar().currentMessage())

    def test_a_restore_that_failed_keeps_the_saved_session(self):
        def fail(path):
            raise OSError("the drive went away")
        self._launch({"version": 4, "wishlist": [HERE]}, resolve=fail)
        self.assertEqual(self.kept.read_bytes(), self.before)


class DamagedRestoreTest(_WindowCase):
    """#22/#23/#26: a damaged autosave, a snapshot that will not apply, and a
    desk that cannot be written down are three different faults. Each says so,
    none of them stops the start, none is blamed on the music drive."""

    def setUp(self):
        self.kept = dialogs.autosave_kept_path()
        for path in (dialogs.AUTOSAVE.path, self.kept):
            path.unlink(missing_ok=True)
            self.addCleanup(path.unlink, missing_ok=True)

    def _launch(self, env):
        dialogs.AUTOSAVE.write(env)
        win = self._win()
        win.library.lib = win.library.lib or object()
        win._resolve_entry = _found_unless_gone
        win._restore_playlist()
        return win

    def test_a_file_with_wrong_containers_does_not_stop_the_start(self):
        win = self._launch({"version": 1, "deck_a": {"rounds": "oops"},
                            "warmup": ["a"], "wishlist": "abc"})
        self.assertFalse(win.restoring)

    def test_a_desk_that_cannot_be_written_down_is_not_blamed_on_the_drive(self):
        dialogs.AUTOSAVE.write({"version": 4, "wishlist": [HERE]})
        win = self._win()
        win.library.lib = win.library.lib or object()
        win._resolve_entry = _found_unless_gone
        win._build_env = lambda: None
        win._restore_playlist()
        self.assertNotIn("drive", win.statusBar().currentMessage())
        self.assertFalse(self.kept.exists())

    def test_a_snapshot_that_will_not_apply_is_not_written_to_disk(self):
        win = self._win()
        before = {"version": 4, "wishlist": [HERE]}
        dialogs.AUTOSAVE.write(before)
        on_disk = dialogs.AUTOSAVE.path.read_bytes()

        def boom(*a, **k):
            raise ValueError("bad snapshot")
        win._restore_env = boom
        self.assertFalse(win._apply_env({"version": 4, "wishlist": [GONE]}))
        self.assertEqual(dialogs.AUTOSAVE.path.read_bytes(), on_disk)

    def test_a_snapshot_that_will_not_apply_keeps_the_file_aside(self):
        """The desk is half-wiped by then, and the next edit autosaves it over
        the file: the copy aside is the one way back to the state before."""
        win = self._win()
        dialogs.AUTOSAVE.write({"version": 4, "wishlist": [HERE]})
        on_disk = dialogs.AUTOSAVE.path.read_bytes()

        def boom(*a, **k):
            raise ValueError("bad snapshot")
        win._restore_env = boom
        self.assertFalse(win._apply_env({"version": 4, "wishlist": [GONE]}))
        self.assertEqual(self.kept.read_bytes(), on_disk)
        self.assertIn(self.kept.name, win.statusBar().currentMessage())

    def test_a_snapshot_that_came_back_in_part_says_so_and_keeps_the_file(self):
        """A part the undo could not bring back was dropped without a word,
        the good snapshot went to disk and the next edit wrote the thinned
        desk over it."""
        win = self._win()
        dialogs.AUTOSAVE.write({"version": 4, "wishlist": [HERE]})
        on_disk = dialogs.AUTOSAVE.path.read_bytes()
        win._restore_env = lambda *a, **k: ["deck_b"]
        self.assertFalse(win._apply_env({"version": 4, "wishlist": [GONE]}))
        self.assertEqual(dialogs.AUTOSAVE.path.read_bytes(), on_disk)
        self.assertEqual(self.kept.read_bytes(), on_disk)
        self.assertIn("deck_b", win.statusBar().currentMessage())

    def test_a_snapshot_that_applies_keeps_nothing_aside(self):
        self.assertTrue(self._win()._apply_env(dict(ENV)))
        self.assertFalse(self.kept.exists())

    def test_a_snapshot_that_applies_reports_it(self):
        self.assertTrue(self._win()._apply_env(dict(ENV)))

    def test_a_failed_undo_steps_the_timeline_back_and_toasts_no_success(self):
        win = self._win()
        win.undo_timeline.seed({"v": 1})
        win.undo_timeline.push({"v": 2})
        win._apply_env = lambda env: False
        win._undo()
        self.assertEqual(win.undo_timeline.current, {"v": 2})
        self.assertNotIn("Undo", win.statusBar().currentMessage())


class _CountingLibrary:
    """Answers every path, and counts how often each one was asked for."""

    def __init__(self):
        self.asked: list[str] = []

    def entry_for(self, path, cache=None, *, require_file=False):
        self.asked.append(str(path))
        return _found_unless_gone(str(path))


class ResolveOnceTest(_WindowCase):
    """A title outside the library is rebuilt from its file — tags, edits,
    popularity, cached features — every time it is resolved. The Eintanzen
    panel and a wishlist name the titles of a deck again, so a startup built
    339 of them for 229 different files, in front of the splash."""

    def test_a_path_named_twice_in_one_env_is_resolved_once(self):
        win = self._win()
        lib = _CountingLibrary()
        win.library.lib = lib
        win._restore_env({"wishlist": [HERE, GONE], "wishlist2": [HERE, GONE],
                          "warmup": {"paths": [HERE]}})
        self.assertEqual(sorted(lib.asked), sorted([HERE, GONE]))

    def test_the_next_restore_asks_again(self):
        """Only within one restore: a file re-tagged in between must show it."""
        win = self._win()
        lib = _CountingLibrary()
        win.library.lib = lib
        win._restore_env({"wishlist": [HERE]})
        win._restore_env({"wishlist": [HERE]})
        self.assertEqual(lib.asked, [HERE, HERE])
        win._resolve_entry(HERE)
        self.assertEqual(lib.asked, [HERE, HERE, HERE])


class UndoDeckModeTest(_WindowCase):

    def test_an_empty_deck_keeps_its_mode_through_an_undo(self):
        """Review 2026-11-29: an undo blanks every deck back to 🔒 static and
        only the startup replayed the 🔓/✋ of a deck that holds nothing, so
        any Ctrl+Z, and the undo of the toggle itself, lost it."""
        win = self._win()
        deck_c = win._deckset.decks[2]
        deck_c.enter_dynamic(win._current_capacity())
        env = win._build_env()
        self.assertEqual(env["deck_modes"]["deck_c"], "dynamic")
        win._apply_env(env)
        self.assertEqual(win._deck_own_mode(deck_c), "dynamic")

    def test_the_deck_in_focus_stays_the_one_worked_on(self):
        """Review 2026-11-29: every undo made deck A the deck Generate and the
        settings work on, while Ctrl+S and Clear still went to the list in
        focus: two decks answered to "this one"."""
        win = self._win()
        deck_c = win._deckset.decks[2]
        win._on_table_focused(deck_c)
        win._apply_env(win._build_env())
        self.assertIs(win._deckset.table, deck_c)
        self.assertIs(win.focused_table, deck_c)


def _song(name, dance="CC"):
    path = f"/music/{dance}/{name}.mp3"
    return MusicEntry(path=Path(path), title=name, dance=dance, bpm=None)


class UndoKeepsPlayingTest(_WindowCase):
    """Ctrl+Z on another deck mid-heat: every deck is blanked and rebuilt, and
    blanking the playing deck stopped the floor's music and cued its first
    title instead."""

    def setUp(self):
        self.win = win = self._win()
        win._resolve_entry = lambda p: MusicEntry(
            path=Path(p), title=Path(p).stem, dance="CC", bpm=None)
        self.a, self.b = win._deckset.tableA, win._deckset.tableB
        self.a.load_player_list([_song("Cha One"), _song("Cha Two")], "Party",
                                play_cb=None)
        self.b.load_player_list([_song("Rumba")], "Next", play_cb=None)
        self.env = win._build_env()
        # Cha Two plays from deck A; then deck B gets the edit that is undone.
        self.playing = Path("/music/CC/Cha Two.mp3")
        win.desks[0]._playback.path = self.playing
        self.a.current_play_row = self._row_of(self.a, "Cha Two")
        self.b.load_player_list([_song("Samba", "SA")], "Next", play_cb=None)
        self.calls = []
        win._play_on_desk = lambda path, *a, **kw: self.calls.append(path)

    @staticmethod
    def _row_of(table, title):
        return next(r for r, m in table.row_meta.numbered()
                    if m.entry is not None and m.entry.title == title)

    def _marked(self, table):
        m = table.row_meta.at(table.current_play_row)
        return m.entry.title if m is not None and m.entry else None

    def test_the_music_is_not_stopped(self):
        self.win._apply_env(self.env)
        self.assertEqual(self.calls, [])

    def test_the_marker_stays_on_the_playing_title(self):
        self.win._apply_env(self.env)
        self.assertEqual(self._marked(self.a), "Cha Two")
        self.assertEqual(self._marked(self.b), None)

    def test_the_undo_brought_back_the_other_deck(self):
        self.win._apply_env(self.env)
        self.assertEqual([m.entry.title for _, m in self.b.row_meta.numbered()
                          if m.entry is not None], ["Rumba"])

    def test_a_wishlist_keeps_its_marker_too(self):
        win = self.win
        wl = win._deckset.wishlists[0]
        wl.load_wishlist([_song("Jive", "JV")], play_cb=None, suggester=None)
        env = win._build_env()
        # Jive now plays from the wishlist: the player is on it, deck A is idle.
        win.desks[0]._playback.path = Path("/music/JV/Jive.mp3")
        self.a.current_play_row = -1
        wl.current_play_row = self._row_of(wl, "Jive")
        win._apply_env(env)
        self.assertEqual(self.calls, [])
        self.assertEqual(self._marked(wl), "Jive")

    def test_swapping_two_wishlists_keeps_the_music_and_its_marker(self):
        """Review 2026-11-29: the swap reloaded the playing wishlist with the
        other one's titles, the title left its list and the music stopped;
        the list it moved to had no marker on it."""
        win = self.win
        one, two = win._deckset.wishlists[:2]
        one.load_wishlist([_song("Jive", "JV")], play_cb=None, suggester=None)
        two.load_wishlist([_song("Samba", "SA")], play_cb=None, suggester=None)
        win.desks[0]._playback.path = Path("/music/JV/Jive.mp3")
        self.a.current_play_row = -1
        one.current_play_row = self._row_of(one, "Jive")
        win._swap_wishlists(one, two)
        self.assertEqual(self.calls, [])
        self.assertEqual(self._marked(two), "Jive")
        self.assertEqual(self._marked(one), None)

    def empty_player(self):
        """Nothing is loaded; a title cued from now on lands on the card."""
        desk = self.win.desks[0]
        desk._playback.path = None
        for t in self.win._deckset.all_tables:
            t.current_play_row = -1

        def onto_the_card(path, start=True):
            desk._playback.path = path

        for name, new in (("player", mock.MagicMock()), ("_play_or_stop", onto_the_card)):
            patch = mock.patch.object(desk, name, new)
            patch.start()
            self.addCleanup(patch.stop)
        return desk

    def test_the_undo_of_a_cleared_deck_marks_the_title_it_cues(self):
        """Review 2026-12-27: the card showed the first title, no row was
        marked, and nothing came after it."""
        env = self.win._build_env()
        self.win._blank_deck(self.a)
        desk = self.empty_player()
        self.win._apply_env(env)
        self.assertEqual(desk._playback.path, Path("/music/CC/Cha One.mp3"))
        self.assertEqual(self._marked(self.a), "Cha One")

    def test_an_undo_while_a_title_waits_to_load_marks_one_row(self):
        """The title waiting for its loudness is marked, but the player is
        still empty: the undo cues deck A's first title in its place."""
        env = self.win._build_env()
        self.empty_player()
        self.b.current_play_row = self._row_of(self.b, "Samba")
        self.win._apply_env(env)
        self.assertEqual((self._marked(self.a), self._marked(self.b)), ("Cha One", None))

    def test_a_wishlist_swap_marks_the_title_it_cues(self):
        one, two = self.win._deckset.wishlists[:2]
        one.load_wishlist([_song("Jive", "JV")], play_cb=None, suggester=None)
        two.load_wishlist([_song("Tango", "TG")], play_cb=None, suggester=None)
        desk = self.empty_player()
        self.win._swap_wishlists(one, two)
        self.assertEqual(desk._playback.path, Path("/music/TG/Tango.mp3"))
        self.assertEqual(self._marked(one), "Tango")

    def test_a_wishlist_swap_while_a_title_waits_to_load_marks_one_row(self):
        """Review 2026-12-27: the title cued by the swap and the waiting one
        were both marked."""
        one, two = self.win._deckset.wishlists[:2]
        one.load_wishlist([_song("Jive", "JV"), _song("Quick", "QS")],
                          play_cb=None, suggester=None)
        two.load_wishlist([_song("Tango", "TG")], play_cb=None, suggester=None)
        self.empty_player()
        one.current_play_row = self._row_of(one, "Quick")
        self.win._swap_wishlists(one, two)
        self.assertEqual((self._marked(one), self._marked(two)), ("Tango", None))

    # Review 2026-12-25 B2: an undo in the pause ended the evening in silence.

    def waiting(self, table, title):
        """The pause runs and leads into `title` of `table`; no row plays."""
        for t in self.win._deckset.all_tables:
            t.current_play_row = -1
        desk = self.win.desks[0]
        desk._playback.path = self.playing     # the card keeps the title that ended
        row = self._row_of(table, title)
        nxt = (table, row, table.row_meta.entry_at(row).path)
        desk._between.arm(nxt, 20, time.monotonic())
        desk._between.keep(nxt)          # as the pause's first tick does
        return desk

    def comes_next(self, desk):
        """(list, title) the pause leads into once its tick has looked."""
        self.assertIsNotNone(desk._between.pending, "the pause was cancelled")
        self.assertTrue(desk._follow_the_list())
        table, row, path = desk._between.pending
        self.assertEqual(table.row_meta.entry_at(row).path, path)
        return table, path.stem

    def test_undoing_the_change_of_the_next_title_keeps_the_pause(self):
        """The title put back into the slot is what comes, on a deck and in
        the party list alike."""
        panel = self.win._deckset.warmup_table
        songs = [_song("Cha One"), _song("Cha Two"), _song("Cha Three")]
        edited = [songs[0], _song("Cha New"), songs[2]]

        def fill_deck(entries):
            self.a.load_player_list(entries, "Party", play_cb=None)

        def fill_party(entries):
            panel.load_warmup(entries, "Party", "", "S", True, play_cb=None, suggester=None)

        for table, fill in ((self.a, fill_deck), (panel, fill_party)):
            with self.subTest(table="party" if table is panel else "deck"):
                fill(songs)
                env = self.win._build_env()
                fill(edited)
                desk = self.waiting(table, "Cha New")
                self.win._apply_env(env)
                self.assertEqual(self.comes_next(desk), (table, "Cha Two"))

    def test_an_undo_to_another_list_ends_the_pause(self):
        self.a.load_player_list([_song("Tango", "TG"), _song("Waltz", "LW")], "New",
                                play_cb=None)
        desk = self.waiting(self.a, "Waltz")
        self.win._apply_env(self.env)
        self.assertIsNone(desk._between.pending)

    def test_an_undo_keeps_the_pause_of_a_wishlist(self):
        wl = self.win._deckset.wishlists[0]
        wl.load_wishlist([_song("Jive", "JV"), _song("Samba", "SA")], play_cb=None,
                         suggester=None)
        desk = self.waiting(wl, "Samba")
        self.win._apply_env(self.win._build_env())
        self.assertEqual(self.comes_next(desk), (wl, "Samba"))

    def two_wishlists(self):
        """Jive and Samba in the first, on ⏭ Auto; Tango in the second, on ✋."""
        one, two = self.win._deckset.wishlists[:2]
        one.load_wishlist([_song("Jive", "JV"), _song("Samba", "SA")], play_cb=None,
                          suggester=None)
        two.load_wishlist([_song("Tango", "TG")], play_cb=None, suggester=None)
        self.win.desks[0]._set_deck_advance(one, True)
        return one, two

    def test_the_pause_moves_along_with_a_swapped_wishlist(self):
        one, two = self.two_wishlists()
        desk = self.waiting(one, "Samba")
        self.win._swap_wishlists(one, two)
        desk._on_play_tick()             # a list on ✋ would end the pause here
        self.assertEqual(self.comes_next(desk), (two, "Samba"))

    def test_undoing_a_wishlist_swap_takes_the_pause_back(self):
        one, two = self.two_wishlists()
        env = self.win._build_env()
        desk = self.waiting(one, "Samba")
        self.win._swap_wishlists(one, two)
        desk._on_play_tick()
        self.win._apply_env(env)
        desk._on_play_tick()
        self.assertEqual(self.comes_next(desk), (one, "Samba"))

    def test_one_ctrl_z_takes_a_wishlist_swap_back(self):
        """Titles, names, play values and the pause in one step, and the redo
        does it again. In three steps the second one ended the pause."""
        win = self.win
        one, two = self.two_wishlists()
        desk = self.waiting(one, "Samba")
        win._autosave_playlist()
        win._seed_undo_baseline()
        names = [win.deck(wl).name for wl in (one, two)]
        win._swap_wishlists(one, two)
        self.assertEqual(win.undo_timeline.undo_count, 1)
        for step, table, on in ((win._undo, one, (True, False)),
                                (win._redo, two, (False, True))):
            step()
            desk._on_play_tick()
            self.assertEqual(self.comes_next(desk), (table, "Samba"))
            self.assertEqual((desk._deck_advance(one), desk._deck_advance(two)), on)
            self.assertEqual([win.deck(wl).name for wl in (one, two)],
                             names if table is one else names[::-1])

    def test_undoing_a_wishlist_swap_keeps_the_playing_title(self):
        one, two = self.two_wishlists()
        env = self.win._build_env()
        self.win.desks[0]._playback.path = Path("/music/JV/Jive.mp3")
        self.a.current_play_row = -1
        one.current_play_row = self._row_of(one, "Jive")
        self.win._swap_wishlists(one, two)
        self.win._apply_env(env)
        self.assertEqual(self.calls, [])
        self.assertEqual(self._marked(one), "Jive")

    def test_undoing_a_move_between_wishlists_keeps_their_play_values(self):
        """Every title dragged into an empty wishlist looks like a swap by the
        titles alone, but the lists stayed what they were."""
        one, two = self.two_wishlists()
        two.load_wishlist([], play_cb=None, suggester=None)
        env = self.win._build_env()
        two.load_wishlist(one.row_meta.entries(), play_cb=None, suggester=None)
        one.load_wishlist([], play_cb=None, suggester=None)
        self.win._apply_env(env)
        desk = self.win.desks[0]
        self.assertEqual((desk._deck_advance(one), desk._deck_advance(two)), (True, False))

    def test_a_swap_leaves_the_card_with_the_values_of_the_playing_list(self):
        one, two = self.two_wishlists()
        desk = self.win.desks[0]
        for wishlist, tso in ((one, True), (two, False)):
            desk._list_vals(wishlist).set("tso", tso)
        desk._playback.path = Path("/music/JV/Jive.mp3")
        self.a.current_play_row = -1
        desk._bind_panel(one)
        one.current_play_row = self._row_of(one, "Jive")
        self.assertTrue(desk._card_tso())
        env = self.win._build_env()
        self.win._swap_wishlists(one, two)
        self.assertTrue(desk._card_tso())
        self.win._apply_env(env)
        self.assertTrue(desk._card_tso())

    def test_swapped_wishlists_take_their_play_values_along(self):
        """The panel shows the values of its list, also of the one swapped in."""
        one, two = self.two_wishlists()
        desk = self.win.desks[0]
        desk._bind_panel(one)
        self.assertTrue(desk.play_panel.auto_advance())
        self.win._swap_wishlists(one, two)
        self.assertEqual((desk._deck_advance(one), desk._deck_advance(two)), (False, True))
        self.assertFalse(desk.play_panel.auto_advance())

    def test_a_snapshot_without_the_title_stops_it(self):
        """The rule of every other reload: a title gone from its deck stops."""
        env = dict(self.env, deck_a=None)
        self.win._apply_env(env)
        self.assertEqual(self.calls[:1], [None])

    def test_a_party_list_the_snapshot_does_not_have_stops_its_title(self):
        """The panel emptied and hid, and its title played on with no row marked."""
        win, panel = self.win, self.win._deckset.warmup_table
        self.a.current_play_row = -1
        panel.load_warmup([_song("Jive", "JV")], "Party", "", "S", True, play_cb=None,
                          suggester=None)
        panel.current_play_row = self._row_of(panel, "Jive")
        win._apply_env(self.env)
        self.assertEqual(self.calls, [None])
        self.assertEqual(panel.row_meta.entries(), [])

    def test_undoing_a_reroll_of_the_playing_row_keeps_the_music(self):
        """↺ on the playing row leaves the old title sounding over the new
        pick in its row; the undo puts that very title back."""
        panel, desk = self.win._deckset.warmup_table, self.win.desks[0]
        songs = [_song("P1"), _song("P2"), _song("P3")]

        def fill_party(entries):
            panel.load_warmup(entries, "Party", "", "S", True, play_cb=None, suggester=None)

        def fill_deck(entries):
            self.a.load_player_list(entries, "Party", play_cb=None)

        for table, fill in ((panel, fill_party), (self.a, fill_deck)):
            with self.subTest(table="party" if table is panel else "deck"):
                self.calls.clear()
                fill(songs)
                env = self.win._build_env()
                for t in self.win._deckset.all_tables:
                    t.current_play_row = -1
                desk._playback.path = songs[1].path
                row = table.current_play_row = self._row_of(table, "P2")
                table._store_pick(table.row_meta.at(row), _song("New"))
                self.win._apply_env(env)
                self.assertEqual(self.calls, [])
                self.assertEqual(self._marked(table), "P2")

    def test_a_party_list_undone_without_its_playing_title_stops_it(self):
        panel = self.win._deckset.warmup_table

        def fill(*titles):
            panel.load_warmup([_song(t) for t in titles], "Party", "", "S", True,
                              play_cb=None, suggester=None)
        fill("P1", "P2")
        env = self.win._build_env()
        fill("P1", "P2", "P3")
        self.a.current_play_row = -1
        self.win.desks[0]._playback.path = Path("/music/CC/P3.mp3")
        panel.current_play_row = self._row_of(panel, "P3")
        self.win._apply_env(env)
        self.assertEqual(self.calls, [None])

    def test_a_marker_left_on_an_emptied_slot_does_not_break_the_undo(self):
        """Del on a deck without a play callback empties the slot but keeps the
        cursor on it: the row is there, its title is not."""
        row = self._row_of(self.a, "Cha Two")
        self.a.row_meta.at(row).entry = None
        self.win._apply_env(self.env)
        self.assertEqual([m.entry.title for _, m in self.b.row_meta.numbered()
                          if m.entry is not None], ["Rumba"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
