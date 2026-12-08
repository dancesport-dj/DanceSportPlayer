#!/usr/bin/env python3
"""What a deck's M3U and USB export get: its export jobs (review W7).

Run:  py -m unittest tests.gui.window.test_deck_export_jobs -v

The B0 fix (a5341979) moved an old gapped grid's columns up in
playlist_from_grid, but a stacked 📅 day deck went through split_day_rounds
first, which still read the raw keys against the compacted dances. And since
a static deck now keeps a dance hidden in every round in its list, the export
wrote that dance's block, with one "(no song found)" per heat.
"""
import tempfile
import unittest
from pathlib import Path

from gui.decks.deck_snapshot import playlist_from_grid
from gui.window.main_export import ExportMixin
from planner.models import DAY_COMP_SEP
from planner.playlist.m3u import export_m3u


class _Host(ExportMixin):
    def _playlist_from_grid(self, rounds_data, n_dances, progress_cb=None):
        return playlist_from_grid(rounds_data, n_dances, lambda path: path)


def comp_round(comp, grid, skip=()):
    r = {"name": f"{comp}{DAY_COMP_SEP}Final", "heats": 1, "grid": {"0": grid},
         "ctx": {"comp": comp, "cls": "S", "style": "Standard"}}
    if skip:
        r["skip_dances"] = list(skip)
    return r


class DeckExportJobsTest(unittest.TestCase):

    # ===== Acceptance criteria =====

    def test_an_old_gapped_day_deck_exports_each_title_under_its_dance(self):
        # Saved before B0: VW (column 2) hidden everywhere, `dances` compacted,
        # the grid still under the raw columns 0, 1, 3, 4.
        grid = {"0": "sw", "1": "tg", "3": "sf", "4": "qs"}
        data = {"dances": ["SW", "TG", "SF", "QS"], "dance_class": "S",
                "rounds": [comp_round("A", grid), comp_round("B", grid)]}
        jobs = _Host()._deck_export_jobs(data)
        self.assertEqual([j[0] for j in jobs], ["A", "B"])
        for _comp, playlist, dances, _cls in jobs:
            self.assertEqual(dances, ["SW", "TG", "SF", "QS"])
            self.assertEqual(playlist["Final"], [["sw", "tg", "sf", "qs"]])

    def test_a_dance_hidden_in_every_round_is_not_exported(self):
        data = {"dances": ["SW", "TG", "VW"], "dance_class": "S", "rounds": [
            {"name": "Vorrunde", "heats": 1, "grid": {"0": {"0": "a", "1": "b"}},
             "skip_dances": ["VW"]},
            {"name": "Finale", "heats": 1, "grid": {"0": {"0": "c", "1": "d"}},
             "skip_dances": ["VW"]}]}
        [(_comp, playlist, dances, _cls)] = _Host()._deck_export_jobs(data)
        self.assertEqual(dances, ["SW", "TG"])
        self.assertEqual(playlist, {"Vorrunde": [["a", "b"]], "Finale": [["c", "d"]]})

    # ===== Core behavior =====

    def test_the_m3u_of_a_dance_hidden_everywhere_has_no_empty_block(self):
        song = Path(tempfile.mkdtemp(prefix="dp_export_jobs_")) / "a.mp3"
        song.write_bytes(b"x")
        entry = type("E", (), {"path": song, "title": "A", "bpm": 0, "duration": 120})()
        data = {"dances": ["SW", "VW"], "dance_class": "S", "rounds": [
            {"name": "Finale", "heats": 1, "grid": {"0": {"0": "a"}},
             "skip_dances": ["VW"]}]}
        [(_c, playlist, dances, cls)] = _Host()._deck_export_jobs(data)
        playlist = {r: [[entry for _ in heat] for heat in heats]
                    for r, heats in playlist.items()}
        out = export_m3u(playlist, dances, "jobs", cls, out_path=song.with_suffix(".m3u"))
        self.assertNotIn("no song found", out.read_text(encoding="utf-8"))

    def test_a_dance_skipped_in_one_round_only_stays(self):
        data = {"dances": ["SW", "VW"], "dance_class": "S", "rounds": [
            {"name": "Vorrunde", "heats": 1, "grid": {"0": {"0": "a"}},
             "skip_dances": ["VW"]},
            {"name": "Finale", "heats": 1, "grid": {"0": {"0": "b", "1": "c"}}}]}
        [(_c, playlist, dances, _cls)] = _Host()._deck_export_jobs(data)
        self.assertEqual(dances, ["SW", "VW"])
        self.assertEqual(playlist["Finale"], [["b", "c"]])


if __name__ == "__main__":
    unittest.main()
