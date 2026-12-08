"""The warm-up panel's flows (moved out of test_generate_flows.py)."""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_warmup_flows_"))

from types import SimpleNamespace
from unittest import mock

from gui.window import main_generate as gen
from gui.window import main_warmup as warm
from tests.gui.test_generate_flows import Case, FakeBusy, FakeWorker, _e, _host, _status


class WarmupPanelM3uTest(Case):
    def load(self, entries, heat_plan=(), sections=None):
        h = _host("_load_warmup_from_m3u", "_show_loaded_warmup")
        h._entries_from_m3u_file.return_value = entries
        busy = FakeBusy()
        h._m3u_progress.return_value = (busy, lambda *a, **k: None)
        h._warmup_title = lambda s: "🤸 " + s
        h._player_round_sections.return_value = sections or {}
        table = mock.MagicMock()
        with mock.patch.object(warm, "PlaylistSuggester"), \
                mock.patch.object(gen.planner.playlist.m3u_import, "m3u_marker_heats",
                                  return_value=list(heat_plan)):
            h._load_warmup_from_m3u(table, "C:/p/party.m3u")
        return h, table, busy

    def test_nothing_loadable_leaves_the_panel_alone(self):
        h, table, busy = self.load([])
        table.load_warmup.assert_not_called()
        self.assertTrue(busy.finished)
        self.assertIn("nothing loadable from party.m3u", _status(h))

    def test_a_training_list_with_every_title_keeps_its_heats(self):
        h, table, _busy = self.load([_e("A"), _e("B")], [("Final", 2, 2)])
        self.assertEqual(table.load_warmup.call_args.kwargs["heat_plan"], [("Final", 2, 2)])
        table.remove_duplicate_titles.assert_called_once_with(on_load=True)
        h._party_list_alone.assert_called_once()

    def test_a_training_list_missing_titles_loses_its_heats(self):
        _h, table, _busy = self.load([_e("A")], [("Final", 2, 2)], sections={})
        self.assertEqual(table.load_warmup.call_args.kwargs["heat_plan"], [])

    def test_a_running_order_is_cut_into_the_rounds_it_is_played_in(self):
        _h, table, _busy = self.load([_e("A")], sections={"p": "Finale"})
        table.load_player_list.assert_called_once()
        table.load_warmup.assert_not_called()

