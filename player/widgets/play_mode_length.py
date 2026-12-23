"""⏱ The play-length row of the Playing panel: the −/+ steps, the typed
length, and a dance's own 🏆 length beside the play set's.

Mixin of PlayModePanel, split off player/widgets/play_mode_panel.py, which
keeps the panel's layout, its state and the values the player reads.
"""
import logging
from typing import TYPE_CHECKING

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtWidgets import QLabel, QPushButton

from planner import i18n
from planner.playing.play_sets import LEN_MAX, LEN_STEP, LEN_TYPED_MAX, LEN_TYPED_MIN, parse_play_length
from planner.settings_defaults import setting
from player.widgets.panel_parts import InlineEdit

if TYPE_CHECKING:
    from gui.window.hosts import PlayModePanelHost
else:
    PlayModePanelHost = object

log = logging.getLogger("dancesport.gui.play_mode")


def two_lines(text: str) -> str:
    """`text` broken at the space nearest its middle, in any language."""
    spaces = [i for i, ch in enumerate(text) if ch == " "]
    if not spaces:
        return text
    cut = min(spaces, key=lambda i: abs(i - len(text) / 2))
    return text[:cut] + "\n" + text[cut + 1:]


class LengthRowMixin(PlayModePanelHost):
    """⏱ How long a title plays."""

    # built by PlayModeSetupMixin
    len_plus: QPushButton
    len_lbl: QLabel
    len_dance_lbl: QLabel

    @staticmethod
    def _load_secs(settings: dict) -> int:
        """The stored play length, kept exactly as it was left.

        It used to snap to the nearest ladder rung — a migration for the
        pre-ladder free slider. It cannot any more: a length typed into the
        readout is deliberately off the ladder, and snapping would quietly
        turn 1:37 back into 1:30 on the next start. An unticked pre-ladder
        on/off box is still the modern 'full'."""
        if not setting(settings, "timed_enabled"):
            return 0
        secs = int(setting(settings, "play_secs"))
        if secs <= 0:
            return 0
        return max(LEN_TYPED_MIN, min(LEN_TYPED_MAX, secs))

    def _step_len(self, direction: int):
        """One rung up or down. Up from 2:30 lands on 'full'; down from 'full'
        comes back to 2:30. Both ends stop there instead of wrapping around —
        a mis-tap must never jump from full length to 15 s."""
        secs = self._shown_secs()
        if direction > 0:
            secs = 0 if secs == 0 or secs + LEN_STEP > LEN_MAX else secs + LEN_STEP
        elif secs == 0:
            secs = LEN_MAX
        else:
            secs = max(LEN_TYPED_MIN, secs - LEN_STEP)
        self._set_len(secs)

    def _shown_secs(self) -> int:
        """The length the readout shows: a dance's own, or the list's."""
        return self.dance_len[2] if self.dance_len is not None else self._secs

    def _len_owner(self) -> str | None:
        """Whose length the readout shows: a dance's code, or None for the
        list's own."""
        return self.dance_len[0] if self.dance_len is not None else None

    def _set_len_of(self, owner: str | None, secs: int):
        """A typed length for a dance or list no longer on the readout: the
        title changed while the editor was open."""
        if owner is None:
            self._secs = secs
            self.settingsChanged.emit()
        else:
            self.danceLenChanged.emit(owner, secs)

    def _set_len(self, secs: int):
        """A new length from −/+ or typing. While a dance's own length is shown
        it is that one that moves — the 🏆 set's, kept in ⚙ Settings — and the
        list's own length stays where it was."""
        if self.dance_len is not None:
            code, name, _old = self.dance_len
            self.dance_len = (code, name, secs)
            self._refresh_len_lbl()
            self.danceLenChanged.emit(code, secs)
            return
        self._secs = secs
        self._refresh_len_lbl()
        self.settingsChanged.emit()

    def set_dance_len(self, code: str, name: str, secs: int | None,
                      plays_on: bool = False):
        """Show the 🏆 set's own length of dance `code` (named `name`), or —
        with no `secs` — the list's one length again. `plays_on`: the title
        is a final's that comes back up after its cut (🥇)."""
        self.dance_len = (code, name, int(secs)) if code and secs is not None else None
        self.plays_on = bool(plays_on)
        self._refresh_len_lbl()

    def set_not_playing_note(self, note: str):
        """Say in orange, above the length, why the values on the panel are
        not the ones playing now (another list, another title); "" hides it."""
        # Broken by hand, not word-wrapped: a wrapped label is laid out at one
        # line first and grows a layout pass later, the buttons below jumping
        # after it (Marcel 2026-12-06: "it should be instant").
        self.not_playing_lbl.setText(two_lines(note))
        shown = bool(note)
        if self.not_playing_lbl.isHidden() != shown:
            return
        self.not_playing_lbl.setVisible(shown)
        self._relayout_len_col()

    def _relayout_len_col(self):
        """Lay the note, the digits and the dance line out anew right now,
        after one of them came or went (Marcel 2026-12-07, a screenshot: the
        note's second line under the digits).

        The boxes from the length column up to the panel keep a height worked
        out before the change (the dance line wraps, so they cache one per
        width): each is told to forget it. And the panel grows only when its
        scroll area handles the layout request on the next event round; until
        then the column is squeezed."""
        box = self.not_playing_lbl.parentWidget()
        while box is not None and box is not self.parentWidget():
            box_lyt = box.layout()
            if box_lyt is not None:
                box_lyt.invalidate()
            box = box.parentWidget()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)

    def _on_len_typed(self, _event=None):
        """Double-click on the readout: type the length into the big blue
        digits themselves, rather than into a box on top of them.

        In place because the desk is already looking at that number, and a
        modal dialog over the panel mid-heat is one thing too many to dismiss.
        The editor is made once and then reused."""
        if self.len_edit is None:
            self.len_edit = InlineEdit(self.len_lbl)
            self.len_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
            # The label's own type, so the digits do not jump on the switch.
            # Transparent, so the panel background shows through whatever the
            # theme has made it; the border is what says "this is editable".
            # Styled by its name only, like the readout: the tooltip takes the
            # editor's style sheet too and would come up in 34 px bold.
            self.len_edit.setObjectName("playLenEdit")
            self.len_edit.setStyleSheet(
                "QLineEdit#playLenEdit{font-size:34px; font-weight:bold; color:#1565c0;"
                "font-family:Consolas,monospace; background:transparent;"
                "border:2px solid #1565c0; border-radius:6px;}")
            self.len_edit.setToolTip("m:ss, seconds, or 'full' — "
                                      "Enter to keep, Esc to abandon")
            self.len_edit.editingFinished.connect(self._commit_len_typed)
            self.len_edit.escaped.connect(self._close_len_edit)
        # What the typed length is for, should the title change meanwhile.
        self.len_edit_for = self._len_owner()
        self.len_edit.setGeometry(self.len_lbl.rect())
        self.len_edit.setText(self.len_lbl.text())
        # The editor is transparent so the panel's own background shows through
        # it — which means the label's digits would show through too, printed
        # underneath the ones being typed. Blank it for as long as it is open.
        self.len_lbl.setText("")
        self.len_edit.show()
        self.len_edit.selectAll()
        self.len_edit.setFocus()

    def _close_len_edit(self):
        """Put the editor away and the readout back. Also the Esc path."""
        if self.len_edit is not None:
            self.len_edit.hide()
        self._refresh_len_lbl()

    def _commit_len_typed(self):
        """Enter, or the focus moving on to something else.

        Unparseable input is refused rather than guessed at, so an abandoned
        half-typed '1:' leaves the length exactly as it was."""
        # isHidden, not isVisible: the question is whether the editor is open,
        # and isVisible would also answer "no" for a panel that is merely on a
        # tab nobody is looking at.
        edit = self.len_edit
        if edit is None or edit.isHidden():
            return          # editingFinished comes again on the focus-out
        text = edit.text()
        self._close_len_edit()
        secs = parse_play_length(text)
        if secs is None:
            log.info("⏱️ Play length not understood\n"
                     "typed: %s\n"
                     "keeping: %s s", text, self._secs)
            return
        if self.len_edit_for != self._len_owner():
            self._set_len_of(self.len_edit_for, secs)
            return
        if secs == self._shown_secs():
            return
        self._set_len(secs)

    def _refresh_len_lbl(self):
        secs = self._shown_secs()
        # Under the open editor it stays empty: two lengths would overlap.
        if self.len_edit is None or self.len_edit.isHidden():
            self.len_lbl.setText("full" if secs == 0
                                 else f"{secs // 60}:{secs % 60:02d}")
        self.len_plus.setEnabled(secs != 0)
        self._sync_celebrate_enabled()
        dance = self.dance_len
        # 🥇 With "full" nothing is cut, so there is nothing to play on after.
        plays_on = self.plays_on and secs != 0
        shown = dance is not None or plays_on
        if self.len_dance_lbl.isHidden() == shown:
            self.len_dance_lbl.setVisible(shown)
            self._relayout_len_col()
        if dance is not None:
            self.len_dance_lbl.setText(
                i18n.t("%s — its own length, then plays on" if plays_on
                       else "%s — its own length") % dance[1])
        elif plays_on:
            self.len_dance_lbl.setText(i18n.t("Plays on after its length"))

    def play_secs(self) -> int:
        """Seconds per song, 0 = play to the track's own end (see
        `timed_enabled`, which every caller checks first)."""
        return self._secs
