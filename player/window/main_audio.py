"""Levels: master volume, the ducks, loudness (LUFS) and silence skipping.

Split off player/window/main_player.py — everything that decides HOW LOUD the desk is and
where a track really starts, as a MainWindow mixin. The sound card itself (which
one, held or handed back, the OS's own sounds) is player/audio/audio_device.py.

A desk mixin (item 31): player.window.desk.Desk inherits AudioLevelMixin. The
output mix, the device, the cartwall, the library and the settings it reads on
`self.win`, which also parents its detection workers, its timers and its
headset question. AudioLevelWindowMixin keeps the levels, the duck reasons, the
mix ramp and the loudness gain on the window, under PlayerControlMixin.
"""
import html
import logging
import os
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import (
    Qt,
    QTimer,
)
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QMessageBox

from planner import i18n
from planner.dances import Dance
from planner.music.paths import resolve_file
from planner.settings_defaults import setting
from player.audio.headset_guard import (
    LOUD,
    WARN,
    HeadsetGuard,
    is_headset,
    lower_volume,
    safe_volume,
)
from player.audio.mix import (
    ANNOUNCE_DUCK,  # noqa: F401 — re-exported: the level arithmetic moved out
    DESK_DUCK,  # noqa: F401
    DUCK_DOWN_MS,  # noqa: F401
    DUCK_UP_MS,  # noqa: F401
    desk_duck_level,
    desk_duck_pct,
    desk_fade_ms,
    duck_ramp_ms,
    fade_in_secs,
    resume_fade_secs,
)
from player.audio.pending_work import PendingWork
from shared.audio.audio_probes import (  # auto-resolved
    HardEndWorker,
    LoudnessWorker,
    SilenceWorker,
    find_ffmpeg,
)
from shared.audio.playback import (
    CUT_TAKE_BACK_DB,
    TRUE_PEAK_CEILING,
    audible_played_secs,
    loudness_target,
)
from shared.stores import (  # auto-resolved
    save_settings,
)
from shared.widgets import show_toast

if TYPE_CHECKING:
    from gui.window.hosts import DeskHost, MainWindowHost
else:
    DeskHost = MainWindowHost = object

log = logging.getLogger("dancesport.gui.audio")

# 🔇 Only stretches at least this silent-long are skipped in playback. Only the
# edges of a track are skipped at all, so a musical break (a Paso Doble stop
# pose!) is safe by position; the probe's own 2 s minimum still catches a short
# silent intro like Ella Vos - Temporary (3.8 s). Only a tail gets below 2 s: the
# probe drops anything else that short.
SILENCE_SKIP_MIN = 1.5

# 📊 A title nobody measured yet: hold its start until its loudness is known,
# but never longer than this — a silent floor is worse than a levelled one.
# Past the cap the title starts anyway and the gain is ramped in on the fly
# (player.audio.mix decides how long that swell takes).
LUFS_WAIT_MS = 1000

# 🌅 Qt moves the player position only about every 100 ms (measured on 6.11:
# gaps of 49-151 ms), so the fade-in carries the heard time on by the clock in
# between - but no further than this, or a stalled player would have the
# level run ahead of the music.
HEARD_CARRY_SECS = 0.2


def probeRunning(worker) -> bool:
    """Whether a 🔇/📊 probe is still at work. A finished one deletes itself,
    which leaves the window's name for it pointing at nothing."""
    return worker is not None and shiboken6.isValid(worker) and worker.isRunning()


def pendingWork(host) -> PendingWork:
    """The window's PendingWork; made on first use for a host that never built one."""
    return vars(host).setdefault("pending", PendingWork())


def headsetOutputState(device, name: str, base: float) -> tuple[float, int | None]:
    """(system slider, form factor) for the 🎧 check of the output `name`.

    Off Windows the slider is read by a helper process (osascript, wpctl) with
    a 2 s timeout, on the GUI thread in front of every play() (3.C). There is no
    form factor there, and the slider only makes it quieter: speakers, or a
    fader at LOUD or below, get the same answer from HeadsetGuard whatever it
    says, so it is read only when it could matter. Windows reads the very
    device in-process, and its form factor tells what the name does not."""
    if sys.platform != "win32" and (base <= LOUD or not is_headset(name, None, 1.0)):
        return 1.0, None
    return device.music_output_state()