class WarmupBuildTest(Case):
    def options(self, **kw):
        base = dict(source="library", unused_only=False, mode="class", style="Latin",
                    dance_class="S", max_tracks=10, fresh_ratio=0.5, relax=True)
        base.update(kw)
        return base

    def start(self, opts, entries=None, planned=()):
        h = _host("_generate_warmup", _settings={"library_dir": "C:/lib"})
        h.library.lib.entries = entries if entries is not None else [_e("A"), _e("B", "CH")]
        h.library.cache = None
        h._ask_warmup_options.return_value = opts
        h.deck_dedup_index.return_value = (set(), set())
        with mock.patch.object(warm, "WarmupBuilder", FakeWorker), \
                mock.patch.object(warm, "is_non_turnier", return_value=False), \
                mock.patch.object(warm, "is_planned",
                                  side_effect=lambda path, *_a: path in planned), \
                mock.patch.object(gen.planner.generate.warmup, "warmup_code",
                                  side_effect=lambda e: e.dance):
            h._generate_warmup()
        return h

    def told(self):
        return self.box.information.call_args.args[2]

    def test_a_library_still_loading_asks_to_try_again(self):
        h = _host("_generate_warmup")
        h.library.lib.entries = []
        h._generate_warmup()
        self.assertIn("still loading", self.told())

    def test_a_cancelled_dialog_builds_nothing(self):
        self.start(None)
        self.assertEqual(FakeWorker.made, [])

    def test_a_class_warmup_starts_its_worker_behind_a_bar(self):
        h = self.start(self.options())
        worker, busy = FakeWorker.made[0], FakeBusy.made[0]
        self.assertTrue(worker.started)
        self.assertEqual(worker.args[1], "class")
        self.assertEqual(worker.args[2]["max_tracks"], 10)
        self.assertEqual(busy.shown_after, 0)
        self.assertIn("Latin S", h.warmup_label)
        self.assertEqual(h.warmup_opts["dances"], {"SA", "CH"})
        self.assertEqual(worker.done.slots, [h._on_warmup_done])
        self.assertEqual(worker.error.slots, [h._on_warmup_error])
        worker.progress.slots[0](3, 9)
        self.assertEqual(busy.progress, [(3, 9)])

    def test_the_worker_gets_the_librarys_title_twins(self):
        """The generator knows a song filed under two names by the library's
        title twins; a warm-up list must too."""
        h = self.start(self.options())
        self.assertEqual(FakeWorker.made[0].title_twins, h.library.lib.title_twins)

    def test_a_competition_training_is_relaxed_and_named_for_the_class(self):
        opts = self.options(mode="competition",
                            competition={"style": "Latin", "dance_class": "A"})
        h = self.start(opts)
        self.assertTrue(FakeWorker.made[0].args[2]["relax"])
        self.assertIn("Latin A", h.warmup_label)

    def test_a_party_list_is_just_called_party(self):
        h = self.start(self.options(mode="party", etds={"late_ww": True}))
        self.assertEqual(h.warmup_label, "Party")
        self.assertEqual(FakeWorker.made[0].args[2], {"late_ww": True})

    def test_an_m3u_source_with_nothing_resolvable_stops(self):
        h = _host("_generate_warmup")
        h.library.lib.entries = [_e("A")]
        h._ask_warmup_options.return_value = self.options(source="m3u", m3u_path="x.m3u")
        h._entries_from_m3u_file.return_value = []
        h._generate_warmup()
        self.assertIn("No resolvable tracks", self.told())

    def test_an_m3u_source_with_tracks_builds_from_them(self):
        h = _host("_generate_warmup", _settings={})
        h.library.lib.entries = [_e("A")]
        h.library.cache = None
        h._ask_warmup_options.return_value = self.options(source="m3u", m3u_path="x.m3u")
        h._entries_from_m3u_file.return_value = [_e("M")]
        with mock.patch.object(warm, "WarmupBuilder", FakeWorker):
            h._generate_warmup()
        self.assertEqual([e.title for e in FakeWorker.made[0].args[0]], ["M"])

    def test_wishlist_sources(self):
        wl = mock.MagicMock()
        wl.wishlist_entries.return_value = [_e("W"), _e("W")]
        for opts, has_titles in ((self.options(source="wishlists"), True),
                                 (self.options(source="wishlists", wishlist_picks=[0]), True),
                                 (self.options(source="wishlists"), False)):
            with self.subTest(picks=opts.get("wishlist_picks"), has_titles=has_titles):
                FakeWorker.made = []
                self.box.reset_mock()
                h = _host("_generate_warmup", _settings={})
                h.library.lib.entries = [_e("A")]
                h.library.cache = None
                h._ask_warmup_options.return_value = opts
                wl.wishlist_entries.return_value = [_e("W"), _e("W")] if has_titles else []
                h._wishlists_with_titles.return_value = [wl]
                with mock.patch.object(warm, "WarmupBuilder", FakeWorker):
                    h._generate_warmup()
                if has_titles:
                    self.assertEqual(len(FakeWorker.made[0].args[0]), 1)
                else:
                    self.assertIn("wishlists are empty", self.told())

    def test_folder_sources(self):
        with mock.patch.object(warm, "entries_in_folders", return_value=[]):
            self.start(self.options(source="folders", folders=["SA"]))
            self.assertIn("hold no titles", self.told())
            self.start(self.options(source="folders", folders=[]))
            self.assertIn("Choose at least one", self.told())
        with mock.patch.object(warm, "entries_in_folders", return_value=[_e("F")]):
            self.start(self.options(source="folders", folders=["SA"]))
        self.assertEqual([e.title for e in FakeWorker.made[0].args[0]], ["F"])

    def test_only_titles_not_yet_in_a_deck_are_used_when_asked(self):
        a, b = _e("A"), _e("B")
        self.start(self.options(unused_only=True), [a, b], planned={a.path})
        self.assertEqual([e.title for e in FakeWorker.made[0].args[0]], ["B"])
        FakeWorker.made = []
        self.start(self.options(unused_only=True), [a, b], planned={a.path, b.path})
        self.assertEqual(FakeWorker.made, [])
        self.assertIn("already in a deck", self.told())

    def test_a_worker_error_is_shown(self):
        h = _host("_on_warmup_error")
        h._on_warmup_error("no memory")
        self.assertEqual(self.box.critical.call_args.args[2], "no memory")
        self.assertEqual(_status(h), "Practice failed.")

