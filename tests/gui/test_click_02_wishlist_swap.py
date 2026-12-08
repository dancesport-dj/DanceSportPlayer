#!/usr/bin/env python3
"""Click-through, chapter 02: swapping two wishlists by their headers.

Run:  py -m unittest tests.gui.test_click_02_wishlist_swap -v

docs/manual-planner/02-planning.md, wishlists: "Drag one wishlist header
onto another to swap them." Pressed and moved on a real MainWindow; the drop
is handed to the other header's dropEvent at the spot a real QDrag would
release it, as monkey_support.drag_rows does: QApplication.sendEvent does not
deliver a QDropEvent outside a running drag.
"""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, Qt
from PySide6.QtGui import QDrag, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

# First: it points the app's state files at a temp folder before any app
# module is imported.
from tests.gui.monkey_support import ClickThrough, DropFrom, Operator

LEFT = Qt.MouseButton.LeftButton


class WishlistSwapClickTest(ClickThrough):
    """Drag one ⭐ wishlist header onto another."""

    def two_wishlists(self, op: Operator):
        """⭐ two wishlists, one title parked in each from a fresh draw, named
        and filed under an .m3u of their own; returns them."""
        self.generate(rounds="1")
        op.pick("2 wishlists")
        self.click(self.button("Pick the wishlist area"))
        deck = self.win._deckset.table
        first, second = self.win._deckset.wishlists[:2]
        for wish, name in ((first, "Spare Latin"), (second, "Spare Standard")):
            self.drag(deck, self.song_rows()[0], wish)
            self.win.set_deck_name(wish, name)
            wish.m3u_path = self.out / f"{name}.m3u"
        return first, second

    def header(self, wish):
        return self.win.deck(wish).header

    def press_and_move(self, wish, by: int):
        """Left press on `wish`'s header, then a move `by` pixels right with
        the button held."""
        header = self.header(wish)
        start = header.rect().center()
        QTest.mousePress(header, LEFT, Qt.KeyboardModifier.NoModifier, start)
        to = QPointF(start + QPoint(by, 0))
        move = QMouseEvent(QEvent.Type.MouseMove, to, header.mapToGlobal(to),
                           Qt.MouseButton.NoButton, LEFT, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(header, move)
        QTest.mouseRelease(header, LEFT, Qt.KeyboardModifier.NoModifier, start + QPoint(by, 0))
        QTest.qWait(5)

    def drag_header(self, src, dst):
        """Drag `src`'s header past the drag distance and drop it on `dst`'s."""
        target = self.header(dst)

        def release(drag, *_a, **_kw):
            drop = DropFrom(QPointF(target.rect().center()), drag.mimeData(), drag.source())
            target.dropEvent(drop)
            return Qt.DropAction.MoveAction
        with mock.patch.object(QDrag, "exec", release):
            self.press_and_move(src, QApplication.startDragDistance() + 10)

    def drop_on(self, wish, mime: QMimeData):
        target = self.header(wish)
        drop = DropFrom(QPointF(target.rect().center()), mime, target)
        target.dropEvent(drop)
        return drop

    def state(self, wish) -> tuple:
        return self.titles(wish), self.win.deck(wish).name, wish.m3u_path

    # ===== Acceptance criteria =====

    def test_dragging_one_header_onto_the_other_swaps_the_two_wishlists(self):
        with self.clicking() as op:
            first, second = self.two_wishlists(op)
            before = self.state(first), self.state(second)
            self.drag_header(first, second)
            self.assertEqual((self.state(second), self.state(first)), before)

    # ===== Core behavior =====

    def test_a_swap_says_which_two_traded_places(self):
        with self.clicking() as op:
            first, second = self.two_wishlists(op)
            self.drag_header(first, second)
            self.assertEqual(self.win.statusBar().currentMessage(),
                             "⭐ Swapped Spare Latin ⇄ Spare Standard")

    def test_a_click_without_a_move_starts_no_drag(self):
        with self.clicking() as op:
            first, second = self.two_wishlists(op)
            before = self.state(first), self.state(second)
            with mock.patch.object(QDrag, "exec") as exec_:
                self.press_and_move(first, QApplication.startDragDistance() - 2)
            exec_.assert_not_called()
            self.assertEqual((self.state(first), self.state(second)), before)

    # ===== Coverage and null checks =====

    def test_a_header_dropped_on_itself_changes_nothing(self):
        with self.clicking() as op:
            first, second = self.two_wishlists(op)
            before = self.state(first), self.state(second)
            self.drag_header(first, first)
            self.assertEqual((self.state(first), self.state(second)), before)

    def test_a_foreign_drop_is_refused(self):
        with self.clicking() as op:
            first, second = self.two_wishlists(op)
            before = self.state(first), self.state(second)
            mime = QMimeData()
            mime.setText(str(Path("Song.mp3")))
            drop = self.drop_on(second, mime)
            self.assertFalse(drop.isAccepted())
            self.assertEqual((self.state(first), self.state(second)), before)

    def test_a_garbled_index_is_refused(self):
        with self.clicking() as op:
            first, second = self.two_wishlists(op)
            before = self.state(first), self.state(second)
            for garbled in (b"x", b"9"):
                with self.subTest(index=garbled):
                    mime = QMimeData()
                    mime.setData(self.win.WISH_REORDER_MIME, garbled)
                    drop = self.drop_on(second, mime)
                    self.assertFalse(drop.isAccepted())
                    self.assertEqual((self.state(first), self.state(second)), before)


if __name__ == "__main__":
    unittest.main()
