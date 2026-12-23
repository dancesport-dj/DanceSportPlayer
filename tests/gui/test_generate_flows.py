#!/usr/bin/env python3
"""🎲 Generate: the flows around ⚡ Generate, 📅, 🕑, 🤸 and the .m3u loaders.

Run:  py -m unittest tests.gui.test_generate_flows -v

Each test runs one `GenerateMixin` method against a MagicMock window: the
method under test is the real one, everything it calls on `self` is a recorder
unless the test binds the real sibling too. What is pinned here is the order
of the questions, the guards that stop a run, and the message each exit leaves
on the status bar — not the pixels.
"""

import dataclasses
import os
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_genflows_"))

from PySide6.QtWidgets import QDialog

from gui.table.table_load import DeckCarry
from gui.window import main_day_plan as day
from gui.window import main_generate as gen
from gui.window import main_warmup as warm
from planner import i18n
from planner.models import ALLOW_REPEAT, MusicEntry
from planner.playlist.playlist_text import PlaylistEncodingError
from shared import ask
from tests.qt_test_support import route_boxes

PD = next(iter(ALLOW_REPEAT))


def _e(name, dance="SA"):
    return MusicEntry(path=Path(f"C:/lib/{dance}/{name}.mp3"), title=name,
                      dance=dance, bpm=51)


def _host(*names, **attrs):
    """A MagicMock window whose named methods are the mixin's real ones."""
    h = mock.MagicMock(name="win")
    h._deckset.table.current_play_row = -1
    h.WARMUP_LOGO = "🤸"
    for name in names:
        setattr(h, name, types.MethodType(getattr(gen.GenerateMixin, name), h))
    for key, value in attrs.items():
        setattr(h, key, value)
    return h


def _status(h):
    return h.statusBar().showMessage.call_args.args[0]


class Sig:
    def __init__(self):
        self.slots = []

    def connect(self, fn):
        self.slots.append(fn)


class FakeBusy:
    made = []

    def __init__(self, parent=None, message="", **kw):
        self.message = message
        self.shown_after = None
        self.progress = []
        self.finished = False
        FakeBusy.made.append(self)

    def show_after(self, ms):
        self.shown_after = ms

    def set_progress(self, *args):
        self.progress.append(args)

    def finish(self):
        self.finished = True


class FakeWorker:
    made = []

    def __init__(self, src, mode, params, parent, cache=None, title_twins=None):
        self.args = (src, mode, params)
        self.title_twins = title_twins
        self.progress, self.done, self.error, self.finished = Sig(), Sig(), Sig(), Sig()
        self.started = False
        FakeWorker.made.append(self)

    def start(self):
        self.started = True


class Case(unittest.TestCase):
    def setUp(self):
        FakeBusy.made, FakeWorker.made = [], []
        self.box = mock.MagicMock(name="QMessageBox")
        route_boxes(self, self.box)
        for name, value in (("QApplication", mock.MagicMock()),
                            ("show_toast", mock.MagicMock()),
                            ("BusyDialog", FakeBusy)):
            for module in (gen, warm, day):
                if hasattr(module, name):
                    patcher = mock.patch.object(module, name, value)
                    patcher.start()
                    self.addCleanup(patcher.stop)
        self.addCleanup(i18n.set_active, i18n.DEFAULT_LANGUAGE)
        i18n.set_active("en")


class ReplayTabsTest(Case):
    def test_a_fresh_schedule_drops_the_stashed_work(self):
        h = _host("_on_schedule_parsed", replay_work={1: "x"}, active_replay_idx=3)
        h._on_schedule_parsed()
        self.assertEqual((h.replay_work, h.active_replay_idx), ({}, None))

    def test_outside_past_competitions_the_combo_does_nothing(self):
        h = _host("_on_replay_competition_changed")
        h.cfg.get_mode.return_value = "Favorites"
        h._on_replay_competition_changed(1)
        h._stash_replay_work.assert_not_called()

    def test_picking_the_same_competition_again_does_nothing(self):
        h = _host("_on_replay_competition_changed", active_replay_idx=2)
        h.cfg.get_mode.return_value = "Past Competitions"
        h._on_replay_competition_changed(2)
        h._stash_replay_work.assert_not_called()

    def test_the_one_left_is_stashed_and_a_worked_one_restored(self):
        h = _host("_on_replay_competition_changed", active_replay_idx=0,
                  replay_work={1: "saved"})
        h.cfg.get_mode.return_value = "Past Competitions"
        h._on_replay_competition_changed(1)
        h._stash_replay_work.assert_called_once_with(0)
        h._restore_replay_work.assert_called_once_with(1)
        self.assertEqual(h.active_replay_idx, 1)

    def test_a_new_competition_shows_an_empty_grid_and_says_how_to_seed_it(self):
        h = _host("_on_replay_competition_changed", active_replay_idx=None,
                  replay_work={})
        h.cfg.get_mode.return_value = "Past Competitions"
        h._on_replay_competition_changed(4)
        h._clear_replay_grid.assert_called_once()
        self.assertIn("Generate from History", _status(h))

    def test_clearing_the_grid_stops_the_title_playing_from_it(self):
        h = _host("_clear_replay_grid")
        h._deckset.table.current_play_row = 3
        h._clear_replay_grid()
        h._play_on_desk.assert_called_once_with(None)
        h._deckset.table.clear_deck.assert_called_once_with()
        h.cfg.save_btn.setEnabled.assert_called_once_with(False)
        h._show_hints.assert_called_once_with([])
        self.assertIsNone(h.playlist)

    def test_clearing_an_idle_grid_stops_nothing(self):
        h = _host("_clear_replay_grid")
        h._clear_replay_grid()
        h._play_on_desk.assert_not_called()

    def test_stale_tooltip_sources_are_dropped_from_every_entry(self):
        entries = [SimpleNamespace(replay_sources=["a"]), SimpleNamespace(replay_sources=["b"])]
        h = _host("_clear_replay_sources")
        h.library.lib.entries = entries
        h._clear_replay_sources()
        self.assertEqual([e.replay_sources for e in entries], [None, None])
        h.library.lib = None
        h._clear_replay_sources()


