"""Building the Playing-mode panel: each group of controls, and the wiring
between them.

Mixin of PlayModePanel, split off player/widgets/play_mode_panel.py, which
keeps the panel's layout, its state and the values the player reads.
"""
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from planner.playing.announce_style import AnnounceStyle
from planner.playing.party_stop import PartyStop
from planner.playing.play_sets import (
    LEN_MAX,
    LEN_STEP,
    XFADE_DEFAULT_SECS,
    XFADE_MAX_SECS,
    XFADE_MIN_SECS,
    upgrade_xfade,
)
from planner.settings_defaults import setting
from player.widgets.panel_parts import (
    ClickWheelDoubleSpinBox,
    ClickWheelSpinBox,
    FitLabel,
    InlineEdit,
    RefreshingCombo,
    Rows,
    Toggle,
    row_box,
)
from shared.widgets import hsep
from shared.xfade_view import CrossfadeCurveButton, CrossfadeView

# ✏️ lit orange while edit mode is on.
PD_EDIT_QSS = ("QPushButton:checked { background:#ff9800; color:white;"
               " font-weight:bold; border-radius:3px; }")

if TYPE_CHECKING:
    from gui.window.hosts import PlayModePanelHost
else:
    PlayModePanelHost = object


class _MarkValueOnFocus(QObject):
    """A click into a number box marks the whole value, so what is typed
    replaces it. Unmarked, the cursor lands after the " s" suffix and Qt
    refuses every digit typed there — the box seemed to take arrow clicks only."""

    def eventFilter(self, box, event):
        if event.type() == QEvent.Type.FocusIn:
            QTimer.singleShot(0, box.selectAll)   # after the click set its cursor
        return False


