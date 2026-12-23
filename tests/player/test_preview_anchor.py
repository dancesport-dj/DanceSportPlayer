#!/usr/bin/env python3
"""The preview overlay has to stay put while the list under it scrolls.

Run:  py -m unittest tests.player.test_preview_anchor -v

A scroll area scrolls by MOVING its viewport's children, and the overlay is one
of them — so a single turn of the wheel over a long library list carried the
mini player off the top edge and it looked like playback had lost its window.
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_anchor_"))

from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QApplication, QMenu, QTableWidget, QTableWidgetItem, QToolButton

from player.widgets import preview_overlay
from player.widgets.player import PreviewOverlay
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


class HeldSeekTest(unittest.TestCase):
    """The seek handle held while the title under it goes: letting go must
    not send the title now playing to the old one's position."""

    def setUp(self):
        self.old, self.new = QMediaPlayer(), QMediaPlayer()
        self.ov = PreviewOverlay(self.old, QAudioOutput())
        self.addCleanup(reap_widget, self.ov)
        self.ov.slider.setRange(0, 200_000)

    def _hold(self):
        self.ov.slider.sliderPressed.emit()
        self.ov.slider.setValue(90_000)

    def _seeks_on_release(self, player) -> list:
        with mock.patch.object(player, "setPosition") as seek:
            self.ov.slider.sliderReleased.emit()
        return [call.args[0] for call in seek.call_args_list]

    def test_a_crossfade_under_the_held_handle_does_not_seek_the_new_deck(self):
        self._hold()
        self.ov.set_player(self.new)
        self.ov.slider.setRange(0, 200_000)
        self.ov.slider.setValue(90_000)
        self.assertEqual(self._seeks_on_release(self.new), [])

    def test_the_next_title_under_the_held_handle_is_not_seeked(self):
        self._hold()
        self.old.sourceChanged.emit(QUrl("file:///next.mp3"))
        self.assertEqual(self._seeks_on_release(self.old), [])

    def test_the_new_decks_next_title_is_noticed_too(self):
        self.ov.set_player(self.new)
        self.ov.slider.setRange(0, 200_000)
        self._hold()
        self.new.sourceChanged.emit(QUrl("file:///next.mp3"))
        self.assertEqual(self._seeks_on_release(self.new), [])

    def test_a_seek_on_the_same_title_still_lands(self):
        self.old.sourceChanged.emit(QUrl("file:///this.mp3"))
        self._hold()
        self.assertEqual(self._seeks_on_release(self.old), [90_000])


class PreviewAnchorTest(unittest.TestCase):

    def setUp(self):
        self.table = QTableWidget(200, 1)
        for r in range(200):
            self.table.setItem(r, 0, QTableWidgetItem(f"row {r}"))
        self.table.resize(400, 200)
        self.table.show()
        self.addCleanup(reap_widget, self.table)
        self.ov = PreviewOverlay(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, self.ov)

    def _scroll(self, value: int):
        self.table.verticalScrollBar().setValue(value)
        app.processEvents()

    def test_it_survives_a_scroll(self):
        self.ov.show_for(self.table, 2, "some song")
        was = self.ov.pos()
        self._scroll(40)
        self.assertEqual(self.ov.pos(), was)

    def test_a_dragged_overlay_keeps_its_new_spot(self):
        """The user's own placement is the one position that outranks the anchor."""
        self.ov.show_for(self.table, 2, "some song")
        self.ov.drag_off = QPoint(10, 5)      # as if the title bar were held
        self.ov.move(20, 60)
        self.ov.drag_off = None
        self.ov.user_pos = self.ov._anchor = self.ov.pos()
        self._scroll(40)
        self.assertEqual(self.ov.pos(), QPoint(20, 60))

    def test_the_next_song_may_place_it_again(self):
        """Anchoring must not freeze the overlay for the rest of the evening —
        the next ▶ places it anew, and THAT spot is the one held from then on."""
        self.ov.show_for(self.table, 8, "some song")
        self._scroll(40)
        self.ov.show_for(self.table, 0, "the next one")
        top = self.ov.pos()
        self.assertEqual(self.ov._anchor, top)
        self._scroll(80)
        self.assertEqual(self.ov.pos(), top)

    def test_the_next_song_is_really_moved_to_its_own_row(self):
        """On an already visible overlay move() delivers its moveEvent at once, which
        put it back at the old anchor: it stayed beside the wrong title (#91)."""
        self.ov.show_for(self.table, 8, "some song")
        first = self.ov.pos()
        self.ov.show_for(self.table, 0, "the next one")
        self.assertNotEqual(self.ov.pos(), first)
        self.assertEqual(self.ov.pos().y(),
                         self.table.rowViewportPosition(0) + self.table.rowHeight(0) + 2)



class _NoPopup(QMenu):
    def exec(self, *_a, **_k):
        return None


class PreviewGearMenuTest(unittest.TestCase):

    def test_the_gear_menu_leaves_no_menu_behind(self):
        """Each ⚙ click built a QMenu owned by the overlay and none was deleted."""
        ov = PreviewOverlay(QMediaPlayer(), QAudioOutput())
        self.addCleanup(reap_widget, ov)
        anchor = QToolButton(ov)
        with mock.patch.object(preview_overlay, "QMenu", _NoPopup):
            for _ in range(3):
                ov._gear_menu(anchor)
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertEqual(ov.findChildren(QMenu), [])


if __name__ == "__main__":
    unittest.main()
