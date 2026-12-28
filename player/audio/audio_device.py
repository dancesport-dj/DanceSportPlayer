"""The sound card: which one we play into, whether we hold it, and the OS's own
sounds on it.

Split off player/window/main_audio.py as an object of its own rather than one more
MainWindow mixin: it owns its state (released? idle since when? which device?
the system-sound mute) and gets everything else it looks at handed in, so it is
built and tested without a window.
"""
import logging
import sys
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QTimer

from planner import i18n
from player.audio.mix import OutputMix
from player.audio.system_sounds import SystemSoundGuard
from shared.audio import profiles
from shared.audio.playback import (
    AUDIO_IDLE_S,
    OUTPUT_SOURCES,
    SYSTEM_DEFAULT,
    channel_pairs,
    choice_pair,
    device_id,
    match_output,
    pair_label,
)
from shared.stores import save_settings_now

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QMediaDevices, QMediaPlayer
else:
    try:
        from PySide6.QtMultimedia import QMediaDevices, QMediaPlayer
    except ImportError:
        QMediaDevices = QMediaPlayer = None

if TYPE_CHECKING:
    from player.audio.announce import DanceAnnouncer
    from player.audio.cart_voices import CartVoices
    from player.audio.pair_route import PairRoute

log = logging.getLogger("dancesport.gui.audio")

# 📝 A card waking up reports a change every second or so. Measured in a real
# session.log: 68 of 69 gaps inside a burst were 3 s or less, the longest 5 s.
OUTPUT_BURST_MS = 5000
# A card that refuses the EQ or the channel pair again within this is not
# tried once more by itself: every try is a gap in the music, and a waking card
# reports a change every second.
REFUSED_AGAIN_S = 60