class WarmupDoneTest(Case):
    def done(self, entries, opts):
        h = _host("_on_warmup_done", warmup_opts=opts)
        h._warmup_title = lambda s: "🤸 " + s
        table = h._deckset.warmup_table
        with mock.patch.object(warm, "PlaylistSuggester"), \
                mock.patch.object(gen.planner.generate.warmup, "warmup_code",
                                  side_effect=lambda e: e.dance), \
                mock.patch.object(gen.planner.generate.training, "competition_plan",
                                  return_value=["plan"]):
            h._on_warmup_done(entries)
        return h, table

    def test_no_tracks_is_explained_and_nothing_is_loaded(self):
        h, table = self.done([], {})
        table.load_warmup.assert_not_called()
        self.assertIn("No matching tracks", self.box.information.call_args.args[2])
        self.assertEqual(_status(h), "Practice: no matching tracks.")

    def test_a_class_list_loads_with_its_style_and_class(self):
        h, table = self.done([_e("A"), _e("B")], {"mode": "class", "style": "Latin",
                                                  "dance_class": "A", "relax": False})
        args = table.load_warmup.call_args
        self.assertEqual(args.args[2:5], ("Latin", "A", False))
        self.assertEqual(args.kwargs["heat_plan"], [])
        self.assertIn("by timbre", h._show_hints.call_args.args[0][0])
        h._party_list_alone.assert_called_once()
        self.assertIn("2 tracks", _status(h))

    def test_a_competition_training_gets_its_heat_plan(self):
        comp = {"style": "Standard", "dance_class": "B", "dances": ["LW"], "heats": 2,
                "rounds": 2, "final_heats": 1}
        _h, table = self.done([_e("A")], {"mode": "competition", "competition": comp})
        self.assertEqual(table.load_warmup.call_args.kwargs["heat_plan"], ["plan"])
        self.assertEqual(table.load_warmup.call_args.args[2:4], ("Standard", "B"))

    def test_a_party_list_has_no_style_and_swaps_from_the_end(self):
        h, table = self.done([_e("A")], {"mode": "party"})
        self.assertEqual(table.load_warmup.call_args.args[2], "")
        self.assertIn("from the end", h._show_hints.call_args.args[0][0])

