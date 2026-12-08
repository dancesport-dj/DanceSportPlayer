"""The window's sound output: the media players, the audio device it follows, and the sound / profile badges.

Extracted from dancesport_gui.py as a MainWindow mixin."""

import sys
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QMenu, QPushButton, QWidgetAction

from player.widgets.preview_overlay import PreviewOverlay

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer
        HAS_MULTIMEDIA = True
    except ImportError:
        QAudioOutput = QMediaDevices = QMediaPlayer = None
        HAS_MULTIMEDIA = False

from planner import i18n
from planner.playing import controller as pctl
from planner.settings_defaults import setting
from player.audio.audio_device import AudioDevice
from player.audio.cue_player import CuePlayer
from player.audio.gated_player import GatedMediaPlayer
from player.audio.mix import OutputMix, desk_fade_ms, duck_ramp_ms
from player.audio.playback_state import PlaybackState
from player.audio.system_sounds import SystemSoundGuard
from shared.audio import profiles
from shared.audio.playback import plain_output_name, prime_disconnect_notify, quiet_ffmpeg_log
from shared.plain_text import plain_tip
from shared.stores import (
    save_settings,
)
from shared.widgets import (
    show_toast,
)

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object


class SoundOutMixin(MainWindowHost):
    """The window's sound output: the media players, the audio device it follows, and the sound / profile badges."""

    def _setup_media_player(self):
        """🎵 The media player, its voices and the volume around them."""
        # ── Media player ──
        # 🎵 The loaded title, its dance, the load token and the silence skipped
        # on it — read across the player, pause, Paso Doble and loudness parts.
        self._playback = PlaybackState()
        # 🔊 Every output level, and the factors behind it — see player.audio.mix. Held
        # apart from each other so they never fight: the user's slider, the
        # per-track loudness gain, the fade-out ramp and the two ducks.
        # The 🎛 cartwall's fader starts where the music fader stands until it is
        # moved once: the pads followed that fader before they had their own.
        master = float(setting(self._settings, "master_volume"))
        self._mix = OutputMix(master,
                              float(self._settings.get("cartwall_volume", master)))
        self._mix.set_duck_ramps(*duck_ramp_ms(self._settings))
        self._mix.set_desk_fade(desk_fade_ms(self._settings))
        # The 🎛 cartwall's own voice pool, built later in _build_cartwall.
        # Assigned here because _apply_volume() below already reads it.
        self.cart_voices = None
        # 🔕 The OS's own sounds off the PA while the evening runs (see
        # player.audio.audio_device.watch_system_sounds). A run that crashed while
        # holding the mute left it on — lift it before anything else.
        _system_sounds = SystemSoundGuard()
        _leftover = self._settings.pop("system_sounds_muted", None)
        if _leftover is not None:
            _leftover = _system_sounds.restore_leftover(_leftover)
            if _leftover is not None:   # a device still unplugged
                self._settings["system_sounds_muted"] = _leftover
            save_settings(self._settings)
        if HAS_MULTIMEDIA:
            quiet_ffmpeg_log()
            self.player = GatedMediaPlayer(self)
            self.player.gate = self._play_gate
            self.audio_out = QAudioOutput(self)
            self.player.setAudioOutput(self.audio_out)
            prime_disconnect_notify(self.player, self.audio_out)
            self._apply_volume()
            self.player.mediaStatusChanged.connect(self._on_media_status)
            self.player.errorOccurred.connect(self._on_player_error)
        else:
            self.player = None
            self.audio_out = None
        # 🎧 Pre-listen on an output of its own (prehear), with a mini
        # player of its own: the shared one runs the hall's music.
        cue = CuePlayer(self) if self.player is not None else None
        if cue is not None:
            cue.view = PreviewOverlay(
                cue.media_player, cue.audio_output, duck=False,
                get_vol=lambda: self._mix.base,
                set_vol=self._set_base_volume)
            cue.view.closeRequested.connect(cue.stop)
            cue.view.disableRequested.connect(self._disable_preview)
            cue.view.prevRequested.connect(lambda: self._cue_skip(-1))
            cue.view.nextRequested.connect(lambda: self._cue_skip(+1))
            cue.stopped.connect(cue.view.hide)
            cue.stopped.connect(lambda: self._reset_aux_play_markers())
        # 🔊 The sound card: follows the Windows default, is handed back while
        # nothing plays, keeps the OS's own sounds off the PA.
        self.audio_device = AudioDevice(
            self.player, self.audio_out,
            mix=self._mix,
            settings=lambda: self._settings,
            cart_voices=lambda: self.cart_voices,
            is_playing_mode=self._is_playing_mode,
            apply_volume=self._apply_volume,
            system_sounds=_system_sounds,
            announcer=lambda: getattr(self, "announcer", None),
            warn=lambda text: show_toast(self, text, 4000, error=True),
            cue=cue,
            # Asked for while the outputs are set up, before _between is.
            spare_deck=lambda: ((self._between.xfade.player,
                                 self._between.xfade.out)
                                if hasattr(self, "_between") else (None, None)))
        if self.player is not None:
            self._follow_audio_devices(self.player)

    def _follow_audio_devices(self, player):
        """🔊 Wire the sound card's watchers to the player and the OS."""
        # 🔇 Idle audio release (setting "release_audio_idle"): the player
        # reports back so the sound device is taken again before a
        # title is heard, whichever of the many play paths started it —
        # see player.audio.audio_device.ensure.
        player.playbackStateChanged.connect(
            self.audio_device.on_playback_state)
        # A default-constructed QAudioOutput binds to the system default device
        # at creation and does NOT follow when the user switches the Windows
        # audio device. Track QMediaDevices and re-point the outputs at the
        # new default so playback follows the active device live.
        self.media_devices = QMediaDevices(self)
        self.media_devices.audioOutputsChanged.connect(
            self.audio_device.on_outputs_changed)
        # On Windows that signal also fires when the default is switched
        # between two headsets that are both plugged in (measured 2026-10-27,
        # Qt 6.11), so nothing is polled there. Elsewhere that is unverified:
        # a 2 s look at the default stays.
        if sys.platform != "win32":
            self.device_watch = QTimer(self)
            self.device_watch.setInterval(2000)
            self.device_watch.timeout.connect(self.audio_device.watch_default)
            self.device_watch.start()
        # 🔊 The badge follows the card; one chosen in ⚙ Settings, on OK.
        self.media_devices.audioOutputsChanged.connect(self._sync_sound_badge)
        # 🎧 A headset plugged in (or the first look at start) with the music
        # loud: lowered, and the operator asked. Connected after the card's own
        # handler, so the music is on its new output when this looks.
        self.media_devices.audioOutputsChanged.connect(
            lambda: QTimer.singleShot(0, self, self._guard_headset_volume))
        QTimer.singleShot(1500, self, self._guard_headset_volume)
        # 🔇 The silence after the start counts too, once the window stands.
        QTimer.singleShot(0, self, self.audio_device.on_activity)

    def _sync_sound_badge(self):
        """🔊 A small indicator at the right of the status bar while the card
        chosen for the music is plugged in, so the desk sees the MAYA44USB is
        there to play on. Plain text in the look's colour, not a pill like
        the 🎛 controller's, and the name only: the profile badge beside it
        carries the 🔊 / 🎧. A click opens ⚙ Settings ▸ 🔊 Sound."""
        # Found on the status bar by name, so the window stores nothing more.
        badge = self.statusBar().findChild(QPushButton, "soundBadge")
        if badge is None:
            badge = QPushButton()
            badge.setObjectName("soundBadge")
            badge.setStyleSheet("background:transparent; border:none; "
                                "padding:1px 4px; margin:2px 0 2px 4px;")
            badge.setCursor(Qt.CursorShape.PointingHandCursor)
            badge.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            badge.clicked.connect(lambda: self._open_settings(open_tab="sound"))
            # First of the permanent widgets: the ⛶ clock keeps the far right.
            self.statusBar().insertPermanentWidget(0, badge)
        card = self.audio_device.music_card()
        if card:
            # i18n: data — the card's own name
            badge.setText(plain_output_name(card))
            badge.setToolTip(i18n.t("The music plays on %s — click for the "
                                    "sound settings.") % card)
        badge.setVisible(bool(card))
        self._sync_profile_badge()

    def _sync_profile_badge(self):
        """🎧 The active audio profile, while any exists: 🔊 for one the hall
        hears, 🎧 for a rehearsal. A click lists the profiles to switch with,
        and the red ⏹ Stop all music below them."""
        badge = self.statusBar().findChild(QPushButton, "profileBadge")
        if badge is None:
            badge = QPushButton()
            badge.setObjectName("profileBadge")
            badge.setStyleSheet("background:transparent; border:none; "
                                "padding:1px 4px; margin:2px 0 2px 4px;")
            badge.setCursor(Qt.CursorShape.PointingHandCursor)
            badge.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            badge.clicked.connect(self._on_profile_badge_clicked)
            self.statusBar().insertPermanentWidget(0, badge)
        name = profiles.active_profile(self._settings)
        badge.setVisible(bool(profiles.profile_names(self._settings)))
        if name is None:
            badge.setText(i18n.t("🎧 (no profile)"))
            badge.setToolTip(i18n.t("No audio profile is active — click to choose one."))
        elif profiles.is_private(self._settings, name):
            badge.setText(f"🎧 {name}")   # i18n: data — the profile's own name
            badge.setToolTip(plain_tip(
                i18n.t("Rehearsal profile %s — the hall hears nothing. "
                       "Click to switch or to stop all music.") % name))
        else:
            badge.setText(f"🔊 {name}")   # i18n: data — the profile's own name
            badge.setToolTip(plain_tip(
                i18n.t("Audio profile %s — click to switch or to stop all music.") % name))

    def _other_profile(self):
        """With exactly two profiles, the one that is not active; else None."""
        names = profiles.profile_names(self._settings)
        if len(names) != 2:
            return None
        active = profiles.active_profile(self._settings)
        return names[1] if active == names[0] else names[0]

    def _on_profile_badge_clicked(self):
        """🎧 The chooser, always: the ⏹ below the profiles must be at hand. With
        two profiles the other one opens under the pointer, so a second click
        on the same spot switches."""
        menu = self._audio_profile_menu()
        default = menu.defaultAction()
        if default is None:
            menu.exec(QCursor.pos())
        else:
            menu.exec(QCursor.pos(), default)
        menu.deleteLater()

    def _audio_profile_menu(self) -> QMenu:
        """The profiles as a menu, the active one ticked, the other one the
        default when there are two; then, with a player, the red ⏹ Stop all
        music (_stop_all_sound), not the player card's 🛑, which fades and
        holds the title."""
        menu = QMenu(self)
        active = profiles.active_profile(self._settings)
        other = self._other_profile()
        for name in profiles.profile_names(self._settings):
            private = profiles.is_private(self._settings, name)
            action = menu.addAction(f"{'🎧' if private else '🔊'} {name}")
            action.setData(name)
            action.setCheckable(True)
            action.setChecked(name == active)
            action.triggered.connect(lambda _checked=False, n=name: self._switch_audio_profile(n))
            if name == other:
                menu.setDefaultAction(action)
        if self.player is not None:
            menu.addSeparator()
            button = QPushButton(i18n.t("⏹ Stop all music"))
            button.setStyleSheet("QPushButton { background:#c62828; color:white; "
                                 "border:none; border-radius:3px; font-weight:bold; "
                                 "padding:3px 8px; margin:2px 4px; }"
                                 "QPushButton:hover { background:#e53935; }"
                                 "QPushButton:pressed { background:#8e0000; }")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            tip = i18n.t("Cuts the music, every pad and the pre-listen at once, "
                         "without a fade.")
            keys = pctl.desk_keys(self._settings.get("desk_keys"))["stop_all"]
            if keys:
                tip += i18n.t("\nKey: %s") % " / ".join(map(pctl.key_text, keys))
            button.setToolTip(plain_tip(tip))   # the keys come from the settings file
            stop = QWidgetAction(menu)
            stop.setDefaultWidget(button)
            stop.triggered.connect(self._stop_all_sound)
            button.clicked.connect(menu.close)
            button.clicked.connect(stop.trigger)
            menu.addAction(stop)
        return menu

    def _switch_audio_profile(self, name: str):
        """🎧 One click from a profile to another: every source moves at once."""
        if not self.audio_device.switch_profile(name):
            return
        self.audio_device.on_activity()   # 🔇🔕 as after a settings change
        self._guard_headset_volume()       # 🎧 a headset on the new output: not too loud
        self._sync_sound_badge()
        show_toast(self, i18n.t("🎧 Audio profile: %s") % name, 2500)
