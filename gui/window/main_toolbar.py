"""The toolbar's compaction: its buttons drop their text, then show icons only, as the window narrows.

Extracted from dancesport_gui.py as a MainWindow mixin."""

from typing import TYPE_CHECKING

from planner import i18n
from shared.appearance.icons import counted_emoji

if TYPE_CHECKING:
    from gui.window.hosts import MainWindowHost
else:
    MainWindowHost = object

# The squares in the row that never shrink: ⯇, 📝 and ❔.
FIXED_SQUARES = 3
SQUARE_WIDTH = 24
GAP = 4


def fixed_width(shrinking_buttons: int) -> int:
    """What the row needs besides its shrinking buttons: the squares and every gap."""
    return GAP * (shrinking_buttons + FIXED_SQUARES - 1) + SQUARE_WIDTH * FIXED_SQUARES


class ToolbarMixin(MainWindowHost):
    """The toolbar's compaction: its buttons drop their text, then show icons only, as the window narrows."""

    def _register_toolbar_btn(self, btn):
        """Remember the full label + leading icon of a toolbar button that shrinks
        to an icon-only square when the toolbar gets too narrow."""
        full = btn.text()
        btn.setProperty("fullText", full)
        btn.setAccessibleName(full)   # its icon alone says nothing
        btn.setProperty("iconText", self._toolbar_icon_text(btn, full))
        if not btn.toolTip():
            btn.setToolTip(full)

    @staticmethod
    def _toolbar_icon_text(btn, full: str) -> str:
        """What a toolbar button shrinks to: its leading emoji — or, for a button
        wearing a painted icon, the bare count it carries ('countText'), so the
        number stays readable as text and not only as the badge. A button that
        pinned its own square ('iconTextFixed') keeps it through any relabel."""
        fixed = btn.property("iconTextFixed")
        if fixed:
            return fixed
        if not btn.icon().isNull():
            return btn.property("countText") or ""
        return full.split("  ", 1)[0].strip() or full

    def _set_toolbar_btn_text(self, btn, full):
        """Change a toolbar button's caption (e.g. '⧉  2 playlists') while
        honouring the current compaction level — a plain setText would blow an
        icon-only button back up to (clipped) full text.

        A button whose click opens a pick list ('pickList') says so with a ▾,
        added after the lookup so the caption is still found in the catalog."""
        if btn.property("pickList"):
            full = i18n.t(full) + "  ▾"
        btn.setProperty("fullText", full)
        btn.setAccessibleName(full)
        btn.setProperty("iconText", self._toolbar_icon_text(btn, full))
        iconized = (self.toolbar_compact >= 2
                    or (self.toolbar_compact == 1 and btn in self.toolbar_icon_btns))
        btn.setText(btn.property("iconText") if iconized else full)
        self._paint_count_icon(btn, iconized)

    @staticmethod
    def _paint_count_icon(btn, iconized: bool):
        """The badge on a cycle button, but only once its caption is gone: with
        '2 wishlists' still written on the button the number is already said."""
        ch = btn.property("countEmoji")
        if ch:
            btn.setIcon(counted_emoji(
                ch, btn.property("countText") if iconized else None, 16))

    def _toolbar_icon_width(self, btn) -> int:
        return max(30, btn.fontMetrics().horizontalAdvance(
            btn.property("iconText")) + 12)

    def _apply_toolbar_compact(self, level: int):
        """0 = full labels, 1 = view buttons icon-only, 2 = everything icon-only."""
        if level == self.toolbar_compact:
            return
        self.toolbar_compact = level
        for b in self.toolbar_btns:
            iconized = level >= 2 or (level == 1 and b in self.toolbar_icon_btns)
            self._paint_count_icon(b, iconized)
            if iconized:
                b.setText(b.property("iconText"))
                b.setFixedWidth(self._toolbar_icon_width(b))
            else:
                b.setText(b.property("fullText"))
                b.setMinimumWidth(0)
                b.setMaximumWidth(16777215)

    def _update_toolbar_compact(self):
        """Pick the compaction stage the toolbar's CURRENT width allows.

        Driven from the bar's own resize as well as the window's: the row sits
        in the right pane of the splitter, so folding the config panel away or
        dragging the divider changes its width while the window never moves.
        """
        bar = getattr(self, "toolbar_widget", None)
        if bar is None:
            return
        # Measure the natural (all full-label) widths only while fully expanded,
        # then pick the deepest compaction stage the row still fits. The stored
        # widths stay stable in compact mode so the threshold doesn't flip-flop.
        if self.toolbar_compact == 0:
            # Only what is on screen: an app mode that hides half the actions
            # (see _apply_app_mode) must not keep demanding their width and
            # compact a row that fits comfortably.
            vis = [b for b in self.toolbar_btns if not b.isHidden()]
            extras = fixed_width(len(vis))
            full = {b: b.sizeHint().width() for b in vis}
            icon = {b: self._toolbar_icon_width(b) for b in vis}
            self.toolbar_full_width = sum(full.values()) + extras
            self.toolbar_l1_width = (
                self.toolbar_full_width
                + sum(icon[b] - full[b] for b in self.toolbar_icon_btns
                      if b in full))
            self.toolbar_l2_width = sum(icon.values()) + extras
        w = bar.width()
        if w >= self.toolbar_full_width:
            level = 0
        elif w >= self.toolbar_l1_width:
            level = 1
        else:
            level = 2
        self._apply_toolbar_compact(level)
        # The stored widths can be too small (measured before the platform's
        # font was in place): what the buttons ask for NOW decides too, so no
        # label is ever left cut short where icons would have fitted.
        while level < 2 and self._toolbar_needed_width() > w:
            level += 1
            self._apply_toolbar_compact(level)

    def _toolbar_needed_width(self) -> int:
        """What the visible toolbar buttons take at the current level."""
        vis = [b for b in self.toolbar_btns if not b.isHidden()]
        return sum(max(b.minimumWidth(), min(b.sizeHint().width(), b.maximumWidth()))
                   for b in vis) + fixed_width(len(vis))
