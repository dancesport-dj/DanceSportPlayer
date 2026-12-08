"""The tab strip over the decks: the two Group tabs (A-D, E-H) and the
tournament day's tabs, their names, menus and switching.

Split off gui.window.main_decks as a MainWindow mixin; DeckLayoutMixin
inherits it, so MainWindow keeps its list of bases.
"""
import logging
from typing import TYPE_CHECKING

from PySide6.QtWidgets import (
    QInputDialog,
    QMenu,
)

from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from planner import i18n
from shared import ask

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.decks")


# The labels of the two Group tabs while the user has not named them.
GROUP_TAB_DEFAULTS = ("Group A–D", "Group E–H")


class DeckTabsMixin(MainWindowHost):
    """The Group and day tabs the decks sit on."""

    def _deck_tab_index(self, table: PlaylistTable) -> int:
        """Which top-level tab page (Group A–D, Group E–H or 📅 Tournament
        day) holds this deck."""
        if table in self._deckset.day_decks:
            return self.grid.day_page()
        return self.grid.group_page(table in (
            self._deckset.tableE, self._deckset.tableF,
            self._deckset.tableG, self._deckset.tableH))

    def _day_tab_index(self, table: PlaylistTable) -> int:
        """Which 📅 sub-tab (Group A–D or Group E–H) holds this day deck."""
        return self.grid.day_group_page(table in self._deckset.day_decks[4:])

    def _day_plan_active(self) -> bool:
        """True while any 📅 day deck holds tracks — drives the visibility of the
        Tournament-day tab (its decks are only ever filled by the day planner)."""
        return any(t.rowCount() > 0 for t in self._deckset.day_decks)

    def _set_day_tab_title(self, title: str):
        """Label the 📅 top-level tab: the competition/event name when the user
        renamed it (persisted in the autosave env), the generic default otherwise."""
        self.day_tab_title = (title or "").strip()
        self.grid.deck_tabs.setTabText(
            self.grid.day_page(), f"📅 {self.day_tab_title}" if self.day_tab_title
            else "📅 Tournament day")

    def _rename_day_tab(self):
        """Double-click on the 📅 tab: rename it to the competition name,
        e.g. "DanceComp 2026" (empty input restores the default label)."""
        title, ok = QInputDialog.getText(
            self, "Rename tournament day",
            "Competition name (empty = default):",
            text=getattr(self, "day_tab_title", ""))
        if not ok:
            return
        self._set_day_tab_title(title)
        self._autosave_playlist()

    def _set_group_tab_title(self, second: bool, title: str):
        """Label the Group A–D (or with `second` E–H) tab: the name the user
        gave it (persisted in the autosave env), the default label otherwise."""
        title = (title or "").strip()
        self.grid.group_titles[int(second)] = title
        page = self.grid.group_page(second)
        if not title:
            self.grid.deck_tabs.setTabText(page, GROUP_TAB_DEFAULTS[int(second)])
            return
        with i18n.verbatim():   # a name typed by hand is data, not chrome
            self.grid.deck_tabs.setTabText(page, title)

    def _rename_group_tab(self, page: int):
        """Double-click on a Group tab: give it a name of its own, e.g.
        "Standard Senioren" (empty input restores the default label)."""
        second = page == self.grid.group_page(True)
        title, ok = QInputDialog.getText(
            self, "Rename tab", "Name (empty = default):",
            text=self.grid.group_titles[int(second)])
        if not ok:
            return
        self._set_group_tab_title(second, title)
        self._autosave_playlist()

    def _close_day_plan(self):
        """✕ on the 📅 tab: clear every day deck and retire the whole tab view
        (confirmed first while any day deck still holds tracks)."""
        filled = [t for t in self._deckset.day_decks if t.rowCount() > 0]
        if filled:
            n = len(filled)
            ans = ask.confirm(self, "Close tournament day",
                (i18n.t("Close the tournament-day view? This clears %d day playlist.")
                 if n == 1 else
                 i18n.t("Close the tournament-day view? This clears %d day playlists."))
                % n, default=False)
            if not ans:
                return
        with self._autosave_held():
            for t in self._deckset.day_decks:
                self._blank_deck(t)
        self._set_day_tab_title("")
        self.day_tab_keep = False
        self._apply_deck_view()
        self._autosave_playlist()
        self.statusBar().showMessage("📅 Tournament day closed.")

    def _clear_day_plan(self):
        """🧹 on the 📅 tab: empty every day playlist (confirmed first). The tab
        stays open with its name kept — only ✕ Close retires it."""
        filled = [t for t in self._deckset.day_decks if t.rowCount() > 0]
        if not filled:
            return
        n = len(filled)
        ans = ask.confirm(self, "Clear tournament day",
            (i18n.t("Clear the %d day playlist?") if n == 1
             else i18n.t("Clear all %d day playlists?")) % n, default=False)
        if not ans:
            return
        with self._autosave_held():
            for t in self._deckset.day_decks:
                self._blank_deck(t)
        self.day_tab_keep = True
        self._apply_deck_view()
        self._autosave_playlist()
        self.statusBar().showMessage("🧹 Tournament-day playlists cleared.")

    def _group_tab_menu(self, page: int, global_pos):
        """Right-click on a Group A–D / E–H tab: save that page's decks as .m3u
        files, clear them, or rename the tab."""
        decks = [t for t in self._deckset.decks if self._deck_tab_index(t) == page]
        filled = any(t.rowCount() > 0 for t in decks)
        menu = QMenu(self)
        save = menu.addAction("💾  Save all playlists as M3U")
        save.setEnabled(filled)
        clear = menu.addAction("🧹  Clear all playlists")
        clear.setEnabled(filled)
        rename = menu.addAction("✏️  Rename tab…")
        menu.addSeparator()
        new_day = self._add_new_day_action(menu)
        act = menu.exec(global_pos)
        if act is save:
            self._save_all_playlists(decks=decks)
        elif act is clear:
            self._clear_group_tab(page)
        elif act is rename:
            self._rename_group_tab(page)
        elif act is new_day:
            self._new_day_tab()

    def _add_new_day_action(self, menu: QMenu):
        """📅 New tournament day… — greyed out while the one 📅 tab is shown."""
        act = menu.addAction("📅  New tournament day…")
        act.setEnabled(not self.grid.deck_tabs.isTabVisible(self.grid.day_page()))
        return act

    def _tab_strip_menu(self, global_pos):
        """Right-click on the tab strip beside the tabs: open a 📅 tab."""
        menu = QMenu(self)
        new_day = self._add_new_day_action(menu)
        if menu.exec(global_pos) is new_day:
            self._new_day_tab()

    def _new_day_tab(self):
        """Open the 📅 tab empty under a competition name typed by hand, for a
        day put together without the day planner. It stays open like after
        🧹 Clear until ✕ retires it."""
        title, ok = QInputDialog.getText(
            self, "New tournament day", "Competition name:")
        if not ok or not title.strip():
            return
        self._set_day_tab_title(title)
        self.day_tab_keep = True
        self._apply_deck_view()
        self.grid.deck_tabs.setCurrentWidget(self.grid.day_tabs)
        self._autosave_playlist()

    def _clear_group_tab(self, page: int):
        """Empty every deck on one Group tab page (confirmed first) — the other
        page, the 📅 day decks and the wishlists stay untouched."""
        decks = [t for t in self._deckset.decks if self._deck_tab_index(t) == page]
        filled = [t for t in decks if t.rowCount() > 0]
        if not filled:
            return
        n = len(filled)
        ans = ask.confirm(self, "Clear playlists",
            (i18n.t("Clear the %d playlist on “%s”?") if n == 1
             else i18n.t("Clear all %d playlists on “%s”?"))
            % (n, self.grid.deck_tabs.tabText(page)), default=False)
        if not ans:
            return
        with self._autosave_held():
            for t in filled:
                self._blank_deck(t)
        self._autosave_playlist()
        self.statusBar().showMessage(
            i18n.t("🧹 %s playlists cleared.") % self.grid.deck_tabs.tabText(page))

    def _day_tab_menu(self, global_pos):
        """Right-click on the 📅 tab: save every competition as its own M3U
        (and file them in 🏆 Tournaments), or reach the clear / rename / close
        actions without the ✕ / double-click gestures."""
        menu = QMenu(self)
        save = menu.addAction("💾  Save all competition M3Us")
        save.setEnabled(self._day_plan_active())
        file_in = menu.addAction("🏆  Save all and add to Tournaments")
        file_in.setEnabled(self._day_plan_active())
        clear = menu.addAction("🧹  Clear all playlists")
        clear.setEnabled(self._day_plan_active())
        rename = menu.addAction("✏️  Rename tab…")
        close = menu.addAction("✕  Close tournament day")
        act = menu.exec(global_pos)
        if act is save:
            self._save_day_plan_m3us()
        elif act is file_in:
            self._save_day_plan_m3us(file_in_tree=True)
        elif act is clear:
            self._clear_day_plan()
        elif act is rename:
            self._rename_day_tab()
        elif act is close:
            self._close_day_plan()

    def _ensure_deck_tab_visible(self, table: PlaylistTable):
        """Bring the tab page holding `table` to the front (whenever that tab is
        shown — 8-deck mode or an active 📅 day plan; day decks also front
        their sub-tab)."""
        if self._is_deck(table):
            idx = self._deck_tab_index(table)
            if self.grid.deck_tabs.isTabVisible(idx):
                self.grid.deck_tabs.setCurrentIndex(idx)
                if table in self._deckset.day_decks:
                    self.grid.day_tabs.setCurrentIndex(self._day_tab_index(table))

    def _on_deck_tab_changed(self, index: int):
        """Focus the first open deck on the page the user switched to, so
        Generate / Save / ↺ target a deck you can actually see."""
        if getattr(self, "restoring", False):
            return
        self._refit_deck_section()
        if index == self.grid.day_page():
            self._on_day_tab_changed(self.grid.day_tabs.currentIndex())
            return
        for t in self._deckset.decks:
            if self._deck_tab_index(t) == index and not self.deck(t).folded:
                self.set_active_table(t)
                break

    def _on_day_tab_changed(self, index: int):
        """Focus the first open 📅 day deck on the sub-tab the user switched to."""
        if getattr(self, "restoring", False):
            return
        decks = (self._deckset.day_decks[4:] if index == self.grid.day_group_page(True)
                 else self._deckset.day_decks[:4])
        for t in decks:
            if not self.deck(t).folded:
                self.set_active_table(t)
                break
