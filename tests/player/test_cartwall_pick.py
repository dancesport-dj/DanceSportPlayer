"""🎛 The controller's cartwall cursor: an endless knob (or two buttons) walks
the pads, the knob's push plays the one under the cursor.

A request from the desk: "scroll through the titles of the cartwall with an
endless knob and start the title by pressing it" — one knob instead of a
button per pad. Decided with Marcel 2026-11-27: past a page's last pad the
cursor goes on to the next page, empty cells are stepped over, a page turned
another way puts it on that page's first pad, and a push right after a turn
is ignored, so a knob pressed while it still turns fires nothing.
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_cartpick_"))

from PySide6.QtWidgets import QApplication

from planner.playing import cartwall as pc
from player.widgets import cart_pad
from player.widgets import cartwall as gc
from player.window.main_controller import ControllerMixin
from tests.qt_test_support import reap_widget

_app = QApplication.instance() or QApplication(sys.argv)
_GRID = (2, 2)


def _page(*cells):
    return pc.Page(pads={c: pc.CartPad(path=f"{c[0]}_{c[1]}.mp3") for c in cells})


class _Clock:
    """time.monotonic for the wall, moved by hand: the guard is about time,
    and a test that sleeps through it is a slow and flaky one."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class _PickCase(unittest.TestCase):

    def setUp(self):
        self.w = gc.CartwallWidget()
        self.addCleanup(reap_widget, self.w)
        self.w.set_wall(_GRID, [_page((0, 0), (1, 1)), _page((0, 1))])
        self.fired = []
        self.w.padClicked.connect(self.fired.append)
        self.clock = _Clock()
        patcher = mock.patch.object(gc.time, "monotonic", self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _later(self):
        self.clock.now += gc.PICK_GUARD_S + 0.01

    def _lit(self):
        return [k for k, b in self.w.buttons.items() if b.picked]


class CartwallPickTest(_PickCase):

    # ===== Acceptance criteria =====

    def test_turning_the_page_mid_blink_leaves_no_frame_behind(self):
        self.w.move_pick(1)
        self.w.reveal((1, 0, 1))        # 🎶 a pad on page 2 blinks
        self.w.move_pick(-1)            # the knob goes back to page 1
        self.assertEqual(self.w.current_page(), 0)
        self.assertEqual([k for k, b in self.w.buttons.items() if b.flashing], [])
        self.assertFalse(self.w.reveal_timer.isActive())

    def test_a_turn_moves_the_cursor_and_the_push_plays_that_pad(self):
        self.w.move_pick(1)
        self.assertEqual(self._lit(), [(0, 0, 0)])
        self.w.move_pick(1)
        self.assertEqual(self._lit(), [(0, 1, 1)])     # the empty cells skipped
        self._later()
        self.w.play_pick()
        self.assertEqual(self.fired, [(0, 1, 1)])

    def test_past_the_last_pad_the_next_page_comes_on_screen(self):
        self.w.move_pick(1)
        self.w.move_pick(1)
        self.w.move_pick(1)
        self.assertEqual(self.w.current_page(), 1)
        self.assertEqual(self._lit(), [(1, 0, 1)])
        self.w.move_pick(-1)
        self.assertEqual(self.w.current_page(), 0)
        self.assertEqual(self._lit(), [(0, 1, 1)])

    def test_a_page_turned_with_the_arrows_puts_the_cursor_on_its_first_pad(self):
        self.w.move_pick(1)
        self.w.step_page(1)
        self.assertEqual(self.w.pick_key, (1, 0, 1))
        self.assertEqual(self._lit(), [(1, 0, 1)])

    def test_a_push_right_after_a_turn_plays_nothing(self):
        self.w.move_pick(1)
        self.clock.now += gc.PICK_GUARD_S / 2
        self.w.play_pick()
        self.assertEqual(self.fired, [])
        self._later()
        self.w.play_pick()
        self.assertEqual(self.fired, [(0, 0, 0)])

    # ===== Core behavior =====

    def test_a_wall_played_by_mouse_shows_no_cursor(self):
        self.assertIsNone(self.w.pick_key)
        self.assertEqual(self._lit(), [])
        self.w.play_pick()
        self.assertEqual(self.fired, [])

    def test_no_cursor_and_no_push_while_editing(self):
        self.w.move_pick(1)
        self.w._set_edit(True)
        self.assertEqual(self._lit(), [])
        self.w.move_pick(1)
        self.assertEqual(self.w.pick_key, (0, 0, 0))
        self._later()
        self.w.play_pick()
        self.assertEqual(self.fired, [])               # ✏: pads do not play
        self.w._set_edit(False)
        self.assertEqual(self._lit(), [(0, 0, 0)])

    def test_the_first_and_the_last_pad_hold_the_cursor(self):
        self.w.move_pick(1)
        self.w.move_pick(-5)
        self.assertEqual(self.w.pick_key, (0, 0, 0))
        self.w.move_pick(9)
        self.assertEqual(self.w.pick_key, (1, 0, 1))

    def test_a_pad_cleared_under_the_cursor_moves_it_to_the_pages_first(self):
        self.w.move_pick(2)            # the first move lands; then (0, 1, 1)
        self.w._set_edit(True)
        self.w._on_clear((0, 1, 1), only=True)
        self.w._set_edit(False)
        self.assertEqual(self.w.pick_key, (0, 0, 0))

    def test_the_cursor_outline_is_green(self):
        self.w.move_pick(1)
        self.assertIn(cart_pad.PICK_ACCENT, self.w.buttons[(0, 0, 0)].styleSheet())

    # ===== Coverage and null checks =====

    def test_an_empty_wall_has_no_cursor(self):
        self.w.set_wall(_GRID, [pc.blank_page()])
        self.w.move_pick(1)
        self.assertIsNone(self.w.pick_key)


class _Desk(ControllerMixin):
    def __init__(self, wall):
        self.cartwall = wall
        self._on_remote_command = mock.Mock()

    def _acting_desk(self):
        return self   # the window and its one desk in one fake


class CartPickActionTest(_PickCase):
    """The controller's actions reach the wall's cursor."""

    # ===== Acceptance criteria =====

    def test_the_endless_knob_moves_the_cursor_and_the_push_plays(self):
        desk = _Desk(self.w)
        desk._run_controller_action("cart_browse", 1 / 127)        # one step right
        desk._run_controller_action("cart_browse", 1 / 127)
        self.assertEqual(self.w.pick_key, (0, 1, 1))
        desk._run_controller_action("cart_browse", 127 / 127)      # one step left
        self.assertEqual(self.w.pick_key, (0, 0, 0))
        self._later()
        desk._run_controller_action("cart_pick", 1.0)
        self.assertEqual(self.fired, [(0, 0, 0)])
        desk._on_remote_command.assert_not_called()

    # ===== Core behavior =====

    def test_the_buttons_step_one_pad(self):
        desk = _Desk(self.w)
        desk._run_controller_action("cart_browse_next", 1.0)
        desk._run_controller_action("cart_browse_next", 1.0)
        desk._run_controller_action("cart_browse_prev", 1.0)
        self.assertEqual(self.w.pick_key, (0, 0, 0))

    # ===== Coverage and null checks =====

    def test_without_a_wall_nothing_happens(self):
        desk = _Desk(None)
        for action in ("cart_browse", "cart_browse_next", "cart_pick"):
            desk._run_controller_action(action, 1.0)
        desk._on_remote_command.assert_not_called()


if __name__ == "__main__":
    unittest.main()
