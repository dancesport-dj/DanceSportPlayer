"""🎛 Cartwall: a wall of sample pads that play ON TOP of the deck music.

CartwallWidget is the page: grid + page nav + ✏ edit lock + ⏹ Stop all. One
pad (CartPadButton) and its looks are in player.widgets.cart_pad.

Every Qt event handler lives in these widget classes and never in the
MainWindow mixin: QMainWindow comes first in MainWindow's bases, so a mixin's
dropEvent would be shadowed and silently never run.

The audio pool the pads sound on is player.audio.cart_voices, the shortcut
panel player.widgets.cart_keys, the pad and wall-fade dialogs (with the pad
colours) player.dialogs.cart_pad_dialog.
"""
import contextlib
import logging
import math
import os
import threading
import time
from dataclasses import replace

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QMenu,
    QToolButton,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from planner import i18n
from planner.playing import cartwall as pc
from player.widgets.cart_edit import CartPadEditMixin
from player.widgets.cart_pad import EDIT_ACCENT, PICK_GUARD_S, CartPadButton, learn_duration
from player.widgets.cart_pages import REVEAL_MS, CartPagesMixin
from player.widgets.player_parts import VOL_STEP, ClickSlider
from shared.appearance import icons
from shared.audio.playback import CUT_TAKE_BACK_DB
from shared.widgets import ClickableLabel, FlowLayout, TypedValue, name_by_tip

log = logging.getLogger("dancesport.gui.cartwall")

TOOLS_SPACING = 6  # between the tools under the grid
LEVEL_MIN_W = 30  # the wall's fader, squeezed to the bare handle's travel


