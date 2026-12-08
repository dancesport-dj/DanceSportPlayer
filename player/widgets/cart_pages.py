"""📄 The cartwall's pages: adding, removing and renaming one, the grid size,
packing a page's pads together, and the wall's export and import.

Mixin of CartwallWidget, split off player/widgets/cartwall.py, which keeps
the wall's build, its pages on screen, the file check and the pad states.
"""
import logging
from typing import TYPE_CHECKING

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QComboBox, QInputDialog, QLineEdit

from planner import i18n
from planner.playing import cartwall as pc
from shared import ask

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget as WidgetHost
else:
    WidgetHost = object

log = logging.getLogger("dancesport.gui.cartwall")

REVEAL_BLINKS = 3  # 🎶 a pad that started off-screen blinks this often
REVEAL_MS = 250  # …this long on, this long off


class CartPagesMixin(WidgetHost):
    """📄 Pages, grid size, and the wall in and out of a file."""

    # kept by CartwallWidget
    _grid: pc.Grid
    _pages: list[pc.Page]
    page: int
    run: tuple[tuple[int, int, int], int] | None
    selected: set
    _default_colour: str
    _fade_ms: int
    _slot_keys: tuple[str, ...]
    edit: bool
    live: set
    held: set
    size_box: QComboBox
    buttons: dict
    reveal_timer: QTimer
    reveal_key: tuple[int, int, int] | None
    reveal_left: int

    if TYPE_CHECKING:
        changed = Signal()
        padsMoved = Signal()
        stopAll = Signal()

        def _follow_pads(self, before: list[pc.Page]) -> dict: ...
        def _rebuild(self) -> None: ...
        def _turn_page(self) -> None: ...
        def _vacate(self, key) -> None: ...
        def end_queue_run(self) -> None: ...
        def set_wall(self, grid, pages: list[pc.Page], page: int = 0,
                     default_colour: str = ..., fade_ms: int = ...,
                     slot_keys=None) -> None: ...

    def _add_page(self) -> None:
        """➕, ✏ only: one more page of pads, and jump straight to it — you
        pressed it because you have something to put there."""
        if len(self._pages) >= pc.MAX_PAGES:
            return
        self._pages.append(pc.blank_page())
        self.page = len(self._pages) - 1
        self._rebuild()
        self.changed.emit()

    def _on_size_picked(self, index: int) -> None:
        if not 0 <= index < len(pc.GRID_SIZES):
            return
        grid = pc.GRID_SIZES[index]
        if grid == self._grid:
            return
        pages, moved = pc.resize_grid(self._pages, grid)
        if len(pages) > pc.FILE_PAGE_CAP:
            # cartwall.json is read back up to this many pages — the pads past
            # them would be gone on the next start.
            self.size_box.setCurrentIndex(
                pc.GRID_SIZES.index(self._grid)
                if self._grid in pc.GRID_SIZES else -1)
            ask.inform(
                self, "Cartwall",
                i18n.t("%d pads need %d pages at %d × %d; the wall keeps at most "
                       "%d.\nClear some pads or pick a bigger layout.")
                % (pc.pad_count(self._pages), len(pages), grid[0], grid[1], pc.FILE_PAGE_CAP))
            return
        before = self._pages
        self._pages = pages
        self._grid = grid
        self.page = min(self.page, len(self._pages) - 1)
        keys = self._follow_pads(before)
        self.selected = {keys.get(k, k) for k in self.selected}   # #128
        self._rebuild()
        if keys:
            self.padsMoved.emit(keys)
        if moved:
            log.info("🎛 Cartwall grid changed\n"
                     "size: %d × %d\n"
                     "pads relocated: %d", grid[0], grid[1], moved)
        self.changed.emit()

    def _remove_page(self) -> None:
        """➖, ✏ only: drop the page you are on.

        The last page never goes — a page-less wall is not a state the grid, the
        nav or cartwall.json can describe. A page that still holds pads asks
        first: there is no undo on the wall, and those pads were set up for a
        tournament.
        """
        if len(self._pages) <= 1:
            return
        page = self._pages[self.page]
        if page.pads:
            name = page.name or i18n.t("page %d") % (self.page + 1)
            if not ask.confirm(self, "Remove page",
                    i18n.t("Remove %s and the %d pads on it?\n"
                           "The sample files are left alone — only the pads go.")
                    % (name, len(page.pads))):
                return
        before = list(self._pages)
        gone = [(self.page, row, col) for (row, col) in page.pads]
        self._pages.pop(self.page)
        self.page = min(self.page, len(self._pages) - 1)
        self.selected.clear()
        # The removed pads' own voices stop, or their cell lights for whichever
        # pad moves up into it (#126).
        if self.run is not None and self.run[0] in gone:
            self.run = None
        for key in gone:
            self._vacate(key)
        # The later pages moved up one: their voices and lamps go with them (#126).
        moved = self._follow_pads(before)
        self._rebuild()
        if moved:
            self.padsMoved.emit(moved)
        log.info("🎛 Cartwall page removed\n"
                 "pages left: %d\n"
                 "pads left: %d", len(self._pages), pc.pad_count(self._pages))
        self.changed.emit()

    def _rename_page(self) -> None:
        """'Page 1' says nothing on a wall that has a fanfare page and a
        ceremony page. The name is already in the model — this puts it there."""
        if not self.edit:      # the double-click is wired while ✏ is locked too
            return
        page = self._pages[self.page]
        name, ok = QInputDialog.getText(
            self, "Rename page", "Page name:", QLineEdit.EchoMode.Normal,
            page.name)
        if not ok:
            return
        page.name = name.strip()[:pc.LABEL_MAX]
        self._rebuild()
        self.changed.emit()

    def _pack_one_page(self) -> None:
        """Collapse the wall onto page 1. A wall you never have to page through
        mid-heat is worth more than the tidy grouping that spread it in the first
        place — but only the user gets to decide that, hence the menu entry."""
        moved = pc.pad_count(self._pages[1:])
        pages, ok = pc.pack_one_page(self._pages, self._grid)
        if not ok:
            ask.inform(
                self, "Cartwall",
                i18n.t("%d pads do not fit one %d × %d page.\nPick a bigger layout first.")
                % (pc.pad_count(self._pages), self._grid[0], self._grid[1]))
            return
        if not moved and len(self._pages) == 1:
            return
        self.selected.clear()
        before = self._pages
        self._pages = pages
        keys = self._follow_pads(before)
        self.page = 0
        self._rebuild()
        if keys:
            self.padsMoved.emit(keys)
        log.info("🎛 Cartwall packed onto one page\n"
                 "pads moved: %d\n"
                 "pads total: %d", moved, pc.pad_count(pages))
        self.changed.emit()

    # ── carrying a wall between machines ─────────────────────────────────────
    def _export_wall(self) -> None:
        path = ask.save_file(
            self, "Export cartwall", f"cartwall{pc.WALL_SUFFIX}",
            "Cartwall (*.json)")
        if not path:
            return
        doc = pc.dump_doc(self._grid, self._pages, self.page,
                          self._default_colour, self._fade_ms, self._slot_keys)
        try:
            pc.write_wall(path, doc)
        except OSError as exc:
            log.warning("🎛 Cartwall export failed\n"
                        "path: %s\n"
                        "error: %s", path, exc)
            ask.warn(self, "Export cartwall",
                     i18n.t("Could not write the wall:\n%s") % exc)
            return
        log.info("🎛 Cartwall exported\n"
                 "path: %s\n"
                 "pads: %d", path, pc.pad_count(self._pages))
        # The pads are NOT copied along: a wall is a list of paths, and a stick
        # that holds the samples too is the 🧳 venue bundle's job, not this one.
        ask.inform(
            self, "Export cartwall",
            i18n.t("%d pads written to\n%s\n\nThe sample files themselves are not "
                   "copied — the wall stores their paths.") % (pc.pad_count(self._pages), path))

    def _import_wall(self) -> None:
        path = ask.open_file(
            self, "Import cartwall", "", "Cartwall (*.json)")
        if not path:
            return
        doc = pc.read_wall(path)
        if not doc.ok:
            log.warning("🎛 Cartwall import refused\n"
                        "path: %s\n"
                        "reason: not a wall this build understands", path)
            ask.warn(
                self, "Import cartwall",
                "That file is not a cartwall this version can read.")
            return
        # It replaces the wall wholesale, so it has to be asked for — the current
        # wall is only in cartwall.json, and the import overwrites that too.
        if not ask.confirm(self, "Import cartwall",
                i18n.t("Replace the current wall with %d pads from\n%s?")
                % (pc.pad_count(doc.pages), path)):
            return
        # The old wall's pads are silenced first: one left sounding would sit
        # under whatever pad the import puts on its cell, and that pad's tap
        # would stop it instead of firing. A queue run's next key is gone too.
        self.end_queue_run()
        if self.live:
            self.stopAll.emit()
        self.selected.clear()
        self.held.clear()
        self.set_wall(doc.grid, doc.pages, doc.page, doc.colour, doc.fade_ms,
                      doc.slot_keys)
        self.changed.emit()         # the import IS the edit that saves it
        log.info("🎛 Cartwall imported\n"
                 "path: %s\n"
                 "grid: %d × %d\n"
                 "pads: %d", path, doc.grid[0], doc.grid[1],
                 pc.pad_count(doc.pages))

    def step_page(self, delta: int) -> None:
        """Turn the page. It never CREATES one — ➕ does that, and only in ✏
        mode. A nav that makes a page whenever you overshoot is how a wall grows
        pages nobody asked for."""
        self.show_page(self.page + delta)

    def show_page(self, index: int) -> None:
        """📄 Page `index` (0 for the first) on screen, from a page key; a
        page the wall does not have leaves it where it is."""
        if not 0 <= index < len(self._pages):
            return
        # The turn re-keys the pad widgets: end the blink while its key
        # still finds the lit one.
        self._end_reveal()
        self.page = index
        self._turn_page()
        # The page you are on is part of the saved wall (dump_doc writes it), so
        # a plain page turn has to be written too — otherwise the app reopens on
        # whichever page happened to be up at the last pad edit.
        self.changed.emit()

    def reveal(self, key) -> None:
        """🎶 A pad started by itself on a page not shown: turn there and blink
        its frame. Marcel: "If a background track is triggered to play and not
        visible move the Cartwall to this page and make it visible by a short
        blinking frame". A pad on the page shown is in sight already."""
        if key[0] == self.page or not 0 <= key[0] < len(self._pages):
            return
        self._end_reveal()
        self.page = key[0]
        self._turn_page()
        self.changed.emit()     # the page on screen is saved, see step_page
        self.reveal_key = key
        self.reveal_left = REVEAL_BLINKS * 2 - 1
        self._flash(True)
        self.reveal_timer.start()

    def _reveal_tick(self) -> None:
        if self.reveal_key is None:
            return
        self.reveal_left -= 1
        if self.reveal_left <= 0:
            self._end_reveal()
            return
        self._flash(self.reveal_left % 2 == 1)   # off first, then on again

    def _end_reveal(self) -> None:
        self.reveal_timer.stop()
        self._flash(False)
        self.reveal_key = None

    def _flash(self, on: bool) -> None:
        button = self.buttons.get(self.reveal_key)
        if button is not None:
            button.set_flash(on)
