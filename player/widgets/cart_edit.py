"""✏ Editing the cartwall's pads: the multi-select, assigning a file, the
colour, a drop or a move to another page, clearing, and the pad dialog.

Mixin of CartwallWidget, split off player/widgets/cartwall.py, which keeps
the wall's build, its pages on screen, the file check and the pad states.
"""
import logging
from dataclasses import replace
from typing import TYPE_CHECKING

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QDialog

from planner import i18n
from planner.playing import cartwall as pc
from player.dialogs.cart_pad_dialog import CartPadDialog
from player.widgets.cart_pad import CartPadButton
from shared import ask

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget as WidgetHost
else:
    WidgetHost = object

log = logging.getLogger("dancesport.gui.cartwall")


class CartPadEditMixin(WidgetHost):
    """✏ What an edit does to the selected pads."""

    # kept by CartwallWidget
    _grid: pc.Grid
    _pages: list[pc.Page]
    page: int
    _fade_ms: int
    cross_ms: int
    bg_pauses: bool
    bg_volume: float
    _slot_keys: tuple[str, ...]
    _missing: set
    live: set
    held: set
    selected: set
    run: tuple[tuple[int, int, int], int] | None
    buttons: dict[tuple[int, int, int], CartPadButton]

    if TYPE_CHECKING:
        changed = Signal()
        padCleared = Signal()
        padRefreshed = Signal()
        padsMoved = Signal()
        previewFire = Signal()
        previewVolume = Signal()

        def _follow_pads(self, before: list[pc.Page]) -> dict: ...
        def _page_name(self, index: int) -> str: ...
        def _paint_lamps(self) -> None: ...
        def _rebuild(self) -> None: ...
        def end_queue_run(self) -> None: ...
        def pad_at(self, key) -> pc.CartPad | None: ...
        def refresh_missing(self, fresh: bool = False) -> None: ...

    # ── multi-select (✏ only) ────────────────────────────────────────────────
    def _on_select(self, key, add: bool) -> None:
        if add:
            self.selected ^= {key}     # Ctrl-click a selected pad to drop it
        else:
            self.selected = {key}
        self._paint_selection()

    def _paint_selection(self) -> None:
        count = len(self.selected)
        for key, button in self.buttons.items():
            button.set_selected(key in self.selected, count)

    def selection(self) -> set:
        return set(self.selected)

    def _scope(self, key) -> list[tuple[int, int, int]]:
        """Which pads an edit hits: the whole selection when the pad that was
        right-clicked belongs to it, otherwise just that one."""
        if key in self.selected and len(self.selected) > 1:
            return [k for k in sorted(self.selected) if self.pad_at(k) is not None]
        return [key]

    # ── pad edits ────────────────────────────────────────────────────────────
    def _on_assigned(self, key, paths: list[str]) -> None:
        """One file replaces the pad you aimed at; a whole library selection puts
        the first one there and fills the free slots after it."""
        page, row, col = key
        # The pad it replaces stops: left sounding, its sample would play on
        # under the new one, and the next tap would stop it instead of firing.
        if self.pad_at(key) is not None:
            self._vacate(key)
        filled = pc.fill_pads(self._pages, page, (row, col), list(paths), self._grid)
        self._rebuild()      # a multi-drop can spill onto pages that did not exist
        self.refresh_missing()
        self.changed.emit()
        if len(filled) > 1:
            log.info("🎛 Cartwall filled from a multi-select\n"
                     "dropped: %d\n"
                     "placed: %d", len(paths), len(filled))
        if len(filled) < len(paths):
            ask.inform(
                self, "Cartwall",
                i18n.t("The wall is full: %d of %d tracks were placed.\n"
                       "Clear some pads or pick a bigger layout for the rest.")
                % (len(filled), len(paths)))

    def _on_colour(self, key, colour: str) -> None:
        touched = False
        for target in self._scope(key):
            pad = self.pad_at(target)
            if pad is None or pad.colour == colour:
                continue
            pad.colour = colour
            button = self.buttons.get(target)
            if button is not None:
                button.set_pad(pad,
                               missing=(target[0], target[1:]) in self._missing)
            touched = True
        if touched:
            self.changed.emit()

    def _on_pad_dropped(self, src_key, dst_key) -> None:
        if self.pad_at(src_key) is None:
            return
        src_page, *src_cell = src_key
        page, row, col = dst_key
        before = [pc.Page(p.name, dict(p.pads)) for p in self._pages]
        pc.move_pad(self._pages, src_page, tuple(src_cell), page, (row, col))
        # Both pads of a swap changed cell: the voice, the lamp and the
        # selection go with the pad, not with the cell it left.
        moved = self._follow_pads(before)
        self.selected = {moved.get(k, k) for k in self.selected}
        self._paint_selection()
        self.refresh_missing()
        self._paint_lamps()
        if moved:
            self.padsMoved.emit(moved)
        self.changed.emit()

    def _on_move_to_page(self, key, dst: int) -> None:
        """📄 The pad — or the selection it belongs to — onto another page:
        the same cell there where it is free, else the first free one."""
        scope = [k for k in self._scope(key) if k[0] != dst]
        before = [pc.Page(p.name, dict(p.pads)) for p in self._pages]
        pc.move_to_page(self._pages, [(p, (r, c)) for p, r, c in scope], dst,
                        self._grid)
        moved = self._follow_pads(before)   # a sounding pad stays lit there
        self.selected -= set(moved)
        self._paint_selection()
        self.refresh_missing()
        self._paint_lamps()
        if moved:
            self.padsMoved.emit(moved)
            self.changed.emit()
        log.info("🎛 Cartwall pads moved to another page\n"
                 "page: %d\n"
                 "moved: %d of %d", dst + 1, len(moved), len(scope))
        if len(moved) < len(scope):
            ask.inform(
                self, "Cartwall",
                i18n.t("“%s” is full: %d of %d pads were moved.")
                % (self._page_name(dst), len(moved), len(scope)))

    def _vacate(self, key) -> None:
        """The pad on `key` leaves its cell: its voice stops and its lamp goes
        out, so whatever lands there next starts dark and fires on a tap. The
        ▶ queue's run goes with its pad: nothing would hand it on."""
        if self.run is not None and self.run[0] == key:
            self.end_queue_run()
        self.live.discard(key)
        self.held.discard(key)
        self.padCleared.emit(key)

    def _on_clear(self, key, only: bool = False) -> None:
        for page, row, col in ([key] if only else self._scope(key)):
            pc.clear_pad(self._pages, page, (row, col))
            self.selected.discard((page, row, col))
            # Its voice goes with it: a pad assigned to the cell later must not
            # come up lit with nothing playing.
            self._vacate((page, row, col))
        self._paint_selection()
        self.refresh_missing()
        self.changed.emit()

    def _on_edit(self, key) -> None:
        pad = self.pad_at(key)
        if pad is None:
            return
        page, row, col = key
        scope = self._scope(key)
        others = [p for k in scope if k != key and (p := self.pad_at(k)) is not None]
        dlg = CartPadDialog(pad, self,
                            slot_key=pc.slot_key(self._grid, (row, col),
                                                 self._slot_keys),
                            others=others, wall_fade_ms=self._fade_ms,
                            wall_cross_ms=self.cross_ms,
                            background_pauses=self.bg_pauses,
                            background_volume=self.bg_volume)
        dlg.previewVolume.connect(
            lambda vol, k=key: self.previewVolume.emit(k, vol))
        dlg.previewFire.connect(
            lambda on, k=key: self.previewFire.emit(k, on))
        try:
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
        finally:
            # Whatever the dialog did to the live level, the pad's own trim wins
            # again the moment it closes.
            self.previewVolume.emit(key, pad.volume)
        if self.pad_at(key) is not pad:
            return      # the wall changed under the open dialog (#131)
        # The dialog knows nothing of the ▶ queue: the pad keeps its place in it.
        updated = replace(dlg.pad(), queue=pad.queue)
        pc.set_pad(self._pages, page, (row, col), updated)
        self.padRefreshed.emit(key, updated)
        # The rest of the selection takes what the dialog SET: the shared
        # fields it does not leave on "keep" (CartPadDialog.batch). Ticking 🔁
        # or 🎶 unticks both 🔈 there, so that reaches every pad too (4.A).
        shared = dlg.batch()
        for target in scope:
            if target == key:
                continue
            other = self.pad_at(target)
            if other is None:
                continue
            for field, value in shared.items():
                setattr(other, field, value)
            if other.background:
                # 🔈 is greyed out on a bed: it cannot pull anything down.
                other.duck = other.duck_pads = False
            self.padRefreshed.emit(target, other)
        self.refresh_missing()      # re-labels the pads and re-binds the keys
        self.changed.emit()
