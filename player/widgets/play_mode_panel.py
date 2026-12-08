"""The Playing-mode panel shown in place of the ConfigPanel during a tournament.

Extracted from dancesport_gui.py (view split). Its control groups are built in
player/widgets/play_mode_setup.py, its small widgets (the switch, the rows,
the flow layout) are in player/widgets/panel_parts.py.
"""
import logging
from datetime import datetime
from pathlib import Path

import shiboken6
from PySide6.QtCore import (
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
)
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QMessageBox,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from planner.playing.announce_style import AnnounceStyle
from planner.playing.party_stop import parse_stop_time, stop_time_choices
from planner.playing.play_sets import PlaySet
from player.presenter.presenter import (  # auto-resolved
    screen_choices,
)
from player.widgets.panel_parts import FlowLayout, Rows, Toggle, move_to_layout
from player.widgets.play_mode_length import LengthRowMixin
from player.widgets.play_mode_pd import PdRowsMixin
from player.widgets.play_mode_setup import PlayModeSetupMixin
from shared import ask
from shared.plain_text import plain_tip
from shared.widgets import (
    hsep,
)

log = logging.getLogger("dancesport.gui.play_mode")

# The wide strip's skin — the BigPlayerWidget's own dark chrome, so the panel
# riding in it reads as part of the same machine instead of a light board
# screwed to its side. Kept here rather than imported: the player card sets it
# on itself with an #BigPlayer id rule, and a panel is not that widget.
STRIP_QSS = (
    # The panel itself must not paint: a widget with a style sheet fills its
    # background from the palette, and the palette here is the window's light
    # grey — which is exactly the pale board this skin exists to get rid of.
    "#PlayModePanel { background:transparent; }"
    "QLabel { color:#dfe8f6; background:transparent; }"
    "QSpinBox, QDoubleSpinBox, QComboBox, QLineEdit {"
    " background:#2a3346; color:#e6edf8; border:1px solid #3a4a68;"
    " border-radius:4px; padding:1px 3px; }"
    # Off is grey, not a dimmer navy: next to the live boxes a #232a39
    # did not read as switched off at all.
    "QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled {"
    " color:#8d9097; background:#4b4e55; border-color:#5a5d64; }"
    "QComboBox QAbstractItemView { background:#232a39; color:#e6edf8;"
    " selection-background-color:#1565c0; }"
    "QPushButton { background:#2a3346; color:#cfe0f5; border:1px solid #3a4a68;"
    " border-radius:5px; padding:2px 8px; }"
    "QPushButton:hover { background:#3a4a68; }"
    "QPushButton:pressed { background:#1565c0; }"
    # Grey off, without which a disabled 🎯 looked just as live — and darker
    # than the live navy, so the tools that do nothing sink back instead of
    # standing out, the way a switched-off switch dims.
    "QPushButton:disabled { color:#6e737b; background:#25272b;"
    " border-color:#34373d; }"
    "QToolButton { color:#cfe0f5; background:#2a3346; border:none;"
    " border-radius:4px; padding:2px 5px; }"
    "QToolButton:hover { background:#3a4a68; }")