class AudioLevelMixin(DeskHost):
    """Master volume, ducking, loudness levelling and silence skipping."""

    def _apply_volume(self):
        """Push what the mix says each output should be at, right now."""
        if self.player and self.audio_out is not None:
            self.audio_out.setVolume(self.win._mix.deck())
        cue = self.win._cue_player()
        if cue is not None:
            cue.set_volume(self.win._mix.mini())
        if self.win.cart_voices is not None:
            self.win.cart_voices.set_level(self.win._mix.cartwall())
            self.win.cart_voices.set_bed_duck(self.win._mix.duck)

    def _set_desk_duck(self, on: bool):
        """🔉 The duck button on the player card / preview overlay: everything
        audible down and back. A factor of its own, so it survives a fade-out
        ramp or an announcement happening at the same time."""
        self.win._mix.set_desk_duck(on, desk_duck_level(self.win._settings))
        self._show_desk_duck()
        log.info("🔉 Desk duck %s\n"
                 "factor: %.2f", "on" if on else "off", self.win._mix.desk)

    def _lift_desk_duck(self):
        """🔉 A hand on a volume slider ends the duck or the mute: the slider
        shows what is heard, so where it is put is what is heard from then on.
        A pad's or an announcement's pull on the music is lifted the same way."""
        if self.win._mix.desk != 1.0 or self.win._mix.desk_muted:
            self._set_desk_duck(False)
        self.win._mix.lift_duck()
        self._apply_volume()
        self._show_pull()

    def _set_desk_mute(self, on: bool):
        """🔇 The duck button's third state: everything audible silent."""
        self.win._mix.set_desk_mute(on)
        self._show_desk_duck()
        log.info("🔇 Desk mute %s", "on" if on else "off")

    def _cycle_desk_duck(self):
        """🔉 A press on the duck button, wherever it sits: full → duck →
        muted → full. The 🎛 controller's and the desk keys' duck too."""
        if self.win._mix.desk_muted:
            self._set_desk_mute(False)
        elif self.win._mix.desk != 1.0:
            self._set_desk_mute(True)
        else:
            self._set_desk_duck(True)

    def _show_desk_duck(self):
        """Apply the desk factor and show its state on every duck button."""
        self._apply_volume()
        self.win._start_mix_ramp()
        ducked = self.win._mix.desk != 1.0
        muted = self.win._mix.desk_muted
        for w in (self._big_player, self.win.preview, self.win.presenter):
            if w is not None:
                w.set_ducked(ducked, muted)

    def apply_duck_level(self):
        """🔉 The duck level from ⚙ Settings: every duck button names it, and
        a duck that is on right now moves to it. One that is off stays off.
        🔈 And how fast a voice or a pad ducks the music, and lets it back."""
        self.win._mix.set_duck_ramps(*duck_ramp_ms(self.win._settings))
        self.win._mix.set_desk_fade(desk_fade_ms(self.win._settings))
        pct = desk_duck_pct(self.win._settings)
        for w in (self._big_player, self.win.preview, self.win.presenter):
            if w is not None:
                w.set_duck_level(pct)
        if self.win._mix.desk != 1.0 and not self.win._mix.desk_muted:
            self._set_desk_duck(True)

    def _step_volume_ramp(self):
        """One ramp step of the announcement duck, of a loudness gain that
        arrived after the title had already started, and of a fade-out or a
        fade-in between two play ticks."""
        fading = self._step_fade_out()
        fading_in = self._fade_in_level() and self._playback.fade_in_from is not None
        if self.win._mix.step_at(time.monotonic()) and self._big_player:
            self._big_player.set_gain(self.win._mix.heard_gain())   # the dB readout, once
        if self.win._mix.settled and not fading and not fading_in:
            self.win.ramp_timer.stop()
            self.win._mix.stepped_at = None
        self._apply_volume()
        self._show_pull()

    def _show_pull(self):
        """🎛 The sliders show what is heard: a pad that pulls the music down
        walks them down with it, and back up. An announcement pulls the music
        too, but only the pad moves the sliders. The master itself stays where
        it is."""
        for w in (self._big_player, self.win.preview):
            if w is not None:
                w.set_pull(self.win._mix.pad_pull)

    def _set_base_volume(self, v: float):
        """Volume slider (preview overlay or big player card) → user's base
        volume factor. Keeps the other slider in sync and persists the level.
        The card's dB follows too: how much of a boost is heard depends on it."""
        self.win._mix.set_base(v)
        guard = vars(self).get("_quiet_guard")   # 🔈 main_quiet_volume
        if guard is not None:
            guard.moved(self.win._mix.base)
        self._apply_volume()
        cue = self.win._cue_player()
        for mini in (self.win.preview, getattr(cue, "view", None)):
            if mini is not None:
                mini.set_volume_value(self.win._mix.base)
        if self._big_player:
            self._big_player.set_volume_value(self.win._mix.base)
            self._big_player.set_gain(self.win._mix.heard_gain())
        self.win.vol_save_timer.start()

    def _play_gate(self) -> bool:
        """⏯ In front of every play(): the 🎧 headset check first, then the 🔈
        quiet one (player.window.main_quiet_volume). True holds the play back."""
        return self._headset_play_gate() or self._quiet_play_gate()

    def _headset_play_gate(self) -> bool:
        """🎧 In front of every play(): True holds the play back. Nothing is
        started and the volume is not touched; the question comes next
        (a moment later, not inside the caller) and starts the music itself
        once it is answered. A level that was asked about already only gets
        the red toast, and the play goes on."""
        if os.environ.get("DANCEPLAYLIST_NO_HEADSET_GUARD"):
            return False
        if vars(self).get("_headset_dialog"):
            # The question is open: whoever plays now waits with it, and the
            # answer starts it if no stop came after (3.D).
            vars(self)["_headset_held_token"] = self._playback.token
            return True
        guard = vars(self).setdefault("_headset_guard", HeadsetGuard())
        name = self.win.audio_device.music_output_name()
        master, form = headsetOutputState(self.win.audio_device, name, self.win._mix.base)
        found = guard.assess(name, self.win._mix.base, master, form)
        if found is None:
            return False
        if found == WARN:
            self.win._warn_loud_headset(name, master)
            return False
        if not vars(self).get("_headset_asking"):
            vars(self)["_headset_asking"] = True
            QTimer.singleShot(0, self.win, lambda: self._guard_headset_volume(True))
        return True

    def _guard_headset_volume(self, start=False):
        """🎧 The music is on a headset and louder than 70 %. Before it starts
        (`start`, a play the gate held back) ask: reduce to a safe level or
        keep this one, the volume untouched until the answer, then the music
        starts. Music that is playing already is never stopped or touched: a
        red toast warns once per level (a fader move, another output, new
        settings). A dialog is asked only for a level louder than any asked
        about before this run (player.audio.headset_guard)."""
        vars(self)["_headset_asking"] = False
        if os.environ.get("DANCEPLAYLIST_NO_HEADSET_GUARD"):
            return
        if start and vars(self).get("_headset_dialog"):
            return   # one question at a time: its answer starts the music
        player = self.player
        if player is None:
            return
        guard = vars(self).setdefault("_headset_guard", HeadsetGuard())
        name = self.win.audio_device.music_output_name()
        master, form = headsetOutputState(self.win.audio_device, name, self.win._mix.base)
        before = self.win._mix.base
        found = guard.assess(name, before, master, form)
        if found is None or found == WARN:
            if found == WARN and (start or player.playbackState()
                                  == QMediaPlayer.PlaybackState.PlayingState):
                self.win._warn_loud_headset(name, master)
            if start:
                player.play()
            return
        if not start:
            if player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
                guard.remember(before * master)   # warned: this level counts as asked
                self.win._warn_loud_headset(name, master)
            return
        safe = safe_volume(master, before)
        lower = lower_volume(master, before)
        log.warning("🎧 Loud music on a headset\n"
                    "output: %s\n"
                    "system volume: %d%%\n"
                    "app volume: %d%% (asking: keep or %d%%)", name, round(master * 100),
                    round(before * 100), round(safe * master * 100))
        # While the box is open `_headset_dialog` keeps every other play() and
        # the load watchdog out. No icon: the Warning icon makes Windows play
        # its alert sound on the app's own audio session (not the System Sounds
        # one, so that mute misses it) at the headset's full volume. The red
        # heading carries the warning.
        vars(self)["_headset_dialog"] = True
        vars(self)["_headset_held_token"] = token = self._playback.token
        try:
            box = QMessageBox(self.win)
            box.setIcon(QMessageBox.Icon.NoIcon)
            box.setWindowFlag(Qt.WindowType.FramelessWindowHint)   # no grey title bar: the red box is all
            box.setTextFormat(Qt.TextFormat.RichText)   # the heading is markup; `name` is escaped below
            box.setText(i18n.t("<b style='color:#d32f2f; font-size:16px'>⚠ LOUD MUSIC ON A "
                               "HEADSET</b><br><br>The music is set to <b>%d %%</b> on "
                               "<b>%s</b> (system volume %d %%). That can damage your "
                               "hearing. Playback waits for your choice.")
                        % (round(before * 100), html.escape(name), round(master * 100)))
            box.setInformativeText(i18n.t("You are asked again only if it gets louder than "
                                          "what you choose now."))
            box.setStyleSheet("QMessageBox { background:#fff0f0; border:3px solid #d32f2f; }")
            lower_ = box.addButton(i18n.t("Reduce to %d %%") % round(lower * master * 100),
                                   QMessageBox.ButtonRole.AcceptRole)   # lowest on the left
            reduce_ = box.addButton(i18n.t("Reduce to %d %%") % round(safe * master * 100),
                                    QMessageBox.ButtonRole.AcceptRole)
            keep = box.addButton(i18n.t("Keep %d %%") % round(before * 100),
                                 QMessageBox.ButtonRole.DestructiveRole)
            box.setDefaultButton(reduce_)
            box.setEscapeButton(reduce_)
            box.exec()
        finally:
            vars(self)["_headset_dialog"] = False
        answer = box.clickedButton()
        guard.remember(before * master)   # the level asked about, whatever the answer
        if answer is lower_:
            self._set_base_volume(lower)
        elif answer is not keep:
            self._set_base_volume(safe)
        # ⏹ or ⏭ may have come in while the box was open (📱 remote, 🎛 controller).
        # Every stop bumps the token, and the operator's stop must win; a ⏭'s own
        # play was held back with the box and is started here (3.D).
        if vars(self).pop("_headset_held_token", token) != self._playback.token:
            return
        (self.player or player).play()

    def _title_gain(self, path: Path) -> float:
        """The loudness gain the playing title gets: its equalization, with
        what + at 100 % gave back of a cut, never past full scale."""
        gain = self._loudness_gain(path)
        if gain >= 1.0:
            return gain
        return min(1.0, gain * 10 ** (self._playback.cut_back_db / 20))

    def _take_back_cut(self):
        """+ at 100 %: 1 dB of the playing title's cut back, as a swell. A
        title that was not cut, or has all of it back, stays as it is."""
        path = self._playback.path
        if path is None or self._title_gain(path) >= 1.0:
            return
        self._playback.cut_back_db += CUT_TAKE_BACK_DB
        if self.win._mix.ramp_gain_to(self._title_gain(path)):
            self.win.ramp_timer.start()
        if self._big_player:
            self._big_player.flash_cut_back()

    def _refresh_loudness_gain(self):
        """Take the 🔊 Equalize volume box as it stands NOW for the loaded track.

        The gain is otherwise fixed when a track loads, so ticking the box during
        a song only reached the NEXT title. Every resume re-asks: pause, press
        play, and the setting is in force — and a level that changes exactly when
        the music comes back is the one the hall does not hear jump."""
        if self._playback.path is None:
            return
        gain = self._title_gain(self._playback.path)
        if not self.win._mix.snap_gain(gain):
            return
        self._apply_volume()
        if self._big_player:
            self._big_player.set_gain(self.win._mix.heard_gain())

    def _ensure_silences(self, path: Path):
        """Arm the 🔇 stillness skip for the (about to be) playing track: use
        the session dict or the DB cache if we can, else probe with ffmpeg in
        the background and arm once the spans land (the song plays meanwhile)."""
        self._ensure_hard_end(path)
        if self.win.silences.get(str(path)) is not None:
            return      # spans known (None: one probe failed, try again)
        if self.win.library.cache:
            stored = self.win.library.cache.get_silences(path)
            if stored is not None:
                self.win.silences[str(path)] = [list(s) for s in stored]
                return
        running = self.silence_worker
        if probeRunning(running):
            if running.key == str(path):
                return   # already being probed
            # A title skipped a few seconds in: its probe gives way, or the
            # one the hall hears now would play unskipped. It is probed again
            # the next time it is loaded.
            running.cancel()
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            return
        # Not cached — this title costs an ffmpeg decode in the background while
        # it plays. ⚙ Settings → 🔇 Probe silences does the whole library up front.
        log.info("🔇 Silence probe started (background)\nfile: %s", path.name)
        # The file the deck plays, as for the hard end: not at the stored path
        # when it was found on another drive or as a copy. The spans are filed
        # under the stored path, the key every reader looks them up by.
        w = SilenceWorker(resolve_file(path, self.win._settings) or path, ffmpeg,
                          key=str(path), parent=self.win)
        w.done.connect(self._on_silences)
        w.error.connect(self.win._on_silence_error)
        w.finished.connect(w.deleteLater)
        self.silence_worker = w
        w.start()

    def _ensure_hard_end(self, path: Path):
        """✂️ Ask how the title being loaded ends, for _hard_end_level. Unlike the
        silence probe this reads only the last moment of the file, so it needs no
        pass over the library and no place in the database."""
        if str(path) in self._playback.hard_ends:
            return
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            return
        # The file the deck plays, which is not at the stored path when it was
        # found on another drive or as a copy: probed there, it gave no answer.
        w = HardEndWorker(resolve_file(path, self.win._settings) or path, ffmpeg,
                          key=str(path), parent=self.win)
        w.done.connect(self._on_hard_end)
        w.finished.connect(w.deleteLater)
        # No fade until the answer lands. Filed now, so the title loaded again
        # meanwhile is not asked twice, and one that gives no answer (an
        # unreadable tail) is not asked again on every load.
        self._playback.hard_ends[str(path)] = False
        w.start()

    def _on_hard_end(self, path_str: str, hard: bool):
        self._playback.hard_ends[path_str] = hard
        if hard:
            log.info("✂️ File stops in full sound, it gets a short fade\n"
                     "file: %s", Path(path_str).name)

    def _on_silences(self, path_str: str, spans: list):
        self.win.silences[path_str] = [list(s) for s in spans]
        if self.win.library.cache:   # persist, so the next session arms instantly
            self.win.library.cache.put_silences(Path(path_str), spans)
            self.win.library.cache.save()
        if self._playback.path is not None and str(self._playback.path) == path_str:
            # The probe ran while this very track plays — the countdown was
            # still aimed at the end of the file until now.
            self._sync_big_player_limit()
        # The ⏱ cells were painted before this answer existed: a row that should
        # read red (or no longer should) only learns it here.
        for table in self.win._deckset.all_tables:
            table.refresh_paths([Path(path_str)])
        if spans:
            log.info("🔇 Silence probed\n"
                     "file: %s\n"
                     "spans: %s", Path(path_str).name,
                     ", ".join(f"{s:.1f}–{e:.1f}s" for s, e in spans))

    def _await_loudness(self, path: Path, start: bool) -> bool:
        """Measure a track's EBU R128 loudness before the hall hears it, if
        nobody ever did.

        Without this, a title added after the last ⚙ Settings → 📊 Analyze
        loudness run played at its own level while everything around it was
        equalized — the one song in the round that is too loud or too quiet.
        Starting it and correcting the level a second later is the worse of the
        two: the floor hears the mistake, not the fix. So a title that is about
        to be PLAYED waits for its measurement (≈1 s, capped at LUFS_WAIT_MS);
        a title that is only cued measures in the background and is levelled
        long before it is heard.

        Returns True when the caller must stand down — the load re-enters
        through `_resume_after_loudness` once the number is in.
        """
        self.lufs_pending = None   # any new load supersedes an older wait
        # The wait ran out for this very title and its play is starting now:
        # it must not wait again (the probe may run for minutes on a long file).
        expired = pendingWork(self.win).lufs_expired == path
        pendingWork(self.win).lufs_expired = None
        if not self.win._loudness_eq() or not self.win.library.cache:
            return False
        if str(path) in self.win.lufs_failed:
            return False    # measured once, ffmpeg said no — never wait again
        try:
            if self.win.library.cache.get_lufs(path) is not None:
                # Fingerprint just checked by get_lufs: no second stat.
                if self.win.library.cache.get_tp(path, touch_disk=False) is None:
                    self._measure_peak(path)
                return False
        except Exception:
            # The title starts without waiting for a measurement rather than
            # not at all; the log is what explains a wrong level afterwards.
            log.warning("⚠️ Stored loudness not read, the title is not measured\n"
                        "file: %s", path, exc_info=True)
            return False
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            return False
        def wait_for_it():
            self.lufs_pending = path
            self.lufs_token = self._playback.token
            QTimer.singleShot(LUFS_WAIT_MS, self.win,
                              lambda: self._resume_after_loudness(path))

        running = self.lufs_worker
        if probeRunning(running):
            if running.key == str(path):
                # Already being measured — don't measure twice. A cue's probe that
                # is still running when the title is played is waited for too.
                if start and not expired:
                    wait_for_it()
                    return True
                return False
            running.cancel()    # a skipped title's decode gives way, as above
        log.info("📊 Loudness measurement started (background)\n"
                 "file: %s\n"
                 "playback waits: %s", path.name, "yes" if start else "no")
        self.win._say_measuring()
        # The file the deck plays, as for the silences and the hard end: not
        # at the stored path when it was found on another drive or as a copy.
        w = LoudnessWorker(resolve_file(path, self.win._settings) or path, ffmpeg,
                           key=str(path), parent=self.win)
        w.done.connect(self._on_track_lufs)
        w.error.connect(self._on_track_lufs_error)
        w.finished.connect(w.deleteLater)
        self.lufs_worker = w
        if start:
            wait_for_it()
        w.start()
        return start

    def _resume_after_loudness(self, path: Path):
        """Play the title that was held back — either because its measurement
        landed or because it took too long to keep waiting for."""
        if self.lufs_pending is None or self.lufs_pending != path:
            return          # superseded by a newer load, or already resumed
        if self.lufs_token != self._playback.token:
            # ⏹ (or any other stop) came in during the wait: every stop path
            # bumps the token, and the operator's stop must win.
            self.lufs_pending = None
            return
        self.lufs_pending = None
        pendingWork(self.win).lufs_expired = path   # the wait is over, whatever the probe says
        self._load_track(path, True)

    def _measure_peak(self, path: Path, landed: str | None = None):
        """A title with a loudness on record but no true peak, which only caps
        its gain once known. 📊 walks the library folder only, so a title from
        elsewhere gets it here, from its first play or preload, for the next
        one. Nobody waits for it, and any measurement running goes first; the
        title is then remembered and measured when that one lands (#12).
        `landed` is the path whose result just arrived: its worker is about to
        finish and does not count as running."""
        ffmpeg = find_ffmpeg()
        running = self.lufs_worker
        busy = (probeRunning(running)
                and (landed is None or running.key != landed))
        if not ffmpeg:
            return
        if busy:
            pendingWork(self.win).peak_wanted = path
            return
        pendingWork(self.win).peak_wanted = None
        log.info("📊 True peak measurement started (background)\n"
                 "file: %s", path.name)
        self.win._say_measuring()
        w = LoudnessWorker(resolve_file(path, self.win._settings) or path, ffmpeg,
                           key=str(path), parent=self.win)
        w.done.connect(self._on_track_peak)
        w.error.connect(self._on_track_lufs_error)
        w.finished.connect(w.deleteLater)
        self.lufs_worker = w
        w.start()

    def _done_measuring(self, landed: str | None = None):
        """Take the line down again, unless something else has since replaced it.
        Then the title whose true peak had to wait for the slot gets it (#12)."""
        bar = self.win.statusBar()
        if bar.currentMessage() == i18n.t("📊 Measuring loudness…"):
            bar.clearMessage()
        wanted = pendingWork(self.win).peak_wanted
        if wanted is not None and landed is not None:
            self._measure_peak(wanted, landed=landed)

    def _on_track_peak(self, path_str: str, lufs: float, tp: float | None = None):
        """Stored only. The peak can cut the gain by several dB, and a title on
        the speakers keeps its level: the floor would hear the drop."""
        self._done_measuring(path_str)
        if tp is None:
            self.win.lufs_failed.add(path_str)   # asking again would not change it
            return
        if self.win.library.cache:
            self.win.library.cache.put_lufs(Path(path_str), lufs, tp)
            self.win.library.cache.save()
        log.info("📊 True peak measured\n"
                 "file: %s\n"
                 "peak: %.1f dBTP", Path(path_str).name, tp)

    def _on_track_lufs(self, path_str: str, lufs: float, tp: float | None = None):
        """A measurement landed: store it, then either start the title that was
        waiting for it or — if that title is already running because the wait
        timed out — ramp its gain to where it should have started."""
        self._done_measuring(path_str)
        if self.win.library.cache:
            self.win.library.cache.put_lufs(Path(path_str), lufs, tp)
            self.win.library.cache.save()
        log.info("📊 Loudness measured\n"
                 "file: %s\n"
                 "lufs: %.1f", Path(path_str).name, lufs)
        if self.lufs_pending is not None and str(self.lufs_pending) == path_str:
            self._resume_after_loudness(self.lufs_pending)
            return
        if self._playback.path is None or str(self._playback.path) != path_str:
            return
        if self.win._mix.ramp_gain_to(self._title_gain(self._playback.path)):
            self.win.ramp_timer.start()

    def _on_track_lufs_error(self, path_str: str, msg: str):
        """ffmpeg couldn't measure the file — remember that, so no later play
        of it waits for a number that will never come."""
        self._done_measuring(path_str)
        self.win.lufs_failed.add(path_str)
        log.warning("📊 Loudness measurement failed\n"
                    "file: %s\n"
                    "reason: %s", Path(path_str).name, msg)
        if self.lufs_pending is not None and str(self.lufs_pending) == path_str:
            self._resume_after_loudness(self.lufs_pending)

    def _heard_secs(self) -> float:
        """Music the floor has heard of this title (see audible_played_secs)."""
        if self.player is None:
            return 0.0
        return audible_played_secs(self.player.position(), self._playback.offset_ms,
                                   self.player.playbackRate(),
                                   self._playback.tempo_shift_secs)

    def _arm_fade_in(self, path: Path):
        """🌅 A title being loaded starts at silence when the fade-in is on.
        Not one a 🔀 crossfade brings in (that has its own ramp), and not in
        the floating overlay: a pre-listen starts at full level.

        ↩ One picked up at its time marker lands in the middle of the music,
        so it comes up over its own time; with that off, the 🌅 one. Except a
        Paso Doble: the couples stand on the floor and go on the beat, so that
        one starts abruptly whatever 🌅 says."""
        xf = self._between.xfade
        secs = (self._pickup_fade_secs() if getattr(self, "resume_seek_ms", None)
                else fade_in_secs(self.win._settings))
        if (secs <= 0 or not self.win._is_playing_mode()
                or (xf.fading and path == xf.incoming)):
            self._playback.fade_in_from = None
            self._playback.fade_in_secs = 0.0
            return
        self._playback.fade_in_from = 0.0
        self._playback.fade_in_secs = secs
        self.win._mix.fade_in = 0.0

    def _pickup_fade_secs(self) -> float:
        """↩ What a title picked up in the middle of its music fades in over:
        the time-marker fade, with that off the 🌅 one; a Paso Doble none."""
        if self._playback.dance == Dance.PD:
            return 0.0
        return resume_fade_secs(self.win._settings) or fade_in_secs(self.win._settings)

    def _arm_pickup_fade_in(self):
        """🛑 The title went quiet in place: ⏯ brings it back up from silence
        like a time-marker start, counted from where it stopped."""
        secs = self._pickup_fade_secs()
        if secs <= 0:
            return
        self._playback.fade_in_from = self._heard_secs()
        self._playback.fade_in_secs = secs
        self.win._mix.fade_in = 0.0

    def _step_fade_in(self):
        """🌅 The play tick's step of the fade-in: the level now, and the fine
        steps that carry it on until the next tick."""
        if self._fade_in_level():
            self._apply_volume()
            self._follow_fade_in()

    def _follow_fade_in(self):
        """🌅 Let the mix's 25 ms ramp timer move a running fade-in between two
        play ticks. On the 200 ms tick alone the music came up in stairs, the
        first one from silence to about -23 dB on a 3 s fade-in."""
        if self._playback.fade_in_from is not None and not self.win.ramp_timer.isActive():
            self.win.ramp_timer.start()

    def _fade_in_level(self) -> bool:
        """🌅 Set the fade-in level for the music heard since it started: a
        pause holds it, and a running 🔀 crossfade owns the level until it
        ends. True when it set one. The level only rises, so a position read
        up to 100 ms late cannot pull it back; whatever starts the fade-in
        over sets it to silence itself."""
        playback = self._playback
        start = playback.fade_in_from
        player = self.player
        if (start is None or self._between.xfade.fading or player is None
                or player.playbackState() != QMediaPlayer.PlaybackState.PlayingState):
            playback.fade_in_seen = None
            return False
        secs = playback.fade_in_secs   # the one this title was armed with
        level = (1.0 if secs <= 0
                 else max(0.0, min(1.0, (self._heard_now() - start) / secs)))
        if level >= 1.0:
            playback.fade_in_from = None
            playback.fade_in_seen = None
        self.win._mix.fade_in = max(level, self.win._mix.fade_in)
        return True

    def _heard_now(self) -> float:
        """_heard_secs between two position updates: carried on by the clock
        from where the position last moved, for HEARD_CARRY_SECS at most.
        Keyed on the raw position, not the heard time: the 🔇 stillness skip
        jumps the position but leaves the heard time where it was."""
        heard = self._heard_secs()
        if self.player is None:
            return heard
        pos = self.player.position()
        now = time.monotonic()
        seen = self._playback.fade_in_seen
        if seen is None or seen[0] != pos:
            self._playback.fade_in_seen = (pos, now)
            return heard
        return heard + min(now - seen[1], HEARD_CARRY_SECS)

    def _maybe_skip_silence(self) -> bool:
        """Playhead inside a silent stretch at the EDGES of the track:
        jump past a silent intro, end the song when the stretch runs to the
        end of the file (dead air after the last note). Silence in the middle
        is left alone — it may be a deliberate break the dancers know.
        Returns True when this tick skipped."""
        path = self._playback.path
        if path is None:
            return False
        spans = self.win.silences.get(str(path))
        if not spans or self.player is None:
            return False
        pos = self.player.position() / 1000.0
        for start, end in spans:
            if end - start < SILENCE_SKIP_MIN:
                continue
            # 0.3 s in before acting (never clip the last note's release);
            # the 0.7 s tail guard keeps a just-landed seek from re-firing.
            if not (start + 0.3 <= pos < end - 0.7):
                continue
            dur = self._track_duration(path)
            if dur > 0 and end >= dur - 1.5:            # trailing silence
                log.info("🔇 Trailing silence from %.1fs — ending playback\n"
                         "file: %s", start, path.name)
                self.win.statusBar().showMessage(
                    i18n.t("🔇 Only stillness left from %s — song ended.")
                    % f"{int(start) // 60}:{int(start) % 60:02d}", 4000)
                self._on_timed_end("trailing silence")
            elif start <= 0.5:                          # silent intro
                log.info("🔇 Skipping %.1fs of leading silence\n"
                         "file: %s", end - start, path.name)
                self.win.statusBar().showMessage(
                    i18n.t("🔇 Skipped %ss of leading silence.") % f"{end - start:.0f}", 4000)
                target_ms = int(end * 1000) - 200
                # Don't let the skipped dead air eat into the play length.
                self._playback.offset_ms += max(0, target_ms - int(pos * 1000))
                self.player.setPosition(target_ms)
                if self._playback.fade_in_from is not None:
                    # 🌅 …nor into the fade-in: it starts over with the music.
                    self._playback.fade_in_from = self._heard_secs()
                    self.win._mix.fade_in = 0.0
                self._sync_big_player_limit()   # the ⏳ cut moved back with it
            else:
                continue   # mid-track stillness — play it as recorded
            return True
        return False

    def _loudness_gain(self, path: Path) -> float:
        """Per-track equalization factor: pull the track's measured EBU R128
        loudness towards the common target, clamped to −12…+9 dB so a broken
        measurement can never blast or mute a song. Where the true peak is on
        record, no gain takes it past −1 dBTP."""
        if not self.win._loudness_eq() or not self.win.library.cache:
            return 1.0
        try:
            lufs = self.win.library.cache.get_lufs(path)
            # The line above just checked the file's fingerprint on disk: the
            # peak goes by it, without a second stat on the GUI thread.
            tp = self.win.library.cache.get_tp(path, touch_disk=False)
        except Exception:
            return 1.0
        if lufs is None:
            return 1.0
        gain_db = loudness_target(self.win._settings) - lufs
        if tp is not None:
            gain_db = min(gain_db, TRUE_PEAK_CEILING - tp)
        # Clamp last, so a broken peak cannot cut past the floor either.
        return 10 ** (max(-12.0, min(9.0, gain_db)) / 20)