class BlankDeckTest(Case):
    def test_the_focused_deck_goes_back_to_the_defaults(self):
        h = _host("_blank_deck")
        table = h._deckset.table
        table.current_play_row = 2
        h.deck.return_value.default_name = "Playlist 1"
        h._blank_deck(table)
        h._play_on_desk.assert_called_once_with(None)
        table.clear_deck.assert_called_once_with()
        h.set_deck_name.assert_called_once_with(table, "Playlist 1")
        self.assertEqual((h.mode, h.age, h.replay_active), ("Favorites", "", False))
        h.cfg.reset_to_defaults.assert_called_once()

    def test_keep_playing_leaves_the_title_running(self):
        h = _host("_blank_deck")
        h._deckset.table.current_play_row = 2
        h._blank_deck(h._deckset.table, keep_playing=True)
        h._play_on_desk.assert_not_called()

    def test_another_deck_loses_its_context_but_not_the_panel(self):
        h = _host("_blank_deck")
        other = mock.MagicMock()
        other.current_play_row = -1
        h.deck.return_value.default_name = ""
        h._blank_deck(other)
        self.assertIsNone(h.deck.return_value.ctx)
        h.set_deck_name.assert_not_called()
        h.cfg.reset_to_defaults.assert_not_called()

    def test_a_header_del_focuses_a_background_deck_before_wiping_it(self):
        h = _host("_on_table_cleared")
        other = mock.MagicMock()
        h._is_deck.return_value = True
        h._on_table_cleared(other)
        h.set_active_table.assert_called_once_with(other)
        h._blank_deck.assert_called_once_with(other)
        h._autosave_playlist.assert_called_once()

    def test_the_focused_deck_needs_no_refocus(self):
        h = _host("_on_table_cleared")
        h._is_deck.return_value = True
        h._on_table_cleared(h._deckset.table)
        h.set_active_table.assert_not_called()


class SourcePickersTest(Case):
    def test_choosing_folders_needs_a_library(self):
        h = _host("_choose_source_folders")
        h.library.lib = None
        with mock.patch.object(gen, "ask_library_folders") as ask:
            h._choose_source_folders()
        ask.assert_not_called()

    def test_the_picked_folders_are_kept_and_a_cancel_changes_nothing(self):
        h = _host("_choose_source_folders", _settings={"library_dir": "C:/lib"})
        with mock.patch.object(gen, "ask_library_folders", return_value=["SA"]):
            h._choose_source_folders()
        h.cfg.set_source_folders.assert_called_once_with(["SA"])
        h.cfg.set_source_folders.reset_mock()
        with mock.patch.object(gen, "ask_library_folders", return_value=None):
            h._choose_source_folders()
        h.cfg.set_source_folders.assert_not_called()

    def test_browsing_for_an_m3u_remembers_the_file(self):
        h = _host("_browse_source_m3u", _settings={"playlist_dir": None})
        with mock.patch.object(ask, "open_file",
                               return_value="C:/p/party.m3u"):
            h._browse_source_m3u()
        h.cfg.set_source_m3u.assert_called_once_with("C:/p/party.m3u")
        h.cfg.set_source_m3u.reset_mock()
        with mock.patch.object(ask, "open_file", return_value=""):
            h._browse_source_m3u()
        h.cfg.set_source_m3u.assert_not_called()

    def test_a_library_not_loaded_yet_is_named_as_the_problem(self):
        h = _host("_source_library")
        h.library.lib = None
        self.assertEqual(h._source_library(),
                         (None, "", "The music library is not loaded yet."))

    def test_without_the_tick_the_pool_is_returned_untouched(self):
        h = _host("_skip_planned")
        h.cfg.skip_planned.return_value = False
        lib = mock.MagicMock()
        self.assertIs(h._skip_planned(lib), lib)

    def test_with_the_tick_titles_in_other_decks_are_left_out(self):
        planned = _e("Planned")
        free = _e("Free")
        lib = mock.MagicMock()
        lib.entries = [planned, free]
        h = _host("_skip_planned")
        h.cfg.skip_planned.return_value = True
        h.deck_dedup_index.return_value = (set(), set())
        h.library.cache = None
        with mock.patch.object(gen, "is_planned",
                               side_effect=lambda path, *_a: path == planned.path):
            h._skip_planned(lib)
        lib.restricted_to.assert_called_once_with([free])

    def test_the_cache_supplies_the_fingerprint_lookup(self):
        lib = mock.MagicMock()
        lib.entries = [_e("A")]
        h = _host("_skip_planned")
        h.cfg.skip_planned.return_value = True
        h.deck_dedup_index.return_value = (set(), set())
        with mock.patch.object(gen, "is_planned", return_value=False) as planned:
            h._skip_planned(lib)
        self.assertIs(planned.call_args.args[3], h.library.cache.known_fingerprint)


