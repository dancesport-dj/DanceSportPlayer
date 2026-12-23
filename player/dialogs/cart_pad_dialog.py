"""🎛 The cartwall's pad settings: the per-pad dialog.

CartPadDialog edits one pad (label, colour, volume, endless repeat, ducking,
its own fade); the fade the whole wall uses is in ⚙ Settings ▸ 🎛 Cartwall.
The click-to-type labels live here too.
The wall is in player.widgets.cartwall, its pads in player.widgets.cart_pad.
"""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QLineEdit,
    QSlider,
    QToolButton,
    QVBoxLayout,
)

from planner import i18n
from planner.playing import cartwall as pc
from shared.plain_text import plain_label
from shared.widgets import TypedValue, name_by_tip

PAD_COLOURS = pc.PAD_COLOURS    # kept with the model, for ⚙ Settings too

# What the other pads of a multi-pad edit take: what a pad can SHARE. Its
# path, label and shortcut are its own, six pads cannot answer to one key.
SHARED_FIELDS = ("colour", "volume", "loop", "duck", "duck_pads", "background",
                 "stops_others", "skip_silence", "fade_ms", "cross_ms")
OPTION_FIELDS = ("loop", "duck", "duck_pads", "background", "stops_others",
                 "skip_silence")
# A length is stored to the tenth of a second the label shows: a drag that
# lands on 1007 ms is kept as 1000, never surfacing as "1.007 s" later.
LENGTH_STEP_MS = 100
CHECKED = Qt.CheckState.Checked
HALF = Qt.CheckState.PartiallyChecked   # the pads disagree: each keeps its own


