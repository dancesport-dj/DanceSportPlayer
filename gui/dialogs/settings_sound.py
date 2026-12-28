"""🔊 The Settings dialog's Sound tab (the audio engine, the outputs and the
tempo engine), its 🎚 Equalizer tab and its ▶ Player tab (the player's own rows).

Split off gui/dialogs/settings_dialog.py: building the tab, the voice
test, and reading its settings back for SettingsDialog.values().
"""
import copy
from collections.abc import Callable
from typing import cast

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItemModel
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gui.dialogs import (
    MEDIA_BACKEND_CHOICES,
    PLAYER_LAYOUT_CHOICES,
    TEMPO_ENGINE_CHOICES,
    media_backend_of,
    tempo_engine_of,
)
from gui.dialogs.default_marks import Default, put
from gui.dialogs.settings_list_end import ListEndRowsMixin
from gui.dialogs.settings_look import add_reset_footer
from gui.dialogs.settings_outputs import OutputRowsMixin
from gui.dialogs.settings_rows import add_check_with_note
from planner import i18n
from planner.playing import equalizer as eqs
from planner.playing.announce_style import AnnounceStyle
from planner.playing.celebration import (
    CELEBRATE_DIP_PCT,
    CELEBRATE_DOWN_SECS,
    CELEBRATE_HOLD_SECS,
    CELEBRATE_MAX_SECS,
    CELEBRATE_PCT,
    CELEBRATE_PCT_MIN,
    CELEBRATE_UP_SECS,
    celebrate_dip_pct,
    celebrate_down_secs,
    celebrate_hold_secs,
    celebrate_pct,
    celebrate_up_secs,
)
from planner.settings_defaults import DEFAULTS, setting
from shared import ask
from shared.audio.eq_panel import EQ_TABS, EqPanel
from shared.audio.eq_question import confirm_music_eq
from shared.audio.playback import (
    AUDIO_IDLE_S,
    LOUDNESS_TARGETS,
    duck_db_text,
    eq_available,
    loudness_target,
)
from shared.stores import DEFAULT_PLAYER_LAYOUT, player_layout_of
from shared.widgets import hsep


def kept_if_untouched(numbers: dict, shown: dict, stored: dict) -> dict:
    """`numbers` as the widgets hold them now, except that a number the widget
    clamped on opening and nobody touched keeps what was stored (#78)."""
    kept = dict(numbers)
    for key, value in shown.items():
        if kept[key] == value and key in stored:
            kept[key] = stored[key]
    return kept


