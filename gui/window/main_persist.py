"""Serialize / restore playlist state, autosave, undo-redo, layout.

Extracted from dancesport_gui.py (controller split) as a MainWindow mixin.
"""
import contextlib
import json
import logging
import os
from time import monotonic

from PySide6.QtCore import (
    QByteArray,
    QDataStream,
    QIODevice,
    QObject,
    QRect,
    QSettings,
    Qt,
    QTimer,
)

from gui.common import (
    CART_DOCK_SHARE,
)
from gui.decks.deck_snapshot import playlist_from_grid, serialize_deck
from gui.dialogs import (  # auto-resolved
    AUTOSAVE_VERSION,
    save_autosave,
)
from gui.dialogs.clear_dialog import ask_clear
from gui.table.playlist_table import (  # auto-resolved
    PlaylistTable,
)
from gui.table.table_load import DeckCarry
from gui.window.main_export import ExportMixin
from gui.window.main_restore import RestoreMixin
from gui.window.main_undo import UndoMixin
from gui.window.session_env import (
    ALL_DECK_KEYS,
    WISH_KEYS,
    SessionEnv,
)
from planner import i18n
from planner.generate.suggester import PlaylistSuggester
from planner.store import state_dir
from shared.widgets import (
    show_toast,
)

log = logging.getLogger("dancesport.gui.persist")

# A grid edit's write waits this long for the next edit before it goes.
AUTOSAVE_SETTLE_MS = 800
# Edits that keep coming under the debounce still reach the disk this long
# after the first one that waits: a crash loses at most these seconds.
AUTOSAVE_MAX_WAIT_S = 5.0


class PendingAutosave:
    """A grid edit's session snapshot waiting for its disk write (review P1,
    W2): written once the edits settle, or when it is overdue."""

    def __init__(self, parent: QObject | None, flush):
        self.env: dict | None = None
        self.since = 0.0   # monotonic() of the first edit that waits
        self.suspended = False   # MainWindow._autosave_held
        self.timer = QTimer(parent)
        self.timer.setSingleShot(True)
        self.timer.setInterval(AUTOSAVE_SETTLE_MS)
        self.timer.timeout.connect(flush)

    def hold(self, env: dict) -> None:
        """Keep `env` as the one to write, and wait for the edits to settle."""
        if self.env is None:
            self.since = monotonic()
        self.env = env
        self.timer.start()

    def overdue(self) -> bool:
        """A snapshot has waited AUTOSAVE_MAX_WAIT_S since the first edit."""
        return self.env is not None and monotonic() - self.since >= AUTOSAVE_MAX_WAIT_S

    def drop(self) -> None:
        self.timer.stop()
        self.env = None


def layout_settings() -> QSettings:
    """The store for the window size, every divider and the 🎛 dock.

    The registry, unless DANCEPLAYLIST_STATE_DIR redirects the app's state:
    then an INI file beside the rest of it. Without that, every test window
    that closed wrote its offscreen layout over the operator's real one."""
    if os.environ.get("DANCEPLAYLIST_STATE_DIR"):
        return QSettings(str(state_dir() / "layout.ini"),
                         QSettings.Format.IniFormat)
    return QSettings("danceplaylist_ai", "planner")


def saved_splitter_sizes(state) -> list[int]:
    """The pane sizes in a QSplitter.saveState(), or [] when it isn't one.
    Its layout: int32 magic 0xff, int32 version, then the sizes as a list."""
    stream = QDataStream(QByteArray(state), QIODevice.OpenModeFlag.ReadOnly)
    if stream.readInt32() != 0xff:
        return []
    stream.readInt32()
    return [stream.readInt32() for _ in range(max(0, stream.readInt32()))]


def shuts_a_fixed_pane(split, state) -> bool:
    """Whether `state` would put a pane `split` keeps open at width 0: restored,
    Qt widens it only to its minimum and hands the rest to its neighbour."""
    return any(size == 0 and not split.isCollapsible(i)
               for i, size in enumerate(saved_splitter_sizes(state)[:split.count()]))


