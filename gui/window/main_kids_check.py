"""🧒 🧑 The ready check's kids' and Jugend lines, and the table behind them.

Moved out of main_music.py (its size limit): which decks are for kids or
Jugend, by age or by name, how their titles are graded, and the
KidTitlesDialog the lines' "Show the titles…" button opens.
"""
from pathlib import Path
from typing import TYPE_CHECKING

from gui.dialogs.kid_titles_dialog import KidTitle, KidTitlesDialog
from planner import i18n
from planner.event import readiness
from planner.lyrics.kids import for_kids, for_youth, kid_check, kid_kinds, kid_marks, kid_maybe

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


class KidsCheckMixin(MainWindowHost):
    """Part of MainWindow: the 🚦 lines for tonight's kids' and Jugend decks."""

    def _kids_finding(self):
        """🧒 The titles on the Kinder and Junioren decks: any not for kids,
        any nobody has a transcript of. None while no such deck holds titles.
        A day deck counts by its first competition's age. A deck also counts
        by its name: Marcel's "Bambini_Kids_Teens_STD_final" was generated as
        Hauptgruppe (2026-12-06)."""
        return self._lyrics_finding(for_kids, readiness.kids_finding)

    def _youth_finding(self):
        """🧑 The same for the Jugend decks, under a line of its own."""
        return self._lyrics_finding(for_youth, readiness.youth_finding)

    def _lyrics_finding(self, deck_is_for, finding):
        cache = self.library.cache
        if cache is None:
            return None
        paths = list(self._kid_deck_paths(deck_is_for))
        if not paths:
            return None
        flagged, unchecked = kid_check(paths, cache.recorded_fingerprint)
        return finding(len(paths), flagged, unchecked,
                       maybe=kid_maybe(flagged, cache.recorded_fingerprint))

    def _kid_deck_paths(self, deck_is_for) -> dict[Path, list[str]]:
        """The titles on the decks `deck_is_for` picks (by age, or by the
        deck's name), each with the names of the decks it is on."""
        decks: dict[Path, list[str]] = {}
        for table in self._checkable_deck_tables():
            name = self.deck(table).title
            if not (deck_is_for(self._deck_meta(table)["age"]) or deck_is_for(name)):
                continue
            for entry in table.row_meta.entries():
                path = getattr(entry, "path", None)
                if path and name not in decks.setdefault(path, []):
                    decks[path].append(name)
        return decks

    def _kid_title_rows(self, deck_is_for) -> list[KidTitle]:
        """🚦 The kids' table: each title with its kind, its Kids-column mark
        and its decks, counted like the ready check's line."""
        cache = self.library.cache
        decks = self._kid_deck_paths(deck_is_for)
        if cache is None or not decks:
            return []
        kinds = kid_kinds(list(decks), cache.recorded_fingerprint)
        marks = kid_marks()
        return [KidTitle(path, kinds[path], marks.get(cache.recorded_fingerprint(path) or "", ""),
                         ", ".join(names))
                for path, names in decks.items()]

    def _show_kid_titles(self, deck_is_for, title: str) -> None:
        """🧒 / 🧑 The ready check's button: the titles behind its line, ▶ on
        the 🎧 pre-listen player, 📝 lyrics in the row menu."""
        dlg = getattr(self, "ready_dlg", None)

        def prehearing(path) -> bool:
            cue = self._cue_player()
            return cue is not None and cue.path == path

        changes: list[bool] = []
        titles = KidTitlesDialog(i18n.t(title), lambda: self._kid_title_rows(deck_is_for),
                                 prehear=lambda path: self.prehear(path, always=True),
                                 prehearing=prehearing, show_lyrics=self._show_lyrics,
                                 changed=lambda: changes.append(True), parent=dlg or self)
        titles.exec()
        titles.deleteLater()
        # Only now: grading again replaces the button whose click runs this.
        if changes and dlg is not None:
            dlg.refresh()
