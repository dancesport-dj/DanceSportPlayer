"""↔ How the big player lays itself out: stacked in the narrow column, or one
wide row with the lead and extra widgets beside it.

Mixin of BigPlayerWidget, split off player/widgets/player.py, which keeps the
card's state, its labels, the time line and the transport.
"""
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from player.widgets.panel_parts import drop_body
from player.widgets.player_parts import ClickSlider
from player.widgets.waveform import WaveformStrip

if TYPE_CHECKING:
    from gui.window.hosts import BigPlayerHost
else:
    BigPlayerHost = object


class PlayerLayoutMixin(BigPlayerHost):
    """↔ The narrow and the wide arrangement of the player card."""

    # built by BigPlayerWidget and BigPlayerSetupMixin
    outer: QVBoxLayout
    head_box: QWidget
    time_box: QWidget
    btn_box: QWidget
    aux_box: QWidget
    vol_box: QWidget
    tempo_box: QWidget
    slider: ClickSlider
    wave: WaveformStrip

    def set_wide(self, on: bool):
        """Lay the card out along the width instead of down a panel — the wide
        strip that stands above the decks."""
        on = bool(on)
        if on != self.wide:
            self.wide = on
            self._relayout()

    def set_lead_widget(self, w):
        """Take something into the strip's bottom-right corner.

        The 📝/▶ mode switch stands there while the strip is Playing mode.
        Beside the transport it was 240 px of the player's own column, and
        that column sets how much width is left for the mode panel — the
        panel paid for it a whole line deep. In the corner it costs the strip
        one short row under a panel that is now a row shorter. Ignored while
        the card stands in a panel: there the switch is above it anyway."""
        if w is not self.lead:
            self.lead = w
            self._relayout()

    def set_extra_widget(self, w):
        """Let somebody else have the strip's empty middle.

        Wide, the card holds its own two ends and leaves a monitor's worth of
        nothing between them. That is where the Playing-mode panel goes, so
        the whole of the mode stands in one band and the decks get the side
        panel's width back. Ignored while the card stands in a panel — there
        it is the guest, not the host."""
        if w is not self.extra:
            self.extra = w
            self._relayout()

    def is_wide(self) -> bool:
        return self.wide

    def _corner_row(self):
        """The bottom line of the strip's right-hand end — whatever was handed
        over as the lead widget, pushed into the corner."""
        foot = QHBoxLayout()
        foot.addStretch(1)
        if self.lead is not None:
            foot.addWidget(self.lead, 0, Qt.AlignmentFlag.AlignBottom)
        return foot

    def _relayout(self):
        """Put the blocks into a fresh body in the current arrangement. They are
        re-parented by being added, so the body they leave behind goes out
        empty — nothing of the card is rebuilt, only where it stands."""
        body = QWidget()
        lyt = QVBoxLayout(body)
        pad = 6 if self.wide else 8
        lyt.setContentsMargins(10, pad, 10, pad)
        lyt.setSpacing(4)
        if self.wide:
            row = self._wide_row()
            lyt.addLayout(row)
        else:
            for w in (self.head_box, self.time_box, self.wave, self.slider,
                      self.btn_box, self.aux_box, self.vol_box,
                      self.tempo_box):
                lyt.addWidget(w)
        # Wide, the card asks for ~840 px. Reported as a minimum that would
        # pin the whole window to it and stop it being resized narrower (same
        # reason the deck toolbar yields its width) — so let it shrink and
        # let the blocks elide instead.
        self.setSizePolicy(
            QSizePolicy.Policy.Ignored if self.wide
            else QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Preferred)
        old, self.body = self.body, body
        self.outer.replaceWidget(old, body)
        drop_body(old)
        # New body, same rule: the decks own Space / Ctrl+←→, so nothing in
        # the card ever takes the keyboard. The guest in the strip keeps its
        # own rule: the Playing panel has number boxes to type into.
        guest = self.extra
        for w in self.findChildren(QWidget):
            if guest is None or not (w is guest or guest.isAncestorOf(w)):
                w.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def _wide_row(self):
        """The wide arrangement: the player on the left, its settings right."""
        # Split down the middle: on the left everything the operator SEES
        # and HITS while a song runs — what is playing, how long it still
        # has, the transport and the seek bar under it, all in one column
        # the eye never has to leave. The settings that are dialled in
        # between songs — the faders, the fade-out, the tempo switches —
        # stand out of that way on the right.
        row = QHBoxLayout()
        row.setSpacing(16)
        left = QVBoxLayout()
        left.setSpacing(4)
        left.addWidget(self.head_box)
        # Clock and transport share a row: stacked they would push the
        # strip a third deeper, and every pixel here is one the playlists
        # under it lose. Both sit hard against the left edge — the play
        # button belongs next to the clock it drives, not drifting off
        # towards the middle of the screen because there was room.
        clock = QHBoxLayout()
        clock.setSpacing(10)
        clock.addWidget(self.time_box, 0)
        clock.addWidget(self.btn_box, 0)
        clock.addStretch(1)
        left.addLayout(clock)
        right = QVBoxLayout()
        right.setSpacing(4)
        right.addWidget(self.aux_box)
        right.addWidget(self.vol_box)
        right.addWidget(self.tempo_box)
        right.addStretch(1)
        # Nothing of the card is stretched to fill. Alone, it keeps to
        # the two edges — player left, its own settings right — and the
        # monitor's spare width falls between them. With a guest the card
        # closes up on the left instead and the guest takes the whole
        # right: a light panel wants an edge to sit against, not a hole in
        # the middle of the dark.
        if self.extra is not None:
            # The seek bar runs under BOTH of the player's columns. Left
            # to the first one it would be as narrow as the transport
            # above it — and a scrub bar is only as fine as it is long.
            player = QVBoxLayout()
            player.setSpacing(4)
            top = QHBoxLayout()
            top.setSpacing(16)
            top.addLayout(left, 0)
            top.addLayout(right, 0)
            player.addLayout(top)
            player.addWidget(self.wave)
            player.addWidget(self.slider)
            # The strip is as deep as its deepest guest; the player itself
            # stays the height it is and keeps to the top rather than
            # being pulled apart to fill it.
            player.addStretch(1)
            row.addLayout(player, 0)
            # The guest and the mode switch share the right-hand end: the
            # panel takes all the height it wants and the switch sits in
            # the corner under it, hard against both edges of the card.
            far = QVBoxLayout()
            far.setSpacing(4)
            far.addWidget(self.extra, 1)
            far.addLayout(self._corner_row())
            row.addLayout(far, 1)
        else:
            left.addWidget(self.wave)
            left.addWidget(self.slider)
            left.addStretch(1)
            row.addLayout(left, 0)
            row.addStretch(1)
            right.addLayout(self._corner_row())
            row.addLayout(right, 0)
        return row