class PlayModeSetupMixin(PlayModePanelHost):
    """Builds PlayModePanel's control groups once, from the saved settings."""

    def _setup_length_row(self, lyt, settings):
        """⏱ Timed play: the length ladder, its readout and the fade."""
        # ── Timed play: − / + around a big readout, stepping the length in
        # 15 s rungs up to 2:30 and then to "full" (no cut at all). One control
        # instead of a slider plus an on/off box: "full" IS the off position.
        self._secs = self._load_secs(settings)
        len_row = QHBoxLayout()
        len_row.setSpacing(6)
        self.len_minus = QPushButton("−")
        self.len_plus = QPushButton("+")
        for b in (self.len_minus, self.len_plus):
            b.setFixedSize(46, 46)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            # Scoped by type: a bare style would size the tooltips too.
            b.setStyleSheet("QPushButton{font-size:22px; font-weight:bold;}")
        self.len_minus.setToolTip(i18n.t("Shorter by %s s") % LEN_STEP)
        self.len_plus.setToolTip(
            i18n.t("Longer by %s s — past %s the title plays to its end")
            % (LEN_STEP, f"{LEN_MAX // 60}:{LEN_MAX % 60:02d}"))
        self.len_minus.clicked.connect(lambda: self._step_len(-1))
        self.len_plus.clicked.connect(lambda: self._step_len(+1))
        len_row.addWidget(self.len_minus)
        # Big mm:ss display — readable from a standing position at the desk.
        # Styled by its name only: the tooltip is a QLabel too, and a bare
        # style would put the explanation on screen in 34 px bold.
        self.len_lbl = QLabel("")
        self.len_lbl.setObjectName("playLen")
        self.len_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.len_lbl.setStyleSheet(
            "QLabel#playLen{font-size:34px; font-weight:bold; color:#1565c0;"
            "font-family:Consolas,monospace;}")
        self.len_lbl.setToolTip(
            i18n.t("Play length per song: each song is stopped after this time,\n"
                   "ramping down over the fade time first. Steps of %s s\n"
                   "up to %s; one step further is\n"
                   "'full' — no cut, every title plays to its own end.\n\n"
                   "Double-click to type an exact length (e.g. 1:37).")
            % (LEN_STEP, f"{LEN_MAX // 60}:{LEN_MAX % 60:02d}"))
        # The ladder covers the usual lengths in two taps; typing covers the
        # ones between its rungs, which −/+ can never reach.
        self.len_lbl.setCursor(Qt.CursorShape.IBeamCursor)
        self.len_lbl.mouseDoubleClickEvent = self._on_len_typed
        self.len_edit: InlineEdit | None = None    # built on first use
        self.len_edit_for: str | None = None    # set when it opens
        len_row.addWidget(self.len_lbl, stretch=1)
        len_row.addWidget(self.len_plus)
        # 🏆 Under the digits, the dance whose own length they show — so the
        # desk sees which length counts, and that −/+ moves that dance's.
        self.dance_len: tuple[str, str, int] | None = None   # code, name, secs
        self.plays_on = False   # 🥇 the title comes back up after its cut
        self.len_dance_lbl = QLabel("")
        self.len_dance_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Wraps: "Langsamer Walzer, 2. Zwischenrunde — …" on a 250px panel
        # would otherwise widen the column and push −/+ aside (Mac).
        self.len_dance_lbl.setWordWrap(True)
        self.len_dance_lbl.setStyleSheet("color:#b8860b; font-weight:bold;")
        self.len_dance_lbl.setToolTip(
            i18n.t("This dance has its own play length in the 🏆 tournament set\n"
                   "(⚙ Settings → 🎛 Playsets). − / + and typing change it there."))
        self.len_dance_lbl.hide()
        # While one list plays and the panel is on another (a deck, the
        # wishlist), everything it shows is that other list's: said in orange,
        # so nobody turns a knob here expecting the music to follow.
        self.not_playing_lbl = QLabel("")
        self.not_playing_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.not_playing_lbl.setStyleSheet("color:#b8860b; font-weight:bold;")
        self.not_playing_lbl.hide()
        len_col = QVBoxLayout()
        len_col.setSpacing(0)
        len_col.addWidget(self.not_playing_lbl)
        len_col.addLayout(len_row)
        len_col.addWidget(self.len_dance_lbl)
        lyt.addWidget(row_box(len_col))

        fade_row = QHBoxLayout()
        fade_row.addWidget(QLabel("Fade-out:"))
        # Half seconds: at 3 s a fade is already gentle, and the difference
        # between 1.5 and 2 is audible on the floor — whole seconds are too
        # coarse a ladder down at the short end.
        self.fade_spin = ClickWheelDoubleSpinBox()
        self.fade_spin.setRange(0, 10)
        self.fade_spin.setDecimals(1)
        self.fade_spin.setSingleStep(0.5)
        self.fade_spin.setSuffix(" s")
        self.fade_spin.setValue(float(setting(settings, "fade_secs")))
        self.fade_spin.setToolTip("Volume ramps to 0 over the last N seconds,\n"
                                  "in steps of half a second")
        fade_row.addWidget(self.fade_spin)
        self.fade_inside_check = QCheckBox("within the length")
        self.fade_inside_check.setChecked(bool(setting(settings, "fade_inside")))
        self.fade_inside_check.setToolTip(
            "Ticked: the fade-out ends at the play length.\n"
            "Unticked: the title plays its full length, then fades out.")
        fade_row.addWidget(self.fade_inside_check)
        fade_row.addStretch(1)
        lyt.addWidget(row_box(fade_row))

        lyt.addWidget(hsep())

    def _setup_paso_doble(self, lyt, settings):
        """Paso Doble: stop after a highlight, manual marks and edit mode."""
        # ── Paso Doble: stop after a highlight instead of the fade ──
        self.pd_check = Toggle("🐂  Stop Paso Doble after highlight")
        self.pd_check.setToolTip(
            "A Paso Doble under this switch is never faded out and ignores\n"
            "the play length — it is danced to its choreographed highlights.\n"
            "the highlights (crescendo → dramatic drop) are auto-detected\n"
            "in the background and the music shuts off at once when the\n"
            "chosen one (its closing gong) hits. A highlight detection\n"
            "can't pin down falls back to the standard phrasing\n"
            "(1st ≈ 0:45, 2nd ≈ 1:15).\n\n"
            "Off, a Paso Doble is an ordinary title: the play length cuts it\n"
            "and the fade takes it out, like every other dance.")
        self.pd_check.setChecked(bool(setting(settings, "pd_highlight_stop")))
        lyt.addWidget(self.pd_check)

        # Everything in this box belongs to the switch: which highlight stops
        # the dance and the marking tools. With the switch off none of it does
        # anything, and the desk column is the one place in the app where a
        # screenful of dead controls costs a scroll mid-round. The wait after
        # the call is NOT in here — it is about how a PD starts, not how it
        # ends, and it applies just as much with the stop switched off.
        self.pd_sub_box = Rows()
        lyt.addWidget(self.pd_sub_box)

        pd_row = QHBoxLayout()
        pd_row.addWidget(QLabel("Stop after highlight:"))
        self.pd_spin = ClickWheelSpinBox()
        self.pd_spin.setRange(1, 3)
        self.pd_spin.setValue(max(1, min(3, int(setting(settings, "pd_highlight_n")))))
        self.pd_spin.setToolTip(
            "Which highlight ends the Paso Doble — usually the 2nd,\n"
            "in rare cases the 3rd.")
        self.pd_spin_tip = self.pd_spin.toolTip()
        # 🏆 The panel's own number while a round's pick shows in the spin
        # (`set_round_pd_n`), else None — the spin holds it itself.
        self.pd_own_n: int | None = None
        pd_row.addWidget(self.pd_spin)
        pd_row.addStretch(1)
        self.pd_sub_box.add(row_box(pd_row))

        self._add_pd_mark_tools()

        # The couples walk on and take position when the dance is called — a
        # Paso Doble that starts on the word is danced from the wrong bar.
        pd_call_row = QHBoxLayout()
        pd_call_row.addWidget(QLabel("Start after:"))
        self.pd_delay_spin = ClickWheelDoubleSpinBox()
        self.pd_delay_spin.setDecimals(1)
        self.pd_delay_spin.setSingleStep(0.5)
        self.pd_delay_spin.setRange(0, 60)
        self.pd_delay_spin.setSuffix(" s")
        self.pd_delay_spin.setValue(
            max(0.0, min(60.0, float(setting(settings, "pd_start_delay")))))
        self.pd_delay_spin.setToolTip(
            "Hold a Paso Doble back this long before the music starts, so the\n"
            "couples reach their position after the dance is called. Applies\n"
            "to every way a PD is started — ▶, a double-click, auto-advance.\n"
            "0 s = start at once, like every other dance.\n\n"
            "With 🔈 Announce next dance on, the app makes the call and the\n"
            "seconds run from it; off, the hall's announcer does and the wait\n"
            "runs silently — counted down on this panel either way.")
        pd_call_row.addWidget(self.pd_delay_spin)
        pd_call_row.addStretch(1)
        lyt.addWidget(row_box(pd_call_row))

        lyt.addWidget(hsep())

    def _add_pd_mark_tools(self):
        """🎯 Marking a highlight, ✖ forgetting them, ✏️ edit mode and its chips."""
        # Manual learning: click exactly when a highlight hits while the PD plays.
        pd_learn_row = QHBoxLayout()
        self.pd_learn_btn = QPushButton("🎯  Mark highlight now")
        self.pd_learn_btn.setFixedHeight(26)
        self.pd_learn_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.pd_learn_btn.setToolTip(
            "While a Paso Doble plays, click exactly when a highlight (the\n"
            "dramatic gong / drop) hits to teach its position. Click again at\n"
            "the 2nd / 3rd highlight. Manually learned highlights are flagged\n"
            "in the database and are never overwritten by 🐂 auto-detection.")
        self.pd_learn_btn.clicked.connect(self.pdLearnRequested.emit)
        pd_learn_row.addWidget(self.pd_learn_btn, stretch=1)
        self.pd_clear_btn = QPushButton("✖")
        self.pd_clear_btn.setFixedHeight(26)
        self.pd_clear_btn.setFixedWidth(30)
        self.pd_clear_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.pd_clear_btn.setToolTip(
            "Forget the current track's learned highlights\n"
            "(falls back to 🐂 auto-detection on the next play).")
        self.pd_clear_btn.clicked.connect(self.pdClearRequested.emit)
        pd_learn_row.addWidget(self.pd_clear_btn)
        self.pd_learn_box = row_box(pd_learn_row)
        self.pd_sub_box.add(self.pd_learn_box)

        # ✏️ Edit mode: while it's on nothing cuts the Paso Doble, so a later
        # crash can actually be reached, heard and marked. Without it the very
        # mark you just set becomes the stop and the title ends on the spot.
        self.pd_edit_btn = QPushButton("✏️  Edit highlights")
        self.pd_edit_btn.setCheckable(True)
        self.pd_edit_btn.setFixedHeight(26)
        self.pd_edit_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.pd_edit_btn.setToolTip(
            "Pause the music and suspend the highlight stop, so the whole Paso\n"
            "Doble is reachable while you set its marks: scrub to a crash, ⏯ to\n"
            "listen, hit 🎯, delete a wrong mark with its ✕. Marking within 3 s\n"
            "of an existing mark moves that one instead of adding a fourth.\n\n"
            "Leaving edit mode arms the stop again and PAUSES at it the next\n"
            "time it's reached, so you can hear whether the mark sits right.")
        self.pd_edit_btn.setStyleSheet(PD_EDIT_QSS)
        self.pd_edit_btn.toggled.connect(self._on_pd_edit)
        self.pd_sub_box.add(self.pd_edit_btn)

        # Mark chips, only while editing: "0:44 ✕  1:15 ✕  2:01 ✕".
        self.pd_marks_box = QWidget()
        self.pd_marks_lyt = QHBoxLayout(self.pd_marks_box)
        self.pd_marks_lyt.setContentsMargins(0, 0, 0, 0)
        self.pd_marks_lyt.setSpacing(4)
        self.pd_marks_box.setVisible(False)
        self.pd_sub_box.add(self.pd_marks_box)
        self.set_pd_loaded(False)   # nothing on the deck yet

    def _setup_auto_advance(self, lyt, settings):
        """⏭ Auto-advance, repeat and the pause between two titles."""
        # ── Auto-advance: heat flow without touching the mouse ──
        self.advance_check = Toggle("⏭  Auto-advance to next song")
        self.advance_check.setToolTip(
            "When a song ends (fade-out or natural end), pause for the\n"
            "configured time, then play the next song row of the deck —\n"
            "so a whole round runs through hands-free. Stops at the end\n"
            "of the round (🏁) — the next round is started manually.\n\n"
            "Switching it off stops 🔈 Announce next dance too: nothing\n"
            "should call a dance that nothing then plays. Switching it\n"
            "back on restores the announcement you had.\n\n"
            "Every playlist keeps its own answer: this is the one of the\n"
            "list last clicked, the same as the ⏭/✋ under that deck.")
        self.advance_check.setChecked(bool(setting(settings, "auto_advance")))
        lyt.addWidget(self.advance_check)

        # Hangs off auto-advance: without it the last title is followed by
        # nothing anyway, so there is no end to run past.
        self.repeat_check = Toggle("🔁  Start again at the end")
        self.repeat_check.setToolTip(
            "When the LAST title of the list has finished, carry on with its\n"
            "first one instead of stopping — so a party keeps its music going\n"
            "without anybody at the desk.\n\n"
            "The 🏁 end of a round is untouched: that one happens between\n"
            "rounds, and still waits for the operator.\n\n"
            "Needs ⏭ auto-advance.")
        self.repeat_check.setChecked(bool(setting(settings, "repeat_list")))
        lyt.addWidget(self.repeat_check)

        self._add_stop_row(lyt, settings)

        pause_row = QHBoxLayout()
        # The caption IS the switch — unchecked, songs run back to back and the
        # configured time stays in the box for switching back.
        self.pause_check = Toggle("Pause between songs:")
        self.pause_check.setChecked(bool(setting(settings, "pause_enabled")))
        self.pause_check.toggled.connect(self._on_pause_on)
        pause_row.addWidget(self.pause_check)
        self.pause_spin = ClickWheelSpinBox()
        self.pause_spin.setRange(0, 120)
        self.pause_spin.setSuffix(" s")
        self.pause_spin.setValue(int(setting(settings, "pause_secs")))
        self.pause_spin.setToolTip(
            "Time for the couples to change / catch breath before the next song")
        pause_row.addWidget(self.pause_spin)
        pause_row.addStretch(1)
        # Kept, because the whole row leaves the panel together with the 🔁
        # tick above it when there is no auto-advance to hang a pause on.
        self.pause_row_box = row_box(pause_row)
        lyt.addWidget(self.pause_row_box)

        self._add_xfade_row(lyt, settings)

        self._add_pause_music_rows(lyt, settings)

    def _add_stop_row(self, lyt, settings):
        """⏹ When the music stops by itself. The rule is never read from the
        settings: it is set for one evening (see planner/playing/party_stop.py).
        Only how an "At …" time ends the title on air is."""
        self.party_stop = PartyStop()
        stop_row = QHBoxLayout()
        stop_row.setSpacing(4)
        stop_row.addWidget(QLabel("⏹  Stop:"))
        self.stop_combo = QComboBox()
        for text, key in (("Never", "never"), ("After this title", "this"),
                          ("After … titles", "count"), ("At …", "time")):
            self.stop_combo.addItem(text, key)
        self.stop_combo.setToolTip(
            "Let the music stop by itself: after the title playing now,\n"
            "after a number of titles (the one playing now is the first),\n"
            "or with the first title that ends at or after a time of day.\n\n"
            "A title is not cut: it plays to its end, then the next one\n"
            "waits on the player for ⏯ — unless an \"At …\" time is set to\n"
            "fade it. A ⏭ skip does not count as an end.\n\n"
            "Set for this evening only — it is not saved.\n\n"
            "Needs ⏭ auto-advance.")
        stop_row.addWidget(self.stop_combo)
        self.stop_count_spin = ClickWheelSpinBox()
        self.stop_count_spin.setRange(2, 99)
        self.stop_count_spin.setValue(5)
        self.stop_count_spin.setToolTip(
            "How many titles, the one playing now included —\n"
            "the count beside it runs down as they end.")
        stop_row.addWidget(self.stop_count_spin)
        # In the amber and bold of the length hint above: what is still to
        # end, while the spinner keeps the number that was set.
        self.stop_count_lbl = QLabel("")
        self.stop_count_lbl.setStyleSheet("color:#b8860b; font-weight:bold;")
        self.stop_count_lbl.setToolTip(
            "Titles still to end, the one playing now included.")
        stop_row.addWidget(self.stop_count_lbl)
        # Filled when "At …" is chosen and whenever the list opens: only
        # times still to come are offered, and the panel may stand for hours.
        self.stop_time_combo = RefreshingCombo()
        self.stop_time_combo.setMaxVisibleItems(12)
        self.stop_time_combo.setToolTip(
            "The first title that ends at or after this time is the last.\n"
            "Only times still to come are offered, on through midnight to about 2.\n"
            "Double-click the time to type any other.")
        stop_row.addWidget(self.stop_time_combo)
        # How the "At …" time ends the title on air — unlike the rule this is
        # a preference, and saved.
        self.stop_at_mode_combo = QComboBox()
        for text, key in (("play it to its end", "end"),
                          ("fade out at the time", "fade"),
                          ("hybrid: fade if ≥ 1:30 played", "hybrid")):
            self.stop_at_mode_combo.addItem(text, key)
        at_mode = self.stop_at_mode_combo.findData(
            setting(settings, "stop_at_mode"))
        self.stop_at_mode_combo.setCurrentIndex(max(0, at_mode))
        self.stop_at_mode_combo.setToolTip(
            "What the title playing at the time does:\n\n"
            "Play it to its end — the first title that ends at or after the\n"
            "time is the last.\n"
            "Fade out at the time — it fades out the moment the time comes.\n"
            "Hybrid — it fades if it had played 1:30 by then, a younger\n"
            "one plays to its end.\n\n"
            "A title that starts after the time always plays to its end.\n"
            "This choice is remembered.")
        stop_row.addWidget(self.stop_at_mode_combo)
        stop_row.addStretch(1)
        self.stop_row_box = row_box(stop_row)
        lyt.addWidget(self.stop_row_box)
        self._add_closing_row(lyt, settings)

    def _add_closing_row(self, lyt, settings):
        """🌙 The title that plays once the planned stop has ended the music —
        a saved preference, like how an "At …" time ends the title."""
        self._closing_song = str(setting(settings, "closing_song") or "")
        closing_row = QHBoxLayout()
        closing_row.setSpacing(4)
        closing_row.addWidget(QLabel("🌙  Then:"))
        self.closing_lbl = QLabel("")
        self.closing_lbl.setStyleSheet("color:#555; font-style:italic;")
        self.closing_lbl.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        closing_row.addWidget(self.closing_lbl, stretch=1)
        pick = QToolButton()
        pick.setText("📂")
        pick.setToolTip(
            "A closing song that plays once the stop has ended the music —\n"
            "\"Who moved the clock today\". It plays at the music's volume to\n"
            "its end (🔉↓ fades it); then the next title waits for ⏯.\n"
            "Only after the planned stop, never after ⏹ by hand.")
        pick.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        pick.clicked.connect(self._pick_closing_song)
        closing_row.addWidget(pick)
        clear = QToolButton()
        clear.setText("✕")
        clear.setToolTip("No closing song")
        clear.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        clear.clicked.connect(lambda: self._set_closing_song(""))
        closing_row.addWidget(clear)
        self.closing_box = row_box(closing_row)
        lyt.addWidget(self.closing_box)
        self._refresh_closing_lbl()

    def _add_pause_music_rows(self, lyt, settings):
        """🎶 Where the pause music lives now: the cartwall's ▶ queue."""
        # In a folder of its own, so it leaves the panel with the pause.
        self.pause_sub_box = Rows()
        lyt.addWidget(self.pause_sub_box)
        self.pause_hint_lbl = QLabel()
        self.pause_hint_lbl.setStyleSheet("color:#555; font-style:italic;")
        self.pause_hint_lbl.setWordWrap(True)
        self.pause_sub_box.add(self.pause_hint_lbl)
        self.set_pause_music_hint(wishlist=False)

    def set_pause_music_hint(self, *, wishlist: bool):
        """The grey line under the pause: a ⭐ wishlist's pauses stay silent
        (Marcel: the 🎶 pause music belongs to the playlists and the 🎉
        party list), every other list's are the cartwall's ▶ queue."""
        self.pause_hint_lbl.setText(
            i18n.t("🎶 Pause music: off for a wishlist, its pauses stay silent.")
            if wishlist else
            i18n.t("🎶 Pause music: the cartwall's ▶ queue plays its 🎶 Background pads."))

    def _add_xfade_row(self, lyt, settings):
        """🔀 The crossfade switch, its seconds, curve and picture."""
        # 🔀 Crossfade: the next title comes in under the end of this one.
        # Only between titles that follow with no gap, so the row comes and
        # goes with the pause row and greys out while there is a pause. The
        # caption IS the switch, as on the pause row: off, the seconds stay in
        # the box, so switching it on comes back on a length worth hearing.
        xf_row = QHBoxLayout()
        self.xfade_check = Toggle("🔀  Crossfade:")
        self.xfade_check.setToolTip(
            "The last seconds of a title and the first of the next play\n"
            "together: the old one fades out while the new one fades in,\n"
            "so the floor never hears a gap. Only where the list walks on\n"
            "by itself with no pause — a heat keeps its gap. Not after a\n"
            "🏁 round, a 🔁 title or a 🐂 Paso Doble run to its highlight.\n\n"
            "Off: one title ends, then the next starts. Every playlist\n"
            "keeps its own answer.")
        xf_row.addWidget(self.xfade_check)
        stored = upgrade_xfade({key: settings[name] for key, name in (
            ("xfade", "xfade_secs"), ("xfade_on", "xfade_on")) if name in settings})
        self.xfade_check.setChecked(bool(stored.get("xfade_on", False)))
        self.xfade_spin = ClickWheelDoubleSpinBox()
        self.xfade_spin.setRange(XFADE_MIN_SECS, XFADE_MAX_SECS)
        self.xfade_spin.setDecimals(1)
        self.xfade_spin.setSingleStep(0.5)
        self.xfade_spin.setSuffix(" s")
        self.xfade_spin.setValue(float(stored.get("xfade", XFADE_DEFAULT_SECS)))
        self.xfade_spin.setToolTip(
            "How long the two titles play together — half-second steps")
        xf_row.addWidget(self.xfade_spin)
        xf_row.addStretch(1)
        # The curve and its picture on a line of their own under the switch:
        # beside it they made this the panel's widest row.
        curve_row = QHBoxLayout()
        curve_row.addSpacing(24)
        self.xfade_curves = CrossfadeCurveButton()
        self.xfade_curves.set_curve(str(setting(settings, "xfade_curve")))
        curve_row.addWidget(self.xfade_curves)
        self.xfade_view = CrossfadeView()
        curve_row.addWidget(self.xfade_view)
        curve_row.addStretch(1)
        self.xfade_check.toggled.connect(self._sync_xfade_row)
        self.xfade_spin.valueChanged.connect(self._sync_xfade_row)
        self.xfade_curves.curveChanged.connect(self._sync_xfade_row)
        self._sync_xfade_row()
        xf_lines = QVBoxLayout()
        xf_lines.setSpacing(2)
        xf_lines.addLayout(xf_row)
        xf_lines.addLayout(curve_row)
        self.xfade_row_box = row_box(xf_lines)
        lyt.addWidget(self.xfade_row_box)

    def _setup_announce(self, lyt, settings):
        """🗣 The spoken cue for the couples: the switch, its timing and the
        voice chosen in ⚙ Settings."""
        # Spoken cue for the couples, timed to land just before the pause ends.
        self.announce_check = Toggle("🔈  Announce next dance")
        self.announce_check.setToolTip(
            "Say the next dance out loud shortly before the pause ends\n"
            "(\"Nächster Tanz: Langsamer Walzer\"). Without a pause the dance\n"
            "is named as the title starts instead (\"Langsamer Walzer\") —\n"
            "over the first bars or before them, as ⚙ Settings → 🔊 Sound &\n"
            "player has it.")
        self.announce_check.setChecked(bool(setting(settings, "announce_next")))
        # What ✋ Manual switched off, so ⏭ Auto can put it back. Deliberately
        # not persisted: a session that ends in Manual starts in Manual, and
        # there is nothing left to restore.
        self.announce_before_manual = False
        # …and that of the lists not on the panel now, by list.
        self.manual_memory_by_list = {}
        lyt.addWidget(self.announce_check)

        # What goes with the call: none of it is worth a line when nothing is
        # announced.
        self.announce_sub_box = Rows()
        lyt.addWidget(self.announce_sub_box)

        # Voice, heat and where the call sits against the first bar are set
        # once per venue in ⚙ Settings; the panel only names them, the way
        # the play length names a dance's own length.
        self.announce_style = AnnounceStyle.from_settings(settings)
        self.announce_style_lbl = FitLabel("")
        # Under the first word of the switch's caption, past its 🔈 — not
        # centred across the column.
        self.announce_style_lbl.setIndent(self.announce_check.word_left())
        # The panel can be 250px: too long for the indent, the text takes the
        # whole width centred, and only then shrinks to stay on one row.
        self.announce_style_lbl.setStyleSheet("color:#b8860b; font-weight:bold;")
        self.announce_style_lbl.setToolTip(
            i18n.t("The voice, the heat number and whether the dance is\n"
                   "named over the music or before it are set in\n"
                   "⚙ Settings → 🔊 Sound & player."))
        self.announce_sub_box.add(self.announce_style_lbl)
        self._refresh_announce_style()

        lyt.addWidget(hsep())

    def _setup_play_options(self, lyt, settings):
        """Loudness, cover art, double-click and pick-up-where-left."""
        # ── Loudness equalization (EBU R128) ──
        self.loudness_check = Toggle("🔊  Equalize volume")
        self.loudness_check.setToolTip(
            "Compensate loudness differences between tracks on playback:\n"
            "each song's measured EBU R128 loudness is pulled towards a common\n"
            "target, so quiet old recordings and loud modern masters play at\n"
            "a similar level. Needs 📊 Analyze loudness (⚙ Settings) first.")
        self.loudness_check.setChecked(bool(setting(settings, "loudness_eq")))
        # The box stays clickable so the user can always toggle their intent; whether
        # equalization is ACTUALLY applied is gated separately on `_loudness_available`
        # (set once measured loudness exists). Disabling it would trap a checked box.
        self.loudness_available = False
        lyt.addWidget(self.loudness_check)

        # ── ▶️ What a double-click on a title in the deck does ──
        self.dblclick_check = Toggle("▶️  Double-click starts the title")
        self.dblclick_check.setToolTip(
            "On: a double-click in a deck puts the title on the speakers at\n"
            "once — what a party wants.\n"
            "Off: it is only CUED on the player (loaded, shown, silent) and ⏯\n"
            "starts it — what a heat wants, where the music begins when the\n"
            "couples are on the floor and not a moment earlier.\n\n"
            "Part of the play sets: off in every one of them until you switch it on.")
        self.dblclick_check.setChecked(bool(setting(settings, "dblclick_plays")))
        lyt.addWidget(self.dblclick_check)

        # ── ↩ Pick a title up where it was left ──
        self.remember_check = Toggle("↩  Remember where a title stopped")
        self.remember_check.setToolTip(
            "There is one player for every deck, so leaving a title to hear\n"
            "another one loses your place in it. On: the spot a title stopped\n"
            "at is kept and it starts there again — marked by a tick on the\n"
            "seek bar and by ↩ mm:ss on its row.\n\n"
            "A title played to its end keeps no mark, and the marks are\n"
            "forgotten when the app closes.")
        self.remember_check.setChecked(bool(setting(settings, "remember_pos")))
        lyt.addWidget(self.remember_check)

        lyt.addWidget(hsep())

    def _setup_play_set_buttons(self, lyt, settings):
        """🏆/🎉 The tournament and party play-set buttons."""
        # ── 🏆 Tournament play set: the competition values in one press ──
        # Above the party button on purpose: it is the one you reach for when a
        # party list has just left the panel somewhere else, and the pair reads
        # as what it is — tournament above, party below.
        self.tournament_btn = QPushButton("🏆  Tournament set")
        self.tournament_btn.setCheckable(True)   # lit while the panel is on it
        self.tournament_btn.setFixedHeight(26)
        self.tournament_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tournament_btn.setToolTip(
            "Put the panel back on the competition values in one go: the\n"
            "configured play length, no pause between songs, no auto-advance\n"
            "and no spoken announcement — the settings a heat is run with.\n\n"
            "Lit gold while the panel stands on those values, the way 🎉 is lit\n"
            "purple during a party. Switches the 🎉 party set off. What exactly\n"
            "it sets is yours to change: ⚙ Settings → 🎛 Playsets.\n"
            "\n"
            "Clicked while lit, it switches itself off: the list goes back to\n"
            "the values it had before the set was pressed.")
        self.tournament_btn.setStyleSheet(
            "QPushButton:checked { background:#b8860b; color:white;"
            " font-weight:bold; border-radius:3px; }")
        self.tournament_btn.clicked.connect(self.tournamentSetRequested.emit)
        lyt.addWidget(self.tournament_btn)

        # ── 🎉 Party play set: the settings a party needs at once ──
        self.party_btn = QPushButton("🎉  Party set")
        self.party_btn.setCheckable(True)
        self.party_btn.setFixedHeight(26)
        self.party_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.party_btn.setToolTip(
            "Switch the tournament settings over to party playing in one go:\n"
            "every title to its full length, auto-advance to the next one, no\n"
            "pause (so no break music) in between and no spoken announcement.\n\n"
            "Applied by itself as soon as you play from the 🤸 Practice /\n"
            "party list, and switched back when a tournament deck takes over —\n"
            "a toast says what changed either way. What exactly it sets is\n"
            "yours to change: ⚙ Settings → 🎛 Playsets.\n"
            "\n"
            "Clicked while lit, it switches itself off: the list goes back to\n"
            "the values it had before the set was pressed.")
        self.party_btn.setStyleSheet(
            "QPushButton:checked { background:#7b1fa2; color:white;"
            " font-weight:bold; border-radius:3px; }")
        self.party_btn.toggled.connect(self.partySetToggled.emit)
        lyt.addWidget(self.party_btn)

        # ── 🏃 Training play set: a party's way, with a pause to talk in ──
        self.training_btn = QPushButton("🏃  Training set")
        self.training_btn.setCheckable(True)
        self.training_btn.setFixedHeight(26)
        self.training_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.training_btn.setToolTip(
            "Play a training: every title to its end, one after the other,\n"
            "with a pause of 25 s in between to talk and take position, and\n"
            "the Paso Doble starting 2 s after it is called. What exactly it\n"
            "sets is yours to change: ⚙ Settings → 🎛 Playsets.\n"
            "\n"
            "Clicked while lit, it switches itself off: the list goes back to\n"
            "the values it had before the set was pressed.")
        self.training_btn.setStyleSheet(
            "QPushButton:checked { background:#2e7d32; color:white;"
            " font-weight:bold; border-radius:3px; }")
        self.training_btn.toggled.connect(self.trainingSetToggled.emit)
        lyt.addWidget(self.training_btn)

        # One button instead of the pair: the face of the same two, naming the
        # set that is on. The pair stays the model, so every light, signal and
        # test keeps working; ⚙ Settings can bring the pair back.
        self.set_toggle_btn = QPushButton()
        self.set_toggle_btn.setFixedHeight(26)
        self.set_toggle_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.set_toggle_btn.setToolTip(
            "The play set the panel stands on — 🏆 tournament (gold),\n"
            "🎉 party (purple) or 🏃 training (green). A click goes on to the\n"
            "next one in that order, from training back to tournament; with\n"
            "none on, to the tournament set. What each sets is yours to\n"
            "change: ⚙ Settings → 🎛 Playsets.")
        self.set_toggle_btn.clicked.connect(self._on_set_toggle)
        self._build_celebrate_btn(lyt)
        self.tournament_btn.toggled.connect(self._sync_set_toggle)
        self.party_btn.toggled.connect(self._sync_set_toggle)
        self.training_btn.toggled.connect(self._sync_set_toggle)
        lyt.addWidget(self.set_toggle_btn)
        self.set_single_set_button(setting(settings, "single_set_button") is not False)

    def _build_celebrate_btn(self, lyt):
        """🥇 Whether every title of the list on the panel plays on after the
        play length - a value of the list, like the others. Hidden while
        the length is "full": there is no cut to play on after."""
        self.celebrate_btn = Toggle("🥇  Celebration: music plays on")
        self.celebrate_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        # `clicked`, not `toggled`: showing the state must not look like a click.
        self.celebrate_btn.clicked.connect(
            lambda checked=False: self.celebrateToggled.emit(checked))
        # Parent it first: setVisible(True) on a parentless widget opens it as
        # a window of its own.
        lyt.addWidget(self.celebrate_btn)
        self._sync_celebrate_enabled()

    def set_celebrate(self, on: bool):
        """🥇 Show the list's state, without a click."""
        self.celebrate_btn.setChecked(bool(on))

    def _sync_celebrate_enabled(self):
        """🥇 Hidden with a play length of "full": there is no cut to play on
        after, like the crossover rows that only show where they matter.
        Greyed out under ⏭ Auto: the pause and the next title follow each
        title there, so it never plays on (see `_celebration_due`)."""
        btn = getattr(self, "celebrate_btn", None)
        if btn is None:
            return
        cut = self._shown_secs() != 0
        btn.setVisible(cut)
        advance = getattr(self, "advance_check", None)
        btn.setEnabled(advance is None or not advance.isChecked())
        btn.setToolTip(i18n.t(
            "Every title of this list plays on after the play length: the\n"
            "music comes back up while the couples celebrate.\n"
            "Works only with a play length set, not with 'full',\n"
            "and only in ✋ Manual, not with ⏭ auto-advance."))

    def set_single_set_button(self, on: bool):
        """One toggle (the default) or the 🏆 / 🎉 pair, from ⚙ Settings."""
        self.set_toggle_btn.setVisible(on)
        self.tournament_btn.setVisible(not on)
        self.party_btn.setVisible(not on)
        self.training_btn.setVisible(not on)
        self._sync_set_toggle()

    def _sync_set_toggle(self, *_):
        """The single button's text and colour follow the set that is on."""
        if self.party_btn.isChecked():
            text, bg = "🎉  Party set", "#7b1fa2"
        elif self.training_btn.isChecked():
            text, bg = "🏃  Training set", "#2e7d32"
        elif self.tournament_btn.isChecked():
            text, bg = "🏆  Tournament set", "#b8860b"
        else:
            self.set_toggle_btn.setText("🏆 / 🎉 / 🏃  Play set")
            self.set_toggle_btn.setStyleSheet("")
            return
        self.set_toggle_btn.setText(text)
        self.set_toggle_btn.setStyleSheet(
            "QPushButton { background:%s; color:white; font-weight:bold;"
            " border-radius:3px; }" % bg)

    def _on_set_toggle(self, *_):
        """A click goes over to the other set (tournament when none is on)."""
        if self.tournament_btn.isChecked():
            self.party_btn.click()
        elif self.party_btn.isChecked():
            self.training_btn.click()
        else:
            self.tournament_btn.click()

    def _setup_presenter(self, lyt, settings):
        """🖥 The presenter screen: switch, palette and monitor."""
        # ── 🖥 Presenter screen: what's playing + what's next, hall-sized ──
        pres_row = QHBoxLayout()
        pres_row.setSpacing(4)
        self.presenter_btn = QPushButton("🖥  Presenter")
        self.presenter_btn.setCheckable(True)
        self.presenter_btn.setFixedHeight(26)
        self.presenter_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.presenter_btn.setToolTip(
            "Open a second, full-screen window showing only the running title\n"
            "with its dance and the next three songs — big and plain, for a\n"
            "beamer or a monitor turned towards the floor. Pick the screen\n"
            "next to it; Esc (or this button) closes it again.")
        self.presenter_btn.setStyleSheet(
            "QPushButton:checked { background:#1565c0; color:white;"
            " font-weight:bold; border-radius:3px; }")
        self.presenter_btn.toggled.connect(self.presenterToggled.emit)
        pres_row.addWidget(self.presenter_btn, stretch=1)
        self.presenter_screen_combo = QComboBox()
        self.presenter_screen_combo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.presenter_screen_combo.setToolTip(
            "Which monitor the presenter screen fills. Same screen as the app\n"
            "is fine too — double-click the presenter window to shrink it back\n"
            "out of full screen.")
        pres_row.addWidget(self.presenter_screen_combo)
        # The palette it wears is set once per venue: ⚙ Settings → 🎨 Look.
        self.timetable_btn = QPushButton("🕒")
        self.timetable_btn.setFixedSize(30, 26)
        self.timetable_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.timetable_btn.setToolTip(
            "The evening's running order — when dinner is, when the opening\n"
            "dance is — as a second page on the presenter screen.\n\n"
            "Type it here; on the screen itself, T (or its 🕒 button) switches\n"
            "to it, and it can fade between the two pages by itself.")
        self.timetable_btn.clicked.connect(self.timetableRequested.emit)
        pres_row.addWidget(self.timetable_btn)
        lyt.addWidget(row_box(pres_row))
        # 📱 The phone remote starts from ⚙ Settings only (Marcel 2026-11-30).

        # The monitor the presenter is wanted on, by name. It outlives an
        # unplug: the combo falls back to what is there, and goes back to
        # this one as soon as it is connected again.
        self.screen_name = str(setting(settings, "presenter_screen_name"))
        self.fill_screens(int(setting(settings, "presenter_screen")))
        self.presenter_screen_combo.currentIndexChanged.connect(
            self._on_screen_picked)
        self.presenter_screen_combo.currentIndexChanged.connect(
            self.presenterScreenChanged.emit)
        # A beamer usually gets plugged in AFTER the app is started — keep the
        # list in step with what's actually connected.
        app = QGuiApplication.instance()
        if isinstance(app, QGuiApplication):
            # Bound methods, not lambdas: Qt drops the connection with the
            # panel, a lambda would outlive it and be called on a dead object.
            app.screenAdded.connect(self._on_screens_changed)
            app.screenRemoved.connect(self._on_screens_changed)

    def _on_screens_changed(self, _screen=None):
        self.fill_screens()

    def _setup_awake_and_countdown(self, lyt, settings):
        """☀ The screensaver hold and the live countdown."""
        # ── ☀ Hold the screensaver off while the desk is working ──
        self.awake_check = Toggle("☀  Keep the screen awake")
        self.awake_check.setToolTip(
            "Keep the screensaver and the display timeout off while music is\n"
            "playing or the presenter screen is open.\n\n"
            "The system counts idle time from the mouse and the keyboard,\n"
            "never from the speakers — so an hour of music with nobody touching\n"
            "the desk blanks the screen mid-heat, the beamer included. It goes\n"
            "back to its normal timeouts ten minutes after both have ended.")
        self.awake_check.setChecked(bool(setting(settings, "keep_awake")))
        lyt.addWidget(self.awake_check)

        lyt.addWidget(hsep())

        # ── Live countdown of the current song ──
        self.countdown_lbl = QLabel("")
        self.countdown_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.countdown_lbl.setStyleSheet(
            "font-size:22px; font-family:Consolas,monospace; color:#444;")
        self.countdown_text: str | None = None   # last set_countdown text
        lyt.addWidget(self.countdown_lbl)

        lyt.addStretch(1)

    def _setup_gear(self, lyt):
        """⚙ The settings gear, for a player-only install."""
        # ── ⚙ Settings, in the corner the ConfigPanel keeps it ──
        # A player-only install never shows the planning panel, so its gear is
        # out of reach and the app mode could not be changed back. This one sits
        # in the same spot of the same left panel — the hand goes to the same
        # place. Hidden in every other mode: there the planning gear is the one.
        self.settings_btn = QPushButton("⚙")
        self.settings_btn.setFixedSize(26, 26)
        self.settings_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.settings_btn.setToolTip(
            "Settings — app mode, library paths & analysis")
        self.settings_btn.clicked.connect(self.settingsRequested)
        self.gear_box = QWidget()
        glyt = QVBoxLayout(self.gear_box)
        glyt.setContentsMargins(0, 0, 0, 0)
        glyt.setSpacing(4)
        gear_row = QHBoxLayout()
        gear_row.setContentsMargins(0, 0, 0, 0)
        gear_row.addStretch(1)
        gear_row.addWidget(self.settings_btn)
        glyt.addLayout(gear_row)
        self.gear_box.setVisible(False)
        lyt.addWidget(self.gear_box)

    def _connect_signals(self, settings):
        """Every control's change reaches settingsChanged; initial sync."""
        self.mark_on_focus = _MarkValueOnFocus(self)
        for box in (self.fade_spin, self.pd_spin, self.pd_delay_spin,
                    self.pause_spin, self.stop_count_spin):
            # A typed value counts once entered, not with every digit on the way.
            box.setKeyboardTracking(False)
            box.installEventFilter(self.mark_on_focus)
        self.fade_spin.valueChanged.connect(lambda _: self.settingsChanged.emit())
        self.fade_inside_check.toggled.connect(
            lambda _: self.settingsChanged.emit())
        self.xfade_check.toggled.connect(lambda _: self.settingsChanged.emit())
        self.xfade_spin.valueChanged.connect(lambda _: self.settingsChanged.emit())
        self.xfade_curves.curveChanged.connect(lambda _: self.settingsChanged.emit())
        self.pd_check.toggled.connect(self._on_pd_on)
        self.pd_check.toggled.connect(lambda _: self.settingsChanged.emit())
        self.pd_spin.valueChanged.connect(self._on_pd_spin)
        self.pd_delay_spin.valueChanged.connect(
            lambda _: self.settingsChanged.emit())
        self.advance_check.toggled.connect(lambda _: self._sync_pause_row())
        self.advance_check.toggled.connect(lambda _: self._sync_celebrate_enabled())
        self.advance_check.toggled.connect(lambda _: self.settingsChanged.emit())
        # `clicked`, not `toggled`: only a person switching to Manual means
        # "stop everything automatic". A play set or a restored setting sets
        # this box too, and those carry their own announce value.
        self.advance_check.clicked.connect(self._follow_advance_with_announce)
        self.repeat_check.toggled.connect(lambda _: self.settingsChanged.emit())
        # Not settingsChanged: the stop rule is never saved.
        self.stop_combo.currentIndexChanged.connect(lambda _: self._on_stop_mode())
        self.stop_count_spin.valueChanged.connect(lambda _: self._on_stop_rule())
        self.stop_time_combo.activated.connect(lambda _: self._on_stop_rule())
        self.stop_time_combo.opening.connect(self._fill_stop_times)
        self.stop_time_combo.typed.connect(self._on_stop_time_typed)
        self.stop_at_mode_combo.currentIndexChanged.connect(
            lambda _: self.settingsChanged.emit())
        self.pause_spin.valueChanged.connect(lambda _: self.settingsChanged.emit())
        self.announce_check.toggled.connect(self.announce_sub_box.setVisible)
        self.announce_check.clicked.connect(self.warn_heat_only)
        self.announce_check.toggled.connect(lambda _: self.settingsChanged.emit())
        self.loudness_check.toggled.connect(lambda _: self.settingsChanged.emit())
        self.awake_check.toggled.connect(lambda _: self.settingsChanged.emit())
        self.dblclick_check.toggled.connect(lambda _: self.settingsChanged.emit())
        self.remember_check.toggled.connect(self.rememberToggled.emit)
        self.remember_check.toggled.connect(lambda _: self.settingsChanged.emit())
        self._refresh_len_lbl()
        self._sync_pause_row()
        self._sync_pause_tip()
        self._show_stop_rule()
        self.pd_sub_box.setVisible(self.pd_check.isChecked())
        self.announce_sub_box.setVisible(self.announce_check.isChecked())
