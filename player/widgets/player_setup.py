"""Building the big player card: its skin, head, time, seek bar, transport,
volume and tempo controls.

Mixin of BigPlayerWidget, split off player/widgets/player.py, which keeps the
card's layout and everything MainWindow feeds it while it plays.
"""
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
)

from planner import i18n
from planner.terms import rules_name
from player.widgets.floating_card import ACCENT, DIM, INK
from player.widgets.player_parts import (
    ART_PX,
    CARD_CUE,
    CARD_DIM,
    CARD_EXTEND,
    CARD_FADE,
    CARD_GAIN,
    CARD_INK,
    CARD_OFF,
    CARD_PANIC,
    CARD_PAUSE,
    COUNTDOWN_CSS,
    SKIP_MS,
    TEMPO_SETTLE_MS,
    TEMPO_STEP,
    VOL_STEP,
    ClickSlider,
    TempoSlider,
    block,
)
from player.widgets.waveform import WaveformLoader, WaveformStrip
from shared.appearance.icons import boxed_icon, glyph_pixmap
from shared.appearance.icons import button as icon_button
from shared.appearance.icons import pixmap as icon_pixmap
from shared.audio.playback import CUT_TAKE_BACK_DB
from shared.widgets import TypedValue, name_by_tip

if TYPE_CHECKING:
    from gui.window.hosts import BigPlayerHost
else:
    BigPlayerHost = object


# 🎚 The fader knob from the canvas boards: a dark cap crossed by a light line.
CAP_H = ("qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3b4252,"
          " stop:0.42 #3b4252, stop:0.43 #e8eef8, stop:0.57 #e8eef8,"
          " stop:0.58 #3b4252, stop:1 #3b4252)")


# The ♪ button's menu in the floating cards' dark look. No check box: the
# open tempo check is the entry in the accent colour.
BUTTON_FONT_PX = 14    # the card's buttons, and the ♪ in the ♪ button's menu

TOOLS_MENU_QSS = (
    "QMenu { background:#2c3752; border:2px solid %(accent)s;"
    " border-radius:6px; padding:4px; }"
    "QMenu::item { color:%(ink)s; padding:6px 18px 6px 12px;"
    " border-radius:4px; font-size:12px; }"
    "QMenu::item:selected { background:#4f5f88; }"
    "QMenu::item:checked { color:#ffffff; background:%(accent)s; }"
    "QMenu::item:disabled { color:%(dim)s; }"
    "QMenu::indicator { width:0px; height:0px; }"
    "QToolTip { color:#33383f; background:#ffffe0; }"
) % {"accent": ACCENT, "ink": INK, "dim": DIM}