# ─────────────────────────────────────────────────────────────────────────────
# Per-pad settings
# ─────────────────────────────────────────────────────────────────────────────
class CartPadDialog(QDialog):
    """Label, colour, volume, endless repeat, and whether this pad ducks the
    deck music. A looping background bed wants 25 % and no ducking; a fanfare
    wants full level and the music out of its way."""

    previewVolume = Signal(float)   # the slider, while it is being dragged
    previewFire = Signal(bool)      # ▶ / ⏹ inside the dialog

    def __init__(self, pad: pc.CartPad, parent=None, slot_key: str = "",
                 others=(), wall_fade_ms: int = pc.DEFAULT_FADE_MS,
                 wall_cross_ms: int = pc.DEFAULT_CROSS_MS,
                 background_pauses: bool = False,
                 background_volume: float = pc.DEFAULT_BG_VOLUME_PCT / 100):
        """`others`: the rest of a multi-pad edit. What they disagree on with
        `pad` starts on "keep", as the tag dialog does for several tracks."""
        super().__init__(parent)
        self.setWindowTitle("Pad settings")
        self._pad = pad
        self.all_pads = [pad, *others]
        self.keep = i18n.t("< keep >")
        self.bg_volume = background_volume
        lyt = QVBoxLayout(self)

        lyt.addWidget(plain_label(f"🎵  {Path(pad.path).name}"))
        if len(self.all_pads) > 1:
            # Which of these fields reach the other pads is not guessable, so it
            # is stated rather than discovered after the fact.
            note = QLabel(i18n.t("✏  %d pads selected — what you set here "
                                 "(colour, volume, fade, 🔁, 🔈, 🎶, S) "
                                 "applies to all of them. A half-ticked box "
                                 "or “< keep >” leaves each pad its own.\n"
                                 "Label and shortcut stay with this pad.")
                          % len(self.all_pads))
            note.setWordWrap(True)
            lyt.addWidget(note)
        self.label = QLineEdit(pad.label)
        self.label.setPlaceholderText(pc.default_label(pad.path))
        row = QHBoxLayout()
        row.addWidget(QLabel("Label"))
        row.addWidget(self.label, 1)
        lyt.addLayout(row)

        self.colour = QComboBox()
        for name, value in PAD_COLOURS.items():
            self.colour.addItem(name, value)
        # A colour the palette does not list (an older palette, a venue pack)
        # stays on offer, or OK would turn it into the wall default.
        if self.colour.findData(pad.colour) < 0 and pad.colour:
            self.colour.addItem("Own colour", pad.colour)
        idx = self.colour.findData(pad.colour)
        self.colour.setCurrentIndex(idx if idx >= 0 else 0)
        if self._mixed("colour"):
            self.colour.insertItem(0, self.keep, None)   # "" is the wall default
            self.colour.setCurrentIndex(0)
        row = QHBoxLayout()
        row.addWidget(QLabel("Colour"))
        row.addWidget(self.colour, 1)
        lyt.addLayout(row)

        self._build_volume_row(lyt, pad)

        # The wall's fade unless this pad says otherwise: most walls want one
        # answer, but a sting should be gone the moment it is tapped again while
        # a bed wants seconds.
        self.wall_fade = max(0, min(pc.MAX_FADE_MS, int(wall_fade_ms)))
        self.fade_own = QCheckBox("Own fade-out")
        self.fade_own.setChecked(pad.fade_ms is not None)
        self.fade = QSlider(Qt.Orientation.Horizontal)
        self.fade.setRange(0, pc.MAX_FADE_MS)
        self.fade.setSingleStep(LENGTH_STEP_MS)
        self.fade.setPageStep(500)
        self.fade.setValue(int(pad.fade_ms if pad.fade_ms is not None
                                else self.wall_fade))
        self.fade_lbl = TypedValue(self.fade, 1000)
        self.fade_lbl.setMinimumWidth(56)
        self._seed_half(self.fade_own, "fade_ms")
        self.fade.valueChanged.connect(self._show_fade)
        self.fade_own.checkStateChanged.connect(self._on_fade_own)
        self._on_fade_own()
        row = QHBoxLayout()
        row.addWidget(self.fade_own)
        row.addWidget(self.fade, 1)
        row.addWidget(self.fade_lbl)
        lyt.addLayout(row)

        # A looping pad's blend into its next round: the Settings length
        # unless this pad says otherwise, exactly like the fade above.
        self.wall_cross = max(0, min(pc.MAX_CROSS_MS, int(wall_cross_ms)))
        self.cross_own = QCheckBox("Own crossover")
        self.cross_own.setToolTip(
            "How long this pad takes to blend into its next round when it\n"
            "loops. Unticked it follows ⚙ Settings → 🎛 Cartwall.")
        self.cross_own.setChecked(pad.cross_ms is not None)
        self.cross = QSlider(Qt.Orientation.Horizontal)
        self.cross.setRange(0, pc.MAX_CROSS_MS)
        self.cross.setSingleStep(LENGTH_STEP_MS)
        self.cross.setPageStep(500)
        self.cross.setValue(int(pad.cross_ms if pad.cross_ms is not None
                                 else self.wall_cross))
        self.cross_lbl = TypedValue(self.cross, 1000)
        self.cross_lbl.setMinimumWidth(56)
        self._seed_half(self.cross_own, "cross_ms")
        self.cross.valueChanged.connect(self._show_cross)
        self.cross_own.checkStateChanged.connect(self._on_cross_own)
        self._on_cross_own()
        row = QHBoxLayout()
        row.addWidget(self.cross_own)
        row.addWidget(self.cross, 1)
        row.addWidget(self.cross_lbl)
        lyt.addLayout(row)

        # A key of its own travels WITH the pad, unlike the slot default, which
        # belongs to the position on the wall.
        self.key = QKeySequenceEdit()
        self.key.setMaximumSequenceLength(1)   # a pad fires on one key press
        self.key.setKeySequence(QKeySequence(pad.shortcut))
        clear_key = QToolButton()
        clear_key.setText("✕")
        clear_key.setAutoRaise(True)
        clear_key.setToolTip("Back to this slot's default key")
        name_by_tip(clear_key)
        clear_key.clicked.connect(self.key.clear)
        row = QHBoxLayout()
        row.addWidget(QLabel("Shortcut"))
        row.addWidget(self.key, 1)
        row.addWidget(clear_key)
        lyt.addLayout(row)
        lyt.addWidget(QLabel(
            i18n.t("Empty = this slot's default (%s)") % slot_key if slot_key
            else "Empty = no key (this slot has no default)"))

        self.loop = QCheckBox("🔁  Endless repeat")
        self.loop.setChecked(pad.loop)
        self._seed_half(self.loop, "loop")
        self.loop.setToolTip("Play this pad over and over until it is stopped —\n"
                              "for a background bed under a ceremony.")
        lyt.addWidget(self.loop)

        self.duck = QCheckBox("🔈  Pull the main music down while this pad plays")
        self.duck.setChecked(pad.duck)
        self._seed_half(self.duck, "duck")
        lyt.addWidget(self.duck)
        self.duck_pads = QCheckBox("🔈  Pull the other pads down while this pad plays")
        self.duck_pads.setChecked(pad.duck_pads)
        self._seed_half(self.duck_pads, "duck_pads")
        self.duck_pads.setToolTip(
            "A title running on another pad goes down while this pad plays\n"
            "and comes back to its own volume afterwards.\n"
            "Independent of the box above: tick one, the other or both.")
        lyt.addWidget(self.duck_pads)
        # A bed that ducks the deck music for twenty minutes is never what
        # anyone wants, so turning on the loop turns the duck off with it.
        # The state, not `toggled`: half-ticked counts as checked to Qt, and
        # half → ticked does not toggle.
        self.loop.checkStateChanged.connect(
            lambda state: (self.duck.setChecked(False),
                           self.duck_pads.setChecked(False))
            if state == CHECKED else None)

        # ⚙ Settings ▸ 🎛 Cartwall decides what a title does to the pad
        # (planner.playing.cartwall.background_pauses); the box says which.
        if background_pauses:
            self.background = QCheckBox("🎶  Background: pause while a title plays")
            self.background.setToolTip(
                "The other way round from 🔈: a title starting on the main\n"
                "player pauses this pad, and it carries on from where it was\n"
                "when the music stops.\n"
                "(⚙ Settings → 🎛 Cartwall → 🎶 Background pads)")
        else:
            self.background = QCheckBox(
                "🎶  Background: dip under the music while a title plays")
            self.background.setToolTip(
                "The other way round from 🔈: this pad goes silent while the\n"
                "main player plays and comes back up in the pauses.")
        self.background.setChecked(pad.background)
        self._seed_half(self.background, "background")
        lyt.addWidget(self.background)
        self.background.checkStateChanged.connect(
            lambda state: self._on_background(state == CHECKED))
        self._on_background(self.background.checkState() == CHECKED)
        # Only a tick sets the bed volume: a bed opened again keeps its own.
        self.background.checkStateChanged.connect(
            lambda state: self._on_background_ticked(state == CHECKED))

        self.stops_others = QCheckBox("S  Stop the other pads when this one starts")
        self.stops_others.setChecked(pad.stops_others)
        self._seed_half(self.stops_others, "stops_others")
        self.stops_others.setToolTip(
            "Every other running pad fades out as this one starts —\n"
            "for an anthem or a winners' fanfare that needs the room.")
        lyt.addWidget(self.stops_others)

        self.skip_silence = QCheckBox("🔇  Skip the silence at the start and end of the file")
        self.skip_silence.setChecked(pad.skip_silence)
        self._seed_half(self.skip_silence, "skip_silence")
        self.skip_silence.setToolTip(
            "The pad starts where the music does and ends where it stops: a\n"
            "jingle that opens with a moment of dead air sounds on the tap, not\n"
            "a beat later, and the next pad in a queue follows without a gap.")
        lyt.addWidget(self.skip_silence)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lyt.addWidget(buttons)

    def _on_background(self, on: bool) -> None:
        """A pad that dips under the music cannot pull the music down as well —
        the two would hold each other at the bottom."""
        if on:
            self.duck.setChecked(False)
            self.duck_pads.setChecked(False)
        self.duck.setEnabled(not on)
        self.duck_pads.setEnabled(not on)

    def _on_background_ticked(self, on: bool) -> None:
        """🎶 Made a bed: down to the bed volume (⚙ Settings → 🎛 Cartwall)."""
        if on:
            self.vol.setValue(int(round(self.bg_volume * 100)))

    def _build_volume_row(self, lyt, pad):
        """The pad's volume slider with its value and ▶ to listen."""
        # The slider is heard while it moves — a per-pad trim is a judgement you
        # make with your ears, and 25 % means nothing until the bed is running
        # under the deck music. ▶ starts the pad so there is something to judge;
        # a pad that is already playing needs no button at all.
        self.vol = QSlider(Qt.Orientation.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setValue(int(round(pad.volume * 100)))
        self.vol_lbl = TypedValue(self.vol)
        # The pads' levels differ: "< keep >" until the slider is moved.
        self.vol_kept = self._mixed("volume")
        self.vol_lbl.setText(self.keep if self.vol_kept else f"{self.vol.value()} %")
        self.vol_lbl.setMinimumWidth(44)
        self.vol.valueChanged.connect(self._on_volume)
        self.play_btn = QToolButton()
        self.play_btn.setText("▶")
        self.play_btn.setCheckable(True)
        self.play_btn.setAutoRaise(True)
        self.play_btn.setToolTip("Listen to this pad while you set its level")
        name_by_tip(self.play_btn)
        self.play_btn.toggled.connect(self._on_preview)
        row = QHBoxLayout()
        row.addWidget(QLabel("Volume"))
        row.addWidget(self.vol, 1)
        row.addWidget(self.vol_lbl)
        row.addWidget(self.play_btn)
        lyt.addLayout(row)

    def _on_volume(self, value: int) -> None:
        self.vol_kept = False
        self.vol_lbl.setText(f"{value} %")
        self.previewVolume.emit(value / 100.0)

    def _on_preview(self, on: bool) -> None:
        self.play_btn.setText("⏹" if on else "▶")
        self.previewFire.emit(on)

    def done(self, result: int) -> None:
        """However the dialog is left — Ok, Cancel, Esc, the ✕ — the preview must
        not keep playing behind it."""
        if self.play_btn.isChecked():
            self.play_btn.setChecked(False)
        super().done(result)

    def _mixed(self, field: str) -> bool:
        """The pads of this edit disagree on `field`."""
        return len({getattr(p, field) for p in self.all_pads}) > 1

    def _seed_half(self, box: QCheckBox, field: str) -> None:
        """Half-ticked where the pads disagree, like the tag dialog's boxes;
        a click then sets it for all. Agreeing pads get a plain box."""
        if self._mixed(field):
            box.setTristate(True)
            box.setCheckState(HALF)

    def _length_row(self, field: str) -> tuple:
        """The own-fade or own-crossover row: its box, slider, label and the
        wall's length it follows when unticked."""
        if field == "fade_ms":
            return self.fade_own, self.fade, self.fade_lbl, self.wall_fade
        return self.cross_own, self.cross, self.cross_lbl, self.wall_cross

    def _show_length(self, field: str) -> None:
        """Unticked, the slider still SHOWS the wall's length — greyed out, so
        the value this pad is actually going to use is never a mystery.
        Half-ticked it keeps each pad's own, and the slider waits greyed out
        on this pad's value for a tick."""
        box, slider, label, wall = self._length_row(field)
        state = box.checkState()
        slider.setEnabled(state == CHECKED)
        if state == Qt.CheckState.Unchecked:
            slider.blockSignals(True)
            slider.setValue(wall)
            slider.blockSignals(False)
        elif slider.value() % LENGTH_STEP_MS:
            slider.blockSignals(True)
            slider.setValue(round(slider.value() / LENGTH_STEP_MS) * LENGTH_STEP_MS)
            slider.blockSignals(False)
        text = f"{slider.value() / 1000:.1f} s"
        label.setText(self.keep if state == HALF else text if state == CHECKED
                      else i18n.t("%s (wall)") % text)

    def _show_fade(self, _ms: int = 0) -> None:
        self._show_length("fade_ms")

    def _on_fade_own(self, _state=None) -> None:
        self._show_length("fade_ms")

    def _show_cross(self, _ms: int = 0) -> None:
        self._show_length("cross_ms")

    def _on_cross_own(self, _state=None) -> None:
        self._show_length("cross_ms")

    def _option(self, box: QCheckBox, field: str) -> bool:
        """A box's answer for this pad: half-ticked keeps its own."""
        state = box.checkState()
        return getattr(self._pad, field) if state == HALF else state == CHECKED

    def _own_ms(self, field: str) -> int | None:
        """An own fade or crossover for this pad: half-ticked keeps its own."""
        box, slider, _label, _wall = self._length_row(field)
        state = box.checkState()
        if state == HALF:
            return getattr(self._pad, field)
        return slider.value() if state == CHECKED else None

    def kept(self) -> set[str]:
        """The shared fields left on "keep": each pad keeps its own."""
        boxes = {field: getattr(self, field) for field in OPTION_FIELDS}
        boxes.update({field: self._length_row(field)[0]
                      for field in ("fade_ms", "cross_ms")})
        kept = {field for field, box in boxes.items() if box.checkState() == HALF}
        if self.colour.currentData() is None:
            kept.add("colour")
        if self.vol_kept:
            kept.add("volume")
        return kept

    def batch(self) -> dict:
        """What the other pads of a multi-pad edit take: every shared field
        the dialog sets to a value, so a value this pad already had reaches
        them too. What is left on "keep" is not in it."""
        pad, kept = self.pad(), self.kept()
        return {field: getattr(pad, field) for field in SHARED_FIELDS
                if field not in kept}

    def pad(self) -> pc.CartPad:
        colour = self.colour.currentData()
        return pc.CartPad(
            path=self._pad.path,
            label=self.label.text().strip(),
            colour=self._pad.colour if colour is None else colour,
            volume=self._pad.volume if self.vol_kept else self.vol.value() / 100.0,
            loop=self._option(self.loop, "loop"),
            duck=self._option(self.duck, "duck"),
            duck_pads=self._option(self.duck_pads, "duck_pads"),
            background=self._option(self.background, "background"),
            stops_others=self._option(self.stops_others, "stops_others"),
            skip_silence=self._option(self.skip_silence, "skip_silence"),
            shortcut=self.key.keySequence().toString(),
            fade_ms=self._own_ms("fade_ms"),
            cross_ms=self._own_ms("cross_ms"))