class SoundTabMixin(OutputRowsMixin, ListEndRowsMixin):
    """The 🔊 Sound and ▶ Player tabs of SettingsDialog."""

    announce_test_cb: Callable[[AnnounceStyle], None] | None
    eq_live_cb: Callable[[dict], None] | None
    profiles_cb: Callable[[dict], None] | None
    settings_in: dict   # the stored settings, set by SettingsDialog
    dblclick_combo: QComboBox   # built by the 📚 Library tab

    def _setup_sound_tab(self, settings, tabs):
        """🔊 Sound: the audio engine and what reaches the PA, set once per
        venue. Split from ▶ Player on 2026-12-12, when one tab of both had
        grown to 31 inputs."""
        sound_tab = QWidget()
        plyt = QVBoxLayout(sound_tab)
        plyt.setSpacing(10)

        # Sorted by how often a row changes: the outputs go with the venue
        # (🚦 Ready? opens this tab for them), the backend is set once.
        self._add_output_rows(settings, plyt)

        plyt.addWidget(hsep())
        self._add_loudness_target_row(settings, plyt)

        plyt.addWidget(hsep())
        # ── Give the sound card back between titles ──
        self.release_audio_chk = QCheckBox(
            "🔇  Release the sound card between titles")
        self.release_audio_chk.setChecked(
            bool(setting(settings, "release_audio_idle")))
        self.release_audio_chk.setToolTip(
            i18n.t("An onboard sound card un-mutes its output stage the moment an app\n"
                   "opens it, and the amplifier carries that hiss across the hall — you\n"
                   "hear it start with the app and stop when it closes, whether or not\n"
                   "anything is playing.\n\n"
                   "Handing the device back after %.0f s of silence takes it "
                   "away. The cost is the soft click the card makes re-opening it\n"
                   "for the next title, so only switch this on if you hear the hiss.")
            % AUDIO_IDLE_S)
        add_check_with_note(
            plyt, self.release_audio_chk,
            "Takes away the hiss an onboard output puts on the PA while the app "
            "holds it open.")

        # ── Keep the operating system's own sounds off the PA ──
        self.mute_sys_chk = QCheckBox(
            "🔕  Mute system sounds while the evening runs")
        self.mute_sys_chk.setChecked(
            bool(setting(settings, "mute_system_sounds")))
        self.mute_sys_chk.setToolTip(
            i18n.t("The music and the computer share the one sound card, so every\n"
                   "sound the system makes goes out over the PA too.\n\n"
                   "Muted all through Playing mode and whenever something plays,\n"
                   "put back when you return to planning or close the app.\n"
                   "Windows: the System Sounds slider of the volume mixer.\n"
                   "macOS: the alert volume. Linux (GNOME): event sounds."))
        add_check_with_note(
            plyt, self.mute_sys_chk,
            "No error ding or notification chime over the speakers.")

        # ── Audio backend ──
        plyt.addWidget(QLabel(
            "<b>🔊 Audio backend</b> — the engine every title is played "
            "through:"))
        self.backend_combo = QComboBox()
        for key, caption in MEDIA_BACKEND_CHOICES:
            self.backend_combo.addItem(caption, key)
        self.backend_combo.setCurrentIndex(
            max(0, self.backend_combo.findData(media_backend_of(settings))))
        self.backend_combo.setToolTip(
            "Only change this if the sound gives you trouble: a title that\n"
            "won't play, or the short gap a pitch change costs — the two\n"
            "engines handle that differently. Takes effect on the next start.")
        plyt.addWidget(self.backend_combo)
        backend_note = QLabel(
            "Takes effect after restarting the app. If the sound stays away "
            "afterwards, switch back here — the setting is only read at start, "
            "so nothing else in the app depends on it.")
        backend_note.setWordWrap(True)
        backend_note.setStyleSheet("color:#666; font-size:11px;")
        plyt.addWidget(backend_note)

        # Last: tapped tempo.
        plyt.addWidget(hsep())
        self._add_tempo_engine_rows(settings, plyt)
        plyt.addStretch(1)
        return tabs.addTab(sound_tab, "🔊 Sound")

    def _setup_player_tab(self, settings, tabs):
        """▶ Player: how the player behaves, its card and ▸ Advanced."""
        player_tab = QWidget()
        plyt = QVBoxLayout(player_tab)
        plyt.setSpacing(10)
        self._add_player_rows(settings, plyt)

        plyt.addWidget(hsep())

        self.sound_reset_btn = QPushButton("↺ Reset to defaults")
        self.sound_reset_btn.setToolTip(
            "Puts the fade times, the duck, the pre-roll, the celebration and the player position"
            " back on the values the program ships with. Nothing is saved until you press OK.")
        self.sound_reset_btn.clicked.connect(self._reset_sound)
        add_reset_footer(plyt, self.sound_reset_btn)
        # After every spin exists: the numbers as opened, for #78.
        self.sound_shown = self._sound_numbers()
        return tabs.addTab(player_tab, "▶ Player")

    def _setup_announce_tab(self, settings, tabs):
        """🔈 Announcements: the voice that calls the dance, and how it calls
        it. Its own tab since the tabs became a list with room for more."""
        announce_tab = QWidget()
        alyt = QVBoxLayout(announce_tab)
        alyt.setSpacing(10)
        self._add_voice_rows(settings, alyt)
        alyt.addStretch(1)
        return tabs.addTab(announce_tab, "🔈 Announcements")

    def _add_loudness_target_row(self, settings, plyt):
        """🔊 Equalize volume, and 📊 the level it brings every title to.

        One switch for the whole app since 2026-12-11: it was on the ▶ Playing
        panel and in every play set, and nobody changes it between lists."""
        self.loudness_chk = QCheckBox("🔊  Equalize volume")
        self.loudness_chk.setToolTip(
            "Compensate loudness differences between tracks on playback:\n"
            "each song's measured EBU R128 loudness is pulled towards a common\n"
            "target, so quiet old recordings and loud modern masters play at\n"
            "a similar level. Needs 📊 Analyze loudness (⚙ Settings) first.")
        self.loudness_chk.setChecked(bool(setting(settings, "loudness_eq")))
        plyt.addWidget(self.loudness_chk)
        row = QHBoxLayout()
        self.loudness_target_lbl = QLabel("📊  Equalize volume to:")
        row.addWidget(self.loudness_target_lbl)
        self.loudness_target_combo = QComboBox()
        for lufs in LOUDNESS_TARGETS:
            self.loudness_target_combo.addItem(i18n.t("%g LUFS") % lufs, lufs)
        stored = loudness_target(settings)
        if self.loudness_target_combo.findData(stored) < 0:
            # Set by hand in the file: shown and kept, not overwritten.
            self.loudness_target_combo.addItem(i18n.t("%g LUFS") % stored, stored)
        self.loudness_target_combo.setCurrentIndex(
            self.loudness_target_combo.findData(stored))
        self.loudness_target_combo.setToolTip(
            "The loudness 🔊 Equalize volume brings every title to.\n"
            "−14 LUFS is the streaming level: most dance tracks are louder\n"
            "and are turned down to it. If the evening is too quiet with the\n"
            "amplifier at its top, a louder target turns them down less.\n"
            "A quiet title is never lifted past −1 dB under full scale,\n"
            "where its peak is measured. Takes effect from the next title.")
        row.addWidget(self.loudness_target_combo)
        row.addStretch(1)
        plyt.addLayout(row)
        # With equalize off the level does nothing, so it is not shown; its
        # value is still saved. Marcel, 2026-12-12: "only show volume level
        # if equlaize volume is ticked".
        self.loudness_chk.toggled.connect(self.loudness_target_lbl.setVisible)
        self.loudness_chk.toggled.connect(self.loudness_target_combo.setVisible)
        self.loudness_target_lbl.setVisible(self.loudness_chk.isChecked())
        self.loudness_target_combo.setVisible(self.loudness_chk.isChecked())

    def _add_tempo_engine_rows(self, settings, plyt):
        """⏩ The music's tempo (player.audio.stretch_engines), for every
        title: Rubber Band greyed where this ffmpeg has no filter for it."""
        from shared.audio.audio_probes import ffmpeg_has_filter
        plyt.addWidget(QLabel(
            "<b>⏩ Tempo</b> — how the music keeps its pitch when the tempo "
            "fader moves:"))
        self.tempo_engine_combo = QComboBox()
        for key, caption in TEMPO_ENGINE_CHOICES:
            self.tempo_engine_combo.addItem(caption, key)
        self.tempo_engine_combo.setCurrentIndex(
            max(0, self.tempo_engine_combo.findData(tempo_engine_of(settings))))
        self.tempo_engine_combo.setToolTip(
            "All three keep the pitch when the tempo fader moves, for every title.\n"
            "Qt (standard): Qt's own stretch; every tempo change leaves a short gap.\n"
            "While the 🎚 equalizer is on, Signalsmith stands in, the same stretch.\n"
            "Signalsmith: the app makes the tempo itself, light on the CPU, a\n"
            "change without a gap. Rubber Band keeps drum hits crisper but costs\n"
            "clearly more CPU; it runs inside ffmpeg (shipped with the app on\n"
            "Windows; Homebrew or the package manager elsewhere).")
        plyt.addWidget(self.tempo_engine_combo)
        if ffmpeg_has_filter("rubberband"):
            note = ("Applies from the next title. A title ffmpeg is not ready for "
                    "goes through Signalsmith.")
        else:
            rubber = self.tempo_engine_combo.findData("rubberband")
            cast(QStandardItemModel, self.tempo_engine_combo.model()).item(rubber).setEnabled(False)
            note = "This ffmpeg has no Rubber Band filter: Signalsmith makes the tempo."
        tempo_note = QLabel(note)
        tempo_note.setWordWrap(True)
        tempo_note.setStyleSheet("color:#666; font-size:11px;")
        plyt.addWidget(tempo_note)

    def _setup_eq_tab(self, settings, tabs):
        """🎚 Equalizer: its own tab since 2026-12-12 (Marcel: "put
        equilizer in its own menu entry"), the last rows of 🔊 Sound before."""
        eq_tab = QWidget()
        elyt = QVBoxLayout(eq_tab)
        elyt.setSpacing(10)
        self._add_eq_rows(settings, elyt)
        elyt.addStretch(1)
        return tabs.addTab(eq_tab, "🎚 Equalizer")

    def _add_eq_rows(self, settings, plyt):
        """🎚 One shared.audio.eq_panel.EqPanel per source, the same as the
        player's floating card. Edits stay in `_eq_work` until OK, and are
        heard at once through `eq_live_cb` (Cancel gives the old ones back)."""
        plyt.addWidget(QLabel(
            "<b>🎚 Equalizer</b> — fit the music, the announcements and the "
            "pre-listen to the room and its speakers:"))
        self.eq_work = {k: copy.deepcopy(settings[k])
                         for k in ("equalizer", eqs.PITCH_OK_KEY) if k in settings}
        self.eq_opened = copy.deepcopy(self.eq_work)
        self.eq_heard = False
        self.eq_tabs = QTabWidget()
        self.eq_panels = {}
        for source, caption in EQ_TABS:
            panel = EqPanel(
                source, eqs.eq_of(settings, source), settings=lambda: self.eq_work,
                confirm_on=(lambda: confirm_music_eq(self.eq_work, self))
                if source == "music" else None)
            panel.changed.connect(lambda p=panel: self._eq_edited(p))
            panel.presetSaved.connect(self._eq_preset_saved)
            self.eq_tabs.addTab(panel, i18n.t(caption))
            self.eq_panels[source] = panel
        plyt.addWidget(self.eq_tabs)
        if not eq_available():
            self.eq_tabs.setEnabled(False)
            eq_note = QLabel("Only with the FFmpeg engine: ⚙ Settings → 🔊 Sound → Audio backend.")
            eq_note.setWordWrap(True)
            eq_note.setStyleSheet("color:#666; font-size:11px;")
            plyt.addWidget(eq_note)

    def _eq_edited(self, panel):
        self.eq_work = eqs.with_eq(self.eq_work, panel.source, panel.cfg())
        self._eq_hear(self.eq_work)

    def follow_eq_gain(self, source: str, band: int, gain: float):
        """🎚 A controller knob moved one gain while the dialog is open: the
        tab shows it, OK keeps it, and Cancel does not take it back (it was
        no edit of the dialog's)."""
        if not hasattr(self, "eq_panels"):
            return
        self.eq_work = eqs.with_eq(
            self.eq_work, source, eqs.with_gain(eqs.eq_of(self.eq_work, source), band, gain))
        self.eq_opened = eqs.with_eq(
            self.eq_opened, source, eqs.with_gain(eqs.eq_of(self.eq_opened, source), band, gain))
        self.eq_panels[source].set_cfg(eqs.eq_of(self.eq_work, source))
        if self.eq_heard:          # the dialog's own edits stay heard with it
            self._eq_hear(self.eq_work)

    def _eq_hear(self, eq_part: dict):
        """🎚 On the playing music now: both keys always, None for one the
        settings are to be without."""
        if self.eq_live_cb is None:
            return
        self.eq_heard = True
        self.eq_live_cb({k: copy.deepcopy(eq_part.get(k))
                          for k in ("equalizer", eqs.PITCH_OK_KEY)})

    def _eq_take_back(self):
        """Cancel or ✕: what was heard goes back to what the dialog opened with."""
        if getattr(self, "eq_heard", False):
            self._eq_hear(self.eq_opened)
            self.eq_heard = False

    def _eq_preset_saved(self, name, gains):
        """💾 / 🗑 an own preset: kept until OK, offered on every tab at once."""
        self.eq_work = eqs.with_user_preset(self.eq_work, name, gains)
        for panel in self.eq_panels.values():
            panel.refill_presets()

    def _add_player_rows(self, settings, plyt):
        """The player's own rows, on the ▶ Player tab: the mini
        player, ▸ Advanced and where the master player stands."""
        self._add_play_switches(settings, plyt)
        self._add_card_rows(settings, plyt)
        self._add_advanced_rows(settings, plyt)
        self._add_position_rows(settings, plyt)

    def _add_play_switches(self, settings, plyt):
        """▶️ What a double-click in a deck does and ↩ whether a title picks
        up where it stopped: on the ▶ Playing panel until 2026-12-11, here
        now, one switch each for every list."""
        self.dblclick_plays_chk = QCheckBox("▶️  Double-click starts the title")
        self.dblclick_plays_chk.setToolTip(
            "On: a double-click in a deck puts the title on the speakers at\n"
            "once — what a party wants.\n"
            "Off: it is only CUED on the player (loaded, shown, silent) and ⏯\n"
            "starts it — what a heat wants, where the music begins when the\n"
            "couples are on the floor and not a moment earlier.")
        self.dblclick_plays_chk.setChecked(bool(setting(settings, "dblclick_plays")))
        plyt.addWidget(self.dblclick_plays_chk)
        self.remember_chk = QCheckBox("↩  Remember where a title stopped")
        self.remember_chk.setToolTip(
            "There is one player for every deck, so leaving a title to hear\n"
            "another one loses your place in it. On: the spot a title stopped\n"
            "at is kept and it starts there again — marked by a tick on the\n"
            "seek bar and by ↩ mm:ss on its row.\n\n"
            "A title played to its end keeps no mark, and the marks are\n"
            "forgotten when the app closes.")
        self.remember_chk.setChecked(bool(setting(settings, "remember_pos")))
        plyt.addWidget(self.remember_chk)
        self._add_list_end_rows(settings, plyt)

    def _add_celebrate_rows(self, settings, plyt):
        """🥇 How the final's music plays on: how loud it comes back, how low
        the play-length fade takes it first, and the times. Which titles do it
        is decided on 🎛 Playsets (the final) and by the 🥇 switch on the ▶
        panel. In ▸ Advanced since 2026-12-12: it is a fade too (Marcel)."""
        box = QGroupBox("🥇  Celebration — the music plays on")
        box.setToolTip(i18n.t(
            "After the play length has faded a title out, it can come back up\n"
            "as background while the couples celebrate. Which titles do:\n"
            "the 🥇 switch on the ▶ panel, and for the 🏆 tournament set's\n"
            "finals ⚙ Settings → 🎛 Playsets."))
        blyt = QVBoxLayout(box)
        row = QHBoxLayout()
        self.celebrate_pct = QSpinBox()
        self.celebrate_pct.setRange(CELEBRATE_PCT_MIN, 100)
        self.celebrate_dip = QSpinBox()
        self.celebrate_dip.setRange(0, 100)
        for spin in (self.celebrate_pct, self.celebrate_dip):
            spin.setSuffix(" %")
        self.celebrate_pct.setValue(celebrate_pct(settings))
        self.celebrate_dip.setValue(celebrate_dip_pct(settings))
        self.celebrate_pct.setToolTip(i18n.t(
            "How loud it comes back, in % of the music's level."))
        self.celebrate_dip.setToolTip(i18n.t(
            "How low the play-length fade takes it before it comes\n"
            "back up, in % of the music's level. 0 = all the way down.\n"
            "At most the level it comes back at."))
        row.addWidget(QLabel("Level:"))
        row.addWidget(self.celebrate_pct)
        row.addSpacing(12)
        row.addWidget(QLabel("Dip to:"))
        row.addWidget(self.celebrate_dip)
        row.addStretch(1)
        blyt.addLayout(row)
        # The three times on a row of their own: on one row with the levels
        # the section was wider than the dialog.
        row = QHBoxLayout()
        spins = []
        for caption, value, tip in (
                ("Down over:", celebrate_down_secs(settings),
                 "How long it takes to go down when 🔉↓ fades it."),
                ("Hold:", celebrate_hold_secs(settings),
                 "How long it stays at its dip before it comes back up.\n"
                 "0 = it comes up at once."),
                ("Up over:", celebrate_up_secs(settings),
                 "How long it takes to come back up. 0 = at once.")):
            if spins:
                row.addSpacing(12)
            row.addWidget(QLabel(caption))
            spin = QDoubleSpinBox()
            spin.setRange(0.0, CELEBRATE_MAX_SECS)
            spin.setDecimals(1)
            spin.setSingleStep(0.5)
            spin.setSuffix(" s")
            spin.setValue(value)
            spin.setToolTip(i18n.t(tip))
            row.addWidget(spin)
            spins.append(spin)
        self.celebrate_down, self.celebrate_hold, self.celebrate_up = spins
        row.addStretch(1)
        blyt.addLayout(row)
        plyt.addWidget(box)

    def _add_advanced_rows(self, settings, plyt):
        """⚙ The duck, the fade times and the 🥇 celebration, folded away below
        ▸ Advanced: most evenings run on their defaults, so they stay out of
        the way. One titled box per thing the rows act on, as 🎛 Cartwall has
        (Marcel, 2026-12-12: "style it more like on cartwall page")."""
        self.advanced_btn = QToolButton()
        self.advanced_btn.setCheckable(True)
        self.advanced_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.advanced_btn.setToolTip(
            "How far the duck goes and how fast, the fade times of every\n"
            "kind of fade and how a final's music plays on.\n"
            "The defaults suit most evenings.")
        self.advanced_box = QWidget()
        box = QVBoxLayout(self.advanced_box)
        box.setContentsMargins(16, 0, 0, 0)
        box.setSpacing(10)
        duck_box = QGroupBox("🔉  Duck and mute")
        duck = QVBoxLayout(duck_box)
        self._add_duck_rows(settings, duck)
        self._add_desk_fade_row(settings, duck)
        box.addWidget(duck_box)
        fade_box = QGroupBox("🌅  Fading titles in and out")
        self._add_start_rows(settings, QVBoxLayout(fade_box))
        box.addWidget(fade_box)
        self._add_celebrate_rows(settings, box)

        def fold(opened):
            self.advanced_btn.setText(
                ("▾  " if opened else "▸  ")
                + i18n.t("Advanced: duck, fades and celebration"))
            self.advanced_box.setVisible(opened)
        self.advanced_btn.toggled.connect(fold)
        opened = bool(setting(settings, "sound_advanced_open"))
        self.advanced_btn.setChecked(opened)
        fold(opened)
        plyt.addWidget(self.advanced_btn)
        plyt.addWidget(self.advanced_box)

    def _add_card_rows(self, settings, plyt):
        """🎧 The mini player, 🖼 the cover and 〰 the waveform."""
        # ── Preview player overlay ──
        self.preview_chk = QCheckBox("🎧  Preview player")
        self.preview_chk.setChecked(bool(setting(settings, "preview_player")))
        add_check_with_note(
            plyt, self.preview_chk,
            "Floats a mini player (seek / skip / volume) over the deck when a ▶ "
            "button is clicked.")

        # ── 🖼 Cover art on the player card ──
        self.artwork_chk = QCheckBox("🖼  Show artwork")
        self.artwork_chk.setToolTip(
            "Show a cover picture next to the title on the player.\n"
            "The playlist's own image is used when it has one (an #EXTIMG line\n"
            "in the .m3u or a cover file beside it), otherwise the track's\n"
            "embedded artwork, otherwise a plain ♪ tile.")
        self.artwork_chk.setChecked(bool(setting(settings, "show_artwork")))
        add_check_with_note(plyt, self.artwork_chk,
                            "A cover next to the title on the player card.")

        # ── 〰 The title's waveform in place of the seek bar ──
        self.waveform_chk = QCheckBox("〰  Show waveform")
        self.waveform_chk.setToolTip(
            "Draw the playing title's waveform in place of the seek bar: quiet\n"
            "passages, the skipped silence, the Paso Doble highlights and\n"
            "where the fade-out of a timed cut begins. Click it to jump.")
        self.waveform_chk.setChecked(bool(setting(settings, "show_waveform")))
        add_check_with_note(
            plyt, self.waveform_chk,
            "The title's waveform in place of the player card's seek bar.")
        kind_row = QHBoxLayout()
        kind_row.addWidget(QLabel("〰  The waveform shows:"))
        self.waveform_kind_combo = QComboBox()
        self.waveform_kind_combo.addItem("Average level", "average")
        self.waveform_kind_combo.addItem("Loudest moments", "peaks")
        self.waveform_kind_combo.setToolTip(
            "Average level: how loud each stretch is on the whole.\n"
            "Loudest moments: the highest peak in each stretch.")
        self.waveform_kind_combo.setCurrentIndex(max(0, self.waveform_kind_combo.findData(
            setting(settings, "waveform_kind"))))
        self.waveform_kind_combo.setEnabled(self.waveform_chk.isChecked())
        self.waveform_chk.toggled.connect(self.waveform_kind_combo.setEnabled)
        kind_row.addWidget(self.waveform_kind_combo)
        kind_row.addStretch(1)
        plyt.addLayout(kind_row)

        # ── − / + beside the volume sliders and the player card's tempo fader ──
        self.vol_buttons_chk = QCheckBox(
            "➕  − / + buttons beside the volume and tempo sliders")
        self.vol_buttons_chk.setToolTip(
            "Step the music or the cartwall volume by 2 % a click, the tempo by 0.1 %;\n"
            "held, they glide. Double-click the % readout to type a level instead.")
        self.vol_buttons_chk.setChecked(setting(settings, "vol_buttons") is not False)
        plyt.addWidget(self.vol_buttons_chk)

        # ── ⏱ How a title over an hour reads on the player and mini player ──
        time_row = QHBoxLayout()
        time_row.addWidget(QLabel("⏱  Titles over an hour read:"))
        self.time_format_combo = QComboBox()
        self.time_format_combo.addItem("1:04:00 (hours)", "hours")
        self.time_format_combo.addItem("64:00 (minutes)", "minutes")
        self.time_format_combo.setToolTip(
            "How the player and the mini player show the times of a title\n"
            "longer than 59 minutes, such as a long mix.")
        self.time_format_combo.setCurrentIndex(max(0, self.time_format_combo.findData(
            setting(settings, "time_format"))))
        time_row.addWidget(self.time_format_combo)
        time_row.addStretch(1)
        plyt.addLayout(time_row)

    def _add_duck_rows(self, settings, plyt):
        """🔉 How far the duck pulls the music down, and what that means in dB."""
        # ── 🔉 How far the duck button pulls the music down ──
        # 90 is player.audio.mix's cap: a duck to full would be no duck at all.
        duck_row = QHBoxLayout()
        duck_row.addWidget(QLabel("🔉  Duck to:"))
        self.duck_spin = QSpinBox()
        self.duck_spin.setRange(0, 90)
        self.duck_spin.setSingleStep(5)
        self.duck_spin.setSuffix(" %")
        self.duck_spin.setToolTip(
            "How loud everything stays while 🔉 Duck is pressed on the player\n"
            "card, the mini player or the presenter screen: low enough to talk\n"
            "over, loud enough to keep the floor moving. 0 % is silence.")
        try:
            duck_pct = int(setting(settings, "duck_pct"))
        except (TypeError, ValueError):
            duck_pct = 10
        self.duck_db = QLabel()
        self.duck_spin.valueChanged.connect(
            lambda pct: self.duck_db.setText(duck_db_text(pct)))
        self.duck_spin.setValue(duck_pct)
        self.duck_db.setText(duck_db_text(self.duck_spin.value()))
        duck_row.addWidget(self.duck_spin)
        duck_row.addWidget(self.duck_db)
        duck_row.addStretch(1)
        plyt.addLayout(duck_row)

        # A duck is linear volume, and 10 % reads like "barely there" when it
        # is a clear −20 dB; the figures match duck_db_text.
        self.duck_note = QLabel(
            "A duck, here or a pad's on the 🎛 Cartwall tab, is a percentage "
            "of the music's volume, not of its loudness: 50 % ≈ −6 dB, "
            "30 % ≈ −10 dB (sounds about half as loud), 20 % ≈ −14 dB, "
            "10 % ≈ −20 dB.")
        self.duck_note.setWordWrap(True)
        self.duck_note.setStyleSheet("color:#666; font-size:11px;")
        plyt.addWidget(self.duck_note)

        # ── 🔈 How fast a voice or a pad ducks the music, and lets it back ──
        # The defaults are DEFAULTS' duck_down_ms and duck_up_ms; 5000 is
        # player.audio.mix's DUCK_RAMP_MAX_MS. Shown in seconds like the fade rows; the
        # settings file keeps milliseconds.
        ramp_tip = (
            "How fast the music gets out of the way when the announcer speaks\n"
            "or a 🎛 cartwall pad plays, and how fast it comes back after.\n"
            "Short down keeps a pad's first beat clear; a slow way up keeps\n"
            "the return from being an event of its own. The 🔉 Duck button\n"
            "is not ramped: it is immediate.")
        ramp_row = QHBoxLayout()
        self.duck_down_lbl = QLabel("🔈  Duck under a voice or pad over:")
        ramp_row.addWidget(self.duck_down_lbl)
        self.duck_down_spin = QDoubleSpinBox()
        self.duck_up_spin = QDoubleSpinBox()
        for spin, key in ((self.duck_down_spin, "duck_down_ms"),
                          (self.duck_up_spin, "duck_up_ms")):
            default = DEFAULTS[key]
            spin.setRange(0.1, 5.0)
            spin.setSingleStep(0.1)
            spin.setDecimals(1)
            spin.setSuffix(" s")
            spin.setToolTip(ramp_tip)
            try:
                spin.setValue(int(settings.get(key, default)) / 1000)
            except (TypeError, ValueError):
                spin.setValue(default / 1000)
        ramp_row.addWidget(self.duck_down_spin)
        self.duck_up_lbl = QLabel("back up over:")
        ramp_row.addWidget(self.duck_up_lbl)
        ramp_row.addWidget(self.duck_up_spin)
        ramp_row.addStretch(1)
        plyt.addLayout(ramp_row)

    def _add_start_rows(self, settings, plyt):
        """🌅 The fade-in and ⏩ the pre-roll every title starts with, 🔉↓ the
        time of the fades started by hand and ✂️ that of an abrupt end."""
        # ── 🌅 Every title fades in from silence ──
        # An edge case, so it lives here and not on the ▶ Playing panel. 10 s
        # is player.audio.mix's FADE_IN_MAX_SECS.
        fade_in_row = QHBoxLayout()
        fade_in_row.addWidget(QLabel("🌅  Fade each title in over:"))
        self.fade_in_spin = QDoubleSpinBox()
        self.fade_in_spin.setRange(0.0, 10.0)
        self.fade_in_spin.setSingleStep(0.5)
        self.fade_in_spin.setDecimals(1)
        self.fade_in_spin.setSuffix(" s")
        self.fade_in_spin.setSpecialValueText("off")
        self.fade_in_spin.setToolTip(
            "The big player starts every title at silence and brings it up\n"
            "over these seconds of music. Not a title a 🔀 crossfade brings in,\n"
            "which has its own ramp. Couples start on the first downbeat, so\n"
            "leave it off for a competition. 0 = off.")
        try:
            self.fade_in_spin.setValue(float(setting(settings, "fade_in_secs") or 0))
        except (TypeError, ValueError):
            self.fade_in_spin.setValue(0.0)
        fade_in_row.addWidget(self.fade_in_spin)
        fade_in_row.addStretch(1)
        plyt.addLayout(fade_in_row)

        # ── ↩ A title picked up at its time marker fades in ──
        resume_fade_row = QHBoxLayout()
        resume_fade_row.addWidget(QLabel("↩  Fade in at a time marker over:"))
        self.resume_fade_spin = QDoubleSpinBox()
        self.resume_fade_spin.setRange(0.0, 10.0)
        self.resume_fade_spin.setSingleStep(0.5)
        self.resume_fade_spin.setDecimals(1)
        self.resume_fade_spin.setSuffix(" s")
        self.resume_fade_spin.setSpecialValueText("off")
        self.resume_fade_spin.setToolTip(
            "A title picked up at its ↩ time marker lands in the middle of the\n"
            "music, so the big player brings it up over these seconds. A Paso\n"
            "Doble always starts abruptly: the couples stand and go on the beat.\n"
            "0 = off.")
        try:
            self.resume_fade_spin.setValue(float(setting(settings, "resume_fade_secs")))
        except (TypeError, ValueError):
            self.resume_fade_spin.setValue(2.0)
        resume_fade_row.addWidget(self.resume_fade_spin)
        resume_fade_row.addStretch(1)
        plyt.addLayout(resume_fade_row)

        # ── 🔉↓ The fades started by hand ──
        # 10 s is player.audio.mix's HAND_FADE_MAX_SECS, as long as a list's.
        hand_fade_row = QHBoxLayout()
        self.hand_fade_lbl = QLabel("🔉↓ 🛑  Fading out by button takes:")
        hand_fade_row.addWidget(self.hand_fade_lbl)
        self.hand_fade_spin = QDoubleSpinBox()
        self.hand_fade_spin.setRange(0.0, 10.0)
        self.hand_fade_spin.setSingleStep(0.5)
        self.hand_fade_spin.setDecimals(1)
        self.hand_fade_spin.setSuffix(" s")
        self.hand_fade_spin.setSpecialValueText("as the list's fade-out")
        self.hand_fade_spin.setToolTip(
            "How long these fades take:\n"
            "  • 🔉↓ Fade out now\n"
            "  • 🛑 Fade out and hold\n"
            "  • ⏹ a stop at a set time\n"
            "  • closing the app while music plays\n"
            "Not the fade at the end of the play length:\n"
            "that one keeps the playlist's own fade-out time.\n"
            "0 = these use the playlist's fade-out time as well.")
        try:
            self.hand_fade_spin.setValue(
                float(setting(settings, "hand_fade_secs") or 0))
        except (TypeError, ValueError):
            self.hand_fade_spin.setValue(0.0)
        hand_fade_row.addWidget(self.hand_fade_spin)
        hand_fade_row.addStretch(1)
        plyt.addLayout(hand_fade_row)

        # ── ✂️ A title that stops in full sound ──
        # 0 = off, then 0.5–5 s: player.audio.mix's HARD_END_FADE_MIN_SECS…MAX_SECS.
        hard_end_row = QHBoxLayout()
        self.hard_end_fade_lbl = QLabel("✂️  Fade a title that ends abruptly over:")
        hard_end_row.addWidget(self.hard_end_fade_lbl)
        self.hard_end_fade_spin = QDoubleSpinBox()
        self.hard_end_fade_spin.setRange(0.0, 5.0)
        self.hard_end_fade_spin.setSingleStep(0.5)
        self.hard_end_fade_spin.setDecimals(1)
        self.hard_end_fade_spin.setSuffix(" s")
        self.hard_end_fade_spin.setSpecialValueText("off")
        self.hard_end_fade_spin.setToolTip(
            "A title whose file stops in full sound (cut off, no decay) is\n"
            "taken down over this long, ending just before its last moment,\n"
            "so the hall hears a fade instead of a cut. Titles that end on\n"
            "their own decay, like a gong, are left alone.\n"
            "Off = no fade: the title plays to the end of its file.")
        try:
            self.hard_end_fade_spin.setValue(
                float(setting(settings, "hard_end_fade_secs")))
        except (TypeError, ValueError):
            self.hard_end_fade_spin.setValue(DEFAULTS["hard_end_fade_secs"])
        hard_end_row.addWidget(self.hard_end_fade_spin)
        hard_end_row.addStretch(1)
        plyt.addLayout(hard_end_row)

        # ── ⏩ Every title starts a few seconds in ──
        # The same edge case; 30 s is shared.audio.playback's PRE_ROLL_MAX_SECS.
        pre_roll_row = QHBoxLayout()
        pre_roll_row.addWidget(QLabel("⏩  Start each title this far in:"))
        self.pre_roll_spin = QSpinBox()
        self.pre_roll_spin.setRange(0, 30)
        self.pre_roll_spin.setSuffix(" s")
        self.pre_roll_spin.setSpecialValueText("off")
        self.pre_roll_spin.setToolTip(
            "The big player skips the first seconds of every title. They do\n"
            "not count against the play length. A title picked up where it\n"
            "was left starts there instead, and a silent intro is still\n"
            "skipped on top. Cuts the same seconds from every title. 0 = off.")
        try:
            self.pre_roll_spin.setValue(int(setting(settings, "pre_roll_secs") or 0))
        except (TypeError, ValueError):
            self.pre_roll_spin.setValue(0)
        pre_roll_row.addWidget(self.pre_roll_spin)
        pre_roll_row.addStretch(1)
        plyt.addLayout(pre_roll_row)

    def _add_desk_fade_row(self, settings, plyt):
        """🔇 How fast the duck and the mute buttons go down and come back."""
        # ── 🔇 The duck and the mute buttons ──
        # 0–2 s is player.audio.mix's DESK_FADE_MAX_MS; 0 is the instant cut.
        desk_fade_row = QHBoxLayout()
        self.desk_fade_lbl = QLabel("🔇  Fade the duck and mute buttons over:")
        desk_fade_row.addWidget(self.desk_fade_lbl)
        self.desk_fade_spin = QDoubleSpinBox()
        self.desk_fade_spin.setRange(0.0, 2.0)
        self.desk_fade_spin.setSingleStep(0.05)
        self.desk_fade_spin.setDecimals(2)
        self.desk_fade_spin.setSuffix(" s")
        self.desk_fade_spin.setToolTip(
            "The 🔉 duck and 🔇 mute buttons on the player, and the cartwall's 🔊,\n"
            "take this long to go down and to come back, so the hall hears a\n"
            "short fade instead of a cut. 0 = switch at once.")
        try:
            self.desk_fade_spin.setValue(
                int(setting(settings, "desk_fade_ms")) / 1000)
        except (TypeError, ValueError):
            self.desk_fade_spin.setValue(0.3)
        desk_fade_row.addWidget(self.desk_fade_spin)
        desk_fade_row.addStretch(1)
        plyt.addLayout(desk_fade_row)

    def _add_voice_rows(self, settings, plyt):
        """🎙 The announcement voice and 🗣 where the call sits."""
        # ── 🎙 How 🔈 Announce next dance sounds ──
        # Set once per venue, not on the night: the ▶ Playing panel only
        # names the choice under its 🔈 switch.
        voice_row = QHBoxLayout()
        voice_row.addWidget(QLabel("🎙  Announcement voice:"))
        self.voice_combo = QComboBox()
        self.voice_combo.setToolTip(
            "Which recorded voice announces the dance. “Mixed” alternates them\n"
            "— she, he, she, he — so an evening doesn't run on a single voice.\n\n"
            "A dance that was never recorded is not announced.")
        for label, key in (("Female", "female"), ("Male", "male"),
                           ("Mixed", "random")):
            self.voice_combo.addItem(label, key)
        self.voice_combo.setCurrentIndex(max(0, self.voice_combo.findData(
            str(setting(settings, "announce_voice")))))
        voice_row.addWidget(self.voice_combo)
        self.heat_chk = QCheckBox("…with heat")
        self.heat_chk.setToolTip(
            "Append the heat number (\"…, Heat 3\") — the couples hear which\n"
            "heat they are about to dance.\n\n"
            "Only a round grid has heats: a theme list, the warm-up and a free\n"
            "running order are announced without one. Recorded for heats 1-8;\n"
            "beyond that the number is left out.")
        self.heat_chk.setChecked(bool(setting(settings, "announce_heat")))
        voice_row.addWidget(self.heat_chk)
        self.voice_test_btn = QPushButton("🔈  Test")
        self.voice_test_btn.setToolTip(
            "Speak a sample announcement now — check voice and level\n"
            "before the round, not during it.")
        # The unsaved pick: trying a voice before OK is what the button is for.
        self.voice_test_btn.setEnabled(self.announce_test_cb is not None)
        self.voice_test_btn.clicked.connect(self._test_voice)
        voice_row.addWidget(self.voice_test_btn)
        voice_row.addStretch(1)
        plyt.addLayout(voice_row)

        # 📣 "Nächster Tanz: Rumba", or just "Rumba". The start of a title
        # names the bare dance anyway; this is the pause call.
        self.lead_chk = QCheckBox("📣  Say “Next dance” before the dance")
        self.lead_chk.setToolTip(
            "On: the pause announces “Next dance: Rumba”.\n"
            "Off: just “Rumba” (with the heat number, if that is on).\n\n"
            "A dance named as its music starts is always said without it.")
        self.lead_chk.setChecked(bool(setting(settings, "announce_lead")))
        plyt.addWidget(self.lead_chk)

        # 🔢 A practice evening: the couples know the dance, they need the
        # group. Every call says "Heat 1" and nothing else.
        self.heat_only_chk = QCheckBox("🔢  Only the heat, not the dance (practice)")
        self.heat_only_chk.setToolTip(
            "On: every call says just “Heat 1”, without “Next dance” and\n"
            "without the dance, whatever the two boxes above say.\n"
            "Where there is no heat to call (or one past 8, which was never\n"
            "recorded), the dance is called as usual.")
        self.heat_only_chk.setChecked(bool(setting(settings, "announce_heat_only")))
        self.heat_only_chk.toggled.connect(self._sync_heat_only)
        plyt.addWidget(self.heat_only_chk)
        self._sync_heat_only(self.heat_only_chk.isChecked())

        # Where the spoken dance sits against the first bar, when a title
        # names its dance as it starts. The panel names the choice in short.
        lead_row = QHBoxLayout()
        lead_row.addWidget(QLabel("🗣  Dance is named:"))
        self.lead_over_radio = QRadioButton("over the first bars")
        self.lead_wait_radio = QRadioButton("before the music starts")
        self.lead_over_radio.setToolTip(
            "The dance is named while the music is already running, ducked\n"
            "under the voice — the hall hears both at once and the title\n"
            "loses none of its first bars.\n\n"
            "Applies where a title names its dance as it starts: 🔈 Announce\n"
            "next dance on, and no pause between songs (a pause has a gap of\n"
            "its own for the call).")
        self.lead_wait_radio.setToolTip(
            "The dance is called into silence and the music follows when the\n"
            "voice is done — the hall hears WHICH dance before it starts, at\n"
            "the cost of a second or two of quiet.\n\n"
            "Applies where a title names its dance as it starts: 🔈 Announce\n"
            "next dance on, and no pause between songs (a pause has a gap of\n"
            "its own for the call).")
        lead_group = QButtonGroup(self)
        for r in (self.lead_over_radio, self.lead_wait_radio):
            lead_group.addButton(r)
            lead_row.addWidget(r)
        wait = bool(setting(settings, "announce_wait"))
        self.lead_wait_radio.setChecked(wait)
        self.lead_over_radio.setChecked(not wait)
        lead_row.addStretch(1)
        plyt.addLayout(lead_row)

    def _add_position_rows(self, settings, plyt):
        """▶ Where the master player stands in Playing mode."""
        # ── Where the master player is docked ──
        plyt.addWidget(QLabel(
            "<b>▶ Player position</b> — where the master player stands in "
            "▶ Playing mode:"))
        self.player_layout_combo = QComboBox()
        for key, caption, blurb in PLAYER_LAYOUT_CHOICES:
            self.player_layout_combo.addItem(caption, key)
            self.player_layout_combo.setItemData(
                self.player_layout_combo.count() - 1, i18n.t(blurb),
                Qt.ItemDataRole.ToolTipRole)
        self.player_layout_combo.setCurrentIndex(
            max(0, self.player_layout_combo.findData(
                player_layout_of(settings))))
        plyt.addWidget(self.player_layout_combo)

    def _sync_heat_only(self, on: bool):
        """🔢 Heat only says neither "Next dance" nor the dance: grey both."""
        self.heat_chk.setEnabled(not on)
        self.lead_chk.setEnabled(not on)

    def _test_voice(self):
        """🔈 Test: speak a sample in the voice the dialog shows."""
        if self.announce_test_cb is not None:
            self.announce_test_cb(AnnounceStyle(
                voice=self.voice_combo.currentData(), heat=self.heat_chk.isChecked(),
                lead=self.lead_chk.isChecked(), heat_only=self.heat_only_chk.isChecked()))

    def _sound_numbers(self) -> dict:
        return {
            "duck_pct": self.duck_spin.value(),
            "fade_in_secs": self.fade_in_spin.value(),
            "resume_fade_secs": self.resume_fade_spin.value(),
            "hand_fade_secs": self.hand_fade_spin.value(),
            "hard_end_fade_secs": self.hard_end_fade_spin.value(),
            "desk_fade_ms": round(self.desk_fade_spin.value() * 1000),
            "duck_down_ms": round(self.duck_down_spin.value() * 1000),
            "duck_up_ms": round(self.duck_up_spin.value() * 1000),
            "pre_roll_secs": self.pre_roll_spin.value(),
        }

    def _confirm_reset_sound(self) -> bool:
        return ask.confirm(self, i18n.t("Reset to defaults"),
            i18n.t("Put the fade times, the duck, the pre-roll, the celebration and the player "
                   "position back on the default? Nothing is saved until you press OK."))

    def _reset_sound(self) -> None:
        if self._confirm_reset_sound():
            self._reset_sound_numbers()

    def _reset_sound_numbers(self) -> None:
        """↺ The duck, the fades, the pre-roll and the player's dock back on
        what ships."""
        for default in self._sound_defaults():
            put(default)
        # Nothing stored is "kept" any more (#78): the spins now say what ships.
        self.sound_shown = {}

    def _sound_defaults(self) -> list[Default]:
        """What ↺ puts back: each widget with the default it ships on, in the
        widget's own unit (seconds where the settings file keeps ms)."""
        return [
            Default(self.duck_spin, DEFAULTS["duck_pct"]),
            Default(self.fade_in_spin, DEFAULTS["fade_in_secs"]),
            Default(self.resume_fade_spin, DEFAULTS["resume_fade_secs"]),
            Default(self.hand_fade_spin, DEFAULTS["hand_fade_secs"]),
            Default(self.hard_end_fade_spin, DEFAULTS["hard_end_fade_secs"]),
            Default(self.desk_fade_spin, DEFAULTS["desk_fade_ms"] / 1000),
            Default(self.duck_down_spin, DEFAULTS["duck_down_ms"] / 1000),
            Default(self.duck_up_spin, DEFAULTS["duck_up_ms"] / 1000),
            Default(self.pre_roll_spin, DEFAULTS["pre_roll_secs"]),
            # ▶ …and the player back beside the playlists, where it ships.
            Default(self.player_layout_combo, DEFAULT_PLAYER_LAYOUT),
            Default(self.celebrate_pct, CELEBRATE_PCT),
            Default(self.celebrate_dip, CELEBRATE_DIP_PCT),
            Default(self.celebrate_hold, CELEBRATE_HOLD_SECS),
            Default(self.celebrate_up, CELEBRATE_UP_SECS),
            Default(self.celebrate_down, CELEBRATE_DOWN_SECS),
        ]

    def _sound_values(self) -> dict:
        """The tab's settings, for values(). A number the spin clamped on
        opening and nobody touched keeps what was stored (#78); an unreadable
        stored value is never kept, the spin's value repairs it."""
        readable = {k: v for k, v in self.settings_in.items()
                    if type(v) in (int, float)}
        numbers = kept_if_untouched(self._sound_numbers(), self.sound_shown, readable)
        return {
            **numbers,
            "audio_outputs": self._output_values(),
            **self._profile_values(),
            "preview_player": self.preview_chk.isChecked(),
            "loudness_eq": self.loudness_chk.isChecked(),
            "dblclick_plays": self.dblclick_plays_chk.isChecked(),
            "remember_pos": self.remember_chk.isChecked(),
            "repeat_list": self.repeat_chk.isChecked(),
            "remove_played": self.remove_played_chk.isChecked(),
            "sound_advanced_open": self.advanced_btn.isChecked(),
            "dblclick_action": self.dblclick_combo.currentData(),
            "show_artwork": self.artwork_chk.isChecked(),
            "show_waveform": self.waveform_chk.isChecked(),
            "waveform_kind": self.waveform_kind_combo.currentData(),
            "vol_buttons": self.vol_buttons_chk.isChecked(),
            "time_format": self.time_format_combo.currentData(),
            "player_layout": self.player_layout_combo.currentData(),
            "announce_voice": self.voice_combo.currentData(),
            "announce_heat": self.heat_chk.isChecked(),
            "announce_lead": self.lead_chk.isChecked(),
            "announce_heat_only": self.heat_only_chk.isChecked(),
            "announce_wait": self.lead_wait_radio.isChecked(),
            "media_backend": self.backend_combo.currentData(),
            "tapped_tempo_engine": self.tempo_engine_combo.currentData(),
            "release_audio_idle": self.release_audio_chk.isChecked(),
            "loudness_target": self.loudness_target_combo.currentData(),
            "mute_system_sounds": self.mute_sys_chk.isChecked(),
            "celebrate_pct": self.celebrate_pct.value(),
            "celebrate_dip_pct": self.celebrate_dip.value(),
            "celebrate_hold_secs": self.celebrate_hold.value(),
            "celebrate_up_secs": self.celebrate_up.value(),
            "celebrate_down_secs": self.celebrate_down.value(),
            **self.eq_work,
        }
