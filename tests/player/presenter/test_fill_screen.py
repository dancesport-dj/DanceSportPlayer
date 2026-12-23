"""🖥 The presenter fills its monitor without macOS's native full screen.

Run:  py -m unittest tests.player.presenter.test_fill_screen -v

A Mac with the menu bar set to stay visible in full screen showed the menu
bar and the title bar over the presenter. On a Mac the screen is a frameless
window as large as its monitor, above the menu bar; elsewhere Qt's full
screen. The Mac path runs here with `MAC` patched and the window level
recorded instead of sent to the Objective-C runtime.
"""
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRect, Qt
from PySide6.QtWidgets import QApplication, QWidget

from player.presenter import fill_screen
from tests.qt_test_support import reap_widget


class FillScreenTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.owner = QWidget()
        self.addCleanup(reap_widget, self.owner)
        self.win = QWidget(self.owner, Qt.WindowType.Window)
        self.levels = []
        self.set_level = fill_screen._set_level
        level = mock.patch.object(fill_screen, "_set_level",
                                  lambda w, n: self.levels.append(n))
        level.start()
        self.addCleanup(level.stop)

    def _on_a_mac(self):
        patch = mock.patch.object(fill_screen, "MAC", True)
        patch.start()
        self.addCleanup(patch.stop)

    def _frameless(self):
        return bool(self.win.windowFlags() & Qt.WindowType.FramelessWindowHint)

    # ===== Acceptance criteria =====

    def test_a_mac_fills_the_monitor_frameless_above_the_menu_bar(self):
        self._on_a_mac()
        area = self.win.screen().geometry()
        fill_screen.enter(self.win, area)
        self.assertFalse(self.win.isFullScreen())   # no native full screen
        self.assertTrue(self._frameless())
        self.assertEqual(self.win.geometry(), area)
        self.assertEqual(self.levels, [fill_screen.OVER_MENU_BAR])
        self.assertTrue(fill_screen.is_full(self.win))

    def test_a_mac_window_goes_back_framed_at_the_normal_level(self):
        self._on_a_mac()
        fill_screen.enter(self.win)
        fill_screen.leave(self.win)
        self.assertFalse(self._frameless())
        self.assertFalse(fill_screen.is_full(self.win))
        self.assertEqual(self.levels[-1], fill_screen.NORMAL_LEVEL)
        self.assertLess(self.win.width(), self.win.screen().geometry().width())

    # ===== Core behavior =====

    def test_double_click_toggles_on_a_mac(self):
        self._on_a_mac()
        fill_screen.toggle(self.win)
        self.assertTrue(fill_screen.is_full(self.win))
        fill_screen.toggle(self.win)
        self.assertFalse(fill_screen.is_full(self.win))

    def test_a_new_frame_leaves_the_screen_untied_from_its_owner(self):
        """A changed window flag makes the native window anew; tied to the
        owner again, a window-modal ⚙ Settings would block the screen."""
        self._on_a_mac()
        fill_screen.enter(self.win)
        fill_screen.leave(self.win)
        self.assertIsNone(self.win.windowHandle().transientParent())

    def test_a_new_frame_leaves_the_owners_parts_without_native_windows(self):
        self._on_a_mac()
        part = QWidget(self.owner)
        fill_screen.enter(self.win)
        fill_screen.leave(self.win)
        self.assertFalse(part.testAttribute(Qt.WidgetAttribute.WA_NativeWindow))

    def test_a_monitor_change_on_a_mac_takes_the_given_area(self):
        self._on_a_mac()
        fill_screen.enter(self.win)
        moved = QRect(self.win.screen().geometry())
        moved.setWidth(moved.width() - 100)
        fill_screen.enter(self.win, moved)
        self.assertEqual(self.win.geometry(), moved)

    def test_without_the_macs_own_display_no_level_is_sent(self):
        """Only Qt's cocoa plugin gives a window an NSView. Under offscreen
        winId() is a plain number: sent to the Objective-C runtime it crashed
        the Mac test runs."""
        with mock.patch.object(fill_screen.ctypes.cdll, "LoadLibrary") as load:
            self.set_level(self.win, fill_screen.OVER_MENU_BAR)
        load.assert_not_called()

    # ===== Coverage: Windows and Linux =====

    def test_elsewhere_qts_full_screen_and_no_level(self):
        with mock.patch.object(fill_screen, "MAC", False):
            fill_screen.enter(self.win)
            self.assertTrue(self.win.isFullScreen())
            self.assertTrue(fill_screen.is_full(self.win))
            fill_screen.toggle(self.win)
            self.assertFalse(self.win.isFullScreen())
        self.assertEqual(self.levels, [])
        self.assertFalse(self._frameless())


if __name__ == "__main__":
    unittest.main()
