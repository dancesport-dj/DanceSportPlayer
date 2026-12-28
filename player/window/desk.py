"""🎚 One player desk: what one desk plays with.

Item 31 puts up two or four desks, each running its own list on its own
output. Everything one desk plays with moves off MainWindow onto a Desk; the
window keeps what the desks share (the settings, the library, the decks, the
cartwall, the sound card).

The window asks player.window.main_desks which desk a command is for; it
reads no desk state on itself. `tests/app/test_desk_names.py` keeps it so.
"""
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QAudioOutput
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QAudioOutput
        HAS_MULTIMEDIA = True
    except ImportError:
        QAudioOutput = None
        HAS_MULTIMEDIA = False

from planner.settings_defaults import setting
from player.audio.announce import DanceAnnouncer
from player.audio.between_dances import BetweenDances
from player.audio.fade_now import FadeNow
from player.audio.gated_player import GatedMediaPlayer
from player.audio.mix import desk_duck_pct
from player.audio.playback_state import PlaybackState
from player.widgets.play_mode_panel import PlayModePanel
from player.widgets.player import BigPlayerWidget
from player.window.main_advance import AutoAdvanceMixin
from player.window.main_audio import AudioLevelMixin
from player.window.main_celebration import CelebrationMixin
from player.window.main_heat_tempo import HeatTempoMixin
from player.window.main_load import TrackLoadMixin
from player.window.main_pause import PauseMusicMixin
from player.window.main_pd import PdStopMixin
from player.window.main_play_tick import PlayTickMixin
from player.window.main_play_values import PlayValuesMixin
from player.window.main_player_desk import PlayerDeskMixin
from player.window.main_quiet_volume import QuietVolumeMixin
from player.window.main_title_end import TitleEndMixin
from player.window.main_title_limit import TitleLimitMixin
from player.window.main_xfade import CrossfadeMixin
from shared.audio.playback import prime_disconnect_notify, quiet_ffmpeg_log

if TYPE_CHECKING:
    from pathlib import Path

    from gui.table.playlist_table import PlaylistTable
    from gui.window.hosts import MainWindowHost
    from shared.audio.audio_probes import LoudnessWorker, SilenceWorker