# Down the side the system's disabled grey is barely off its live white, so
class PlayModePanel(PlayModeSetupMixin, PdRowsMixin, LengthRowMixin, QWidget):
    """Tournament-floor controls: timed play length with auto fade-out.

    Shown instead of the ConfigPanel when the user flips the left-side mode
    switch to ▶ Playing. Everything is built for quick on-the-fly adjustment:
    a big readable length display, a coarse slider plus −5/+5 s nudge buttons,
    and a live countdown of the song currently playing."""

    settingsChanged = Signal()           # any control changed → MainWindow persists
    danceLenChanged = Signal(str, int)   # −/+ on a dance's own 🏆 length: dance, secs
    pdLearnRequested = Signal()          # 🎯 button → mark current playhead as a highlight
    pdClearRequested = Signal()          # ✖ button → forget current track's highlights
    pdEditToggled = Signal(bool)         # ✏️ Edit highlights on/off (suspends the stop)
    roundPdPicked = Signal(int)          # the spin turned over a round's PD pick
    pdMarkDeleteRequested = Signal(float)   # ✕ on a mark chip → drop that mark
    pdMarkNudgeRequested = Signal(float, float)   # −/+ beside a chip: mark, ±0.1 s
    presenterToggled = Signal(bool)      # 🖥 Presenter screen on/off
    presenterScreenChanged = Signal(int)   # another monitor picked for it
    timetableRequested = Signal()          # 🕒 edit the evening's running order
    partySetToggled = Signal(bool)       # 🎉 party play set on/off
    tournamentSetRequested = Signal()    # 🏆 back to the competition values
    celebrateToggled = Signal(bool)       # 🥇 the playing title's switch
    trainingSetToggled = Signal(bool)    # 🏃 training play set on/off
    rememberToggled = Signal(bool)       # ↩ remembering where a title stopped on/off
    settingsRequested = Signal()         # ⚙ — only shown in a player-only install
    stopRuleChanged = Signal()           # ⏹ the stop rule was set, counted down or spent
    announceDanceWanted = Signal(bool)   # 🔈 the call should name the dance (True: with its heat)

    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(250)
        self.setMaximumWidth(640)
        self.setObjectName("PlayModePanel")   # see STRIP_QSS
        # What the panel stood on before 🎉/🏆 was pressed, on a desk with no
        # lists — the way back when the lit set is clicked off (`_leave_set`).
        self.before_set: dict | None = None
        lyt = self.lyt = QVBoxLayout(self)
        lyt.setContentsMargins(8, 8, 8, 8)
        lyt.setSpacing(6)

        self.title_row = QLabel("▶  Playing mode")
        self.title_row.setStyleSheet("font-weight:bold; font-size:14px;")
        lyt.addWidget(self.title_row)
        lyt.addWidget(hsep())
        self._setup_length_row(lyt, settings)
        self._setup_paso_doble(lyt, settings)
        self._setup_auto_advance(lyt, settings)
        self._setup_announce(lyt, settings)
        self._setup_play_options(lyt, settings)
        self._setup_play_set_buttons(lyt, settings)
        self._setup_presenter(lyt, settings)
        self._setup_awake_and_countdown(lyt, settings)
        self._setup_gear(lyt)
        self._connect_signals(settings)
        self._setup_sections()

    def _setup_sections(self):
        """Cut the panel into sections the wide strip can lay out."""
        # Everything above went straight into the panel's own layout, one
        # group under the next, because down a side panel that is the only
        # shape there is. Cut at the rules, those groups become blocks that
        # can just as well be dealt out side by side — which is what the wide
        # player strip does with them: it has width to spare and no height.
        self.sections = self._harvest_sections()
        self.wide = False
        self.parked = set()    # rows this shape has no place for
        self.body = QWidget()
        self.lyt.addWidget(self.body)
        self._relayout()

    def _harvest_sections(self):
        """Take the panel apart at its ─── rules.

        Each run of controls between two of them is one group the eye already
        reads as a unit; kept whole, a group can be stacked or laid on its
        side without anything drifting away from its own label. What comes
        back is the rows themselves, not a box around them — the box belongs
        to a shape, and the panel has two: (rule above it, its rows, does it
        soak up spare height)."""
        lyt = self.lyt
        sections = []
        sep = None
        rows = []
        grow = False

        def _close():
            if rows:
                sections.append((sep, list(rows), grow))

        while lyt.count():
            item = lyt.takeAt(0)
            if item is None:
                break
            w = item.widget()
            is_stretch = item.spacerItem() is not None
            # takeAt hands the item over and PySide never deletes it: alive,
            # it stays the widget's registered one, and the body's new item
            # then keeps its height for a width for good (Marcel 2026-12-07,
            # the orange note under the digits after another list's dance line).
            shiboken6.delete(item)
            if isinstance(w, QFrame) and w.frameShape() == QFrame.Shape.HLine:
                _close()
                sep = w
                rows, grow = [], False
            elif w is not None:
                # Parked on the panel while it has no body: a widget with no
                # parent at all is a window of its own on the desktop.
                w.setParent(self)
                rows.append(w)
            elif is_stretch:   # the stretch pinning ⚙ down
                grow = True
        _close()
        return sections

    def set_wide(self, on: bool):
        """Lay the panel out in columns instead of down one — how it stands
        when it rides in the wide player strip above the decks."""
        on = bool(on)
        if on != self.wide:
            self.wide = on
            self._relayout()

    def is_wide(self) -> bool:
        return self.wide

    def sizeHint(self) -> QSize:
        """Across the strip, how deep the panel is IS a question about width.

        The rows wrap, so every width has its own depth. Qt's hint is a single
        number — the depth at the panel's own preferred width — and the strip
        is hardly ever exactly that wide: short of it the bottom line of
        switches is cut off, past it the panel steals a row of playlists. A
        Mac gets the short end at every width, its fallback for a missing
        Consolas being wider than the font the number was measured with.

        Down the side nothing wraps, so there the plain hint is the answer.
        """
        hint = super().sizeHint()
        if not self.wide:
            return hint
        return QSize(hint.width(), self.heightForWidth(self.width()
                                                       or hint.width()))

    def _relayout(self):
        """Re-deal the rows into a fresh body. They are re-parented by being
        added, so nothing is rebuilt — only the shape they stand in."""
        # The sub-groups lie down with the panel: a Paso Doble block four rows
        # deep would set the height of the whole strip on its own.
        for group in self.findChildren(Rows):
            group.set_wide(self.wide)
        # Built with its parent from the start: a parentless widget shown is a
        # window of its own on the desktop.
        body = QWidget(self)
        dealt = set()
        if self.wide:
            lyt = FlowLayout(body)
            lyt.setContentsMargins(0, 0, 0, 0)
            # Row by row, not group by group. Kept whole, a group is one word
            # in the paragraph — but the widest of them is half the strip on
            # its own, so every line broke early and the panel came out a rung
            # deeper than the width called for. Loose rows pack tight; they
            # keep their reading order, so a group still reads as a group
            # wherever the line doesn't break through it.
            for sep, rows, _grow in self.sections:
                for w in rows:
                    if w in self._strip_drops():
                        continue
                    move_to_layout(w, lyt)
                    dealt.add(w)
                if sep is not None:
                    sep.setParent(self)     # rules divide columns, not lines
                    sep.hide()
        else:
            lyt = QVBoxLayout(body)
            lyt.setContentsMargins(0, 0, 0, 0)
            lyt.setSpacing(6)
            for sep, rows, grow in self.sections:
                if sep is not None:
                    # Into the layout first, shown second: a widget shown
                    # while it still hangs off the panel flashes where it used
                    # to be before the body takes it.
                    move_to_layout(sep, lyt)
                    sep.setVisible(True)
                for w in rows:
                    move_to_layout(w, lyt)
                    dealt.add(w)
                if grow:
                    lyt.addStretch(1)
        # Whatever this shape has no place for keeps the panel as its parent:
        # left in the old body it would be destroyed with it, and there would
        # be nothing to deal back on the way over.
        for w in self._all_rows():
            if w not in dealt:
                w.setParent(self)
                w.hide()
                self.parked.add(w)
            elif w in self.parked:
                w.show()
                self.parked.discard(w)
        # Down the side it is one column and wants its 250; across the strip
        # it takes the width it is given and answers with a height.
        self.setMinimumWidth(0 if self.wide else 250)
        self.setMaximumWidth(16777215 if self.wide else 640)
        pol = QSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Preferred if self.wide
            else QSizePolicy.Policy.Expanding)
        # A layout reads the wrapping off the panel's own layout, but whoever
        # sizes it by the POLICY — a splitter, a scroll area — has to be told,
        # or it takes the hint's one number for the depth at every width.
        pol.setHeightForWidth(self.wide)
        self.setSizePolicy(pol)
        self.lyt.setContentsMargins(*((10, 6, 10, 6) if self.wide
                                       else (8, 8, 8, 8)))
        old, self.body = self.body, body
        self.lyt.replaceWidget(old, body)
        # A widget built parentless starts out hidden, and a panel that is
        # already on screen has no show() left to come and reveal it.
        body.show()
        old.setParent(None)
        old.deleteLater()
        self._apply_skin()

    def _apply_skin(self):
        """Down the side the panel is a panel — the window's own light grey.
        In the strip it is part of the player: a pale board bolted to the side
        of a black deck reads as two devices, and the operator's eye has to
        cross the seam every time. Dark, the strip is one machine.

        Only what a stylesheet cannot reach is set by hand: the readouts and
        the labels carry their own colours from the build."""
        self.setStyleSheet(STRIP_QSS if self.wide else "")
        ink = "#7fb2f0" if self.wide else "#1565c0"
        self.len_lbl.setStyleSheet(
            "QLabel#playLen{font-size:34px; font-weight:bold;"
            f"font-family:Consolas,monospace; color:{ink};}}")
        for lbl in (self.pause_hint_lbl, self.closing_lbl):
            lbl.setStyleSheet(
                f"color:{'#9fb0c8' if self.wide else '#555'}; font-style:italic;")
        for pill in self.findChildren(Toggle):
            pill.set_ink(QColor("#dfe8f6") if self.wide else None)

    def _all_rows(self):
        return [w for _sep, rows, _grow in self.sections for w in rows]

    def _strip_drops(self) -> set:
        """What the strip does not repeat.

        The heading names a mode the strip itself is announcing, and the
        countdown is the player's own clock a hand's width to the left —
        twice the same second, in two different fonts."""
        return {self.title_row, self.countdown_lbl}


    def set_announce_style(self, style: AnnounceStyle):
        """🎙 How the calls are made, as ⚙ Settings saved it."""
        self.announce_style = style
        self._refresh_announce_style()

    def warn_heat_only(self, on: bool):
        """🔢 The 🔈 switch was clicked on while the call says only the heat.

        A practice-evening setting that is easy to forget at a party: the call
        is made, and no dance is ever named. Asks once: only the dance (the
        default), the dance with its heat, or leave it at only the heat. The
        first two are handed to the window, which owns the settings."""
        if not on or not self.announce_style.heat_only:
            return
        choice = self._ask_heat_choice()
        if choice != "heat":
            self.announceDanceWanted.emit(choice == "dance_heat")

    def _heat_choice_box(self):
        """The question as a box, with its buttons by choice: only the dance
        first and the default, Escape leaves the setting as it is."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(i18n.t("Only the heat is announced"))
        box.setText(i18n.t("The announcement is set to say only the heat (“Heat 1”),\n"
                           "not the dance.\n\n"
                           "What should it say?"))
        role = QMessageBox.ButtonRole.AcceptRole
        buttons = {
            "dance": box.addButton(i18n.t("Only the dance"), role),
            "dance_heat": box.addButton(i18n.t("Dance with heat"), role),
            "heat": box.addButton(i18n.t("Only the heat"), role),
        }
        box.setDefaultButton(buttons["dance"])
        box.setEscapeButton(buttons["heat"])
        return box, buttons

    def _ask_heat_choice(self) -> str:
        """Which button was pressed: dance, dance_heat or heat."""
        box, buttons = self._heat_choice_box()
        box.exec()
        clicked = box.clickedButton()
        box.deleteLater()
        return next((k for k, b in buttons.items() if b is clicked), "heat")

    def _refresh_announce_style(self):
        """The line under 🔈 that names the voice: 'Mixed voices · with heat
        · over the music'. The lead is left out while titles cross over —
        the crossfade names the dance after the crossover, whatever it says."""
        text = {"female": i18n.t("Female voice"),
                "male": i18n.t("Male voice")}.get(self.announce_style.voice,
                                                  i18n.t("Mixed voices"))
        if self.announce_style.heat_only:
            text += " · " + i18n.t("heat only")
        else:
            if self.announce_style.lead:
                text += " · " + i18n.t("Next dance")
            if self.announce_style.heat:
                text += " · " + i18n.t("with heat")
        if not self._crossfade_runs():
            text += " · " + i18n.t("before the music" if self.announce_style.wait
                                   else "over the music")
        self.announce_style_lbl.setText(text)

    def set_button_scale(self, pct: int):
        """🔘 The on/off switches at the button size from ⚙ Settings → Look."""
        for pill in self.findChildren(Toggle):
            pill.set_scale(pct)

    def set_settings_visible(self, on: bool):
        """Show the ⚙ gear — only a player-only install needs its own."""
        self.gear_box.setVisible(on)

    def set_player_widget(self, w: QWidget):
        """Dock the big master player on top of the panel (UltraMixer-style)."""
        self.lyt.insertWidget(0, w)

    def _pick_closing_song(self):
        start = str(Path(self._closing_song).parent) if self._closing_song else ""
        path = ask.open_file(
            self, "Choose the closing song", start,
            "Audio (*.mp3 *.wav *.flac *.m4a *.ogg);;All files (*)")
        if path:
            self._set_closing_song(path)

    def _set_closing_song(self, path: str):
        self._closing_song = path
        self._refresh_closing_lbl()
        self.settingsChanged.emit()

    def _refresh_closing_lbl(self):
        if self._closing_song:
            fm = self.closing_lbl.fontMetrics()
            self.closing_lbl.setText(fm.elidedText(
                Path(self._closing_song).stem, Qt.TextElideMode.ElideRight, 160))
            self.closing_lbl.setToolTip(plain_tip(self._closing_song))
        else:
            self.closing_lbl.setText("none")
            self.closing_lbl.setToolTip("")

    def closing_song(self) -> str:
        """🌙 The closing song's stored path, "" = none."""
        return self._closing_song

    def _sync_closing_row(self):
        """🌙 Only with a stop to follow: ⏭ on and a rule armed."""
        self.closing_box.setVisible(
            self.advance_check.isChecked() and self.party_stop.kind is not None)

    def fill_screens(self, select: int | None = None):
        """(Re)list the connected monitors. The wanted one is found by name
        wherever the list now has it; while it is unplugged the index stands
        in, clamped to what is there. `select` is that index from a setting
        written before names were kept."""
        combo = self.presenter_screen_combo
        want = combo.currentIndex() if select is None else select
        combo.blockSignals(True)
        combo.clear()
        for label, name in screen_choices():
            combo.addItem(label, name)
        n = combo.count()
        if n:
            found = combo.findData(self.screen_name) if self.screen_name else -1
            combo.setCurrentIndex(found if found >= 0 else max(0, min(n - 1, want)))
            if not self.screen_name:
                self.screen_name = str(combo.currentData() or "")
        combo.blockSignals(False)

    def _on_screen_picked(self, _index: int):
        self.screen_name = str(self.presenter_screen_combo.currentData() or "")

    def presenter_screen(self) -> int:
        return max(0, self.presenter_screen_combo.currentIndex())

    def presenter_screen_name(self) -> str:
        """The monitor picked for the presenter — also while it is unplugged."""
        return self.screen_name

    def keep_awake(self) -> bool:
        """Whether the screensaver and the display timeout are held off while
        something is playing or the presenter screen is open."""
        return self.awake_check.isChecked()

    def set_presenter_on(self, on: bool):
        """Reflect the presenter window's real state (it can be closed with Esc
        or its window button, not only via the toggle)."""
        self.presenter_btn.setChecked(bool(on))

    # ── 🎉 Party play set ─────────────────────────────────────────────────────

    def play_set(self) -> dict:
        """The controls a play set overrides, as they stand now."""
        return {"secs": self._secs,
                "fade": self.fade_secs(),
                "fade_inside": self.fade_inside(),
                "advance": self.advance_check.isChecked(),
                "pause_off": not self.pause_check.isChecked(),
                "loudness": self.loudness_check.isChecked(),
                "announce": self.announce_check.isChecked(),
                "dblclick": self.dblclick_check.isChecked(),
                "xfade": self.xfade_setting_secs(),
                "xfade_on": self.xfade_on(),
                "xfade_curve": self.xfade_curve()}

    def apply_play_set(self, play_set: PlaySet) -> list[str]:
        """Put them onto the given values and report what really changed,
        phrased for a toast ("play length → full"). `loudness`, `announce`,
        `fade`, `dblclick` and the crossfade's are optional: a list stored
        before they joined the set doesn't carry them, and must then leave
        those controls alone."""
        ps = play_set
        changed = [
            *self._apply_length(ps.secs),
            *self._apply_fade(ps),
            *self._switch(self.advance_check, ps.advance,
                          i18n.t("auto-advance → on"), i18n.t("auto-advance → off")),
            *self._apply_pause(ps),
            *self._switch(self.loudness_check, ps.loudness,
                          i18n.t("equalize volume → on"), i18n.t("equalize volume → off")),
            *self._switch(self.announce_check, ps.announce,
                          i18n.t("announce next dance → on"),
                          i18n.t("announce next dance → off")),
            *self._switch(self.dblclick_check, ps.dblclick,
                          i18n.t("double-click → starts the title"),
                          i18n.t("double-click → cues it")),
            *self._apply_xfade(ps),
        ]
        if changed:
            self.settingsChanged.emit()
        return changed

    @staticmethod
    def _switch(check, value, said_on: str, said_off: str) -> list[str]:
        """Tick `check` as `value` says; what changed, or nothing when the set
        does not carry it (None) or the box already shows it."""
        if value is None or bool(value) == check.isChecked():
            return []
        check.setChecked(bool(value))
        return [said_on if value else said_off]

    def _apply_length(self, secs: int) -> list[str]:
        if secs == self._secs:
            return []
        self._secs = secs
        self._refresh_len_lbl()
        return [i18n.t("play length → %s")
                % (i18n.t("full") if secs == 0 else "%d:%02d" % (secs // 60, secs % 60))]

    def _apply_fade(self, ps: PlaySet) -> list[str]:
        changed = []
        if ps.fade is not None and float(ps.fade) != self.fade_spin.value():
            self.fade_spin.setValue(float(ps.fade))
            # :g so a whole second reads "3 s" and not "3.0 s".
            changed.append(i18n.t("fade-out → %s s") % ("%g" % float(ps.fade)))
        return changed + self._switch(self.fade_inside_check, ps.fade_inside,
                                      i18n.t("fade-out → within the length"),
                                      i18n.t("fade-out → after the length"))

    def _apply_pause(self, ps: PlaySet) -> list[str]:
        changed = self._switch(self.pause_check, not ps.pause_off,
                               i18n.t("pause between songs → on"),
                               i18n.t("pause between songs → off (no break music)"))
        if ps.pause_secs is not None and int(ps.pause_secs) != self.pause_spin.value():
            self.pause_spin.setValue(int(ps.pause_secs))   # kept even while it is off
            if not ps.pause_off:
                changed.append(i18n.t("pause → %s s") % int(ps.pause_secs))
        return changed

    def _apply_xfade(self, ps: PlaySet) -> list[str]:
        """🔀 Said as it is heard: the seconds of a crossfade that stays off
        change nothing on the floor, so they are not reported."""
        was, was_curve = self.xfade_secs(), self.xfade_curve()
        if ps.xfade is not None:
            self.xfade_spin.setValue(float(ps.xfade))
        if ps.xfade_on is not None:
            self.xfade_check.setChecked(bool(ps.xfade_on))
        if ps.xfade_curve is not None:
            self.xfade_curves.set_curve(ps.xfade_curve)
        now = self.xfade_secs()
        changed = []
        if now != was:
            changed.append(i18n.t("crossfade → %s s") % ("%g" % now)
                           if now > 0 else i18n.t("crossfade → off"))
        if now > 0 and self.xfade_curve() != was_curve:
            changed.append(i18n.t("crossfade curve → %s") % self.xfade_curves.curve_name())
        return changed

    def set_party_on(self, on: bool):
        """Reflect the party set's real state without re-firing the toggle."""
        self.party_btn.blockSignals(True)
        self.party_btn.setChecked(bool(on))
        self.party_btn.blockSignals(False)
        self._sync_set_toggle()
        if on:
            self.set_tournament_on(False)   # the sets are never two at once
            self.set_training_on(False)

    def set_training_on(self, on: bool):
        """Light the 🏃 button while the panel stands on the training values."""
        self.training_btn.blockSignals(True)
        self.training_btn.setChecked(bool(on))
        self.training_btn.blockSignals(False)
        if on:
            self.set_party_on(False)
            self.set_tournament_on(False)
        self._sync_set_toggle()

    def set_tournament_on(self, on: bool):
        """Light the 🏆 button while the panel stands on the tournament values.

        A click already toggles the button by itself, so this is also what puts
        it back on after someone presses it while it is lit.
        """
        self.tournament_btn.blockSignals(True)
        self.tournament_btn.setChecked(bool(on))
        self.tournament_btn.blockSignals(False)
        self._sync_set_toggle()

    def _on_pause_on(self, on: bool):
        """The pause was switched on or off: follow it in the row, and let the
        engine see a pause of 0 while it is off (the seconds stay stored)."""
        self._sync_pause_row()
        self._sync_pause_tip()
        self.settingsChanged.emit()

    def _sync_pause_tip(self):
        """What the pause switch does when it is off. The call is made in the
        pause, so it never switches the pause off or blames it."""
        self.pause_check.setToolTip(i18n.t(
            "Off: the next song starts the moment the current one ends, with\n"
            "no pause music. The configured time is kept\n"
            "for switching back.\n\n"
            "Needs ⏭ auto-advance — without it the next song waits for the\n"
            "operator anyway, so there is no gap to fill."))

    def _sync_pause_row(self):
        """Take off what cannot happen, grey out what merely has no effect.

        Without ⏭ auto-advance the operator starts every song by hand: there is
        no gap between two songs and no end to run past, so the pause row and
        the 🔁 tick are not dead options — they are no options at all, and they
        leave the panel entirely. With the pause itself switched off, its
        seconds only grey out, because that switch is
        right there to click again. Nothing is forgotten either way — the
        values stay where they are and come back with the checkbox."""
        advancing = self.advance_check.isChecked()
        pausing = advancing and self.pause_check.isChecked()
        self.pause_row_box.setVisible(advancing)
        # 🔀 A crossfade is the opposite of a pause: it needs the titles to
        # follow with no gap at all. Under a pause it is no option, so it
        # leaves the panel, and what the pause shows sits under its switch.
        self.xfade_row_box.setVisible(advancing and not pausing)
        # Same reason, one line up: nothing runs on by itself without ⏭, so
        # neither can the list start over.
        self.repeat_check.setVisible(advancing)
        self.stop_row_box.setVisible(advancing)
        self._sync_closing_row()
        self.pause_spin.setEnabled(pausing)
        # No pause means no gap to fill — take the pause music's hint off
        # the panel rather than leave a dead row in the way.
        self.pause_sub_box.setVisible(pausing)
        self._sync_announce_when()

    # ── Values read by MainWindow's playback engine ──

    def fade_secs(self) -> float:
        return self.fade_spin.value()

    def fade_inside(self) -> bool:
        """Whether the fade-out ends at the play length (else after it)."""
        return self.fade_inside_check.isChecked()

    def xfade_secs(self) -> float:
        """🔀 Crossfade length as playback runs it, 0 = switched off."""
        return self.xfade_spin.value() if self.xfade_check.isChecked() else 0.0

    def xfade_setting_secs(self) -> float:
        """The crossfade seconds as shown, kept across an off/on switch."""
        return self.xfade_spin.value()

    def xfade_on(self) -> bool:
        return self.xfade_check.isChecked()

    def xfade_curve(self) -> str:
        """🔀 The crossfade's shape, by the name the sets store."""
        return self.xfade_curves.curve()

    def _sync_xfade_row(self, *_):
        """The seconds and the curve count only while the switch is on; the
        picture shows what is heard — the fade, or the hard cut."""
        on = self.xfade_check.isChecked()
        self.xfade_spin.setEnabled(on)
        self.xfade_curves.setEnabled(on)
        self.xfade_view.set_curve(self.xfade_curve())
        self.xfade_view.set_secs(self.xfade_secs())
        self._sync_announce_when()

    def _crossfade_runs(self) -> bool:
        """Whether titles cross over: the switch on, ⏭ auto-advance and no
        pause — under one the crossfade row is not even on the panel."""
        return (self.xfade_check.isChecked() and self.advance_check.isChecked()
                and not self.pause_check.isChecked())

    def _sync_announce_when(self):
        """🔀 A crossfade names the dance when the crossover is through,
        after the music started, so over/before has nothing to say and leaves
        the caption. Its choice stays and comes back with it."""
        if hasattr(self, "announce_style_lbl"):    # built after the crossfade row
            self._refresh_announce_style()

    def timed_enabled(self) -> bool:
        """'full' on the ladder is the off position — no cut, no fade-out."""
        return self._secs > 0

    def auto_advance(self) -> bool:
        return self.advance_check.isChecked()

    def _follow_advance_with_announce(self, advancing: bool):
        """✋ Manual means the operator starts every song themselves, so an
        announcement would call a dance nothing then plays. Off it goes, and
        ⏭ Auto puts back what was configured — not simply "on", so an evening
        run without announcements stays without them.

        A value switched on by hand in the meantime is left alone: what is
        remembered is what to restore, never what to enforce."""
        if advancing:
            if self.announce_before_manual:
                self.announce_check.setChecked(True)
            self.announce_before_manual = False
        else:
            self.announce_before_manual = self.announce_check.isChecked()
            self.announce_check.setChecked(False)

    def switch_manual_memory(self, old, new):
        """The panel goes from list `old` to list `new`. ✋ Manual's
        remembered 🔈 belongs to the list it was switched on: `old`'s is kept
        for it and `new`'s comes out, so ⏭ Auto on one list never brings back
        the announcement of another."""
        self.manual_memory_by_list[old] = self.announce_before_manual
        self.announce_before_manual = self.manual_memory_by_list.pop(new, False)

    def repeat_list(self) -> bool:
        """Whether the end of the list is followed by its own beginning.

        Its own tick is not enough — without ⏭ auto-advance nothing follows
        anything, and the tick then stays checked but off the panel (the rule
        `pause_available` follows for the same reason)."""
        return self.auto_advance() and self.repeat_check.isChecked()

    def _fill_stop_times(self):
        """⏹ The "At …" list as the clock stands. The time picked stays while it
        is still ahead; out of the box 23:00, past that the next one left."""
        combo = self.stop_time_combo
        kept = combo.currentText()
        times = [at.strftime("%H:%M") for at in stop_time_choices(datetime.now())]
        combo.clear()
        combo.addItems(times)
        armed = self.party_stop.at
        typed = armed is not None and armed.strftime("%H:%M") == kept
        combo.setCurrentText(
            kept if kept in times or typed
            else "23:00" if "23:00" in times else times[0])

    def _on_stop_time_typed(self, text: str):
        """⏹ A time typed in by double click: arm it, or - when it is no time -
        let the field go back to the one it showed."""
        parsed = parse_stop_time(text)
        if parsed is None:
            log.info("⏹ Stop time not understood\n"
                     "typed: %s", text)
            self._show_stop_time()
            return
        self.stop_time_combo.setCurrentText("%02d:%02d" % parsed)
        self._on_stop_rule()

    def _show_stop_time(self):
        """Put back the time the rule stands on, or the first one offered."""
        at = self.party_stop.at
        shown = at.strftime("%H:%M") if at is not None else ""
        self.stop_time_combo.setCurrentText(
            shown or self.stop_time_combo.itemText(0))

    def _on_stop_mode(self):
        """⏹ Another kind of stop picked; "At …" brings a fresh list of times."""
        if self.stop_combo.currentData() == "time":
            self._fill_stop_times()
        self._on_stop_rule()

    def _on_stop_rule(self):
        """⏹ A choice in the stop row: arm the rule it shows."""
        mode = self.stop_combo.currentData()
        stop = self.party_stop
        if mode == "this":
            stop.arm_count(1)
        elif mode == "count":
            stop.arm_count(self.stop_count_spin.value())
        elif mode == "time":
            hour, minute = self.stop_time_combo.currentText().split(":")
            stop.arm_time(int(hour), int(minute), datetime.now())
        else:
            stop.clear()
        self._show_stop_rule()
        self.stopRuleChanged.emit()

    def _show_stop_rule(self):
        """The stop row as the rule stands: a count running down beside its
        spinner, at 1 "after this title", a spent rule back on "never"."""
        stop = self.party_stop
        mode = {"count": "this" if stop.left <= 1 else "count",
                "time": "time"}.get(stop.kind or "", "never")
        for w in (self.stop_combo, self.stop_count_spin):
            w.blockSignals(True)
        self.stop_combo.setCurrentIndex(self.stop_combo.findData(mode))
        for w in (self.stop_combo, self.stop_count_spin):
            w.blockSignals(False)
        self.stop_count_spin.setVisible(mode == "count")
        self.stop_count_lbl.setText(i18n.t("%d left") % stop.left)
        self.stop_count_lbl.setVisible(mode == "count")
        self.stop_time_combo.setVisible(mode == "time")
        self.stop_at_mode_combo.setVisible(mode == "time")
        self._sync_closing_row()

    def stop_due(self, end: datetime) -> bool:
        """Whether the title ending at `end` is the last one. Needs ⏭
        auto-advance, like the row it is set in."""
        return self.auto_advance() and self.party_stop.due(end)

    def stop_at_mode(self) -> str:
        """How an "At …" time ends the title on air: "end", "fade", "hybrid"."""
        return self.stop_at_mode_combo.currentData()

    def stop_fade_due(self, now: datetime, played_secs: float) -> bool:
        """Whether the title on air fades out now because the "At …" time
        has come (see PartyStop.fade_due)."""
        return self.auto_advance() and self.party_stop.fade_due(
            now, played_secs, self.stop_at_mode())

    def stop_title_ended(self, now: datetime, can_stop: bool = True) -> bool:
        """A title has ended: True when the music stops here."""
        if not self.auto_advance() or self.party_stop.kind is None:
            return False
        stopped = self.party_stop.title_ended(now, can_stop)
        self._show_stop_rule()
        self.stopRuleChanged.emit()
        return stopped

    def stop_text(self) -> str:
        """The armed rule for the player card, "" when there is none."""
        return self.party_stop.text() if self.auto_advance() else ""

    def repeat_setting_on(self) -> bool:
        """The tick as shown, kept across an auto-advance off/on toggle."""
        return self.repeat_check.isChecked()

    def pause_secs(self) -> int:
        """Pause between songs, 0 while the ⏭ off switch is engaged — the next
        song then starts as soon as the current one ends."""
        return self.pause_spin.value() if self.pause_check.isChecked() else 0

    def pause_enabled(self) -> bool:
        return self.pause_check.isChecked()

    def pause_available(self) -> bool:
        """Whether a between-songs pause can actually happen.

        Its own tick is not enough: without ⏭ auto-advance the operator starts
        every song by hand, so there is no gap for a pause to fill — and the
        tick box stays checked but off the panel in that state, which is why
        both halves have to be asked."""
        return self.auto_advance() and self.pause_check.isChecked()

    def pause_setting_secs(self) -> int:
        """The configured seconds as shown, kept across an off/on toggle."""
        return self.pause_spin.value()

    def announce_next(self) -> bool:
        return self.announce_check.isChecked()

    def announce_wait(self) -> bool:
        """Whether the music waits for the start call instead of coming in
        under it, as ⚙ Settings has it. Never while titles cross over: the
        crossfade names the title it mixes in over the bars of the one before.
        A title it does not reach (the first, the one after a 🐂 highlight)
        still waits: that call uses `announce_wait_setting_on`."""
        return self.announce_style.wait and not self._crossfade_runs()

    def announce_wait_setting_on(self) -> bool:
        """The lead as ⚙ Settings saved it, kept while a crossfade runs."""
        return self.announce_style.wait

    def announce_heat(self) -> bool:
        return self.announce_style.heat

    def announce_lead(self) -> bool:
        """📣 Whether the pause call opens with "Nächster Tanz"."""
        return self.announce_style.lead

    def announce_heat_only(self) -> bool:
        """🔢 Whether every call says just "Gruppe 1" (a practice evening)."""
        return self.announce_style.heat_only

    def announce_voice(self) -> str:
        """'female', 'male' or 'random' — which recorded voice to announce in."""
        return self.announce_style.voice

    def dblclick_plays(self) -> bool:
        """True where a double-click in a deck starts the title, False where it
        only cues it on the player."""
        return self.dblclick_check.isChecked()

    def remember_pos(self) -> bool:
        """True where the spot a title stopped at is kept and played from again.

        The marks themselves live only as long as the app does — this is the
        switch, not the marks."""
        return self.remember_check.isChecked()

    def loudness_eq(self) -> bool:
        """User's stored intent (persisted), independent of whether loudness
        data is available yet — so the preference survives a restart."""
        return self.loudness_check.isChecked()

    def set_loudness_available(self, available: bool, missing: int = 0):
        """Equalize-volume is only offerable when every playlist track has a
        measured loudness (`missing` = unanalyzed count, -1 = no data at all) —
        a partially equalized playlist would jump in level between songs."""
        # Per-track equalization: the box always works (measured tracks are pulled
        # to the target, unmeasured ones play untouched), so this only updates the
        # tooltip to flag how many open-playlist tracks aren't measured yet.
        self.loudness_available = available
        base = ("Compensate loudness differences between tracks on playback:\n"
                "each song's measured EBU R128 loudness is pulled towards a\n"
                "common target, so quiet old recordings and loud modern\n"
                "masters play at a similar level.")
        if available:
            self.loudness_check.setToolTip(base)
        elif missing < 0:
            self.loudness_check.setToolTip(
                i18n.t(base) + "\n\n" + i18n.t("ℹ No loudness measured yet — tracks play at their\n"
                                                 "original volume. Run 📊 Analyze loudness (⚙ Settings)\n"
                                                 "to equalize them."))
        else:
            self.loudness_check.setToolTip(
                i18n.t(base) + "\n\n"
                + (i18n.t("ℹ %d open-playlist track not measured yet — it plays at original volume.\nRun 📊 Analyze loudness (⚙ Settings) to equalize it too.") if missing == 1
                   else i18n.t("ℹ %d open-playlist tracks not measured yet — they play at original volume.\nRun 📊 Analyze loudness (⚙ Settings) to equalize them too.")) % missing)

    def set_countdown(self, text: str):
        # Fit-to-width: start at the full 22px clock font and only step down
        # as far as needed so longer statuses ("🐂 detecting highlights…",
        # "🏁 Hauptrunde finished") stay fully visible at maximum size.
        if text == self.countdown_text:
            return
        self.countdown_text = text
        if text:
            avail = max(self.countdown_lbl.width() - 8, 160)
            font = QFont("Consolas")
            size = 22
            while size > 11:
                font.setPixelSize(size)
                if QFontMetrics(font).horizontalAdvance(text) <= avail:
                    break
                size -= 1
            self.countdown_lbl.setStyleSheet(
                f"font-size:{size}px; font-family:Consolas,monospace;"
                " color:#444;")
        self.countdown_lbl.setText(text)
