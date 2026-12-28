"""Loading a title onto the player: the load itself, the mini player that pops
up under its row, the ↩ place a title was left at, and what happens when a
title won't play.

↩ One player serves every deck, so stepping away from a half-heard title is
the normal way to lose your place in it. self.resume
(player.audio.resume_marks) keeps the place, in memory, for as long as the
app runs; the methods here wire it to the switch, the player and the row
badges.

Extracted from player/window/main_player.py as a MainWindow mixin.

A desk mixin (item 31): player.window.desk.Desk inherits TrackLoadMixin. The
lists, the library, the settings, the preview and the now-playing line it reads
on `self.win`, which also shows its toasts and owns its watchdog timers.
TrackLoadWindowMixin keeps the source URL, the on-air row, the ↩ resume marks,
the crash resume and the failover on the window, under PlayerControlMixin.
"""
import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QMessageBox

import planner.generate.warmup
from planner import i18n, terms
from planner.dances import Dance
from planner.music.paths import is_network_path, is_own_share, resolve_file
from planner.playing import cartwall as pc
from planner.settings_defaults import setting
from planner.terms import dance_name
from player.audio.mp3_repair import cached_copy
from player.audio.on_air_note import NOTE
from player.audio.tso import pitch_takt
from player.window.main_pause import live_target
from shared.audio.file_write import settled
from shared.audio.playback import pre_roll_secs
from shared.stores import ON_AIR, save_settings
from shared.widgets import WARN_TOAST_MS, show_toast

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost, MainWindowHost
else:
    DeskHost = MainWindowHost = object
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

log = logging.getLogger("dancesport.gui.player")


# Shortest gap between two loads handed to the media backend. Below this a fast
# ⏭ burst is coalesced to its last target — long enough to spare Windows Media
# Foundation a teardown per keypress, short enough that a single press still
# feels immediate.
LOAD_MIN_GAP_MS = 250.0

# A play held back by a question in front of play() sets one of these while
# it waits (player.window.main_audio, player.window.main_quiet_volume).
PLAY_QUESTION_FLAGS = ("_headset_asking", "_headset_dialog",
                       "_quiet_asking", "_quiet_dialog")