class GenerateTest(Case):
    def setUp(self):
        super().setUp()
        self.pool = mock.MagicMock()
        self.rounds = [SimpleNamespace(heats=2)]
        self.h = _host("_generate", iteration=1, _style="")
        self.h.cfg.get_mode.return_value = "Favorites"
        self.h.cfg.get_config.return_value = ("Latin", "Hauptgruppe", "S",
                                               ["SA", "CH"], self.rounds, False)
        self.h.cfg.rounds_valid = True
        self.h._source_library.return_value = (self.pool, "", "")
        self.h._skip_planned.return_value = self.pool
        self.h._skip_unsuitable_for_kids.return_value = (self.pool, "")
        self.h._youth_hint.return_value = ""

    def run_generate(self, suggester=None, gap=""):
        fake = suggester or mock.MagicMock()
        with mock.patch.object(gen, "PlaylistSuggester", return_value=fake), \
                mock.patch.object(gen, "generate_hints", return_value=["hint"]), \
                mock.patch.object(gen, "source_gap_hint", return_value=gap):
            self.h._generate()
        return fake

    def test_no_library_means_nothing_happens(self):
        self.h.library.lib = None
        self.run_generate()
        self.h.cfg.get_mode.assert_not_called()

    def test_the_mode_routes_to_its_own_generator(self):
        for mode, name in (("Theme", "_generate_theme"), ("Past Competitions", "_generate_replay")):
            with self.subTest(mode=mode):
                self.h.cfg.get_mode.return_value = mode
                self.run_generate()
                getattr(self.h, name).assert_called_once()

    def test_no_dances_is_a_warning(self):
        self.h.cfg.get_config.return_value = ("Latin", "H", "S", [], self.rounds, False)
        self.run_generate()
        self.assertEqual(self.box.warning.call_args.args[1], "No Dances")

    def test_no_valid_round_pattern_is_a_warning(self):
        self.h.cfg.rounds_valid = False
        self.run_generate()
        self.assertEqual(self.box.warning.call_args.args[1], "No Rounds")

    def test_a_source_with_nothing_to_give_says_why(self):
        self.h._source_library.return_value = (None, "", "Choose an .m3u file first.")
        self.run_generate()
        self.box.information.assert_called_once()
        self.assertEqual(self.box.information.call_args.args[2], "Choose an .m3u file first.")

    def test_a_failing_suggester_is_reported_and_the_button_comes_back(self):
        bad = mock.MagicMock()
        bad.suggest.side_effect = RuntimeError("boom")
        self.run_generate(bad)
        self.assertEqual(self.box.critical.call_args.args[2], "boom")
        self.h.cfg.generate_btn.setEnabled.assert_called_with(True)
        self.assertIn("Error generating playlist: boom", _status(self.h))

    def test_a_failing_suggester_leaves_the_decks_playlist_settings_alone(self):
        """The deck still holds the grid it had: the window must go on
        describing that one, not the run that never produced anything."""
        h = self.h
        old = SimpleNamespace(style="Standard", age="Senioren", cls="A", dances=["LW"],
                              suggester=object(), playlist={"Final": []})
        h._style, h.age, h.dance_class, h.dances = old.style, old.age, old.cls, old.dances
        h.suggester, h.playlist = old.suggester, old.playlist
        h.replay_active, h.replay_label = True, "Latin S"   # a replay grid on the deck
        bad = mock.MagicMock()
        bad.suggest.side_effect = RuntimeError("boom")
        self.run_generate(bad)
        self.assertEqual((h._style, h.age, h.dance_class, h.dances, h.iteration),
                         (old.style, old.age, old.cls, old.dances, 1))
        self.assertEqual((h.replay_active, h.replay_label), (True, "Latin S"))
        h._stash_active_replay.assert_not_called()
        self.assertIs(h.suggester, old.suggester)
        self.assertIs(h.playlist, old.playlist)

    def test_a_grid_that_fails_to_load_does_not_leave_the_button_grey(self):
        """Only the suggester was inside the try: an error in the load, the
        naming or the reveal left Generate disabled until the next start."""
        self.h._deckset.table.load.side_effect = RuntimeError("no room")
        with self.assertRaises(RuntimeError):
            self.run_generate()
        self.h.cfg.generate_btn.setEnabled.assert_called_with(True)

    def test_a_good_run_loads_the_grid_and_reports_the_song_count(self):
        self.run_generate(gap="gap")
        self.h._deckset.table.load.assert_called_once()
        self.h._show_hints.assert_called_once_with(["gap", "hint"])
        self.h.cfg.save_btn.setEnabled.assert_called_with(True)
        self.assertEqual(_status(self.h), "Generated 4 songs — Latin, Hauptgruppe, S  (iteration 2)")

    def test_a_kids_list_leaves_flagged_titles_out_and_says_how_many(self):
        rude, fine = _e("rude"), _e("fine")
        self.pool.entries = [rude, fine]
        self.h.cfg.get_config.return_value = ("Latin", "Kinder", "D",
                                               ["SA"], self.rounds, False)
        self.h._skip_unsuitable_for_kids = types.MethodType(
            gen.GenerateMixin._skip_unsuitable_for_kids, self.h)
        with mock.patch.object(gen, "without_unsuitable",
                               return_value=([fine], 1)) as drop:
            self.run_generate()
        self.assertIs(drop.call_args.args[1], self.h.library.cache.recorded_fingerprint)
        self.pool.restricted_to.assert_called_once_with([fine])
        self.assertEqual(self.h._show_hints.call_args.args[0][0],
                         "🧒 1 title(s) not for kids left out.")

    def test_a_jugend_list_keeps_flagged_titles_and_says_how_many_it_holds(self):
        rude, fine = _e("rude"), _e("fine")
        self.pool.entries = [rude, fine]
        built = mock.MagicMock()
        built.suggest.return_value = {"Final": [[rude, None], [fine, rude]]}
        self.h.cfg.get_config.return_value = ("Latin", "Jugend", "D",
                                               ["SA", "CH"], self.rounds, False)
        for name in ("_skip_unsuitable_for_kids", "_youth_hint"):
            setattr(self.h, name, types.MethodType(getattr(gen.GenerateMixin, name), self.h))
        with mock.patch.object(gen, "kid_check", return_value=([rude.path], [])) as check:
            self.run_generate(built)
        self.pool.restricted_to.assert_not_called()
        self.assertEqual(check.call_args.args, ([rude.path, fine.path],
                                                self.h.library.cache.recorded_fingerprint))
        self.assertEqual(self.h._show_hints.call_args.args[0][0],
                         "🧑 Jugend: 1 title(s) in this list are flagged not for kids "
                         "— check whether they fit.")

    def test_an_adult_list_keeps_every_title(self):
        self.h._skip_unsuitable_for_kids = types.MethodType(
            gen.GenerateMixin._skip_unsuitable_for_kids, self.h)
        with mock.patch.object(gen, "without_unsuitable") as drop:
            self.run_generate()
        drop.assert_not_called()
        self.h._show_hints.assert_called_once_with(["hint"])

    def test_a_restricted_source_is_named_in_the_report(self):
        self.h._source_library.return_value = (self.pool, "📂 party.m3u", "")
        self.run_generate()
        self.assertTrue(_status(self.h).endswith(" — from 📂 party.m3u"))


