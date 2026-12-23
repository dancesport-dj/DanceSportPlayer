"""Playlist import plus duplicate / music checks and path fixing.

Extracted from dancesport_gui.py (controller split) as a MainWindow mixin.
"""
import logging
from pathlib import Path

from PySide6.QtCore import QEventLoop, Qt
from PySide6.QtWidgets import (
    QApplication,
    QMessageBox,
)

from gui.common import (
    BusyDialog,
)
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from gui.table.table_load import HeatGrid
from gui.window.main_dupes import DuplicateCheckMixin
from gui.window.main_music import MusicCheckMixin
from gui.window.main_paths import PathFixMixin
from gui.window.main_print import PrintMixin
from planner import i18n
from planner.config import OUTPUT_DIR
from planner.generate.suggester import PlaylistSuggester, generate_hints
from planner.music.parsing import detect_playlist_meta
from planner.playlist.m3u_import import import_playlist_m3u
from shared import ask
from shared.stores import save_settings  # auto-resolved
from shared.widgets import (
    show_toast,
)

log = logging.getLogger("dancesport.gui.import")


def build_import_remap_report(res: dict, name: str) -> dict | None:
    """What 📂 Import has to say about paths it could not take at face value.

    A playlist written on another machine names the library at ITS drive, so the
    import re-roots those lines under the search folders (Settings). That changes
    what the deck points at — never silently: `text` is the summary the dialog
    shows, `details` the full old → new list behind it. None when every path
    resolved as written, which is the normal case on the PC that wrote it."""
    moved = list(res.get("remapped") or [])
    missing = int(res.get("missing") or 0)
    if not moved and not missing:
        return None
    lines = []
    if moved:
        lines.append(
            i18n.t("🧭  1 track in %s named a folder this machine does not have. "
                   "It was found under the search folders and the deck "
                   "points at that file now.") % name
            if len(moved) == 1 else
            i18n.t("🧭  %d tracks in %s named a folder this machine does not have. "
                   "They were found under the search folders and the deck "
                   "points at those files now.") % (len(moved), name))
    if missing:
        lines.append(
            i18n.t("⚠  1 track could not be found at all — that slot stays in the "
                   "deck but has no file.\nAdd the folder your music is in under "
                   "Settings → search folders, then import again.")
            if missing == 1 else
            i18n.t("⚠  %d tracks could not be found at all — those slots stay in "
                   "the deck but have no file.\nAdd the folder your music is in under "
                   "Settings → search folders, then import again.") % missing)
    return {"text": "\n\n".join(lines),
            "details": "\n".join(f"{old}\n   →  {new}" for old, new in moved),
            "moved": len(moved), "missing": missing}