FIRST_WINDOW = (1500, 900)


def first_window_rect(free: QRect) -> QRect:
    """Where the window opens before any size was saved: 1500 × 900, but never
    larger than the screen's free area, and centred in it. A 13″ laptop has
    1366 × 768 or less, and a window past its taskbar hides the status bar."""
    w = min(FIRST_WINDOW[0], free.width())
    h = min(FIRST_WINDOW[1], free.height())
    return QRect(free.x() + (free.width() - w) // 2,
                 free.y() + (free.height() - h) // 2, w, h)


class PersistenceMixin(ExportMixin, UndoMixin, RestoreMixin):
    """Serializing the desk: what a deck IS, as a dict, the autosave of it, and
    🪟 the window geometry QSettings remembers alongside.

    The rest went next door: 💾 export (gui.window.main_export), ↶ undo
    (gui.window.main_undo) and 📥 restore (gui.window.main_restore). MainWindow keeps
    importing this one name.
    """

    @contextlib.contextmanager
    def _autosave_held(self):
        """Hold every autosave inside the block. For a change that spans several
        decks: each emptied, filled or renamed deck saves on its own otherwise,
        so one Ctrl+Z brought back only the last deck. The caller saves once
        after the block: one ↶ Undo step, one disk write."""
        held = self.autosave.suspended
        self.autosave.suspended = True
        try:
            yield
        finally:
            self.autosave.suspended = held

    def _clear_all_playlists(self):
        """🧹 Clear: list every list with titles, all ticked, and empty the ticked ones."""
        lists = {"decks": [t for t in self._deckset.decks if t.rowCount() > 0],
                 "day": [t for t in self._deckset.day_decks if t.rowCount() > 0],
                 "wishes": [t for t in self._deckset.wishlists if t.rowCount() > 0]}
        party = self._deckset.warmup_table
        party_titles = len(party.row_meta.entries()) if self._warmup_has_content() else 0
        if not (any(lists.values()) or party_titles):
            self.statusBar().showMessage("Nothing to clear — all lists are empty.")
            return
        names = {kind: [self.deck(t).name or fallback for t in lists[kind]]
                 for kind, fallback in (("decks", "Playlist"), ("day", "Playlist"),
                                        ("wishes", "Wishlist"))}
        names["party"] = ["party"] if party_titles else []
        picks = ask_clear(self, names, party_titles)
        if picks is None:
            return
        chosen = {kind: [lists[kind][i] for i in picks.get(kind, [])] for kind in lists}
        with self._autosave_held():
            self._clear_chosen(chosen, bool(picks.get("party")))
        self._autosave_playlist()
        self.statusBar().showMessage("🧹 Cleared the chosen lists.")

    def _clear_chosen(self, chosen: dict, party: bool):
        """Empty the decks, day decks and wishlists 🧹 Clear ticked, and the
        party list, and shrink each view to the lists still holding titles."""
        if chosen["decks"] or chosen["day"]:
            for t in chosen["decks"] + chosen["day"]:
                self._blank_deck(t)
            self._deckset.deck_count = self._used_view(self._deckset.decks, (1, 2, 4, 8))
            self._apply_deck_view()   # clearing the day plan also retires the 📅 tab
        if chosen["wishes"]:
            for t in chosen["wishes"]:
                if t.current_play_row >= 0:
                    self._play_on_desk(None)
                t.render_flat_entries([])
                t.host.reset_wishlist_name()
            if self.wish_state:   # a hidden ⭐ area stays hidden
                shown = self._used_view(self._deckset.wishlists, (1, 2, 3, 4))
                self._set_wish_state(shown, self.wish_grid)
        if party:
            self._clear_party_list()

    @staticmethod
    def _used_view(tables, sizes):
        """Smallest view in `sizes` that still shows every non-empty list of `tables`;
        the first size (one list) stays open even when everything is empty."""
        last = max((i + 1 for i, t in enumerate(tables) if t.rowCount() > 0), default=1)
        return next((n for n in sizes if n >= last), sizes[-1])

    def _clear_party_list(self):
        """Empty the 🤸 party / competition list and hide its panel."""
        t = self._deckset.warmup_table
        if t.current_play_row >= 0:
            self._play_on_desk(None)
        t.warmup = False
        t.clear_rows()
        self.warmup_folded = False
        self.warmup_closed = False
        self.grid.warmup_box.setVisible(False)
        self._sync_warmup_toggle()

    def _stash_active_replay(self):
        """Stash the currently shown replay grid (if any) before another mode's
        generation replaces it, then forget which competition was active."""
        if self.active_replay_idx is not None:
            self._stash_replay_work(self.active_replay_idx)
        self.active_replay_idx = None

    def _stash_replay_work(self, idx: int):
        """Snapshot the working grid for competition `idx` so it can be restored."""
        grid = self._serialize_playlist_state()
        if not grid or grid.get("mode") != "Favorites":
            return   # nothing worth keeping (empty grid / theme)
        self.replay_work[idx] = {
            "grid": grid,
            "rounds": self.replay_rounds,
            "pools": self.replay_pools,
            "use_timbre": self.replay_use_timbre,
            "label": self.replay_label,
            "dances": self.dances,
            "dance_class": self.dance_class,
            "style": self._style,
            "age": self.age,
        }

    def _restore_replay_work(self, idx: int):
        """Re-show the previously worked grid for competition `idx`."""
        work = self.replay_work.get(idx)
        if not work:
            return
        dances = work["dances"]
        rounds = work["rounds"]
        grid = work["grid"]
        playlist = self._playlist_from_grid(grid.get("rounds") or [], len(dances))
        # The marks, pins and hidden dances live in the snapshot, not in the
        # rebuilt playlist - hand them back as a restore from disk does.
        round_skip_dances = {r["name"]: set(r["skip_dances"])
                             for r in grid.get("rounds") or []
                             if r.get("skip_dances")}

        self.suggester = PlaylistSuggester(self.library.lib)
        self.playlist = playlist
        self.mode = "Favorites"
        self.ui_mode = "Past Competitions"
        self.theme_entries = []
        self.replay_active = True
        self.replay_rounds = rounds
        self.replay_pools = work["pools"]
        self.replay_use_timbre = work["use_timbre"]
        self.replay_label = work["label"]
        self.dances = dances
        self.dance_class = work["dance_class"]
        self._style = work["style"]
        self.age = work["age"]

        self._deckset.table.load(
            playlist, dances, rounds, self.dance_class,
            play_cb=self._play_on_desk, suggester=self.suggester,
            use_timbre=self.replay_use_timbre, style=self._style,
            carry=DeckCarry(
                round_pools=self._effective_replay_pools(),
                round_skip_dances=round_skip_dances,
                marked={str(p) for p in (grid.get("marked") or [])},
                pinned={str(p) for p in (grid.get("pinned") or [])},
            ),
        )
        self.cfg.save_btn.setEnabled(True)
        total = sum(1 for hl in playlist.values()
                    for h in hl for e in h if e is not None)
        self.statusBar().showMessage(
            i18n.t("↩  Restored your worked playlist for “%s” — %d songs")
            % (work.get('age') or i18n.t("this competition"), total)
        )

    def _playlist_from_grid(self, rounds_data: list, n_dances: int,
                            progress_cb=None) -> dict:
        """The saved grid rebuilt against this window's library (see
        deck_snapshot.playlist_from_grid)."""
        return playlist_from_grid(rounds_data, n_dances, self._resolve_entry,
                                  progress_cb)

    def _deck_meta(self, table: PlaylistTable) -> dict:
        """Generation context (mode/style/class/age/theme) for a deck."""
        ctx = self.focused_ctx() if table is self._deckset.table else self.deck(table).ctx
        if ctx is None:   # never generated, never focused
            return {"mode": "Favorites", "ui_mode": "Favorites", "style": "Latin",
                    "dance_class": "S", "age": "", "theme_label": ""}
        return {"mode": ctx.mode, "ui_mode": ctx.ui_mode, "style": ctx.style,
                "dance_class": ctx.dance_class, "age": ctx.age,
                "theme_label": ctx.theme_label}

    def _serialize_playlist_state(self, table: PlaylistTable | None = None) -> dict | None:
        """A deck's snapshot with its generation context (see
        deck_snapshot.serialize_deck); the focused deck by default."""
        table = table or self._deckset.table
        return serialize_deck(table, self._deck_meta(table))

    def _warmup_state(self) -> dict:
        """Serialize the dedicated Eintanzen panel: its track paths + the warm-up
        params needed to re-roll. Empty dict when no warm-up list is loaded.

        A running order dropped onto the panel keeps its rounds here too, or the
        next start would cut the strips as a warm-up list again."""
        t = self._deckset.warmup_table
        if not getattr(t, "warmup", False) or not t.row_meta:
            return {}
        return {
            "paths": [str(e.path) for e in t.wishlist_entries()],
            "player_list": bool(getattr(t, "player_list", False)),
            "player_sections": dict(getattr(t, "player_sections", {}) or {}),
            "style": getattr(t, "warmup_style", "") or "",
            "dance_class": getattr(t, "warmup_class", "") or "S",
            "relax": bool(getattr(t, "warmup_relax", True)),
            "heat_plan": [list(r) for r in getattr(t, "heat_plan", None) or []],
            "label": getattr(t, "warmup_label", "") or self._warmup_default_name(),
            "m3u_path": str(t.m3u_path) if t.m3u_path else "",
            "folded": bool(getattr(self, "warmup_folded", False)),
            "closed": bool(getattr(self, "warmup_closed", False)),
        }

    def _build_env(self) -> dict | None:
        """Snapshot the entire UI state (all decks + wishlists + names + view).

        Returns the serializable env dict, or None if nothing could be built.
        """
        try:
            env = {
                "version": AUTOSAVE_VERSION,
                "deck_count": self._deckset.deck_count,
                "dual": self._deckset.deck_count > 1,   # legacy flag (back-compat)
                "dual_wish": self.wish_state == 2,   # legacy flag (back-compat)
                "wish_state": self.wish_state,
                "wish_grid": bool(getattr(self, "wish_grid", False)),
                "names": {},
                # Dedicated Eintanzen panel (paths + re-roll params), separate from
                # the decks and the wishlists.
                "warmup": self._warmup_state(),
                # Custom 📅 tab label (competition name), "" = default.
                "day_tab": getattr(self, "day_tab_title", ""),
                # Custom Group A–D / E–H tab labels, "" = default.
                "group_tabs": list(self.grid.group_titles),
                # The 📅 tab stays open with no tracks in it (opened by hand
                # under a competition name, or 🧹 cleared) until ✕ closes it.
                "day_tab_keep": bool(getattr(self, "day_tab_keep", False)),
            }
            # The eight decks (deck_a … deck_h) and the eight 📅 day decks
            # (day_a … day_h, v4 additions), then the wishlists as plain paths.
            for key, t in zip(ALL_DECK_KEYS,
                              self._deckset.decks + self._deckset.day_decks, strict=True):
                env[key] = self._serialize_playlist_state(t)
                env["names"][key] = self.deck(t).name
            for key, t in zip(WISH_KEYS, self._deckset.wishlists, strict=True):
                env[key] = [str(e.path) for e in t.wishlist_entries()]
                env["names"][key] = self.deck(t).name
            # The 🔒/🔓/✋ toggle of every deck. A deck WITH tracks carries its
            # mode inside its own state above; an empty one has no state at all
            # to carry it, so the mode it was left in would be back to 🔒 static
            # at the next start.
            env["deck_modes"] = {
                key: self._deck_own_mode(t)
                for key, t in zip(ALL_DECK_KEYS,
                                  self._deckset.decks + self._deckset.day_decks, strict=True)}
            # The play values of every list that has been given some (see
            # `_list_vals`) — the 🤸 panel too, under its own key. A list not
            # listed is seeded afresh on its first use after the restart.
            desk = self._acting_desk()
            env["list_play"] = {
                key: desk._list_vals(t).as_dict()
                for key, t in zip(ALL_DECK_KEYS + WISH_KEYS + ("warmup",),
                                  self._deckset.decks + self._deckset.day_decks
                                  + self._deckset.wishlists + [self._deckset.warmup_table], strict=True)
                if t.play_vals is not None}
            # The .m3u each deck / wishlist was loaded from or last saved to (📂 on
            # its header).
            env["m3u_paths"] = {
                key: str(t.m3u_path)
                for key, t in zip(ALL_DECK_KEYS + WISH_KEYS,
                                  self._deckset.decks + self._deckset.day_decks + self._deckset.wishlists, strict=True)
                if t.m3u_path is not None}
            return env
        except Exception as exc:
            # Loud: every edit autosaves through here, so a silent None stopped
            # the autosave for the rest of the evening without a word.
            log.exception("⚠️ Session snapshot failed — the session is not saved")
            self.statusBar().showMessage(
                i18n.t("⚠  Session not saved — the snapshot failed: %r") % (exc,))
            return None

    def _autosave_playlist(self) -> bool:
        """Persist every deck + wishlist now, and make it an ↶ Undo step.

        False when the session should have been written and was not (the
        snapshot failed or the file did not land); True otherwise, including
        when there was nothing worth writing."""
        if self.autosave.suspended:
            return True   # the caller of _autosave_held saves once after it
        env, worth_writing = self._snapshot_session()
        if env is None:
            # Restoring: _apply_env saves the authoritative snapshot itself.
            return bool(getattr(self, "restoring", False))
        self.autosave.drop()   # this snapshot is newer
        if not worth_writing:
            return True
        return save_autosave(env)

    def _autosave_after_edit(self):
        """A grid edit's change report: the same snapshot and ↶ Undo step as
        `_autosave_playlist`, but the disk write waits until the edits settle.
        A 40-track drop or a burst of edits used to write the file (atomic
        write + backup rotation) once per edit (review P1). Edits that never
        settle write at the latest AUTOSAVE_MAX_WAIT_S after the first."""
        if self.autosave.suspended:
            return
        env, worth_writing = self._snapshot_session()
        if env is None:
            return
        if not worth_writing:
            self.autosave.drop()   # this snapshot is newer
            return
        self.autosave.hold(env)
        if self.autosave.overdue():
            self._flush_autosave()

    def _flush_autosave(self) -> bool:
        """Write the snapshot an edit left waiting, if there is one: before a
        quit, a restore or anything that reads the file. False when it did not
        land."""
        env = self.autosave.env
        self.autosave.drop()
        return True if env is None else save_autosave(env)

    def _snapshot_session(self) -> tuple[dict | None, bool]:
        """The derived refreshes an edit needs, the session snapshot and its
        ↶ Undo step. Returns (snapshot, whether it is worth writing); no
        snapshot while a restore is in flight or when it failed."""
        self._update_wish_counts()
        # Keep the library's 🆕 Unplanned filter in sync with deck contents.
        if getattr(self, "lib_browser", None) is not None:
            self.lib_browser.planned_set_changed()
        # While an undo/redo restore is in flight, don't snapshot the half-applied
        # state — _apply_env saves the authoritative snapshot itself.
        if getattr(self, "restoring", False):
            return None, False
        env = self._build_env()
        if env is None:
            return None, False
        modes = env.get("deck_modes") or {}
        before = self.undo_timeline.current
        worth_writing = bool(
            SessionEnv(env).holds_tracks()
            # …or the desk was just emptied (🧹, Del on a header): the last
            # state held tracks, and the restart must not bring them back.
            # An empty start or a failed restore never held any.
            or (before is not None and SessionEnv(before).holds_tracks())
            # …or nothing is loaded yet but a deck has been switched out of
            # 🔒 static: that toggle is the only thing worth saving then.
            or any(m != "static" for m in modes.values())
            # …or an empty 📅 tab under a name typed by hand.
            or env.get("day_tab_keep"))
        self._push_undo(env)
        return env, worth_writing

    def _save_state_now(self):
        """📌 toolbar button: persist the whole working session right now — every
        deck/wishlist plus the window layout — instead of relying on the implicit
        save-on-edit / save-on-close."""
        landed = self._autosave_playlist()
        self._save_layout()
        # The wall writes itself on every edit already; 📌 covers it too so the
        # button means what it says — nothing in the session is left unwritten.
        self._save_cartwall(edit=False)
        if landed is False:
            # The file did not land (disk full, held open by a scanner): the
            # previous autosave is still the one on disk. Say so, don't claim.
            msg = i18n.t("⚠  Session NOT saved — the autosave file could not "
                         "be written. Check the disk and try again.")
            self.statusBar().showMessage(msg)
            show_toast(self, msg)
            return
        msg = "📌 Session saved — decks, wishlists, 🎛 cartwall and layout."
        self.statusBar().showMessage(msg)
        show_toast(self, msg)

    def _save_on_quit(self) -> bool:
        """Persist the working playlist + window layout one last time before quitting.

        Called from MainWindow.closeEvent, NOT named closeEvent itself: QMainWindow
        comes first in MainWindow's bases, so QWidget.closeEvent would shadow a
        mixin one and nothing here would ever run.

        False when the session should have been written and was not: closeEvent
        asks before it throws that away."""
        landed = self._autosave_playlist()
        # An edit's write still waiting (left behind when the quit's own
        # snapshot failed): the timer would never run after the quit.
        landed = self._flush_autosave() and landed
        self._save_layout()
        # A fader moved in the last 600 ms is still waiting on its save, and
        # the quit ends the process before that timer would run.
        if self.vol_save_timer.isActive():
            self.vol_save_timer.stop()
            self._save_master_volume()
        return landed

    # ── Window / splitter layout persistence ────────────────────────────────────
    def _layout_settings(self) -> QSettings:
        return layout_settings()

    def _restore_layout(self):
        """Bring back the window size + every divider position from the last session
        (config-panel width, deck column widths, wishlist height, …)."""
        s = self._layout_settings()
        geo = s.value("win/geometry")
        if geo is not None:
            try:
                self.restoreGeometry(geo)
            except Exception as exc:
                log.debug("📐 Stored window geometry rejected: %s", exc)
            # A session that ended in fullscreen comes back fullscreen, past
            # set_fullscreen: start the clock it would have started.
            if self.windowState() & Qt.WindowState.WindowFullScreen:
                self.set_fullscreen(True)
        # Dock layout — which edge the 🎛 cartwall sits on, how wide it is, and
        # whether it was left floating. It also restores dock VISIBILITY, so the
        # toolbar toggle re-asserts its own setting right after.
        st = s.value("win/state")
        if st is not None:
            try:
                self.restoreState(st)
            except Exception as exc:
                log.debug("📐 Stored dock state rejected: %s", exc)
        else:
            # No saved layout: the wall may be dragged narrow, so Qt would open it
            # at that floor next to a hungry central widget. Hand it a quarter
            # of the window instead.
            self.resizeDocks([self.cart_dock], [round(self.width() * CART_DOCK_SHARE)],
                             Qt.Orientation.Horizontal)
        self.cart_dock.setVisible(self.cartwall_shown)
        self.notepad_dock.setVisible(self.notepad_shown())
        # Deck view + 2nd-wishlist toggle decide which dividers are even visible, so
        # restore them BEFORE the splitter handle positions.
        dc = s.value("layout/deck_count")
        try:
            dc = int(dc)
        except (TypeError, ValueError):
            dc = None
        if dc in (0, 1, 2, 4, 8):
            self._deckset.deck_count = dc
        ws = s.value("layout/wish_state")
        if ws is not None:
            with contextlib.suppress(TypeError, ValueError):
                self.wish_state = (int(ws) if int(ws) in (0, 1, 2, 3, 4)
                                    else self.wish_state)
        else:   # legacy layout key: dual_wish bool → 2 wishlists
            dw = s.value("layout/dual_wish")
            if dw is not None and not isinstance(dw, bool):
                dw = str(dw).lower() in ("1", "true", "yes")
            if dw:
                self.wish_state = 2
        wg = s.value("layout/wish_grid")
        if wg is not None and not isinstance(wg, bool):
            wg = str(wg).lower() in ("1", "true", "yes")
        self.wish_grid = bool(wg) and self.wish_state == 4
        self._rebuild_wish_layout()
        self._set_toolbar_btn_text(self.dual_wish_btn, self._wish_label())
        # Remembered wishlist divider layouts (keyed by visible count) — load BEFORE
        # _apply_deck_view so _update_wish_area replays them instead of the default ratio.
        raw = s.value("layout/wish_sizes")
        if raw:
            try:
                self.wish_sizes = {int(k): [int(x) for x in v]
                                    for k, v in json.loads(raw).items()}
            except Exception as exc:
                log.debug("📐 Stored wishlist divider layout unreadable: %s", exc)
        self._apply_deck_view()
        for name, sp in self.persist_splitters.items():
            st = s.value(f"split/{name}")
            if st is not None and shuts_a_fixed_pane(sp, st):
                log.info("📐 Stored divider layout left out, it shut a pane\n"
                         "splitter: %s", name)
            elif st is not None:
                try:
                    sp.restoreState(st)
                except Exception as exc:
                    log.debug("📐 Stored splitter state for %s rejected: %s", name, exc)
        # Re-fold the decks that were folded to a tab last session (AFTER the
        # splitter states, so the fold clamps win over the restored pane sizes).
        fv = s.value("layout/folded")
        if fv:
            keys = {"a": self._deckset.tableA, "b": self._deckset.tableB,
                    "c": self._deckset.tableC, "d": self._deckset.tableD,
                    "e": self._deckset.tableE, "f": self._deckset.tableF,
                    "g": self._deckset.tableG, "h": self._deckset.tableH,
                    "w1": self._deckset.wishlist, "w2": self._deckset.wishlist2,
                    "w3": self._deckset.wishlist3, "w4": self._deckset.wishlist4}
            for k in str(fv).split(","):
                t = keys.get(k.strip())
                if t is not None:
                    self._toggle_deck_fold(t, True)

    def _save_layout(self):
        """Persist the window size + divider positions so the next launch matches."""
        s = self._layout_settings()
        try:
            s.setValue("win/geometry", self.saveGeometry())
            s.setValue("win/state", self.saveState())
            s.setValue("layout/deck_count", int(self._deckset.deck_count))
            s.setValue("layout/wish_state", int(self.wish_state))
            s.setValue("layout/wish_grid", bool(getattr(self, "wish_grid", False)))
            s.setValue("layout/folded", ",".join(
                k for k, t in (("a", self._deckset.tableA), ("b", self._deckset.tableB),
                               ("c", self._deckset.tableC), ("d", self._deckset.tableD),
                               ("e", self._deckset.tableE), ("f", self._deckset.tableF),
                               ("g", self._deckset.tableG), ("h", self._deckset.tableH),
                               ("w1", self._deckset.wishlist), ("w2", self._deckset.wishlist2),
                               ("w3", self._deckset.wishlist3), ("w4", self._deckset.wishlist4))
                if self.deck(t).folded))
            for name, sp in self.persist_splitters.items():
                s.setValue(f"split/{name}", sp.saveState())
            # Per-wish-state divider layouts the user dragged (keyed by visible count).
            s.setValue("layout/wish_sizes", json.dumps(self.wish_sizes))
        except Exception as exc:
            log.warning("📐 Layout not saved — it will not come back next session: %s", exc)