class TournamentDayTest(Case):
    def setUp(self):
        super().setUp()
        self.free = SimpleNamespace(state=None)
        self.full = SimpleNamespace(state="old", row_meta=mock.MagicMock())
        self.h = _host("_plan_tournament_day", "_plan_day_decks", "_mark_day_played")
        self.h._mark_played = day.DayPlanMixin._mark_played
        self.h._serialize_playlist_state = lambda t: t.state
        self.h._favorites_deck_name = lambda age, cls, style: f"{style} {age} {cls}"
        self.h.cfg.get_config.return_value = ("Latin", "H", "S", [], [], False)
        self.h._deckset.day_decks = [self.free]
        self.good = dict(style="Latin", age="Hauptgruppe", cls="S", pattern="2-1")
        self.bad = dict(style="Nope", age="x", cls="S", pattern="2-1")

    def dialog(self, comps, result=QDialog.DialogCode.Accepted):
        dlg = mock.MagicMock()
        dlg.exec.return_value = result
        dlg.competitions.return_value = comps
        return mock.patch.object(day, "TournamentDayDialog", return_value=dlg)

    def suggester(self, fail_on=()):
        calls = []

        def make(_lib):
            sug = mock.MagicMock()

            def suggest(*_a, **_kw):
                calls.append(1)
                self.excluded = set(_kw.get("exclude") or ())
                if len(calls) in fail_on:
                    raise RuntimeError("no songs")
                return {"Final": [[_e(f"T{len(calls)}")]]}
            sug.suggest.side_effect = suggest
            return sug
        return mock.patch.object(day, "PlaylistSuggester", side_effect=make)

    def plan(self, comps, fail_on=()):
        with self.dialog(comps), self.suggester(fail_on), \
                mock.patch.object(day, "spread_over_decks",
                                  side_effect=lambda free, cs: [(free[0], cs)]):
            self.h._plan_tournament_day()

    def test_no_library_no_dialog(self):
        self.h.library.lib = None
        with self.dialog([]) as dlg:
            self.h._plan_tournament_day()
        dlg.assert_not_called()

    def test_a_cancelled_or_empty_dialog_plans_nothing(self):
        with self.dialog([self.good], QDialog.DialogCode.Rejected):
            self.h._plan_tournament_day()
        with self.dialog([]):
            self.h._plan_tournament_day()
        self.h._load_day_deck.assert_not_called()

    def test_an_earlier_plan_asks_before_it_is_replaced(self):
        self.h._deckset.day_decks = [self.full, self.free]
        self.box.question.return_value = self.box.StandardButton.Yes
        self.plan([self.good])
        self.box.question.assert_called_once()
        self.h._blank_deck.assert_called_once_with(self.full)

    def test_a_no_with_a_free_deck_plans_beside_the_old_one(self):
        self.h._deckset.day_decks = [self.full, self.free]
        self.box.question.return_value = self.box.StandardButton.No
        self.plan([self.good])
        self.h._blank_deck.assert_not_called()
        self.h._load_day_deck.assert_called_once()

    def test_beside_a_kept_plan_its_titles_are_spent(self):
        """Review 2026-12-22 WA4: the new competition did not know the kept
        decks' titles, so one could play twice that day."""
        self.h._deckset.day_decks = [self.full, self.free]
        pasodoble = _e("Espana", "PD")
        self.full.row_meta.entries.return_value = [_e("Kept"), pasodoble]
        for answer, spent in ((self.box.StandardButton.No, True),
                              (self.box.StandardButton.Yes, False)):
            with self.subTest(spent=spent):
                self.box.question.return_value = answer
                self.plan([self.good])
                self.assertEqual(str(_e("Kept").path) in self.excluded, spent)
                self.assertNotIn(str(pasodoble.path), self.excluded)

    def test_a_no_with_every_deck_taken_stops_there(self):
        self.h._deckset.day_decks = [self.full]
        self.box.question.return_value = self.box.StandardButton.No
        self.plan([self.good])
        self.h._load_day_deck.assert_not_called()

    def test_competitions_that_cannot_be_planned_are_listed_as_skipped(self):
        self.plan([self.good, self.bad, dict(self.good)], fail_on=(2,))
        parts = self.h._load_day_deck.call_args.args[1]
        self.assertEqual(len(parts), 1)
        targets, built, used_today, decks_used, skipped = self.h._report_day_plan.call_args.args
        self.assertEqual((targets, built, decks_used), ([self.free], 1, 1))
        self.assertEqual(len(skipped), 2)
        self.assertTrue(skipped[1].endswith("— no songs"))
        self.assertEqual(len(used_today), 1)

    def test_a_deck_that_will_not_load_does_not_leave_the_busy_box_up(self):
        """BusyDialog is application-modal: left open by an exception, nothing
        in the window could be clicked again."""
        self.h._load_day_deck.side_effect = RuntimeError("grid broke")
        with self.assertRaises(RuntimeError):
            self.plan([self.good])
        self.assertTrue(FakeBusy.made[0].finished)

    def test_a_day_of_nothing_loads_no_deck(self):
        self.plan([self.bad])
        self.h._load_day_deck.assert_not_called()
        self.assertEqual(self.h._report_day_plan.call_args.args[1], 0)

    def test_the_whole_day_is_one_undo_step(self):
        self.plan([self.good])
        names = [c[0] for c in self.h.mock_calls]
        self.assertLess(names.index("_autosave_held().__enter__"),
                        names.index("_load_day_deck"))
        self.assertLess(names.index("_autosave_held().__exit__"),
                        names.index("_report_day_plan"))

    def test_the_deck_focused_when_planning_keeps_its_replay(self):
        self.h.replay_label, self.h.replay_active = "Gala 2026", True
        self.plan([self.good])
        self.h._load_day_deck.assert_called_once()
        self.assertEqual((self.h.replay_label, self.h.replay_active),
                         ("Gala 2026", True))

    def test_paso_doble_may_repeat_so_it_is_not_spent(self):
        playlist = {"R": [[_e("A"), None, _e("P", PD)]]}
        used = set()
        self.h._mark_day_played(playlist, used)
        self.assertEqual(used, {str(_e("A").path)})


class DayReportTest(Case):
    def setUp(self):
        super().setUp()
        self.h = _host("_report_day_plan")

    def test_a_built_day_is_revealed_and_announced(self):
        targets = [mock.MagicMock()]
        self.h._report_day_plan(targets, 2, {"a", "b", "c"}, 1, [])
        self.h.set_active_table.assert_called_once_with(targets[0])
        self.h._autosave_playlist.assert_called_once()
        self.assertIn("2 competition(s) generated", self.h._show_hints.call_args.args[0][0])
        day.show_toast.assert_called_once()
        self.box.warning.assert_not_called()
        self.assertEqual(_status(self.h), "📅 Day plan: 2 competition(s) generated")

    def test_skipped_ones_get_a_warning_and_a_count(self):
        self.h._report_day_plan([None], 0, set(), 0, ["Latin S", "Std A — boom"])
        self.assertIn("• Std A — boom", self.box.warning.call_args.args[2])
        self.h._apply_deck_view.assert_not_called()
        self.assertEqual(_status(self.h), "📅 Day plan: 0 generated, 2 skipped")


class DayDeckTest(Case):
    def part(self, label, dance="SA"):
        return {"label": label, "playlist": {"R": []}, "dances": [dance],
                "rounds": [SimpleNamespace(name="R")], "cls": "S", "style": "Latin",
                "age": "Hauptgruppe", "suggester": mock.MagicMock()}

    def test_one_competition_fills_the_deck_under_its_own_name(self):
        h = _host("_load_day_deck")
        first = self.part("Latin S")
        h._load_day_deck(h._deckset.table, [first], False)
        self.assertIs(h.playlist, first["playlist"])
        h._deckset.table.load.assert_called_once()
        h.set_deck_name.assert_called_once_with(h._deckset.table, "📅  Latin S")

    def test_several_share_the_deck_and_the_name_joins_them(self):
        h = _host("_load_day_deck")
        merged = ({"R": []}, ["SA", "CH"], ["rounds"], {"R": []}, {"R": {}})
        with mock.patch.object(gen.planner.models, "merge_day_playlists",
                               return_value=merged):
            h._load_day_deck(h._deckset.table, [self.part("A"), self.part("B")], True)
        carry = h._deckset.table.load.call_args.kwargs["carry"]
        self.assertEqual((carry.round_skip_dances, carry.round_ctx),
                         ({"R": []}, {"R": {}}))
        self.assertEqual(h.dances, ["SA", "CH"])
        h.set_deck_name.assert_called_once_with(h._deckset.table, "📅  A  +  B")

    def test_the_loaded_deck_drops_its_replay_after_stashing_it(self):
        h = _host("_load_day_deck")
        h.replay_label, h.replay_active = "Gala 2026", True
        h._load_day_deck(h._deckset.table, [self.part("Latin S")], False)
        self.assertEqual((h.replay_label, h.replay_active), (None, False))
        names = [c[0] for c in h.mock_calls]
        self.assertLess(names.index("set_active_table"),
                        names.index("_stash_active_replay"))