class Desk(TitleLimitMixin, HeatTempoMixin, TitleEndMixin, PlayTickMixin,
           AutoAdvanceMixin, CelebrationMixin, PauseMusicMixin, CrossfadeMixin,
           PdStopMixin, PlayValuesMixin, AudioLevelMixin, TrackLoadMixin,
           QuietVolumeMixin, PlayerDeskMixin):
    """One player desk: its players, the title on it, its card and panel.

    `win` is the window the desk stands in: the Qt parent of its widgets and
    timers, and the owner of everything the desks share.
    """

    def __init__(self, win: MainWindowHost):
        self.win = win

    def setup_player(self):
        """🎵 This desk's media player and its output.

        The window calls it while it builds the desk, after the shared mix:
        the first volume push reads it. Player and output hang off the window
        as their Qt parent."""
        win = self.win
        # 🎵 The loaded title, its dance, the load token and the silence skipped
        # on it — read across the player, pause, Paso Doble and loudness parts.
        self._playback = PlaybackState()
        if HAS_MULTIMEDIA:
            quiet_ffmpeg_log()
            self.player = GatedMediaPlayer(win)
            self.player.gate = self._play_gate
            self.audio_out = QAudioOutput(win)
            self.player.setAudioOutput(self.audio_out)
            prime_disconnect_notify(self.player, self.audio_out)
            self._apply_volume()
            self.player.mediaStatusChanged.connect(self._on_media_status)
            self.player.errorOccurred.connect(self._on_player_error)
        else:
            self.player = None
            self.audio_out = None

    def setup_panel(self):
        """▶ This desk's Playing panel and the desk commands on it.

        The window calls it while it builds the left side, before the card:
        the card asks the panel whether a pause can be offered. The window
        wires the panel's window commands (settings, presenter, timetable,
        remembered position) itself."""
        panel = PlayModePanel(self.win._settings)
        self.play_panel = panel
        panel.settingsChanged.connect(self._save_play_settings)
        panel.settingsChanged.connect(self._refresh_set_lights)
        panel.settingsChanged.connect(self._sync_dance_len)
        panel.danceLenChanged.connect(self._on_dance_len_changed)
        panel.roundPdPicked.connect(self._on_round_pd_picked)
        self._wire_advance_switch()
        panel.pdLearnRequested.connect(self._learn_pd_highlight)
        panel.pdClearRequested.connect(self._clear_pd_highlight)
        panel.pdEditToggled.connect(self._on_pd_edit_toggled)
        panel.pdMarkDeleteRequested.connect(self._delete_pd_mark)
        panel.pdMarkNudgeRequested.connect(self._nudge_pd_mark)
        panel.partySetToggled.connect(self._set_party_mode)
        panel.trainingSetToggled.connect(self._set_training_mode)
        panel.celebrateToggled.connect(self._on_celebrate_toggled)
        panel.tournamentSetRequested.connect(self._apply_tournament_set)
        panel.announceDanceWanted.connect(self._say_the_dance_too)
        panel.stopRuleChanged.connect(self._refresh_next_up)
        panel.stopRuleChanged.connect(self.win._note_session)

    def setup_card(self):
        """▶ This desk's big player card, when there is a player.

        The window calls it while it builds the desk, after the play panel:
        the card asks it whether a pause can be offered. The window wires
        what it handles itself (drops, the tempo modes, the EQ card) after."""
        win = self.win
        self._big_player: BigPlayerWidget | None = None
        if not self.player:
            return
        card = BigPlayerWidget(
            self.player, self.audio_out,
            get_vol=lambda: win._mix.base,
            set_vol=self._set_base_volume,
            cache_of=lambda: win.library.cache)
        self._big_player = card
        self.player.playbackStateChanged.connect(self._on_playback_state)
        card.prevRequested.connect(lambda: self._preview_skip(-1))
        card.nextRequested.connect(self._on_player_next)
        card.toStartRequested.connect(self._on_back_to_start)
        card.extendPauseRequested.connect(self._extend_pause)
        card.toPauseRequested.connect(self._on_to_pause)
        card.fadeOutRequested.connect(self._fade_out_now)
        card.louderAtTop.connect(self._take_back_cut)
        card.panicRequested.connect(self._fade_and_hold)
        card.duckPressed.connect(self._cycle_desk_duck)
        card.duckLifted.connect(self._lift_desk_duck)
        card.set_duck_level(desk_duck_pct(win._settings))
        card.resume_cb = self._resume_tap
        card.set_pause_available(self.play_panel.pause_available())
        card.set_tempo_reset_on_track(
            bool(setting(win._settings, "tempo_reset_per_track")))
        card.set_tso_mode(bool(setting(win._settings, "tso_equalize")))
        card.tempoChanging.connect(self._on_tempo_changing)
        card.floor_secs_at = self._floor_secs_at
        card.start_ms = lambda: self._playback.start_ms
        card.tempoApplied.connect(self._sync_big_player_limit)
        card.loopModeChanged.connect(self._on_loop_mode)

    def setup_timed_play(self):
        """▶ The state of the title on this desk and the tick that drives it.

        The window calls it while it builds the desk, before the card: the
        timers and the announcer hang off the window as their Qt parent."""
        win = self.win
        # Timed-play engine (▶ Playing mode): a 200 ms tick drives the countdown,
        # the fade-out ramp and the end-of-play-length stop. Position-based, so
        # pausing/seeking behaves naturally.
        self._fade_timer = QTimer(win)
        self._fade_timer.setInterval(200)
        self._fade_timer.timeout.connect(self._on_play_tick)
        # Skipping ⏭ ⏭ ⏭ as fast as the finger goes used to hand the backend a
        # full media-session teardown + rebuild per press. Windows Media
        # Foundation does not survive that reliably (the app's own reload
        # watchdog was written for it hanging mid-switch, and it can take the
        # process down with an access violation). So loads are coalesced: the
        # first press goes through at once, presses inside the gap only move the
        # target, and one load runs when the burst settles (the window's
        # load_timer).
        self.last_load_at = 0.0            # monotonic time of the last real load
        self.pending_load: tuple[Path | None, bool] | None = None
        # The waiting load above when a failover made it; ⏭ clears it.
        self.failover_load: tuple[Path | None, bool] | None = None
        # ⏸ Auto-advance: the pause after a song ends and the title it leads
        # into (or, after a 🏁 round-end stop, the next round's first song).
        self._between = BetweenDances()
        # Spoken "next dance" cue during that pause — the engine inside is built
        # on first use, so nothing is loaded unless the operator switches it on.
        self.announcer = DanceAnnouncer(
            win, win._on_announcer_speaking,
            voice=str(setting(win._settings, "announce_voice")))
        # Manual "fade out now" (🔉↓ on the card) and the 🛑 panic fade.
        self._fade_now = FadeNow()
        # 🕘 (dance, title) of the title before the running one — the presenter
        # screen shows it when asked to; None until a second title starts.
        self.last_played: tuple[str, str] | None = None
        self.played_marked = False   # current track already marked played?
        # Where the title now loading has to be put once its media is open —
        # a seek issued before that is dropped by the backend.
        self.resume_seek_ms: int | None = None
        # Paso Doble highlight stop: the armed stop position (seconds) —
        # None = play to the natural end.
        self.pd_stop_at: float | None = None
        # Set when ✏️ edit mode is switched off: the next time the highlight stop
        # is reached, pause there so the fresh mark can be checked by ear.
        self._pd_verify_stop = False
        # 🐂 The wait between the call and the first bar, while it runs:
        # (play token, path, deadline) plus its countdown ticker.
        self.pd_hold: tuple | None = None
        self.pd_hold_timer: QTimer | None = None
        self.pd_hold_looked_at = 0.0
        # ⏯ Loaded but never started (start=False): the next ⏯ runs the full
        # start — call, pitch, hold — instead of a bare play().
        self.cued = False
        # 🔇 Stillness skip: the background probe of the title now playing.
        self.silence_worker: SilenceWorker | None = None
        # 📊 Loudness of a track nobody measured yet: probed on first play, with
        # its start held back briefly so the floor never hears the wrong level.
        self.lufs_worker: LoudnessWorker | None = None
        self.lufs_pending: Path | None = None   # the title waiting to start
        self.lufs_token = 0    # the playback token that wait belongs to
        self.preview_src: PlaylistTable | None = None   # deck whose ▶ started playback

