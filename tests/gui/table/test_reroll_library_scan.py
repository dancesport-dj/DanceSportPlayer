"""A dance or round re-roll walks the library once, not once per heat.

Run:  py -m unittest tests.gui.table.test_reroll_library_scan -v

A re-roll keeps library copies of planned titles out of the draw
(`_exclude_with_dupes`). It walked the whole library for the titles kept, and
again for every title it picked: a dance with six heats on a 54k library was
seven walks of 54k entries. The library's names and fingerprints are now
indexed once per re-roll; the copies left out are the same.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR", tempfile.mkdtemp(prefix="dp_reroll_scan_"))

from PySide6.QtWidgets import QApplication, QWidget

from gui.table import table_regen
from gui.table.playlist_table import PlaylistTable
from gui.table.table_dupes import TableDupesMixin
from planner.generate.suggester import PlaylistSuggester
from planner.models import MusicEntry, RoundConfig
from planner.music.library import MusicLibrary
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])
MUSIC = Path(tempfile.mkdtemp(prefix="dp_reroll_scan_m_"))
HEATS = 4


def _waltz(name: str, folder: str = "") -> MusicEntry:
    path = MUSIC / folder / f"{name} (LW 29).mp3"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(b"ID3")
    return MusicEntry(path=path, title=name, dance="LW", bpm=29, popularity=3)


class _Win(QWidget):
    def __init__(self):
        super().__init__()
        self._settings = {"app_mode": "full"}


class RerollLibraryScanTest(unittest.TestCase):

    def setUp(self):
        self.planned = [_waltz(f"Heat {i}") for i in range(HEATS)]
        self.fresh = [_waltz(f"Fresh {i}") for i in range(HEATS)]
        # A copy of the first fresh title in another folder: same file name.
        self.copy = _waltz("Fresh 0", folder="copies")
        self.lib = MusicLibrary()
        self.lib.entries += [*self.planned, *self.fresh, self.copy,
                             *(_waltz(f"Other {i}") for i in range(30))]
        win = _Win()
        self.t = PlaylistTable()
        self.t.setParent(win)
        self.addCleanup(reap_widget, win)
        self.t.load({"Endrunde": [[e] for e in self.planned]}, ["LW"],
                    [RoundConfig(name="Endrunde", heats=HEATS, tier="final")],
                    "A", play_cb=None, suggester=PlaylistSuggester(self.lib),
                    use_timbre=False, style="Standard")
        self.excluded = []
        picks = iter(self.fresh)

        def regenerate(_dance, _cls, _tier, exclude, **_kw):
            self.excluded.append(set(exclude))
            return next(picks)
        self.t.suggester.regenerate = regenerate

    def walks(self, run) -> int:
        """How many library entries were keyed for duplicates inside `run`."""
        real = TableDupesMixin._dup_keys
        keyed = []

        def counting(table, entry):
            keyed.append(entry)
            return real(table, entry)
        with mock.patch.object(TableDupesMixin, "_dup_keys", counting):
            run()
        return len(keyed)

    # ===== Acceptance criteria =====

    def test_a_dance_reroll_keys_the_library_once(self):
        keyed = self.walks(lambda: self.t._regen_dance("Endrunde", 0, "LW"))
        # The library once, plus the picks themselves: not the library per heat.
        self.assertLessEqual(keyed, len(self.lib.entries) + 2 * HEATS)

    def test_a_round_reroll_keys_the_library_once(self):
        keyed = self.walks(lambda: self.t._regen_round("Endrunde"))
        self.assertLessEqual(keyed, len(self.lib.entries) + 2 * HEATS)

    def test_a_reroll_that_needs_no_exclusion_does_not_index_the_library(self):
        # Review W8: every heat replaced and a dance that may repeat (PD):
        # nothing is kept and no pick is excluded, so no library walk at all.
        with mock.patch.object(table_regen, "ALLOW_REPEAT", {"LW"}):
            keyed = self.walks(lambda: self.t._regen_dance("Endrunde", 0, "LW"))
        self.assertEqual(keyed, 0)

    # ===== Core behavior =====

    def test_a_copy_of_a_pick_is_still_kept_out_of_the_next_heat(self):
        self.t._regen_dance("Endrunde", 0, "LW")
        self.assertIn(str(self.copy.path), self.excluded[1])

    def test_no_heat_of_a_reroll_draws_its_own_title_again(self):
        # Followup F34: ↺ on one row held its own title out, ↺ on the dance or
        # the round did not, so a heat could come back unchanged.
        for reroll in (lambda: self.t._regen_dance("Endrunde", 0, "LW"),
                       lambda: self.t._regen_round("Endrunde")):
            before = [m.entry for _r, m in self.t.row_meta.numbered()]
            self.excluded.clear()
            picks = iter(self.fresh)
            self.t.suggester.regenerate = (
                lambda _d, _c, _t, exclude, _picks=picks, **_kw:
                self.excluded.append(set(exclude)) or next(_picks))
            reroll()
            for held, excluded in zip(before, self.excluded, strict=True):
                self.assertIn(str(held.path), excluded)

    def test_a_heat_keeps_its_title_when_the_library_has_no_other(self):
        only = self.planned

        def regenerate(_dance, _cls, _tier, exclude, **_kw):
            return next((e for e in only if str(e.path) not in exclude), None)
        self.t.suggester.regenerate = regenerate
        self.t._regen_dance("Endrunde", 0, "LW")
        titles = [m.entry.title for _r, m in self.t.row_meta.numbered()]
        self.assertEqual(sorted(titles), sorted(e.title for e in only))


if __name__ == "__main__":
    unittest.main()