class EventPlanApplyTest(Case):
    def test_the_deck_focused_when_applying_keeps_its_replay(self):
        from gui.window import main_event as event
        h = mock.MagicMock(name="win")
        for name in ("_apply_event_plan", "_fill_event_decks"):
            setattr(h, name, types.MethodType(getattr(event.EventPlanMixin, name), h))
        h._serialize_playlist_state.return_value = None
        spec = SimpleNamespace(label="Latin S", dances=["SA"], dance_class="S",
                               style="Latin")
        h.event_result.variants = {"p": [SimpleNamespace(
            spec=spec, playlist=dict, rounds=[])]}
        h.event_opts = {"event": {"series_name": "", "year": 2026}}
        h._deckset.day_decks = [mock.MagicMock(name="day deck")]
        h.replay_label, h.replay_active = "Gala 2026", True
        with mock.patch.object(event, "show_toast"), \
                mock.patch.object(event, "PlaylistSuggester"):
            h._apply_event_plan(["p"])
        h._load_day_deck.assert_called_once()
        self.assertEqual((h.replay_label, h.replay_active), ("Gala 2026", True))
        names = [c[0] for c in h.mock_calls]
        self.assertLess(names.index("_autosave_held().__enter__"),
                        names.index("_load_day_deck"))
        self.assertLess(names.index("_autosave_held().__exit__"),
                        names.index("_autosave_playlist"))


class ReplayGenerateTest(Case):
    def setUp(self):
        super().setUp()
        self.spec = SimpleNamespace(label="Latin S", dances=["SA", "CH"],
                                    dance_class="S", style="Latin")
        self.rounds = [SimpleNamespace(name="Final", heats=1)]
        self.e1 = SimpleNamespace(replay_sources=None)
        self.h = _host("_generate_replay", iteration=0)
        self.h.cfg.get_replay_config.return_value = (self.spec, self.rounds, True)
        self.h.library.lib.past_competition_round_pools.return_value = (
            [self.e1], [[1, 2, 3]], 2, [{id(self.e1): ("List A",)}])

    def run_replay(self, suggester=None):
        fake = suggester or mock.MagicMock()
        with mock.patch.object(gen, "PlaylistSuggester", return_value=fake):
            self.h._generate_replay()
        return fake

    def test_no_library_no_run(self):
        self.h.library.lib = None
        self.run_replay()
        self.h.cfg.get_replay_config.assert_not_called()

    def test_no_picked_competition_is_a_warning(self):
        self.h.cfg.get_replay_config.return_value = None
        self.run_replay()
        self.assertEqual(self.box.warning.call_args.args[1], "No Competition")

    def test_a_competition_without_heat_counts_is_a_warning(self):
        self.h.cfg.get_replay_config.return_value = (self.spec, [], True)
        self.run_replay()
        self.assertEqual(self.box.warning.call_args.args[1], "No Rounds")

    def test_unreadable_history_is_reported(self):
        self.h.library.lib.past_competition_round_pools.side_effect = OSError("gone")
        self.run_replay()
        self.assertEqual(self.box.critical.call_args.args[1], "History Error")
        self.assertIn("Error reading past playlists", _status(self.h))

    def test_a_failing_suggester_is_reported(self):
        bad = mock.MagicMock()
        bad.suggest.side_effect = RuntimeError("boom")
        self.run_replay(bad)
        self.assertEqual(self.box.critical.call_args.args[1], "Generate Error")
        self.h._adopt_replay_spec.assert_not_called()

    def test_a_failing_suggester_leaves_no_replay_switched_on(self):
        """A strategy combo change re-rolls a round of the live replay: with
        no replay grid on the deck, it must not believe there is one."""
        h = self.h
        old_suggester, old_playlist = object(), {"Final": []}
        h.replay_active, h.replay_rounds, h.replay_pools = False, None, None
        h.suggester, h.playlist = old_suggester, old_playlist
        bad = mock.MagicMock()
        bad.suggest.side_effect = RuntimeError("boom")
        self.run_replay(bad)
        self.assertEqual((h.replay_active, h.replay_rounds, h.replay_pools, h.iteration),
                         (False, None, None, 0))
        self.assertIs(h.suggester, old_suggester)
        self.assertIs(h.playlist, old_playlist)

    def test_a_failure_after_the_suggester_does_not_leave_generate_grey(self):
        self.h._adopt_replay_spec.side_effect = RuntimeError("no spec")
        with self.assertRaises(RuntimeError):
            self.run_replay()
        self.assertEqual(
            self.h.cfg.generate_btn.setEnabled.call_args_list[-1],
            mock.call(True))

    def test_a_seeded_run_tags_each_track_with_the_lists_it_came_from(self):
        self.run_replay()
        self.assertEqual(self.e1.replay_sources, ["List A"])
        self.h._adopt_replay_spec.assert_called_once_with(self.spec)
        args = self.h._show_replay_hints.call_args.args
        self.assertEqual(args[2:], (self.rounds, [[1, 2, 3]], True, 2))
        self.assertEqual(_status(self.h), "Generated 2 songs — Latin S")

    def test_the_filled_deck_is_brought_into_view(self):
        """Like the favourites path: never fill a deck the view is hiding."""
        self.run_replay()
        self.h._reveal_deck.assert_called_once_with(self.h._deckset.table)

    def test_without_history_the_whole_library_is_used_and_a_rerun_says_so(self):
        self.h.library.lib.past_competition_round_pools.return_value = ([], [[]], 0, [{}])
        self.h.iteration = 1
        self.run_replay()
        self.assertIsNone(self.h._show_replay_hints.call_args.args[3])
        self.assertIs(self.h._show_replay_hints.call_args.args[4], False)
        self.assertEqual(_status(self.h), "Generated 2 songs — Latin S  (iteration 2)")

    def test_the_hints_lead_with_where_the_pools_came_from(self):
        h = _host("_show_replay_hints", playlist={})
        rounds = [SimpleNamespace(name="Final")]
        with mock.patch.object(gen, "generate_hints", return_value=["x"]):
            h._show_replay_hints(mock.MagicMock(), self.spec, rounds, [[1, 2, 3]], True, 2)
            self.assertIn("round pool sizes: Final:3", h._show_hints.call_args.args[0][0])
            self.assertEqual(h._show_hints.call_args.args[0][1], "x")
            h._show_replay_hints(mock.MagicMock(), self.spec, rounds, None, False, 0)
            self.assertIn("No past", h._show_hints.call_args.args[0][0])

    def test_adopting_the_spec_makes_it_the_active_tab(self):
        h = _host("_adopt_replay_spec", replay_work={0: "old"})
        h.cfg.replay_combo.currentIndex.return_value = 0
        h._adopt_replay_spec(self.spec)
        self.assertEqual((h._style, h.age, h.ui_mode), ("Latin", "Latin S", "Past Competitions"))
        self.assertEqual(h.replay_work, {})
        self.assertEqual(h.active_replay_idx, 0)

    def test_the_scope_toggle_decides_which_rounds_keep_their_history(self):
        h = _host("_effective_replay_pools", replay_pools=None)
        self.assertIsNone(h._effective_replay_pools())
        h.replay_pools = [["p1"]]
        h.replay_rounds = [SimpleNamespace(name="A"), SimpleNamespace(name="B")]
        h.cfg.round_scope.side_effect = lambda name: name == "A"
        self.assertEqual(h._effective_replay_pools(), [["p1"], None])
        h.cfg.round_scope.side_effect = lambda name: False
        self.assertEqual(h._effective_replay_pools(), [None, None])