# ─────────────────────────────────────────────────────────────────────────────
# The page
# ─────────────────────────────────────────────────────────────────────────────
class CartwallWidget(CartPadEditMixin, CartPagesMixin, QWidget):
    """The 🎛 page: a configurable grid of pads, page nav and the wall transport."""

    padClicked = Signal(object)          # cell key (page, row, col)
    padSeekRequested = Signal(object, float)  # key, 0…1 — a running pad dragged across
    changed = Signal()                   # anything worth persisting
    stopAll = Signal()
    padRefreshed = Signal(object, object)  # key, pad — settings changed live
    previewVolume = Signal(object, float)  # key, level — heard while dragging
    previewFire = Signal(object, bool)     # key, on — ▶ in the pad dialog
    fadeChanged = Signal(int)              # the wall-wide fade-out, in ms
    filesChecked = Signal()               # the file check has new answers (#127)
    dockRequested = Signal()               # 📌 put me back into the main window
    padsMoved = Signal(object)             # {old key: new key} — turn / reshape
    padCleared = Signal(object)            # key — its pad was cleared: stop the voice
    keysRequested = Signal()               # ⌨ the Keys window, on the wall's tab
    settingsRequested = Signal()           # ⚙ Settings, on its 🎛 Cartwall tab
    louderAtTop = Signal()                 # + at 100 %: a 🎶 bed's cut back
    levelChanged = Signal(float)           # 🔊 the wall's own fader, 0…1
    muteChanged = Signal(bool)             # 🔇 a click on the 🔊: the wall silent

    def __init__(self, parent=None):
        super().__init__(parent)
        self._grid = pc.DEFAULT_GRID
        self._pages: list[pc.Page] = pc.new_wall()
        self.page = 0
        self._default_colour = pc.DEFAULT_PAD_COLOUR
        self.reveal_key = None   # 🎶 the pad blinking after reveal()
        self.reveal_left = 0
        self.reveal_timer = QTimer(self)
        self.reveal_timer.setInterval(REVEAL_MS)
        self.reveal_timer.timeout.connect(self._reveal_tick)
        self._fade_ms = pc.DEFAULT_FADE_MS      # every pad follows it by default
        self.cross_ms = pc.DEFAULT_CROSS_MS    # …and a loop's crossover this
        self.bg_pauses = False  # ⚙ a title pauses 🎶 background pads, not mutes them
        self.bg_volume = pc.DEFAULT_BG_VOLUME_PCT / 100  # ⚙ what ticking 🎶 sets
        self._slot_keys = pc.SLOT_KEYS          # what each position answers to
        self._missing = set()
        self.exists = os.path.isfile  # what makes a pad not red, see set_file_check
        self.seen = {}         # path -> (when, there): spares a dead share a stat per turn (#127)
        self.unasked = set()   # paths whose answer is missing or stale: the worker asks
        self.checking = False  # the worker thread is running
        self.check_round = 0   # raised by set_file_check: older answers are dropped
        self.lengths_new = False   # the worker read a pad length not shown yet
        self.check_lock = threading.Lock()
        self.filesChecked.connect(self._onFilesChecked)
        self.live = set()      # keys sounding right now, kept across rebuilds
        self.held = set()      # ⏸ of those, the 🎶 pads paused under a title
        self.fading = set()    # of those, the pads on their way out
        # ▶ The queue's run while it plays: the key it fired last and that pad's
        # queue number — the number is what pc.queue_next goes on from.
        self.run: tuple[tuple[int, int, int], int] | None = None
        self.selected = set()  # ✏ multi-select: the pads an edit applies to
        # 🎛 The controller's cursor: the pad its push plays. None until the
        # knob or a button first moves it, so a wall played by mouse shows none.
        self.pick_key: tuple[int, int, int] | None = None
        self.pick_moved_at = -math.inf   # time.monotonic() of its last move
        self.buttons: dict[tuple[int, int, int], CartPadButton] = {}
        self.shortcuts: list[QShortcut] = []
        self.edit = False      # ✏ locked: pads fire, the wall cannot be changed
        self.vol_buttons = True    # ⚙ the − / + beside the fader

        outer = QVBoxLayout(self)
        # Without this the layout stamps its own minimumSize onto the widget and
        # the header would pin the dock at its natural width — it could then only
        # ever grow, never be dragged narrow.
        outer.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        outer.setContentsMargins(6, 4, 6, 6)
        outer.setSpacing(6)
        outer.addLayout(self._build_nav())
        outer.addLayout(self._build_tools())
        # Only up while ✏ is on, and it says the one thing that surprises people:
        # a wall being edited does not play.
        self.edit_lbl = QLabel("✏  Editing — pads do not play. Ctrl+click picks "
                               "several, right-click ⚙ Settings… sets them together.")
        self.edit_lbl.setObjectName("cartEditBanner")
        self.edit_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit_lbl.setWordWrap(True)
        self.edit_lbl.setStyleSheet(
            f"QLabel#cartEditBanner {{ background: {EDIT_ACCENT};"
            " color: #ffffff; border-radius: 4px; padding: 3px;"
            " font-weight: 600; }")
        outer.addWidget(self.edit_lbl)
        self.grid_host = QWidget()
        self.grid_host.setObjectName("cartGrid")
        self.grid_lyt = QGridLayout(self.grid_host)
        self.grid_lyt.setContentsMargins(0, 0, 0, 0)
        self.grid_lyt.setSpacing(4)
        outer.addWidget(self.grid_host, 1)
        self._rebuild()
        self._set_edit(False)            # paints the locked state of the ✏ button

        stop = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        stop.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        stop.activated.connect(self.stopAll.emit)

    def _build_nav(self) -> QHBoxLayout:
        """The page nav gets a row of its own — it is the one control the
        operator hunts for mid-heat, and it must never wrap away."""
        bar = QHBoxLayout()
        bar.setSpacing(6)
        self.prev_btn = QToolButton()
        self.prev_btn.setText("◀")
        self.prev_btn.setAutoRaise(True)
        self.prev_btn.setToolTip("Previous page")
        self.prev_btn.clicked.connect(lambda: self.step_page(-1))
        self.next_btn = QToolButton()
        self.next_btn.setText("▶")
        self.next_btn.setAutoRaise(True)
        self.next_btn.setToolTip("Next page")
        self.next_btn.clicked.connect(lambda: self.step_page(1))
        self.page_lbl = ClickableLabel("")
        # The page name is typed text (or comes from the file): never markup.
        self.page_lbl.setTextFormat(Qt.TextFormat.PlainText)
        self.page_lbl.setMinimumWidth(16)
        self.page_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_lbl.setToolTip("Double-click to rename this page")
        self.page_lbl.double_clicked.connect(self._rename_page)
        # ➕ only exists in ✏ mode: adding a page is building the wall, not
        # playing it, and it must not be one mis-tap away mid-heat.
        self.add_btn = QToolButton()
        self.add_btn.setText("➕")
        self.add_btn.setAutoRaise(True)
        self.add_btn.setToolTip("Add a page")
        self.add_btn.clicked.connect(self._add_page)
        self.add_btn.hide()
        # ➖ at the far left, ➕ at the far right: the two page edits are opposite
        # acts and sit at opposite ends, so neither is next to the ◀ ▶ you reach
        # for mid-heat.
        self.rm_btn = QToolButton()
        self.rm_btn.setText("➖")
        self.rm_btn.setAutoRaise(True)
        self.rm_btn.setToolTip("Remove this page")
        self.rm_btn.clicked.connect(self._remove_page)
        self.rm_btn.hide()
        bar.addWidget(self.rm_btn)
        bar.addWidget(self.prev_btn)
        bar.addWidget(self.page_lbl, 1)
        bar.addWidget(self.next_btn)
        bar.addWidget(self.add_btn)
        return bar

    def _build_tools(self) -> FlowLayout:
        """Grid, ✏ and the transport. A flow layout, so a dock too narrow for one
        row breaks them onto a second instead of clipping them."""
        bar = FlowLayout(spacing=TOOLS_SPACING)
        # The combo's row IS the index into pc.GRID_SIZES — findData() compares
        # QVariants and never matches a Python tuple, so there is no userData.
        self.size_box = QComboBox()
        for cols, rows in pc.GRID_SIZES:
            self.size_box.addItem(f"{cols} × {rows}")
        self.size_box.setToolTip(
            "Pads per page. Making the grid smaller never loses a pad —\n"
            "whatever no longer fits moves to the first free slot.")
        self.size_box.activated.connect(self._on_size_picked)
        bar.addWidget(self.size_box)

        # Locked by default. A tournament wall gets built once and fired for
        # eight hours; a stray drag during a heat must not rearrange it.
        self.edit_btn = QToolButton()
        self.edit_btn.setIcon(icons.icon("pencil"))
        self.edit_btn.setCheckable(True)
        self.edit_btn.setAutoRaise(True)
        self.edit_btn.toggled.connect(self._set_edit)
        bar.addWidget(self.edit_btn)

        # ⌨ only in ✏ mode, like ➕: setting keys is building the wall. Out of
        # it, the pad's right-click "⌨ Shortcuts…" opens the same window.
        self.keys_btn = QToolButton()
        self.keys_btn.setText("⌨")
        self.keys_btn.setAutoRaise(True)
        self.keys_btn.setToolTip("Keys: the pads' and the desk's, in one window")
        self.keys_btn.clicked.connect(self.keysRequested.emit)
        self.keys_btn.hide()
        bar.addWidget(self.keys_btn)

        self.stop_btn = QToolButton()
        self.stop_btn.setText("⏹  Stop all")
        self.stop_btn.setToolTip("Fade every running pad out (Esc)")
        self.stop_btn.clicked.connect(self.stopAll.emit)
        bar.addWidget(self.stop_btn)

        # One button rather than two: the wall autosaves itself, so export and
        # import are the rare deliberate acts of carrying a wall to another PC.
        self.file_btn = QToolButton()
        self.file_btn.setText("🗂")
        self.file_btn.setAutoRaise(True)
        # The ▾ takes no width of its own: it pushed the button onto a second row.
        self.file_btn.setFixedWidth(self.file_btn.sizeHint().width())
        self.file_btn.setText("🗂▾")
        self.file_btn.setToolTip("Export or import this wall")
        # The menu opens from the click, not from setMenu(): a button with a
        # menu attached paints its own ⌄ in the bottom corner. The ▾ in the
        # text sits on the 🗂's line, right of it, in the middle.
        self.file_menu = QMenu(self.file_btn)
        self.file_menu.addAction("📄  All pads on one page", self._pack_one_page)
        self.file_menu.addSeparator()
        self.file_menu.addAction("📤  Export wall…", self._export_wall)
        self.file_menu.addAction("📥  Import wall…", self._import_wall)
        self.file_btn.clicked.connect(
            lambda: self.file_menu.popup(
                self.file_btn.mapToGlobal(self.file_btn.rect().bottomLeft())))
        bar.addWidget(self.file_btn)
        # Beside ⏹ it shares the first row; after the fader it got its own.
        bar.addWidget(self._build_level())

        # Only up while the wall floats. Qt's own way back is a drag or a
        # double-click on the title bar, and neither is findable mid-heat.
        self.dock_btn = QToolButton()
        self.dock_btn.setIcon(icons.icon("pin"))
        self.dock_btn.setAutoRaise(True)
        self.dock_btn.setToolTip(
            "Snap the wall back into the main window.\n"
            "It returns to the edge it was last docked at.")
        self.dock_btn.clicked.connect(self.dockRequested.emit)
        self.dock_btn.setVisible(False)
        bar.addWidget(self.dock_btn)
        name_by_tip(self.prev_btn, self.next_btn, self.add_btn, self.rm_btn, self.keys_btn, self.stop_btn,
                    self.file_btn, self.dock_btn, self.mute_btn, self.level_down_btn, self.level_up_btn)
        self.set_active(0)
        return bar

    def _build_level(self) -> QWidget:
        """🔊 The wall's own fader: every pad, under each pad's own trim. One
        piece, so the flow layout never breaks the slider from its readout."""
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        # A click on the speaker silences the wall and the next one brings it
        # back at its level: the fader keeps its value, so nothing is lost.
        self._muted = False
        self.mute_btn = QToolButton()
        self.mute_btn.setText("🔊")
        self.mute_btn.setAutoRaise(True)
        self.mute_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.mute_btn.setToolTip("Mute the cartwall, again to bring it back")
        self.mute_btn.clicked.connect(lambda: self.set_muted(not self._muted, emit=True))
        row.addWidget(self.mute_btn)
        self._level = ClickSlider(Qt.Orientation.Horizontal)
        self._level.setRange(0, 100)
        self._level.setValue(100)
        self._level.setMinimumWidth(LEVEL_MIN_W)
        self._level.setMaximumWidth(90)
        self._level.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._level.setToolTip(
            "Cartwall volume — every pad, apart from the music volume.\n"
            "Also on a controller fader and the desk keys (⌨).")
        self._level.valueChanged.connect(self._on_level)
        # − / + as on the player card, and switched by the same ⚙ setting.
        self.level_down_btn = self._level_step_btn("−", -VOL_STEP, i18n.t("quieter"))
        self.level_up_btn = self._level_step_btn("+", +VOL_STEP, i18n.t("louder"))
        row.addWidget(self.level_down_btn)
        row.addWidget(self._level)
        row.addWidget(self.level_up_btn)
        self.level_lbl = TypedValue(self._level)   # double-click: type it
        self.level_lbl.setText("100 %")
        self.level_lbl.setFixedWidth(40)
        self.level_lbl.setAlignment(Qt.AlignmentFlag.AlignRight
                                     | Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(self.level_lbl)
        # Set by hand, or the box's full row would be the whole wall's floor:
        # _fit_tools takes the extras away, but only once the dock got there.
        box.setMinimumWidth(self.mute_btn.sizeHint().width() + row.spacing() + LEVEL_MIN_W)
        return box

    def _fit_tools(self) -> None:
        """A dock too narrow for the whole fader: the − / + and the readout go
        and ⏹ drops its words, so the pads alone decide how narrow the wall gets."""
        layout = self.layout()
        level_parent = self._level.parentWidget()
        level_layout = level_parent.layout() if level_parent is not None else None
        assert layout is not None and level_layout is not None
        margins = layout.contentsMargins()
        parts = [self.mute_btn, self._level, self.level_lbl]
        if self.vol_buttons:
            parts += [self.level_down_btn, self.level_up_btn]
        whole = (sum(p.sizeHint().width() for p in parts)
                 + level_layout.spacing() * (len(parts) - 1))
        room = self.width() - margins.left() - margins.right()
        fits = room >= whole
        self.stop_btn.setText("⏹  Stop all" if fits and self._words_fit_first_row(room) else "⏹")
        self.level_lbl.setVisible(fits)
        self.level_down_btn.setVisible(fits and self.vol_buttons)
        self.level_up_btn.setVisible(fits and self.vol_buttons)

    def _words_fit_first_row(self, room: int) -> bool:
        """Grid, ✏, "⏹  Stop all" and 🗂▾ side by side. Where they do not, ⏹
        drops its words, so 🗂▾ stays beside it instead of dropping a row."""
        metrics = self.stop_btn.fontMetrics()
        stop_with_words = (self.stop_btn.sizeHint().width()
                           - metrics.horizontalAdvance(self.stop_btn.text())
                           + metrics.horizontalAdvance("⏹  Stop all"))
        others = [self.size_box, self.edit_btn, self.file_btn]
        need = (stop_with_words + sum(w.sizeHint().width() for w in others)
                + TOOLS_SPACING * len(others))
        return room >= need

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_tools()

    def _level_step_btn(self, text: str, delta: int, word: str) -> QToolButton:
        """One of the − / + buttons beside the wall's fader."""
        b = QToolButton()
        b.setText(text)
        b.setAutoRaise(True)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        tip = i18n.t("Volume %s %s — hold to glide") % (f"{VOL_STEP} %", word)
        if delta > 0:
            tip += "\n" + i18n.t("At 100 %%: each click takes back %g dB of the cut 🔊 "
                                  "Equalize volume put on a 🎶 background pad") % CUT_TAKE_BACK_DB
        b.setToolTip(tip)
        b.setAutoRepeat(True)
        b.setAutoRepeatDelay(400)
        b.setAutoRepeatInterval(110)
        b.setStyleSheet("QToolButton { font-weight:bold; padding:0 3px; }")
        b.clicked.connect(lambda _checked=False, d=delta: self._step_level(d))
        return b

    def _step_level(self, delta: int) -> None:
        if delta > 0 and self._level.value() >= self._level.maximum():
            self.louderAtTop.emit()   # as the card's +: nothing left but the cut
            return
        self._level.setValue(self._level.value() + delta)

    def set_vol_buttons_shown(self, on: bool) -> None:
        """➕ The − / + from ⚙ ▶ Player, the same switch as the card's."""
        self.vol_buttons = on
        self._fit_tools()

    def set_muted(self, on: bool, emit: bool = False) -> None:
        """🔇 The wall silenced, or back at its fader's level."""
        self._muted = bool(on)
        self.mute_btn.setText("🔇" if self._muted else "🔊")
        for button in self.buttons.values():
            button.set_wall_muted(self._muted)
        self._refresh_level_lbl()
        if emit:
            self.muteChanged.emit(self._muted)

    def _refresh_level_lbl(self) -> None:
        if self._muted:
            self.level_lbl.setText(i18n.t("mute"))
            self.level_lbl.setStyleSheet("color:#d9534f;")
        else:
            self.level_lbl.setText(f"{self._level.value()} %")
            self.level_lbl.setStyleSheet("")

    def _on_level(self, value: int) -> None:
        self._refresh_level_lbl()
        self.levelChanged.emit(value / 100.0)

    def set_level(self, level: float) -> None:
        """Show a level set from elsewhere (controller fader, desk key) without
        sending it back as a change."""
        value = round(level * 100)
        self._level.blockSignals(True)
        self._level.setValue(value)
        self._level.blockSignals(False)
        self._refresh_level_lbl()

    def level(self) -> float:
        return self._level.value() / 100.0

    def set_floating(self, on: bool) -> None:
        """The wall was dragged out of the window, or put back into it.

        Only the 📌 button cares: docked there is nothing to snap back, and a
        dead button on the one toolbar that stays readable through a heat is
        worse than no button."""
        self.dock_btn.setVisible(bool(on))

    # ── edit lock ────────────────────────────────────────────────────────────
    def _set_edit(self, on: bool) -> None:
        """✏ on = the wall can be built; off = it can only be played."""
        self.edit = bool(on)
        if self.edit_btn.isChecked() != self.edit:
            self.edit_btn.setChecked(self.edit)
        self.edit_btn.setToolTip(
            "Editing ON — drop, drag, recolour and reshape the wall.\n"
            "Switch off before the tournament so nothing moves by accident."
            if self.edit else
            "Locked: pads only fire. Click to edit the wall.")
        name_by_tip(self.edit_btn)
        # The grid combo is NOT locked: reshaping the wall to the dock you just
        # dragged is a view decision, and it never loses a pad.
        if not self.edit:
            self.selected.clear()      # a locked wall has nothing selected
        # Editing leaves a sounding pad alone: a bed is tuned while it is heard.
        # A tap selects now, so the wall's ⏹ is what stops it.
        for button in self.buttons.values():
            button.set_editable(self.edit)
        self._paint_selection()
        self._paint_pick()
        self._paint_edit_state()

    def _paint_edit_state(self) -> None:
        """Make an editable wall unmistakable. It is the mode in which pads do
        NOT fire, and mistaking it for the locked one mid-heat means tapping a
        Tusch and hearing nothing."""
        self.edit_lbl.setVisible(self.edit)
        self.add_btn.setVisible(self.edit)
        self.rm_btn.setVisible(self.edit)
        self.keys_btn.setVisible(self.edit)
        self.grid_host.setStyleSheet(
            f"QWidget#cartGrid {{ border: 2px dashed {EDIT_ACCENT};"
            " border-radius: 6px; }" if self.edit
            else "QWidget#cartGrid { border: 2px solid transparent; }")

    # ── following the dock around ────────────────────────────────────────────
    def set_portrait(self, portrait: bool) -> None:
        """Turn the wall to match the edge it was docked on — tall and narrow at
        the side, short and wide on top. The pads come along (pc.transpose), so
        moving the dock back puts every pad exactly where it was."""
        portrait = bool(portrait)
        if portrait == pc.is_portrait(self._grid):
            return
        before = self._pages
        self._grid, self._pages = pc.transpose(self._grid, self._pages)
        moved = self._follow_pads(before)
        self.selected = {moved.get(k, k) for k in self.selected}   # #128
        self.size_box.setCurrentIndex(
            pc.GRID_SIZES.index(self._grid)
            if self._grid in pc.GRID_SIZES else -1)
        self._rebuild()
        if moved:
            self.padsMoved.emit(moved)
        self.changed.emit()

    def _follow_pads(self, before: list[pc.Page]) -> dict:
        """{old key: new key} for every pad a turn or reshape put elsewhere —
        found by the pad itself, which both carry over unchanged. A sounding
        pad stays lit in its new cell."""
        where = {id(pad): (p, row, col) for p, page in enumerate(before)
                 for (row, col), pad in page.pads.items()}
        moved = {}
        for p, page in enumerate(self._pages):
            for (row, col), pad in page.pads.items():
                old = where.get(id(pad))
                if old is not None and old != (p, row, col):
                    moved[old] = (p, row, col)
        self.live = {moved.get(k, k) for k in self.live}
        self.held = {moved.get(k, k) for k in self.held}
        self.fading = {moved.get(k, k) for k in self.fading}
        if self.run is not None:
            self.run = (moved.get(self.run[0], self.run[0]), self.run[1])
        return moved

    # ── model in / out ───────────────────────────────────────────────────────
    def set_wall(self, grid, pages: list[pc.Page], page: int = 0,
                 default_colour: str = pc.DEFAULT_PAD_COLOUR,
                 fade_ms: int = pc.DEFAULT_FADE_MS,
                 slot_keys=None) -> None:
        self._grid = grid
        self._pages = pages or pc.new_wall()
        self.page = max(0, min(page, len(self._pages) - 1))
        self._default_colour = default_colour or pc.DEFAULT_PAD_COLOUR
        self._fade_ms = max(0, min(pc.MAX_FADE_MS, int(fade_ms)))
        self._slot_keys = (pc.SLOT_KEYS if slot_keys is None
                           else pc.clean_slot_keys(slot_keys))
        self.fadeChanged.emit(self._fade_ms)
        # A hand-edited cartwall.json may hold a size the combo does not offer;
        # that is honoured, the combo just shows nothing selected.
        self.size_box.setCurrentIndex(
            pc.GRID_SIZES.index(grid) if grid in pc.GRID_SIZES else -1)
        self._rebuild()

    def grid(self):
        return self._grid

    def pages(self) -> list[pc.Page]:
        return self._pages

    def current_page(self) -> int:
        return self.page

    def default_colour(self) -> str:
        return self._default_colour

    def fade_ms(self) -> int:
        return self._fade_ms

    def slot_keys(self) -> tuple[str, ...]:
        return self._slot_keys

    def set_fade_ms(self, ms: int) -> None:
        """The wall's fade-out. Every pad follows it unless it was given one of
        its own — see pc.fade_for."""
        ms = max(0, min(pc.MAX_FADE_MS, int(ms)))
        if ms == self._fade_ms:
            return
        self._fade_ms = ms
        self.fadeChanged.emit(ms)
        self.changed.emit()

    def set_background_pauses(self, on: bool) -> None:
        """What a starting title does to a 🎶 background pad, so the pad
        dialog can say it (the audio follows it in CartVoices)."""
        self.bg_pauses = on

    def set_cross_ms(self, ms: int) -> None:
        """The crossover length a looping pad follows (⚙ Settings), so the
        pad dialog can show it; the audio follows it in CartVoices."""
        self.cross_ms = max(0, min(pc.MAX_CROSS_MS, int(ms)))

    def set_background_volume(self, volume: float) -> None:
        """The volume the pad dialog gives a pad ticked as 🎶 Background."""
        self.bg_volume = volume

    def set_file_check(self, exists) -> None:
        """How the wall asks whether a pad's file is there: the window's
        resolver, which also finds it under the Reference path and the search
        folders. A pad found there is not red; it fires that copy."""
        with self.check_lock:
            self.exists = exists
            self.check_round += 1
            self.seen.clear()
            self.unasked.clear()

    SEEN_FOR = 5.0     # seconds an answer of the file check is trusted

    def _there(self, path) -> bool:
        """The last answer for `path`; one not known yet reads as "there". A
        missing or stale answer is asked for in the background — the check may
        sit on a dead network share, and this runs where the buttons paint (#127)."""
        hit = self.seen.get(path)
        if hit is None or time.monotonic() - hit[0] >= self.SEEN_FOR:
            with self.check_lock:
                self.unasked.add(path)
            self._startCheck()
        return True if hit is None else hit[1]

    def _startCheck(self) -> None:
        with self.check_lock:
            if self.checking:
                return
            self.checking = True
        threading.Thread(target=self._checkRun, name="cartwall-files",
                         daemon=True).start()

    def _checkRun(self) -> None:
        answered = []
        while True:
            with self.check_lock:
                if not self.unasked:
                    # A pass longer than _SEEN_FOR would hand back answers that
                    # are stale already, and comparing them queues them again:
                    # the wall would ask the disk without end. They are trusted
                    # from the end of the pass.
                    now = time.monotonic()
                    for path in answered:
                        hit = self.seen.get(path)
                        if hit is not None:
                            self.seen[path] = (now, hit[1])
                    # Cleared first, so nothing the emit raises can leave the
                    # check switched off. A wall going away under the worker
                    # raises a RuntimeError, or a TypeError from Qt's meta call.
                    self.checking = False
                    with contextlib.suppress(RuntimeError, TypeError):
                        self.filesChecked.emit()
                    return
                path = self.unasked.pop()
                exists, asked_in = self.exists, self.check_round
            try:
                there = bool(exists(path))
            except Exception:
                log.exception("🎛 Cartwall file check failed\n"
                              "path: %s", path)
                there = True
            # The pad face shows the sample's length; it is read here, off the
            # GUI thread, and only for a file that is there — a missing one
            # would cost the dead share's timeout twice.
            learned = there and learn_duration(path)
            # Under the lock: the GUI thread walks `_seen` on a fresh refresh,
            # and a write landing mid-walk raises there.
            with self.check_lock:
                if asked_in != self.check_round:
                    # Asked the way the wall looked before set_file_check: a
                    # pad the resolver finds stayed red. Ask again.
                    self.unasked.add(path)
                    continue
                self.seen[path] = (time.monotonic(), there)
                self.lengths_new = self.lengths_new or learned
            answered.append(path)

    def _onFilesChecked(self) -> None:
        """Answers came in: re-mark the pads when one of them changed, or when
        a length was read that a pad face should now show."""
        with self.check_lock:
            lengths_new, self.lengths_new = self.lengths_new, False
        if (lengths_new
                or pc.missing_paths(self._pages, exists=self._there) != self._missing):
            self.refresh_missing()

    def pad_at(self, key) -> pc.CartPad | None:
        page, row, col = key
        if 0 <= page < len(self._pages):
            return self._pages[page].pads.get((row, col))
        return None

    def refresh_missing(self, fresh: bool = False) -> None:
        """Re-sync every visible pad with the model — which files are gone, and
        which key fires which cell after a move or a clear. ``fresh`` asks the
        disk again instead of trusting the last few seconds."""
        if fresh:
            # Stale, not gone: the old answer shows until the new one arrives.
            with self.check_lock:
                self.seen = {p: (0.0, there)
                              for p, (_, there) in self.seen.items()}
        self._missing = pc.missing_paths(self._pages, exists=self._there)
        for key, button in self.buttons.items():
            page, row, col = key
            button.set_pad(self._pages[page].pads.get((row, col)),
                           missing=(page, (row, col)) in self._missing)
        self._rebuild_shortcuts()
        self._paint_queue()

    # ── the ▶ queue ──────────────────────────────────────────────────────────
    def queue_run(self) -> tuple[tuple[int, int, int], int] | None:
        """(key, queue number) of the pad the run fired last, or None."""
        return self.run

    def set_queue_run(self, key, number: int) -> None:
        self.run = (key, number)
        self._paint_queue()

    def end_queue_run(self) -> None:
        if self.run is not None:
            self.run = None
            self._paint_queue()

    def _on_queue_toggled(self, key) -> None:
        page, row, col = key
        pad = self.pad_at(key)
        if self.edit or pad is None:
            return
        if not pad.queue and not pad.background:
            # Said at the pad: a click that does nothing reads as a dead wall.
            button = self.buttons[key]
            QToolTip.showText(
                button.mapToGlobal(button.rect().center()),
                i18n.t("🎶 Only background pads can join the queue.\n"
                       "Tick 🎶 Background in the pad's settings first."),
                button)
            return
        on = pc.toggle_queue(self._pages, page, (row, col),
                             bed_volume=self.bg_volume)
        self._paint_queue()
        # The face shows the bed's new level, and a playing bed hears it.
        self.padRefreshed.emit(key, self.pad_at(key))
        self.changed.emit()
        log.info("🎛 Cartwall queue changed\n"
                 "pad: %s\n"
                 "queued: %s\n"
                 "length: %d", pc.cell_key((row, col)), on,
                 len(pc.queued(self._pages)))

    def _paint_lamps(self) -> None:
        """Light the cells whose pad sounds, after pads changed cells (#129)."""
        for key, button in self.buttons.items():
            button.set_playing(key in self.live)
            button.set_held(key in self.held)
            button.set_fading(key in self.live & self.fading)

    def _paint_queue(self) -> None:
        ranks = pc.queue_ranks(self._pages)
        running = self.run[0] if self.run is not None else None
        for key, button in self.buttons.items():
            button.set_queue(ranks.get((key[0], key[1:]), 0), key == running,
                             len(ranks) == 1)

    # ── playback feedback ────────────────────────────────────────────────────
    def set_playing(self, key, playing: bool) -> None:
        if playing:
            self.live.add(key)
        else:
            for state in (self.live, self.held, self.fading):
                state.discard(key)
        button = self.buttons.get(key)
        if button is not None:
            button.set_playing(playing)

    def set_held(self, key, held: bool) -> None:
        if held:
            self.held.add(key)
        else:
            self.held.discard(key)
        button = self.buttons.get(key)
        if button is not None:
            button.set_held(held)

    def set_fading(self, key, fading: bool) -> None:
        if fading:
            self.fading.add(key)
        else:
            self.fading.discard(key)
        button = self.buttons.get(key)
        if button is not None:
            button.set_fading(fading)

    def set_remaining(self, key, ms_left: int, frac: float) -> None:
        button = self.buttons.get(key)
        if button is not None:
            button.set_remaining(ms_left, frac)

    def set_active(self, count: int) -> None:
        """Grey ⏹ out while the wall is silent — it says at a glance whether
        anything is running."""
        self.stop_btn.setEnabled(count > 0)

    # ── grid ─────────────────────────────────────────────────────────────────
    def _rebuild(self) -> None:
        for button in self.buttons.values():
            button.setParent(None)
            button.deleteLater()
        self.buttons.clear()
        self._missing = pc.missing_paths(self._pages, exists=self._there)
        page = self._pages[self.page]
        names = [self._page_name(i) for i in range(len(self._pages))]
        for row, col in pc.cells_in_order(self._grid):
            key = (self.page, row, col)
            pad = page.pads.get((row, col))
            button = CartPadButton(key)
            button.set_editable(self.edit)
            button.set_default_colour(self._default_colour)
            button.set_wall_muted(self._muted)
            button.set_pad(pad, missing=(self.page, (row, col)) in self._missing)
            # A pad that is sounding stays lit through a page flip or a grid
            # change — the operator has to see what they still have to stop.
            button.set_playing(key in self.live)
            button.set_held(key in self.held)
            button.set_fading(key in self.live & self.fading)
            button.tapped.connect(self._fire)
            button.assigned.connect(self._on_assigned)
            button.dropped_pad.connect(self._on_pad_dropped)
            button.edit_requested.connect(self._on_edit)
            button.clear_requested.connect(self._on_clear)
            button.clear_one_requested.connect(
                lambda key: self._on_clear(key, only=True))
            button.colour_requested.connect(self._on_colour)
            button.set_page_names(names)
            button.move_requested.connect(self._on_move_to_page)
            button.shortcuts_requested.connect(self._on_shortcuts)
            button.wall_settings_requested.connect(self.settingsRequested.emit)
            button.selected_requested.connect(self._on_select)
            button.queue_toggled.connect(self._on_queue_toggled)
            button.seek_requested.connect(self._seek)
            self.grid_lyt.addWidget(button, row, col)
            self.buttons[key] = button
        # Every row and column shares the space equally, so the pads always fill
        # the wall. Stretches on the columns a SMALLER grid left behind have to be
        # cleared: QGridLayout never shrinks its column count, and a stretch on an
        # empty column would hold open a gap the pads cannot use.
        cols, rows = self._grid
        for col in range(max(cols, self.grid_lyt.columnCount())):
            self.grid_lyt.setColumnStretch(col, 1 if col < cols else 0)
        for row in range(max(rows, self.grid_lyt.rowCount())):
            self.grid_lyt.setRowStretch(row, 1 if row < rows else 0)
        self._paint_page(names)

    def _turn_page(self) -> None:
        """Show another page on the same grid: the pad widgets stay where they
        are and only change what they show. Building them anew restyled each
        one about five times, and a big wall stuttered on every turn."""
        self._missing = pc.missing_paths(self._pages, exists=self._there)
        page = self._pages[self.page]
        buttons, self.buttons = list(self.buttons.values()), {}
        for button in buttons:
            _old_page, row, col = button.key()
            key = (self.page, row, col)
            # A pad that is sounding stays lit through a page flip.
            button.show_pad(key, page.pads.get((row, col)),
                            missing=(self.page, (row, col)) in self._missing,
                            playing=key in self.live, held=key in self.held)
            button.set_fading(key in self.live & self.fading)
            self.buttons[key] = button
        self._paint_page([self._page_name(i) for i in range(len(self._pages))])

    def _paint_page(self, names: list[str]) -> None:
        """What follows the page on screen: its keys, its queue marks, the
        selection, the page label and ◀ ▶."""
        self._rebuild_shortcuts()
        self._paint_queue()
        # A selection cannot survive a page turn or a reshape: it is a set of
        # cells, and those cells now hold something else.
        self.selected = {k for k in self.selected if k in self.buttons}
        self._paint_selection()
        self._paint_pick()
        self.page_lbl.setText(
            f"{names[self.page]}  ({self.page + 1}/{len(self._pages)})")
        self.prev_btn.setEnabled(self.page > 0)
        self.next_btn.setEnabled(self.page + 1 < len(self._pages))
        # One page has nowhere to go: ◀ ▶ only show once there is a second.
        self.prev_btn.setVisible(len(self._pages) > 1)
        self.next_btn.setVisible(len(self._pages) > 1)
        self.add_btn.setEnabled(len(self._pages) < pc.MAX_PAGES)
        self.rm_btn.setEnabled(len(self._pages) > 1)

    def _page_name(self, index: int) -> str:
        return self._pages[index].name or i18n.t("Page %d") % (index + 1)

    # ── keyboard ─────────────────────────────────────────────────────────────
    def _rebuild_shortcuts(self) -> None:
        """Ctrl+1…Ctrl+9 for the first nine slots of the page on screen, plus the
        keys individual pads were given — those work from any page, since that is
        the whole reason to give a pad a key rather than use the slot default.

        Application-wide: the operator is usually clicking around a playlist when
        the Tusch is due, and a wall that only answers when it has focus is not a
        cartwall. They die with the widget, so hiding the wall frees the keys.

        Also the one place that decides which key a pad SHOWS, so the face can
        never advertise a key that a pad elsewhere had already claimed.
        """
        for shortcut in self.shortcuts:
            # Off at once: until the deferred delete runs, a live old one would
            # make its key ambiguous with the new one, and it would fire nothing.
            shortcut.setEnabled(False)
            shortcut.setParent(None)
            shortcut.deleteLater()
        self.shortcuts.clear()
        taken, bound = set(), {}
        for idx, page in enumerate(self._pages):
            for cell, pad in sorted(page.pads.items()):
                if pad.shortcut:
                    self._add_shortcut(pad.shortcut, (idx, *cell), taken, bound)
        for cell in pc.cells_in_order(self._grid):
            self._add_shortcut(pc.slot_key(self._grid, cell, self._slot_keys),
                               (self.page, *cell), taken, bound)
        for key, button in self.buttons.items():
            button.set_shortcut(bound.get(key, ""))

    def _add_shortcut(self, sequence: str, key, taken: set,
                      bound: dict) -> None:
        seq = QKeySequence(sequence)
        text = seq.toString()
        # First one wins, twice over: a pad's own key beats the slot default that
        # would have fired the same cell, and beats another cell wanting that key.
        if not text or text in taken or key in bound:
            return
        taken.add(text)
        bound[key] = text
        shortcut = QShortcut(seq, self)
        # No auto-repeat: a pad key held a moment too long would re-fire the sample
        # at the system repeat rate — over the running music, in a hall.
        shortcut.setAutoRepeat(False)
        shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        shortcut.activated.connect(lambda k=key: self._fire(k))
        self.shortcuts.append(shortcut)

    def _fire(self, key) -> None:
        """The one way a pad sounds. Silent while ✏ is on — a wall being built
        must not go off, whether the pad was clicked or its key was pressed."""
        if not self.edit:
            self.padClicked.emit(key)

    def _seek(self, key, frac: float) -> None:
        """A running pad dragged across: jump it to where the band was let go.
        Behind the same ✏ gate as firing."""
        if not self.edit:
            self.padSeekRequested.emit(key, frac)

    def play_pad(self, key) -> None:
        """A pad fired from outside the wall (📱 the phone remote) — through
        the same gate as a click."""
        self._fire(key)

    def move_pick(self, steps: int) -> None:
        """🎛 The controller's cursor `steps` pads on, over the empty cells
        and into the next or the previous page, which comes on screen. The
        first move shows it on the first pad of the page on screen. Not while
        ✏ is on: a wall being built does not play."""
        if self.edit:
            return
        key = pc.pick_step(self._pages, self._grid, self.page,
                           self.pick_key, steps)
        if key is None:
            return
        self.pick_key = key
        self.pick_moved_at = time.monotonic()
        if key[0] != self.page:
            self.show_page(key[0])
        else:
            self._paint_pick()

    def play_pick(self) -> None:
        """🎛 The push: the pad under the cursor plays, like a tap. Not within
        PICK_GUARD_S of a move: pressed while turning, the knob would fire
        the pad it just slipped onto."""
        if self.pick_key is None or self.pad_at(self.pick_key) is None:
            return
        if time.monotonic() - self.pick_moved_at < PICK_GUARD_S:
            log.info("🎛 Cartwall push ignored\n"
                     "reason: the cursor moved %.0f ms ago",
                     (time.monotonic() - self.pick_moved_at) * 1000)
            return
        self._fire(self.pick_key)

    def _paint_pick(self) -> None:
        """Light the pad under the cursor. A cursor shown once stays on the
        page on screen: a page turned with ◀ ▶, or a pad cleared from under
        it, puts it on that page's first pad."""
        if self.pick_key is not None and (self.pick_key[0] != self.page
                                          or self.pad_at(self.pick_key) is None):
            self.pick_key = next((k for k in pc.filled_keys(self._pages, self._grid)
                                  if k[0] == self.page), None)
        for key, button in self.buttons.items():
            button.set_picked(key == self.pick_key and not self.edit)

    def _on_shortcuts(self) -> None:
        """The pad menu's ⌨ Shortcuts…: the window owns the ⌨ Keys dialog, as
        it holds the desk keys too, and answers with apply_keys()."""
        self.keysRequested.emit()

    def apply_keys(self, pad_keys: dict, slot_keys) -> None:
        """Both layers at once: the slot keys are the wall's, the pad keys are
        each pad's, and only one rebuild happens however many changed."""
        touched = False
        for key, shortcut in pad_keys.items():
            pad = self.pad_at(key)
            if pad is None or pad.shortcut == shortcut:
                continue
            page, row, col = key
            updated = replace(pad, shortcut=shortcut)
            pc.set_pad(self._pages, page, (row, col), updated)
            self.padRefreshed.emit(key, updated)
            touched = True
        keys = pc.clean_slot_keys(slot_keys)
        if keys != self._slot_keys:
            self._slot_keys = keys
            touched = True
        if touched:
            self._rebuild_shortcuts()
            self.changed.emit()

    def set_default_colour(self, colour: str) -> None:
        """The colour of every pad left on Wall default — set in ⚙ Settings
        ▸ 🎛 Cartwall."""
        if colour == self._default_colour:
            return
        self._default_colour = colour
        for button in self.buttons.values():
            button.set_default_colour(colour)
        self.changed.emit()
