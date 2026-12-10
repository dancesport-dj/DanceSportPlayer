"""Playing mode: the player card, the play sets and the running clock.

Extracted from dancesport_gui.py (controller split) as a MainWindow mixin.
`PlayerControlMixin` is composed of smaller ones — levels (player.window.main_audio),
the 🐂 PD stop (player.window.main_pd), the ⏸ pause (player.window.main_pause), the
🖥 presenter screen (player.window.main_presenter), the per-list play values
(player.window.main_play_values), loading a title (player.window.main_load), the
heartbeat (player.window.main_play_tick), what plays next (player.window.main_advance),
the 🥇 celebration (player.window.main_celebration), a title's end
(player.window.main_title_end) and TSO / 🛋 Gemütlich (player.window.main_heat_tempo)
— so MainWindow keeps importing this one name.
"""
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QUrl,
)
from PySide6.QtWidgets import (
    QMessageBox,
)

from planner import i18n
from planner.dances import Dance
from planner.music.paths import resolve_file
from planner.playing import play_counts
from planner.playing.celebration import (
    celebrate_down_secs,
)
from planner.settings_defaults import setting
from player.audio.mix import hand_fade_secs
from player.audio.play_log_writer import Play, PlayLogWriter
from player.widgets.player_parts import (  # auto-resolved
    set_time_format,
)
from player.window.main_advance import AutoAdvanceMixin
from player.window.main_audio import (
    ANNOUNCE_DUCK,  # noqa: F401 — re-exported: tests patch it here
    DESK_DUCK,  # noqa: F401
    DUCK_DOWN_MS,  # noqa: F401
    DUCK_UP_MS,  # noqa: F401
    AudioLevelMixin,
)
from player.window.main_celebration import CelebrationMixin
from player.window.main_desktop import DesktopMixin
from player.window.main_heat_tempo import HeatTempoMixin
from player.window.main_load import TrackLoadMixin
from player.window.main_pause import PauseMusicMixin
from player.window.main_pd import PdStopMixin
from player.window.main_play_tick import PlayTickMixin
from player.window.main_play_values import PlayValuesMixin
from player.window.main_presenter import PresenterMixin
from player.window.main_quiet_volume import QuietVolumeMixin
from player.window.main_resume import ResumeSessionMixin
from player.window.main_title_end import TitleEndMixin
from player.window.main_title_limit import TitleLimitMixin
from player.window.main_xfade import CrossfadeMixin
from shared.audio.playback import (
    audible_played_secs,
    device_id,
)
from shared.columns import (
    COL_REGEN,
    COL_TITLE,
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

# The desk's table, named in annotations only: the evening is handed one
# and never builds one, so it must not import the desk at runtime.
if TYPE_CHECKING:
    pass

log = logging.getLogger("dancesport.gui.player")


def log_song_action(host, what: str, *extra: str):
    """The one line for something the operator did with the song: what, which
    file, where it stood, then `extra` lines (a fade's length). A function, not
    a method: the desk fakes of the tests borrow the mixin's methods one by one.
    A log line must never be what breaks a fade, so what is missing reads 00:00."""
    player = getattr(host, "player", None)

    def ms(name: str) -> int:
        read = getattr(player, name, None)
        return read() if read is not None else -1

    path = host._playback.path
    log.info("%s\nfile: %s\nposition: %s / %s" + "\n%s" * len(extra),
             what, path.name if path else "?", fmt_clock(ms("position")),
             fmt_clock(ms("duration")), *extra)


def skip_step_target(tables, step: int):
    """(table, row, path) a ⏮/⏭ by `step` lands on, None with no playing row."""
    for t in tables:
        if t.current_play_row >= 0:
            return (t, *t.next_song_row(t.current_play_row, step))
    return None


def _list_folder(table) -> str:
    """The folder of the .m3u a list was loaded from or saved to, "" for none."""
    m3u = getattr(table, "m3u_path", None) if table is not None else None
    return str(Path(m3u).parent) if m3u else ""


def fmt_clock(ms: int) -> str:
    """Milliseconds → mm:ss.mmm for the log (h:mm:ss.mmm from an hour on). The
    player's own labels (`fmt_ms`) drop the milliseconds; a log has to keep them,
    since a fade or a cut is reconstructed to the tenth of a second."""
    ms = max(0, int(ms))
    secs, milli = divmod(ms, 1000)
    mins, sec = divmod(secs, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}:{mins:02d}:{sec:02d}.{milli:03d}"
    return f"{mins:02d}:{sec:02d}.{milli:03d}"


def fade_state_lines(host) -> tuple[str, ...]:
    """The fades under way when the song was played or paused, one line each:
    the 🌅 fade-in with its length and how far up it is, the 🔉↓ fade-out with its
    length and what is left, the 🔀 crossfade with its length and how far the
    incoming title is up. "fade: none" when none runs, so a line without one
    is never a question. Reads with getattr: a log line must not break."""
    lines = []
    xfade = getattr(getattr(host, "_between", None), "xfade", None)
    if xfade is not None and getattr(xfade, "fading", False):
        up = getattr(getattr(host, "_mix", None), "fade_in", 1.0)
        lines.append("crossfade: %.1fs, %d%% in" % (xfade.length, round(up * 100)))
    playback = getattr(host, "_playback", None)
    secs = getattr(playback, "fade_in_secs", 0.0) or 0.0
    if getattr(playback, "fade_in_from", None) is not None and secs > 0:
        up = getattr(getattr(host, "_mix", None), "fade_in", 1.0)
        lines.append("fade in: %.1fs, %d%% up" % (secs, round(up * 100)))
    fade = getattr(host, "_fade_now", None)
    if fade is not None and getattr(fade, "running", False):
        lines.append("fade out: %.1fs, %.1fs left" % (fade.total, max(0.0, fade.remaining())))
    return tuple(lines) or ("fade: none",)

class PlayerControlMixin(TrackLoadMixin, PlayValuesMixin, PresenterMixin,
                         AudioLevelMixin, PdStopMixin, PauseMusicMixin,
                         CrossfadeMixin, ResumeSessionMixin, PlayTickMixin,
                         AutoAdvanceMixin, CelebrationMixin, TitleEndMixin,
                         HeatTempoMixin, TitleLimitMixin, DesktopMixin,
                         QuietVolumeMixin):
    """Playing mode itself: the player card, the decks it plays and the clock.

    Levels, the Paso Doble stop, the 🖥 presenter screen, the per-list play
    values, loading a title, the heartbeat, what plays next, the celebration,
    a title's end and the tempo pitches are their own modules; MainWindow still
    gets all of it from this one name.
    """

    # A stop or a 🛑 hold left the output where the fade took it; the next start
    # puts the level back (see _on_playback_state).
    level_owed = False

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
            self._seek(delta_ms)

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
            self._play_or_stop(path)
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

    # ── ▶ Playing mode, its clock and what plays next ────────────────────────

    def _apply_player_layout(self):
        """Dock the master player where the settings ask for it: at the head of
        the ▶ panel on the left, or as a wide strip above the decks. It is the
        SAME card either way — moved, never rebuilt, so a running title, the
        tempo and the fade all carry across untouched."""
        if not self._big_player:
            return
        wide = player_layout_of(self._settings) == "wide"
        if wide == self._big_player.is_wide():
            return
        self._big_player.setParent(None)   # …out of whichever layout holds it
        self._big_player.set_wide(wide)
        if wide:
            # The panel rides in the strip's middle: the mode is then one band
            # across the top and the decks get the side column's width back.
            self.play_scroll.takeWidget()
            self.play_panel.set_wide(True)
            self._big_player.set_extra_widget(self.play_panel)
            self.right_col.insertWidget(1, self._big_player)   # under the toolbar
            # Above the decks it would otherwise stand there in Planning mode
            # too, where the mini overlay is the player — so it comes and goes
            # with the mode (see _set_play_mode).
            self._big_player.setVisible(self.mode_play_btn.isChecked())
        else:
            self._big_player.set_extra_widget(None)
            self.play_panel.set_wide(False)
            self.play_scroll.setWidget(self.play_panel)
            self.play_panel.set_player_widget(self._big_player)
            self._big_player.setVisible(True)
        self._dock_mode_row()

    def _dock_mode_row(self):
        """Put the 📝/▶ switch where the mode it switches out of can be seen.

        Everywhere but the wide strip that is the head of the left column. In
        the strip the left column is gone while Playing runs, so the switch
        goes into the strip with everything else — and comes back the moment
        Planning needs the column again."""
        playing = self.mode_play_btn.isChecked()
        in_strip = playing and bool(
            self._big_player) and self._big_player.is_wide()
        self.left_box.setVisible(not in_strip)
        if in_strip and self._big_player is not None:
            self._big_player.set_lead_widget(self.mode_row_w)
        else:
            if self._big_player:
                self._big_player.set_lead_widget(None)
            if self.left_col.indexOf(self.mode_row_w) < 0:
                self.left_col.insertWidget(0, self.mode_row_w)
            self.mode_row_w.setVisible(self.mode_switch_shown)

    def _set_play_mode(self, playing: bool):
        self.mode_plan_btn.setChecked(not playing)
        self.mode_play_btn.setChecked(playing)
        self.left_stack.setCurrentWidget(self.play_scroll if playing else self.cfg_scroll)
        self.cfg.actions_box.setVisible(not playing)
        if self._big_player and self._big_player.is_wide():
            self._big_player.setVisible(playing)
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
            self._mix.fade = 1.0
            self._apply_volume()
            self._set_countdown("")
            # Back in Planning mode the overlay is the only player UI —
            # re-pop it for whatever is still playing.
            self._sync_preview_to_playback()
        self._settings["play_mode"] = "playing" if playing else "planning"
        save_settings(self._settings)
        self.audio_device.watch_system_sounds()

    def _save_play_settings(self):
        # The set values belong to the list on the panel. The copies below are
        # only what a fresh panel starts on before any list is shown.
        self._store_panel_into_list()
        self._settings["play_secs"] = self.play_panel.play_secs()
        self._settings["fade_secs"] = self.play_panel.fade_secs()
        self._settings["fade_inside"] = self.play_panel.fade_inside()
        # The seconds as set, also while the switch is off — like the pause's.
        self._settings["xfade_secs"] = self.play_panel.xfade_setting_secs()
        self._settings["xfade_on"] = self.play_panel.xfade_on()
        self._settings["xfade_curve"] = self.play_panel.xfade_curve()
        self._settings["timed_enabled"] = self.play_panel.timed_enabled()
        self._settings["auto_advance"] = self.play_panel.auto_advance()
        # The tick as shown, not the effective off of a switched-off
        # auto-advance — so it is still there when ⏭ comes back.
        self._settings["repeat_list"] = self.play_panel.repeat_setting_on()
        self._settings["stop_at_mode"] = self.play_panel.stop_at_mode()
        self._settings["closing_song"] = self.play_panel.closing_song()
        # The configured seconds, not the effective 0 of a switched-off pause —
        # so the number is still there when it's switched back on.
        self._settings["pause_secs"] = self.play_panel.pause_setting_secs()
        self._settings["pause_enabled"] = self.play_panel.pause_enabled()
        # ⏸♪ can only jump into a pause that is going to happen.
        if self._big_player:
            self._big_player.set_pause_available(
                self._engine_pause_available())
        self._settings["loudness_eq"] = self.play_panel.loudness_eq()
        self._settings["pd_highlight_stop"] = self.play_panel.pd_highlight_stop()
        self._settings["pd_highlight_n"] = self.play_panel.pd_highlight_n()
        self._settings["pd_start_delay"] = self.play_panel.pd_start_delay()
        self._settings["announce_next"] = self.play_panel.announce_next()
        # The waveform or the seek bar, never both: no choice left to keep.
        self._settings.pop("replace_seek_bar", None)
        self._settings.pop("hide_seek_bar", None)
        self._settings["dblclick_plays"] = self.play_panel.dblclick_plays()
        self._settings["remember_pos"] = self.play_panel.remember_pos()
        self._settings["presenter_screen"] = self.play_panel.presenter_screen()
        self._settings["presenter_screen_name"] = \
            self.play_panel.presenter_screen_name()
        self._settings["keep_awake"] = self.play_panel.keep_awake()
        self._refresh_wake_lock()
        save_settings(self._settings)
        # Toggling the PD options mid-song must re-arm (or disarm) the stop.
        if self._playback.dance == Dance.PD and self._playback.path is not None:
            if self._pd_highlight()[0]:
                self._ensure_pd_highlights(self._playback.path)
            else:
                self.pd_stop_at = None
        # Play length / timed toggle changed → refresh the ⏳ display too.
        self._sync_big_player_limit()

    def _stop_play_timer(self):
        """Halt the tick engine, cancel any pending auto-advance and restore
        full volume for the next song."""
        self._fade_timer.stop()
        self._drop_on_air()
        paused = self._between.pending is not None
        self._between.cancel()
        if paused and getattr(self, "cart_voices", None) is not None:
            self._cart_follow_deck(None)   # 🎶 no Paso Doble is coming now
        self.pd_stop_at = None
        self._fade_now.cancel()
        self._follow_fade(None)
        self._set_fade_indicator(False)
        # The level goes back only when the next song starts (see
        # _on_playback_state): every caller stops the player now, and a full
        # level pushed before that stop lands is heard as a blip after a fade.
        self._mix.fade = 1.0
        self.level_owed = True
        self._set_countdown("")
        if self._big_player:
            self._big_player.set_pause_active(False)

    def _set_artwork_shown(self, on: bool):
        """🖼 in ⚙ Settings → cover on the player card."""
        if self._big_player:
            self._big_player.set_artwork_enabled(on)

    def _set_waveform_shown(self, on: bool):
        """〰 in ⚙ Settings → waveform in place of the card's seek bar."""
        if self._big_player:
            self._big_player.set_waveform_enabled(on)

    def _set_vol_buttons_shown(self, on: bool):
        """− / + in ⚙ Settings → beside the card's volume slider and the
        cartwall's (built later at start, which applies it itself)."""
        if self._big_player:
            self._big_player.set_vol_buttons_shown(on)
        if getattr(self, "cartwall", None) is not None:
            self.cartwall.set_vol_buttons_shown(on)

    def _set_button_scale(self, pct: int):
        """🔘 The button size in ⚙ Settings → the player card's ⏮ ⏯ ⏭, the ▶
        panel's switches and both mini players' ✕ ⏮ ⏭."""
        if self._big_player:
            self._big_player.set_button_scale(pct)
        self.play_panel.set_button_scale(pct)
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

    def _set_countdown(self, text: str):
        """Show the countdown/status on the left Playing panel; mirror it onto
        the big-player card ONLY during the between-songs pause — nothing
        sounds then, and the card is where the desk looks. The 🐂 wait before
        a Paso Doble has its own place there (`set_wait`). In normal play the
        panel's sand clock + the card's adjusted-time line already cover it,
        so a card countdown would double the ⏳. An empty text brings back
        the ⏹ planned-stop note while the next title waits for ⏯."""
        self.play_panel.set_countdown(text or self._between.stop_note)
        if self._big_player:
            self._big_player.set_countdown(
                text if self._between.pending is not None else "")

    def _set_fade_indicator(self, on: bool):
        """Blink the big player orange while a fade-out ramps the song down --
        a fade is otherwise a silent thing to watch happen."""
        if self._big_player:
            self._big_player.set_fading(on)

    def _fade_out_now(self):
        """🔉↓ on the big player: ramp the playing song to silence over the
        configured fade time, then end it like a timed cut. In planning mode
        too: the 📱 phone has the button whichever side the desk shows."""
        if (self._playback.path is None
                or self.player is None
                or self.player.playbackState()
                != QMediaPlayer.PlaybackState.PlayingState):
            return
        if self._fade_now.running:
            # A second press must not restart the ramp: that put the volume
            # back to full. On a 🛑 ramp it only turns the hold into an end.
            if self._fade_now.hold:
                log_song_action(self, "🔉 Fade stop turned into a fade out")
            self._fade_now.hold = False
            return
        if self._celebrating():
            # 🥇 A final's title playing on goes down over its own seconds,
            # all of them, from the level it plays at.
            level = max(0.01, self._mix.fade)
            self._fade_now.start(celebrate_down_secs(self._settings) / level,
                                 level=level)
        else:
            self._fade_now.start(hand_fade_secs(self._settings, self._pv("fade")),
                                 level=self._mix.fade)
        log_song_action(self, "🔉 Fade out", "fade: %.1fs" % self._fade_now.total)
        self._set_fade_indicator(True)
        self._fade_timer.start()   # make sure the tick is running to drive it

    def _fade_and_hold(self):
        """🛑 on the big player: ramp the song to silence over the fade time and
        PAUSE it there. Unlike 🔉↓ nothing ends and nothing advances — ⏯ picks
        the song back up at exactly the spot it went quiet. For an announcement
        or an incident on the floor, where the round must continue afterwards."""
        if (self.player is None or self._playback.path is None
                or self.player.playbackState()
                != QMediaPlayer.PlaybackState.PlayingState):
            return
        if self._fade_now.running:
            # Not restarted (that put the volume back up); a 🔉↓ under way
            # now ends in the hold instead of the next title.
            if not self._fade_now.hold:
                log_song_action(self, "🛑 Fade out turned into a hold")
            self._fade_now.hold = True
            return
        self._fade_now.start(hand_fade_secs(self._settings, self._pv("fade")),
                             hold=True, level=self._mix.fade)
        log.info("🛑 Panic fade — holding playback in place\n"
                 "file: %s\n"
                 "fade: %.1fs", self._playback.path.name, self._fade_now.total)
        self._set_fade_indicator(True)
        self._fade_timer.start()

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
        self._play_or_stop(p, start=False)
        from_deck = self._mark_cued_row(p)
        msg = (i18n.t("⏸ Cued %s — press ⏯ to play. — ⏭ walks the playlist") if from_deck
               else i18n.t("⏸ Cued %s — press ⏯ to play."))
        self.statusBar().showMessage(msg % p.name, 4000)

    def _mark_path_played(self, path: Path):
        """Grey this track in every deck that holds a copy of it."""
        for t in self._deckset.all_tables:
            t.mark_path_played(str(path))

    def _log_play(self, path: Path):
        """📜 Put a title heard in playing mode into the play log — called at
        the same point it greys, so once per play. Pre-listening in planning
        mode is not a play; a desk without a database logs nothing."""
        if self.library.cache is None or self.player is None or not self._is_playing_mode():
            return
        deck = next((t for t in self._deckset.all_tables if t.current_play_row >= 0), None)
        meta = deck.row_meta[deck.current_play_row] if deck else None
        ent = meta.entry if meta else None
        if ent is None or Path(ent.path) != Path(path):
            # Played from a dialog or a file: no row knows more than the name.
            deck, ent = None, None
        heard = audible_played_secs(self.player.position(), self._playback.offset_ms,
                                    self.player.playbackRate(),
                                    self._playback.tempo_shift_secs)
        # With its UTC offset (astimezone on now(), before the arithmetic,
        # which would drop the fold): the night the clocks go back (B21).
        started = datetime.now().astimezone() - timedelta(seconds=heard)
        # The composer read and the INSERT run on the writer's thread: neither
        # may hold up the tick that runs the ramps (review P2).
        if getattr(self, "play_log_writer", None) is None:
            self.play_log_writer = PlayLogWriter()
            self.play_log_writer.logged.connect(self._count_play)
        self.play_log_writer.post(Play(
            started, path,
            (ent.tag_artist or "") if ent else "",
            ent.title if ent else Path(path).stem,
            self._playback.dance, self.deck(deck).title if deck else "",
            ent.duration if ent else 0, _list_folder(deck)))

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

    def _reset_played_titles(self):
        """The header menu's reset: nothing is grey any more, in any list, and
        the evening on disk forgets too, or a restart would offer it back. The
        title on air stays if it has counted: it will not be marked again."""
        for t in self._deckset.all_tables:
            t.reset_played_marks()
        if self.played_marked and self._playback.path is not None:
            self._mark_path_played(self._playback.path)
        self._note_session()

    def _stop_if_playing_from(self, table):
        """A new playlist landed in the deck the music is coming from — stop it.

        Only when the running title is GONE from the deck. A re-render reloads
        the same deck with the same tracks (a drop, a sort, a grid turning into
        a running order) and must never cut the floor off mid-song. A genuinely
        new list is the other case: the player would keep working through a
        playlist nobody can see any more, and its next auto-advance would land
        on whatever row now sits at that index. Loading into ANOTHER deck is
        left alone — planning the next round while the floor dances is normal.
        """
        if not self.player:
            return

        def holds(path) -> bool:
            target = str(path)
            return any(m and m.entry is not None and str(m.entry.path) == target
                       for m in table.row_meta)

        # ⏯ after a finished round would start a title this deck no longer has.
        nrs = self._between.round_start
        if nrs is not None and nrs[0] is table and not holds(nrs[2]):
            self._between.round_start = None
        # During the between-songs pause no row runs, but the armed advance
        # names the deck the evening is coming from.
        pending = self._between.pending
        pausing_into = (pending is not None and pending[0] is table
                        and not holds(pending[2]))
        if not pausing_into:
            if self._playback.path is None:
                return
            if table.current_play_row < 0 and not table.play_dropped:
                return      # the music is coming from some other deck or pane
            if holds(self._playback.path):
                return      # same track, re-rendered — it keeps playing
        log.info("⏹ The playing title left its deck\n"
                 "cause: a new list, or its heat / round removed\n"
                 "was playing: %s",
                 self._playback.path.name if self._playback.path else "-")
        self._between.cancel()          # …and the pause it would have run into
        self.announcer.stop()
        self._play_or_stop(None)        # stop, release the file, clear the card
        self._on_stop_btn()             # …and every deck's ▶/■ back to idle
        self.statusBar().showMessage(
            "⏹ The playing title is no longer in its deck — the music was "
            "stopped.", 8000)

    def _cue_first_track(self, table):
        """A playlist landed in a deck — put its first title on the player.

        An empty player card next to a full deck is a dead control: you cannot
        press ⏯, the artwork is blank, and nothing says which track is next. So
        the first title is CUED (start=False — loaded, shown, silent) as soon as
        a deck has one.

        Only ever when nothing is loaded at all. Anything else would be a deck
        load reaching into a running tournament, and generating a playlist while
        the floor is dancing is a normal thing to do.
        """
        if not self.player or self._playback.path is not None:
            return
        path = table.first_track_path()
        if path is not None:
            self._play_or_stop(path, start=False)
            # …and say on the deck WHICH title that is: the same marker a drop
            # onto the card leaves. Without it the first title of the session
            # sits on the player with no row highlighted, and ⏭ has nowhere to
            # walk on from. No scroll to it: `loaded` also fires for an edit —
            # the loaded title dragged out to another deck empties the player
            # — and the deck must stay where the operator was dragging from.
            self._mark_cued_row(path, scroll=False)
            row = table.current_play_row
            if row >= 0 and not table.selectionModel().hasSelection():
                # …and pick it, like a click on its ▶ does — never over what
                # the operator selected. No scroll: the decks run autoScroll off.
                table.setCurrentCell(row, COL_TITLE)

    def _preview_skip(self, step: int, asked: bool = False):
        """⏮/⏭ on the preview overlay / big player: play the previous / next
        song row of whichever table is currently playing (headers are skipped).
        Falls back to the event plan's column, then the library pane, when the
        preview started there. `asked`: the ↩ marker question was answered
        already (a crossfade ⏭ asks before it swaps the decks)."""
        target = skip_step_target(self._deckset.all_tables, step)
        # The title the skip lands on may carry a ↩ time marker: ask where it
        # starts BEFORE anything is cut, so a Cancel leaves the running title
        # and the announcement alone.
        if not asked and target and target[1] >= 0:
            if not target[0].confirm_marked_start(target[1], target[2]):
                return
            # The play tick runs on under the modal box: the deck may have
            # walked on meanwhile, and the answer was for the row asked about.
            if skip_step_target(self._deckset.all_tables, step) != target:
                log.info("⏭ Skip dropped\n"
                         "why: the deck moved on while the ↩ question was open")
                return
        # Whatever is being said belongs to the title we are leaving. Fast
        # skipping used to stack one announcement per step and read them all
        # out over the music that finally stayed.
        self.announcer.stop()
        if self._playback.path is not None:
            log_song_action(self, "⏭ Song skipped", "step: %+d" % step)
        if target:
            t, nrow, npath = target
            if nrow >= 0:
                t.on_play_click(nrow, npath)   # handles ▶/■ markers + playback
                t.scroll_row_into_play_view(nrow)
            return
        compare = getattr(self, "event_compare", None)
        if compare is not None and compare.skip_prehear(step):
            return
        self.lib_browser.skip(step)

    def _on_playback_state(self, state):
        """(Re)starting via ⏯/▶ in the big player must restart the tick engine
        (countdown, fade ramp, PD highlight stop) if a stop had halted it — and
        the running row's ■/▶ follows the player, whoever pressed pause."""
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        if playing:
            log_song_action(self, "▶ Song playing", *fade_state_lines(self))
        elif state == QMediaPlayer.PlaybackState.PausedState:
            log_song_action(self, "⏸ Song paused", *fade_state_lines(self))
        self._xfade_follow(state)   # 🔀 a fading title pauses and runs with it
        self._refresh_wake_lock()
        if playing:
            self._stop_background_analysis()
        if playing or state == QMediaPlayer.PlaybackState.PausedState:
            # StoppedState is deliberately skipped: it also fires on every track
            # switch, and the stop paths clear the row markers themselves.
            for t in self._deckset.all_tables:
                t.sync_play_glyph(playing)
        if state == QMediaPlayer.PlaybackState.PausedState:
            # 🔉↓ A fade's clock is wall time: paused, it would run out, and
            # the first tick after ⏯ would cut the title with no ramp at all.
            self._fade_now.freeze()
        if not playing:
            return
        self._fade_now.thaw()
        if not self._closing_on_air():   # 🌙 the closing song still waits for ⏯
            self._between.stop_note = ""
        # 🧊 The stall watch measures from now: the time stood still while
        # paused or held, and the first tick would take it for a stall.
        self._playback.stall_seen = (None, 0, 0.0)
        self.cued = False   # it runs — however it was started
        # ↩ The mark is spent only now. Double-clicking a title merely loads it
        # — the playhead is parked on the mark and the badge has to survive
        # that, or looking at a title would cost the place in it.
        if self._playback.path is not None and self._is_playing_mode():
            self._clear_resume(self._playback.path)
        if self.level_owed:
            self.level_owed = False
            self._apply_volume()
        self._refresh_loudness_gain()
        if not self._fade_timer.isActive():
            self._fade_timer.start()
        if self._playback.fade_in_from is not None and not self.ramp_timer.isActive():
            self.ramp_timer.start()   # 🌅 the fine fade-in steps from the first note
        if (self._playback.dance == Dance.PD and self._playback.path is not None
                and self._pd_highlight()[0]
                and self.pd_stop_at is None):
            self._ensure_pd_highlights(self._playback.path)

    def _on_stop_btn(self):
        """Stop button in the player bar — also resets every deck's play buttons."""
        if self.player and self._playback.path is not None:
            self._log_song_end("stopped by hand")
        self._stop_play_timer()
        self._end_crossfade()   # ⏹ is silence: the tail too
        # ⏹ means silence: a load the ⏭ rate limit still holds back must not
        # start after it, and a spoken call must not run on over it.
        self.pending_load = None
        self.load_timer.stop()
        self.announcer.stop()
        if self.player:
            self._playback.token += 1
            self.player.stop()
            self.player.setSource(QUrl())   # release the file (see _play_or_stop)
        if self._playback.paused_unload:
            # ⏹ ends the pause a list edit left behind: the 🎶 bed may come
            # up. The deck was stopped already, so no state change says so.
            self._playback.paused_unload = False
            if getattr(self, "cart_voices", None) is not None:
                self._cart_follow_deck(None)
        for t in self._deckset.all_tables:
            t.on_playback_stopped()
        self._reset_aux_play_markers()
        if self.preview:
            self.preview.hide()
        self.now_playing.setText("No song selected")
        if self._big_player:
            self._big_player.set_now("")

    def _stop_all_sound(self):
        """⏹ The profile chooser's red stop: silence, now. The music stops as ⏹
        stops it (its crossfade tail, a spoken call, a pending advance and a
        🛑 ramp go with it), and only then the cartwall is cut, tails, held
        beds and all: a pause still pending could lift a bed again. The
        🎧 pre-listen goes too: it may play on the hall's output."""
        log.info("⏹ Stop all sound")
        self._on_stop_btn()
        cue = self._cue_player()
        if cue is not None:
            cue.stop()
        if self.cart_voices is not None:
            self.cartwall.end_queue_run()
            self.cart_voices.cut_all()

    def _seek(self, delta_ms: int):
        """Seek the player by delta_ms (clamped to [0, duration]). Used by the
        Ctrl+←/→ shortcuts in the playlist table."""
        if not self.player:
            return
        dur = self.player.duration()
        pos = max(0, self.player.position() + delta_ms)
        if dur > 0:
            pos = min(pos, dur)
        self.player.setPosition(pos)

    # ── ⏯ Playing or stopped, and the ⏯ tap ──────────────────────────────────

    def _is_player_stopped(self) -> bool:
        """Stopped, not paused — a cued title the deck row shows as ▶."""
        return bool(self.player) and (
            self.player.playbackState() == QMediaPlayer.PlaybackState.StoppedState)

    def _resume_tap(self) -> bool:
        """⏯ while the player stands still — from the card, the Space key, the
        presenter or the taskbar, they all come through here.

        Two things can be waiting for it: a Paso Doble held back after the call
        (the couples are in position early — start it now) and a 🏁 round-end
        stop (start the next round). And a title that is only cued: it starts
        the way ▶ on its row would — announced, pitched, held — not with a bare
        play(). Returns True when the tap was handled; False leaves the big
        player to restart whatever is loaded."""
        return (self._skip_pd_hold() or self._start_next_round()
                or self._start_cued())

    def _start_cued(self) -> bool:
        """⏯ on a title that was loaded but never started.

        Its playhead put somewhere by hand (a click on the 〰 strip) is lost
        to the full start, which loads it afresh: so ask first - there, from
        the beginning (its ↩ marker goes too, as in the marker question), or
        Cancel, which leaves it cued. A title with a ↩ time marker asks the
        same way where it starts (its row's ▶ never does: the row is already
        the one on the card). A hand-moved playhead has its own question."""
        if not (self.cued and self._playback.path is not None
                and self._is_player_stopped()):
            return False
        spot = self._big_player.hand_spot() if self._big_player else None
        mark = self._resume_mark_for(self._playback.path)
        if spot is not None:
            choice = self._ask_cued_spot(spot)
            if choice is None:
                return True
            if choice == "top":
                self._clear_resume(self._playback.path)
            else:
                self._playback.spot_ms = spot
        elif mark:
            choice = self._ask_cued_marker(mark)
            if choice is None:
                return True
            if choice == "top":
                self._clear_resume(self._playback.path)
        # Not through its row's ▶, so say which list now plays, as that does.
        table, _row = self._playing_row()
        self._on_list_play(table)
        self._play_or_stop(self._playback.path)
        return True

    def _ask_cued_marker(self, ms: int) -> str | None:
        """The cued title has a ↩ time marker at `ms`: "mark" (Enter), "top"
        or None (Escape). The deck's own question, so the wording and the
        buttons are the ones ▶ on a row shows."""
        table, row = self._playing_row()
        path = self._playback.path
        if table is None:
            return "mark"   # no deck to ask through: the marker stands, as before
        entry = table.row_meta.entry_at(row)
        title = entry.title if entry else (path.stem if path is not None else "")
        return table.ask_resume_mark(title, ms, running=False)

    def _ask_cued_spot(self, ms: int) -> str | None:
        """The cued title's playhead stands at `ms`: "spot" (Enter), "top" or
        None (Escape)."""
        path = self._playback.path
        at = f"{ms // 60_000}:{ms // 1000 % 60:02d}"
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(i18n.t("Start from where?"))
        box.setText(i18n.t("You moved the playhead of “%s” to %s.\n"
                           "Start it from where?")
                    % (path.stem if path is not None else "", at))
        # The same order as the time-marker question: the beginning first.
        top_btn = box.addButton(i18n.t("From the beginning"),
                                QMessageBox.ButtonRole.AcceptRole)
        spot_btn = box.addButton(i18n.t("At %s") % at, QMessageBox.ButtonRole.AcceptRole)
        cancel_btn = box.addButton(i18n.t("Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(spot_btn)
        box.setEscapeButton(cancel_btn)
        box.exec()
        clicked = box.clickedButton()
        return "spot" if clicked is spot_btn else "top" if clicked is top_btn else None

    # ── ☀ Keeping the screen awake ────────────────────────────────────────────