class StrategyTest(Case):
    def favorites(self, **attrs):
        self.rc = SimpleNamespace(name="R1", heats=1, strategy=None, prefer_fresh=False)
        playlist = {"R1": [[_e("Mine")]],
                    "R2": [[_e("Other"), None, _e("Pd", PD)]]}
        h = _host("_on_favorites_strategy_changed", "_reroll_round", mode="Favorites",
                  playlist=playlist, suggester=mock.MagicMock(), dances=["SA"],
                  dance_class="S", _style="Latin", **attrs)
        h.cfg.round_cfgs = [self.rc]
        h.cfg.auto_reroll_check.isChecked.return_value = True
        h._deckset.table.dynamic_backups = {}
        h.cfg.timbre_check.isChecked.return_value = False
        return h

    def test_the_change_goes_to_the_handler_of_the_active_mode(self):
        h = _host("_on_strategy_changed", replay_active=True)
        h._on_strategy_changed("R1", "fresh")
        h._on_replay_strategy_changed.assert_called_once_with("R1", "fresh")
        h.replay_active = False
        h._on_strategy_changed("R1", "fresh")
        h._on_favorites_strategy_changed.assert_called_once_with("R1", "fresh")

    def test_the_timbre_toggle_reaches_the_table_and_the_status_bar(self):
        h = _host("_on_timbre_toggled")
        h._on_timbre_toggled(True)
        h._deckset.table.set_use_timbre.assert_called_once_with(True)
        self.assertIn("on for", _status(h))
        h._on_timbre_toggled(False)
        self.assertIn("off for", _status(h))

    def test_favorites_guards(self):
        for attr, value in (("mode", "Theme"), ("playlist", None), ("suggester", None)):
            with self.subTest(attr=attr):
                h = self.favorites()
                setattr(h, attr, value)
                h._on_favorites_strategy_changed("R1", "fresh")
                h._deckset.table.load.assert_not_called()
        h = self.favorites()
        h._on_favorites_strategy_changed("Nope", "fresh")
        h.cfg.round_cfgs = []
        h._on_favorites_strategy_changed("R1", "fresh")
        h._deckset.table.load.assert_not_called()

    def test_with_auto_reroll_off_only_the_strategy_is_remembered(self):
        h = self.favorites()
        h.cfg.auto_reroll_check.isChecked.return_value = False
        h._on_favorites_strategy_changed("R1", "fresh")
        h._deckset.table.update_strategy.assert_called_once_with("R1", "fresh", True)
        self.assertTrue(self.rc.prefer_fresh)
        self.assertIn("strategy set to", _status(h))
        h.suggester.regenerate_round.assert_not_called()

    def test_with_auto_reroll_on_the_other_rounds_are_held_out(self):
        h = self.favorites()
        h._deckset.table.current_play_row = 1
        h._on_favorites_strategy_changed("R1", "proven")
        used, pd_used = h.suggester.regenerate_round.call_args.args[3:5]
        self.assertEqual(pd_used, {str(_e("Pd", PD).path)})
        self.assertTrue(used)
        h._play_on_desk.assert_called_once_with(None)
        h._deckset.table.load.assert_called_once()
        self.assertIn("re-rolled", _status(h))

    def test_the_reroll_hands_the_decks_pins_marks_and_context_back(self):
        """load() resets whatever it is not handed, and then autosaves that."""
        h = self.favorites()
        kept = DeckCarry(marked={"m"}, pinned={"p"},
                         round_skip_dances={"R1": {"CC"}}, round_ctx={"R1": {"x": 1}})
        h._deckset.table.carry_over.return_value = kept
        h._on_favorites_strategy_changed("R1", "proven")
        self.assertEqual(h._deckset.table.load.call_args.kwargs["carry"], kept)
        h._deckset.table.carry_over.assert_called_once_with(h.cfg.round_cfgs)

    def test_a_failed_reroll_keeps_the_grid(self):
        h = self.favorites()
        h.suggester.regenerate_round.side_effect = RuntimeError("x")
        h._on_favorites_strategy_changed("R1", "proven")
        h._deckset.table.load.assert_not_called()
        self.assertIn("Re-roll failed", _status(h))

    def replay(self, pools=("P1", "P2")):
        self.rc = SimpleNamespace(name="R1", heats=1, strategy=None, prefer_fresh=False)
        playlist = {"R1": [[_e("Mine")]], "R2": [[_e("Other"), None, _e("Pd", PD)]]}
        h = _host("_on_replay_strategy_changed", "_reroll_round", replay_active=True,
                  playlist=playlist, suggester=mock.MagicMock(), dances=["SA"],
                  dance_class="S", _style="Latin", replay_use_timbre=False,
                  replay_rounds=[self.rc], replay_pools=list(pools) if pools else None)
        h.cfg.auto_reroll_check.isChecked.return_value = True
        h._deckset.table.dynamic_backups = {}
        h.cfg.round_scope.return_value = True
        h._deckset.table.carry_over.return_value = DeckCarry()
        return h

    def test_replay_guards(self):
        for attr, value in (("replay_active", False), ("playlist", None), ("suggester", None)):
            with self.subTest(attr=attr):
                h = self.replay()
                setattr(h, attr, value)
                h._on_replay_strategy_changed("R1", "fresh")
                h._deckset.table.load.assert_not_called()
        h = self.replay()
        h._on_replay_strategy_changed("Nope", "fresh")
        h.replay_rounds = []
        h._on_replay_strategy_changed("R1", "fresh")
        h._deckset.table.load.assert_not_called()

    def test_replay_with_auto_reroll_off_hands_the_buttons_the_scope(self):
        h = self.replay()
        h.cfg.auto_reroll_check.isChecked.return_value = False
        h._on_replay_strategy_changed("R1", "fresh")
        h._deckset.table.set_round_pool.assert_called_once_with("R1", "P1")
        self.assertIn("this comp", _status(h))
        h.cfg.round_scope.return_value = False
        h._on_replay_strategy_changed("R1", "fresh")
        h._deckset.table.set_round_pool.assert_called_with("R1", None)
        self.assertIn("all playlists", _status(h))

    def test_replay_with_auto_reroll_draws_from_the_rounds_own_history(self):
        h = self.replay()
        h._deckset.table.current_play_row = 0
        h._on_replay_strategy_changed("R1", "proven")
        self.assertEqual(h.suggester.regenerate_round.call_args.kwargs["candidates"], "P1")
        h._play_on_desk.assert_called_once_with(None)
        h._deckset.table.load.assert_called_once()
        self.assertIn("this comp", _status(h))

    def test_the_replay_reroll_hands_the_decks_pins_marks_and_context_back(self):
        h = self.replay()
        h._effective_replay_pools = mock.Mock(return_value=["fresh pools"])
        kept = DeckCarry(marked={"m"}, pinned={"p"},
                         round_skip_dances={"R1": {"CC"}}, round_ctx={"R1": {"x": 1}},
                         round_pools=["stale pools"])
        h._deckset.table.carry_over.return_value = kept
        h._on_replay_strategy_changed("R1", "proven")
        self.assertEqual(h._deckset.table.load.call_args.kwargs["carry"],
                         dataclasses.replace(kept, round_pools=["fresh pools"]))

    def test_replay_without_history_pools_falls_back_to_the_library(self):
        h = self.replay(pools=None)
        h._on_replay_strategy_changed("R1", "proven")
        self.assertIsNone(h.suggester.regenerate_round.call_args.kwargs["candidates"])

    def test_a_failed_replay_reroll_keeps_the_grid(self):
        h = self.replay()
        h.suggester.regenerate_round.side_effect = RuntimeError("x")
        h._on_replay_strategy_changed("R1", "proven")
        h._deckset.table.load.assert_not_called()
        self.assertIn("Re-roll failed", _status(h))


