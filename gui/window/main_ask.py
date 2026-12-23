"""✨ Ask AI: the window's side of the dialog — which library it reads, how it
finds a playlist line's track, and which model it asks.

A MainWindow mixin. The dialog is a child of the window and found again with
findChild, so the window keeps no attribute for it.
"""
import logging
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

import planner.config
from gui.dialogs.ask_ai_dialog import AskAiDialog
from planner import i18n
from planner.generate import ask_ai, llm_backend, llm_catalog
from planner.generate.ask_plan import AskSources, event_folders
from planner.generate.suggester import PlaylistSuggester
from planner.lyrics.lookup import LyricsLookup
from planner.models import MusicEntry
from planner.music.sound import sound_codes
from planner.playlist.planned import path_key

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.ask_ai")


class AskAiMixin(MainWindowHost):
    """✨ Ask AI: opening the dialog and answering what it asks of the window."""

    def _open_ask_ai(self):
        dlg = self.findChild(AskAiDialog)
        if dlg is None:
            log.info("✨ Ask AI opened")
            dlg = AskAiDialog(lambda: self._settings, self, self, play_cb=self.prehear)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def ask_sources(self) -> AskSources:
        """The library as the plan reads it, taken fresh for every run: the
        decks and the repository change while the dialog is open."""
        favorites = self.library.lib.entries if self.library.lib else []
        whole = self.library.global_lib
        repository = whole.entries if whole is not None else None
        entries = list(favorites) + list(repository or [])
        return AskSources(
            favorites=favorites, repository=repository,
            playlist_dir=planner.config.playlist_dir(),
            resolve=self._ask_resolve,
            record_of=lambda e: dict(self._dup_rec(e), chroma=self._chroma_words(e.path)),
            used_paths=self.deck_dedup_index()[0],
            sound=sound_codes(entries, dance_of=llm_catalog.pool_dance),
            # By the fingerprint already on record: no file is read for it.
            lyrics=(LyricsLookup(self.library.cache.recorded_fingerprint)
                    if self.library.cache else None))

    def _ask_resolve(self, path: Path) -> MusicEntry | None:
        """A saved playlist's line as a library track: favorites first, then
        the repository, then the file moved to another drive or folder."""
        libs = [lib for lib in (self.library.lib, self.library.global_lib) if lib is not None]

        def known(p) -> MusicEntry | None:
            return next((e for lib in libs if (e := lib.entry_for(p)) is not None), None)

        hit = known(path)
        if hit is not None:
            return hit
        moved = self._file_finder().remap(str(path))
        return known(moved) if moved is not None else None

    def ask_setup(self) -> ask_ai.AskSetup:
        favorites = self.library.lib.entries if self.library.lib else []
        return ask_ai.AskSetup(
            model=self._settings.get("ai_model") or llm_backend.CLAUDE_MODEL,
            config_dir=(self._settings.get("ai_claude_config_dir")
                        or llm_backend.default_claude_config_dir()),
            today=date.today().isoformat(),
            summary=llm_catalog.library_summary(favorites),
            events=tuple(event_folders(planner.config.playlist_dir())))

    def repository_loaded(self) -> bool:
        return self.library.global_lib is not None

    def ensure_repository(self, then: Callable[[], None]) -> None:
        self._ensure_global_lib(then_build=then)

    # ── where the checked titles go ──────────────────────────────────────────
    def ask_add_to_wishlist(self, entries: list[MusicEntry]) -> str:
        """Append to the focused wishlist, or the first one; a title already
        on it is skipped."""
        # `_deckset.table` is the active deck, never a wishlist.
        table = getattr(self, "focused_table", None)
        wl = table if table in self._deckset.wishlists else self._deckset.wishlists[0]
        added = wl.insert_drop_files([e.path for e in entries], wl.rowCount())
        self._update_wish_counts()
        self._show_wishlist(wl)
        return i18n.t("⭐ %d of %d added to the wishlist") % (added, len(entries))

    def ask_add_to_deck(self, entries: list[MusicEntry]) -> str:
        """Append to the active deck: an empty one becomes a flat list, a flat
        list grows at its end. A round/heat grid has no "end" a title could
        go to, so it is refused."""
        table = self._deckset.table
        if self._serialize_playlist_state(table) is None:
            return self._ask_load_flat(table, entries, "✨ Ask AI")
        if table.warmup:
            known = {path_key(e.path) for e in table.row_meta.entries()}
            new = [e for e in entries if path_key(e.path) not in known]
            table.reload_warmup(table.row_meta.entries() + new)
            added = len(new)
        elif table.flat_mode:
            added = table.insert_drop_files([e.path for e in entries], table.rowCount())
        else:
            return ("The active deck is a round/heat draw — pick a flat list, "
                    "a wishlist or a new list.")
        self._reveal_deck(table)
        return i18n.t("📋 %d of %d added to the active deck") % (added, len(entries))

    def ask_add_as_new_list(self, entries: list[MusicEntry], label: str) -> str:
        """Load onto the first empty deck as a flat running order."""
        decks = self._deckset.decks[:self._max_decks()]
        free = [t for t in decks if self._serialize_playlist_state(t) is None]
        if not free:
            return "Every deck already holds a list — clear one first."
        return self._ask_load_flat(free[0], entries, label)

    def _ask_load_flat(self, table, entries: list[MusicEntry], label: str) -> str:
        self._reveal_deck(table)
        if self.suggester is None:
            self.suggester = PlaylistSuggester(self.library.lib)
        self._load_flat_list(list(entries), label)
        self.cfg.save_btn.setEnabled(True)
        return i18n.t("📋 %d titles loaded as a new list") % len(entries)