class ImportMixin(DuplicateCheckMixin, MusicCheckMixin, PathFixMixin, PrintMixin):
    """Reading a playlist back in — a dropped .m3u, or one picked from disk.

    The checks that go with it are their own modules now: ♊ duplicates
    (gui.window.main_dupes), 🎵 the music check (gui.window.main_music), 🔗 broken paths
    (gui.window.main_paths) and 🖨 printing (gui.window.main_print). MainWindow keeps
    importing this one name.
    """

    # ── where the pickers open ───────────────────────────────────────────────
    def _remember_open_dir(self, folder: str) -> None:
        """Keep the folder an open/add picker last took a file from, so the next
        one starts there (shared.audio.audio_files.remember_browse_dir hands it over)."""
        self._settings["open_dir"] = folder
        save_settings(self._settings)

    def _remember_import_dir(self, path) -> None:
        """Same for 📂 Import M3U, which lives in the playlist folders rather
        than in the music tree — its own memory, not the music one."""
        folder = str(Path(path).parent)
        if folder == self._settings.get("import_dir"):
            return
        self._settings["import_dir"] = folder
        save_settings(self._settings)

    def _import_dropped_playlist(self, table: PlaylistTable, path):
        """A .m3u dropped onto a deck → focus that deck, then import the file into it
        (same detection as the 📂 Import M3U button, which targets the focused deck)."""
        if self._library_still_loading():
            return
        if not self.library.lib:
            ask.inform(self, "Import M3U",
                                   "Load the music library first.")
            return
        self.set_active_table(table)        # make the dropped-on deck the import target
        self._import_playlist_path(str(path))

    def _load_tournament_m3u(self, m3u_path: str, table=None):
        """🏆 double-click in the tournament tree: load that playlist onto the
        focused deck, exactly as dropping the file on it would — the deck asks
        first when it already holds tracks, because an import REPLACES it.

        `table` names the deck instead (the tree's "Load into…")."""
        bring_forward = table is None
        if table is None:
            table = getattr(self, "focused_table", None) or self._deckset.table
            if table in self._deckset.wishlists or getattr(table, "warmup", False):
                table = self._deckset.table   # a playlist file belongs on a deck
        if not table.confirm_m3u_replaces(Path(m3u_path)):
            return
        if table.plays_flat():
            self._load_player_list_from_m3u(table, m3u_path)
        else:
            self._import_dropped_playlist(table, m3u_path)
        if bring_forward and table.row_meta.song_rows():
            # A party list alone on screen, or the "No playlist" view, would
            # otherwise swallow the load: it looks like the double-click did nothing.
            self._reveal_deck(table)
            table.setFocus(Qt.FocusReason.ShortcutFocusReason)
            self._on_table_focused(table)

    def _load_tournament_m3u_into(self, m3u_path: str, kind: str, n: int):
        """🏆 "Load into…" in the tournament tree: the playlist goes to the list
        that was named — Playlist `n` ("deck"), Wishlist `n` ("wish") or the
        Party panel ("party") — and that list comes on screen, or the load would
        look like nothing happened. Same questions as a drop on that list."""
        if self._library_still_loading():
            return
        if not self.library.lib:
            ask.inform(self, "Import M3U",
                       "Load the music library first.")
            return
        log.info("🏆 Load into…\n"
                 "file: %s\n"
                 "target: %s %s", Path(m3u_path).name, kind, n)
        if kind == "deck":
            if n > self._max_decks():
                return
            table = self._deckset.decks[n - 1]
            self._reveal_deck(table)
            self._load_tournament_m3u(m3u_path, table)
        elif kind == "wish":
            wl = self._deckset.wishlists[n - 1]
            self._show_wishlist(wl)
            self._on_table_focused(wl)   # Save, Space and the panel follow it
            added = wl.insert_drop_files([Path(m3u_path)], wl.rowCount())
            self._update_wish_counts()
            show_toast(self, i18n.t("📂  Added %d track(s) from %d file(s)") % (added, 1)
                       if added else
                       "📂  Nothing new — all tracks already in the wishlist")
        else:
            table = self._deckset.warmup_table
            if table.confirm_m3u_replaces(Path(m3u_path)):
                self._load_warmup_from_m3u(table, m3u_path)

    def _import_playlist(self):
        """📂 Import M3U button: load an .m3u into the focused table — a deck gets
        the full rounds/heats detection, a focused wishlist appends the tracks flat."""
        table = getattr(self, "focused_table", None) or self._deckset.table
        self._import_m3u_into(table)

    def _import_m3u_into(self, table: PlaylistTable):
        """Pick an .m3u and import it into `table` (context menu + 📂 button).

        Decks: round / dance / heat structure is detected by the planner (markers
        when the file came from this app, otherwise heuristically); a final round
        with extra backup variants rides along as stacked backups.
        Wishlists: every track is appended flat (duplicates skipped)."""
        if not self.library.lib:
            ask.inform(self, "Import M3U",
                       "Load the music library first.")
            return
        start = self._settings.get("import_dir") or str(
            OUTPUT_DIR if OUTPUT_DIR.exists() else Path.home())
        paths = ask.open_files(
            self, "Import M3U", start, "Playlists (*.m3u *.m3u8);;All files (*.*)")
        if not paths:
            return
        self._remember_import_dir(paths[0])

        # Several files picked in a deck: the playlists after it take the others,
        # once the user says so; No imports the first file alone, as below.
        if len(paths) > 1 and table in self._deckset.decks[:self._max_decks()]:
            ans = self._ask_import_alongside(table, paths)
            if ans is None:
                return
            if ans:
                self._import_m3u_alongside(table, paths)
                return
            paths = paths[:1]

        # A deck of a player-only install takes the file as its flat running
        # order — there is no draw in it to reconstruct.
        # Every import below REPLACES the list: ask first when it holds tracks,
        # as a dropped file does.
        if table.plays_flat():
            if not table.confirm_m3u_replaces(Path(paths[0])):
                return
            self._load_player_list_from_m3u(table, paths[0])
            return

        # The Eintanzen panel takes a single .m3u as a flat warm-up list (not a
        # round/heat import, and never into a deck).
        if getattr(table, "warmup", False):
            if not table.confirm_m3u_replaces(Path(paths[0])):
                return
            self._load_warmup_from_m3u(table, paths[0])
            return

        # Multiple files → fan them out into the FREE (empty) playlist slots, one each.
        if len(paths) > 1 and table not in self._deckset.wishlists:
            self._import_m3u_multi(paths)
            return

        path = paths[0]
        if table in self._deckset.wishlists:
            # A focused wishlist appends every picked file flat (duplicates skipped).
            added = table.insert_drop_files([Path(p) for p in paths], table.rowCount())
            self._update_wish_counts()
            if added:
                show_toast(self, i18n.t("📂  Added %d track(s) from %d file(s)")
                            % (added, len(paths)))
            else:
                show_toast(self, "📂  Nothing new — all tracks already in the wishlist")
            return
        if not table.confirm_m3u_replaces(Path(path)):
            return
        self.set_active_table(table)   # deck import always targets the clicked deck
        self._import_playlist_path(path)

    def _import_m3u_multi(self, paths: list[str]):
        """Import several .m3u files at once, each into its own FREE (empty) playlist
        deck. Warns when no slot is free, and offers a partial import when there are
        fewer free slots than files."""
        # Only decks the view can actually reach — a player build stops at four,
        # and a deck nobody can bring on screen is not a free slot.
        decks = self._deckset.decks[:self._max_decks()]
        free = [t for t in decks if self._serialize_playlist_state(t) is None]
        if not free:
            ask.warn(
                self, "Import M3U",
                i18n.t("All %d playlists already hold tracks — there's no free slot to import "
                       "into.\n\nClear a playlist first, or pick a single file to overwrite the "
                       "focused deck.") % len(decks))
            return

        if len(paths) > len(free):
            ret = ask.confirm(self, "Not enough free playlists",
                i18n.t("You picked %d files but only %d playlist slot(s) are free.\n\n"
                       "Import the first %d into the free slots and skip the rest?")
                % (len(paths), len(free), len(free)), default=False)
            if not ret:
                return
            paths = paths[:len(free)]

        n = self._import_into_decks(list(zip(paths, free, strict=False)))
        if n:
            show_toast(self, i18n.t("📂  Imported %d playlists into %d free slot(s)") % (n, n))

    def _ask_import_alongside(self, table: PlaylistTable, paths: list[str]):
        """Several files picked in `table`'s 📂 Import M3U: Yes puts them into it
        and the playlists after it, No imports the first one alone."""
        here = table.host.deck_name() or i18n.t("this playlist")
        first = Path(paths[0]).name
        return ask.decide(
            self, "Import M3U",
            i18n.t("You picked %d playlist files.\n\n"
                   "Yes: %s goes into %s and the others into the playlists after it, "
                   "one each. A playlist that holds tracks asks before it is replaced; "
                   "kept, it passes its file on to the next one.\n\n"
                   "No: only %s is imported, into %s.")
            % (len(paths), first, here, first, here))

    def _import_m3u_alongside(self, table: PlaylistTable, paths: list[str]):
        """The first file into `table`, the others into the playlists after it,
        one each (Marcel, 2026-11-14). A playlist that holds tracks asks first;
        kept, it passes its file on to the next. Every question comes before
        anything loads; the files no playlist is left for are named."""
        decks = self._deckset.decks[:self._max_decks()]
        slot = decks.index(table)
        left = list(paths)
        plan = []
        while left and slot < len(decks):
            deck = decks[slot]
            slot += 1
            if deck.confirm_m3u_replaces(Path(left[0])):
                plan.append((left.pop(0), deck))
        if left:
            ask.inform(
                self, "Import M3U",
                i18n.t("No playlist left for %d file(s), not imported:\n\n%s")
                % (len(left), "\n".join(Path(p).name for p in left)))
        if not plan:
            return
        n = self._import_into_decks(plan)
        self.set_active_table(table)
        if n:
            show_toast(self, i18n.t("📂  Imported %d playlist file(s)") % n)

    def _import_into_decks(self, plan: list[tuple[str, PlaylistTable]]) -> int:
        """Each (file, deck) of `plan`: the deck is loaded from the file, the deck
        view grows until every one of them is on screen, and one report at the
        end says what had to be re-rooted. Returns how many files were imported:
        one that fails has said so itself."""
        highest = max(self._deckset.decks.index(deck) for _path, deck in plan)
        want = 8 if highest >= 4 else 4 if highest >= 2 else 2 if highest >= 1 else 1
        want = min(want, self._max_decks())
        if want > self._deckset.deck_count:
            self._deckset.deck_count = want
            self._apply_deck_view()

        self.pending_import_reports = []
        n = 0
        try:
            for path, deck in plan:
                if deck.plays_flat():
                    # A player-only install's deck: the file is its running order.
                    n += bool(self._load_player_list_from_m3u(deck, path))
                    continue
                self.set_active_table(deck)
                n += bool(self._import_playlist_path(path, report=False))
        finally:
            # One file that raises still leaves the decks before it filled:
            # they are saved and their report shown before the error goes on.
            self._autosave_playlist()
            self._show_import_remap_report(self.pending_import_reports)
            self.pending_import_reports = []
        return n

    def _show_import_remap_report(self, reports: list):
        """🧭 The one dialog for what an import had to re-root, or could not find.

        A list of reports because 📂 Import M3U can fill several decks at once —
        one dialog at the end, not one per file."""
        if not reports:
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Information)
        box.setWindowTitle("📂  Import — track paths")
        box.setText("\n\n".join(r["text"] for r in reports))
        details = "\n\n".join(r["details"] for r in reports if r["details"])
        if details:
            box.setDetailedText(details)
        box.exec()

    def _report_import(self, res, rounds, dances, import_backups):
        """📂 What the import did: the status line and a toast with its notes."""
        notes = []
        n_backups = sum(len(v) for v in import_backups.values())
        if n_backups:
            notes.append(i18n.t("%d extra final-round track(s) kept as backups "
                                "(stacked under their dance)") % n_backups)
        if res.get("dupes"):
            notes.append(i18n.t("%s line(s) name a file the list already "
                                "had (imported again, not skipped)") % res["dupes"])
        if res["missing"]:
            notes.append(i18n.t("%s file(s) not found on disk") % res["missing"])
        if res["unknown"]:
            notes.append(i18n.t("%s track(s) with no recognizable dance (skipped)")
                         % res["unknown"])
        if res.get("dropped"):
            notes.append(i18n.t("%s track(s) left out — no round/dance "
                                "column to put them in") % res["dropped"])
        note_s = ("  —  " + "; ".join(notes)) if notes else ""
        # The progress bar counted every track the FILE lists; say so whenever the
        # grid holds fewer, so the number that ran up is not left unexplained.
        raw = res.get("raw") or res["total"]
        count_s = (i18n.t("%s of %s songs") % (res["total"], raw) if raw != res["total"]
                   else i18n.t("%s songs") % res["total"])
        self.statusBar().showMessage(
            (i18n.t("📂 Imported %s · %d round(s) · %d dance(s) (markers)")
             if res["structured"] else
             i18n.t("📂 Imported %s · %d round(s) · %d dance(s) (auto-detected)"))
            % (count_s, len(rounds), len(dances)) + note_s
        )
        # Brief toast instead of a blocking dialog; details (backups / missing / skipped)
        # stay in the status bar. Show the toast longer when there are notes to read.
        toast = i18n.t("📂 Imported %s · %d round(s)") % (count_s, len(rounds))
        if notes:
            toast += "\n" + "\n".join("• " + n for n in notes)
        # The load() above already ran the live Check-Music marks (via
        # notify_changed) — tell the user how many rows came up red.
        n_issues = len(self._deckset.table.issue_paths)
        if n_issues:
            toast += "\n" + i18n.t("⚠ %d row(s) marked red — play-length / takt "
                                   "issues (hover a red title for details)") % n_issues
        show_toast(self._deckset.table, toast, msec=4000 if (notes or n_issues) else 1800)

    def _adopt_import(self, style, age, cls, dances, playlist, heat_str):
        """Make the imported list the window's playlist and show it in the combos."""
        self.replay_label = None
        self.replay_active = False
        self._clear_replay_sources()
        self.mode = "Favorites"
        self.ui_mode = "Favorites"
        self.theme_entries = []
        self._style = style
        self.age = age
        self.dance_class = cls
        self.dances = dances
        self.playlist = playlist
        self.suggester = PlaylistSuggester(self.library.lib)

        # Push the recovered settings into the visible combos + heat-count field so the
        # controls reflect what was imported (mode back to Favorites for editing).
        self.cfg.apply_config(mode="Favorites", style=style, age=age, cls=cls,
                               dances=dances)
        if heat_str:
            self.cfg.rounds_edit.setText(heat_str)
            self.cfg.parse_rounds()

    def _recover_import_meta(self, path, cls, style):
        """Age, class and style for an imported list, from its file name."""
        # Recover age / start class / style from the file name where possible, so the
        # combos match the imported playlist. Filename wins for age + class (not in the
        # tracks); for style the dance-derived value wins, name only fills a blank.
        meta = detect_playlist_meta(Path(path).stem)
        age = meta.get("age") or self.age or "Hauptgruppe"
        cls = meta.get("cls") or cls
        style = style or meta.get("style") or "Standard"
        return age, cls, style

    def _import_playlist_path(self, path: str, report: bool = True) -> bool:
        """Import the .m3u at `path` into the currently focused deck (self._table).
        Returns whether it was imported; a failure is reported here.

        `report=False` holds the 🧭 path report back for the caller to show once
        (see `_import_m3u_multi`), instead of a dialog per file."""
        if self._library_still_loading():
            return False
        if not self.library.lib:
            return False
        self._stash_active_replay()   # preserve any worked competition grid first
        self.statusBar().showMessage(i18n.t("Importing %s …") % Path(path).name)
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)

        # Progress dialog (appears only if the import takes longer than a moment, so quick
        # lists don't flash a dialog). The import runs on the main thread, so tick → repaint.
        dlg = BusyDialog(self, message=i18n.t("📂 Importing %s…") % Path(path).name)
        dlg.show_after(250)

        def _prog(done: int, total: int, name: str = ""):
            dlg.set_progress(done, total, name)
            QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)

        # A list carried over from another machine names the library at ITS drive
        # (and on a Mac `F:\…` cannot exist at all) — the same look playback takes
        # resolves those lines, and the report below says what moved.
        try:
            res = import_playlist_m3u(path, self.library.lib, self.library.cache,
                                      progress_cb=_prog,
                                      remapper=self._file_finder())
        except Exception as exc:
            dlg.finish()
            self.statusBar().showMessage(i18n.t("Import failed: %s") % exc)
            ask.error(self, "Import Error", str(exc))
            return False
        dlg.finish()

        dances = res["dances"]
        playlist = res["playlist"]
        rounds = res["rounds"]
        if not dances or not playlist:
            ask.warn(
                self, "Nothing imported",
                "Couldn't detect any danceable tracks in that playlist.")
            self.statusBar().showMessage("Import: no tracks detected")
            return False

        cls = res["dance_class"]
        latin = {'CC', 'SA', 'RB', 'PD', 'JI'}
        ballroom = latin | {'LW', 'TG', 'WW', 'SF', 'QS'}
        # No ballroom dance among the tracks (a social-dance list): no style of their own.
        style = None if not ballroom & set(dances) else (
            "Latin" if sum(d in latin for d in dances) >= len(dances) / 2 else "Standard")
        use_timbre = self.cfg.timbre_check.isChecked()

        age, cls, style = self._recover_import_meta(path, cls, style)
        # Heat counts (e.g. "6-3-2-1") taken straight from the imported round structure.
        heat_str = "-".join(str(getattr(r, "heats", 0) or 0) for r in rounds)

        self._adopt_import(style, age, cls, dances, playlist, heat_str)

        # Import into a DYNAMIC deck: the round heat-counts become the capacity pattern,
        # and the final round's extra same-dance variants (e.g. trailing Jives) ride along
        # as stacked backups instead of widening every dance with empty cells. Dynamic also
        # lets the user keep dragging songs in to extend the imported rounds (🔒 to revert).
        import_backups = res.get("backups") or {}
        capacity = [int(getattr(r, "heats", 0) or 0) for r in rounds]
        self._deckset.table.load(
            playlist, dances, rounds, cls,
            play_cb=self._play_on_desk,
            suggester=self.suggester,
            use_timbre=use_timbre,
            style=style,
            grid=HeatGrid(True, capacity, import_backups),
        )
        self._refresh_mode_btn(self._deckset.table)                 # sync the 🔒/🔓 glyph to dynamic
        # Remember the file: a playlist with its own picture beside it shows
        # that on the player card instead of the tracks' own covers. Before the
        # name: naming autosaves, and that ↶ step must carry the file too.
        self._deckset.table.m3u_path = Path(path)
        self.set_deck_name(self._deckset.table, Path(path).stem)   # name the deck after the file
        self.cfg.save_btn.setEnabled(True)

        try:
            self._show_hints(generate_hints(self.library.lib, playlist, dances, cls, rounds))
        except Exception as exc:
            log.warning("💡 No hints for the imported playlist\n"
                        "path: %s\n"
                        "error: %s", path, exc)
            self._show_hints([])

        self._report_import(res, rounds, dances, import_backups)
        self._deckset.table.remove_duplicate_titles(on_load=True)

        # Last, with the deck already on screen behind it: what the paths did.
        self._queue_remap_report(res, path, report)
        return True

    def _queue_remap_report(self, res, path, report):
        """🧭 The import's path report: shown now, or held for the caller."""
        rep = build_import_remap_report(res, Path(path).name)
        if rep is not None:
            if report:
                self._show_import_remap_report([rep])
            else:
                self.pending_import_reports.append(rep)
