"""Playing mode: the player card, the play sets and the running clock.

Extracted from dancesport_gui.py (controller split) as a MainWindow mixin.
`PlayerControlMixin` is composed of smaller ones — levels (player.window.main_audio),
the 🐂 PD stop (player.window.main_pd), the ⏸ pause (player.window.main_pause), the
🖥 presenter screen (player.window.main_presenter), the per-list play values
(player.window.main_play_values), loading a title (player.window.main_load), what
plays next (player.window.main_advance) and the 🥇 celebration
(player.window.main_celebration) — so MainWindow keeps importing this one name.
Of a file split for item 31 it inherits the window half; the desk half is a base
of player.window.desk.Desk. This file split too: PlayerControlMixin stays the
window's here, its desk half is player.window.main_player_desk.
"""
import logging
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

from planner import i18n
from planner.music.paths import resolve_file
from planner.playing import play_counts
from planner.settings_defaults import setting
from player.widgets.player_parts import (  # auto-resolved
    set_time_format,
)
from player.window.main_advance import AutoAdvanceWindowMixin
from player.window.main_audio import (
    ANNOUNCE_DUCK,  # noqa: F401 — re-exported: tests patch it here
    DESK_DUCK,  # noqa: F401
    DUCK_DOWN_MS,  # noqa: F401
    DUCK_UP_MS,  # noqa: F401
    AudioLevelWindowMixin,
)
from player.window.main_celebration import CelebrationWindowMixin
from player.window.main_desks import DesksMixin
from player.window.main_desktop import DesktopMixin
from player.window.main_load import TrackLoadWindowMixin
from player.window.main_pause import PauseMusicWindowMixin
from player.window.main_pd import PdStopWindowMixin
from player.window.main_play_values import PlayValuesWindowMixin
from player.window.main_presenter import PresenterMixin
from player.window.main_resume import ResumeSessionMixin
from player.window.main_xfade import CrossfadeWindowMixin
from shared.audio.playback import (
    device_id,
)
from shared.columns import (
    COL_REGEN,
)
from shared.stores import (  # auto-resolved
    player_layout_of,
    save_settings,
)
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QMediaPlayer
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QMediaPlayer
        HAS_MULTIMEDIA = True
    except ImportError:
        QMediaPlayer = None
        HAS_MULTIMEDIA = False

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost
else:
    DeskHost = object

log = logging.getLogger("dancesport.gui.player")


