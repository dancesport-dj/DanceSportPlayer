"""🎼 The library pane below the decks, and the list settings the panes report.

Split off gui/window/main_decks.py: showing, filtering and previewing from the
📚 library pane, and keeping what a header menu changed (columns, widths, dance
names) for every list of that kind, plus the tempo-reset and TSO toggles.
"""
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt

from planner import i18n
from planner.playlist.planned import is_planned, path_key
from planner.terms import dance_name
from shared.stores import save_settings

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


class LibraryPaneMixin(MainWindowHost):
    """The 📚 library pane and the per-kind list settings (MainWindow mixin)."""

    # ── 🎼 The library pane below the decks ─────────────────────────────────────
    def _on_library_pane_toggled(self, on: bool):
        """📚 toolbar toggle: show / hide the library browser entirely."""
        self.lib_tabs.setVisible(on)
        self._settings["library_pane"] = on
        save_settings(self._settings)
        self.statusBar().showMessage(
            "📚 Library browser shown" if on else "📚 Library browser hidden")

    def show_library_filtered(self, dance: str = "", cls: str = "",
                              plays: str = "", added: str = ""):
        """Reveal the 📚 library pane on ONE filtered view — 📊 the gap
        dashboard sends the user here to browse a thin dance × class."""
        if not self.lib_btn.isChecked():
            self.lib_btn.setChecked(True)   # fires _on_library_pane_toggled
        self.lib_tabs.setCurrentWidget(self.lib_browser)
        self.lib_browser.focus_filter(dance=dance, cls=cls, plays=plays,
                                       added=added)
        self.statusBar().showMessage(
            i18n.t("📚 Library filtered: %s")
            % (dance_name(dance, dance) or i18n.t("all dances"))
            + (i18n.t(" · class %s") % cls if cls else "")
            + (i18n.t(" · never played") if plays == "never" else ""))

    def _focus_library(self):
        """📚 A controller's focus button: the library pane comes on screen,
        unfolded, and takes the keyboard, so browsing and Space work in it."""
        if not self.lib_btn.isChecked():
            self.lib_btn.setChecked(True)   # fires _on_library_pane_toggled
        self.lib_tabs.setCurrentWidget(self.lib_browser)
        if self.lib_browser.is_folded():
            self.lib_browser.set_folded(False)
        self.lib_browser.table.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _on_lib_columns_reordered(self, order: list):
        self._settings["library_columns"] = list(order)
        save_settings(self._settings)

    def _on_lib_column_widths(self, widths: dict):
        # JSON keys are strings; store them that way for a clean round-trip.
        self._settings["library_col_widths"] = {str(k): int(v)
                                                 for k, v in widths.items()}
        save_settings(self._settings)

    def _on_lib_columns_hidden(self, hidden: list):
        # One pane, so one setting — unlike the decks, which keep theirs per
        # kind of list.
        self._settings["library_hidden_columns"] = [int(c) for c in hidden]
        save_settings(self._settings)

    def _on_lib_folder_view(self, on: bool):
        self._settings["library_folder_view"] = bool(on)
        save_settings(self._settings)

    def _on_lib_view_state(self, state: dict):
        """🔁 Filters, sort, folder and selection, for the next start."""
        self._settings["library_view"] = state
        save_settings(self._settings)

    def _on_lib_dance_names(self, short: bool):
        self._settings["library_short_dances"] = bool(short)
        save_settings(self._settings)

    def _on_lib_date_only(self, on: bool):
        self._settings["library_date_only"] = bool(on)
        save_settings(self._settings)

    def _on_lib_numbers(self, on: bool):
        self._settings["library_numbers"] = bool(on)
        save_settings(self._settings)

    def _on_columns_changed(self, kind: str, hidden: list):
        """A column was ticked off (or back on) in a header's right-click menu.

        It is a setting for the KIND of list, so every other deck / wishlist /
        party list gets the same treatment — the user sees one wishlist at a
        time and would otherwise have to repeat the tick four times."""
        cols = [int(c) for c in hidden]
        self._settings.setdefault("hidden_columns", {})[kind] = cols
        save_settings(self._settings)
        for t in self._deckset.all_tables:
            if t.list_kind == kind and t.hidden_columns() != cols:
                t.set_hidden_columns(cols)

    def _on_column_widths_changed(self, kind: str, widths: dict):
        """A handle was dragged to rest in one list of this kind — keep it, and
        give the others the same width. JSON keys are strings; store them that
        way for a clean round-trip, like library_col_widths."""
        cols = {str(k): int(v) for k, v in widths.items() if int(v) > 0}
        self._settings.setdefault("column_widths", {})[kind] = cols
        save_settings(self._settings)
        for t in self._deckset.all_tables:
            if t.list_kind == kind and t.column_widths() != widths:
                t.set_column_widths(cols)

    def _on_column_order_changed(self, kind: str, order: list):
        """A column was dragged elsewhere in one list of this kind — keep the
        order, and give the other lists of the kind the same one."""
        order = [int(c) for c in order]
        self._settings.setdefault("column_order", {})[kind] = order
        save_settings(self._settings)
        for t in self._deckset.all_tables:
            if t.list_kind == kind and t.column_order() != order:
                t.set_column_order(order)

    def _on_dance_names_changed(self, kind: str, short: bool):
        """The Dance column of this kind of list was switched between
        "Langsamer Walzer" and "LW" — the other lists of the kind follow."""
        short = bool(short)
        self._settings.setdefault("short_dances", {})[kind] = short
        save_settings(self._settings)
        for t in self._deckset.all_tables:
            if t.list_kind == kind:
                t.set_short_dances(short)

    def _on_tempo_reset_mode(self, on: bool):
        self._settings["tempo_reset_per_track"] = bool(on)
        save_settings(self._settings)

    def _on_tso_mode(self, on: bool):
        """TSO toggle flipped: persist it, and when switched ON pitch the title
        playing right now to the heat mean straight away (don't wait for the
        next track)."""
        self._settings["tso_equalize"] = bool(on)
        save_settings(self._settings)
        # …and it is the value of the list the card is serving.
        desk = self._acting_desk()
        t = getattr(desk, "tso_list", None) or self._engine_list()
        if t is not None:
            desk._list_vals(t).set("tso", on)
            self._autosave_playlist()
        if on:
            desk._equalize_heat_tempo(auto=True)

    def _on_gemuetlich_mode(self, on: bool):
        """🛋 toggle flipped: it is the value of the list the card is serving,
        and a title playing over the top tempo is slowed down at once."""
        desk = self._acting_desk()
        t = self._engine_list()
        if t is not None:
            desk._list_vals(t).set("gemuetlich", on)
            self._autosave_playlist()
        if on:
            desk._hold_gemuetlich(auto=True)

    def _on_lib_tab_changed(self, index: int):
        """The fold clamps the whole pane, so a folded library would leave the
        🏆 tab a sliver — switching tabs unfolds it."""
        if index and self.lib_browser.is_folded():
            self.lib_browser.set_folded(False)

    def _on_lib_play(self, path: Path | None, row: int, pane=None):
        """▶ / double-click in the library — or the tournament — pane: heard
        on the 🎧 pre-listen player, with its mini player anchored to the
        clicked row. Never the main player: the deck and the card stay as
        they are. `pane` is which of the two asked for it."""
        pane = pane if pane is not None else self.lib_browser
        self._reset_aux_play_markers(keep=pane)
        self.prehear(path, always=True)
        if path is not None:
            self._show_cue_view(pane.table, row, Path(path).stem)

    def _prehear_list_row(self, table, row: int, path: Path):
        """🎧 A wishlist row's Pre-listen: heard like ▶ in the 📚 pane, with
        the mini player under the row, while ▶ on the row stays the hall's
        music. Picked again while it plays, it stops."""
        cue = self._cue_player()
        if cue is not None and cue.path == path:
            self.prehear(None, always=True)
            return
        self._reset_aux_play_markers(keep=table)
        self.prehear(path, always=True)
        self._show_cue_view(table, row, path.stem)

    def _on_lib_unplanned_toggled(self, on: bool):
        """🆕 filter switched in the library pane — feed it the planned set."""
        if on:
            self._refresh_library_planned_filter()

    def _refresh_library_planned_filter(self):
        """Build the set of library paths already used in the open decks and hand it
        to the library browser. Matches by full path AND by content fingerprint, so a
        renamed/relocated copy of a planned track is hidden too; the 📁 folder view
        keeps such a copy and marks it, so those are handed over apart as well."""
        if getattr(self, "lib_browser", None) is None:
            return
        if not self.lib_browser.unplanned_active():
            return
        paths, fps = self.deck_dedup_index()
        copies = set()
        fingerprint = (self.library.cache.recorded_fingerprint
                       if self.library.cache is not None else None)
        # 🌐 lists the global index, whose tracks need not be favorites.
        for lib in (self.library.lib, self.library.global_lib):
            for e in (lib.entries if lib is not None else ()):
                p = getattr(e, "path", None)
                # The browser looks each track up by its `path_key`, as `paths` holds it.
                if is_planned(p, paths, fps, fingerprint) and path_key(p) not in paths:
                    copies.add(path_key(p))
        self.lib_browser.set_planned_paths(paths | copies, copies=copies)