class TrackLoadMixin(DeskHost):
    """Loading a title, the ↩ resume marks, the mini player and the failover."""

    def _keep_repaired(self, path, copy: Path) -> None:
        """🔧 The title plays from `copy` this session. The first time, the
        window says which file is damaged: the copy only papers over it, and
        goes when unused for a week (mp3_repair.prune_copies)."""
        if str(path) in self._playback.repaired:
            return
        self._playback.repaired[str(path)] = copy
        show_toast(self.win, i18n.t("🔧 “%s” is damaged and plays from a repaired copy — "
                                "replace the file at its source.") % Path(path).stem,
                   WARN_TOAST_MS)

    def _play_or_stop(self, path: Path | None, start: bool = True):
        """Play the given path, or stop if path is None.

        start=False cues the track (loads the source + shows it on the card) but
        leaves it stopped, so the user presses ⏯ to begin — used for drag-drop
        onto the player, which must not auto-start playback.

        Loads are rate-limited (see _LOAD_MIN_GAP_MS): a single press still hits
        the backend immediately, but hammering ⏭ only moves the target and one
        load follows when the burst settles. Stopping is never delayed.
        """
        if not self.player:
            return
        self._remember_card(path)
        gap_left = LOAD_MIN_GAP_MS - 1000.0 * (time.monotonic() - self.last_load_at)
        if path is not None and gap_left > 0:
            # A newer title supersedes one still waiting for its loudness:
            # that wait would otherwise start the old title when its level
            # lands, before this one loads.
            self.lufs_pending = None
            self.pending_load = (path, start)
            self.win.load_timer.start(int(gap_left))
            return
        self.pending_load = None
        self.win.load_timer.stop()
        self._load_track(path, start)

    def _flush_pending_load(self):
        """The skip burst is over — load whatever the last press landed on."""
        pending = self.pending_load
        self.pending_load = None
        if pending is not None:
            self._load_track(*pending)

    def _load_track(self, path: Path | None, start: bool = True):
        """The real work of `_play_or_stop` — everything that touches the media
        backend. Only ever entered through the rate limit above."""
        if not self.player:
            return
        if path is not None and start:
            # 🔬 Before anything is loaded, not when the music is already playing:
            # a show must not hear the machine at work under its first note.
            self.win._stop_background_analysis()
        self.last_load_at = time.monotonic()
        t0 = time.perf_counter()
        self._playback.token += 1
        self.cued = path is not None and not start   # ⏯ starts it (_start_cued)
        if path != self._playback.path:
            if self.play_panel.pd_editing():
                # A new title cancels hand-marking — otherwise its highlight stop
                # would stay suspended on a track nobody is editing any more.
                self.play_panel.set_pd_edit(False)
            # Also after ✔ Done: the check by ear is the edited title's alone.
            self._pd_verify_stop = False
        # ↩ before the stop takes the position away
        self._remember_stop_point(path if start else None)
        # Before the stop: the wall hears the stop as it happens.
        self._playback.paused_unload = (
            path is None
            and self.player.playbackState() == QMediaPlayer.PlaybackState.PausedState)
        self.player.stop()
        self._stop_play_timer()
        self._crossfade_takes(path)   # 🔀 its incoming title, or the end of it
        if path is not None and self._await_loudness(path, start):
            return      # …re-enters here the moment the level is known
        if path is None:
            self._unload_track(self.player)
        else:
            ent = self._adopt_track(path)
            if self._playback.dance == Dance.PD and self._pd_highlight()[0]:
                self._ensure_pd_highlights(path)
            self._ensure_silences(path)   # arm the 🔇 stillness skip
            self._arm_fade_in(path)
            self.win._mix.load_gain(self._title_gain(path))
            self._apply_volume()
            url = self._source_url(path)
            if self.player.source() != url:
                self._set_deck_source(url)
            else:
                self._seek_preloaded()
            pitched = self._pitch_before_play(ent, start)
            # 🐂 A Paso Doble may be held back a few seconds after the dance is
            # called, so the couples stand before the first bar. Everything up
            # to here has happened — the file is open, pitched and levelled;
            # only the play() waits.
            hold = self._pd_start_hold() if start else 0.0
            # 🎶 A background pad still heard fades out first, unless
            # ⚙ Settings ▸ 🎛 Cartwall lets the title start over it...
            bed = self._bed_first_ms() if start and not hold else 0
            # ⏳ ...and the other way round: the dance is called into silence
            # and the music follows the voice. Asked BEFORE the play(), because
            # that is the play() it holds back. Over a bed that is still up the
            # call waits for the dip too (`_release_after_bed`): spoken now, it
            # would run over the bed, the music the hall was not to hear.
            waiting = bool(start and not hold and not bed
                           and self._announce_start_first(ent))
            if waiting:
                self._hold_bed_for_call()
            if start and not hold and not waiting and not bed:
                self.player.play()
            if self._big_player:
                # Qt may drop a rate set while the player was idle — re-assert.
                # Free when the early set stuck: apply_tempo skips a no-op.
                self._big_player.apply_tempo()
            if start and not hold and not waiting and not bed:
                self._fade_timer.start()
                # After play(): the announcement ducks what is running, so the
                # music has to be on its way already.
                self._maybe_announce_start(ent)
            self.win.now_playing.setText(
                (f"▶\ufe0f  {path.stem[:80]}") if start else (i18n.t("⏸  cued: %s") % path.stem[:74]))
            self._show_big_now(path, ent, start, pitched)
            self._sync_big_player_limit()
            self._refresh_next_up()
            self._show_preview(path)
            self._arm_start(path, start, hold, waiting, bed, ent)
            # ⏱ What the GUI thread spent before the backend took over. The
            # matching "media ready" line comes from _on_media_status, so a slow
            # start can be blamed on us or on the decoder without guessing.
            self._playback.play_t0 = t0
            self._playback.ready_logged = False
            log.debug("⏱ %s requested\n"
                     "file: %s\n"
                     "blocking: %.0f ms", "Play" if start else "Cue", path.name,
                     1000 * (time.perf_counter() - t0))
        if getattr(self.win, "cart_voices", None) is not None:
            # 🎶 A cue or an unload changes no playback state, so the wall
            # would not hear that a Paso Doble now waits for ⏯, or no longer
            # does (see _cart_follow_deck).
            self.win._cart_follow_deck(None)
        self.preview_src = None

    def _unload_track(self, player):
        """Nothing on the deck: drop the source and every display of a title."""
        # Clear the source too: the Windows (WMF) backend keeps the file open
        # otherwise, and a stale source can wedge the NEXT load.
        player.setSource(QUrl())
        self.win.now_playing.setText("No song selected")
        if self._big_player:
            self._big_player.set_now("")
            self._big_player.set_artwork(None)
            self._big_player.set_waveform_track(None)
            self._big_player.set_current_dance(None)
        self._playback.dance = ""
        self._playback.path = None
        self.play_panel.set_pd_loaded(False)
        self._sync_celebrate_btn()
        self.played_marked = False
        self._playback.offset_ms = 0
        self._playback.start_ms = 0
        self._playback.tempo_shift_secs = 0.0
        self._playback.tempo_marks = []
        self._playback.runs_to_end = False
        self._sync_dance_len()        # 🏆 the panel's length: the picked row's again
        self.win._sync_taskbar_title()    # 🪟 nothing loaded → the window's name
        if self.win.preview:
            self.win.preview.hide()

    def _adopt_track(self, path):
        """`path` becomes the deck's title; returns its library entry."""
        # 🕘 What is on the deck right now becomes the last played — but
        # only when something else really takes over: a restart of the same
        # file must not make a title its own predecessor.
        if self._playback.path is not None and self._playback.path != path:
            self._playback.cut_back_db = 0.0    # its own cut again
            self.last_played = (
                dance_name(self._playback.dance, self._playback.dance),
                self._playback.path.stem)
        self._between.round_start = None   # a song starts — round-end resume done
        if path != self._playback.closing:
            self._playback.closing = None   # 🌙 another title took over
        ent = self.win._resolve_entry(str(path))
        # warmup_code, not .dance: a social title (Discofox, Salsa, …) has
        # no competition code, and with an empty dance it was never
        # announced and showed a blank dance on the card.
        # 🐂 The row it was started from names it first: a grid slot keeps its
        # dance whatever the title is tagged, and a path the library does not
        # hold verbatim (a Mac copy) comes back named by its file name alone —
        # a Paso Doble row then played no Paso Doble, and the stop never ran.
        # 🌙 The closing song is no dance: no call, no length, no Paso stop.
        self._playback.dance = "" if self._playback.closing is not None else (
            self.win._row_dance(path) or (
                (planner.generate.warmup.warmup_code(ent) or "")
                if ent is not None else ""))
        self._playback.path = path
        self.play_panel.set_pd_loaded(self._playback.dance == Dance.PD)   # 🎯 ✖ ✏️
        self._sync_celebrate_btn()
        self.played_marked = False   # fresh track — re-arm the 10 s rule
        self._playback.offset_ms = 0      # …and no silence skipped on it yet
        self._playback.tempo_shift_secs = 0.0
        self._playback.tempo_marks = []
        self._playback.runs_to_end = False
        self._playback.called_in_pause = self._between.take_lead_in()
        self._playback.called_at_start = False
        self._sync_dance_len()        # 🏆 this dance's own length, where it has one
        # ↩ Seeking here would be thrown away — the media is not open yet.
        # `_on_media_status` performs it the moment it is.
        self.resume_seek_ms = self._start_seek_for(path)
        self._playback.pre_roll_ms = self._pre_roll_ms_for(path)   # ⏩ …or this
        self.win._refresh_resume_marks(path)   # the row badges follow the deck
        # 🪟 The taskbar caption names the title, and a new one has to reach
        # it here: the state change alone does not fire between two songs
        # of a heat, and the caption would keep naming the previous one.
        self.win._sync_taskbar_title()
        return ent

    def _pitch_before_play(self, ent, start):
        """Takt, fader and TSO pitch into the stopped track; True once pitched."""
        # Everything that moves the playback RATE happens here, while the
        # track is still stopped: a rate change makes the backend re-init
        # its resampler, and doing that after play() is a hole you hear at
        # the top of every title. Set into silence and there is nothing to
        # cut. The takt is needed first — TSO pitches against it.
        pitched = False
        if self._big_player:
            self._big_player.set_takt(
                (pitch_takt(ent, self._playback.dance)
                 if ent is not None else 0) or None)
            self._big_player.set_current_dance(self._playback.dance or None)
            self._big_player.on_new_track()   # zero the fader if armed…
            self._big_player.apply_tempo()    # …then push the resulting rate
            # 🛋 first, and TSO only where its button is on show: the party list
            # replaces it with 🛋, and a title raised to the round's mean
            # (T42 → T43) is what gemütlich is there to prevent.
            if (start and self._big_player.gemuetlich_applies()
                    and self.win._is_playing_mode()):
                pitched = self._hold_gemuetlich(auto=True)
            elif start and self._big_player.tso_applies() and self.win._is_playing_mode():
                pitched = self._equalize_heat_tempo(auto=True)
        return pitched

    def _show_big_now(self, path, ent, start, pitched):
        """The big player's now line, cover, waveform and gain for `path`."""
        if self._big_player:
            meas = (float(getattr(getattr(ent, "features", None), "bpm", 0) or 0)
                    if ent is not None else 0.0)
            bits = [b for b in (
                terms.DANCE_SHORT.get(self._playback.dance, self._playback.dance),
                f"T{ent.bpm}" if ent is not None and getattr(ent, "bpm", 0) else "",
                f"🥁 {meas:.0f} bpm" if meas > 0 else "",
            ) if b]
            self._big_player.set_now(path.stem, "  ·  ".join(bits))
            self._big_player.set_artwork(path, self.win._playing_m3u())
            self._big_player.set_waveform_track(path)
            self._big_player.set_gain(self.win._mix.heard_gain())
            # Second try for the TSO pitch: the deck only knows which row is
            # playing once it has told us, so on some paths the early one
            # above found nothing to pitch against. Costs a gap — but a
            # wrongly pitched heat costs more.
            if (not pitched and start and self.win._is_playing_mode()):
                if self._big_player.gemuetlich_applies():
                    self._hold_gemuetlich(auto=True)
                elif self._big_player.tso_applies():
                    self._equalize_heat_tempo(auto=True)

    def _bed_first_ms(self) -> int:
        """🎶 How long a starting title waits for a background pad to fade
        out: the rest of its dip by default, nothing when ⚙ Settings ▸
        🎛 Cartwall lets the two overlap. A wait starts the dip right away."""
        voices = getattr(self.win, "cart_voices", None)
        if voices is None or pc.background_overlaps(self.win._settings):
            return 0
        ms = voices.background_down_in_ms()
        if ms > 0:
            self._playback.bed_wait = self._playback.token
            voices.set_music_playing(True, reason="bed fading out for a title")
        return ms

    def _hold_bed_for_call(self):
        """⏳ The deck is stopped while the dance is called, which would bring a
        background pad up for exactly that long: the hall gets the call into
        silence, then the music. Held down like a bed that is still dipping;
        `_release_after_call` lets go. A cartwall that lets the title start over
        the bed lets the call run over it too."""
        voices = getattr(self.win, "cart_voices", None)
        if voices is None or pc.background_overlaps(self.win._settings):
            return
        self._playback.bed_wait = self._playback.token
        voices.set_music_playing(True, reason="dance call")

    def _release_after_bed(self, token: int, path: Path, ent):
        """The bed is down: start the title, named over its first bars as
        ever. A stop or the next title meanwhile hands the bed back to the
        wall instead — nothing else would ever bring it up again."""
        if self._playback.bed_wait == token:
            self._playback.bed_wait = None
        if token != self._playback.token:
            self.win._cart_follow_deck(None)
            return
        if not (self._is_player_stopped() or self._is_player_running()):
            self._release_held_start(token, path)
            return   # ⏯ twice in the wait, on and paused: no call into the pause
        if self._announce_start_first(ent):
            # The bed is down: the dance is called into the silence, and the
            # bed stays down until the voice is through.
            self._hold_bed_for_call()
            self._wait_for_announcement(path)
            return
        self._release_held_start(token, path)
        self._maybe_announce_start(ent)

    def _arm_start(self, path, start, hold, waiting, bed=0, ent=None):
        """🐂 The PD hold, ⏳ the wait for the call, 🎶 the wait for the bed,
        or the load watchdog."""
        if start and hold:
            # …the wait counts down on the left panel, speaks the call if
            # the announcement is on, and starts the music (with its own
            # watchdog) when it is over.
            self._hold_pd_start(hold, path)
        elif start and waiting:
            # …and this one waits for the voice that has just started,
            # silently: the hall is listening to the call.
            self._wait_for_announcement(path)
        elif start and bed:
            # …and this one for the background pad to be down: the title
            # starts into silence, not over the tail of the bed.
            token = self._playback.token
            QTimer.singleShot(bed, self.win,
                              lambda: self._release_after_bed(token, path, ent))
        elif start:
            # Watchdog: if the backend silently hangs in Loading/Stalled (it
            # happens on rapid source switches), retry the load once, then give
            # up cleanly instead of showing a forever-"playing" dead player.
            # Tied to the window: it goes when the window does.
            token = self._playback.token
            QTimer.singleShot(2000, self.win, lambda: self._check_playback(token, path))

    def _check_playback(self, token: int, path: Path, retried: bool = False):
        """Watchdog for `_play_or_stop`: verify playback really started; one
        retry, then a clean stop + status message. Stale tokens no-op."""
        if not self.player or token != self._playback.token:
            return
        if any(vars(self).get(flag) for flag in PLAY_QUESTION_FLAGS):
            # A play held for the 🎧 headset or the 🔈 quiet-volume question is
            # waiting, not stuck: reloading it would only issue a second play()
            # into the question, and giving it up skips the title.
            QTimer.singleShot(2000, self.win, lambda: self._check_playback(token, path, retried))
            return
        if self.player.playbackState() != QMediaPlayer.PlaybackState.StoppedState:
            return   # playing — or deliberately paused by the user
        status = self.player.mediaStatus()
        if status in (QMediaPlayer.MediaStatus.EndOfMedia,
                      QMediaPlayer.MediaStatus.NoMedia):
            return   # finished or stopped meanwhile — nothing to rescue
        if not retried:
            log.warning("🔁 Playback stuck (status %s) — reloading\n"
                        "file: %s", status, path)
            self.player.stop()
            self.player.setSource(QUrl())
            # ↩⏩ A start seek the media already took is lost with the reload:
            # arm it again, and take back the ground it booked as skipped.
            if self.resume_seek_ms is None and self._playback.offset_ms > 0:
                self.resume_seek_ms = self._playback.offset_ms
                self._playback.offset_ms = 0
            self._set_deck_source(self._source_url(path))
            self.player.play()
            QTimer.singleShot(2500, self.win, lambda: self._check_playback(token, path, True))
            return
        log.error("🔇 Playback did not start (status %s)\nfile: %s", status, path)
        self._playback_failed(path, i18n.t("did not start"),
                              i18n.t("⚠ Could not play: %s") % path.name)

    def _reset_playback_ui(self, message: str):
        """Stop the player and put every play button / the status line back to
        idle — shared by the playback-error handler and the watchdog."""
        self._playback.token += 1
        self._stop_play_timer()
        if self.player:
            self.player.stop()
            self.player.setSource(QUrl())
        for t in self.win._deckset.all_tables:
            t.on_playback_stopped()
        self.win._reset_aux_play_markers()
        if self.win.preview:
            self.win.preview.hide()
        self.win.now_playing.setText("No song selected")
        if self._big_player:
            self._big_player.set_now("")
        self.win.statusBar().showMessage(message, 8000)

    def _set_deck_source(self, url: QUrl):
        """Hand `url` to the deck. Errors the backend queued before it belong
        to the source it replaces, and would fail this one for nothing: the
        timer is posted first, so it runs after all of them and before
        anything about the new source."""
        player = self.player
        if player is None:
            return
        QTimer.singleShot(0, self.win, lambda t=self._playback.token:
                          self._end_stale_errors(t))
        player.setSource(settled(url))
        self._playback.stale_error_token = self._playback.token

    def _end_stale_errors(self, token: int):
        """Every error queued before the load's setSource has been seen."""
        if self._playback.stale_error_token == token:
            self._playback.stale_error_token = None

    def _on_player_error(self, _error, error_string: str):
        """A decode/backend failure used to leave the UI 'playing' silently —
        surface it and reset, so a broken file never looks like a stuck app."""
        if self._playback.stale_error_token is not None:
            # Raised for the previous title: the source now names the next
            # one, which would be marked failed and skipped for nothing.
            log.info("🔇 Previous title's playback error ignored\n"
                     "error: %s", error_string or "unknown")
            return
        src = self.player.source().toLocalFile() if self.player else ""
        log.error("🔇 Playback error\n"
                  "error: %s\n"
                  "file: %s", error_string or "unknown", src)
        reason = error_string or i18n.t("unknown error")
        if self._pending_failover(src, reason):
            return
        # The backend may have opened a repaired copy or the file on another
        # drive; the rows and the "would not play" mark know the stored path (3.B).
        row_path = self._playback.path
        booked = (row_path if row_path is not None and src
                  and self._source_url(row_path).toLocalFile() == src
                  else Path(src) if src else None)
        self._playback_failed(booked, reason,
                              i18n.t("⚠ Playback failed: %s") % reason)
        # A row checks for its file only when it is filled: one deleted or
        # renamed since then still looks fine. Repaint its rows (→ red ❗) and
        # say so where it is seen — the status line alone went unnoticed.
        if booked is not None and not Path(src).exists():
            for t in self.win._deckset.all_tables:
                t.refresh_paths([booked])
            show_toast(self.win, i18n.t("⚠ File not found on disk:\n%s") % Path(src),
                       WARN_TOAST_MS, error=True)

    def _playback_failed(self, path: Path | None, reason: str, message: str):
        """A title would not play: remember it, put the UI back to idle and,
        when the evening runs by itself, start the next title instead of
        leaving the floor without music. Returns that next title, or None.

        It is looked up BEFORE the reset — afterwards no table remembers
        which row was playing."""
        if path is not None:
            self._playback.failed[str(path)] = reason
        if self._another_title_waits(path):
            # ⏭ was pressed again before the error came: the title chosen then
            # is about to load, and the failover would pass it by. The broken
            # file goes: chosen once more, it has to be opened to fail again.
            if self.player:
                self.player.setSource(QUrl())
            for t in self.win._deckset.all_tables:
                t.refresh_issue_marks()
            log.warning("⏭ A title passed by would not play\n"
                        "failed: %s", path.name if path is not None else "-")
            return None
        nxt = self._failover_target() if path is not None else None
        self._reset_playback_ui(message)
        if path is None:
            return None
        for t in self.win._deckset.all_tables:
            t.refresh_issue_marks()      # → its rows turn red, reason in the tooltip
        if path == self._playback.closing:
            # 🌙 It would have cued the next title at its end: do it now, once
            # the backend's error signal has returned.
            self._playback.closing = None
            QTimer.singleShot(0, self.win, self._cue_next_song)
        if nxt is None:
            return None
        self._crossfade_hands_on(path, nxt[2])   # 🔀 no hard cut of the tail
        log.warning("⏭ Skipped a title that would not play\n"
                    "failed: %s\n"
                    "next: %s", path.name, Path(nxt[2]).name)
        show_toast(self.win, i18n.t("⚠ “%s” would not play — skipped to the next title.")
                    % path.stem, error=True)
        # Not from inside the backend's own error signal: start it once that
        # has returned.
        QTimer.singleShot(0, lambda: self._hand_to(nxt))
        return nxt

    def _another_title_waits(self, path: Path | None) -> bool:
        """Whether a title other than `path` is about to load: held back by the
        rate limit or by its loudness."""
        waiting = None
        if self.pending_load is not None:
            waiting = self.pending_load[0]
        elif self.lufs_token == self._playback.token:   # no stop since
            waiting = self.lufs_pending
        return waiting is not None and waiting != path

    def _hand_to(self, nxt):
        """Start the failover's title, and note its load while it waits."""
        self.win._start_failover(nxt)
        self.failover_load = self.pending_load

    def _pending_failover(self, src: str, reason: str) -> bool:
        """The pause opened the next title ahead and that file would not
        play. No row plays any more, so the ordinary failover finds nothing
        to hand over from and the reset would end the pause in silence —
        instead the pause runs on into the title it hands over to.
        False when the error is not the preload's, or nothing follows."""
        pending = self._between.pending
        if pending is None or not src or self._looping() or self.player is None:
            return False
        t, nrow, npath = pending
        if self._source_url(Path(npath)).toLocalFile() != src:
            return False
        self._playback.failed[str(npath)] = reason
        nxt = self._failover_from(t, nrow)
        if nxt is None:
            return False     # the round ends here: a stop, as after its last title
        fpath = nxt[2]
        for table in self.win._deckset.all_tables:
            table.refresh_issue_marks()      # → its rows turn red
        log.warning("⏭ The next title would not play — the pause runs on to the one after\n"
                    "failed: %s\n"
                    "next: %s", Path(npath).name, Path(fpath).name)
        show_toast(self.win, i18n.t("⚠ “%s” would not play — skipped to the next title.")
                   % Path(npath).stem, error=True)
        self._between.retarget(nxt)
        # The broken file may still have errors queued: not the new one's.
        self._set_deck_source(self._source_url(fpath))
        self._await_loudness(Path(fpath), False)
        return True

    def _show_preview(self, path: Path):
        """Pop the UltraMixer-style mini player under the row whose ▶ was clicked.
        Skipped when disabled in ⚙ Settings, in Playing mode (the big player
        already shows everything) or when playback didn't start from a deck
        (e.g. the Similar-Tracks dialog — its own window covers the decks)."""
        if (not self.win.preview or not setting(self.win._settings, "preview_player")
                or self.win._is_playing_mode()):
            return
        src = self.preview_src
        if src is None or src.current_play_row < 0:
            # Playback isn't anchored to a deck row (Similar-Tracks dialog, library
            # pane…). The overlay's slider stays wired to the shared player, so a
            # leftover overlay would keep ticking on the new track while its title
            # is frozen on the old one — hide it instead of leaving it stale.
            # One that already names this title isn't stale: the library pane
            # opens it itself, before a rate-limited load has caught up.
            if (self.win.preview.isVisible()
                    and self.win.preview.title() != path.stem):
                self.win.preview.hide()
            return
        self.win.preview.show_for(src, src.current_play_row, path.stem)

    def _sync_preview_to_playback(self):
        """Pop the overlay for the song that's already playing — used when the
        preview player gets re-enabled in ⚙ Settings mid-playback."""
        if (not self.win.preview or not setting(self.win._settings, "preview_player")
                or self.win._is_playing_mode()
                or not self.player
                or self.player.playbackState()
                != QMediaPlayer.PlaybackState.PlayingState):
            return
        for t in self.win._deckset.all_tables:
            row = t.current_play_row
            if 0 <= row < len(t.row_meta) and t.row_meta[row]:
                entry = t.row_meta[row].entry
                if entry is not None:
                    self.win.preview.show_for(t, row, entry.path.stem)
                return

    def _start_seek_for(self, path: Path) -> int | None:
        """↩ Where this load picks `path` up: the spot ⏯ was told to start a
        cued title at (spent here, once), else its time marker."""
        spot, self._playback.spot_ms = self._playback.spot_ms, None
        start = spot if spot is not None else self.win._resume_mark_for(path)
        self._playback.start_ms = start or 0
        return start

    def _pre_roll_ms_for(self, path: Path) -> int:
        """⏩ How far into `path` the big player starts it, or 0. A ↩ mark
        wins, a title a 🔀 crossfade brings in is running already, and the
        floating overlay's pre-listen starts at the top."""
        xf = self._between.xfade
        if (self.resume_seek_ms is not None or not self.win._is_playing_mode()
                or (xf.fading and path == xf.incoming)):
            return 0
        return 1000 * pre_roll_secs(self.win._settings)

    def _on_back_to_start(self):
        """⏮ 0:00 on the card: the title starts over, so the ↩ mark of where
        it stopped before goes — the next load would pick it up there again.
        A pick-up still waiting for the media would undo the rewind, too, and
        the ground it skipped is played now — the ⏳ cut counts it again. A
        🥇 final's title playing on starts over too: cut at its length again."""
        self._playback.celebrate = None
        self._playback.celebrate_at_ms = None
        self.resume_seek_ms = None
        self.win._clear_resume(self._playback.path)
        self._playback.offset_ms = 0
        self._playback.start_ms = 0
        self._playback.tempo_shift_secs = 0.0
        self._playback.tempo_marks = []
        self._playback.runs_to_end = False
        self._playback.pre_roll_ms = 0
        self._sync_big_player_limit()

    def _remember_stop_point(self, starting: Path | None = None):
        """Note where the running title stands, just before it is stopped
        for the title `starting` (None: nothing starts by itself now).

        Only while it really is on the player: `_load_track` is re-entered once
        a track's loudness is known, and by then the deck is stopped and
        position() reads 0 — recording that would wipe the mark instead of
        setting it.
        """
        if not self.win.remember_pos() or self.player is None:
            return
        if not self.win._is_playing_mode():
            # Only the big player keeps a place. The floating overlay is for a
            # quick listen while planning — every row tried there would leave a
            # badge behind, and none of them is a title anyone comes back to.
            return
        path = self._playback.path
        if path is None:
            return
        if self._celebrating():
            # 🥇 A final's title playing on is past its cut, so it has been
            # heard: picked up there, its length would count from that point
            # on and run past the file's end — the card spanned all of it.
            self.win._clear_resume(path)
            return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.StoppedState:
            return
        if self.resume_seek_ms is not None:
            # The pick-up seek has not run yet (the media is still opening), so
            # position() reads 0 - noting that would wipe the mark we came in
            # with. The title never moved off it: the mark stands.
            return
        if path == starting:
            # The same file again: the list's second copy of the title. A mark
            # belongs to the file, so the load now under way would pick this
            # one up and start the second copy in the middle, unasked.
            return
        self.win._note_resume(path, self.player.position(), self.player.duration())

    def _note_on_air(self):
        """Say on disk which title is playing on which row — once a title, in
        the background (NOTE). A crash leaves the note behind for the next
        start (_offer_crash_resume); every stop takes it away (_drop_on_air)."""
        table, row = self.win._playing_row()
        if table is None or self._playback.path is None:
            return
        on_air = (self.win._deckset.all_tables.index(table), row, str(self._playback.path))
        if on_air == self._playback.on_air:
            return
        self._playback.on_air = on_air
        NOTE.write(dict(zip(("table", "row", "path"), on_air, strict=True)))

    def _drop_on_air(self):
        """The title stopped on purpose: there is nothing to pick up."""
        if self._playback.on_air is not None:
            self._playback.on_air = None
            NOTE.remove()

    def _resume_on_air(self, table, row: int, path: Path):
        """Cue `path` on its row in Playing mode; ⏯ starts it."""
        self.win._set_play_mode(True)
        self._load_track(path, False)   # straight to the load, past the rate limit
        for t in self.win._deckset.all_tables:
            if t is not table and t.current_play_row >= 0:
                t.on_playback_stopped()
        table.cue_row(row)

    def _failover_target(self):
        """The title a failed one hands over to, when Playing mode runs with
        ⏭ auto-advance. None where `_failover_from` finds none, and under 🔁,
        which would only hand the title to itself.
        None too for a title only cued: the deck was waiting for ⏯, and no
        music may start before it."""
        if (self.cued or not self.win._is_playing_mode() or self._looping()
                or not self._playing_advance()):
            return None
        nxt = self._next_song_to_advance()
        if nxt is None:
            return None
        t = nxt[0]
        return self._failover_from(t, t.current_play_row)

    def _failover_from(self, t, row: int):
        """What follows a broken title at `row`: the next one of its round.
        None at the end of a round (the operator starts the next round, as
        after a title that ends normally). A list that has run out starts
        again where it would after a title that plays, unless every title of
        it is broken: that would go round in silence for ever."""
        nrow, npath = t.next_song_row(row, +1)
        if npath is not None:
            return (t, nrow, npath) if t.row_meta.same_round(row, nrow) else None
        return None if self._all_broken(t) else self._list_starts_again(t)

    def _all_broken(self, t) -> bool:
        """Whether no title of the list is left that has not failed."""
        row, path = t.next_song_row(-1, +1)
        while path is not None:
            if str(path) not in self._playback.failed:
                return False
            row, path = t.next_song_row(row, +1)
        return True

    def _source_url(self, path) -> QUrl:
        """What the backend opens for a title: its file, else the same path
        on another drive (the stick came back as G:) or 🧭's copy. Everything
        else — the row, the caches, the saved list — keeps the stored path.
        A title the backend misread opens as its repaired copy.
        A network line from someone else's playlist that found no local copy
        opens nothing (an empty URL): the raw path would make the backend open
        an SMB session for it."""
        found = resolve_file(path, self.win._settings)
        if found is None and is_network_path(path) \
                and not is_own_share(path, self.win._settings):
            return QUrl()
        copy = self._playback.repaired.get(str(path))
        if copy is None and found is not None:
            # A copy an earlier session made: use it from the first load, instead
            # of letting the original end at once and repairing it again.
            copy = cached_copy(found)
            if copy is not None:
                self._keep_repaired(path, copy)
        return QUrl.fromLocalFile(str(copy or found or path))