class ThemeTest(Case):
    def setUp(self):
        super().setUp()
        self.h = _host("_generate_theme")
        self.h.cfg.get_theme_config.return_value = ("xmas", "Christmas", 20)

    def run_theme(self, entries=None, error=None):
        sug = mock.MagicMock()
        if error:
            sug.suggest_theme.side_effect = error
        else:
            sug.suggest_theme.return_value = entries or []
        with mock.patch.object(gen, "PlaylistSuggester", return_value=sug):
            self.h._generate_theme()

    def test_no_theme_picked_is_a_warning(self):
        self.h.cfg.get_theme_config.return_value = ("", "", 0)
        self.run_theme()
        self.assertEqual(self.box.warning.call_args.args[1], "No Theme")

    def test_a_failing_suggester_is_reported_and_the_button_comes_back(self):
        self.run_theme(error=RuntimeError("x"))
        self.assertEqual(self.box.critical.call_args.args[1], "Theme Error")
        self.h.cfg.generate_btn.setEnabled.assert_called_with(True)

    def test_no_matches_empties_the_deck_and_says_what_to_tag(self):
        self.h._deckset.table.current_play_row = 0
        self.run_theme([])
        self.h._play_on_desk.assert_called_once_with(None)
        self.h._deckset.table.clear_deck.assert_called_once_with()
        self.h.cfg.save_btn.setEnabled.assert_called_with(False)
        self.assertIn("No tracks matched theme 'Christmas'", self.box.information.call_args.args[2])
        self.assertEqual(_status(self.h), "No tracks matched 'Christmas'.")

    def test_matches_are_loaded_with_a_dance_mix_hint(self):
        self.run_theme([_e("A"), _e("B"), _e("C", "CH")])
        self.h._deckset.table.load_theme.assert_called_once()
        self.assertEqual(self.h.ui_mode, "Theme")
        self.assertIn("3 tracks", self.h._show_hints.call_args.args[0][0])
        self.assertIn("×2", self.h._show_hints.call_args.args[0][0])
        self.assertEqual(_status(self.h), "Theme 'Christmas' — 3 tracks")

    def test_a_theme_that_never_loads_leaves_the_replay_and_suggester_alone(self):
        for theme, error in ((("", "", 0), None),
                             (("xmas", "Christmas", 20), RuntimeError("x"))):
            with self.subTest(theme=theme[0]):
                self.h.cfg.get_theme_config.return_value = theme
                self.h.replay_label, self.h.suggester = "Gala 2026", "own"
                self.run_theme(error=error)
                self.assertEqual((self.h.replay_label, self.h.suggester),
                                 ("Gala 2026", "own"))
                self.h._stash_active_replay.assert_not_called()