class AudioLevelWindowMixin(MainWindowHost):
    """The audio's window half: the master and cartwall levels, the duck reasons and the mix ramp and the measuring note."""

    def _on_announcer_speaking(self, on: bool):
        """Pull the music down under a spoken announcement and let it back up
        afterwards — without a break there is no silence to speak into.

        Ramped, not stepped: a hard level change on running music clicks, and
        the ear reads the click as the music itself being damaged. Down fast
        (the first word must not be buried), back up slowly.

        Called before the first clip plays, so it is also where the device is
        taken back: the clip player is none of the deck's players."""
        if on:
            self.audio_device.ensure()
        self._set_duck_reason("announce", on)
        self.audio_device.on_activity()

    def _on_silence_error(self, path_str: str, _msg: str):
        # One failure may pass (the file locked for a moment, a virus scan):
        # the title is probed again on its next load. A second one is
        # remembered, so a file ffmpeg cannot read isn't re-probed every play.
        # None marks the first failure; every reader takes it as "no spans".
        self.silences[path_str] = [] if path_str in self.silences else None

    def _loudness_eq(self) -> bool:
        """🔊 Equalize volume, ⚙ Settings → 🔊 Sound: one switch
        for the whole app, not a value of the list that plays."""
        return bool(setting(self._settings, "loudness_eq"))

    def _save_master_volume(self):
        self._settings["master_volume"] = round(self._mix.base, 3)
        self._settings["cartwall_volume"] = round(self._mix.cart, 3)
        save_settings(self._settings)

    def _say_measuring(self):
        """The status line says one title is being measured: text only, no bar.
        A single title takes seconds, under music, and ffmpeg tells no progress.
        The timeout is the fallback for a measurement cancelled without a signal."""
        self.statusBar().showMessage(i18n.t("📊 Measuring loudness…"), 30000)

    def _set_cart_muted(self, on: bool):
        """🔇 The cartwall's 🔊 clicked: the pads silent, their fader kept.
        Not persisted — a muted wall at the next start would be a surprise."""
        self._mix.set_cart_muted(on)
        self._apply_every_volume()
        self._start_mix_ramp()

    def _set_cart_volume(self, v: float):
        """🎛 The cartwall's own fader (its slider, a controller fader, the desk
        keys) → the pads' level, apart from the music. Persisted the same way."""
        self._mix.set_cart(v)
        self._apply_every_volume()
        if self.cartwall is not None:
            self.cartwall.set_level(self._mix.cart)
        self.vol_save_timer.start()

    def _set_duck_reason(self, reason: str, on: bool):
        """Ref-counted duck: the announcer and the 🎛 cartwall both pull the
        music down, and whichever of them ends first must not lift it back up
        over the other. `player.audio.mix` keeps the reasons; this starts the ramp."""
        self._mix.duck_reason(reason, on)
        if not self.ramp_timer.isActive():
            self.ramp_timer.start()

    def _start_mix_ramp(self):
        """Walk any level that is not at its target yet (the 🔇 fades)."""
        if not self._mix.settled and not self.ramp_timer.isActive():
            self.ramp_timer.start()

    def _warn_loud_headset(self, name: str, master: float):
        """🎧 The red toast: music is loud on a headset. Nothing is stopped."""
        level = round(self._mix.base * master * 100)
        log.warning("🎧 Loud music on a headset\n"
                    "output: %s\n"
                    "system volume: %d%%\n"
                    "app volume: %d%%", name, round(master * 100), round(self._mix.base * 100))
        show_toast(self, i18n.t("⚠ Loud music on a headset (%d %%): can damage your "
                                "hearing") % level, 6000, error=True)