class TrackLoadWindowMixin(MainWindowHost):
    """Loading's window half: the row on air across the decks, ↩ resume marks and the crash resume."""

    def _clear_resume(self, path: Path | None):
        """Forget where `path` stood — it has just been heard to the end."""
        if path is not None and self.resume.clear(path):
            self._refresh_resume_marks(path)

    def _crash_answered(self, yes: bool, table, row: int, path: Path, evening):
        if yes:
            self._acting_desk()._resume_on_air(table, row, path)
        if evening is not None:
            self._evening_answered(evening, yes)

    def _disable_preview(self):
        """⚙ menu on the overlay: turn the preview player off and persist it."""
        self._settings["preview_player"] = False
        save_settings(self._settings)
        if self.preview:
            self.preview.hide()
        cue = self._cue_player()
        if cue is not None:
            cue.view.hide()   # the pre-listen plays on, without its mini player
        self.statusBar().showMessage(
            "Preview player disabled — re-enable it in ⚙ Settings.")

    def _note_resume(self, path: Path, pos_ms: int, dur_ms: int):
        """Keep (or drop) the mark for `path` at `pos_ms` (ResumeMarks.note
        decides which) and repaint the badges."""
        self.resume.note(path, pos_ms, dur_ms)
        self._refresh_resume_marks(path)

    def _offer_crash_resume(self):
        """The last run did not end while a title was on air: ask whether to
        cue it again on its row, from its start. Not modal — the library scan
        goes on behind the question.

        ▶ The titles the evening had played (ResumeSessionMixin) come in the
        same question; with no title on air, after a restart or a crash
        between titles, they are asked about on their own."""
        note = ON_AIR.read()
        ON_AIR.remove()
        hit = self._on_air_row(note) if isinstance(note, dict) else None
        evening = self._evening_to_offer()
        if hit is None:
            if evening is not None:
                self._offer_evening(evening)
            return
        table, row, path = hit
        log.warning("🆘 The last run ended while a title was playing\n"
                    "file: %s", path)
        text = i18n.t("The last session ended while “%s” was playing.\n\n"
                      "Cue it again?") % path.stem
        if evening is not None and evening.played:
            text += "\n" + i18n.t("The %d titles played this evening grey out again.") % (
                len(evening.played))
        if evening is not None and evening.stop_at:
            text += "\n" + i18n.t("The music stops at %s again.") % (
                evening.stop_at.strftime("%H:%M"))
        box = QMessageBox(
            QMessageBox.Icon.Question, i18n.t("Pick up after a crash?"), text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, self)
        box.buttonClicked.connect(
            lambda b: self._crash_answered(
                box.standardButton(b) == QMessageBox.StandardButton.Yes,
                table, row, path, evening))
        box.open()

    def _on_air_row(self, note) -> tuple | None:
        """(table, row, path) of the note's title, or None when its deck no
        longer holds it. A row that moved is found by its file."""
        try:
            table = self._deckset.all_tables[int(note["table"])]
            row, path = int(note["row"]), Path(note["path"])
        except (TypeError, KeyError, ValueError, IndexError, OverflowError):
            return None   # OverflowError: an Infinity, which parses as JSON
        rows = [r for r, m in table.row_meta.numbered()
                if str(getattr(m.entry, "path", "")) == str(path)]
        if not rows:
            return None
        return table, (row if row in rows else rows[0]), path

    def _refresh_resume_marks(self, path: Path | None = None):
        """Repaint the ↩ badges on the deck rows.

        Only the rows carry a mark: the seek bar would draw its tick exactly
        where the playhead already stands, since a picked-up title starts there.

        `path` only says which title moved — every deck gets the whole dict and
        repaints the rows whose badge actually changed.
        """
        for t in self._deckset.all_tables:
            t.set_resume_marks(self.resume.at)

    # ── 🆘 Picking up after a crash ───────────────────────────────────────────

    def _resume_mark_for(self, path: Path) -> int | None:
        """Where `path` should be picked up again, or None.

        Only the big player spends a mark. The floating overlay is a pre-listen
        — a title tried there starts at its top and keeps the place it holds in
        the big player, so hearing a snippet while planning never costs the spot
        the set was actually left at.
        """
        if not self.remember_pos() or not self._is_playing_mode():
            return None
        return self.resume.get(path)

    def _row_dance(self, path) -> str:
        """The dance of the deck row playing `path`, or "" — no row is marked,
        or the marked one still holds the title before (a drop onto the card
        cues without marking one)."""
        table, row = self._playing_row()
        meta = table.row_meta.at(row) if table is not None else None
        if meta is None or meta.path_str != str(path):
            return ""
        return meta.dance

    def _set_remember_pos(self, on: bool):
        """The ↩ switch moved. Switching it off drops every mark: a tick left
        on a bar by a switch that is now off is a promise nothing will keep."""
        if not on and self.resume.clear_all():
            self._refresh_resume_marks()

    def _start_failover(self, nxt):
        """Start the title a failed one handed over to, if it is still there."""
        nxt = live_target(nxt)
        if nxt is None:
            return
        t, nrow, npath = nxt
        self._clear_resume(npath)   # ↩ nobody to ask: from the top, like an advance
        t.on_play_click(nrow, npath)
        t.scroll_row_into_play_view(nrow)

    def remember_pos(self) -> bool:
        """Whether the ↩ switch on the Playing panel is on."""
        return bool(setting(self._settings, "remember_pos"))

    def deck_path(self) -> Path | None:
        """The title the player is on, or about to load: a load held back by
        the rate limit or by the loudness wait already counts. A preview
        window asks before it stops the shared player."""
        desk = self._acting_desk()
        if desk.pending_load is not None:
            return desk.pending_load[0]
        if desk.lufs_pending is not None:
            return desk.lufs_pending
        return desk._playback.path

    def deck_sounding(self) -> Path | None:
        """`deck_path`, but None once that title has ended or was stopped: the
        path stays on the card then, while the player let go of the file."""
        desk = self._acting_desk()
        if desk.pending_load is None and desk.lufs_pending is None:
            over = (QMediaPlayer.MediaStatus.NoMedia, QMediaPlayer.MediaStatus.EndOfMedia,
                    QMediaPlayer.MediaStatus.InvalidMedia)
            if desk.player is None or desk.player.mediaStatus() in over:
                return None
        return self.deck_path()