class AudioDevice:
    """🔊 Put every source on its output, 🔇 hand the card back while nothing
    plays and 🔕 keep the OS's own sounds off the PA.

    `player` is None when Qt Multimedia is missing; only the system-sound half
    works then. The settings, the cartwall's voice pool and the announcer are
    read through getters: the window replaces its settings dict when a dialog
    saves, and the wall builds its pool after this exists. `devices` is
    QMediaDevices unless a test hands in its own list; `warn` tells the
    operator that a chosen output is not there. `cue` is the 🎧 pre-listen
    player (player.audio.cue_player), None without Qt Multimedia.
    The music's players get theirs from `make_route`, each the first time
    the music is put on a pair; until then they run Qt's own path."""

    # 🎚 Told on every sync whether any source's EQ (music, voice, cue) is on
    # (the big player's ♪ button lights up); None = nobody listens.
    eq_lit: Callable[[bool], None] | None = None
    # 🎚 ⚙ Settings' EQ edits, heard before OK: laid over the settings in
    # sync_eq, never written into them (None value: a key to be without).
    eq_preview: dict | None = None
    # 🔈 The card chosen for the music was pulled: told its name. True when
    # the music stopped for it, which the window then says itself; None =
    # nobody listens.
    on_card_pulled: Callable[[str], bool] | None = None

    def __init__(self, player, audio_out, *,
                 mix: OutputMix,
                 settings: Callable[[], dict],
                 cart_voices: Callable[[], CartVoices | None],
                 is_playing_mode: Callable[[], bool],
                 apply_volume: Callable[[], None],
                 system_sounds: SystemSoundGuard,
                 announcer: Callable[[], DanceAnnouncer | None] = lambda: None,
                 devices=None,
                 warn: Callable[[str], None] | None = None,
                 cue=None,
                 spare_deck: Callable[[], tuple] = lambda: (None, None),
                 make_route: Callable[[object, object], PairRoute] | None = None):
        self.player = player
        self.make_route = make_route
        # id(player) → the route of a music player (the deck, the spare deck).
        self.routes: dict[int, PairRoute] = {}
        # 🎚 The music's EQ bands (player.audio.eq.Band), None = Qt's own output.
        self.music_eq: tuple | None = None
        # source → (id of its owner, the bands it was last given): cue, announcer.
        self.eq_sent: dict[str, tuple] = {}
        self.cue = cue
        if cue is not None:
            # 🎧 The pre-listen may run on a pair of the PA's own card: its
            # start and end count for the system-sound mute and the idle clock.
            cue.media_player.playbackStateChanged.connect(
                lambda _state: self.on_activity())
            cue.on_output_lost = lambda: self._on_output_lost("cue")
        self.audio_out = audio_out
        self._mix = mix
        self._settings = settings
        self.cart_voices = cart_voices
        self.is_playing_mode = is_playing_mode
        self.apply_volume = apply_volume
        self.system_sounds = system_sounds
        self.system_sounds_unsaved = False
        self.announcer = announcer
        self.spare_deck = spare_deck
        self.warn = warn
        self.released = False
        self.idle_since: float | None = None
        self.out_id = None
        # Source → (device id, channel pair) it was last put on, and the chosen
        # outputs already reported missing (said once, until they are back).
        self.applied: dict[str, tuple[bytes, int]] = {}
        self._missing: set[str] = set()
        # Source → when its card last refused the EQ or the channel pair.
        self.refused_at: dict[str, float] = {}
        # Changes left out of the log since a burst's first line; None between bursts.
        self.burst_folded: int | None = None
        if player is not None:
            self.devices = devices or QMediaDevices
            # 🔇 Started by the silence that starts the idle clock: one look
            # when the window is over, no poll. It goes with the deck's player,
            # so it never looks at a window that is gone.
            self.idle_timer = QTimer(player if isinstance(player, QObject) else None)
            self.idle_timer.setSingleShot(True)
            self.idle_timer.timeout.connect(self._watch_idle)
            # 📝 Fixed from a burst's first line: one that never stops still
            # leaves a line in the log every window.
            self.burst_timer = QTimer(player if isinstance(player, QObject) else None)
            self.burst_timer.setSingleShot(True)
            self.burst_timer.setInterval(OUTPUT_BURST_MS)
            self.burst_timer.timeout.connect(self._close_output_burst)
            dev = self.devices.defaultAudioOutput()
            self.out_id = None if dev is None or dev.isNull() else dev.id()
            # The output was built on the default: only a choice moves it.
            if audio_out is not None:
                self.applied["music"] = (device_id(audio_out.device()), 0)
            self.sync()

    def _log_outputs_kept(self, default: str):
        """The first change of a burst gets its line at once, for the second
        it happened in; _close_output_burst gives the end and the count, so a
        stutter anywhere between the two still points here."""
        if self.burst_folded is not None:
            self.burst_folded += 1
            return
        log.info("🔊 Audio outputs changed\n"
                 "default: %s (kept)\n"
                 "outputs: %d", default, len(self.devices.audioOutputs()))
        self.burst_folded = 0
        self.burst_timer.start()

    def _close_output_burst(self):
        folded, self.burst_folded = self.burst_folded, None
        if folded:
            log.info("🔊 Audio outputs changed again\n"
                     "times: %d\n"
                     "outputs: %d", folded, len(self.devices.audioOutputs()))

    def on_outputs_changed(self):
        """A device came or went, or the default switched → put every source
        back on its output: the ones following the default move with it, a
        chosen card that was missing is taken back once it is there again."""
        if not self.player:
            return
        dev = self.devices.defaultAudioOutput()
        if dev is not None and not dev.isNull():
            if dev.id() == self.out_id:
                # The list changed around a default that stayed put. On the
                # record anyway: a stutter at the same second points here.
                self._log_outputs_kept(dev.description())
            else:
                self.out_id = dev.id()
                log.info("🔊 Default audio device changed → %s", dev.description())
        self._report_pulled_card()
        self.sync()
        # 🔕 While muted, a backend that mutes per device mutes the one
        # plugged in just now.
        if self.system_sounds.active:
            self.hold_system_sounds(True)

    def watch_default(self):
        """Poll for a change of DEFAULT output, off Windows only.

        The case the operator hits at the desk: two headsets both plugged in,
        and the output switched in the system's sound menu. On Windows
        `audioOutputsChanged` fires for that too (measured 2026-10-27, Qt
        6.11), so nothing polls there. macOS and Linux are unverified."""
        if not self.player:
            return
        dev = self.devices.defaultAudioOutput()
        if dev is not None and not dev.isNull() and dev.id() != self.out_id:
            self.on_outputs_changed()
        else:
            self._report_pulled_card()
            self.sync()

    def _report_pulled_card(self):
        """🔈 Tell the window that the card chosen for the music is gone, once
        and before the music moves to the system default: a title that plays
        stops there, or it would go on in another room."""
        choice = self._choice("music")
        want = choice.get("id")
        if (self.on_card_pulled is None or not want or want == SYSTEM_DEFAULT
                or want in self._missing
                or self._chosen_device(want, choice.get("name")) is not None):
            return
        self._keep_cue_off_music()   # first: that the music stopped stays on screen
        if self.on_card_pulled(choice.get("name") or want):
            self._missing.add(want)   # said: target() has nothing to add

    # ── 🔊 One output per source ──────────────────────────────────────────────

    def _choice(self, source: str) -> dict:
        return ((self._settings() or {}).get("audio_outputs") or {}).get(source) or {}

    def _chosen_device(self, want: str, name: str | None = None):
        """The plugged-in device with id `want` (hex) — or, renumbered by
        Windows under a new id, the one called `name` (`match_output`) — or
        None."""
        devs = {device_id(dev).hex(): dev for dev in self.devices.audioOutputs()}
        hit = match_output([(i, d.description()) for i, d in devs.items()],
                           want, name)
        return devs.get(hit) if hit else None

    def _lookup(self, source: str):
        """What target() answers, without a word about a missing card."""
        want = self._choice(source).get("id")
        if not want:
            return (self._lookup("music") if source != "music"
                    else self.devices.defaultAudioOutput())
        if want == SYSTEM_DEFAULT:
            return self.devices.defaultAudioOutput()
        return (self._chosen_device(want, self._choice(source).get("name"))
                or self.devices.defaultAudioOutput())

    def target(self, source: str):
        """The device `source` should play on: its chosen output while that is
        plugged in, else what it follows — the music the system default, every
        other source the music."""
        choice = self._choice(source)
        want = choice.get("id")
        if not want:
            return (self.target("music") if source != "music"
                    else self.devices.defaultAudioOutput())
        if want == SYSTEM_DEFAULT:
            return self.devices.defaultAudioOutput()
        dev = self._chosen_device(want, choice.get("name"))
        if dev is not None:
            self._missing.discard(want)
            return dev
        if want not in self._missing:
            self._missing.add(want)
            name = choice.get("name") or want
            log.warning("🔈 Chosen audio output not connected\n"
                        "source: %s\n"
                        "output: %s\n"
                        "playing on: the system default", source, name)
            if self.warn is not None:
                self.warn(i18n.t("🔈 %s is not connected — playing on the "
                                  "system default until it is back.") % name)
        return self.devices.defaultAudioOutput()

    def pair(self, source: str) -> int:
        """🔀 The channel pair `source` plays on, 0 for the whole device. A
        source following the music is on the music's pair; one following the
        system default, or whose chosen card is missing (the default it
        falls back to is not that card) or lacks that pair right now, is on
        all of it."""
        choice = self._choice(source)
        want = choice.get("id")
        if not want and source != "music":
            return self.pair("music")
        if not want or want == SYSTEM_DEFAULT:
            return 0
        dev, pair = self._chosen_device(want, choice.get("name")), choice_pair(choice)
        return pair if dev is not None and pair < channel_pairs(dev) else 0

    def cue_device(self):
        """🎧 The pre-listen output, or None when none is chosen (pre-listen
        is off — it follows nothing). A chosen card that is not plugged in
        falls back to the system default, as its warning says."""
        choice = ((self._settings() or {}).get("audio_outputs") or {}).get("cue") or {}
        if not choice.get("id"):
            return None
        return self.target("cue")

    def switch_profile(self, name: str) -> bool:
        """🎧 Put every source on profile `name`'s outputs at once (see
        shared.audio.profiles). False, with nothing moved, for a name that
        does not exist. A save that does not land still switches: the choice
        holds until the app closes."""
        settings = self._settings()
        if settings is None or not profiles.switch_profile(settings, name):
            return False
        saved = save_settings_now(settings)
        log.info("🎧 Audio profile switched\n"
                 "profile: %s\n"
                 "rehearsal: %s\n"
                 "saved: %s", name, profiles.is_private(settings, name), saved)
        self.sync()
        return True

    def rehearsal_profile(self) -> str | None:
        """🔇 The active profile's name while it is a rehearsal one (the hall
        hears nothing), else None — for the warnings in 🚦 Ready? and on
        entering Playing mode."""
        settings = self._settings()
        if not settings or not profiles.is_private(settings):
            return None
        return profiles.active_profile(settings)

    def unplugged(self) -> list[tuple[str, str]]:
        """(source, name) of every chosen output that is not plugged in now,
        🎧 pre-listen included — for 🚦 Ready?, so it warns nothing."""
        if not self.player:
            return []
        out = []
        for source in (*OUTPUT_SOURCES, "cue"):
            choice = self._choice(source)
            want = choice.get("id")
            if (want and want != SYSTEM_DEFAULT
                    and self._chosen_device(want, choice.get("name")) is None):
                out.append((source, choice.get("name") or want))
        return out

    def music_card(self) -> str | None:
        """🔊 The name of the card chosen for the music while it is plugged
        in, for the status bar's badge — None on the system default, with
        nothing chosen, or while the card is missing. A look: it warns
        nothing and moves nothing."""
        if not self.player:
            return None
        choice = self._choice("music")
        want = choice.get("id")
        if not want or want == SYSTEM_DEFAULT:
            return None
        dev = self._chosen_device(want, choice.get("name"))
        return None if dev is None else dev.description()

    def music_output_name(self) -> str:
        """The name of the output the music plays on right now — the chosen
        card, or the system default it follows. "" without one."""
        if not self.player:
            return ""
        dev = self.target("music")
        return "" if dev is None or dev.isNull() else dev.description()

    def music_output_state(self) -> tuple[float, int | None]:
        """(system volume slider 0..1, Windows form factor) of the music's
        output. The slider is the other half of how loud it is in the ears, 1.0
        where it cannot be read; the form factor says headphones / headset /
        line level / speakers and is None off Windows. Windows reads the very
        device; macOS and Linux the default output."""
        if not self.player:
            return 1.0, None
        form = None
        try:
            if sys.platform == "win32":
                from player.audio.master_volume_win32 import endpoint_info
                dev = self.target("music")
                raw = b"" if dev is None or dev.isNull() else bytes(dev.id().data())
                level, form = endpoint_info(raw.decode("utf-8", "ignore"))
            elif sys.platform == "darwin":
                from player.audio.master_volume_mac import master_volume
                level = master_volume()
            else:
                from player.audio.master_volume_linux import master_volume
                level = master_volume()
        except (ImportError, OSError, ValueError):
            return 1.0, None
        return (1.0 if level is None else level), form

    def single_output(self) -> bool:
        """Whether this machine has one audio output at most — then there is
        no other card for 🎧 pre-listen, and the music's is its default."""
        return len(self.devices.audioOutputs()) <= 1

    def cue_on_music(self) -> bool:
        """Whether a 🎧 pre-listen would be refused right now: its output, or
        the default it falls back to, is the one the music plays on — and
        another one exists to choose. Never on a rehearsal profile: there the
        music is on the headphones too, so the preview shares nothing with a
        hall."""
        return self._music_is_on(self._lookup("cue"), self.pair("cue"))

    def _music_is_on(self, device, pair: int) -> bool:
        """cue_on_music(), for a pre-listen on `pair` of `device`."""
        if (not self.player or not self._choice("cue").get("id")
                or self.single_output() or self.rehearsal_profile()):
            return False
        music = self._lookup("music")
        if device is None or music is None:
            return False
        return (device_id(device), pair) == (device_id(music), self._music_pair())

    def _music_pair(self) -> int:
        """pair("music"), or 0 once the card refused it."""
        route = self.routes.get(id(self.player))
        return 0 if route is not None and not route.pair else self.pair("music")

    def cue_refusal(self) -> str:
        """Why a pre-listen may not play while cue_on_music()."""
        if any(source == "cue" for source, _name in self.unplugged()):
            return i18n.t("🎧 The pre-listen output is not connected, and "
                          "the system default is the music's own output.")
        return i18n.t("🎧 Pre-listen refused — its output is the one "
                      "the music plays on. Choose another in ⚙ Settings.")

    def _cue_over_music(self) -> bool:
        """Whether a running pre-listen is heard where the music is. It counts
        where it is, not where the settings would put the next one: a card
        that is gone hands over to the system default, one that lost the pair
        plays on all of itself."""
        if self.cue is None or self.cue.path is None:
            return False
        device, pair = self.cue.place
        for plugged in self.devices.audioOutputs():
            if device_id(plugged) == device_id(device):
                return self._music_is_on(
                    plugged, pair if pair < channel_pairs(plugged) else 0)
        return self._music_is_on(self.devices.defaultAudioOutput(), 0)

    def _keep_cue_off_music(self) -> None:
        """A running pre-listen heard where the music is stops: a new one would
        be refused as well."""
        if self.cue is None or not self._cue_over_music():
            return
        self.cue.stop()
        log.warning("🎧 Pre-listen stopped: its output is the music's now")
        if self.warn is not None:
            self.warn(self.cue_refusal())

    def cue_shares_music(self) -> bool:
        """Whether 🎧 pre-listen is left on "Same as the music" while another
        output exists to choose: then every preview is heard where the music
        is, 📚 and 🏆 on the pre-listen player, the rest on the deck's. Not on
        a rehearsal profile, where that is the headphones."""
        return (bool(self.player) and not self._choice("cue").get("id")
                and not self.single_output() and not self.rehearsal_profile())

    def _route(self, player, out, pair: int) -> PairRoute | None:
        """🔀 A music player's route, built the first time it is put on a
        channel pair or through the 🎚 EQ; None for one that never was."""
        route = self.routes.get(id(player))
        if route is None and (pair or self.music_eq is not None):
            if self.make_route is None:
                from player.audio.pair_route import PairRoute
                self.make_route = PairRoute
            route = self.routes[id(player)] = self.make_route(player, out)
            route.on_gave_up = lambda: self._on_output_lost("music")
        return route

    def _hold(self, player, out, on: bool):
        """Take a music player's card (`on`) or let go of it."""
        route = self.routes.get(id(player))
        if route is None:
            player.setAudioOutput(out if on else None)
        elif on:
            route.restore()
        else:
            route.release()

    def _sink(self, source: str, pair: int):
        """What takes a device and channel pair for `source`, or None while
        it does not exist (the wall's pool and the announcer are built after
        this)."""
        if source == "music":
            route = self._route(self.player, self.audio_out, pair)
            if route is not None:
                return route.set_device
            return lambda dev, _pair: self.audio_out.setDevice(dev)
        owner = self.cart_voices() if source == "cartwall" else self.announcer()
        if owner is None:
            return None
        owner.on_output_lost = lambda: self._on_output_lost(source)
        return owner.set_device

    def _on_output_lost(self, source: str):
        """`source`'s card refused the EQ or the channel pair, and it plays on
        the whole device without them. What it was last given is forgotten, so
        the next output or settings change puts it back. Not from here: a card
        that keeps refusing would be tried in a loop."""
        refused_over_music = source == "cue" and self._cue_over_music()
        self._keep_cue_off_music()
        if refused_over_music:
            # It plays nowhere now. The route dropped its EQ as well.
            self.eq_sent.pop("cue", None)
            return
        now = time.monotonic()
        last, self.refused_at[source] = self.refused_at.get(source), now
        if last is not None and now - last < REFUSED_AGAIN_S:
            return
        self.applied.pop(source, None)
        self.eq_sent.pop(source, None)
        if source == "music":
            self.music_eq = None
        dev = self._lookup(source)
        if self.warn is not None and dev is not None:
            self.warn(i18n.t("🔈 %s refused the channel pair or the equalizer — "
                              "playing on the whole device without them.")
                      % dev.description())

    def sync(self):
        """Put every source on its target, touching only those that moved:
        moving an output re-opens the card."""
        if not self.player:
            return
        # ⏩ The music's tempo engine; sync_eq taps the music for an app's own.
        # Also asks ffmpeg for its filters here, once: the audio thread never waits.
        from player.audio import stretch_engines
        stretch_engines.set_engine(
            (self._settings() or {}).get("tapped_tempo_engine") or stretch_engines.DEFAULT)
        for source in OUTPUT_SOURCES:
            dev = self.target(source)
            if dev is None or dev.isNull():
                continue
            pair = self.pair(source)
            key = (device_id(dev), pair)
            if self.applied.get(source) == key:
                continue
            sink = self._sink(source, pair)
            if sink is None:
                continue
            sink(dev, pair)
            self.applied[source] = key
            log.info("🔊 Audio output set\n"
                     "source: %s\n"
                     "output: %s\n"
                     "channels: %s", source, dev.description(),
                     pair_label(pair) if pair else "the whole device")
        self._keep_cue_off_music()
        self.sync_eq()

    def swap_deck(self, player, audio_out):
        """🔀 A crossfade made the other player the deck: the music is that
        one's output now, and it goes on the music's device."""
        self.player, self.audio_out = player, audio_out
        self.applied.pop("music", None)
        self.sync()
        self._eq_on(player, audio_out)   # idle until the next title: at once

    # ── 🎚 The music's EQ ────────────────────────────────────────────────────

    def _set_music_eq(self, bands) -> None:
        """🎚 The music's EQ on the deck and the spare deck: a tuple of
        player.audio.eq.Band, () for the A/B bypass, None for Qt's own
        output. Heard at once, on the title playing (PairRoute.set_eq)."""
        self.music_eq = None if bands is None else tuple(bands)
        if self.player is None:
            return
        self._eq_on(self.player, self.audio_out)
        spare, spare_out = self.spare_deck()
        if spare is not None and spare_out is not None:
            self._eq_on(spare, spare_out)

    def sync_eq(self) -> None:
        """🎚 Every source's EQ as the settings have it: the music, the
        announcements, the pre-listen. Part of `sync`, so a settings change
        or a moved output brings it along; the announcer keeps it for its
        player, built on first use."""
        if self.player is None:
            return
        from planner.playing import equalizer as eq_settings
        from player.audio import eq, stretch_engines
        settings = self._settings() or {}
        if self.eq_preview is not None:
            settings = {**settings, **self.eq_preview}
            settings = {k: v for k, v in settings.items() if v is not None}
        music = eq.bands_for(settings, "music")
        if self.eq_lit is not None:
            self.eq_lit(any(eq.bands_for(settings, s) is not None
                            for s in eq_settings.SOURCES))
        if music is None and stretch_engines.taps_music() and eq.available():
            music = ()   # the EQ path as it is: the app makes the tempo
        if music != self.music_eq:
            self._set_music_eq(music)
        # Only a change goes out: sync runs on every output event.
        for source, owner in (("cue", self.cue), ("announcer", self.announcer())):
            if owner is None:
                continue
            bands = eq.bands_for(settings, source)
            if self.eq_sent.get(source, (id(owner), None)) != (id(owner), bands):
                owner.set_eq(bands)
                self.eq_sent[source] = (id(owner), bands)

    def _eq_on(self, player, out):
        route = self._route(player, out, 0)
        if route is not None:
            route.set_eq(self.music_eq)

    # ── 🔇 Handing the sound device back while nothing plays ─────────────────

    def busy(self) -> bool:
        """True while anything of ours is — or is about to be — audible: the
        deck (playing OR paused; a pause is resumed, not ended), a cartwall
        pad, an announcement being spoken, a pre-listen."""
        if self.player is None:
            return True
        stopped = QMediaPlayer.PlaybackState.StoppedState
        if self.player.playbackState() != stopped:
            return True
        if (self.cue is not None
                and self.cue.media_player.playbackState() != stopped):
            return True
        voices = self.cart_voices()
        if voices is not None and voices.playing_keys():
            return True
        return "announce" in self._mix.duck_reasons

    def _watch_idle(self):
        """Hand the sound card back once everything has been silent for
        `_AUDIO_IDLE_S`. Called whenever something starts or stops being
        audible (see `on_activity`); the silence that starts the clock sets
        `_idle_timer` to look again when the window is over.

        An onboard output un-mutes its analogue stage the moment an app opens
        it, and the PA carries that hiss all evening — it starts with the app
        and stops when the app closes, playing or not. Nothing in the audio
        path can filter it out: it is added AFTER the converter, downstream of
        every sample we produce. Not holding the device open is the only cure,
        which is why this is a device question and not a volume one."""
        if self.player is None:
            return
        if not (self._settings() or {}).get("release_audio_idle"):
            self.idle_since = None
            self.idle_timer.stop()
            if self.released:
                self.ensure()   # switched off mid-evening
            return
        if self.busy():
            self.idle_since = None
            self.idle_timer.stop()
            return
        now = time.monotonic()
        if self.idle_since is None:
            self.idle_since = now
        left = AUDIO_IDLE_S - (now - self.idle_since)
        if left <= 0:
            self.release()
        else:
            # A coarse timer may fire a little early: then it looks again.
            self.idle_timer.start(int(left * 1000) + 1)

    def release(self):
        """Let go of the output — every player at once, because one of them
        holding it is enough to keep the hiss on the PA."""
        if self.released or self.player is None:
            return
        self.released = True
        self._hold(self.player, self.audio_out, False)
        voices = self.cart_voices()
        if voices is not None:
            voices.release_outputs()
        # Both built on first use — and from then on holding the card too.
        spare, spare_out = self.spare_deck()
        if spare is not None:
            self._hold(spare, spare_out, False)
        announcer = self.announcer()
        if announcer is not None:
            announcer.release_outputs()
        log.info("🔇 Sound device handed back\n"
                 "after: %.0f s of silence", AUDIO_IDLE_S)

    def ensure(self):
        """Take the device back before anything can be heard.

        Hung on the players' own playbackStateChanged rather than on the
        thirteen places that call play(): a title that starts silently because
        one path forgot to ask is the one failure this feature must not have."""
        if not self.released or self.player is None:
            return
        self.released = False
        self._hold(self.player, self.audio_out, True)
        voices = self.cart_voices()
        if voices is not None:
            voices.restore_outputs()
        spare, spare_out = self.spare_deck()
        if spare is not None and spare_out is not None:
            self._hold(spare, spare_out, True)
        announcer = self.announcer()
        if announcer is not None:
            announcer.restore_outputs()
        self.apply_volume()
        self.idle_since = None
        log.info("🔊 Sound device taken back for the next title")

    def on_playback_state(self, state):
        """Whatever starts a title — a deck row, ⏯, the presenter —
        the device is back before its first sample is due."""
        if state != QMediaPlayer.PlaybackState.StoppedState:
            self.ensure()
        self.on_activity()

    def on_activity(self):
        """🔇🔕 Something started or stopped being audible — a player, a pad,
        an announcement — or ⚙ Settings was saved: the idle clock and the
        system-sound mute look again. They have no poll of their own."""
        self.watch_system_sounds()
        self._watch_idle()

    # ── 🔕 The OS's own sounds off the PA ─────────────────────────────────────

    def watch_system_sounds(self):
        """Mute the System Sounds session all through Playing mode — the gaps
        between dances go out over the PA too — and whenever anything of ours
        is audible in planning. Called from `on_activity` and the mode
        switch; `player.audio.system_sounds` does the muting."""
        want = (bool((self._settings() or {}).get("mute_system_sounds", True))
                and (self.is_playing_mode() or self.busy()))
        self.hold_system_sounds(want)

    def hold_system_sounds(self, on: bool):
        if self.system_sounds_unsaved:
            on = False
        if self.system_sounds.hold(on):
            # The OS keeps the change after we are gone: a crash must be able
            # to find out on the next start what is still to be put back.
            settings = self._settings()
            record = self.system_sounds.record
            if settings.get("system_sounds_muted") == record:
                return   # already on disk as it is: nothing new to write
            if record is None:
                settings.pop("system_sounds_muted", None)
            else:
                settings["system_sounds_muted"] = record
            if not save_settings_now(settings) and record is not None:
                # Nothing on disk says what to put back, so a crash would
                # leave the OS muted for good: lift it, and stay off.
                log.warning("🔕 System Sounds left unmuted\n"
                            "reason: the settings could not be saved")
                self.system_sounds_unsaved = True
                self.system_sounds.hold(False)
                settings.pop("system_sounds_muted", None)
