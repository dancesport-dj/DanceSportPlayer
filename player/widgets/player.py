"""The big bottom player bar and the hover preview overlay.

Extracted from dancesport_gui.py (view split): BigPlayerWidget and
PreviewOverlay. The card's parts are built in player/widgets/player_setup.py;
the sliders, colours and format helpers both use are in
player/widgets/player_parts.py.
"""
import logging
import math
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, cast

import shiboken6
from PySide6.QtCore import (
    QEvent,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtWidgets import (
    QBoxLayout,
    QFrame,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from player.audio.mix import DESK_DUCK_PCT
from player.widgets.artwork import cover
from player.widgets.player_aux import PauseRowMixin
from player.widgets.player_layout import PlayerLayoutMixin
from player.widgets.player_parts import (
    ART_PX,
    CARD_INK,
    COUNTDOWN_CSS,
    WAIT_COUNT_CSS,
    duck_icon,
    fmt_ms,
    heard_percent,
    takt_text,
)
from player.widgets.player_setup import BigPlayerSetupMixin
from player.widgets.player_tempo import TempoPitchMixin
from player.widgets.preview_overlay import PreviewOverlay  # noqa: F401 (moved; kept importable here)
from shared.appearance.icons import (
    WARN,
    icon,
)
from shared.appearance.icons import (
    html as icon_html,
)
from shared.appearance.icons import (
    pixmap as icon_pixmap,
)

if TYPE_CHECKING:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
    HAS_MULTIMEDIA = True
else:
    try:
        from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
        HAS_MULTIMEDIA = True
    except ImportError:
        QAudioOutput = QMediaPlayer = None
        HAS_MULTIMEDIA = False

log = logging.getLogger("dancesport.gui.player")

class BigPlayerWidget(BigPlayerSetupMixin, TempoPitchMixin, PlayerLayoutMixin, PauseRowMixin, QFrame):
    """UltraMixer-style master player docked on top of the Playing-mode panel:
    big readable title + elapsed/remaining time, full-width seek bar and large
    transport buttons — everything sized for a quick glance from a standing
    position at the tournament desk. Drives the shared QMediaPlayer."""

    prevRequested = Signal()   # ⏮ → previous song row of the active deck
    nextRequested = Signal()   # ⏭ → next song row of the active deck
    toStartRequested = Signal()   # ⏮ 0:00 → the ↩ mark of the last stop goes
    tempoResetModeChanged = Signal(bool)   # ↺ checkbox → MainWindow persists it
    tsoModeChanged = Signal(bool)          # TSO toggle → auto-equalize the heat tempo
    gemuetlichModeChanged = Signal(bool)   # 🛋 toggle → hold the dance to its top tempo
    tempoApplied = Signal()                # rate changed → the ⏳ limit moves with it
    tempoChanging = Signal(float, float, int)   # (old, new, position ms) just before
    loopModeChanged = Signal(bool)         # 🔁 toggled → the ⏳ limit goes full / comes back
    eqRequested = Signal(object, str)      # 🎚 → MainWindow opens the EQ card (anchor, tab)
    extendPauseRequested = Signal()        # ⏱➕ → lengthen the running auto-advance pause
    toPauseRequested = Signal()            # ⏸♪ → end this song now, jump to the pause music
    fadeOutRequested = Signal()            # 🔉↓ → fade the playing song out now
    louderAtTop = Signal()                 # + at 100 % → give back 1 dB of the title's cut
    panicRequested = Signal()              # 🛑 → fade to silence and HOLD (no advance)
    duckPressed = Signal()                 # 🔉 → full → duck → mute on everything audible
    duckLifted = Signal()                  # 🔉 a hand on the slider ended a duck or a mute
    fileDropped = Signal(str)              # a track dropped onto the card → play it
    # Floor seconds the main deck has played at a file position: MainWindow
    # books what the 🔇 skip jumped over and the tempo's history. None: the
    # position at the current rate.
    floor_secs_at: Callable[[int], float] | None = None
    # ↩ The file second the title was started from: the elapsed clock and
    # the ⏳ label count on from it. None: from 00:00.
    start_ms: Callable[[], int] | None = None
    eq_on = False   # 🎚 the music's EQ is on (set_eq_on)

    def __init__(self, player: QMediaPlayer, audio_out=None,
                 get_vol: Callable[[], float] | None = None,
                 set_vol: Callable[[float], None] | None = None,
                 parent=None, cache_of: Callable[[], object] | None = None):
        super().__init__(parent)
        self.player = player
        # Volume goes through MainWindow's base-volume factor so the fade-out
        # ramp and the loudness gain stay multiplied in (same wiring as the
        # preview overlay); the 🔉 duck is a factor of its own over there, so
        # the card and the overlay always show the same state.
        self.audio_out = audio_out
        self.get_vol = get_vol or (audio_out.volume if audio_out else (lambda: 1.0))
        self.set_vol = set_vol or (audio_out.setVolume if audio_out else (lambda _v: None))
        self.tempo_player = player   # the fader always targets the MAIN player
        self.ducked = False
        self._muted = False   # 🔇 the duck button's third state
        self.pull = 1.0      # 🎛 a pad's or a voice's pull on the music, 1 = none
        self.dragging = False
        self.drag_void = False   # another title loaded under the held handle
        self.full_title = ""
        self.dur = 0  # the track's real duration (slider max may be a limit)
        # Set by MainWindow: after a 🏁 round-end stop the ⏯ button starts
        # the next round's first song (returns True when it handled the tap).
        self.resume_cb: Callable[[], bool] | None = None
        # Walking text for a title or subtitle wider than its label (started
        # by _walk_if_needed).
        self.marquee_pos = 0
        self.sub_pos = 0
        self.marquee = QTimer(self)
        self.marquee.setInterval(300)
        self.marquee.timeout.connect(self._marquee_step)
        self._build_skin()

        # The blocks below stand in a body of their own, so the whole
        # arrangement can be swapped for the wide one (see set_wide) without
        # the frame, its skins or its wiring noticing.
        outer = self.outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.wide = False
        self.extra = None            # guest in the wide strip's middle
        self.lead = None             # …and in its bottom-right corner
        self.body = QWidget()
        outer.addWidget(self.body)

        self._build_head()
        # The title's room changes without the card changing size too — the
        # cover coming in, the wide strip handing its middle to the mode panel.
        self._title.installEventFilter(self)
        self.sub.installEventFilter(self)
        self._build_aux_buttons()
        self._build_time()
        self._build_seek(cache_of)
        self._build_transport()
        self._build_aux_row()
        self._build_volume()
        self.set_duck_level(DESK_DUCK_PCT)   # until ⚙ Settings says otherwise
        self._build_tempo()
        self._name_controls()

        # The decks own Space / Ctrl+←→ shortcuts — never steal keyboard focus.
        self._relayout()
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        # Drop a track from a deck / the library onto the card to play it.
        self.setAcceptDrops(True)

        player.durationChanged.connect(self._on_duration)
        player.positionChanged.connect(self._on_position)
        player.playbackStateChanged.connect(self._on_state)
        self.set_now("")

    # ── Fed by MainWindow on every play/stop ──

    def set_deck(self, player: QMediaPlayer):
        """🔀 A crossfade made the second player the deck: the card and the
        tempo fader both follow it from now on."""
        self.tempo_player = player
        self.set_player(player)

    def set_player(self, player: QMediaPlayer):
        """Retarget the card (seek bar, times, ⏯) to another QMediaPlayer —
        the 🔀 crossfade hands it the title coming in."""
        if player is self.player:
            return
        # Another player, another timeline — the 🐂 marks of the song that was
        # on the bar mean nothing on the other one (or back again).
        self.set_pd_marks([])
        self.set_waveform_track(None)
        old = self.player
        old.durationChanged.disconnect(self._on_duration)
        old.positionChanged.disconnect(self._on_position)
        old.playbackStateChanged.disconnect(self._on_state)
        self.player = player
        player.durationChanged.connect(self._on_duration)
        player.positionChanged.connect(self._on_position)
        player.playbackStateChanged.connect(self._on_state)
        self._on_duration(player.duration())
        self._on_position(player.position())
        self._on_state(player.playbackState())

    def set_now(self, title: str, subtitle: str = "", status: str = "",
                sub_icon: str = ""):
        """Show the playing song; title '' → idle, displaying `status` (e.g.
        the auto-advance pause) or 'No song selected'. `sub_icon` is a shared.appearance.icons
        name painted in front of the subtitle (the pause state)."""
        self.full_title = title or status or "No song selected"
        self.marquee_pos = 0
        if self.waiting:            # another title: no wait's stats to give back
            self.waiting = False
            self.set_countdown("")
            self._pull_countdown_in(False)   # …but the row back (review 4.B)
        # A real title means a song is playing → offer ⏸♪ jump-to-pause; an
        # empty title is idle (status set), so hide it.
        self.has_song = bool(title)
        self._refresh_aux_buttons()
        if title:
            self._title.setStyleSheet(
                "font-size:13px; font-weight:bold; color:#eef3fb;")
            # The idle branch below zeroed the length. A 🔁 title reloads the
            # SAME file, which sends no new durationChanged — so ask for it,
            # or the seek bar stays 0 long and every drag lands on 0.
            self._on_duration(self.player.duration())
        else:
            self._title.setStyleSheet(
                "font-size:13px; font-style:italic; color:#6e87ad;")
            self.slider.setRange(0, 0)
            self.elapsed.setText("00:00")
            self.remaining.setText("-00:00")
            self.gain_lbl.setText("")
            self.gain_icon.setVisible(False)
            self.dur = 0
            self.limit_ms = None
            self.limit_to_end = False
            self.limit_lbl.setText("")
            self.takt = None
            self._refresh_tempo_lbl()
            self._stop_end_flash()
            self.set_next_up("")   # nothing running → nothing "next"
            self.set_pd_marks([])
            self.set_waveform_track(None)
        if sub_icon:
            self.sub_icon.setPixmap(icon_pixmap(sub_icon, 12, "#8fa3c4"))
        self.sub_icon.setVisible(bool(sub_icon))
        self.full_sub = subtitle
        self.sub_pos = 0
        self._elide_sub()
        # The fade-out / aux buttons may have just (un)hidden, so the subtitle's
        # width changes only after the layout settles — re-elide on the next tick.
        QTimer.singleShot(0, self._elide_sub)
        self._elide_title()

    def set_pause_available(self, on: bool):
        """⏸♪ only works when there IS a between-songs pause to jump into.

        With 'Pause between songs' unticked the button would end the song and
        then report that nothing happened — so it is not shown at all."""
        self.pause_avail = bool(on)
        self._refresh_aux_buttons()

    def set_artwork_enabled(self, on: bool):
        """🖼 Show the cover next to the title, or give the width back."""
        self.art_on = bool(on)
        self.art.setVisible(self.art_on)
        self._refresh_artwork()

    def set_waveform_enabled(self, on: bool):
        """〰 Show the title's waveform in place of the seek bar, or the seek
        bar again: the strip seeks on a click over the same stretch, so never
        both. Off, nothing is decoded; on, the title already playing loads."""
        self.wave_on = bool(on)
        self.wave.setVisible(self.wave_on)
        self.slider.setVisible(not self.wave_on)
        self._load_wave()

    def set_waveform_track(self, track: Path | None):
        """The file whose outline the strip draws; None clears the strip."""
        self.wave_path = str(track) if track is not None else None
        self.moved_by_hand = False
        # A drag held over the title that was on the bar would seek this one
        # when it lets go: the seek bar's release seeks nothing now, and a
        # scrub on the strip just ends.
        if self.dragging:
            self.drag_void = True
        self.wave.cancel_scrub()
        if self.wave_path is None:
            self.wave.set_outline(None)
            self.set_wave_overlay([], None)
            return
        self._load_wave()

    def prepare_waveform(self, track: Path):
        """Measure the outline of the title that comes next, so its strip is
        there when it starts."""
        if self.wave_on:
            self.wave_loader.prepare(track)

    def _load_wave(self):
        if not self.wave_on or self.wave_path is None:
            return
        self.wave.set_outline(self.wave_loader.request(Path(self.wave_path)))

    def _on_wave_ready(self, key: str, outline, covers_ms: int | None = None):
        if key == self.wave_path:
            self.wave.set_outline(outline, covers_ms)

    def set_wave_overlay(self, silences_secs, fade_start_ms, start_ms=0,
                         fade_in_end_ms=None):
        """The 🔇 spans the player skips and where the ⏳ fade-out begins (file
        time, ms; None = no timed fade) — and ⏩ where the title starts and 🌅
        its fade-in is through (None = no fade-in). Once the operator has
        moved the playhead, the start line marks nothing and stays away."""
        self.wave.set_silences(silences_secs)
        self.wave.set_fade_start(fade_start_ms)
        if self.moved_by_hand:
            start_ms, fade_in_end_ms = 0, None
        self.wave.set_start(start_ms, fade_in_end_ms)

    def set_artwork(self, track: Path | None, playlist: Path | None = None):
        """The track now playing and the playlist it came from — the picture is
        the playlist's if it has one, the track's own cover otherwise."""
        self.art_track = track
        self.art_list = playlist
        self._refresh_artwork()

    def _refresh_artwork(self):
        if not self.art_on:
            return
        if self.art_track is None:
            self.art.clear()
            return
        self.art.setPixmap(cover(self.art_track, self.art_list, ART_PX,
                                 self.art.devicePixelRatioF()))

    def set_gain(self, factor: float):
        """Show the R128 equalization gain of the playing track (1.0 → none)."""
        if abs(factor - 1.0) < 0.005:
            self.gain_lbl.setText("")
            self.gain_icon.setVisible(False)
            return
        db = 20 * math.log10(factor) if factor > 0 else 0.0
        self.gain_lbl.setText(f"{db:+.1f} dB")
        self.gain_icon.setVisible(True)

    def set_takt(self, takt: int | None):
        """Filename takt (bars/min) of the playing track — lets the tempo
        label show the resulting takt next to the percentage."""
        self.takt = takt
        self._refresh_tempo_lbl()

    def set_current_dance(self, dance: str | None):
        """Playing track's dance code — feeds the ♪ Takt overlay's Sollwert
        default. A no-op until that overlay has been opened at least once."""
        self.current_dance = dance
        if self.takt_overlay is not None:
            self.takt_overlay.set_dance(dance)

    def _on_tools_clicked(self):
        """♪: a click closes the tempo check or the EQ it opened, then
        offers both again."""
        from player.widgets.floating_card import FloatingCard
        btn = self.tools_btn
        open_cards = [c for c in btn.window().findChildren(FloatingCard)
                      if c.isVisible() and c.anchor() is btn]
        for card in open_cards:
            card.closeRequested.emit()
        self.tools_menu.popup(btn.mapToGlobal(btn.rect().bottomLeft()))

    def set_eq_on(self, on: bool):
        """🎚 An equalizer tab is on (AudioDevice.eq_lit): ♪ lights up."""
        self.eq_on = on
        self._light_tools()

    def _light_tools(self):
        """♪ in the TSO blue while the tempo check is open or the EQ is on."""
        lit = self.takt_act.isChecked() or self.eq_on
        if bool(self.tools_btn.property("lit")) == lit:
            return
        self.tools_btn.setProperty("lit", lit)
        self.tools_btn.style().unpolish(self.tools_btn)
        self.tools_btn.style().polish(self.tools_btn)

    def _toggle_takt_overlay(self, on: bool):
        self._light_tools()
        if on:
            if self.takt_overlay is None:
                from player.widgets.takt_meter import TaktMeterOverlay
                self.takt_overlay = TaktMeterOverlay()
                self.takt_overlay.closeRequested.connect(
                    lambda: self.takt_act.setChecked(False))
                self.takt_overlay.applyRequested.connect(
                    self._apply_takt_correction)
                self.takt_overlay.set_dance(self.current_dance)
            self.takt_overlay.show_near(self.tools_btn)
        elif self.takt_overlay is not None:
            self.takt_overlay.hide()

    def set_countdown(self, text: str):
        """Mirror the auto-advance pause countdown onto the card (MainWindow
        only feeds it while a pause is running — see _set_countdown)."""
        self.countdown_lbl.setText(text or "")
        self.countdown_lbl.setVisible(bool(text))

    def set_wait(self, label: str, count: str):
        """🐂 The wait before the music, where the title's stats stand:
        `label` says what is coming, `count` runs in the pause's gold — the
        way the auto-advance pause shows. Marcel: the long line beside the
        stats "cant be seen". '' gives the stats back."""
        if label:
            if not self.waiting:
                self.waiting = True
                self.stats_sub = self.full_sub
                self._pull_countdown_in(True)
            self.full_sub = label
            self.set_countdown(count)
        elif self.waiting:
            self.waiting = False
            self.full_sub = self.stats_sub
            self.set_countdown("")
            self._pull_countdown_in(False)
        else:
            return
        self.sub_pos = 0
        self._elide_sub()

    def _pull_countdown_in(self, on: bool):
        """During the wait the words take only their own width and the
        seconds the slack, so they read on as one "PD T60 in 5 s" (Marcel:
        "the PD in is now with a gap"), in the words' own font ("not complety
        align with pd t60 in text"). Afterwards the stats get the row's
        stretch back and the pause countdown its own font."""
        self.countdown_lbl.setStyleSheet(WAIT_COUNT_CSS if on else COUNTDOWN_CSS)
        self.sub.setSizePolicy(
            QSizePolicy.Policy.Preferred if on else QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred)
        self.sub_row.setStretchFactor(self.sub, 0 if on else 1)
        self.sub_row.setStretchFactor(self.countdown_lbl, 1 if on else 0)

    def played_takt(self) -> str:
        """The takt the track plays at, pitch included, as the tempo label
        prints it ("T60"); '' without a filename takt."""
        if not self.takt:
            return ""
        return f"T{takt_text(self.takt * (1.0 + self.tempo.value() / 1000.0))}"

    def set_pause_active(self, on: bool):
        """Between-songs pause on/off: swaps the card's context buttons
        (⏸♪ jump-to-pause while playing ↔ ⏱➕ extend while paused) and clears
        the pause countdown when the pause ends."""
        self.is_paused = bool(on)
        if not self.is_paused:
            self.set_countdown("")
        self._refresh_aux_buttons()

    # ── Drag a track onto the card to play it ──

    @staticmethod
    def _dropped_path(md) -> str:
        """Pull a local file path out of a drop's mime data (deck/library drags
        set both file URLs and a plain-text path fallback)."""
        for u in md.urls():
            if u.isLocalFile():
                return u.toLocalFile()
        if md.hasText():
            first = md.text().strip().splitlines()
            if first:
                return first[0].strip()
        return ""

    def dragEnterEvent(self, event):
        if self._dropped_path(event.mimeData()):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if self._dropped_path(event.mimeData()):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        path = self._dropped_path(event.mimeData())
        if path:
            event.acceptProposedAction()
            self.fileDropped.emit(path)
        else:
            super().dropEvent(event)

    def set_pause_music(self, on: bool):
        """🎶 The pause music plays between two titles: a cartwall pad at its
        own tempo, so the tempo greys out until the next title starts. The
        volume stays: Marcel sets the next title's level meanwhile ("We
        sometimes need to adjust main volume in this time")."""
        on = bool(on)
        if on == getattr(self, "pause_music", False):
            return
        self.pause_music = on
        why = i18n.t("The pause music is a cartwall pad: it plays at its\n"
                     "own tempo. Back with the next title.")
        for w in (self.tempo, self.tempo_down_btn, self.tempo_up_btn):
            if on:
                w.setProperty("tip_before_pause", w.toolTip())
                w.setToolTip(why)
            else:
                w.setToolTip(w.property("tip_before_pause") or "")
            w.setEnabled(not on)
        self._sync_duck_tip()

    # 🔁 with the play length kept: the operator answered "play length" to the
    # box the window asks. False is the default and what an unasked loop means.
    _loop_cut = False

    # ── Master volume ──

    def _on_vol_changed(self, v: int):
        """The slider shows what is heard, so a hand on it sets that: the
        master goes there and a duck or a mute is over, and so is a pad's pull
        on the music: `v` is what is heard."""
        pulled = self.pull < 1.0
        self.pull = 1.0
        self.set_vol(v / 100.0)
        if self.ducked or pulled:
            self.duckLifted.emit()
        self._refresh_vol_lbl()

    def flash_cut_back(self):
        """+ at 100 % gave back some of the title's cut: light the + in the
        dB readout's yellow for a moment, so the click reads as that."""
        self._light_plus(True)
        self.cut_back_timer.start()

    def _light_plus(self, on: bool):
        self.vol_up_btn.setProperty("cut_back", on)
        self.vol_up_btn.style().unpolish(self.vol_up_btn)
        self.vol_up_btn.style().polish(self.vol_up_btn)

    def _refresh_vol_lbl(self):
        text = ("mute" if self._muted else "duck" if self.ducked
                else f"{self.vol.value()}%")
        self.vol_lbl.setText(text)
        self.vol_lbl.setStyleSheet(
            "font-size:11px; font-family:Consolas,monospace;"
            + ("color:#d9534f;" if self._muted else "color:#d98f3a;"
               if self.ducked else "color:#8fa3c4;"))

    def toggle_duck(self):
        """🔉 Ask for the next state: full → duck → mute → full. Ducking beats
        muting for a word over the music — no hole in the round — so the
        duck comes first and the mute takes a second press."""
        self.duckPressed.emit()
        self.duck_btn.setChecked(self.ducked)

    def set_ducked(self, on: bool, muted: bool = False):
        """The state MainWindow settled on — it owns the volume factor. The
        button follows this, never the click, so card and overlay can't disagree."""
        self.ducked = bool(on)
        self._muted = bool(muted)
        self.duck_btn.setIcon(icon(duck_icon(self.ducked, self._muted),
                                    16, CARD_INK))
        self.duck_btn.setChecked(self.ducked)
        if self.duck_btn.property("muted") != self._muted:
            self.duck_btn.setProperty("muted", self._muted)
            self.duck_btn.style().unpolish(self.duck_btn)
            self.duck_btn.style().polish(self.duck_btn)
        self.set_volume_value(self.get_vol())

    def set_duck_level(self, pct: int):
        """🔉 The level from ⚙ Settings, named on the button."""
        self.duck_pct = pct
        self._sync_duck_tip()

    def _sync_duck_tip(self):
        """The duck tooltip, plus a line while the pause music plays: 🔉
        stays live then, since it lowers the cartwall pads too."""
        tip = i18n.t("Duck to %d %%, again to mute, again back to full") % self.duck_pct
        if getattr(self, "pause_music", False):
            tip += "\n" + i18n.t("Ducks the pause music too.")
        self.duck_btn.setToolTip(tip)

    def set_button_scale(self, pct: int):
        """🔘 ⏮ ⏯ ⏭ at the button size from ⚙ Settings → Look."""
        px = round(24 * pct / 100)
        for b in self.primary_btns:
            b.setIconSize(QSize(px, px))

    def set_vol_buttons_shown(self, on: bool):
        """The − / + beside the volume and the tempo slider, from ⚙ ▶ Player. They crowd the volume row, so with them 🛑 Fade out and hold
        moves up beside 🔉↓ Fade out now."""
        for btn in (self.vol_down_btn, self.vol_up_btn,
                    self.tempo_down_btn, self.tempo_up_btn):
            btn.setVisible(on)
        if on != self.panic_up:
            self.panic_up = on
            if on:
                aux = cast(QBoxLayout, self.aux_box.layout())
                aux.insertWidget(aux.indexOf(self.fade_btn) + 1, self.panic_btn)
            else:
                cast(QBoxLayout, self.vol_box.layout()).insertWidget(0, self.panic_btn)
            self._refresh_aux_buttons()

    def set_volume_value(self, vol: float):
        """Show a volume set elsewhere (settings restore, preview overlay slider)
        without echoing it back through _set_vol. During a 🔉 duck the slider
        stands at what is heard."""
        self.vol.blockSignals(True)
        self.vol.setValue(heard_percent(vol * self.pull, self.ducked, self._muted,
                                         self.duck_pct))
        self.vol.blockSignals(False)
        self._refresh_vol_lbl()

    def set_pull(self, factor: float):
        """🎛 The slider shows what is heard, so a pad pulling the music down
        moves it too."""
        self.pull = factor
        self.set_volume_value(self.get_vol())

    def _refresh_tempo_lbl(self):
        v = self.tempo.value()
        txt = f"{v / 10.0:+.1f}%" if v else "±0.0%"
        if self.takt:
            txt += f" → T{takt_text(self.takt * (1.0 + v / 1000.0))}"
        self.tempo_lbl.setText(txt)
        self.tempo_lbl.setStyleSheet(
            "font-size:11px; font-family:Consolas,monospace;"
            + ("color:#d8b35c;" if v else "color:#8fa3c4;"))

    def set_limit(self, ms: int | None, glyph: str = "hourglass",
                  to_end: bool = False, then: str | None = None):
        """Adjusted end of playback in ms (timed cut / PD highlight stop); None →
        playback runs to the track's natural end. `glyph` is a shared.appearance.icons name
        (the sand clock for a timed cut, the highlight marker for a PD stop);
        `to_end=True` keeps it visible (as `glyph ⟶ full`) for a stop that
        resolves to the very end — e.g. a PD whose finale highlight is the
        song's own ending. `then` is drawn after an armed limit for what
        follows it — the 🥇 trophy of a final's title that plays on."""
        if glyph != "trophy":
            self.wave.set_celebrate_mark(None)
        self.limit_ms = int(ms) if ms else None
        self.limit_glyph = glyph
        self.limit_then = then
        self.limit_to_end = bool(to_end) and self.limit_ms is None
        self._apply_range()
        self._update_time(self.player.position())
        self._refresh_limit()

    def set_celebrate_mark(self, ms: int | None):
        """🥇 Mark on the waveform where the title went to the celebration."""
        self.wave.set_celebrate_mark(ms)

    def _floor_ms(self, pos: int) -> int:
        """File position `pos` as floor time: how long the couples have
        danced when the deck gets there. The card's labels speak it, so the
        tempo fader doesn't make a 1:30 play length read 1:15."""
        if self.floor_secs_at is not None and self.player is self.tempo_player:
            return round(self.floor_secs_at(pos) * 1000)
        return round(pos / self._rate())

    def _clock_ms(self, pos: int) -> int:
        """Floor time at `pos`, counted on from the second the title was
        started at (↩): picked up at 0:30, the clock reads 0:30 → 1:45."""
        start = (self.start_ms() if self.start_ms is not None
                 and self.player is self.tempo_player else 0)
        return self._floor_ms(pos) + start

    def _rate(self) -> float:
        return max(0.01, float(self.player.playbackRate() or 1.0))

    def _end_ms(self) -> int:
        """Where playback ACTUALLY ends: the armed limit, else the track end."""
        if self.limit_ms and 0 < self.limit_ms < self.dur:
            return self.limit_ms
        return self.dur

    def _apply_range(self):
        # The seek bar (and with it the -remaining readout) runs to the
        # actual end of playback, not the file's full length.
        self.slider.setRange(0, self._end_ms())
        self.wave.set_span(self._end_ms(), self.dur)

    def _refresh_limit(self):
        if self.limit_ms and 0 < self.limit_ms < self.dur:
            then = (f" {icon_html(self.limit_then, 11, WARN)}"
                    if self.limit_then else "")
            self.limit_lbl.setText(
                f"{icon_html(self.limit_glyph, 11, WARN)} "
                f"{fmt_ms(self._clock_ms(self.limit_ms))}"
                f"{then} / {fmt_ms(self._clock_ms(self.dur))}")
        elif self.limit_to_end and self.dur > 0:
            # Stop armed but it lands on the track's own end → "plays through".
            self.limit_lbl.setText(f"{icon_html(self.limit_glyph, 11, WARN)} "
                                    f"⟶ {fmt_ms(self._clock_ms(self.dur))}")
        else:
            self.limit_lbl.setText("")

    def set_pd_marks(self, marks_secs, armed_secs=None):
        """Draw the Paso Doble highlights on the seek bar. Highlights beyond
        the armed stop fall outside the bar's range and simply aren't shown."""
        marks = [int(s * 1000) for s in (marks_secs or [])]
        armed = int(armed_secs * 1000) if armed_secs else None
        self.slider.set_marks(marks, armed)
        self.wave.set_marks(marks, armed)

    def set_next_up(self, text: str):
        """Show what plays after this title (⏭ …) or that the round ends here."""
        self.full_next = text or ""
        self._elide_next()

    def _elide_next(self):
        if not self._labels_alive():
            return
        fm = self.next_lbl.fontMetrics()
        avail = max(20, self.next_lbl.width())
        self.next_lbl.setText(
            fm.elidedText(self.full_next, Qt.TextElideMode.ElideRight, avail))

    def _labels_alive(self):
        """False once Qt has begun deleting this row's children. A window being
        torn down still resizes the row, and set_now_playing leaves a queued
        re-elide behind — both can land after the labels are gone, and eliding a
        destroyed label raises out of the event handler."""
        return all(shiboken6.isValid(lbl)
                   for lbl in (self._title, self.sub, self.next_lbl))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._elide_title()
        self._elide_sub()
        self._elide_next()

    def eventFilter(self, obj, event):
        if obj is self._title and event.type() == QEvent.Type.Resize:
            self._elide_title()
        elif obj is self.sub and event.type() == QEvent.Type.Resize:
            self._elide_sub()
        return super().eventFilter(obj, event)

    def _walks(self, lbl, text: str) -> bool:
        """Whether `text` is too wide for `lbl` and has to walk."""
        return lbl.fontMetrics().horizontalAdvance(text) > max(20, lbl.width())

    def _elide_sub(self):
        """The subtitle (dance · takt · 🥁 bpm) as it fits its label, or with
        its bpm walking: cut at the right, the bpm was the first thing lost."""
        if not self._labels_alive():
            return
        if not self._walks(self.sub, self.full_sub):
            self.sub.setText(self.full_sub)
        self._walk_if_needed()

    def _elide_title(self):
        if not self._labels_alive():
            return
        if not self._walks(self._title, self.full_title):
            self._title.setText(self.full_title)
        self._walk_if_needed()

    def _walk_if_needed(self):
        """One timer walks whichever of the two is too wide, and stops once
        both fit."""
        if not (self._walks(self._title, self.full_title)
                or self._walks(self.sub, self.full_sub)):
            self.marquee.stop()
            return
        if not self.marquee.isActive():
            self.marquee.start()
        self._marquee_step(advance=False)

    def _standing_sub_head(self, text: str) -> tuple[str, str]:
        """(head, tail) of a too-wide subtitle: the head (dance · takt · 🥁)
        stands and only the value (87 bpm) walks — unless the head leaves
        it no room, then the whole line walks."""
        head, sep, tail = text.rpartition("  ·  ")
        if not sep:
            return "", text
        icon, space, value = tail.partition(" ")
        if space and value[:1].isdigit():
            head, tail = head + sep + icon + space, value
        else:
            head += sep
        room = self.sub.width() - self.sub.fontMetrics().horizontalAdvance(head)
        return (head, tail) if room >= 24 else ("", text)

    def _marquee_step(self, advance: bool = True):
        for lbl, text, attr in ((self._title, self.full_title, "marquee_pos"),
                                (self.sub, self.full_sub, "sub_pos")):
            if not self._walks(lbl, text):
                continue
            head = ""
            if lbl is self.sub:
                head, text = self._standing_sub_head(text)
            # A walking bpm loops with a plain gap: a • would walk with it.
            s = text + ("      " if head else "   •   ")
            pos = getattr(self, attr) % len(s)
            if advance:
                setattr(self, attr, pos + 1)
            fm = lbl.fontMetrics()
            room = max(20, lbl.width() - fm.horizontalAdvance(head) - (2 if head else 0))
            lbl.setText(head + fm.elidedText(
                s[pos:] + s[:pos], Qt.TextElideMode.ElideRight, room))

    # ── Player feedback ──

    def _on_duration(self, dur: int):
        self.dur = max(0, dur)
        self._apply_range()   # duration arrives async, after set_limit
        self._update_time(self.player.position())
        self._refresh_limit()

    def _on_position(self, pos: int):
        if not self.dragging:
            self.slider.blockSignals(True)
            self.slider.setValue(pos)
            self.slider.blockSignals(False)
            self._update_time(pos)
        self.wave.set_position(pos)

    def _on_state(self, state):
        if self.pause_btn:
            halted = state != QMediaPlayer.PlaybackState.PlayingState
            self.pause_btn.setIcon(icon(
                "play_circle" if halted else "pause_circle", 24, CARD_INK))
        if state != QMediaPlayer.PlaybackState.PlayingState:
            self._stop_end_flash()   # never keep blinking once playback halts
        if (state == QMediaPlayer.PlaybackState.PlayingState
                and self.player is self.tempo_player):
            # A rate set while idle may have been dropped — re-assert it, but
            # only when it differs (apply_tempo's play() kick could otherwise
            # ping-pong with this handler on a flaky rate change).
            target = 1.0 + self.tempo.value() / 1000.0
            if abs(self.player.playbackRate() - target) > 0.0005:
                self.apply_tempo()

    def _update_time(self, pos: int):
        dur = self.slider.maximum()
        # Floor time: from here to the end the deck plays at today's rate.
        remaining = round(max(0, dur - pos) / self._rate())
        self.elapsed.setText(fmt_ms(self._clock_ms(pos)))
        self.remaining.setText(f"-{fmt_ms(remaining)}")
        self._update_end_flash(remaining, dur)

    def _update_end_flash(self, remaining: int, dur: int):
        """Blink the card red while the song is in its final seconds, so the
        end is unmissable at a glance from the desk. Only flashes while a track
        is actually playing toward its (possibly limited) end."""
        playing = (self.player.playbackState()
                   == QMediaPlayer.PlaybackState.PlayingState)
        # Only the main player warns — not another player the card is
        # temporarily retargeted to.
        warn = (playing and self.player is self.tempo_player
                and dur > 0 and 0 < remaining <= self.END_FLASH_MS)
        if warn:
            if not self.flash.isActive():
                self.flash.start()
                self._flash_step()
            # Not tied to starting the beat: a fade started first has the timer
            # running already, and the seek bar would then stay blue through
            # the final stretch it is supposed to mark.
            if self.slider.styleSheet() != self.seek_end_qss:
                self.slider.setStyleSheet(self.seek_end_qss)
            self.wave.set_ending(True)     # 〰 red with it, just as steady
        elif not warn and self.flash.isActive() and not self.fading:
            self._stop_end_flash()

    def set_fading(self, on: bool):
        """Blink the card ORANGE while a fade-out ramps the song down.

        🔉↓ and 🛑 work silently: the volume slides away over several seconds
        and nothing on the desk says it is happening. This is the same beat as
        the red end-of-track warning in the colour of a deliberate act — and it
        wins over the red while both are true, because the fade is the thing
        the operator just asked for."""
        on = bool(on)
        if on == self.fading:
            return
        self.fading = on
        if on:
            self.flash_on = False
            self.flash.start()
            self._flash_step()
        else:
            # Back to normal; the red end warning restarts itself on the next
            # position tick if the song is still running into its end.
            self._stop_end_flash()

    def _flash_step(self):
        self.flash_on = not self.flash_on
        skin = "fade" if self.fading else "end"
        self._set_skin(skin if self.flash_on else "")

    def _set_skin(self, skin: str):
        """Show the plain card (''), the red end warning ('end') or the orange
        fade ('fade'); re-polishes the card alone, not its children."""
        if self.property("flash") == skin:
            # Every halt lands here, inside the player's stop(). A re-polish
            # takes Qt's signal-slot locks while holding the GIL, and Qt's
            # FFmpeg thread, tearing the old title down, can hold one of them
            # while it waits for the GIL: the desk froze for good.
            return
        self.setProperty("flash", skin)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def _stop_end_flash(self):
        self.flash.stop()
        self.flash_on = False
        self.fading = False
        self._set_skin("")
        if self.slider.styleSheet():   # seek bar back to blue (see _set_skin)
            self.slider.setStyleSheet("")
        self.wave.set_ending(False)

    # ── Controls ──

    def _on_slider_pressed(self):
        self.dragging = True
        self.drag_void = False

    def _on_slider_moved(self, value: int):
        self._update_time(value)

    def _on_slider_released(self):
        self.dragging = False
        void, self.drag_void = self.drag_void, False
        if not void and self.slider.release_seeks():
            self._seek_by_hand(self.slider.value())

    def _seek_by_hand(self, ms: int):
        """The operator moved the playhead: the green ↩/⏩ start line no longer
        says where this play started, so it goes until the next title loads."""
        self.player.setPosition(ms)
        self.moved_by_hand = True
        self.hand_ms = ms
        self.wave.set_start(0)

    def hand_spot(self) -> int | None:
        """⏯ Where the operator put the playhead of this title (ms), or None:
        not moved since it loaded, or put back at the top. A cued title asks
        whether to start there (see _start_cued)."""
        if not self.moved_by_hand or self.hand_ms < 1000:
            return None
        return self.hand_ms

    def _on_wave_scrubbed(self, ms: int):
        """A drag on the 〰 strip is a drag on the seek bar: the handle and
        the times follow it, and playback ticks leave them alone."""
        self.dragging = True
        self.slider.blockSignals(True)
        self.slider.setValue(ms)
        self.slider.blockSignals(False)
        self._update_time(ms)

    def _on_wave_released(self, ms: int):
        self.dragging = False
        self._seek_by_hand(ms)

    def _on_wave_cancelled(self):
        """The strip's scrub ended without a seek: playback ticks move the
        seek bar and the times again."""
        self.dragging = False

    def skip(self, delta_ms: int):
        """⏪ / ⏩ and their desk keys: the playhead `delta_ms` on, kept
        inside the title. Without a title there is nothing to move."""
        if self.player.source().isEmpty():
            return
        dur = self.player.duration()
        pos = max(0, self.player.position() + delta_ms)
        if dur > 0:
            pos = min(pos, dur)
        self._seek_by_hand(pos)

    def _toggle_pause(self):
        st = self.player.playbackState()
        if st == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        elif st == QMediaPlayer.PlaybackState.PausedState:
            self.player.play()
        elif self.resume_cb and self.resume_cb():
            pass   # 🏁 round-end stop → started the next round's first song
        elif not self.player.source().isEmpty():
            # Stopped but a track is still loaded → (re)start it from 0:00.
            self.player.play()

    def toggle_play(self):
        """Public play/pause toggle (Space key) — same as clicking ⏯."""
        self._toggle_pause()

    def seek_to_start(self):
        """Rewind the playhead to 0:00, leaving play/pause state untouched."""
        if not self.player.source().isEmpty():
            self._seek_by_hand(0)
            self.toStartRequested.emit()
