"""🐂 The Paso Doble rows of the Playing panel: the PD stop switch, which
highlight it stops at, the start delay, and the ✏️ edit mode with its mark chips.

Mixin of PlayModePanel, split off player/widgets/play_mode_panel.py, which
keeps the panel's layout, its state and the values the player reads.
"""
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QToolButton, QWidget

from planner import i18n
from player.widgets.panel_parts import ClickWheelDoubleSpinBox, ClickWheelSpinBox, Rows, Toggle
from shared.plain_text import plain_tip
from shared.widgets import name_by_tip

if TYPE_CHECKING:
    from gui.window.hosts import PlayModePanelHost
else:
    PlayModePanelHost = object


# Chips the edit row shows: the 3rd highlight is the title's own end, and a
# third chip crowded the row (Marcel, 2026-12-20).
SHOWN_MARKS = 2


class PdRowsMixin(PlayModePanelHost):
    """🐂 The Paso Doble stop and its highlights."""

    # built by PlayModeSetupMixin
    pd_check: Toggle
    pd_sub_box: Rows
    pd_spin: ClickWheelSpinBox
    pd_spin_tip: str
    pd_delay_spin: ClickWheelDoubleSpinBox
    pd_learn_box: QWidget
    pd_edit_btn: QPushButton
    pd_marks_box: QWidget
    pd_marks_lyt: QHBoxLayout

    def _on_pd_on(self, on: bool):
        """Fold the Paso Doble's fine print away with its switch.

        Edit mode goes with it: left running behind a hidden button it would
        keep the highlight stop suspended with nothing on screen saying so."""
        if not on and self.pd_edit_btn.isChecked():
            self.pd_edit_btn.setChecked(False)
        self.pd_sub_box.setVisible(on)

    def _on_pd_edit(self, on: bool):
        self.pd_edit_btn.setText("✔  Done editing" if on else "✏️  Edit highlights")
        self.pd_marks_box.setVisible(on)
        self.pdEditToggled.emit(on)

    def pd_editing(self) -> bool:
        return self.pd_edit_btn.isChecked()

    def set_pd_edit(self, on: bool):
        """Leave edit mode from the outside (a new title cancels it, so its
        highlight stop isn't left suspended)."""
        self.pd_edit_btn.setChecked(on)

    def set_pd_loaded(self, on: bool):
        """The marking tools work on the Paso Doble on the deck: with another
        title on it, or none, they are not on the panel, and edit mode ends
        with them (see _on_pd_on)."""
        if not on:
            self.set_pd_edit(False)
        self.pd_learn_box.setVisible(on)
        self.pd_edit_btn.setVisible(on)

    def set_pd_marks(self, marks: list[float]):
        """Rebuild the deletable mark chips, the first SHOWN_MARKS of them.
        Only visible while editing."""
        while self.pd_marks_lyt.count():
            item = self.pd_marks_lyt.takeAt(0)
            w = item.widget() if item is not None else None
            if w is not None:
                w.deleteLater()
        for t in marks[:SHOWN_MARKS]:
            # −/+ move the mark by a tenth: a 🎯 tap lands a little early or late.
            minus = self._pd_nudge_button("−", t, -0.1,
                                          i18n.t("Move this highlight 0.1 s earlier"))
            self.pd_marks_lyt.addWidget(minus)
            chip = QToolButton()
            # Rounded to the tenth first: 59.97 s is 1:00.0, never "0:60.0".
            tenths = round(t * 10)
            chip.setText(f"{tenths // 600}:{tenths % 600 / 10:04.1f}  ✕")
            chip.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            chip.setToolTip(i18n.t("Delete the highlight at %s s") % f"{t:.1f}")
            name_by_tip(chip)
            chip.setStyleSheet(
                "QToolButton { background:#ffe0b2; border:1px solid #ff9800;"
                " border-radius:9px; padding:1px 6px; }")
            chip.clicked.connect(lambda _=False, v=float(t):
                                 self.pdMarkDeleteRequested.emit(v))
            self.pd_marks_lyt.addWidget(chip)
            self.pd_marks_lyt.addWidget(self._pd_nudge_button(
                "+", t, 0.1, i18n.t("Move this highlight 0.1 s later")))
        if not marks:
            hint = QLabel("🎯  no marks — scrub to a crash and mark it")
            hint.setStyleSheet("color:#777; font-style:italic; font-size:11px;")
            self.pd_marks_lyt.addWidget(hint)
        self.pd_marks_lyt.addStretch(1)

    def _pd_nudge_button(self, text: str, secs: float, delta: float,
                         tip: str) -> QToolButton:
        btn = QToolButton()
        btn.setText(text)
        btn.setFixedWidth(18)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setToolTip(tip)
        name_by_tip(btn)
        btn.clicked.connect(lambda _=False, v=float(secs):
                            self.pdMarkNudgeRequested.emit(v, delta))
        return btn

    def pd_highlight_stop(self) -> bool:
        return self.pd_check.isChecked()

    def set_pd_highlight_stop(self, on: bool) -> list[str]:
        """Switch the 🐂 stop and report it the way `apply_play_set` does — the
        🏆 tournament set switches it off, its detection being too unreliable to
        cut a competition Paso Doble on."""
        if bool(on) == self.pd_check.isChecked():
            return []
        self.pd_check.setChecked(bool(on))   # …which reports the change itself
        return [i18n.t("🐂 Paso Doble highlight stop → on") if on
                else i18n.t("🐂 Paso Doble highlight stop → off")]

    def pd_highlight_n(self) -> int:
        if self.pd_own_n is not None:
            return self.pd_own_n   # the spin shows a round's pick meanwhile
        return self.pd_spin.value()

    def set_pd_highlight_n(self, n: int) -> list[str]:
        """Set which highlight stops the dance and report it the way
        `apply_play_set` does — the 🏆 set carries its own."""
        if int(n) == self.pd_highlight_n():
            return []
        if self.pd_own_n is not None:
            self.pd_own_n = int(n)   # shown once the round's pick lets go
            self.settingsChanged.emit()
        else:
            self.pd_spin.setValue(int(n))
        return [i18n.t("🐂 Paso Doble stop after highlight → %d") % int(n)]

    def _on_pd_spin(self, n: int):
        """The spin turned by hand: over a round's pick it is the list's own
        pick for that round, which MainWindow keeps — else the panel's own."""
        if self.pd_own_n is not None:
            self.roundPdPicked.emit(n)
        self.settingsChanged.emit()

    def set_round_pd_n(self, n: int | None, round_label: str = ""):
        """🏆 Show the round's own Paso Doble pick in the spin — the one that
        decides the stop — or, with None, the panel's own number again. A
        round played in full reads as the 3rd highlight, the music's own end.
        A turn of the spin meanwhile is the list's own pick (`roundPdPicked`)."""
        spin = self.pd_spin
        if n is None:
            if self.pd_own_n is not None:
                spin.blockSignals(True)
                spin.setValue(self.pd_own_n)
                spin.blockSignals(False)
                self.pd_own_n = None
            spin.setToolTip(self.pd_spin_tip)
            return
        if self.pd_own_n is None:
            self.pd_own_n = spin.value()
        spin.blockSignals(True)
        spin.setValue(int(n) or 3)
        spin.blockSignals(False)
        spin.setToolTip(plain_tip(
            i18n.t("The Paso Doble pick for %s in ⚙ Settings → 🎛 Playsets\n"
                   "(played in full reads as the 3rd highlight). A change here\n"
                   "holds for this list only.") % round_label))

    def pd_start_delay(self) -> float:
        """Seconds a Paso Doble waits after the call before the music starts
        (0 = start at once), in half seconds."""
        return self.pd_delay_spin.value()

    def set_pd_start_delay(self, secs: float) -> list[str]:
        """Set 'Start after' and report it the way `apply_play_set` does — the
        🏆 tournament set puts it at 0 s, the chairman's call being the wait."""
        if float(secs) == self.pd_delay_spin.value():
            return []
        self.pd_delay_spin.setValue(float(secs))
        return [i18n.t("🐂 Paso Doble start after → %s s") % f"{float(secs):g}"]
