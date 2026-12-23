"""The player window toward the desktop: ✕ while music plays fades out before
quitting, the wake lock keeps the PC awake while a title runs, and the
taskbar button mirrors the player.

Split off player.window.main_player as a MainWindow mixin;
PlayerControlMixin inherits it, so MainWindow keeps importing that one name.
"""
import logging
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer

from planner import i18n
from planner.terms import dance_name
from player.audio.mix import hand_fade_secs
from player.widgets.quit_fade import QuitFadeDialog
from player.widgets.taskbar import TaskbarPlayer
from shared import ask

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QMediaPlayer
else:
    try:
        from PySide6.QtMultimedia import QMediaPlayer
    except ImportError:
        QMediaPlayer = None

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

log = logging.getLogger("dancesport.gui.player")

# ✕ during music: how long past the last fade's end the window waits, so the
# ramp's final step has landed before the players go.
QUIT_FADE_MARGIN_MS = 200


class DesktopMixin(MainWindowHost):
    """✕ quit fade, wake lock and taskbar button."""

    def _may_quit(self) -> bool:
        """Closing stops the music on the floor: with it playing, ask first.

        Paused or stopped closes at once, and so does a window that never got
        a player."""
        playing = QMediaPlayer.PlaybackState.PlayingState
        players = (getattr(desk, "player", None) for desk in self.desks)
        if not any(p is not None and p.playbackState() == playing for p in players):
            return True
        answer = ask.confirm(self, i18n.t("Music is playing"),
            i18n.t("Music is playing. Quit anyway and stop it?"), default=False)
        return answer

    def _quit_after_fade(self) -> bool:
        """✕ with music sounding: fade it out first (`_fade_out_to_quit`) and
        close once it is silent. True while the close waits; the window then
        closes itself, and that close — or a second ✕ meanwhile — goes at once."""
        if self.closing.quitting:
            return False
        ms = self._fade_out_to_quit()
        if ms <= 0:
            return False
        self.closing.quitting = True
        log.info("🔉 Fading out before quitting\n"
                 "fade: %.1fs", ms / 1000)
        QTimer.singleShot(ms + QUIT_FADE_MARGIN_MS, self, self.close)
        self._show_quit_fade(ms)
        return True

    def _show_quit_fade(self, ms: int):
        """The window saying the app is closing — a child of this one, so
        it goes with it."""
        self.closing.fade_window = QuitFadeDialog(self, ms)

    def _fade_out_to_quit(self) -> int:
        """Marcel: "if i close the window and a music from cartwall or main
        player is still playing fade it out with the configured intervall".
        Every desk's title over its list's fade time, held at silence (see
        Desk.fade_out_to_quit), and every sounding pad over its own fade or
        the wall's. Returns how long the
        longest runs, in ms; 0 when nothing sounds."""
        ms = max((desk.fade_out_to_quit() for desk in self.desks), default=0)
        cue = self._cue_player()
        if cue is not None and cue.sounding():   # 🎧 the library's ▶ plays there
            # The panel's fade, which every desk has: a list saved by an older
            # version holds no "fade" of its own, and `_pv` raised in closeEvent.
            panel_fade = self._acting_desk().play_panel.fade_secs()
            ms = max(ms, cue.fade_out_to_quit(hand_fade_secs(self._settings, panel_fade)))
        voices = getattr(self, "cart_voices", None)
        if voices is not None:
            self.cartwall.end_queue_run()   # a faded pad hands nothing on
            self._hush_pads()
            ms = max(ms, voices.stop_all())
        return ms

    def _wake_lock_wanted(self) -> bool:
        """Whether the screen has to stay on right now: music on the speakers,
        or the presenter screen standing in front of the hall.

        A cartwall pad is music on the speakers too: a 🎶 bed in a break with
        the deck stopped held nothing, and the screen dimmed under it (Mac,
        2026-12-06)."""
        voices = getattr(self, "cart_voices", None)
        pads = bool(voices is not None and voices.playing_keys())
        running = any(desk._is_player_running() for desk in self.desks)
        return bool(self._keep_awake_on()
                    and (running or pads or self.presenter is not None))

    def _keep_awake_on(self) -> bool:
        """☀ The ▶ panel's keep-awake switch, on any desk."""
        return any(desk.play_panel.keep_awake() for desk in self.desks)

    def _refresh_wake_lock(self):
        """Put the machine's idle timers where the current state wants them.

        Called from every edge that can change the answer — playback state, the
        presenter opening or closing, the setting itself."""
        self._wake_hold.follow(self._wake_lock_wanted(), self._keep_awake_on())

    def _init_taskbar(self):
        """🪟 Hook the window's taskbar button up as a third control surface.

        Same three actions as the presenter's transport and the big player's,
        deliberately: the desk that reaches for the taskbar has the window
        covered by something else, and ⏮ ⏯ ⏭ is the whole job then. A no-op
        anywhere but Windows, and on Windows too if the shell says no."""
        self.taskbar = TaskbarPlayer(self)
        if not self.taskbar.attach(self):
            self.taskbar = None
            return
        self.taskbar.prevClicked.connect(self._taskbar_prev)
        self.taskbar.playPauseClicked.connect(self._presenter_play_pause)
        self.taskbar.nextClicked.connect(self._taskbar_next)
        for desk in self.desks:
            if desk.player:
                # State changes only. positionChanged fires ten times a second,
                # and nothing up there moves that fast — the ⏯ glyph is all
                # that follows the player.
                desk.player.playbackStateChanged.connect(self._on_taskbar_state)

    # The window is covered when the thumbnail is used: a ↩ question would
    # open where nobody sees it, and the skip it holds back is dropped later.
    def _taskbar_prev(self):
        desk = self._acting_desk()
        desk._forget_skip_marker(-1)
        desk._preview_skip(-1)

    def _taskbar_next(self):
        desk = self._acting_desk()
        desk._forget_skip_marker(+1)
        desk._on_player_next()

    def _on_taskbar_state(self, state):
        if self.taskbar is None:
            return
        self.taskbar.set_playing(
            state == QMediaPlayer.PlaybackState.PlayingState)
        self._sync_taskbar_title()

    def _sync_taskbar_title(self):
        """The title as the caption over the hover thumbnail.

        The thumbnail itself is only a small photograph of the window, and the
        player card's own text is not readable at that size — cropping the
        thumbnail down to the card was tried and the shell did not honour it,
        so the name above the picture is where the title lives.

        Whatever is LOADED, not only what is sounding: hovering the taskbar
        between two heats used to give back nothing but the window title, which
        reads exactly like a caption that is broken. ⏸ says it is not running.

        Called when a song is loaded and on state changes — once per song, so
        it costs nothing on the tick."""
        if self.taskbar is None:
            return
        desk = self._acting_desk()
        if desk._playback.path is None:
            self.taskbar.set_title("")     # nothing loaded: the window's name
            return
        dance = dance_name(desk._playback.dance, desk._playback.dance)
        stem = desk._playback.path.stem
        playing = (desk.player is not None
                   and desk.player.playbackState()
                   == QMediaPlayer.PlaybackState.PlayingState)
        self.taskbar.set_title(("" if playing else "⏸  ")
                                + (f"{stem}  ·  {dance}" if dance else stem))

    def _taskbar_shutdown(self):
        if self.taskbar is not None:
            self.taskbar.shutdown()
            self.taskbar = None