class BigPlayerSetupMixin(BigPlayerHost):
    """Builds BigPlayerWidget's parts once, when the card is made."""

    def _build_skin(self):
        """The card's skins (normal / end-of-track / fade) and the flash beat."""
        self.setObjectName("BigPlayer")
        _common_qss = (
            "QLabel { background:transparent; }"
            "QToolButton { color:#cfe0f5; background:#2a3346; border:none;"
            f" font-size:{BUTTON_FONT_PX}px; padding:3px 5px; border-radius:5px; }}"
            "QToolButton:hover { background:#3a4a68; }"
            "QToolButton:pressed { background:#1565c0; }"
            "QSlider::groove:horizontal { height:6px; border-radius:3px;"
            " background:#2a3346; }"
            "QSlider::sub-page:horizontal { background:#4a82d2; border-radius:3px; }"
            # 🎚 DJ-cap knobs (dark cap, light line) on volume, pitch and seek.
            "QSlider::handle:horizontal { width:14px; margin:-6px 0;"
            f" border-radius:3px; border:1px solid #0d1017; background:{CAP_H}; }}"
            # Greyed out (🎶 pause music): no blue, so it reads as off at a
            # glance — the colours above ignore the state. The DJ cap stays.
            "QSlider::groove:horizontal:disabled { background:#222936; }"
            "QSlider::sub-page:horizontal:disabled { background:#3a4252; }"
            "QToolButton:disabled { color:#4f5a6e; background:#232a38; }"
            "QSlider#seek { min-height:20px; }")
        # Normal vs end-of-track warning skins (the card flashes red while a
        # song is in its last seconds — see _flash_step / _update_time).
        # Both skins use the SAME 2px border width so toggling them never
        # reflows the card's content (only the colour changes when flashing).
        # A deliberate fade (🔉↓ / 🛑) blinks the same beat in ORANGE: the song
        # is on its way out because the operator said so, which reads
        # differently from a song running into its own end.
        # One sheet for all three, picked by the `flash` property: the beat
        # flips the property instead of setting a new sheet, which re-polished
        # every child of the card twice a second.
        self.setProperty("flash", "")
        card_qss = (
            "#BigPlayer { background:#1d2330; border:2px solid #10141d;"
            " border-radius:8px; }"
            '#BigPlayer[flash="end"] { background:#3a1d22; border-color:#e53935; }'
            '#BigPlayer[flash="fade"] { background:#3a2a17; border-color:#fb8c00; }'
            + _common_qss)
        # The seek bar joins the warning but does NOT blink with the card: it
        # stays steadily red for the whole final stretch, so the played portion
        # keeps reading as a progress bar. Set on the slider itself (its own
        # sheet outranks the card's), which also keeps _flash_step from
        # toggling it and leaves the volume slider blue.
        self.seek_end_qss = (
            "QSlider::sub-page:horizontal { background:#e53935;"
            " border-radius:3px; }"
            "QSlider::handle:horizontal { width:12px; margin:-4px 0;"
            " border-radius:6px; background:#ff8a80; }")
        self.setStyleSheet(card_qss)
        # End-of-track flash: blinks the card red over the last seconds.
        self.END_FLASH_MS = 10_000   # warn over the final 10 s of playback
        self.flash_on = False
        self.fading = False          # a fade-out is ramping the song down
        self.flash = QTimer(self)
        self.flash.setInterval(450)
        self.flash.timeout.connect(self._flash_step)

    def _build_head(self):
        """Cover, title, subtitle row and the what-comes-next line."""
        # 🖼 Cover next to the title block — off unless the operator asks for it
        # (see set_artwork_enabled); the text column keeps the rest of the width.
        head_row = QHBoxLayout()
        head_row.setSpacing(8)
        self.art_on = False
        self.art_track: Path | None = None
        self.art_list: Path | None = None
        self.art = QLabel()
        self.art.setFixedSize(ART_PX, ART_PX)
        self.art.setVisible(False)
        head_row.addWidget(self.art, 0, Qt.AlignmentFlag.AlignTop)
        text_col = QVBoxLayout()
        text_col.setSpacing(4)
        head_row.addLayout(text_col, 1)
        self.head_box = block(head_row)

        self._title = QLabel("")
        # Track metadata is foreign input — never let Qt read markup in it (see
        # the preview overlay's title above).
        self._title.setTextFormat(Qt.TextFormat.PlainText)
        self._title.setStyleSheet("font-size:13px; font-weight:bold; color:#eef3fb;")
        self._title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        text_col.addWidget(self._title)

        sub_row = QHBoxLayout()
        self.sub_row = sub_row      # set_wait pulls the seconds up to the words
        # Tight: every pixel between the bpm and the dB is one the bpm needs
        # before it has to walk.
        sub_row.setSpacing(5)
        self.sub = QLabel("")
        self.sub.setTextFormat(Qt.TextFormat.PlainText)
        self.sub.setStyleSheet("font-size:11px; color:#8fa3c4;")
        # Ignored width: a plain QLabel won't shrink below its text width, so a
        # long subtitle (dance · takt · 🥁 bpm) used to spill under the fade-out
        # / aux buttons. Let it yield space and elide instead (see _elide_sub).
        self.sub.setSizePolicy(QSizePolicy.Policy.Ignored,
                                QSizePolicy.Policy.Preferred)
        self.full_sub = ""
        # 🐂 A wait before the music stands in the subtitle row; the title's
        # stats are kept here meanwhile (see set_wait).
        self.waiting = False
        self.stats_sub = ""
        # State glyph in front of the subtitle (the auto-advance pause). It has
        # to be its own label: _elide_sub pushes the subtitle through plain-text
        # elision, which would chew up an inline <img>.
        self.sub_icon = QLabel()
        self.sub_icon.setVisible(False)
        sub_row.addWidget(self.sub_icon)
        sub_row.addWidget(self.sub, stretch=1)
        # Pause-only countdown mirror (⏸ N s) — shown on the card ONLY while the
        # between-songs pause runs. During normal play the panel already shows
        # the sand clock and the card shows the adjusted time, so mirroring it
        # here too would just double the ⏳.
        self.countdown_lbl = QLabel("")
        self.countdown_lbl.setStyleSheet(COUNTDOWN_CSS)
        # Hidden while empty: an empty label still takes its font's width and
        # a spacing on both sides, right between the bpm and the dB.
        self.countdown_lbl.setVisible(False)
        sub_row.addWidget(self.countdown_lbl)
        # R128 equalization feedback: how far this track's volume was pulled —
        # back at the right end of the subtitle row.
        self.gain_icon = QLabel()
        self.gain_icon.setPixmap(icon_pixmap("volume", 11, CARD_GAIN))
        self.gain_icon.setVisible(False)
        sub_row.addWidget(self.gain_icon)
        self.gain_lbl = QLabel("")
        self.gain_lbl.setStyleSheet(f"font-size:11px; color:{CARD_GAIN};")
        self.gain_lbl.setToolTip(
            "Volume adjustment of this track by Equalize volume (R128)")
        sub_row.addWidget(self.gain_lbl)
        text_col.addLayout(sub_row)

        # What comes after this title — the operator's cue to get ready, and the
        # early warning that this is the round's last song. Elided like the
        # subtitle so a long title can't widen the card.
        self.next_lbl = QLabel("")
        self.next_lbl.setTextFormat(Qt.TextFormat.PlainText)
        self.next_lbl.setStyleSheet("font-size:11px; color:#6e87ad;")
        self.next_lbl.setSizePolicy(QSizePolicy.Policy.Ignored,
                                     QSizePolicy.Policy.Preferred)
        self.full_next = ""
        text_col.addWidget(self.next_lbl)

    def _build_aux_buttons(self):
        """Fade-out / jump-to-pause / extend-pause; placed by _build_aux_row."""
        # Context aux buttons — fade-out / jump-to-pause / extend-pause. Created
        # here but placed in their OWN row BELOW the transport buttons (see
        # _build_aux_row); shown only while a song plays / a pause runs.
        self.fade_btn = QToolButton()
        icon_button(self.fade_btn, "fade_out", 16, CARD_FADE)
        self.fade_btn.setFixedHeight(28)
        self.fade_btn.setMinimumWidth(52)
        self.fade_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.fade_btn.setToolTip(
            "Fade this song out now (over the configured fade time), then end "
            "it\n— for a quick, clean finish on the floor.")
        self.fade_btn.clicked.connect(self.fadeOutRequested.emit)
        self.fade_btn.setVisible(False)
        self.topause_btn = QToolButton()
        icon_button(self.topause_btn, "break_music", 16, CARD_PAUSE)
        self.topause_btn.setFixedHeight(28)
        self.topause_btn.setMinimumWidth(52)
        self.topause_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.topause_btn.setToolTip(
            "Go to the pause music — fade this song out (over the configured\n"
            "fade time), then start the between-songs pause (e.g. the dancers\n"
            "are already leaving).")
        self.topause_btn.clicked.connect(self.toPauseRequested.emit)
        self.topause_btn.setVisible(False)
        self.extend_btn = QToolButton()
        icon_button(self.extend_btn, "extend", 16, CARD_EXTEND)
        self.extend_btn.setFixedHeight(28)
        self.extend_btn.setMinimumWidth(52)
        self.extend_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.extend_btn.setToolTip(
            "Extend the auto-advance pause (add another pause length) —\n"
            "use it when the heat change is taking longer than planned.")
        self.extend_btn.clicked.connect(self.extendPauseRequested.emit)
        self.extend_btn.setVisible(False)
        # The pause's own way out, beside the pause's other buttons: ⏭ does the
        # same, but the hall waiting on the next dance should not hinge on
        # knowing that.
        self.skip_pause_btn = QToolButton()
        icon_button(self.skip_pause_btn, "next", 16, CARD_EXTEND)
        self.skip_pause_btn.setFixedHeight(28)
        self.skip_pause_btn.setMinimumWidth(52)   # as wide as ⏱➕ beside it
        self.skip_pause_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.skip_pause_btn.setToolTip(
            "Cut the pause short and go to the next dance. Its announcement\n"
            "still plays first; the pause music fades out, like ⏭.")
        self.skip_pause_btn.clicked.connect(self.nextRequested.emit)
        self.skip_pause_btn.setVisible(False)
        # Card state for the context-dependent aux buttons (play vs. pause).
        self.is_paused = False
        self.has_song = False
        self.pause_avail = True         # ☕ shows only with a pause to jump to

    def _build_time(self):
        """Elapsed time, remaining time and the adjusted-length readout."""
        time_row = QHBoxLayout()
        time_row.setSpacing(8)
        self.elapsed = QLabel("00:00")
        self.elapsed.setStyleSheet(
            "font-size:32px; font-weight:bold; color:#7fd4a0;"
            "font-family:Consolas,monospace;")
        time_row.addWidget(self.elapsed)
        time_row.addStretch(1)
        right_col = QVBoxLayout()
        right_col.setSpacing(0)
        self.remaining = QLabel("-00:00")
        self.remaining.setStyleSheet(
            "font-size:20px; color:#6e87ad; font-family:Consolas,monospace;")
        self.remaining.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        right_col.addWidget(self.remaining)
        # Where playback will ACTUALLY end (⏳ timed cut / 🐂 PD highlight
        # stop) next to the track's full length.
        self.limit_ms: int | None = None
        self.limit_glyph = "hourglass"
        self.limit_then: str | None = None   # 🥇 drawn after the limit
        # True when a stop is armed but resolves to the track's natural end (a PD
        # whose finale highlight sits at the end) — the card still shows a 🐂
        # marker so the operator sees the highlight-stop is on and the song plays
        # through, instead of the sand clock just vanishing.
        self.limit_to_end = False
        self.limit_lbl = QLabel("")
        self.limit_lbl.setStyleSheet(
            "font-size:11px; color:#d8b35c; font-family:Consolas,monospace;")
        self.limit_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.limit_lbl.setToolTip(
            "Adjusted play length (timed play / Paso Doble highlight stop)\n"
            "next to the track's full length")
        right_col.addWidget(self.limit_lbl)
        time_row.addLayout(right_col)
        self.time_box = block(time_row)

    def _build_seek(self, cache_of):
        """The seek bar and the waveform strip above it."""
        self.slider = ClickSlider(Qt.Orientation.Horizontal)
        self.slider.setObjectName("seek")
        self.slider.setRange(0, 0)
        self.slider.sliderPressed.connect(self._on_slider_pressed)
        self.slider.sliderMoved.connect(self._on_slider_moved)
        self.slider.sliderReleased.connect(self._on_slider_released)
        # Late-bound: the card can be retargeted to the pause-music player.
        self.slider.clickJumped.connect(self._seek_by_hand)
        # 〰 The title's waveform above the seek bar — the same span, the same
        # late-bound seek.
        self.wave = WaveformStrip()
        self.wave.scrubbed.connect(self._on_wave_scrubbed)
        self.wave.seekRequested.connect(self._on_wave_released)
        self.wave.scrubCancelled.connect(self._on_wave_cancelled)
        self.wave_on = True
        self.wave_path: str | None = None
        self.moved_by_hand = False     # an operator seek hid the start line
        self.hand_ms = 0               # …and where it put the playhead
        self.wave_loader = WaveformLoader(self, cache_of=cache_of)
        self.wave_loader.ready.connect(self._on_wave_ready)
        self.wave_loader.part.connect(self._on_wave_ready)

    def _build_transport(self):
        """Cue, prev / rewind / play-pause / forward / next and the loop toggle."""
        btns = QHBoxLayout()
        btns.setSpacing(4)
        btns.addStretch(1)
        self.cue_btn = QToolButton()
        icon_button(self.cue_btn, "cue_start", 16, CARD_CUE)
        self.cue_btn.setToolTip("Jump back to the start (0:00) of this track")
        self.cue_btn.clicked.connect(self.seek_to_start)
        btns.addWidget(self.cue_btn)
        self.pause_btn = None
        self.primary_btns = []     # 🔘 what the button size in ⚙ Settings grows
        # The primary controls (prev / play-pause / next) are enlarged so the
        # operator can hit them at a glance; the fine controls stay smaller.
        primary = {"prev", "play_circle", "next"}
        spoken = {"prev": i18n.t("Previous title"), "rewind": i18n.t("Back 10 s"),
                  "play_circle": i18n.t("Play / pause"),
                  "forward": i18n.t("Forward 10 s"), "next": i18n.t("Next title")}
        for name, tip, cb in (
                ("prev", "Previous title", self.prevRequested.emit),
                ("rewind", "Back 10 s", lambda: self.skip(-SKIP_MS)),
                ("play_circle", "Pause / resume\nWhile paused, the 🎶 background pads stay down.",
                 self._toggle_pause),
                ("forward", "Forward 10 s", lambda: self.skip(SKIP_MS)),
                ("next", "Next title", self.nextRequested.emit)):
            b = QToolButton()
            big = name in primary
            icon_button(b, name, 24 if big else 16, CARD_INK)
            b.setToolTip(tip)
            b.setAccessibleName(spoken[name])
            b.clicked.connect(cb)
            if big:
                b.setStyleSheet("QToolButton { padding:5px 7px; }")
                self.primary_btns.append(b)
            btns.addWidget(b)
            if name == "play_circle":
                self.pause_btn = b
        # 🔁 Hold the evening on THIS title: it starts over every time it ends.
        # A state, not an action, so it stays pressed and lights up — next to ⏭
        # because it is the answer to the same question, "what comes now".
        self.loop_btn = QToolButton()
        icon_button(self.loop_btn, "regen", 16, CARD_INK)
        self.loop_btn.setCheckable(True)
        self.loop_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.loop_btn.toggled.connect(self.loopModeChanged.emit)
        self.loop_btn.setToolTip(
            "Endless repeat of THIS title (toggle):\n"
            "while on, the running title starts again every time it ends —\n"
            "for the moment the floor is still full or the speech runs long.\n\n"
            "It holds the evening on one title, so it beats the 🏁 end of a\n"
            "round and works with ⏭ auto-advance off too. Switch it off and\n"
            "the list carries on where it stands.")
        self.loop_btn.setStyleSheet(
            "QToolButton:checked { background:#1565c0; }")
        btns.addWidget(self.loop_btn)
        btns.addStretch(1)
        self.btn_box = block(btns)

    def _build_aux_row(self):
        """The row under the transport that holds the aux buttons."""
        # Aux controls row — fade-out / jump-to-pause / extend-pause — sitting
        # in their own row right BELOW the transport buttons (the operator's
        # "end this song" / "manage the pause" actions, kept clear of the main
        # play controls). Visibility is toggled per play / pause state.
        aux_row = QHBoxLayout()
        aux_row.setSpacing(6)
        aux_row.addStretch(1)
        aux_row.addWidget(self.fade_btn)
        aux_row.addWidget(self.topause_btn)
        aux_row.addWidget(self.extend_btn)
        aux_row.addWidget(self.skip_pause_btn)
        aux_row.addStretch(1)
        self.aux_box = block(aux_row)
        # Hidden, it still holds its row: a title ending (a 🔉↓ fade-out, the
        # last of a list) must not make the whole card jump shorter.
        keep = self.aux_box.sizePolicy()
        keep.setRetainSizeWhenHidden(True)
        self.aux_box.setSizePolicy(keep)

    def _build_volume(self):
        """Panic, duck, the master volume slider and its readout."""
        # ── Master volume — the ONLY volume control in Playing mode (the
        # preview overlay, which owns the other one, is hidden here). Full width
        # on purpose: it has to be hittable at a glance from a standing desk.
        vol_row = QHBoxLayout()
        vol_row.setSpacing(6)
        self.panic_btn = QToolButton()
        icon_button(self.panic_btn, "panic", 16, CARD_PANIC)
        self.panic_btn.setFixedHeight(28)
        self.panic_btn.setMinimumWidth(40)
        self.panic_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.panic_btn.setToolTip(
            "Fade the music out and HOLD it there (over the fade time).\n"
            "Nothing ends and nothing advances — ⏯ resumes at exactly the\n"
            "spot it went quiet. For an announcement or an incident on the floor.\n"
            "The 🎶 background pads come back up meanwhile.")
        self.panic_btn.clicked.connect(self.panicRequested.emit)
        # Here until set_vol_buttons_shown moves it up beside 🔉↓.
        self.panic_up = False
        vol_row.addWidget(self.panic_btn)
        self.duck_btn = QToolButton()
        icon_button(self.duck_btn, "volume", 16, CARD_INK)
        self.duck_btn.setFixedHeight(28)
        self.duck_btn.setMinimumWidth(40)
        self.duck_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.duck_btn.setCheckable(True)   # stays pressed while ducked
        # Orange while ducked, red while muted: the colours of the % readout.
        self.duck_btn.setStyleSheet(
            "QToolButton:checked { background:#d98f3a; border:1px solid #b06f20;"
            " border-radius:4px; }"
            "QToolButton[muted=\"true\"]:checked { background:#d9534f;"
            " border:1px solid #b52b27; }")
        self.duck_btn.clicked.connect(self.toggle_duck)
        vol_row.addWidget(self.duck_btn)
        self.vol = ClickSlider(Qt.Orientation.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setValue(round(self.get_vol() * 100))
        self.vol.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.vol.setToolTip("Master volume")
        self.vol.valueChanged.connect(self._on_vol_changed)
        # − / + around it, like the tempo fader's; ⚙ ▶ Player hides them.
        self.vol_down_btn = self._vol_step_btn("−", -VOL_STEP, i18n.t("quieter"))
        self.vol_up_btn = self._vol_step_btn("+", +VOL_STEP, i18n.t("louder"))
        self.cut_back_timer = QTimer(self)
        self.cut_back_timer.setSingleShot(True)
        self.cut_back_timer.setInterval(350)
        self.cut_back_timer.timeout.connect(lambda: self._light_plus(False))
        vol_row.addWidget(self.vol_down_btn)
        vol_row.addWidget(self.vol, stretch=1)
        vol_row.addWidget(self.vol_up_btn)
        # Double-click it to type a level the sound check already gave.
        self.vol_lbl = TypedValue(self.vol)
        self.vol_lbl.setFixedWidth(34)
        self.vol_lbl.setAlignment(Qt.AlignmentFlag.AlignRight
                                   | Qt.AlignmentFlag.AlignVCenter)
        self.vol_lbl.setStyleSheet(
            "font-size:11px; color:#8fa3c4; font-family:Consolas,monospace;")
        vol_row.addWidget(self.vol_lbl)
        self.vol_box = block(vol_row)
        self._refresh_vol_lbl()

    def _vol_step_btn(self, text: str, delta: int, word: str) -> QToolButton:
        """One of the − / + buttons beside the volume slider."""
        b = QToolButton()
        b.setText(text)
        b.setFixedHeight(28)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        tip = i18n.t("Volume %s %s — hold to glide") % (f"{VOL_STEP} %", word)
        if delta > 0:
            tip += "\n" + i18n.t(
                "At 100 %%: each click takes back %g dB of the cut 🔊 Equalize "
                "volume put on this title, up to its full level") % CUT_TAKE_BACK_DB
        b.setToolTip(tip)
        name_by_tip(b)
        b.setAutoRepeat(True)
        b.setAutoRepeatDelay(400)
        b.setAutoRepeatInterval(110)
        qss = "QToolButton { font-size:14px; font-weight:bold; padding:0 5px; }"
        if delta > 0:
            # Lit in the dB readout's yellow while a click gave back some cut.
            qss += (f'QToolButton[cut_back="true"] {{ background:{CARD_GAIN};'
                    " color:#1b2230; border-radius:4px; }")
        b.setStyleSheet(qss)
        b.clicked.connect(lambda _checked=False, d=delta: self._step_volume(d))
        return b

    def _step_volume(self, delta: int):
        """− / + moves the slider; + with it already at 100 % asks the window
        for the one thing left to give: the title's loudness cut."""
        if delta > 0 and self.vol.value() >= self.vol.maximum():
            self.louderAtTop.emit()
            return
        self.vol.setValue(self.vol.value() + delta)

    def _build_tempo(self):
        """The tempo fader with its step buttons, TSO, reset, pin and takt meter."""
        # ── Tempo fader: ±16% time-stretch, pitch preserved (the Qt ffmpeg
        # backend keeps the key — verified with a 440 Hz sine at rate 1.16).
        self.takt: int | None = None
        self.current_dance: str | None = None
        self.takt_overlay = None   # lazy: player.widgets.takt_meter.TaktMeterOverlay
        tempo_box = QVBoxLayout()
        tempo_box.setSpacing(2)
        # Top row: the caption + the slider, so the fader spans the whole
        # card width and is easy to nudge precisely. A word, not the sliders
        # glyph it was: under the volume fader a second bare fader read as a
        # second volume (critique 2026-12-11).
        slider_row = QHBoxLayout()
        slider_row.setSpacing(6)
        self.tempo_caption = QLabel("Tempo")
        self.tempo_caption.setStyleSheet(f"font-size:11px; color:{CARD_DIM};")
        slider_row.addWidget(self.tempo_caption)
        self.tempo = TempoSlider(Qt.Orientation.Horizontal)
        self.tempo.setRange(-160, 160)   # 0.1 % steps
        self.tempo.setValue(0)
        self.tempo.setToolTip(
            "Tempo −16 % … +16 % without changing the pitch (time stretch) —\n"
            "e.g. to pull a track onto the takt the tournament needs.\n"
            "Stays set across tracks; a double-click on the fader (or the\n"
            "button below) resets it.")
        self.tempo.resetRequested.connect(self.reset_tempo)
        # Every setPlaybackRate makes the backend re-init its resampler, which
        # is the short audible gap. So while the user is dragging we only move
        # the label and apply the rate ONCE, when the handle is released.
        # Wheel / keyboard changes (no drag) fall back to a debounce timer.
        self.tempo_apply = QTimer(self)
        self.tempo_apply.setSingleShot(True)
        self.tempo_apply.setInterval(TEMPO_SETTLE_MS)
        self.tempo_apply.timeout.connect(self.apply_tempo)
        self.tempo.valueChanged.connect(self._on_tempo)
        self.tempo.sliderReleased.connect(self._on_tempo_released)
        # − / + around the fader: walk the tempo instead of hunting for it with
        # the handle, which on a 32 %-wide fader is a coarse instrument. Held,
        # they glide — the one control in this app where auto-repeat is the
        # point, not the hazard. The rate still lands once, when the stepping
        # stops: a programmatic setValue is no drag, so _on_tempo debounces it
        # exactly like a wheel notch and a glide costs one gap, not thirty.
        self.tempo_down_btn = self._tempo_step_btn("−", -TEMPO_STEP, i18n.t("slower"))
        self.tempo_up_btn = self._tempo_step_btn("+", +TEMPO_STEP, i18n.t("faster"))
        slider_row.addWidget(self.tempo_down_btn)
        slider_row.addWidget(self.tempo, stretch=1)
        slider_row.addWidget(self.tempo_up_btn)
        tempo_box.addLayout(slider_row)
        info_row = self._build_tempo_info()
        tempo_box.addLayout(info_row)
        self.tempo_box = block(tempo_box)

    def _build_tempo_info(self):
        """The row under the fader: readout, TSO, reset, 📌 pin and ♪ meter."""
        # Bottom row: the percentage / takt readout on the left, the reset and
        # the per-title auto-reset toggle on the right.
        info_row = QHBoxLayout()
        info_row.setSpacing(6)
        self.tempo_lbl = QLabel("±0.0%")
        self.tempo_lbl.setStyleSheet(
            "font-size:11px; color:#8fa3c4; font-family:Consolas,monospace;")
        info_row.addWidget(self.tempo_lbl)
        info_row.addStretch(1)
        self.tso_btn = QToolButton()
        # TSO on the German terms, CR (the WDSF Competition Rules) otherwise.
        self.tso_btn.setText(rules_name("TSO", short=True))
        self.tso_btn.setCheckable(True)
        self.tso_btn.setStyleSheet(
            "QToolButton { font-size:11px; font-weight:bold; color:#7fd4a0; }"
            "QToolButton:checked { background:#1565c0; color:#ffffff; }")
        self.tso_btn.setToolTip(rules_name(i18n.t(
            "Auto-equalize the heat tempo (toggle):\n"
            "while on, every title is pitched to the average tempo of its\n"
            "dance in this round, kept inside the TSO range (e.g. a Rumba\n"
            "at 23 → T24, a Paso Doble at 57 → T58)."), short=True))
        self.tso_btn.toggled.connect(self.tsoModeChanged.emit)
        self.tso_btn.toggled.connect(self._sync_tempo_pin)
        info_row.addWidget(self.tso_btn)
        # 🛋 Takes the TSO button's place on a party list (`show_gemuetlich`).
        self.gem_btn = QToolButton()
        self.gem_btn.setText("🛋")
        self.gem_btn.setCheckable(True)
        self.gem_btn.setStyleSheet(
            "QToolButton { font-size:11px; font-weight:bold; color:#7fd4a0; }"
            "QToolButton:checked { background:#1565c0; color:#ffffff; }")
        self.gem_tip = i18n.t(
            "Relaxed (toggle):\n"
            "while on, a title recorded faster than the top tempo set for its\n"
            "dance (⚙ Settings → 🎛 Playsets) is slowed down to it — a Jive at\n"
            "T43 plays at T41. Slower titles are left alone.")
        self.gem_btn.setToolTip(self.gem_tip)
        self.gem_btn.toggled.connect(self.gemuetlichModeChanged.emit)
        self.gem_btn.hide()
        info_row.addWidget(self.gem_btn)
        # A bare 0: Marcel (2026-12-12) did not want the ↺ the critique put
        # beside it; the tooltip says what it does.
        self.tempo_reset = QToolButton()
        self.tempo_reset.setText("0")
        self.tempo_reset.setToolTip(
            "Reset the tempo to ±0 % (or double-click the fader)")
        self.tempo_reset.clicked.connect(self.reset_tempo)
        info_row.addWidget(self.tempo_reset)
        # A checkable button (not a QCheckBox — its white indicator clashed with
        # the dark card); it lights up in the accent colour while armed. Pinned
        # is the exception, so the signal carries the reset flag, not the pin.
        self.tempo_pin = QToolButton()
        icon_button(self.tempo_pin, "pin", 12, CARD_INK)
        # Under TSO it is out of use, and Qt's own disabled icon comes out
        # lighter than the live one on the dark card, not dimmer.
        pin_icon = self.tempo_pin.icon()
        for px in (12, 24):
            pin_icon.addPixmap(icon_pixmap("pin", px, CARD_OFF), QIcon.Mode.Disabled)
        self.tempo_pin.setIcon(pin_icon)
        self.tempo_pin.setCheckable(True)
        # An icon-only button is shorter than its text neighbours by itself.
        self.tempo_pin.setSizePolicy(QSizePolicy.Policy.Fixed,
                                      QSizePolicy.Policy.Preferred)
        self.tempo_pin.setToolTip(rules_name(i18n.t(
            "📌 Pin the tempo: the fader stays where you left it when the next\n"
            "title starts.\n"
            "Off: every new title begins at ±0 %.\n"
            "Switching TSO on takes the pin off — TSO pitches each title itself."),
            short=True))
        self.tempo_pin.setStyleSheet(
            "QToolButton:checked { background:#1565c0; color:#ffffff; }")
        self.tempo_pin.toggled.connect(
            lambda on: self.tempoResetModeChanged.emit(not on))
        info_row.addWidget(self.tempo_pin)
        # ♪ and 🎚 share one button: a click, then a pick. The row has no room
        # for two — a two-digit percentage in the readout was cut off.
        self.tools_btn = QToolButton()
        self.tools_btn.setText("♪")
        self.tools_btn.setStyleSheet(
            "QToolButton[lit=\"true\"] { background:#1565c0; color:#ffffff; }")
        self.tools_btn.setToolTip(i18n.t("♪ Tempo check  ·  🎚 Equalizer"))
        # Not the button's own menu: a click with a card open closes the card
        # (see _on_tools_clicked) instead of opening the menu over it.
        menu = self.tools_menu = QMenu(self.tools_btn)
        menu.setStyleSheet(TOOLS_MENU_QSS)
        # 🎚 drawn as in the mini player, the ♪ kept as it was: both in the icon
        # column, so they line up, a little smaller than the menu's 16 px.
        self.takt_act = menu.addAction(
            boxed_icon(lambda px: glyph_pixmap("♪", px, INK), BUTTON_FONT_PX, 16),
            i18n.t("Tempo check"))
        self.takt_act.setCheckable(True)
        self.takt_act.setToolTip(
            "Tap along to the beat to measure this track's live tempo by hand,\n"
            "against a target for its dance (Sollwert) — display only, does not\n"
            "touch the fader.")
        self.takt_act.toggled.connect(self._toggle_takt_overlay)
        self.eq_act = menu.addAction(
            boxed_icon(lambda px: icon_pixmap("sliders", px, INK), 12, 16), i18n.t("Equalizer"))
        self.eq_act.setToolTip(i18n.t(
            "🎚 Equalizer: fit the music, the announcements and the pre-listen\n"
            "to the room and its speakers."))
        self.eq_act.triggered.connect(
            lambda: self.eqRequested.emit(self.tools_btn, "music"))
        menu.setToolTipsVisible(True)
        self.tools_btn.clicked.connect(self._on_tools_clicked)
        info_row.addWidget(self.tools_btn)
        return info_row

    def _name_controls(self):
        """What a screen reader says for the controls that show no words. The
        transport row names its own (`_build_transport`)."""
        for w, name in (
                (self.cue_btn, i18n.t("Jump back to the start (0:00) of this track")),
                (self.loop_btn, i18n.t("Endless repeat")),
                (self.fade_btn, i18n.t("Fade out")),
                (self.topause_btn, i18n.t("Over to the break music")),
                (self.extend_btn, i18n.t("Extend the pause")),
                (self.skip_pause_btn, i18n.t("Next dance")),
                (self.panic_btn, i18n.t("Fade out and hold")),
                (self.duck_btn, i18n.t("Duck the music")),
                (self.slider, i18n.t("Position in the title")),
                (self.wave, i18n.t("Waveform")),
                (self.vol, i18n.t("Master volume")),
                (self.tempo, i18n.t("Tempo")),
                (self.gem_btn, i18n.t("Relaxed")),
                (self.tempo_reset, i18n.t("Reset the tempo")),
                (self.tools_btn, i18n.t("Tempo check and equalizer")),
                (self.tempo_pin, i18n.t("Pin the tempo"))):
            w.setAccessibleName(name)

    def _tempo_step_btn(self, text: str, delta: int, word: str) -> QToolButton:
        """One of the − / + buttons beside the tempo fader."""
        b = QToolButton()
        b.setText(text)
        # The step and its percent sign travel together as one value: a literal
        # %% in a catalog key would be the only one in the catalog, and the
        # number is a number in every language anyway.
        b.setToolTip(i18n.t("Tempo %s %s — hold to glide")
                     % (f"{TEMPO_STEP / 10:.1f} %", word))
        name_by_tip(b)
        b.setAutoRepeat(True)
        b.setAutoRepeatDelay(400)
        b.setAutoRepeatInterval(110)
        b.setStyleSheet(
            "QToolButton { font-size:14px; font-weight:bold; padding:0 5px; }")
        b.clicked.connect(lambda _checked=False, d=delta: self._nudge_tempo(d))
        return b