class PlayerControlMixin(TrackLoadWindowMixin, PlayValuesWindowMixin, PresenterMixin,
                         AudioLevelWindowMixin, PdStopWindowMixin, PauseMusicWindowMixin,
                         CrossfadeWindowMixin, ResumeSessionMixin,
                         AutoAdvanceWindowMixin, CelebrationWindowMixin,
                         DesktopMixin, DesksMixin):
    """Playing mode itself: the player card, the decks it plays and the clock.

    Levels, the Paso Doble stop, the 🖥 presenter screen, the per-list play
    values, loading a title, the heartbeat, what plays next, the celebration,
    a title's end and the tempo pitches are their own modules; MainWindow still
    gets all of it from this one name.
    """

    def _is_playing_mode(self) -> bool:
        return self.left_stack.currentWidget() is self.play_scroll

    # ── 🎧 Pre-listen ─────────────────────────────────────────────────────────

    def _cue_player(self):
        """The 🎧 pre-listen player (AudioDevice owns it), or None."""
        return getattr(getattr(self, "audio_device", None), "cue", None)

    def _cue_wanted(self) -> bool:
        """A title heard from a pane or a preview window goes to the
        pre-listen player — in either mode — once a pre-listen output is
        chosen ("Same as the music" chooses none)."""
        choice = (self._settings.get("audio_outputs") or {}).get("cue") or {}
        return self._cue_player() is not None and bool(choice.get("id"))

    def _show_cue_view(self, table, row: int, title: str):
        """🎧 The pre-listen's mini player under the row that started it —
        if it does play that title (a refused one doesn't)."""
        cue = self._cue_player()
        if (cue is None or cue.path is None or cue.path.stem != title
                or row < 0 or not setting(self._settings, "preview_player")):
            return
        cue.view.show_for(table, row, title)

    def _cue_skip(self, step: int):
        """⏮/⏭ of the pre-listen's mini player: the event plan's column or
        the library pane — never a deck, which is the hall's music."""
        compare = getattr(self, "event_compare", None)
        if compare is not None and compare.skip_prehear(step):
            return
        self.lib_browser.skip(step)

    def prehear_seek(self, delta_ms: int):
        """Ctrl+←/→ where a title is pre-listened (library and 🏆 panes,
        Similar, event plan): the 🎧 title while it plays, else the player
        the preview went to — the deck's, without a pre-listen output."""
        cue = self._cue_player()
        if cue is not None and cue.path is not None:
            cue.seek(delta_ms)
        else:
            self._seek_on_desk(delta_ms)

    def prehear(self, path: Path | None, always: bool = False):
        """Play (None: stop) a title from the library pane, the 🏆 pane, the
        Similar window or the event plan. With a pre-listen output it goes
        there and the music keeps running; else on the deck's player, as it
        always did — unless `always`: the two panes keep to the pre-listen
        player and its mini player even then, on the music's output, so
        the main player and its card stay with the deck."""
        cue = self._cue_player()
        if cue is not None and always and not self._cue_wanted():
            if path is None:
                cue.stop()
            else:
                cue.play(path, self.audio_device.target("music"),
                         self.audio_device.pair("music"))
            return
        if cue is None or not self._cue_wanted():
            if cue is not None:
                cue.stop()
            self._play_on_desk(path)
            return
        if path is None:
            cue.stop()
            return
        dev = self.audio_device.cue_device()
        if dev is None:
            return   # not reached: _cue_wanted means an output is chosen
        music = self.audio_device.target("music")
        pair = self.audio_device.pair("cue")
        # 🔀 Another channel pair of the music's card is not the music's.
        if (music is None or (device_id(dev), pair)
                != (device_id(music), self.audio_device.pair("music"))
                or self.audio_device.single_output()
                or self.audio_device.rehearsal_profile()):
            # With one output there is no other to choose: it is the default.
            # On a rehearsal profile the music is on the headphones as well.
            cue.play(path, dev, pair)
            return
        # The music's own output: the preview would go out on the PA.
        if self.audio_device.missing("cue"):
            refused = i18n.t("🎧 The pre-listen output is not connected, and "
                             "the system default is the music's own output.")
        else:
            refused = i18n.t("🎧 Pre-listen refused — its output is the one "
                             "the music plays on. Choose another in ⚙ Settings.")
        cue.stop()
        self._reset_aux_play_markers()
        show_toast(self, refused, 4000, error=True)
        log.warning("%s\n"
                    "title: %s", refused, Path(path).stem)

    def prehear_path(self) -> Path | None:
        """What a preview window's ▶ is heard on right now: the pre-listen
        title while pre-listen is on, else the deck's (see deck_path)."""
        cue = self._cue_player()
        if cue is not None and self._cue_wanted():
            return cue.path
        return self.deck_path()

    def prehear_sounding(self) -> Path | None:
        """`prehear_path`, but None once that title has ended (deck_sounding)."""
        if self._cue_wanted():
            return self.prehear_path()
        return self.deck_sounding()

    # ── ▶ Playing mode, its clock and what plays next ────────────────────────

    def _apply_player_layout(self):
        """Dock the master player where the settings ask for it: at the head of
        the ▶ panel on the left, or as a wide strip above the decks. It is the
        SAME card either way — moved, never rebuilt, so a running title, the
        tempo and the fade all carry across untouched."""
        desk = self.desks[0]
        card, panel = desk._big_player, desk.play_panel
        if not card:
            return
        wide = player_layout_of(self._settings) == "wide"
        if wide == card.is_wide():
            return
        card.setParent(None)   # …out of whichever layout holds it
        card.set_wide(wide)
        if wide:
            # The panel rides in the strip's middle: the mode is then one band
            # across the top and the decks get the side column's width back.
            self.play_scroll.takeWidget()
            panel.set_wide(True)
            card.set_extra_widget(panel)
            self.right_col.insertWidget(1, card)   # under the toolbar
            # Above the decks it would otherwise stand there in Planning mode
            # too, where the mini overlay is the player — so it comes and goes
            # with the mode (see _set_play_mode).
            card.setVisible(self.mode_play_btn.isChecked())
        else:
            card.set_extra_widget(None)
            panel.set_wide(False)
            self.play_scroll.setWidget(panel)
            panel.set_player_widget(card)
            card.setVisible(True)
        self._dock_mode_row()

    def _dock_mode_row(self):
        """Put the 📝/▶ switch where the mode it switches out of can be seen.

        Everywhere but the wide strip that is the head of the left column. In
        the strip the left column is gone while Playing runs, so the switch
        goes into the strip with everything else — and comes back the moment
        Planning needs the column again."""
        card = self.desks[0]._big_player
        playing = self.mode_play_btn.isChecked()
        in_strip = playing and bool(card) and card.is_wide()
        self.left_box.setVisible(not in_strip and not self.left_fold.folded)
        # In the strip the column is gone anyway: nothing to fold there.
        self.left_fold.setVisible(not in_strip)
        if in_strip and card is not None:
            card.set_lead_widget(self.mode_row_w)
        else:
            if card:
                card.set_lead_widget(None)
            if self.left_col.indexOf(self.mode_row_w) < 0:
                self.left_col.insertWidget(0, self.mode_row_w)
            self.mode_row_w.setVisible(self.mode_switch_shown)

    def _set_play_mode(self, playing: bool):
        self.mode_plan_btn.setChecked(not playing)
        self.mode_play_btn.setChecked(playing)
        self.left_stack.setCurrentWidget(self.play_scroll if playing else self.cfg_scroll)
        self.cfg.actions_box.setVisible(not playing)
        card = self.desks[0]._big_player
        if card and card.is_wide():
            card.setVisible(playing)
            self._dock_mode_row()
        for t in self._deckset.all_tables:
            t.set_play_highlight_enabled(playing)
            # No song swapping while a tournament runs — hide the ↺ column.
            t.setColumnHidden(COL_REGEN, playing)
            # Nothing advances outside playing mode, so the corner switch has
            # nothing to say there.
            t.set_advance_toggle_visible(playing)
        if playing:
            # The big player on the left covers everything the mini overlay
            # shows — don't display both.
            if self.preview:
                self.preview.hide()
            # 🔇 A rehearsal profile left on: the hall would hear nothing.
            rehearsal = self.audio_device.rehearsal_profile()
            if rehearsal:
                show_toast(self, i18n.t("🔇 Rehearsal profile %s is on — the hall hears nothing.")
                           % rehearsal, 4000, error=True)
        else:
            # Leaving Playing mode mid-fade: let the song run on at full volume.
            # The fine steps would write the ramp's level back. A 🔉↓ fade by
            # hand is meant to go on: its next tick follows the ramp again.
            for desk in self.desks:
                desk._follow_fade(None)
            self._mix.fade = 1.0
            self._apply_every_volume()
            for desk in self.desks:
                desk._set_countdown("")
            # Back in Planning mode the overlay is the only player UI —
            # re-pop it for whatever is still playing.
            self._acting_desk()._sync_preview_to_playback()
        self._settings["play_mode"] = "playing" if playing else "planning"
        save_settings(self._settings)
        self.audio_device.watch_system_sounds()

    def _set_artwork_shown(self, on: bool):
        """🖼 in ⚙ Settings → cover on the player cards."""
        for desk in self.desks:
            if desk._big_player:
                desk._big_player.set_artwork_enabled(on)

    def _set_waveform_shown(self, on: bool):
        """〰 in ⚙ Settings → waveform in place of the cards' seek bar."""
        for desk in self.desks:
            if desk._big_player:
                desk._big_player.set_waveform_enabled(on)

    def _set_vol_buttons_shown(self, on: bool):
        """− / + in ⚙ Settings → beside the card's volume slider and the
        cartwall's (built later at start, which applies it itself)."""
        for desk in self.desks:
            if desk._big_player:
                desk._big_player.set_vol_buttons_shown(on)
        if getattr(self, "cartwall", None) is not None:
            self.cartwall.set_vol_buttons_shown(on)

    def _set_button_scale(self, pct: int):
        """🔘 The button size in ⚙ Settings → the player card's ⏮ ⏯ ⏭, the ▶
        panel's switches and both mini players' ✕ ⏮ ⏭."""
        for desk in self.desks:
            if desk._big_player:
                desk._big_player.set_button_scale(pct)
            desk.play_panel.set_button_scale(pct)
        cue = self._cue_player()
        for view in (self.preview, getattr(cue, "view", None)):
            if view is not None:
                view.set_button_scale(pct)

    def _set_time_format(self, fmt: str | None):
        """⏱ in ⚙ Settings → how a title over an hour reads on the player and
        the mini player; the labels pick it up on their next tick."""
        set_time_format(fmt)

    def _playing_m3u(self) -> Path | None:
        """The .m3u the running deck was imported from, if it was — its own
        picture beats the cover of whatever CD the track came off."""
        for t in self._deckset.all_tables:
            if t.current_play_row >= 0:
                return getattr(t, "m3u_path", None)
        return None

    def _mark_cued_row(self, path, scroll: bool = True) -> bool:
        """Point the playing-row marker at the deck row holding `path` (clearing
        every other deck's marker first), so ⏭ / ⏮ continue through that playlist
        after a track is cued on the big player by drag-drop. Returns True when a
        matching deck row was found; external (non-library) drops leave no marker.

        scroll=False marks the row without bringing it into view — for a cue the
        operator did not ask for, which must not pull the deck away from the spot
        they are working in."""
        target = str(path)
        hit_table = None
        hit_row = -1
        for t in self._deckset.all_tables:
            for r, m in t.row_meta.numbered():
                if str(getattr(m.entry, "path", "")) == target:
                    hit_table, hit_row = t, r
                    break
            if hit_table is not None:
                break
        # One playing deck at a time: clear stale markers on every other deck.
        for t in self._deckset.all_tables:
            if t is not hit_table and t.current_play_row >= 0:
                t.on_playback_stopped()
        if hit_table is None:
            return False
        hit_table.cue_row(hit_row, scroll)
        return True

    def _on_player_drop(self, path_str: str):
        """A track dropped onto the big-player card → cue it (load + show) but
        don't auto-start; the user presses ⏯ to play. If the track came from a
        deck, mark that deck row as current so ⏭ / ⏮ keep walking the playlist."""
        if not path_str:
            return
        p = Path(path_str)
        if resolve_file(p, self._settings) is None:
            self.statusBar().showMessage(i18n.t("Can't cue — file not found: %s") % p.name,
                                         5000)
            return
        self._play_on_desk(p, start=False)
        from_deck = self._mark_cued_row(p)
        msg = (i18n.t("⏸ Cued %s — press ⏯ to play. — ⏭ walks the playlist") if from_deck
               else i18n.t("⏸ Cued %s — press ⏯ to play."))
        self.statusBar().showMessage(msg % p.name, 4000)

    def _mark_path_played(self, path: Path):
        """Grey this track in every deck that holds a copy of it."""
        for t in self._deckset.all_tables:
            t.mark_path_played(str(path))

    def _count_play(self, path, started):
        """🔁 A play is in the log: the Plays columns count it."""
        play_counts.bump(path, started.replace(tzinfo=None))   # counts keep local time
        self._refresh_play_counts()

    def _refresh_play_counts(self):
        """🔁 Every list's Plays column, after a play or a reset."""
        for t in self._deckset.all_tables:
            t.refresh_play_counts()
        self.lib_browser.refresh_play_counts()
        self.tourney_tree.refresh_play_counts()

    def _load_play_counts(self):
        """🔁 Count the last day's plays off the log, once the database is there."""
        try:
            play_counts.load()
        except sqlite3.Error as exc:
            log.warning("🔁 Play counts not read\n"
                        "error: %s", exc)
            return
        self._refresh_play_counts()

    def _reset_play_counts(self):
        """🔁 The header menu's reset: every counter back to zero. The play
        log, the report for the music rights society, stays as it is."""
        try:
            play_counts.reset()
        except sqlite3.Error as exc:
            log.warning("🔁 Play counter reset not saved\n"
                        "error: %s", exc)
        self._refresh_play_counts()

    def _stop_all_sound(self):
        """⏹ The profile chooser's red stop: silence, now. The music stops as ⏹
        stops it (its crossfade tail, a spoken call, a pending advance and a
        🛑 ramp go with it), and only then the cartwall is cut, tails, held
        beds and all: a pause still pending could lift a bed again. The
        🎧 pre-listen goes too: it may play on the hall's output."""
        log.info("⏹ Stop all sound")
        for desk in self.desks:
            desk._on_stop_btn()
        cue = self._cue_player()
        if cue is not None:
            cue.stop()
        if self.cart_voices is not None:
            self.cartwall.end_queue_run()
            self.cart_voices.cut_all()

    # ── ☀ Keeping the screen awake ────────────────────────────────────────────