class WarmupPanelTest(Case):
    def test_the_panel_takes_the_column_the_playlists_held(self):
        h = _host("_party_list_alone")
        split = h.grid.right_split
        split.sizes.return_value = [100, 50, 30, 20]
        h.grid.warmup_box, h.grid.wish_split = "box", "wish"
        split.indexOf.side_effect = lambda w: {"box": 2, "wish": 1}[w]
        h._party_list_alone()
        split.setSizes.assert_called_once_with([0, 40, 140, 20])
        self.assertEqual(h._deckset.deck_count, 0)
        h._set_wish_state.assert_called_once_with(1)
        h._on_table_focused.assert_called_once_with(h._deckset.warmup_table)

    def test_the_manual_button_mirrors_the_list(self):
        for manual, glyph in ((True, "✋"), (False, "🔒")):
            with self.subTest(manual=manual):
                h = _host("_sync_warmup_manual_btn")
                t = h._deckset.warmup_table
                t.player_list, t.warmup = manual, True
                t.row_meta.song_rows.return_value = [1]
                btn = mock.MagicMock()
                h._sync_warmup_manual_btn(btn)
                btn.setVisible.assert_called_once_with(True)
                btn.setChecked.assert_called_once_with(manual)
                btn.setText.assert_called_once_with(glyph)

    def test_the_toggle_goes_the_other_way_round(self):
        h = _host("_warmup_toggle_manual")
        h._deckset.warmup_table.player_list = True
        h._warmup_toggle_manual("btn")
        h._warmup_to_auto.assert_called_once_with("btn")
        h._deckset.warmup_table.player_list = False
        h._warmup_toggle_manual("btn")
        h._warmup_to_manual.assert_called_once_with("btn")

    def test_going_manual_keeps_what_the_list_was_built_with(self):
        h = _host("_warmup_to_manual")
        t = h._deckset.warmup_table
        t.warmup_style, t.warmup_class, t.warmup_relax, t.heat_plan = "Latin", "A", False, [1]
        h._warmup_to_manual("btn")
        self.assertEqual(t.auto_params, ("Latin", "A", False, [1]))
        t.become_player_list.assert_called_once()
        h._autosave_playlist.assert_called_once()
        self.assertIn("Manual", _status(h))

    def test_going_automatic_restores_those_or_the_plain_defaults(self):
        for params, expected in ((("Std", "B", False, [2]), ("Std", "B", False, [2])),
                                 (None, ("", "S", True, []))):
            with self.subTest(params=params):
                h = _host("_warmup_to_auto")
                t = SimpleNamespace(player_list=True, reload_warmup=mock.MagicMock())
                if params:
                    t.auto_params = params
                h._deckset.warmup_table = t
                h._warmup_to_auto("btn")
                self.assertEqual((t.warmup_style, t.warmup_class, t.warmup_relax, t.heat_plan),
                                 expected)
                self.assertFalse(t.player_list)
                t.reload_warmup.assert_called_once_with(rebuild=True)
                self.assertIn("Automatic", _status(h))

    def test_shuffle_and_check_show_only_on_a_party_list_with_titles(self):
        h = _host("_sync_warmup_shuffle_btn")
        t = h._deckset.warmup_table
        t.party_swap.return_value = True
        t.row_meta.song_rows.return_value = [1]
        h._sync_warmup_shuffle_btn()
        h.warmup_shuffle_btn.setVisible.assert_called_with(True)
        t.row_meta.song_rows.return_value = []
        h._sync_warmup_shuffle_btn()
        h.warmup_check_btn.setVisible.assert_called_with(False)

    def test_shuffling_reorders_with_the_last_builds_late_rules(self):
        h = _host("_shuffle_warmup", warmup_opts={"etds": {"late_ww": False}})
        t = h._deckset.warmup_table
        t.party_swap.return_value = True
        t.row_meta.entries.return_value = [_e("A"), _e("B")]
        t.warmup_label = ""
        with mock.patch.object(warm, "reshuffle_warmup", return_value=["B", "A"]) as shuffle:
            h._shuffle_warmup()
        self.assertEqual((shuffle.call_args.kwargs["late_ww"], shuffle.call_args.kwargs["late_pd"]),
                         (False, True))
        t.reload_warmup.assert_called_once_with(["B", "A"])
        t.notify_changed.assert_called_once()
        self.assertIn("2 tracks", _status(h))

    def test_shuffling_keeps_the_last_builds_round_order(self):
        h = _host("_shuffle_warmup",
                  warmup_opts={"etds": {"round_pattern": "S5 L5 M2"}})
        t = h._deckset.warmup_table
        t.party_swap.return_value = True
        t.row_meta.entries.return_value = [_e("A"), _e("B")]
        t.warmup_label = ""
        with mock.patch.object(warm, "reshuffle_warmup", return_value=["B", "A"]) as shuffle:
            h._shuffle_warmup()
        self.assertEqual(shuffle.call_args.kwargs["round_pattern"], "S5 L5 M2")

    def test_shuffling_a_list_that_cannot_be_shuffled_does_nothing(self):
        h = _host("_shuffle_warmup")
        t = h._deckset.warmup_table
        t.party_swap.return_value = False
        t.row_meta.entries.return_value = [_e("A")]
        with mock.patch.object(warm, "reshuffle_warmup") as shuffle:
            h._shuffle_warmup()
        shuffle.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