class M3uLoadTest(Case):
    def test_the_dialog_gets_the_wishlist_names_and_counts(self):
        wl = mock.MagicMock()
        wl.wishlist_entries.return_value = [1, 2]
        h = _host("_ask_warmup_options", _settings={"library_dir": ""})
        h._wishlists_with_titles.return_value = [wl]
        h.deck.return_value.name = ""
        h.library.lib = None
        with mock.patch.object(warm, "ask_warmup_options", return_value="opts") as ask:
            self.assertEqual(h._ask_warmup_options(), "opts")
        self.assertEqual(ask.call_args.args[1:4], ([], "", [("⭐  Wishlist", 2)]))

    def test_only_wishlists_with_titles_count(self):
        full, empty = mock.MagicMock(), mock.MagicMock()
        full.wishlist_entries.return_value = [1]
        empty.wishlist_entries.return_value = []
        h = _host("_wishlists_with_titles")
        h._deckset.wishlists = [empty, full]
        self.assertEqual(h._wishlists_with_titles(), [full])

    def test_an_m3u_resolves_through_the_library(self):
        h = _host("_entries_from_m3u_file")
        with mock.patch.object(gen, "read_playlist_text", return_value=("a\nb", "utf-8")), \
                mock.patch.object(gen, "playlist_paths", return_value=["a", "b"]), \
                mock.patch.object(gen, "resolve_playlist_entries",
                                  return_value=["E"]) as resolve:
            self.assertEqual(h._entries_from_m3u_file("C:/p/x.m3u", keep_repeats=True), ["E"])
        self.assertTrue(resolve.call_args.kwargs["keep_repeats"])

    def test_no_library_or_an_unreadable_file_gives_nothing(self):
        h = _host("_entries_from_m3u_file")
        with mock.patch.object(gen, "read_playlist_text", side_effect=OSError("gone")):
            self.assertEqual(h._entries_from_m3u_file("C:/p/x.m3u"), [])
        h.library.lib = None
        self.assertEqual(h._entries_from_m3u_file("C:/p/x.m3u"), [])

    def test_a_file_in_no_known_encoding_is_shown_not_swallowed(self):
        h = _host("_entries_from_m3u_file")
        with mock.patch.object(gen, "read_playlist_text",
                               side_effect=PlaylistEncodingError("not text")):
            self.assertEqual(h._entries_from_m3u_file("C:/p/x.m3u"), [])
        self.assertEqual(self.box.warning.call_args.args[2], "not text")

    def test_the_progress_dialog_follows_the_tick(self):
        h = _host("_m3u_progress")
        dlg, tick = h._m3u_progress("C:/p/party.m3u")
        self.assertEqual(dlg.shown_after, 250)
        self.assertIn("party.m3u", dlg.message)
        tick(1, 2, "x")
        self.assertEqual(dlg.progress, [(1, 2, "x")])
        gen.QApplication.processEvents.assert_called_once()

    def sized_m3u(self, size):
        import tempfile
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "big.m3u"
        path.write_bytes(b"x" * size)
        return str(path)

    def test_a_big_list_gets_its_dialog_before_the_read_starts(self):
        # The delayed show is a timer, and a read that blocks never lets it
        # fire: the window froze with nothing to look at until the first tick.
        h = _host("_m3u_progress")
        dlg, _tick = h._m3u_progress(self.sized_m3u(gen.BIG_M3U_BYTES))
        self.assertEqual(dlg.shown_after, 0)
        gen.QApplication.processEvents.assert_called_once()

    def test_a_small_list_still_waits_before_showing_a_dialog(self):
        h = _host("_m3u_progress")
        dlg, _tick = h._m3u_progress(self.sized_m3u(gen.BIG_M3U_BYTES - 1))
        self.assertEqual(dlg.shown_after, 250)
        gen.QApplication.processEvents.assert_not_called()

    def test_marked_rounds_win_over_the_derived_ones(self):
        a, b = _e("A"), _e("B")
        marked = {gen.path_key(a.path): "Vorrunde", gen.path_key(b.path): "Finale"}
        h = _host("_player_round_sections")
        with mock.patch.object(gen.planner.playlist.m3u_import, "m3u_marker_rounds",
                               return_value=marked):
            self.assertEqual(h._player_round_sections("x.m3u", [a, b]),
                             {str(a.path): "Vorrunde", str(b.path): "Finale"})

    def test_without_markers_the_rounds_come_from_the_order(self):
        a, b = _e("A"), _e("B")
        h = _host("_player_round_sections")
        with mock.patch.object(gen.planner.playlist.m3u_import, "m3u_marker_rounds",
                               return_value={}), \
                mock.patch.object(gen.planner.playlist.m3u_import, "running_order_rounds",
                                  return_value=[("Runde 1", [a, b])]) as order:
            got = h._player_round_sections("x.m3u", [a, b], warmup=False)
        self.assertEqual(got, {str(a.path): "Runde 1", str(b.path): "Runde 1"})
        self.assertIs(order.call_args.kwargs["warmup"], False)

    def player_list(self, entries, sections=None):
        h = _host("_load_player_list_from_m3u")
        h._entries_from_m3u_file.return_value = entries
        h._m3u_progress.return_value = (FakeBusy(), lambda *a, **k: None)
        h._player_round_sections.return_value = sections or {}
        table = mock.MagicMock()
        with mock.patch.object(gen, "PlaylistSuggester"):
            h._load_player_list_from_m3u(table, "C:/p/evening.m3u")
        return h, table

    def test_a_player_list_that_loads_nothing_says_so(self):
        h, table = self.player_list([])
        table.load_player_list.assert_not_called()
        self.assertIn("Nothing loadable from evening.m3u", _status(h))

    def test_a_player_list_becomes_the_decks_running_order(self):
        h, table = self.player_list([_e("A")], {"p": "Finale"})
        table.load_player_list.assert_called_once()
        self.assertEqual(table.m3u_path, Path("C:/p/evening.m3u"))
        h.set_deck_name.assert_called_once_with(table, "evening")
        self.assertEqual(_status(h), "evening — 1 tracks")
        self.assertTrue(FakeBusy.made[0].finished)


class HintsAndGapsTest(Case):
    def test_hints_go_to_the_hints_bar(self):
        """Joining, hiding and the 📐 Compact fold: tests.gui.test_hints_label."""
        h = _host("_show_hints")
        h._show_hints(["a", "b"])
        h.hints_lbl.set_hints.assert_called_once_with(["a", "b"])

    def test_a_library_still_loading_opens_no_dialog(self):
        h = _host("_show_library_gaps")
        h._library_still_loading.return_value = True
        with mock.patch.object(gen, "LibraryGapsDialog") as dlg:
            h._show_library_gaps()
        dlg.assert_not_called()

    def test_an_empty_library_asks_to_try_again(self):
        h = _host("_show_library_gaps")
        h._library_still_loading.return_value = False
        h.library.lib.entries = []
        h._show_library_gaps()
        self.assertIn("still loading", self.box.information.call_args.args[2])

    def gaps(self, jump_to, settings_dlg):
        h = _host("_show_library_gaps", settings_dlg=settings_dlg)
        h._library_still_loading.return_value = False
        h.library.lib.entries = [_e("A")]
        dlg = mock.MagicMock()
        dlg.jump_to = jump_to
        with mock.patch.object(gen, "LibraryGapsDialog", return_value=dlg), \
                mock.patch.object(gen.QTimer, "singleShot",
                                  side_effect=lambda _ms, fn: fn()):
            h._show_library_gaps()
        return h

    def test_closing_the_dialog_without_a_jump_changes_nothing(self):
        h = self.gaps(None, mock.MagicMock())
        h.show_library_filtered.assert_not_called()

    def test_a_jump_closes_settings_and_filters_the_pane(self):
        settings_dlg = mock.MagicMock()
        h = self.gaps(("SA", "S"), settings_dlg)
        settings_dlg.accept.assert_called_once()
        h.show_library_filtered.assert_called_once_with(dance="SA", cls="S", plays="never")

    def test_a_jump_without_an_open_settings_dialog_still_filters(self):
        h = self.gaps(("SA", "S"), None)
        h.show_library_filtered.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
